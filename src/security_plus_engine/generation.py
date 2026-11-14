"""Optional, provider-independent question generation (DISABLED by default; never required to run the engine).

Configuration lives OUTSIDE the repository: $SPE_GENERATION_CONFIG or ~/.config/security-plus-engine/generation.json.
With no config, or "enabled": false, every request returns a refusal and the engine uses the bank (offline fallback).
No real provider is bundled. A provider is a plug-in named in the config ("provider": "package.module:factory");
credentials are read only from the environment variable named in "api_key_env" — never from the repository.

Safeguards: per-session and per-day limits, per-concept cooldown, bounded retries with backoff, a timeout per call,
and no recursion (a request never triggers another request). Every candidate passes mechanical validation — schema,
objective/concept alignment, difficulty-claim checks, duplicate detection against the bank and cache, answer-cue
checks — and is then stored with provenance as status "generated_unreviewed". Mechanical validation is NOT a
correctness review: an item becomes practice-eligible only when a separate substantive review sets
"generated_reviewed" (see mark_reviewed). Generated items are always provisional: sourcing marks them so and mastery
and readiness ignore them, so unverified content can never inflate readiness.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import concurrent.futures
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import time

from security_plus_engine.history import atomic_write_text

TEMPLATE_VERSION = "gen-template-v1"
USER_DIR = Path(__file__).resolve().parents[2] / "data" / "user"  # gitignored; anchored to the repository
CACHE_PATH = USER_DIR / "generated_cache.json"
USAGE_PATH = USER_DIR / "generation_usage.json"
LIMITS = {"max_per_session": (1, 50), "max_per_day": (1, 100), "retries": (0, 3), "timeout_seconds": (1, 120),
          "concept_cooldown_minutes": (0, 1440)}
SECRET_KEY = re.compile(r"(key|token|secret|password|credential)", re.I)
QUALIFIERS = re.compile(r"\b(always|never|all|any|only|every|guarantees?|completely|entirely)\b", re.I)
CUES = re.compile(r"\b(BEST|MOST|FIRST|NEXT|LEAST)\b")
REVIEWED = "generated_reviewed"
UNREVIEWED = "generated_unreviewed"

PROMPT_TEMPLATE = """You write ONE original CompTIA Security+ SY0-701 practice multiple-choice question.
Objective {objective_id}: {objective_title}
Concept {concept_id}: {concept_name}
Difficulty: {difficulty}. Purpose: {purpose}.{misconception}
Rules: realistic scenario (40-110 words for medium/hard); exactly four options, one defensible correct answer and three
plausible distractors wrong for substantive reasons; no 'all/none of the above'; no absolute words in distractors; the
key must not be the longest option; explain why the key is correct, why each other option is wrong or less appropriate,
and (for BEST/MOST/FIRST) why the key is best. Do not copy existing exam or commercial questions.
Avoid scenarios similar to: {avoid}
Return JSON: {{"prompt", "options" [4], "correct_answer" (1-4), "explanation", "option_explanations" [4],
"selection_explanation"}}."""


@dataclass
class GenerationConfig:
    enabled: bool = False
    provider: str | None = None
    model: str | None = None
    api_key_env: str | None = None
    max_per_session: int = 5
    max_per_day: int = 20
    timeout_seconds: float = 30.0
    retries: int = 1
    concept_cooldown_minutes: int = 30

    @classmethod
    def load(cls, path: str | None = None):
        path = path or os.environ.get("SPE_GENERATION_CONFIG") or str(Path.home() / ".config/security-plus-engine/generation.json")
        p = Path(path)
        if not p.is_file():
            return cls()
        if os.name == "posix":
            st = p.stat()
            if st.st_uid != os.getuid() or st.st_mode & 0o022:
                raise ValueError("Generation config must be owned by you and not group/world-writable (it names code to load).")
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Generation config must be a JSON object")
        allowed = set(cls.__dataclass_fields__)
        unknown = set(data) - allowed
        if any(SECRET_KEY.search(k) and k != "api_key_env" for k in data):
            raise ValueError("Credentials must not be stored in the config file; use api_key_env.")
        if unknown:
            raise ValueError(f"Unknown config keys: {sorted(unknown)}")
        if not isinstance(data.get("enabled", False), bool):
            raise ValueError("enabled must be true or false (a JSON boolean)")
        env = data.get("api_key_env")
        if env is not None and not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,63}", str(env)):
            raise ValueError("api_key_env must be an environment variable NAME, not a key")
        for name, (lo, hi) in LIMITS.items():
            if name in data:
                value = data[name]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
                    raise ValueError(f"{name} must be a number between {lo} and {hi}")
        return cls(**data)


def load_provider(config: GenerationConfig):
    """Import the configured provider factory ("module:function"); it receives (model, api_key)."""
    module_name, _, attr = (config.provider or "").partition(":")
    if not module_name or not attr:
        raise ValueError("provider must be 'module:factory'")
    api_key = os.environ.get(config.api_key_env) if config.api_key_env else None
    if config.api_key_env and not api_key:
        raise ValueError(f"environment variable {config.api_key_env} is not set")
    return getattr(importlib.import_module(module_name), attr)(config.model, api_key, config.timeout_seconds)


def _redact(text, config):
    text = str(text)
    secret = os.environ.get(config.api_key_env) if config.api_key_env else None
    if secret:
        text = text.replace(secret, "[REDACTED]")
    text = re.sub(r"(?i)(key|token|secret|authorization)([=:]\s*)[^\s&\"']+", r"\1\2[REDACTED]", text)
    return text[:200]


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2}


def stable_id(item) -> str:
    norm = lambda t: " ".join(str(t).lower().split())
    digest = hashlib.sha256(json.dumps([norm(item["prompt"]), sorted(norm(o) for o in item["options"])]).encode()).hexdigest()
    return f"G-{digest[:12]}"


def validate(item, request, concepts, existing, difficulty_rules=True) -> list[str]:
    """Mechanical checks only. concepts: {concept_id: {"objective_id", "name"}}; existing: list of objects/dicts with prompt."""
    problems = []
    required = {"prompt", "options", "correct_answer", "explanation", "option_explanations"}
    if not isinstance(item, dict) or not required <= set(item):
        return ["schema: missing fields"]
    opts, key, reasons = item["options"], item["correct_answer"], item["option_explanations"]
    if not isinstance(item["prompt"], str) or not isinstance(item["explanation"], str) or \
            not isinstance(item.get("selection_explanation", ""), str):
        return ["schema: prompt and explanations must be text"]
    if not (isinstance(opts, list) and len(opts) == 4 and all(isinstance(o, str) and o.strip() for o in opts)
            and len(set(opts)) == 4):
        return ["schema: need four distinct nonempty options"]
    if type(key) is not int or not 1 <= key <= 4:
        return problems + ["schema: correct_answer must be 1-4"]
    if not (isinstance(reasons, list) and len(reasons) == 4 and all(isinstance(r, str) and r.strip() for r in reasons)):
        problems.append("explanations: need one per option")
    if not isinstance(item.get("explanation"), str) or len(item["explanation"].split()) < 8:
        problems.append("explanations: correct-answer explanation too short")
    concept = concepts.get(request["concept_id"])
    if concept is None or concept["objective_id"] != request["objective_id"]:
        problems.append("alignment: unknown concept or objective mismatch")
    words = len(item["prompt"].split())
    if request["difficulty"] in {"medium", "hard"} and not 40 <= words <= 110:
        problems.append(f"difficulty: {request['difficulty']} stem should be a 40-110 word scenario ({words})")
    if difficulty_rules and request["difficulty"] == "hard" and not item.get("selection_explanation"):
        problems.append("difficulty: hard items need a selection explanation of why the key is best")
    if CUES.search(item["prompt"]) and not item.get("selection_explanation"):
        problems.append("explanations: BEST/MOST/FIRST without selection explanation")
    if len(problems) == 0:
        k = key - 1
        if len(opts[k]) > max(len(o) for i, o in enumerate(opts) if i != k) * 1.15:
            problems.append("cue: key is conspicuously the longest option")
        if any(QUALIFIERS.search(o) for i, o in enumerate(opts) if i != k):
            problems.append("cue: absolute words in a distractor")
        from security_plus_engine.sourcing import similarity
        for other in existing:
            prompt = other.get("prompt") if isinstance(other, dict) else getattr(other, "prompt", "")
            value = similarity(item["prompt"], prompt)
            if value is not None and value >= 0.4:
                problems.append("duplicate: too similar to an existing question")
                break
    return problems


@dataclass
class GenerationService:
    config: GenerationConfig = field(default_factory=GenerationConfig)
    provider: object = None
    usage_path: Path = USAGE_PATH
    cache_path: Path = CACHE_PATH
    session_count: int = 0
    _last_by_concept: dict = field(default_factory=dict)

    def _usage_today(self, now):
        """Returns (data, count) or (None, None) when the usage file is unreadable: fail CLOSED."""
        path = Path(self.usage_path)
        if not path.exists():
            return {}, 0
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return None, None
            count = data.get(now.date().isoformat(), 0)
            if isinstance(count, bool) or not isinstance(count, int):
                return None, None
            return data, count
        except (OSError, ValueError):
            return None, None

    def _charge(self, now):
        """Atomically count one PAID call against today's budget under a lock; False if the budget is spent."""
        import fcntl
        path = Path(self.usage_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path.with_suffix(".lock"), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data, today = self._usage_today(now)
            if data is None or today >= self.config.max_per_day:
                return False
            data[now.date().isoformat()] = today + 1
            atomic_write_text(path, json.dumps(data), prefix=f".{path.stem}_")  # final-run CS-07
        return True

    def request(self, request: dict, concepts: dict, existing, now=None) -> dict:
        """Returns {"status": "stored"|"refused"|"failed"|"rejected", "reason", "item"?}. Never raises for provider errors."""
        now = now or datetime.now(timezone.utc)
        if self.config.enabled is not True:
            return {"status": "refused", "reason": "generation disabled (offline mode); use the question bank"}
        missing = {"concept_id", "objective_id", "difficulty"} - set(request or {})
        if missing:
            return {"status": "rejected", "reason": f"request missing {sorted(missing)}"}
        if self.session_count >= self.config.max_per_session:
            return {"status": "refused", "reason": f"session limit of {self.config.max_per_session} reached"}
        usage, today = self._usage_today(now)
        if usage is None:
            return {"status": "refused", "reason": "usage record unreadable; refusing until it is repaired (fail closed)"}
        if today >= self.config.max_per_day:
            return {"status": "refused", "reason": f"daily limit of {self.config.max_per_day} reached"}
        last = self._last_by_concept.get(request["concept_id"])
        if last and now - last < timedelta(minutes=self.config.concept_cooldown_minutes):
            return {"status": "refused", "reason": "concept cooldown: a question was generated for this concept recently"}
        try:
            provider = self.provider or load_provider(self.config)
        except Exception as exc:
            return {"status": "failed", "reason": "provider unavailable: " + _redact(exc, self.config)}
        quote = lambda t: json.dumps(str(t or "")[:300])  # delimit and cap interpolated text
        prompt = PROMPT_TEMPLATE.format(
            objective_id=request["objective_id"], objective_title=quote(request.get("objective_title")),
            concept_id=request["concept_id"], concept_name=quote(concepts.get(request["concept_id"], {}).get("name")),
            difficulty=request["difficulty"], purpose=request.get("purpose", "practice"),
            misconception=" Target a likely misconception." if request.get("misconception_check") else "",
            avoid=quote(request.get("avoid_similar_to")) if request.get("avoid_similar_to") else "none")
        self.session_count += 1  # per request, before calling (loop-safe)
        self._last_by_concept[request["concept_id"]] = now
        error, item = None, None
        for attempt in range(min(self.config.retries, LIMITS["retries"][1]) + 1):
            if not self._charge(now):  # every paid call counts against the daily budget
                return {"status": "refused", "reason": error or f"daily limit of {self.config.max_per_day} reached"}
            try:
                pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
                try:
                    raw = pool.submit(provider.generate, prompt).result(timeout=self.config.timeout_seconds)
                finally:
                    pool.shutdown(wait=False)  # never block on a hung provider call
                item = raw
                break
            except concurrent.futures.TimeoutError:
                error = f"timeout after {self.config.timeout_seconds:g}s"
                break  # never retry a hung call: it may still be running (and billed)
            except Exception as exc:  # provider-specific failures, including rate limits
                error = "provider error: " + _redact(f"{type(exc).__name__}: {exc}", self.config)
            if attempt < self.config.retries:
                time.sleep(min(2 ** attempt, 5) * 0.01)
        if item is None:
            return {"status": "failed", "reason": error or "provider returned no output"}
        if isinstance(item, str):
            try:
                item = json.loads(item)
            except ValueError:
                return {"status": "rejected", "reason": "schema: provider output is not valid JSON"}
        try:
            problems = validate(item, request, concepts, list(existing) + self.load_cache())
        except Exception as exc:  # malformed output must never crash the session
            problems = [f"schema: unreadable output ({type(exc).__name__})"]
        if problems:
            return {"status": "rejected", "reason": "; ".join(problems)}
        record = {**{k: item[k] for k in ("prompt", "options", "correct_answer", "explanation", "option_explanations")},
                  "selection_explanation": item.get("selection_explanation", ""),
                  "question_id": stable_id(item), "concept_id": request["concept_id"],
                  "objective_id": request["objective_id"], "difficulty": request["difficulty"],
                  "domain": request["objective_id"].split(".")[0] + ".0", "question_type": "scenario",
                  "purpose": "assessment", "content_review": {"status": UNREVIEWED},
                  "provenance": {"model": self.config.model, "provider": self.config.provider,
                                 "template_version": TEMPLATE_VERSION, "generated_at": now.isoformat(),
                                 "request": {k: request.get(k) for k in ("concept_id", "objective_id", "difficulty",
                                                                         "misconception_check", "avoid_similar_to")}}}
        cache = self.load_cache()
        if all(c["question_id"] != record["question_id"] for c in cache):
            self._save_cache(cache + [record])
        return {"status": "stored", "reason": "passed mechanical validation; awaiting substantive review", "item": record}

    def load_cache(self) -> list:
        try:
            data = json.loads(Path(self.cache_path).read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def _save_cache(self, items):
        """Atomic write under the cache lock (POSIX fcntl; the engine targets Linux/WSL)."""
        import fcntl
        path = Path(self.cache_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path.with_suffix(".lock"), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            atomic_write_text(path, json.dumps(items, indent=1), prefix=f".{path.stem}_")  # final-run CS-07

    def mark_reviewed(self, question_id: str, reviewer: str, approved: bool, notes: str = "") -> bool:
        """Record a substantive review (human or independent agent). Approved -> practice-eligible, still provisional.
        The reviewer must be named and must not be the generating model; rejected items cannot be re-approved."""
        norm = lambda v: (v or "").strip().lower()
        if not isinstance(reviewer, str) or not reviewer.strip() or norm(reviewer) in {norm(self.config.model), norm(self.config.provider)}:
            raise ValueError("A named reviewer other than the generating model is required.")
        cache = self.load_cache()
        for item in cache:
            if item["question_id"] == question_id:
                if item["content_review"].get("status") == "generated_rejected" and approved:
                    return False
                item["content_review"] = {"status": REVIEWED if approved else "generated_rejected",
                                          "reviewer": reviewer, "notes": notes,
                                          "reviewed_at": datetime.now(timezone.utc).isoformat()}
                self._save_cache(cache)
                return True
        return False


class FakeProvider:
    """Deterministic test double; returns queued responses or raises queued exceptions."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def generate(self, prompt):
        self.calls += 1
        value = self.responses.pop(0) if self.responses else RuntimeError("no response queued")
        if isinstance(value, Exception):
            raise value
        if callable(value):
            return value()
        return value
