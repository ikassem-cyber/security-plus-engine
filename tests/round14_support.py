"""Repair round 14 test support (2026-11-11): the consumer REGISTRY used by the neutrality, order-independence and
type-space fuzz tests (root-cause investigation #3 §9.3/§8.4: "the neutrality oracle over EVERY consumer registered in
a CONSUMERS list"), the honest production-written fixtures, and a JSON-path diff. Synthetic data only; learner data
(data/user) is never read or written: every consumer runs with explicit inputs and session_showings=[], and the web
entry points run against patched temporary paths.

A consumer is a function (inputs) -> JSON-able output, where `inputs` is an Inputs tuple (study, pbq, mock, ledger, now).
DIAGNOSTIC_PATHS lists the output paths that REPORT rejected rows on purpose (diagnostics, owner OQ-2: "report the
rejected count separately"); the neutrality oracle ignores exactly those."""
import json
import tempfile
from collections import namedtuple
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, history, learning, mastery, pbq as pbq_engine, readiness
from security_plus_engine import progress, study_plan, readiness_tracker as rt, adaptive_session, curriculum

T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}
Inputs = namedtuple("Inputs", "study pbq mock ledger now")
_BLUEPRINT = []


def blueprint():
    if not _BLUEPRINT:
        _BLUEPRINT.append(curriculum.load_blueprint())
    return _BLUEPRINT[0]


def prod(q, t, aid, answer=None, confidence="sure", session_id="S", **extra):
    """An MCQ record exactly as the production writer writes it (history.create_attempt_record + the id the pages
    add)."""
    answer = q.correct_answer if answer is None else answer
    r = history.create_attempt_record(q, answer, answer == q.correct_answer, confidence,
                                      extras={"session_id": session_id}, timestamp=t.isoformat())
    r["attempt_id"] = aid
    r.update(extra)
    return r


def solution_responses(p, partial=False):
    """Full-marks responses for PBQ `p`, in the shape the page widgets write (strings; numeric fields by id).
    `partial`: the first task left empty (an empty widget value)."""
    def shape(v):
        if isinstance(v, dict):
            return {str(k): x if isinstance(x, str) else str(x[0]) if isinstance(x, list) and x else str(x)
                    for k, x in v.items()}  # a match item with several accepted choices: the widget picks one
        if isinstance(v, list):
            return [shape(x) if isinstance(x, dict) else x if isinstance(x, str) else str(x) for x in v]
        return v
    out = {}
    for z in p["tasks"]:
        if z.get("kind") == "numeric":
            out[z["task_id"]] = {f["id"]: str(f["answer"]) for f in z.get("fields", ())}
        else:
            out[z["task_id"]] = shape(z.get("solution", z.get("reference_solution")))
    if partial:
        first = p["tasks"][0]["task_id"]
        out[first] = [] if isinstance(out[first], list) else {}
    return out


def prod_pbq(p, t, aid, responses=None, confidence="sure", mode="practice", **extra):
    """A PBQ record exactly as ws.record_pbq_attempt writes it."""
    responses = responses if responses is not None else solution_responses(p)
    r = pbq_engine.create_pbq_attempt(p, pbq_engine.grade(p, responses), confidence, mode, timestamp=t.isoformat(),
                                      responses=responses)
    r.update(attempt_id=aid, interface="web", content_fingerprint=evidence.pbq_fingerprint(p), **extra)
    return r


def reveal(q, t, aid, context="reveal_adaptive_session", sitting="S", kind="immediate", **extra):
    """A reveal ledger row exactly as test_sessions.reveal_exposure writes it (round 14: with its declared kind)."""
    r = dict(record_type="exposure", item_id=q.question_id, timestamp=t.isoformat(), context=context, sitting=sitting,
             attempt_id=aid, content_fingerprint=evidence.content_fingerprint(q), kind="mcq",
             exposure_id=f"{context}:{sitting}:{aid}:{q.question_id}")
    if kind is not None:
        r["reveal_kind"] = kind
    r.update(extra)
    return r


def bare(row, kind="mcq"):
    """The bare-exposure counterpart of a rejected record: a plain ledger showing of its item at its time (spec 2.0:
    a non-conforming record is at most a bare exposure). None when the record names no item."""
    if not isinstance(row, dict):
        return None
    ident = row.get("pbq_id" if kind == "pbq" else "question_id")
    if not (isinstance(ident, str) and ident) and not (isinstance(ident, list) and any(
            isinstance(x, str) and x for x in ident)):
        return None
    return {"record_type": "exposure", "item_id": ident, "timestamp": row.get("timestamp"), "context": "bare"}


def honest_history():
    """A small honest history touching every consumer: three MCQ answers (one family pair answered in one sitting with
    its immediate reveal), one PBQ practice row."""
    q1, q2, sib = B["Q3283"], B["Q6506"], B["Q0090"]
    a = B["Q3830"]
    t = T - timedelta(days=4)
    study = [prod(q2, t, "H1"), prod(q1, T - timedelta(days=2), "H2"), prod(a, T - timedelta(days=1), "H3",
                                                                          session_id="SS"),
             prod(sib, T - timedelta(days=1) + timedelta(minutes=5), "H4", session_id="SS2")]
    ledger = [reveal(a, T - timedelta(days=1) + timedelta(seconds=20), "H3", sitting="SS")]
    pbq = [prod_pbq(PBQS["PBQ-0002"], T - timedelta(days=3), "P1")]
    return Inputs(study, pbq, [], ledger, T)


# ------------------------------------------------------------------------------------------------ the registry

def _ctx(i):
    return evidence.build_context(QUESTIONS, i.study, i.pbq, i.mock, i.ledger, now=i.now, session_showings=[])


def _page_exposures(i):
    return evidence.consumer_context((), mock=i.mock, ledger=i.ledger, session_showings=[], now=i.now).exposures


def _cids():
    return {q.concept_id for q in QUESTIONS}


def _readiness(i):
    out = readiness.readiness(QUESTIONS, i.study, i.pbq, i.mock, WEIGHTS, i.now, exposure_ledger=i.ledger,
                              session_showings=[])
    return {k: v for k, v in out.items() if k != "generated_at"}


def _tracker(i):
    return rt.build_tracker(QUESTIONS, i.study, i.pbq, i.mock, i.ledger, now=i.now, session_showings=[], matrix={})


def _verdicts(i):
    """Every accepted record's verdict (all uses): the own-reveal sitting logic, the exemption and identity rules."""
    ctx = _ctx(i)
    return sorted([[r.get("attempt_id") if isinstance(r.get("attempt_id"), str) else "", u,
                    str(ctx.verdict(r, use=u).blocker)] for r in ctx.study_rows for u in evidence.USES])


def _dashboard(i):
    from security_plus_engine import web_service as ws
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "pbq_history.json").write_text(json.dumps(i.pbq), encoding="utf-8")
        (d / "mock_exam_history.json").write_text(json.dumps(i.mock), encoding="utf-8")
        (d / "exposure_ledger.json").write_text(json.dumps(i.ledger), encoding="utf-8")
        with patch.object(ws, "HISTORY_PATH", d / "study_history.json"), \
                patch.object(ws, "PBQ_HISTORY_PATH", d / "pbq_history.json"), \
                patch.object(ws, "MOCK_HISTORY_PATH", d / "mock_exam_history.json"), \
                patch.object(ws, "MOCK_PROGRESS_PATH", d / "mock_exam_in_progress.json"), \
                patch.object(evidence, "open_session_showings", lambda directory=None: []):
            return ws.dashboard(i.study, now=i.now)


CONSUMERS = {
    "learning_state": lambda i: learning.learning_state(i.study, _cids(), i.now, context=_ctx(i)),
    "review_schedule": lambda i: learning.review_schedule(i.study, _cids(), i.now),
    "due_now": lambda i: learning.due_question_ids(QUESTIONS, i.study, i.now),
    "due_+3d": lambda i: learning.due_question_ids(QUESTIONS, i.study, i.now + timedelta(days=3)),
    "due_queue": lambda i: learning.due_review_queue(QUESTIONS, i.study, i.now),
    "next_review": lambda i: learning.next_review_time(QUESTIONS, i.study, i.now),
    "concept_mastery": lambda i: mastery.concept_mastery(QUESTIONS, i.study, i.pbq, i.now,
                                                         exposures=_page_exposures(i)),
    "readiness": _readiness,
    "pbq_evidence": lambda i: readiness.pbq_evidence(i.pbq, i.now, mock_history=i.mock, exposures=_ctx(i).exposures),
    "tracker": _tracker,
    "study_plan": lambda i: study_plan.build_plan(QUESTIONS, i.study, i.pbq, list(PBQS.values())[:5], now=i.now,
                                                  exposures=_page_exposures(i)),
    "progress": lambda i: progress.build_report(QUESTIONS, i.study, blueprint(), now=i.now, context=_ctx(i)),
    "adaptive_start": lambda i: adaptive_session.start(QUESTIONS, i.study, i.pbq, i.now,
                                                       exposures=_page_exposures(i)).__dict__,
    "verdicts": _verdicts,
    "dashboard": _dashboard,
}
# Paths that report rejected rows ON PURPOSE (diagnostics; owner OQ-2: a separate rejected count). Prefix match.
DIAGNOSTIC_PATHS = {
    "tracker": ("/evidence_accounting/mcq/recorded_rows", "/evidence_accounting/mcq/duplicate_rows",
                "/evidence_accounting/mcq/attempts", "/evidence_accounting/mcq/excluded",
                "/evidence_accounting/mcq/evidence_kinds", "/evidence_accounting/mcq/evidence_kind_text",
                "/evidence_accounting/mcq/excluded_total", "/evidence_accounting/mcq/excluded_text",
                "/evidence_accounting/pbq/attempts", "/evidence_accounting/pbq/excluded",
                "/evidence_accounting/rejected"),
    "progress": ("/rejected_rows",),
    "dashboard": ("/rejected_rows", "/progress/rejected_rows"),
}


def jsonable(v):
    return json.loads(json.dumps(v, default=str, sort_keys=True))


def run(name, inputs):
    """(ok, output-or-error) for one registered consumer."""
    try:
        return True, jsonable(CONSUMERS[name](inputs))
    except Exception as exc:  # noqa: BLE001 - the oracles report the exception
        return False, f"{type(exc).__name__}: {exc}"


def diff(a, b, path=""):
    if type(a) != type(b):
        return [path]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}/{k}")
            else:
                out += diff(a[k], b[k], f"{path}/{k}")
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [path]
        out = []
        for n, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, f"{path}[{n}]")
        return out
    return [] if a == b else [path]


def meaningful(name, paths):
    """`paths` without the registered diagnostic paths of consumer `name` (objectives[...] prefixes collapsed)."""
    import re
    skip = DIAGNOSTIC_PATHS.get(name, ())
    return [p for p in paths if not any(re.sub(r"\[\d+\]", "", p).startswith(s) or
                                        re.sub(r"^/objectives\[\d+\]", "", p).startswith(s) for s in skip)]
