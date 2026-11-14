"""Timed, domain-weighted mock exams (exam-agnostic engine; exam facts live in a profile JSON).

Form assembly prefers unseen items, then least-recently seen, and is deterministic for a seed.
During the exam nothing reveals correctness: MCQs are shown without explanations and PBQs only
through pbq.public_view. Scoring reports raw points by domain, MCQ vs PBQ and unseen vs repeated.
It never computes a scaled score or predicts a pass.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from security_plus_engine import evidence, pbq as pbq_engine

PROFILE_PATH = Path(__file__).resolve().parent / "data" / "exam_profile_sy0_701.json"
from security_plus_engine.history import data_dir as _data_dir  # noqa: E402

REVIEWED_STATUSES = {"independent_agent_reviewed", "human_verified"}
MOCK_HISTORY_PATH = _data_dir() / "mock_exam_history.json"


def load_profile(path: Path = PROFILE_PATH) -> dict:
    profile = json.loads(Path(path).read_text(encoding="utf-8"))
    weights = profile["published_facts"]["domain_weights"]
    if sum(weights.values()) != 100:
        raise ValueError("Domain weights must sum to 100.")
    return profile


def allocate(total: int, weights: dict[str, int]) -> dict[str, int]:
    """Largest-remainder apportionment of `total` items across domains."""
    raw = {d: total * w / 100 for d, w in weights.items()}
    counts = {d: int(v) for d, v in raw.items()}
    for d in sorted(raw, key=lambda d: (-(raw[d] - counts[d]), d))[: total - sum(counts.values())]:
        counts[d] += 1
    return counts


def _last_seen(history: list[dict], key: str) -> dict[str, str]:
    seen = {}
    for record in history:
        if isinstance(record.get(key), str):
            seen[record[key]] = max(seen.get(record[key], ""), str(record.get("timestamp", "")))
    return seen


def assemble_form(questions, pbqs: list[dict], history: list[dict], pbq_history: list[dict],
                  profile: dict, seed: int, total_items: int | None = None, pbq_count: int | None = None,
                  mock_history: list[dict] = (), exposure_ledger: list[dict] = ()) -> dict:
    """Pick PBQs and MCQs. Domain quotas follow the published weights; a PBQ counts toward
    the domain of its first objective. Unseen items first, then least recently seen. Items served in earlier mocks
    (mock_history) count as seen, so a repeat mock is not reported as unseen material; so do items in the exposure
    ledger (CX-7: shown in an unfinished or abandoned mock). `history` is the raw study history: every attempt,
    provisional or not, marks an item as seen (CX-4)."""
    facts, policy = profile["published_facts"], profile["practice_policy"]
    total = total_items if total_items is not None else facts["max_questions"]
    # MODES7-06: a scored mock serves only reviewed, non-retired PBQs (defence in depth; the page filters too)
    pbqs = [p for p in pbqs if isinstance(p, dict) and evidence.pbq_reviewed(p) and p.get("retired") is not True]
    n_pbq = min(pbq_count if pbq_count is not None else policy["pbq_count"], len(pbqs), total)
    rng = random.Random(seed)
    served = [(it, r.get("submitted_at") or r.get("started_at") or "") for r in mock_history if isinstance(r, dict)
              for it in (r.get("items") if isinstance(r.get("items"), list) else []) if isinstance(it, dict)]
    history = list(history) + [{"question_id": it.get("id"), "timestamp": t} for it, t in served if it.get("kind") == "mcq"]
    pbq_history = list(pbq_history) + [{"pbq_id": it.get("id"), "timestamp": t} for it, t in served
                                       if it.get("kind") == "pbq"]
    for row in exposure_ledger:
        if isinstance(row, dict) and row.get("record_type") == "exposure" and isinstance(row.get("item_id"), str):
            target = pbq_history if row.get("kind") == "pbq" else history
            target.append({("pbq_id" if row.get("kind") == "pbq" else "question_id"): row["item_id"],
                           "timestamp": row.get("timestamp") or ""})
    seen_q, seen_p = _last_seen(history, "question_id"), _last_seen(pbq_history, "pbq_id")

    def freshness(seen, ident):
        return (ident in seen, seen.get(ident, ""), rng.random())

    chosen_pbqs = sorted(pbqs, key=lambda p: freshness(seen_p, p["pbq_id"]))[:n_pbq]
    quotas = allocate(total, facts["domain_weights"])
    for p in chosen_pbqs:
        domain = p["objective_ids"][0].split(".")[0] + ".0"
        quotas[domain] = max(0, quotas[domain] - 1)
    # Final-run F-D07: scored mock exams use only independently reviewed (or human-verified) assessment items, the
    # same rule readiness and mastery apply; unreviewed legacy items stay available for ordinary practice.
    pool = [q for q in questions if q.purpose == "assessment" and getattr(q, "retired", False) is not True  # O-3
            and (q.content_review or {}).get("status") in REVIEWED_STATUSES]
    mcqs = []
    for domain, quota in sorted(quotas.items()):
        candidates = sorted((q for q in pool if q.domain == domain), key=lambda q: freshness(seen_q, q.question_id))
        mcqs.extend(candidates[:quota])
    shortfall = total - n_pbq - len(mcqs)
    if shortfall > 0:  # a small bank: fill from any domain rather than silently shrinking the form
        used = {q.question_id for q in mcqs}
        extra = sorted((q for q in pool if q.question_id not in used), key=lambda q: freshness(seen_q, q.question_id))
        mcqs.extend(extra[:shortfall])
    rng.shuffle(mcqs)
    # CDX5-01: each MCQ carries the fingerprint of the version SHOWN, persisted with the form (resume included), so
    # scoring and readiness judge the response against the version the learner actually saw.
    items = [{"kind": "mcq", "id": q.question_id, "unseen": q.question_id not in seen_q,
              **({"content_fingerprint": fp} if (fp := evidence.content_fingerprint(q)) else {})} for q in mcqs]
    # PBQs are spread through the form rather than all at the start.
    for index, p in enumerate(chosen_pbqs):
        position = min(len(items), (index + 1) * len(items) // (len(chosen_pbqs) + 1) + index)
        items.insert(position, {"kind": "pbq", "id": p["pbq_id"], "unseen": p["pbq_id"] not in seen_p,
                                "content_fingerprint": evidence.pbq_fingerprint(p)})  # MODES6-03: version shown
    return {"exam_code": profile["exam_code"], "seed": seed, "items": items,
            "duration_minutes": facts["duration_minutes"], "quotas": quotas}


@dataclass
class MockExamSession:
    """Navigation, flags, answers and timing for one sitting. Nothing here reveals keys."""
    form: dict
    started_at: datetime
    responses: dict = field(default_factory=dict)
    confidence: dict = field(default_factory=dict)
    flagged: set = field(default_factory=set)
    position: int = 0
    submitted_at: datetime | None = None

    @property
    def deadline(self) -> datetime:
        return self.started_at + timedelta(minutes=self.form["duration_minutes"])

    def remaining(self, now: datetime) -> timedelta:
        return max(self.deadline - now, timedelta(0))

    def expired(self, now: datetime) -> bool:
        return now >= self.deadline

    def current(self) -> dict:
        return self.form["items"][self.position]

    def go(self, index: int) -> None:
        if not 0 <= index < len(self.form["items"]):
            raise IndexError("No such item.")
        self.position = index

    def next(self) -> None:
        self.go(min(self.position + 1, len(self.form["items"]) - 1))

    def previous(self) -> None:
        self.go(max(self.position - 1, 0))

    def toggle_flag(self) -> None:
        self.flagged ^= {self.position}

    def answer(self, response, now: datetime, confidence: str | None = None) -> None:
        if self.submitted_at is not None:
            raise RuntimeError("The exam has been submitted.")
        if self.expired(now):
            raise TimeoutError("Time is up; the exam must be submitted.")
        if confidence not in {None, "sure", "unsure", "guess"}:
            raise ValueError("Confidence must be sure, unsure or guess.")
        self.responses[self.position] = response
        self.confidence[self.position] = confidence

    def unanswered(self) -> list[int]:
        return [i for i in range(len(self.form["items"])) if i not in self.responses]

    def submit(self, now: datetime) -> None:
        self.submitted_at = min(now, self.deadline)


def score_session(session: MockExamSession, questions_by_id: dict, pbqs_by_id: dict, profile: dict) -> dict:
    """Raw results. Unanswered items score zero. PBQs use practice partial credit."""
    if session.submitted_at is None:
        raise RuntimeError("Submit the exam before scoring.")
    policy = profile["practice_policy"]
    rows = []
    for index, item in enumerate(session.form["items"]):
        response = session.responses.get(index)
        if item["kind"] == "mcq":
            q = questions_by_id[item["id"]]
            correct = response == q.correct_answer
            # CDX5-01: the version shown is the form's fingerprint, never the current bank's. A form without one (an
            # older saved state) records none, so readiness judges it by the sitting start (fail closed). When the
            # current item differs from the version shown, the row says so; readiness then applies the shared
            # superseded-version rule to the SHOWN fingerprint.
            shown_fp = item.get("content_fingerprint") if isinstance(item.get("content_fingerprint"), str) else None
            now_fp = evidence.content_fingerprint(q)
            rows.append({"index": index, "kind": "mcq", "id": q.question_id, "domain": q.domain,
                         "objective_id": q.objective_id, "concept_id": q.concept_id,
                         "points": policy["mcq_point_weight"] if correct else 0, "max": policy["mcq_point_weight"],
                         "answered": response is not None, "correct": correct, "chosen": response,
                         "unseen": item["unseen"], "confidence": session.confidence.get(index),
                         "question_type": q.question_type,
                         # CDX0-07/CDX5-01: the version SHOWN (answered), so readiness can tell a superseded one apart
                         **({"content_fingerprint": shown_fp} if shown_fp else {}),
                         **({"version_changed_since_shown": True} if shown_fp and now_fp and shown_fp != now_fp
                            else {})})
        else:
            p = pbqs_by_id[item["id"]]
            weight = policy["pbq_point_weight"]
            # MODES7-02: graded only on the version SHOWN (the form's fingerprint). When the PBQ changed during the
            # sitting the shown version no longer exists: the row scores 0, carries no graded result (so no PBQ
            # attempt is recorded from it) and says so; readiness then rejects the mock (unverified_version).
            shown_fp = item.get("content_fingerprint") if isinstance(item.get("content_fingerprint"), str) else None
            changed = shown_fp is not None and shown_fp not in evidence.pbq_fingerprints(p)  # MODES8-01
            # MODES8-05: a PBQ retired or no longer reviewed since assembly is withdrawn the same way
            changed = changed or not evidence.pbq_reviewed(p) or p.get("retired") is True
            result = None if changed else pbq_engine.grade(p, response if isinstance(response, dict) else {},
                                                            policy["pbq_partial_credit"])
            rows.append({"index": index, "kind": "pbq", "id": p["pbq_id"], "domain": p["objective_ids"][0].split(".")[0] + ".0",
                         "objective_ids": p["objective_ids"],
                         # MODES8-02: a PBQ changed during the sitting (outside the learner's control) is left out
                         # of the score's maximum, never counted as lost points
                         "points": 0.0 if changed else pbq_points(weight, result["fraction"]),
                         "max": 0 if changed else weight,
                         # A blank PBQ (e.g. from an older or edited progress file) is unanswered, never evidence.
                         "answered": response is not None and not pbq_engine.is_blank_response(response),
                         "correct": False if changed else result["fraction"] == 1.0, "result": result,
                         "unseen": item["unseen"], "confidence": session.confidence.get(index),
                         **({"content_fingerprint": shown_fp} if shown_fp else {}),
                         **({"version_changed_since_shown": True} if changed else {})})

    def summarize(selected):
        got, maximum = sum(r["points"] for r in selected), sum(r["max"] for r in selected)
        return {"items": len(selected), "points": round(got, 4), "max": maximum,
                "percent": round(100 * got / maximum, 1) if maximum else None}

    by_domain = {}
    for domain in sorted({r["domain"] for r in rows}):
        by_domain[domain] = summarize([r for r in rows if r["domain"] == domain])
    calibration = {}
    for level in ("sure", "unsure", "guess", None):
        chosen = [r for r in rows if r["kind"] == "mcq" and r["answered"] and r["confidence"] == level]
        if chosen:
            calibration[level or "unknown"] = {"answered": len(chosen),
                                               "accuracy": round(100 * sum(r["correct"] for r in chosen) / len(chosen), 1)}
    elapsed = session.submitted_at - session.started_at
    return {
        "exam_code": session.form["exam_code"], "seed": session.form["seed"],
        "started_at": session.started_at.isoformat(), "submitted_at": session.submitted_at.isoformat(),
        "minutes_used": round(elapsed.total_seconds() / 60, 1), "duration_minutes": session.form["duration_minutes"],
        "overall": summarize(rows), "mcq": summarize([r for r in rows if r["kind"] == "mcq"]),
        "pbq": summarize([r for r in rows if r["kind"] == "pbq"]),
        "unseen": summarize([r for r in rows if r["unseen"]]), "repeated": summarize([r for r in rows if not r["unseen"]]),
        "by_domain": by_domain, "unanswered": len([r for r in rows if not r["answered"]]),
        "flagged": sorted(session.flagged), "confidence_calibration": calibration, "items": rows,
        "scoring_note": "Raw practice percentage with engine-chosen weights. Not a CompTIA scaled score "
                        "(100-900, pass 750) and not a pass/fail prediction.",
    }


def pbq_points(weight, fraction):
    """Round 14 (A1, MODES12-01 / R3-6): THE derivation of a mock PBQ item's points from its native PBQ result: the
    form's PBQ weight times the graded fraction (pbq.grade, 4 places), rounded to 4 places. score_session writes it and
    readiness (evidence.mock_pbq_problems) checks the stored points against it, from the native row's STORED fraction
    (never a recomputed one: round(3 * 0.6667, 4) = 2.0001)."""
    return round(weight * fraction, 4)


def mock_record(result: dict) -> dict:
    """Compact, separate history record (no full PBQ feedback)."""
    items = [{k: v for k, v in r.items() if k != "result"} for r in result["items"]]
    return {"record_type": "mock_exam", "schema_version": 1,
            **{k: result[k] for k in ("exam_code", "seed", "started_at", "submitted_at", "minutes_used", "overall", "mcq",
                                      "pbq", "unseen", "repeated", "by_domain", "unanswered")},
            "items": items}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
