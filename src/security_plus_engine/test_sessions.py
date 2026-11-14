"""Shared service for the fixed-form learning/testing modes (docs/completion/modes/spec.md; no Streamlit import).

Modes built here:
  objective_test, domain_test, mixed_practice, custom_quiz   build_session / start_session / answer_* / score_session
  Sequential Learning (1.1 -> 5.6, F -> U -> A -> Adv)         sequential_* functions

Evidence rules (unchanged; docs/completion/mastery-repair/engine-notes.md sections 9-18):
  * Every answer is recorded through web_service.record_attempt / record_pbq_attempt, the same writers the Adaptive
    Quiz and PBQ Practice pages use. This module never writes study or PBQ history itself and never decides
    evidence eligibility: mastery, the exposure ledger and content-version accounting judge the stored attempts
    exactly as they judge every other attempt (attempt_verdict: repeats, provisional, retired and pre-revision answers
    are exposure only).
  * Only independently reviewed (or human-verified), non-retired assessment items and reviewed, non-retired PBQs are
    ever served. Knowledge checks, unreviewed, provisional and generated items never are.
  * "Seen" comes from the shared evidence context (study, PBQ and mock history plus the exposure ledger): unseen
    items first, then least recently seen; an item is never repeated inside one session.
  * The mastery spacing hold (mastery.filter_spacing_holds / spacing_holds) is respected at build time and again
    when each item is served, and every hold is explained with its release time.
  * A shortfall is reported (requested vs available, held, repeats), never padded.

Persistence: test_sessions.json and sequential_progress.json live next to the study history (the learner data
dir). Writes take the shared history lock, re-read the file first and replace it atomically (history.
atomic_write_text, preserve_mode=True). One in-progress session per mode. A malformed file raises SessionError and
is never overwritten.
"""
from __future__ import annotations

import json
import random
import secrets
from datetime import datetime, timezone
from pathlib import Path

from security_plus_engine import curriculum, evidence, history, learning, main as engine, mastery
from security_plus_engine import web_service as ws

MODES = ("objective_test", "domain_test", "mixed_practice", "custom_quiz")
MODE_TITLES = {"objective_test": "Objective Test", "domain_test": "Domain Test", "mixed_practice": "Mixed Practice",
               "custom_quiz": "Custom Quiz"}
SAMPLINGS = ("balanced", "exam_weighted")
FEEDBACKS = ("immediate", "end")
MAX_COUNT = 200
SCHEMA = 1
SESSIONS_NAME = "test_sessions.json"
SEQUENTIAL_NAME = "sequential_progress.json"
LEVELS = mastery.CORE  # foundational, understanding, application, advanced
LEVEL_TARGET = 2  # correct (sure or unsure) answers at a level before Sequential Learning moves up a level
WEAK_ACCURACY = 70.0  # a concept below this accuracy in a session (or with any sure-but-wrong answer) is listed weak


class SessionError(ValueError):
    """The request or a stored session cannot be used. `wrote` (round 6, MODES6-06) says truthfully whether anything
    had already been saved when it was raised (False: nothing was written)."""

    def __init__(self, message="", wrote=False):
        super().__init__(message)
        self.wrote = wrote


_WRITES = [0]  # every persisted write made by this module (sessions file, Sequential file, ledger, attempts)


def _wrote():
    _WRITES[0] += 1


class ShortfallError(SessionError):
    """Fewer eligible items than requested; `shortfall` says why. Start again with accept_shortfall=True."""

    def __init__(self, shortfall):
        super().__init__(shortfall["message"])
        self.shortfall = shortfall


def _now(now=None):
    return now or datetime.now(timezone.utc)


# --------------------------------------------------------------------------- eligibility and scope

def objective_order():
    """The 28 SY0-701 objectives in official order (1.1 ... 5.6)."""
    return list(curriculum.load_blueprint())


def domain_of(objective_id):
    return objective_id.split(".")[0] + ".0"


def eligible_mcq(q) -> bool:
    """Reviewed (or human-verified), non-retired assessment item (never a knowledge check, draft or generated item)."""
    return getattr(q, "purpose", "assessment") == "assessment" and not learning.is_retired(q) \
        and (getattr(q, "content_review", None) or {}).get("status") in learning.VALIDATED


def eligible_pbq(p) -> bool:
    return isinstance(p, dict) and evidence.pbq_reviewed(p) and p.get("retired") is not True


def load_pbqs():
    from security_plus_engine import pbq as pbq_engine
    return {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}


def pbq_fingerprint(p) -> str:
    """'sha256:<16 hex>' of the whole PBQ record (MODES1-02): a changed PBQ is never graded as the version shown."""
    return evidence.pbq_fingerprint(p)  # MODES7-02: one definition, shared with the evidence verdict


def current_fingerprint(item, questions_by_id=None, pbqs=None):
    """The fingerprint of the CURRENT bank version of a session item, or None when it is no longer in the bank."""
    if item["kind"] == "mcq":
        q = (questions_by_id or ws.questions_by_id()).get(item["id"])
        return evidence.content_fingerprint(q) if q is not None else None
    p = (pbqs if pbqs is not None else load_pbqs()).get(item["id"])
    return pbq_fingerprint(p) if p is not None else None


def _exposure_rows(rows, ledger_path=None):
    """Append exposure-ledger rows (MODES1-01) through the shared, locked, idempotent writer. Never credit. Must be
    called with the history lock RELEASED (the ledger shares that lock)."""
    rows = [r for r in rows if r]
    if not rows:
        return 0
    # `ledger_path` (round 12a): the CLI writes next to its own history files, like its answers
    written = evidence.record_exposures(rows, ledger_path or ws.exposure_ledger_path())
    _wrote()
    return written


def flush_pending(path, key):
    """MODES2-01: write the file's pending exposure rows to the shared ledger, then remove exactly those rows.

    Terminal transitions (finish, abandon, replace, Sequential drop/restart) store their rows in
    `pending_exposures` IN THE SAME atomic write as the new state, so a failed ledger write can never lose them. This
    retries them (the ledger is idempotent on exposure_id); a failure raises and the rows stay pending. Returns the
    number of rows still pending (0 on success)."""
    path = Path(path)
    pending = _read_doc(path, key).get("pending_exposures", [])  # a missing file has none
    if not pending:
        return 0
    _exposure_rows(pending)  # raises on failure: the rows stay pending in the file
    done = {r["exposure_id"] for r in pending}
    with history.locked(path):
        doc = _read_doc(path, key)
        doc["pending_exposures"] = [r for r in doc.get("pending_exposures", []) if r["exposure_id"] not in done]
        _write_doc(path, doc)
        return len(doc["pending_exposures"])


def flush_all_pending():
    """Retry every pending exposure row (sessions and Sequential). Raises when the ledger cannot be written."""
    return flush_pending(sessions_path(), "sessions") + flush_pending(sequential_path(), "objectives")


def pending_items(path=None, key="sessions"):
    """{session/sitting id: {item ids}} of exposure rows not yet in the ledger."""
    out = {}
    for r in _read_doc(path or sessions_path(), key).get("pending_exposures", []):
        out.setdefault(r.get("sitting"), set()).add(r["item_id"])
    return out


def reveal_exposure(where, sitting, items, bucket=None, ledger_path=None, *, reveal_kind=None):
    """MODES4-02 (repair round 4): record that the KEY of each item in `items` ([(index, item_id, kind)]) is being
    revealed NOW, through the shared ledger writer (exposure only, never credit), BEFORE the reveal is displayed.
    The revealed-repeat rule then measures a later answer from the reveal, not from the original answer. A row
    stamped now is after the item's own answer, so the original answer keeps its eligibility. `bucket` (a string)
    makes repeated displays of the same review idempotent per bucket (e.g. per minute). Raises on failure: the
    caller must then not reveal anything. Round 14 (A3, MODES12-02): the writer DECLARES what the reveal is
    (`reveal_kind`: "immediate" answer feedback, a "results" / review page or a "mock_review"; default: the closed
    writer table evidence.WRITER_REVEAL_KINDS for `where`); readers never infer it from the context name."""
    from security_plus_engine import evidence
    kind = reveal_kind or evidence.WRITER_REVEAL_KINDS.get(where)
    if kind is not None and kind not in evidence.REVEAL_KINDS:
        raise ValueError(f"unknown reveal kind {kind!r}")
    when = datetime.now(timezone.utc).isoformat()
    rows = []
    for entry in items:  # (index, item_id, item kind[, attempt_id[, content_fingerprint]])
        index, item_id = entry[:2]
        owner = entry[3] if len(entry) > 3 else None
        fp = entry[4] if len(entry) > 4 else None
        rows.append(_ledger_row(f"reveal_{where}", sitting, f"{index}:{bucket}" if bucket else index, item_id,
                                entry[2], when, attempt_id=owner, content_fingerprint=fp, reveal_kind=kind))
    return _exposure_rows(rows, ledger_path)


def minute_bucket():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M")


def record_review_reveal(state):
    """Before a session's results (which show every key) are displayed: one reveal row per item (MODES4-02)."""
    responses = state.get("responses") or {}
    return reveal_exposure(f"{state['mode']}_review", state["session_id"],
                           [(i, it["id"], it["kind"], _answered_attempt(state, i),
                             (responses.get(str(i)) or {}).get("content_fingerprint"))
                            for i, it in enumerate(state["items"])], minute_bucket(), reveal_kind="results")


def _answered_attempt(state, index):
    """Round 11 (C1): the attempt id a session item's answer was saved under, or None (not answered: the review then
    shows a planned item nobody answered, which is a showing for every attempt)."""
    if str(index) not in (state.get("responses") or {}):
        return None
    aid = state["items"][index].get("attempt_id")
    return aid if isinstance(aid, str) and aid else None


def record_mock_reveal(result, ledger_path=None):
    """Before a submitted mock's results and reviews (full review, missed items) are displayed (MODES4-02)."""
    sitting = f"{result.get('started_at')}:{result.get('seed')}"
    # round 12a (K5): mock items are not study attempts (no owner; a "mock" context is never an owner link) but the
    # row records the version shown
    items = [(i, r["id"], r.get("kind", "mcq"), None,
              r.get("content_fingerprint") if isinstance(r.get("content_fingerprint"), str) else None)
             for i, r in enumerate(result.get("items") or []) if isinstance(r, dict) and isinstance(r.get("id"), str)]
    return reveal_exposure("mock_review", sitting, items, minute_bucket(), ledger_path=ledger_path,
                           reveal_kind="mock_review")


def _ledger_row(context, sitting, index, item_id, kind, when, attempt_id=None, content_fingerprint=None,
                reveal_kind=None):
    """Round 11 (C1, write-time provenance): a reveal row also names the answer it reveals (`attempt_id`) and the
    version revealed (`content_fingerprint`) when the caller knows them; older rows stay readable without them."""
    row = {"record_type": "exposure", "exposure_id": f"{context}:{sitting}:{index}:{item_id}", "item_id": item_id,
           "kind": kind, "context": context, "sitting": sitting, "timestamp": when}
    if isinstance(attempt_id, str) and attempt_id:
        row["attempt_id"] = attempt_id
    if isinstance(content_fingerprint, str) and content_fingerprint:
        row["content_fingerprint"] = content_fingerprint
    if reveal_kind is not None:  # round 14 (A3): the writer-declared reveal kind
        row["reveal_kind"] = reveal_kind
    return row


def resolve_scope(scope):
    """'all' | {"objectives": [...]} | {"domains": [...]} | both (union) -> objective IDs in official order."""
    order = objective_order()
    if scope == "all":
        return order
    if not isinstance(scope, dict) or not scope or not set(scope) <= {"objectives", "domains"}:
        raise SessionError('Scope must be "all" or {"objectives": [...]} and/or {"domains": [...]}.')
    objectives, domains = scope.get("objectives") or [], scope.get("domains") or []
    if not isinstance(objectives, (list, tuple)) or not isinstance(domains, (list, tuple)) \
            or not all(isinstance(x, str) for x in list(objectives) + list(domains)):
        raise SessionError("Scope lists must contain objective IDs (e.g. 2.4) and domain IDs (e.g. 3.0).")
    unknown = [o for o in objectives if o not in order] + [d for d in domains if d not in engine.DOMAINS]
    if unknown:
        raise SessionError(f"Unknown objective or domain: {', '.join(unknown)}.")
    chosen = set(objectives) | {o for o in order if domain_of(o) in domains}
    if not chosen:
        raise SessionError("The scope is empty: choose at least one domain or objective.")
    return [o for o in order if o in chosen]


def difficulties():
    return sorted({q.difficulty for q in engine.QUESTIONS if eligible_mcq(q)})


def _validate(count, difficulty, sampling, feedback, mode):
    if not _one_of(mode, MODES):
        raise SessionError(f"Unknown mode {mode!r}.")
    if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= MAX_COUNT:
        raise SessionError(f"Number of questions must be a whole number from 1 to {MAX_COUNT}.")
    if difficulty is not None and difficulty not in difficulties():
        raise SessionError(f"Unknown difficulty {difficulty!r} (choose one of {', '.join(difficulties())}).")
    if sampling not in SAMPLINGS:
        raise SessionError(f"Sampling must be one of {', '.join(SAMPLINGS)}.")
    if feedback not in FEEDBACKS:
        raise SessionError(f"Feedback must be one of {', '.join(FEEDBACKS)}.")


# --------------------------------------------------------------------------- selection

def _apportion(total, weights, capacity):
    """Largest-remainder split of `total` by `weights`, capped by `capacity`; what a full group cannot take goes to
    groups with room, again by weight. Returns {group: count}."""
    out = {g: 0 for g in weights}
    remaining = total
    open_groups = [g for g in weights if capacity.get(g, 0) > 0 and weights[g] > 0]
    while remaining > 0 and open_groups:
        wsum = sum(weights[g] for g in open_groups)
        raw = {g: remaining * weights[g] / wsum for g in open_groups}
        share = {g: int(raw[g]) for g in open_groups}
        for g in sorted(open_groups, key=lambda g: (-(raw[g] - share[g]), g))[: remaining - sum(share.values())]:
            share[g] += 1
        given = 0
        for g in open_groups:
            take = min(share[g], capacity[g] - out[g])
            out[g] += take
            given += take
        remaining -= given
        open_groups = [g for g in open_groups if out[g] < capacity[g]]
        if given == 0:
            break
    return out


def _round_robin(items, key):
    """Interleave `items` (already in preference order) across key(item) groups, keeping each group's order."""
    groups = {}
    for it in items:
        groups.setdefault(key(it), []).append(it)
    out, lists = [], list(groups.values())
    while any(lists):
        for lst in lists:
            if lst:
                out.append(lst.pop(0))
    return out


def build_session(scope, count, difficulty=None, include_pbqs=False, sampling="balanced", feedback="immediate",
                  seed=None, history=None, now=None, *, mode="custom_quiz", exposures=None, pbq_count=None):
    """A session plan (not yet saved; start_session persists it).

    Eligible pool: reviewed, non-retired assessment items (and reviewed PBQs when include_pbqs) in scope, matching
    `difficulty` when set. Order of preference: never-shown items (random among them, seeded), then least recently
    shown. Items held by the mastery spacing rule are left out and counted. "balanced" spreads the count evenly
    across the domains in scope (or, for a single domain, across its objectives); "exam_weighted" uses the published
    domain weights (data/exam_profile_sy0_701.json) of the domains in scope. The plan's `shortfall` is None or
    {requested, available, held_for_spacing, ..., message}; it is never padded with ineligible items.
    `history`: the study history (default: read from disk). `exposures`: {item_id: [times]} (default: the shared
    evidence context, which reads PBQ/mock history and the exposure ledger; a damaged file raises HistoryError)."""
    _validate(count, difficulty, sampling, feedback, mode)
    objectives = resolve_scope(scope)
    flush_all_pending()  # MODES2-01: earlier exposure rows reach the ledger before anything is selected
    if not isinstance(include_pbqs, bool):
        raise SessionError("include_pbqs must be true or false.")
    now = _now(now)
    hist = ws.read_history() if history is None else list(history)
    if exposures is None:
        exposures = ws.evidence_context(hist, now).exposures
    seed = secrets.randbelow(2 ** 31) if seed is None else seed
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise SessionError("seed must be an integer.")
    rng = random.Random(seed)
    last = {k: max(v) for k, v in exposures.items() if v}
    for ident, t in open_showings().items():  # MODES1-01: shown in an open session/sequential item: "seen"
        last[ident] = max(last.get(ident, t), t)
    scope_set = set(objectives)

    def freshness(ident):
        seen = ident in last
        return (seen, last[ident].timestamp() if seen else 0.0, rng.random())

    pool = [q for q in engine.QUESTIONS if eligible_mcq(q) and q.objective_id in scope_set
            and (difficulty is None or q.difficulty == difficulty)]
    ordered = sorted(pool, key=lambda q: freshness(q.question_id))
    kept, held_ids = mastery.filter_spacing_holds(ordered, engine.QUESTIONS, hist, now, exposures=exposures)

    chosen_pbqs = []
    if include_pbqs:
        pbqs = [p for p in load_pbqs().values() if eligible_pbq(p) and set(p.get("objective_ids") or []) & scope_set
                and (difficulty is None or p.get("difficulty") == difficulty)]
        want = pbq_count if pbq_count is not None else max(1, round(count / 10))
        if not isinstance(want, int) or isinstance(want, bool) or want < 0:
            raise SessionError("pbq_count must be a non-negative whole number.")
        chosen_pbqs = sorted(pbqs, key=lambda p: freshness(p["pbq_id"]))[:min(want, count)]
    n_mcq = count - len(chosen_pbqs)

    domains = sorted({domain_of(o) for o in objectives})
    if len(domains) > 1 or sampling == "exam_weighted":
        group_of = lambda q: q.domain  # noqa: E731
        groups = domains
        weights = {d: 1 for d in groups}
        if sampling == "exam_weighted":
            from security_plus_engine import mock_exam
            published = mock_exam.load_profile()["published_facts"]["domain_weights"]
            weights = {d: published[d] for d in groups}
    else:
        group_of = lambda q: q.objective_id  # noqa: E731
        groups = objectives
        weights = {o: 1 for o in groups}
    by_group = {g: [] for g in groups}
    for q in kept:
        by_group.setdefault(group_of(q), []).append(q)
    for g in by_group:  # inside a domain: spread across its objectives, freshest first
        by_group[g] = _round_robin(by_group[g], lambda q: q.objective_id)
    capacity = {g: len(by_group.get(g, [])) for g in groups}
    target = _apportion(n_mcq, weights, {g: n_mcq for g in groups})  # the ideal split, ignoring availability
    quotas = _apportion(n_mcq, weights, capacity)
    mcqs = [q for g in groups for q in by_group[g][:quotas[g]]]

    items = [{"kind": "mcq", "id": q.question_id, "objective_id": q.objective_id, "domain": q.domain,
              "concept_id": q.concept_id, "level": evidence.cognitive_level(q)[0], "difficulty": q.difficulty,
              "unseen": q.question_id not in last, "content_fingerprint": evidence.content_fingerprint(q)}
             for q in mcqs]
    rng.shuffle(items)
    for i, p in enumerate(chosen_pbqs):  # spread PBQs through the session
        pos = min(len(items), (i + 1) * len(items) // (len(chosen_pbqs) + 1) + i)
        items.insert(pos, {"kind": "pbq", "id": p["pbq_id"], "objective_ids": list(p.get("objective_ids") or []),
                           "domain": domain_of(p["objective_ids"][0]), "unseen": p["pbq_id"] not in last,
                           "content_fingerprint": pbq_fingerprint(p)})
    for it in items:
        it["attempt_id"] = ws.new_attempt_id()

    held_in_scope = len(held_ids)
    shortfall = None
    deviations = {g: {"target": target[g], "selected": quotas[g]} for g in groups if quotas[g] != target[g]}
    if len(items) < count:
        parts = [f"{count} requested, {len(items)} available"]
        if held_in_scope:
            parts.append(f"{held_in_scope} more held for spacing (an unseen item whose concept-level sibling was "
                         "answered sure-correct less than 12 h ago, or a second unseen item of one concept and "
                         "level in this session)")
        if include_pbqs and not chosen_pbqs:
            parts.append("no reviewed PBQ in scope")
        shortfall = {"requested": count, "available": len(items), "held_for_spacing": held_in_scope,
                     "eligible_pool": len(pool), "pbqs": len(chosen_pbqs),
                     "message": "Not enough eligible questions: " + "; ".join(parts) + ". Unreviewed, retired and "
                                "repeated-within-session items are never used to fill the gap."}
    repeats = sum(not it["unseen"] for it in items)
    return {"schema": SCHEMA, "session_id": ws.new_attempt_id()[:16], "mode": mode, "status": "planned",
            "created_at": now.isoformat(),
            "settings": {"scope": scope, "objectives": objectives, "count": count, "difficulty": difficulty,
                         "include_pbqs": include_pbqs, "sampling": sampling, "feedback": feedback, "seed": seed},
            "items": items, "responses": {}, "shown": {}, "shortfall": shortfall, "held_for_spacing": held_in_scope,
            "repeats": repeats, "sampling_deviation": deviations,
            "repeat_note": (f"{repeats} of these items were shown to you before (no unseen eligible items were left). "
                            "Answering a repeat is practice: a correct answer less than 7 days after you last saw "
                            "the item is not mastery evidence.") if repeats else None}


# --------------------------------------------------------------------------- persistence

def sessions_path() -> Path:
    return ws.history_path().with_name(SESSIONS_NAME)


def sequential_path() -> Path:
    return ws.history_path().with_name(SEQUENTIAL_NAME)


def _read_doc(path, key):
    """{"schema": 1, key: {...}} or a fresh empty document. Malformed files raise SessionError (left untouched)."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"schema": SCHEMA, key: {}}
    except (OSError, UnicodeDecodeError) as exc:
        raise SessionError(f"{path} cannot be read ({type(exc).__name__}); it was left untouched.") from exc
    def no_constants(name):  # NaN / Infinity are not JSON numbers any consumer can use
        raise ValueError(f"non-finite number {name}")
    try:
        doc = json.loads(text, parse_constant=no_constants)
    except (ValueError, RecursionError) as exc:
        raise SessionError(f"{path} is not valid JSON ({exc}); it was left untouched.") from exc
    if not isinstance(doc, dict) or not isinstance(doc.get(key), dict):
        raise SessionError(f"{path} does not hold saved {key}; it was left untouched.")
    problem = _doc_problem(doc, key)  # repair round 3: the whole document, every field, on every read
    if problem:
        raise SessionError(f"{path} is malformed ({problem}); it was left untouched. Move it aside to start again.")
    return _normalized(doc)  # round 5: consumers get the parsed, typed copy, never the raw JSON objects


FLOAT_FIELDS = frozenset({"score", "max", "fraction"})


def _normalized(value, key=None):
    """Parse step (round 5): a fresh copy of a VALIDATED document in which every point/score field is a float (the
    type every consumer does arithmetic with), so no consumer ever sees an int-or-float union or shares the
    parsed object with the raw JSON."""
    if isinstance(value, dict):
        return {k: _normalized(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalized(v, key) for v in value]
    if key in FLOAT_FIELDS and isinstance(value, int) and not isinstance(value, bool):
        return float(value)
    return value


def _write_doc(path, doc):
    key = "sessions" if "sessions" in doc else "objectives"
    problem = _doc_problem(doc, key)  # ... and on every write: an invalid document is never persisted
    if problem:
        raise SessionError(f"Refusing to save an invalid document ({problem}); nothing was written.")
    history.atomic_write_text(path, json.dumps(doc, indent=2), prefix=f".{Path(path).stem}_", preserve_mode=True)
    _wrote()


# Round 5 (structural fix B): every persisted number and string is BOUNDED, so no downstream arithmetic, formatting
# or lookup can overflow (MODES5-03: 10**400 used to pass and crash float accumulation) or blow up.
INT_LIMIT = 2 ** 53          # integers beyond exact float range are never needed by any consumer
NUM_LIMIT = 1e9              # PBQ points and scores are tiny; any finite value within this is safe to add/format
STR_LIMIT, ID_LIMIT, TIME_LIMIT = 20_000, 200, 64


def _is_int(v, lo=None, hi=None):
    lo = -INT_LIMIT if lo is None else lo
    hi = INT_LIMIT if hi is None else hi
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def _is_num(v, lo=-NUM_LIMIT, hi=NUM_LIMIT):
    """A finite number within [lo, hi] (ints of any size are compared exactly, never converted first)."""
    import math
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    if isinstance(v, float) and not math.isfinite(v):
        return False
    return lo <= v <= hi


def _is_time(v):
    return isinstance(v, str) and len(v) <= TIME_LIMIT and learning.utc_time(v) is not None


def _index_key(k, n):
    return isinstance(k, str) and k.isascii() and k.isdigit() and k == str(int(k)) and int(k) < n


def _one_of(value, allowed):
    """MODES2-03: membership only for strings (a list or dict value would make `in` raise TypeError)."""
    return isinstance(value, str) and value in allowed


# --------------------------------------------------------------------------- the ONE persisted-state schema
# Repair round 3 (MODES3-03 and the class behind MODES1-04 / MODES2-03): every field of every persisted document
# (fixed-form sessions, Sequential progress, pending exposure rows) is described once here and checked on EVERY
# read (_read_doc) and EVERY write (_write_doc). Unknown keys, wrong types and out-of-range values are problems;
# a problem raises SessionError and the file is left untouched. Checks never raise themselves.

def _eq(x):
    return lambda v: isinstance(v, str) and v == x


def _in(allowed):
    return lambda v: _one_of(v, allowed)


def _opt(spec):
    return ("opt", spec)


_STR = lambda v: isinstance(v, str) and len(v) <= STR_LIMIT  # noqa: E731
_ID = lambda v: isinstance(v, str) and 0 < len(v) <= ID_LIMIT  # noqa: E731
_BOOL = lambda v: isinstance(v, bool)  # noqa: E731
_INT = lambda v: _is_int(v)  # noqa: E731
_INT0 = lambda v: _is_int(v, 0, 10 ** 6)  # noqa: E731
_NUM = lambda v: _is_num(v)  # noqa: E731
_TIME = lambda v: _is_time(v)  # noqa: E731
_DICT = lambda v: isinstance(v, dict)  # noqa: E731
_FP = _opt(_STR)
_CONF = _in(ws.CONFIDENCE_LABELS)

PENDING_ROW = ("dict", {"record_type": _eq("exposure"), "exposure_id": _ID, "item_id": _ID,
                        "kind": _in({"mcq", "pbq"}), "context": _STR, "sitting": _ID, "timestamp": _TIME}, {})
ITEM_MCQ = ("dict", {"kind": _eq("mcq"), "id": _ID, "attempt_id": _ID, "objective_id": lambda v: _one_of(
                v, objective_order()), "domain": _in(engine.DOMAINS), "concept_id": _ID, "unseen": _BOOL},
            {"level": _in(LEVELS), "difficulty": _STR, "content_fingerprint": _FP})
ITEM_PBQ = ("dict", {"kind": _eq("pbq"), "id": _ID, "attempt_id": _ID, "objective_ids": ("list", _STR),
                     "domain": _in(engine.DOMAINS), "unseen": _BOOL}, {"content_fingerprint": _FP, "title": _STR})
RESP_MCQ = ("dict", {"answer": lambda v: _is_int(v, 1, 10), "confidence": _CONF, "correct": _BOOL,
                     "timestamp": _TIME}, {"content_fingerprint": _FP})
def _pbq_feedback_ok(row):
    """One feedback row exactly as show_pbq_result consumes it (repair round 4: derived from the renderer)."""
    if not isinstance(row, dict):
        return False
    if "problem" in row:
        return isinstance(row["problem"], str)
    if not isinstance(row.get("explanation"), str):
        return False
    strs = lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)  # noqa: E731
    if "flow" in row:
        return isinstance(row["flow"], dict) and all(isinstance(v, str) for v in row["flow"].values()) \
            and isinstance(row.get("correct"), bool) and isinstance(row.get("result"), str) \
            and isinstance(row.get("expected"), str)
    if "solution" in row:
        return strs(row["solution"]) and all(strs(row[k]) for k in ("solution_labels", "given_labels")
                                             if row.get(k) is not None) \
            and (row.get("given") is None or strs(row["given"]))
    if not isinstance(row.get("item"), str):
        return False
    if "correct" in row:
        return isinstance(row["correct"], bool) and (
            "selected" not in row or isinstance(row["selected"], bool))
    return isinstance(row.get("selected"), bool) and isinstance(row.get("should_select"), bool)


def _pbq_result_ok(r):
    """A saved PBQ grade (pbq.grade output) with every field the review renderer reads."""
    if not isinstance(r, dict) or not isinstance(r.get("pbq_id"), str) or not isinstance(r.get("scoring_note"), str) \
            or not isinstance(r.get("debrief"), str) or not all(_is_num(r.get(k)) for k in ("score", "max", "fraction")):
        return False
    if not 0 <= r["score"] <= r["max"] or not 0 <= r["fraction"] <= 1:
        return False
    tasks = r.get("tasks")
    if not isinstance(tasks, dict) or not tasks:
        return False
    for tid, t in tasks.items():
        if not isinstance(tid, str) or not isinstance(t, dict) or not isinstance(t.get("status"), str) \
                or not _is_num(t.get("score")) or not _is_num(t.get("max")) or not 0 <= t["score"] <= t["max"] \
                or not isinstance(t.get("feedback"), list) or not all(_pbq_feedback_ok(f) for f in t["feedback"]):
            return False
    return True


RESP_PBQ = ("dict", {"confidence": _CONF, "score": lambda v: _is_num(v, 0), "max": lambda v: _is_num(v, 0),
                     "fraction": lambda v: _is_num(v, 0, 1), "timestamp": _TIME,
                     "result": _pbq_result_ok}, {"content_fingerprint": _FP})
def _scope_ok(v):
    try:
        resolve_scope(v)
        return True
    except SessionError:
        return False


SHORTFALL = ("dict", {"requested": _INT0, "available": _INT0, "held_for_spacing": _INT0, "eligible_pool": _INT0,
                      "pbqs": _INT0, "message": _STR}, {})
DEVIATION = ("map", _STR, ("dict", {"target": _INT0, "selected": _INT0}, {}))
SETTINGS = ("dict", {"scope": _scope_ok,
                     "objectives": ("list", lambda v: _one_of(v, objective_order())),
                     "count": lambda v: _is_int(v, 1, MAX_COUNT), "difficulty": _opt(_STR), "include_pbqs": _BOOL,
                     "sampling": _in(SAMPLINGS), "feedback": _in(FEEDBACKS), "seed": _INT}, {})
SESSION = ("dict", {"schema": _INT, "session_id": _ID, "mode": _in(MODES),
                    "status": _in({"in_progress", "completed", "abandoned"}), "created_at": _TIME,
                    "settings": SETTINGS, "items": ("list", _DICT), "responses": ("map", _STR, _DICT)},
           {"shown": ("map", _STR, _TIME), "shortfall": _opt(SHORTFALL), "held_for_spacing": _INT0, "repeats": _INT0,
            "sampling_deviation": DEVIATION, "repeat_note": _opt(_STR), "started_at": _TIME,
            "accepted_shortfall": _BOOL, "ended_at": _TIME})
REMEDIATION = ("dict", {"concept_id": _ID, "level": _in(LEVELS), "question_id": _ID}, {})
CURRENT = ("dict", {"question_id": _ID, "role": _in(("progression", "remediation")), "level": _in(LEVELS),
                    "attempt_id": _ID, "concept_id": _ID},  # MODES4-01: answer processing needs concept_id
           {"remediation_for": _opt(REMEDIATION), "content_fingerprint": _FP,
            "shown_at": _opt(_TIME)})
LOG_ENTRY = ("dict", {}, {"question_id": _STR, "concept_id": _opt(_STR), "level": _in(LEVELS),
                          "role": _in(("progression", "remediation")), "correct": _BOOL, "confidence": _opt(_CONF),
                          "event": _STR, "note": _STR})
SEQ_ROW = ("dict", {"level": _in(LEVELS)},
           {"lesson_read": _BOOL, "correct_at_level": lambda v: _is_int(v, 0, LEVEL_TARGET - 1), "answered": _INT0,
            "complete": _BOOL,
            "pending_remediation": _opt(REMEDIATION), "current": _opt(CURRENT), "log": ("list", LOG_ENTRY)})


def _check(value, spec, where="record"):
    """None when `value` matches `spec`, else a short problem naming the field. Never raises."""
    try:
        if callable(spec):
            return None if spec(value) else f"invalid {where}"
        tag = spec[0]
        if tag == "opt":
            return None if value is None else _check(value, spec[1], where)
        if tag == "list":
            if not isinstance(value, list):
                return f"{where} is not a list"
            for i, v in enumerate(value):
                problem = _check(v, spec[1], f"{where}[{i}]")
                if problem:
                    return problem
            return None
        if tag == "map":
            if not isinstance(value, dict):
                return f"{where} is not an object"
            for k, v in value.items():
                problem = _check(k, spec[1], f"{where} key") or _check(v, spec[2], f"{where}.{k}")
                if problem:
                    return problem
            return None
        required, optional = spec[1], spec[2]
        if not isinstance(value, dict):
            return f"{where} is not an object"
        unknown = sorted(set(value) - set(required) - set(optional), key=str)
        if unknown:
            return f"{where} has unknown field {unknown[0]!r}"
        for k, sub in required.items():
            if k not in value:
                return f"{where} is missing {k}"
            problem = _check(value[k], sub, f"{where}.{k}" if where != "record" else k)
            if problem:
                return problem
        for k, sub in optional.items():
            if k in value:
                problem = _check(value[k], sub, f"{where}.{k}" if where != "record" else k)
                if problem:
                    return problem
        return None
    except Exception as exc:  # noqa: BLE001  any unexpected structure is a problem, never a crash
        return f"unexpected structure in {where} ({type(exc).__name__})"


def _session_problem(state):
    """Why a stored session cannot be used, or None (the shared schema plus cross-field checks)."""
    problem = _check(state, SESSION, "session")
    if problem:
        return problem
    n = len(state["items"])
    for i, it in enumerate(state["items"]):
        problem = _check(it, ITEM_MCQ if it.get("kind") == "mcq" else ITEM_PBQ, f"item {i + 1}")
        if problem:
            return problem
    for k, resp in state["responses"].items():
        if not _index_key(k, n):
            return f"invalid response key {k!r}"
        problem = _check(resp, RESP_MCQ if state["items"][int(k)]["kind"] == "mcq" else RESP_PBQ,
                         f"response {int(k) + 1}")
        if problem:
            return problem
    if not all(_index_key(k, n) for k in state.get("shown", {})):
        return "invalid shown key"
    return _session_semantics(state)


def _session_semantics(state):
    """MODES4-01: cross-field consistency of a schema-valid session (every value scoring, serving, recording and
    the review renderers rely on)."""
    items, settings = state["items"], state["settings"]
    if not items:
        return "no items"
    if len(items) > settings["count"]:
        return "more items than requested"
    if len({it["attempt_id"] for it in items}) != len(items) or len({it["id"] for it in items}) != len(items):
        return "duplicate item or attempt id"
    if (state["status"] == "in_progress") == ("ended_at" in state):
        return "status and ended_at disagree"
    for i, it in enumerate(items):
        if it["kind"] == "mcq":
            if it["domain"] != domain_of(it["objective_id"]) or it["concept_id"].split("-")[0] != it["objective_id"]:
                return f"item {i + 1}: objective, domain and concept disagree"
        elif not it["objective_ids"] or not all(_one_of(o, objective_order()) for o in it["objective_ids"]) \
                or it["domain"] != domain_of(it["objective_ids"][0]):
            return f"item {i + 1}: PBQ objectives and domain disagree"
    by_id = ws.questions_by_id()
    for k, resp in state["responses"].items():
        it = items[int(k)]
        if it["kind"] == "mcq":
            q = by_id.get(it["id"])
            if q is not None and resp.get("content_fingerprint") == evidence.content_fingerprint(q):
                # the version answered is the current one: the saved verdict must match its key
                if resp["answer"] > len(q.options) or resp["correct"] != (resp["answer"] == q.correct_answer):
                    return f"response {int(k) + 1}: verdict does not match the answered version"
        else:
            r = resp["result"]
            if r["pbq_id"] != it["id"] or abs(r["score"] - resp["score"]) > 1e-9 or abs(r["max"] - resp["max"]) > 1e-9 \
                    or abs(r["fraction"] - resp["fraction"]) > 1e-9:
                return f"response {int(k) + 1}: PBQ score disagrees with its saved result"
    return None


def _doc_problem(doc, key):
    """The whole document: every session / Sequential row and every pending exposure row."""
    try:
        if not isinstance(doc, dict):
            return "not an object"
        allowed = {"schema", key, "pending_exposures"} | ({"current"} if key == "objectives" else set())
        unknown = sorted(set(doc) - allowed, key=str)
        if unknown:
            return f"unknown top-level field {unknown[0]!r}"
        if "schema" in doc and not _is_int(doc["schema"]):
            return "invalid schema"
        problem = _check(doc.get("pending_exposures", []), ("list", PENDING_ROW), "pending_exposures")
        if problem:
            return problem
        if not isinstance(doc.get(key), dict):
            return f"no saved {key}"
        if key == "sessions":
            for mode, state in doc["sessions"].items():
                if not _one_of(mode, MODES):
                    return f"unknown mode {mode!r}"
                problem = _session_problem(state)
                if problem:
                    return f"{mode}: {problem}"
                if state["mode"] != mode:
                    return f"{mode}: mode mismatch"
            return None
        if doc.get("current") is not None and not _one_of(doc["current"], objective_order()):
            return "unknown current objective"
        for oid, row in doc["objectives"].items():
            if not _one_of(oid, objective_order()):
                return f"unknown objective {oid!r}"
            problem = _check(row, SEQ_ROW, oid)
            if problem:
                return problem
            cur = row.get("current")
            if cur and cur["concept_id"].split("-")[0] != oid:
                return f"{oid}: current item belongs to another objective"
            if row.get("complete") and row["level"] != LEVELS[-1]:
                return f"{oid}: complete before the last level"
        return None
    except Exception as exc:  # noqa: BLE001
        return f"unexpected structure ({type(exc).__name__})"


def load_session(mode, path=None):
    """The stored session of `mode` (in progress, completed or abandoned), or None."""
    if not _one_of(mode, MODES):
        raise SessionError(f"Unknown mode {mode!r}.")
    state = _read_doc(path or sessions_path(), "sessions")["sessions"].get(mode)
    if state is None:
        return None
    problem = _session_problem(state)
    if problem:
        raise SessionError(f"The saved {MODE_TITLES[mode]} session cannot be resumed ({problem}). The file "
                           f"{Path(path or sessions_path())} was left untouched; discard it to start again.")
    return state


def start_session(state, accept_shortfall=False, replace=False, path=None):
    """Persist a planned session as the mode's one in-progress session. Raises ShortfallError when the plan is
    short and the learner has not accepted the shorter session, SessionError for an empty plan or when another
    session of the mode is still in progress (unless replace=True, which abandons it)."""
    if not isinstance(state, dict) or state.get("status") != "planned" or not _one_of(state.get("mode"), MODES):
        raise SessionError("Only a planned session from build_session can be started.")
    if not state["items"]:
        raise SessionError(state["shortfall"]["message"] if state.get("shortfall") else "The session has no items.")
    if state.get("shortfall") and not accept_shortfall:
        raise ShortfallError(state["shortfall"])
    path = Path(path or sessions_path())
    pending = []
    with history.locked(path):
        doc = _read_doc(path, "sessions")
        old = doc["sessions"].get(state["mode"])
        if old is not None and _session_problem(old) and not replace:
            raise SessionError(f"The saved {MODE_TITLES[state['mode']]} session is malformed "
                               f"({_session_problem(old)}); it was left untouched. Discard it to start again.")
        if isinstance(old, dict) and old.get("status") == "in_progress" and not replace:
            raise SessionError(f"A {MODE_TITLES[state['mode']]} session is already in progress; resume or abandon "
                               "it first.")
        if isinstance(old, dict) and old.get("status") == "in_progress" and not _session_problem(old):
            pending = _end_exposures(old, reveal_all=False, why="replaced")
        started = {**state, "status": "in_progress", "started_at": datetime.now(timezone.utc).isoformat(),
                   "accepted_shortfall": bool(state.get("shortfall"))}
        doc["sessions"][state["mode"]] = started
        doc["pending_exposures"] = doc.get("pending_exposures", []) + pending  # MODES2-01: same atomic write
        _write_doc(path, doc)
    if pending:
        flush_pending(path, "sessions")
    return started


def _update_session(mode, session_id, change, path=None):
    """Re-read under the lock, apply change(state) -> state to the session with this id, write. Returns it."""
    path = Path(path or sessions_path())
    with history.locked(path):
        doc = _read_doc(path, "sessions")
        state = doc["sessions"].get(mode)
        if not isinstance(state, dict) or state.get("session_id") != session_id:
            raise SessionError("This session is no longer the saved one (it was replaced or abandoned in another "
                               "tab). Nothing was changed.")
        problem = _session_problem(state)
        if problem:
            raise SessionError(f"The saved session cannot be updated ({problem}); it was left untouched.")
        state = change(state)
        rows = state.pop("_pending_rows", None) if isinstance(state, dict) else None
        problem = _session_problem(state)
        if problem:  # never persist a state the service itself would refuse
            raise SessionError(f"Refusing to save an invalid session ({problem}).")
        doc["sessions"][mode] = state
        if rows:  # MODES2-01: the exposure rows are committed WITH the terminal state, never after it
            doc["pending_exposures"] = doc.get("pending_exposures", []) + rows
        _write_doc(path, doc)
    return state


def _end_exposures(state, reveal_all, why):
    """MODES1-01: exposure-ledger rows for items SHOWN or REVEALED without a recorded answer when a session ends.
    reveal_all (finish: the answer review shows the key of every unanswered MCQ) ledgers every unanswered MCQ plus
    every shown unanswered PBQ; otherwise (abandon / replace) only the shown unanswered items. Answered items need no
    row (their attempt is the exposure). The rows are stamped at the end of the session, i.e. after every answer in
    it, so they can never turn the learner's own first answer into a revealed repeat."""
    when = datetime.now(timezone.utc).isoformat()
    shown = state.get("shown") or {}
    rows = []
    for i, it in enumerate(state["items"]):
        answered = str(i) in state["responses"]
        # MODES4-02: finishing reveals EVERY key in the review, so answered items get a reveal-time row too (it is
        # stamped after the answer, so the answer itself stays eligible); abandon/replace reveal nothing, so only
        # shown unanswered items are recorded there
        if reveal_all or (str(i) in shown and not answered):
            rows.append(_ledger_row(f"{state['mode']}_{why}", state["session_id"], i, it["id"], it["kind"], when))
    return rows


def _end_session(mode, session_id, status, path=None):
    def change(state):
        if state["status"] != "in_progress":
            return state
        rows = _end_exposures(state, reveal_all=status == "completed",
                              why="review" if status == "completed" else "abandoned")
        return {**state, "status": status, "ended_at": datetime.now(timezone.utc).isoformat(), "_pending_rows": rows}
    state = _update_session(mode, session_id, change, path)
    # after the lock is released (the ledger shares it); a failure raises and the rows stay pending (MODES2-01)
    flush_pending(path or sessions_path(), "sessions")
    return state


def abandon_session(mode, session_id, path=None):
    """Mark the session abandoned (answers already saved stay in study history, as always). Items shown but not
    answered are written to the exposure ledger (MODES1-01)."""
    return _end_session(mode, session_id, "abandoned", path)


def finish_session(mode, session_id, path=None):
    """Complete the session. The results show the key and explanations of every item, so every unanswered MCQ
    (and every shown unanswered PBQ) is written to the exposure ledger before the review can be displayed."""
    return _end_session(mode, session_id, "completed", path)


def mark_shown(state, index, path=None):
    """Record that item `index` is on screen (first time only), so an unanswered showing leaves an exposure trail
    when the session ends and other modes treat the item as seen meanwhile (MODES1-01). Returns the state."""
    if not _is_int(index, 0, len(state["items"]) - 1):
        raise SessionError("Invalid item.")
    if str(index) in (state.get("shown") or {}):
        return state

    def change(s):
        s.setdefault("shown", {}).setdefault(str(index), datetime.now(timezone.utc).isoformat())
        return s
    return _update_session(state["mode"], state["session_id"], change, path)


def open_showings(path=None, sequential=None):
    """{item_id: shown time} of items on screen in an OPEN session (in-progress fixed-form sessions' shown,
    unanswered items and every Sequential current item). Selection only (treated as seen); never evidence. A
    malformed session file raises SessionError (fail closed)."""
    out = {}
    doc = _read_doc(path or sessions_path(), "sessions")
    for mode, state in doc["sessions"].items():
        problem = "unknown mode" if mode not in MODES else _session_problem(state)
        if problem:  # fail closed: a damaged record could hide items on screen
            raise SessionError(f"A saved session ({mode!r}) is malformed ({problem}); the file was left untouched.")
        if state["status"] != "in_progress":
            continue
        for k, t in (state.get("shown") or {}).items():
            if k not in state["responses"]:
                out[state["items"][int(k)]["id"]] = learning.utc_time(t)
    for r in doc.get("pending_exposures", []):  # not yet in the ledger (MODES2-01): still "seen"
        out[r["item_id"]] = learning.utc_time(r["timestamp"])
    seq = load_sequential(sequential)
    for r in seq.get("pending_exposures", []):
        out[r["item_id"]] = learning.utc_time(r["timestamp"])
    for row in seq["objectives"].values():
        cur = row.get("current")
        if cur:
            out[cur["question_id"]] = learning.utc_time(cur.get("shown_at")) or datetime.now(timezone.utc)
    return out


# --------------------------------------------------------------------------- serving and answering

def serve_status(state, index, questions_by_id=None, pbqs=None, held=None):
    """("answered" | "ready" | "held" | "withdrawn", release_at or None) for item `index` at serving time."""
    it = state["items"][index]
    if str(index) in state["responses"]:
        return "answered", None
    if _revised(it, questions_by_id, pbqs):  # MODES1-02: never show or grade a version other than the planned one
        return "withdrawn", None
    if it["kind"] == "mcq":
        q = (questions_by_id or ws.questions_by_id()).get(it["id"])
        if q is None or not eligible_mcq(q):
            return "withdrawn", None
        if held is not None and held(q):
            return "held", getattr(held, "release_at", lambda _q: None)(q)
        return "ready", None
    p = (pbqs if pbqs is not None else load_pbqs()).get(it["id"])
    return ("ready", None) if p is not None and eligible_pbq(p) else ("withdrawn", None)


def _revised(item, questions_by_id=None, pbqs=None):
    """True when the bank's current version differs from the version planned/shown (or none was recorded: an older
    saved plan cannot prove which version was shown, so it fails closed)."""
    shown = item.get("content_fingerprint")
    if shown and item.get("kind") == "pbq":  # MODES8-01: content fingerprint (or a pre-MODES8-01 record's legacy one)
        p = (pbqs if pbqs is not None else load_pbqs()).get(item["id"])
        return p is None or shown not in evidence.pbq_fingerprints(p)
    return not shown or current_fingerprint(item, questions_by_id, pbqs) != shown


def holds_for(history_rows, now=None, exposures=None):
    """The shared mastery spacing hold over the full bank, with every exposure (ledger/mock included)."""
    now = _now(now)
    if exposures is None:
        exposures = ws.evidence_context(history_rows, now).exposures
    return mastery.spacing_holds(engine.QUESTIONS, history_rows, now, exposures=exposures)


def next_item(state, history_rows=None, now=None, exposures=None):
    """{"index", "status": "ready"} for the next item to serve, or {"index": None, "held": [...], "withdrawn": [...]}
    when nothing is servable now. Held items (spacing) are skipped, never served early, and explained."""
    hist = ws.read_history() if history_rows is None else history_rows
    held = holds_for(hist, now, exposures)
    by_id, pbqs = ws.questions_by_id(), load_pbqs()
    skipped_held, withdrawn = [], []
    for i in range(len(state["items"])):
        status, release = serve_status(state, i, by_id, pbqs, held)
        if status == "ready":
            return {"index": i, "status": "ready", "held": skipped_held, "withdrawn": withdrawn}
        if status == "held":
            skipped_held.append({"index": i, "id": state["items"][i]["id"],
                                 "release_at": release.isoformat() if release else None})
        elif status == "withdrawn":
            withdrawn.append(state["items"][i]["id"])
    return {"index": None, "status": "none", "held": skipped_held, "withdrawn": withdrawn}


def hold_explanation(held_rows):
    """Plain-language explanation of items skipped for spacing (never a judgement about the learner)."""
    if not held_rows:
        return None
    times = sorted(r["release_at"] for r in held_rows if r.get("release_at"))
    until = f" until {times[0][:16].replace('T', ' ')} UTC" if times else ""
    return (f"{len(held_rows)} item(s) are held for spacing{until}: another item of the same concept and level was "
            "just answered sure-correct, and mastery needs two different items answered at least 12 hours apart, "
            "so answering this one now would spend its first answer without spaced evidence (mastery policy "
            f"v{mastery.load_policy()['policy_version']}). This is a safeguard, not a sign of weakness.")


def _require_live(state, path=None):
    """The saved session must still be this in-progress one (not abandoned, finished or replaced in another tab),
    checked BEFORE anything is recorded."""
    if not isinstance(state, dict) or state.get("status") != "in_progress":
        raise SessionError("This session is not in progress.")
    saved = load_session(state.get("mode"), path)
    if not saved or saved.get("session_id") != state.get("session_id") or saved.get("status") != "in_progress":
        raise SessionError("This session is no longer the saved in-progress one (finished, abandoned or replaced "
                           "in another tab). Nothing was saved.")
    return saved


def answer_mcq(state, index, answer, confidence, path=None, history_path=None):
    """Record the learner's answer to MCQ item `index` once (web_service.record_attempt, idempotent on the item's
    attempt_id) and store it in the session. Returns (state, feedback dict, created)."""
    state = _require_live(state, path)  # the validated saved state, never the caller's copy (MODES1-04)
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(state["items"]):
        raise SessionError("Invalid item.")
    it = state["items"][index]
    if it["kind"] != "mcq":
        raise SessionError("This item is a PBQ.")
    q = ws.questions_by_id().get(it["id"])
    if q is None or not eligible_mcq(q):
        raise SessionError(f"{it['id']} is no longer an eligible reviewed item; it is skipped and not recorded.")
    if str(index) in state["responses"]:
        # round 5: feedback only through the reveal gate (it refuses end-feedback sessions and revised items, and
        # records the reveal before returning anything)
        from security_plus_engine import reveal_gate
        return state, reveal_gate.session_item_feedback(state["mode"], state["session_id"], index), False
    if _revised(it):  # MODES1-02: the answer was given to another version; grade nothing, record nothing
        raise SessionError(f"{it['id']} was revised after it was shown, so this answer was not graded or recorded; "
                           "the item is skipped.")
    # MODES4-01: the response is built and validated BEFORE anything is written (all-or-nothing)
    if not _is_int(answer, 1, len(q.options)) or confidence not in ws.CONFIDENCE_LABELS:
        raise SessionError(f"Answer must be 1-{len(q.options)} with a confidence (sure, unsure or guess).")
    probe = {"answer": answer, "confidence": confidence, "correct": answer == q.correct_answer,
             "timestamp": datetime.now(timezone.utc).isoformat(), "content_fingerprint": evidence.content_fingerprint(q)}
    _ensure_valid_after(state, lambda s: s["responses"].__setitem__(str(index), probe))
    from security_plus_engine import reveal_gate
    payload = reveal_gate._prepare_question(q, answer) if state["settings"]["feedback"] == "immediate" else None
    record, created = ws.record_attempt(q, answer, confidence, it["attempt_id"], path=history_path,
                                        extras={"source": state["mode"], "session_id": state["session_id"]})
    _wrote()
    response = {"answer": record["answer"], "confidence": record["confidence"], "correct": record["correct"] is True,
                "timestamp": record["timestamp"], "content_fingerprint": record.get("content_fingerprint")}

    def change(s):
        if s["status"] != "in_progress":
            raise SessionError("This session was ended in another tab; the answer is saved in study history.")
        if str(index) not in s["responses"]:
            s["responses"][str(index)] = response
        return s
    state = _update_session(state["mode"], state["session_id"], change, path)
    return state, _commit_reveal(state, index, it, payload), created


def _commit_reveal(state, index, it, payload):
    """Round 6 (MODES6-06): the feedback was built in memory BEFORE the attempt and session were written; now the
    reveal is recorded and the prepared payload returned. A reveal failure says truthfully that the answer was
    saved (nothing is revealed)."""
    if payload is None:
        return None
    from security_plus_engine import reveal_gate
    try:
        # round 12a (MODES11-02): the immediate reveal names the answer it reveals and the version answered
        reveal_gate.record_reveal(f"{state['mode']}_immediate", state["session_id"],
                                  [(index, it["id"], it["kind"], _answered_attempt(state, index),
                                    (state["responses"].get(str(index)) or {}).get("content_fingerprint")
                                    or it.get("content_fingerprint"))], reveal_kind="immediate")
    except (SessionError, history.HistoryFormatError, OSError) as exc:
        raise SessionError(f"Your answer was saved, but its feedback is withheld because the reveal could not be "
                           f"recorded ({exc}).", wrote=True) from exc
    return payload


def _ensure_valid_after(state, mutate):
    """MODES4-01: apply `mutate` to a copy of the saved state and refuse (SessionError, nothing written) unless the
    result passes the schema. Used before any history write so processing is all-or-nothing."""
    import copy
    trial = copy.deepcopy(state)
    mutate(trial)
    problem = _session_problem(trial)
    if problem:
        raise SessionError(f"This answer cannot be saved consistently ({problem}); nothing was recorded.")


def answer_pbq(state, index, responses, confidence, path=None, pbq_history_path=None):
    """Grade and record PBQ item `index` once (web_service.record_attempt_pbq, mode "practice"). Blank responses are
    refused (never graded or saved). Returns (state, grade result, created)."""
    from security_plus_engine import pbq as pbq_engine
    state = _require_live(state, path)  # the validated saved state, never the caller's copy (MODES1-04)
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(state["items"]):
        raise SessionError("Invalid item.")
    it = state["items"][index]
    if it["kind"] != "pbq":
        raise SessionError("This item is not a PBQ.")
    p = load_pbqs().get(it["id"])
    if p is None or not eligible_pbq(p):
        raise SessionError(f"{it['id']} is no longer an eligible reviewed PBQ; it is skipped and not recorded.")
    if str(index) in state["responses"]:
        # MODES5-02 (round 5): the re-answer path goes through the reveal gate like the MCQ one (deferred feedback
        # refused, reveal recorded before the saved solution is returned)
        from security_plus_engine import reveal_gate
        return state, reveal_gate.session_item_feedback(state["mode"], state["session_id"], index), False
    if _revised(it):  # MODES1-02
        raise SessionError(f"{it['id']} was revised after it was shown, so it was not graded or recorded; the item is "
                           "skipped.")
    if pbq_engine.is_blank_response(responses):
        raise SessionError("Nothing has been entered yet. A blank PBQ is not graded or saved.")
    if confidence not in ws.CONFIDENCE_LABELS:
        raise SessionError("Choose a confidence before submitting.")
    result = pbq_engine.grade(p, responses)
    stored = {"confidence": confidence, "score": result["score"], "max": result["max"],
              "fraction": result["fraction"], "timestamp": datetime.now(timezone.utc).isoformat(), "result": result}
    _ensure_valid_after(state, lambda s: s["responses"].__setitem__(str(index), stored))  # MODES4-01: before writing
    from security_plus_engine import reveal_gate
    payload = reveal_gate._prepare_pbq(result) if state["settings"]["feedback"] == "immediate" else None
    record, created = ws.record_pbq_attempt(p, result, confidence, it["attempt_id"], path=pbq_history_path,
                                            shown_at=(state.get("shown") or {}).get(str(index)),
                                            content_fingerprint=it.get("content_fingerprint"),
                                            responses=responses if isinstance(responses, dict) else None)
    _wrote()
    stored = {**stored, "timestamp": record["timestamp"]}

    def change(s):
        if s["status"] != "in_progress":
            raise SessionError("This session was ended in another tab; the PBQ attempt is saved in PBQ history.")
        if str(index) not in s["responses"]:
            s["responses"][str(index)] = stored
        return s
    state = _update_session(state["mode"], state["session_id"], change, path)
    return state, _commit_reveal(state, index, it, payload), created


# --------------------------------------------------------------------------- scoring and review

def _acc(row):
    row["accuracy"] = round(row["correct"] / row["answered"] * 100, 1) if row["answered"] else None
    return row


def review_ref(item_id, objective_id, concept_id, saved_fingerprint, chosen, confidence, saved_correct, answered,
               kind="mcq"):
    """Round 6 (MODES6-04): a VERDICT-ONLY review reference: what was saved, never the key or any explanation.
    Only the reveal gate turns references into displayable rows (reveal_gate._review_rows), after checking the version
    and recording the reveal."""
    return {"kind": kind, "id": item_id, "objective_id": objective_id, "concept_id": concept_id,
            "answered": bool(answered), "chosen": chosen if answered else None, "confidence": confidence,
            "correct": bool(saved_correct) if answered else None, "saved_fingerprint": saved_fingerprint}


def _weak(by_concept, sure_wrong, names=None):
    names = names or {}
    return sorted(({"concept_id": cid, "name": row.get("name") or names.get(cid), "answered": row["answered"],
                    "correct": row["correct"], "accuracy": row["accuracy"], "sure_but_wrong": sure_wrong.get(cid, 0)}
                   for cid, row in by_concept.items() if row["answered"]
                   and (row["accuracy"] < WEAK_ACCURACY or sure_wrong.get(cid))),
                  key=lambda r: (r["accuracy"], -r["sure_but_wrong"], r["concept_id"]))


def score_session(state, questions_by_id=None, pbqs=None):
    """Results of a session derived ONLY from what was saved (repair round 3, MODES3-01): each item's saved
    objective/domain/concept and each response's saved verdict, confidence and fingerprint. Overall, per-domain,
    per-objective and per-concept accuracy and the weak concepts therefore never change when the bank changes.
    Round 6 (MODES6-04): the "review" holds VERDICT-ONLY references (review_ref): no key, no explanation, no PBQ
    solution. Displayable review rows come only from reveal_gate.session_review. Unanswered items are neither right
    nor wrong."""
    if state.get("session_id") in pending_items():  # MODES2-01: never reveal keys before their exposure is recorded
        raise SessionError("The exposure record of this session has not been written yet, so the results (which "
                           "reveal the answers) are withheld. It is retried automatically; check that the exposure "
                           "ledger is writable.")
    problem = _session_problem(state)
    if problem:
        raise SessionError(f"The session cannot be scored ({problem}).")
    by_id = questions_by_id or ws.questions_by_id()
    pbqs = load_pbqs() if pbqs is None else pbqs
    blueprint = curriculum.load_blueprint()
    names = {cid: name for o in blueprint.values() for cid, name in o["concepts"].items()}
    blank = lambda: {"answered": 0, "correct": 0, "planned": 0}  # noqa: E731
    overall, by_domain, by_objective, by_concept = blank(), {}, {}, {}
    pbq_part = {"items": 0, "answered": 0, "points": 0.0, "max": 0.0}
    review, sure_wrong = [], {}
    for i, it in enumerate(state["items"]):
        resp = state["responses"].get(str(i))
        if it["kind"] == "pbq":
            pbq_part["items"] += 1
            p = pbqs.get(it["id"])
            row = {"kind": "pbq", "id": it["id"], "index": i, "title": it.get("title") or (p or {}).get("title"),
                   "objective_ids": it.get("objective_ids", []), "answered": resp is not None}
            if resp:  # the saved points only; the saved grade (solutions) is attached by the reveal gate
                pbq_part["answered"] += 1
                pbq_part["points"] += resp["score"]
                pbq_part["max"] += resp["max"]
                row.update(score=resp["score"], max=resp["max"], fraction=resp["fraction"],
                           confidence=resp["confidence"])
            review.append(row)
            continue
        cells = [overall, by_domain.setdefault(it["domain"], blank()),
                 by_objective.setdefault(it["objective_id"], blank()),
                 by_concept.setdefault(it["concept_id"], {**blank(), "name": names.get(it["concept_id"])})]
        for c in cells:
            c["planned"] += 1
        review.append(review_ref(it["id"], it["objective_id"], it["concept_id"],
                                 (resp or {}).get("content_fingerprint") if resp else it.get("content_fingerprint"),
                                 resp["answer"] if resp else None, resp["confidence"] if resp else None,
                                 resp["correct"] if resp else None, resp is not None))
        if not resp:
            continue
        for c in cells:
            c["answered"] += 1
            c["correct"] += resp["correct"]
        if not resp["correct"] and resp["confidence"] == "sure":
            sure_wrong[it["concept_id"]] = sure_wrong.get(it["concept_id"], 0) + 1
    for d in (by_domain, by_objective, by_concept):
        for row in d.values():
            _acc(row)
    _acc(overall)
    pbq_part["percent"] = round(pbq_part["points"] / pbq_part["max"] * 100, 1) if pbq_part["max"] else None
    order = {o: n for n, o in enumerate(objective_order())}
    return {"session_id": state["session_id"], "mode": state["mode"], "status": state["status"],
            "planned": len(state["items"]), "answered": overall["answered"] + pbq_part["answered"],
            "overall": overall, "pbq": pbq_part,
            "by_domain": dict(sorted(by_domain.items())),
            "by_objective": dict(sorted(by_objective.items(), key=lambda kv: order.get(kv[0], 99))),
            "by_concept": dict(sorted(by_concept.items())), "weak_concepts": _weak(by_concept, sure_wrong),
            "review": review,
            "withheld": sum(1 for r in review if r.get("withheld")),
            "note": "Session accuracy is a practice result, not a CompTIA score or a mastery judgement. Mastery "
                    "(Objective Mastery page) uses only first-time and spaced evidence under the shared rule."}


# --------------------------------------------------------------------------- Sequential Learning

def _level_of(q):
    """The REVIEWED evidence level of q, or None when the item has no reviewed level (never a label guess)."""
    level, basis = evidence.cognitive_level(q)
    return level if basis == "evidence_level" else None


def _fresh_objective():
    return {"lesson_read": False, "level": LEVELS[0], "correct_at_level": 0, "answered": 0, "complete": False,
            "pending_remediation": None, "current": None, "log": []}


ROLES = ("progression", "remediation")
def _sequential_row_problem(row):
    """A Sequential row against the shared schema (SEQ_ROW)."""
    return _check(row, SEQ_ROW, "row")


def load_sequential(path=None):
    doc = _read_doc(path or sequential_path(), "objectives")
    order = objective_order()
    if doc.get("current") is not None and not _one_of(doc.get("current"), order):
        raise SessionError(f"Saved Sequential Learning progress names an unknown current objective; the file "
                           f"{Path(path or sequential_path())} was left untouched.")
    if doc.get("current") is None:
        doc["current"] = order[0]
    for oid, row in doc["objectives"].items():
        problem = "unknown objective" if oid not in order else _sequential_row_problem(row)
        if problem:
            raise SessionError(f"Saved Sequential Learning progress for {oid!r} is malformed ({problem}); the file "
                               f"{Path(path or sequential_path())} was left untouched.")
    return doc


def objective_state(doc, objective_id):
    return {**_fresh_objective(), **doc["objectives"].get(objective_id, {})}


def _update_sequential(change, path=None):
    path = Path(path or sequential_path())
    with history.locked(path):
        doc = load_sequential(path)
        result = change(doc)
        for oid, row in doc["objectives"].items():
            if _sequential_row_problem(row):
                raise SessionError(f"Refusing to save invalid Sequential Learning progress for {oid}.")
        _write_doc(path, doc)
    return doc, result


def sequential_goto(objective_id, path=None):
    """Revisit an earlier objective or skip ahead (its own saved level is kept)."""
    if objective_id not in objective_order():
        raise SessionError(f"Unknown objective {objective_id!r}.")

    def change(doc):
        doc["current"] = objective_id
    return _update_sequential(change, path)[0]


def sequential_mark_lesson(objective_id, path=None):
    if objective_id not in objective_order():
        raise SessionError(f"Unknown objective {objective_id!r}.")

    def change(doc):
        row = objective_state(doc, objective_id)
        row["lesson_read"] = True
        doc["objectives"][objective_id] = row
        doc["current"] = objective_id
    return _update_sequential(change, path)[0]


def sequential_restart(objective_id, path=None):
    """Start the objective's level progression again (saved answers in study history are never touched)."""
    if objective_id not in objective_order():
        raise SessionError(f"Unknown objective {objective_id!r}.")

    out = {}

    def change(doc):
        cur = objective_state(doc, objective_id)["current"]
        if cur:  # MODES1-01: the dropped item was shown unanswered; MODES2-01: committed with the change
            doc["pending_exposures"] = doc.get("pending_exposures", []) + [_ledger_row(
                "sequential_restart", f"sequential:{objective_id}", 0, cur["question_id"], "mcq",
                datetime.now(timezone.utc).isoformat())]
        doc["objectives"][objective_id] = {**_fresh_objective(), "lesson_read": True}
    doc = _update_sequential(change, path)[0]
    flush_pending(path or sequential_path(), "objectives")
    return doc


def sequential_skip_level(objective_id, path=None):
    """Move on from the current level without meeting its target (e.g. everything there is held or exhausted)."""
    def change(doc):
        row = objective_state(doc, objective_id)
        _advance(row, note="skipped by the learner")
        doc["objectives"][objective_id] = row
    return _update_sequential(change, path)[0]


def _advance(row, note):
    i = LEVELS.index(row["level"])
    row["log"] = (row.get("log") or [])[-20:] + [{"level": row["level"], "event": "advance", "note": note}]
    row["correct_at_level"] = 0
    row["pending_remediation"] = None
    if i + 1 < len(LEVELS):
        row["level"] = LEVELS[i + 1]
    else:
        row["complete"] = True


def items_of_objective(objective_id):
    """Eligible (reviewed, non-retired) assessment items of one objective."""
    return [q for q in engine.QUESTIONS if eligible_mcq(q) and q.objective_id == objective_id]


def _candidates(objective_id, level=None, concept_id=None, below=None):
    out = []
    for q in engine.QUESTIONS:
        if not eligible_mcq(q) or q.objective_id != objective_id:
            continue
        if concept_id is not None and q.concept_id != concept_id:
            continue
        lv = _level_of(q)
        if lv is None:
            continue
        if level is not None and lv != level:
            continue
        if below is not None and LEVELS.index(lv) >= LEVELS.index(below):
            continue
        out.append(q)
    return out


def _pick(cands, exposures, held, answered_concepts, prefer_level_desc=False):
    """Unseen, not held: fewest answers on its concept in this run, then (remediation) the highest level below the
    miss, then question ID. Returns (question or None, held rows)."""
    unseen = [q for q in cands if q.question_id not in exposures]
    held_rows, ok = [], []
    for q in unseen:
        if held(q):
            r = getattr(held, "release_at", lambda _q: None)(q)
            held_rows.append({"id": q.question_id, "release_at": r.isoformat() if r else None})
        else:
            ok.append(q)
    if not ok:
        return None, held_rows
    ok.sort(key=lambda q: ((-LEVELS.index(_level_of(q))) if prefer_level_desc else 0,
                           answered_concepts.get(q.concept_id, 0), q.question_id))
    return ok[0], held_rows


def sequential_next(objective_id, history_rows=None, now=None, exposures=None, path=None):
    """What Sequential Learning shows next for `objective_id` (read only; nothing is written):
      {"kind": "lesson"}                                    the lesson must be read first
      {"kind": "question", "question_id", "role", "level"}  role "progression" or "remediation"
      {"kind": "hold", "held": [...], "explanation"}        every unseen item at the level is held for spacing
      {"kind": "exhausted", "explanation"}                  no unseen reviewed item left at the level
      {"kind": "complete"}                                  all four levels done
    A remediation step comes after a wrong answer: an unseen item of the same concept at a LOWER reviewed level
    (or, when nothing easier exists, another unseen item of the same concept at the same level)."""
    if objective_id not in objective_order():
        raise SessionError(f"Unknown objective {objective_id!r}.")
    now = _now(now)
    doc = load_sequential(path)
    row = objective_state(doc, objective_id)
    if not row["lesson_read"]:
        return {"kind": "lesson", "objective_id": objective_id}
    if row["complete"] and not row["current"]:
        return {"kind": "complete", "objective_id": objective_id}
    hist = ws.read_history() if history_rows is None else history_rows
    if exposures is None:
        exposures = ws.evidence_context(hist, now).exposures
    held = mastery.spacing_holds(engine.QUESTIONS, hist, now, exposures=exposures)
    if row["current"]:  # MODES1-03: a saved item is re-checked before EVERY display
        cur = row["current"]
        problem = current_problem(cur, held)
        if problem:
            return {"kind": "dropped", "objective_id": objective_id, **problem,
                    "question_id": cur["question_id"], "attempt_id": cur["attempt_id"]}
        return {"kind": "question", **cur}
    exposures = dict(exposures)
    for ident, t in open_showings(sequential=path).items():  # shown in an open session: seen (selection only)
        exposures.setdefault(ident, [t])
    answered = {}
    for entry in row.get("log") or []:
        if entry.get("concept_id"):
            answered[entry["concept_id"]] = answered.get(entry["concept_id"], 0) + 1
    note = None
    pending = row["pending_remediation"]
    if pending:
        q, held_rows = _pick(_candidates(objective_id, concept_id=pending["concept_id"], below=pending["level"]),
                             exposures, held, answered, prefer_level_desc=True)
        if q is not None:
            return {"kind": "question", "question_id": q.question_id, "role": "remediation", "level": _level_of(q),
                    "concept_id": q.concept_id, "remediation_for": pending}
        if not held_rows:  # nothing easier exists (e.g. a foundational miss): another item at the same level
            q, held_rows = _pick(_candidates(objective_id, level=pending["level"], concept_id=pending["concept_id"]),
                                 exposures, held, answered)
            if q is not None:
                return {"kind": "question", "question_id": q.question_id, "role": "remediation",
                        "level": pending["level"], "concept_id": q.concept_id, "remediation_for": pending,
                        "note": f"No easier level exists for {pending['concept_id']}, so this is another "
                                f"{pending['level']} item on the same concept."}
        why = (hold_explanation(held_rows) if held_rows else
               f"no other unseen reviewed item of {pending['concept_id']} exists at or below the "
               f"{pending['level']} level")
        note = f"No easier remediation item is available ({why}); re-read the lesson section shown with the " \
               "explanation, then continue at this level."
    level = row["level"]
    q, held_rows = _pick(_candidates(objective_id, level=level), exposures, held, answered)
    if q is not None:
        return {"kind": "question", "question_id": q.question_id, "role": "progression", "level": level,
                "concept_id": q.concept_id, "note": note,
                "hold_note": hold_explanation(held_rows) if held_rows else None}
    if held_rows:
        return {"kind": "hold", "objective_id": objective_id, "level": level, "held": held_rows, "note": note,
                "explanation": hold_explanation(held_rows) + " Come back after the release time, or skip ahead to "
                               "the next level."}
    return {"kind": "exhausted", "objective_id": objective_id, "level": level, "note": note,
            "explanation": f"No unseen reviewed {level} item is left in objective {objective_id} "
                           f"({row['correct_at_level']} of {LEVEL_TARGET} correct at this level). Repeating seen "
                           "items here would not add evidence, so move on to the next level."}


def current_problem(cur, held=None):
    """Why a saved Sequential item may not be shown or graded now (MODES1-02/03), or None:
    {"reason": "withdrawn" | "revised" | "held", "explanation", "release_at"}."""
    q = ws.questions_by_id().get(cur["question_id"])
    if q is None or not eligible_mcq(q):
        return {"reason": "withdrawn", "release_at": None,
                "explanation": f"{cur['question_id']} is no longer an eligible reviewed item (retired, unreviewed or "
                               "removed), so it is not shown; the next item is chosen instead."}
    if not cur.get("content_fingerprint") or evidence.content_fingerprint(q) != cur["content_fingerprint"]:
        return {"reason": "revised", "release_at": None,
                "explanation": f"{cur['question_id']} was revised after it was shown (or the version shown is "
                               "unknown), so it is not graded; the next item is chosen instead."}
    if held is not None and held(q):
        release = getattr(held, "release_at", lambda _q: None)(q)
        return {"reason": "held", "release_at": release.isoformat() if release else None,
                "explanation": hold_explanation([{"release_at": release.isoformat() if release else None}])
                + " The saved item is set aside; another one is chosen."}
    return None


def sequential_drop(objective_id, attempt_id, reason, path=None):
    """Set aside the saved current item (it was withdrawn, revised or became held). It was shown unanswered, so it
    is written to the exposure ledger (MODES1-01); a pending remediation stays pending."""
    out = {}

    def change(doc):
        row = objective_state(doc, objective_id)
        cur = row["current"]
        if cur and cur.get("attempt_id") == attempt_id:
            doc["pending_exposures"] = doc.get("pending_exposures", []) + [_ledger_row(
                f"sequential_{reason}", f"sequential:{objective_id}", 0, cur["question_id"], "mcq",
                datetime.now(timezone.utc).isoformat())]  # MODES2-01: committed with the change
            row["current"] = None
            doc["objectives"][objective_id] = row
    doc = _update_sequential(change, path)[0]
    flush_pending(path or sequential_path(), "objectives")
    return doc


def sequential_serve(objective_id, step, path=None):
    """Remember the served question (with a fresh attempt_id) so a refresh or restart resumes the same item."""
    if step.get("kind") != "question":
        raise SessionError("Only a question step can be served.")

    def change(doc):
        row = objective_state(doc, objective_id)
        if not row["current"]:
            q = ws.questions_by_id().get(step["question_id"])
            if q is None or not eligible_mcq(q):
                raise SessionError(f"{step['question_id']} is not an eligible reviewed item.")
            row["current"] = {"question_id": step["question_id"], "role": step["role"], "level": step["level"],
                              "concept_id": step.get("concept_id"), "attempt_id": ws.new_attempt_id(),
                              "remediation_for": step.get("remediation_for"),
                              # MODES1-02: the version shown, checked again before grading
                              "content_fingerprint": evidence.content_fingerprint(q),
                              "shown_at": datetime.now(timezone.utc).isoformat()}
            if step["role"] == "progression":  # no easier item was available: the note was shown, move on
                row["pending_remediation"] = None
            doc["objectives"][objective_id] = row
        return row["current"]
    return _update_sequential(change, path)[1]


def _apply_answer(doc, objective_id, attempt_id, correct, confidence):
    """The progression update for an answer to the current item (pure; mutates `doc`). Returns the note, or None
    when the item was already processed."""
    row = objective_state(doc, objective_id)
    if not row["current"] or row["current"].get("attempt_id") != attempt_id:
        return None
    cur = row["current"]
    row["answered"] += 1
    row["log"] = (row.get("log") or [])[-200:] + [{"question_id": cur["question_id"], "concept_id": cur["concept_id"],
                                                   "level": cur["level"], "role": cur["role"], "correct": correct,
                                                   "confidence": confidence}]
    row["current"] = None
    if cur["role"] == "remediation":
        row["pending_remediation"] = None
        msg = "Remediation answered" + (" correctly" if correct else "") + f"; back to the {row['level']} level."
    elif correct and confidence != "guess":
        row["correct_at_level"] += 1
        if row["correct_at_level"] >= LEVEL_TARGET:
            done = row["level"]
            _advance(row, note=f"{LEVEL_TARGET} correct")
            msg = "Objective complete: all four levels done." if row["complete"] else \
                f"{done.capitalize()} level done; moving up to {row['level']}."
        else:
            msg = f"{row['correct_at_level']} of {LEVEL_TARGET} correct at the {row['level']} level."
    elif not correct:
        row["pending_remediation"] = {"concept_id": cur["concept_id"], "level": cur["level"],
                                      "question_id": cur["question_id"]}
        msg = ("Not quite. Read the explanation of the key and every distractor; next comes an easier item "
               f"on the same concept ({cur['concept_id']}; another item at this level if nothing easier "
               f"exists) before the {row['level']} level continues.")
    else:
        msg = "Correct, but marked as a guess: it does not count toward this level's target."
    doc["objectives"][objective_id] = row
    return msg


def sequential_answer(objective_id, attempt_id, answer, confidence, path=None, history_path=None):
    """Record the answer to the served question once (web_service.record_attempt) and move the progression:
    a correct, non-guess progression answer counts toward the level target (LEVEL_TARGET); a wrong progression
    answer queues one easier remediation item of the same concept; any remediation answer returns to the level.
    Returns (feedback, transition note, created). Level progress is a study-path position, NOT mastery evidence.
    MODES4-01: the update is dry-run for both outcomes and validated BEFORE the history write (all-or-nothing).
    MODES4-02: the feedback reveals the key, so a reveal-time exposure is recorded before it is returned."""
    import copy
    doc = load_sequential(path)
    row = objective_state(doc, objective_id)
    current = row["current"]
    if not current or current.get("attempt_id") != attempt_id:
        raise SessionError("This question was already answered (or replaced in another tab). Nothing was saved.")
    problem = current_problem(current, holds_for(ws.read_history()))  # MODES1-02/03, BEFORE any write
    if problem:
        sequential_drop(objective_id, attempt_id, problem["reason"], path)
        raise SessionError(problem["explanation"] + " Your answer was not graded or saved; the item was set aside "
                           "and its showing recorded.", wrote=True)
    q = ws.questions_by_id()[current["question_id"]]
    if not _is_int(answer, 1, len(q.options)) or confidence not in ws.CONFIDENCE_LABELS:
        raise SessionError(f"Answer must be 1-{len(q.options)} with a confidence (sure, unsure or guess).")
    for outcome in (True, False):
        trial = copy.deepcopy(doc)
        _apply_answer(trial, objective_id, attempt_id, outcome, confidence)
        problem = _doc_problem(trial, "objectives")
        if problem:
            raise SessionError(f"Sequential progress cannot be updated consistently ({problem}); nothing was saved.")
    from security_plus_engine import reveal_gate
    payload = reveal_gate._prepare_question(q, answer)  # round 6: built before any write (MODES6-06)
    record, created = ws.record_attempt(q, answer, confidence, attempt_id, path=history_path,
                                        extras={"source": "sequential_learning",
                                                "session_id": f"sequential:{objective_id}"})
    _wrote()
    correct = record["correct"] is True
    _, msg = _update_sequential(lambda d: _apply_answer(d, objective_id, attempt_id, correct, record["confidence"]),
                                path)
    try:
        # round 12a (K5): the Sequential reveal names its attempt and the version answered
        reveal_gate.record_reveal("sequential", f"sequential:{objective_id}",
                                  [(attempt_id, q.question_id, "mcq", attempt_id, record.get("content_fingerprint"))],
                                  reveal_kind="immediate")
    except (SessionError, history.HistoryFormatError, OSError) as exc:
        raise SessionError(f"Your answer was saved and your progress updated, but its feedback is withheld because "
                           f"the reveal could not be recorded ({exc}).", wrote=True) from exc
    return payload, msg or "already recorded", created


def sequential_overview(doc):
    """One row per objective in official order (lesson read, level, correct at level, complete, answered)."""
    out = []
    for oid in objective_order():
        row = objective_state(doc, oid)
        out.append({"objective": oid, "lesson read": row["lesson_read"], "level": "complete" if row["complete"]
                    else row["level"], "correct at level": row["correct_at_level"], "answered": row["answered"]})
    return out


def mock_review(result, questions_by_id=None):
    """After a submitted mock: weak concepts and VERDICT-ONLY review references for every MCQ and PBQ row, from the
    SAVED result rows (saved objective/concept, verdict, confidence, the form's shown fingerprint), never the bank.
    Round 6 (MODES6-04): no key or explanation here; reveal_gate.mock_review builds the displayable rows."""
    concepts, review = {}, []
    for index, row in enumerate(result.get("items", [])):
        if not isinstance(row, dict) or row.get("kind") not in {"mcq", "pbq"}:
            continue
        shown_fp = None if row.get("version_changed_since_shown") else row.get("content_fingerprint")
        if row["kind"] == "pbq":
            review.append({**review_ref(row.get("id"), (row.get("objective_ids") or [None])[0], None, shown_fp, None,
                                        row.get("confidence"), row.get("correct"), bool(row.get("answered")),
                                        kind="pbq"),
                           "index": index, "points": row.get("points"), "max": row.get("max")})
            continue
        review.append(review_ref(row.get("id"), row.get("objective_id"), row.get("concept_id"), shown_fp,
                                 row.get("chosen"), row.get("confidence"), row.get("correct"),
                                 bool(row.get("answered"))))
        if row.get("answered") and isinstance(row.get("concept_id"), str):
            c = concepts.setdefault(row["concept_id"], {"concept_id": row["concept_id"], "answered": 0,
                                                        "correct": 0, "sure_but_wrong": 0})
            c["answered"] += 1
            c["correct"] += bool(row.get("correct"))
            c["sure_but_wrong"] += (not row.get("correct")) and row.get("confidence") == "sure"
    weak = []
    for c in concepts.values():
        _acc(c)
        if c["accuracy"] < WEAK_ACCURACY or c["sure_but_wrong"]:
            weak.append(c)
    weak.sort(key=lambda r: (r["accuracy"], -r["sure_but_wrong"], r["concept_id"]))
    return {"weak_concepts": weak, "review": review}


def shown_version(question_id):
    """The fingerprint of the version of `question_id` being shown now (None when it is not in the bank)."""
    q = ws.questions_by_id().get(question_id)
    return evidence.content_fingerprint(q) if q is not None else None


def mock_display_record(result):
    """Round 5: what the mock page keeps after submission: the compact mock record (mock_exam.mock_record: no PBQ
    solutions or other feedback) plus the two display facts. Every review is produced by the reveal gate on render."""
    from security_plus_engine import mock_exam
    return {**mock_exam.mock_record(result), "duration_minutes": result["duration_minutes"],
            "scoring_note": result["scoring_note"]}


def mock_display_record_with_inputs(result, form, responses):
    """The display record plus, for each PBQ row, the learner's saved INPUT and the form's shown PBQ fingerprint
    (references, not feedback), so reveal_gate.mock_review can regrade the version shown (MODES6-03)."""
    record = mock_display_record(result)
    inputs = {}
    for index, item in enumerate(form.get("items") or []):
        if isinstance(item, dict) and item.get("kind") == "pbq":
            inputs[str(index)] = {"id": item.get("id"), "content_fingerprint": item.get("content_fingerprint"),
                                  "responses": (responses or {}).get(str(index))}
    return {**record, "pbq_inputs": inputs}


def open_elsewhere_problem(question_id):
    """MODES6-02: a problem dict (like current_problem) when `question_id` is on screen in another open session, else
    None. An unreadable session file is reported as a problem (fail closed)."""
    try:
        open_ids = {r["item_id"] for r in open_showing_exposures()}
    except SessionError as exc:
        return {"reason": "unreadable", "release_at": None, "explanation": str(exc)}
    if question_id not in open_ids:
        return None
    return {"reason": "open_elsewhere", "release_at": None,
            "explanation": f"{question_id} is open in another learning mode (Objective/Domain Test, Mixed Practice, "
                           "Custom Quiz or Sequential Learning). Answer or leave it there first; this mode will "
                           "choose another question."}


def open_showing_ledger_rows():
    """The open showings shaped as exposure-ledger rows, for SELECTION only (mock assembly's "seen"): never written
    to the ledger and never evidence."""
    return [{"record_type": "exposure", "item_id": r["item_id"], "kind": r["kind"], "timestamp": r["shown_at"],
             "context": r["context"], "sitting": r["sitting"]} for r in open_showing_exposures()]


def open_showing_exposures(sessions_doc=None, sequential_doc=None):
    """Round 6 (MODES6-02), for the shared evidence layer: every item ON SCREEN in an open session, as exposure-like
    rows {"item_id", "kind", "shown_at", "sitting", "owner_attempt_id", "context"}. owner_attempt_id is the attempt
    that will answer it in its own session (the fixed-form item's attempt_id, or Sequential's current attempt_id), so a
    consumer can count the showing for every OTHER attempt while the learner's own first answer stays eligible. Pure
    when both documents are passed (no I/O); otherwise the saved documents are read (validated, fail closed)."""
    sessions_doc = _read_doc(sessions_path(), "sessions") if sessions_doc is None else sessions_doc
    sequential_doc = load_sequential() if sequential_doc is None else sequential_doc
    rows = []
    for mode, state in (sessions_doc.get("sessions") or {}).items():
        if not isinstance(state, dict) or state.get("status") != "in_progress":
            continue
        for k, t in (state.get("shown") or {}).items():
            if k in state.get("responses", {}):
                continue
            it = state["items"][int(k)]
            rows.append({"item_id": it["id"], "kind": it["kind"], "shown_at": t, "sitting": state["session_id"],
                         "owner_attempt_id": it["attempt_id"], "context": f"{mode}_open"})
    for oid, row in (sequential_doc.get("objectives") or {}).items():
        cur = row.get("current") if isinstance(row, dict) else None
        if cur and cur.get("shown_at"):
            rows.append({"item_id": cur["question_id"], "kind": "mcq", "shown_at": cur["shown_at"],
                         "sitting": f"sequential:{oid}", "owner_attempt_id": cur["attempt_id"],
                         "context": "sequential_open"})
    return rows


# --------------------------------------------------------------------------- the pre-commit boundary (round 5)

def _boundary(fn):
    """Structural fix B, safety net: any exception other than the documented refusals (SessionError, a history
    format error, an OS error) becomes a SessionError. Every entry point computes and validates before it writes
    (compute-then-commit: dry runs and schema checks precede history, ledger and session writes), so a refusal
    raised here leaves nothing written. It is a net under the parser, not a substitute for it."""
    import functools

    @functools.wraps(fn)
    def guarded_entry(*args, **kwargs):
        before = _WRITES[0]
        try:
            return fn(*args, **kwargs)
        except SessionError as exc:
            exc.wrote = exc.wrote or _WRITES[0] != before  # MODES6-06: never claim "nothing written" falsely
            raise
        except (history.HistoryFormatError, OSError):
            raise
        except Exception as exc:  # noqa: BLE001
            wrote = _WRITES[0] != before
            raise SessionError(f"{fn.__name__} refused unusable saved data or input ({type(exc).__name__}: {exc}); "
                               + ("some changes had already been saved before the problem (see the session and "
                                  "history files)." if wrote else "nothing was written."), wrote=wrote) from exc
    guarded_entry.boundary = True
    return guarded_entry


PUBLIC_ENTRY_POINTS = (
    "build_session", "start_session", "load_session", "finish_session", "abandon_session", "mark_shown",
    "open_showings", "next_item", "answer_mcq", "answer_pbq", "score_session", "mock_review", "flush_pending",
    "flush_all_pending", "pending_items", "record_review_reveal", "record_mock_reveal", "reveal_exposure",
    "load_sequential", "sequential_goto", "sequential_mark_lesson", "sequential_restart", "sequential_skip_level",
    "sequential_next", "sequential_serve", "sequential_drop", "sequential_answer", "sequential_overview",
    "objective_state", "serve_status", "holds_for", "open_showing_exposures", "open_showing_ledger_rows",
    "shown_version", "mock_display_record_with_inputs")
for _name in PUBLIC_ENTRY_POINTS:
    globals()[_name] = _boundary(globals()[_name])
del _name
