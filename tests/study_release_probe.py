"""Child process for the Study Release computation-neutrality test (tests/test_study_release.py). Not a test module.

    python -m tests.study_release_probe OUT.json

Builds several synthetic learners (deterministic; no learner data is read), runs every registered consumer
(tests/round14_support.CONSUMERS: review schedule, due queues, mastery, readiness, PBQ evidence, tracker, study plan,
progress, adaptive start, verdicts, dashboard) plus the web entry points the pages call (readiness_report,
tracker_report, concept_mastery, review/adaptive queues, coverage, planner, fixed-form session build and the spacing
holds) and writes {"study_release": <setting seen>, "results": {learner: {consumer: [ok, output]}}} to OUT.json.
The parent runs it with SPE_STUDY_RELEASE on and off, in a temporary SPE_DATA_DIR and a temporary cwd."""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch


def learners():
    from tests import round14_support as S
    from security_plus_engine import mock_exam, test_sessions as ts
    T, B, PBQS, Inputs = S.T, S.B, S.PBQS, S.Inputs
    eligible = [q for q in S.QUESTIONS if ts.eligible_mcq(q)]
    by_obj = {}
    for q in eligible:
        by_obj.setdefault(q.objective_id, []).append(q)
    spread = [qs[i] for i in range(3) for _, qs in sorted(by_obj.items()) if len(qs) > i]  # every objective
    pbqs = [p for p in PBQS.values() if ts.eligible_pbq(p)]

    def wrong(q):
        return q.correct_answer % len(q.options) + 1

    out = {"empty": Inputs([], [], [], [], T), "honest": S.honest_history()}

    # every study mode's writer tags (source/session ids as the production writers set them), mixed outcomes
    sources = [None, "adaptive_session", "objective_test", "domain_test", "mixed_practice", "custom_quiz",
               "sequential_learning", "spaced_review"]
    confs = ["sure", "unsure", "guess"]
    study, ledger = [], []
    for n, q in enumerate(spread[:60]):
        t = T - timedelta(days=20) + timedelta(hours=7 * n)
        extra = {"source": sources[n % len(sources)]} if sources[n % len(sources)] else {}
        aid = f"M{n}"
        study.append(S.prod(q, t, aid, answer=None if n % 3 else wrong(q), confidence=confs[n % 3],
                            session_id=f"S{n // 5}", **extra))
        if n % 4 == 0:
            ledger.append(S.reveal(q, t + timedelta(seconds=30), aid, sitting=f"S{n // 5}"))
    pbq_rows = [S.prod_pbq(p, T - timedelta(days=10 - i), f"P{i}", responses=S.solution_responses(p, partial=i % 2 == 1),
                           confidence=confs[i % 3]) for i, p in enumerate(pbqs[:4])]
    out["all_modes"] = Inputs(study, pbq_rows, [], ledger, T)

    # mock taker: a full 90-item mock and a short one, each with its native PBQ rows, plus a little study
    profile = mock_exam.load_profile()
    mocks, mock_pbq = [], []
    for k, (size, days) in enumerate(((90, 6), (10, 2))):
        form = mock_exam.assemble_form(S.QUESTIONS, pbqs, [], [], profile, seed=11 + k, total_items=size,
                                       pbq_count=3 if size >= 30 else 1)
        start = T - timedelta(days=days)
        s = mock_exam.MockExamSession(form, start)
        for i, it in enumerate(form["items"]):
            s.go(i)
            t = start + timedelta(seconds=40 * (i + 1))
            if it["kind"] == "mcq":
                q = B[it["id"]]
                s.answer(q.correct_answer if i % 5 else wrong(q), t, confs[i % 3])
            elif i % 2 == 0:
                s.answer(S.solution_responses(PBQS[it["id"]]), t, "sure")
        s.submit(start + timedelta(minutes=size - 5))
        result = mock_exam.score_session(s, B, PBQS, profile)
        rec = mock_exam.mock_record(result)
        mocks.append(rec)
        for row in result["items"]:
            if row["kind"] == "pbq" and row["answered"] and row.get("result") is not None:
                mock_pbq.append(S.prod_pbq(PBQS[row["id"]], start + timedelta(minutes=30),
                                           f"mock-{rec['started_at']}-{row['id']}",
                                           responses=s.responses.get(row["index"]), mode="mock_exam",
                                           shown_at=rec["started_at"]))
    out["mock_taker"] = Inputs(study[:15], mock_pbq, mocks, [], T)

    # revised items: answers on a version a content revision invalidated, then on the current version
    revised = []
    for n, row in enumerate(json.loads((Path(S.evidence.REVISIONS_PATH)).read_text(encoding="utf-8"))["revisions"][:6]):
        q = B.get(row["question_id"])
        if q is None:
            continue
        before = S.learning.utc_time(row["revised_at"]) - timedelta(days=1)
        revised.append(S.prod(q, before, f"R{n}a", content_fingerprint=row["previous_fingerprint"]))
        revised.append(S.prod(q, T - timedelta(days=1) + timedelta(minutes=n), f"R{n}b"))
    out["revised"] = Inputs(revised, [], [], [], T)

    # repeater: the same items again and again (repeats, due reviews, revealed repeats)
    rep, rep_ledger = [], []
    for k in range(4):
        for n, q in enumerate(spread[:8]):
            t = T - timedelta(days=16 - 4 * k) + timedelta(minutes=n)
            aid = f"X{k}-{n}"
            rep.append(S.prod(q, t, aid, confidence="sure" if k % 2 == 0 else "unsure"))
            rep_ledger.append(S.reveal(q, t + timedelta(seconds=20), aid, sitting=f"X{k}"))
    out["repeater"] = Inputs(rep, [], [], rep_ledger, T)
    return out


def _without(value, keys):
    if isinstance(value, dict):
        return {k: _without(v, keys) for k, v in value.items() if k not in keys}
    if isinstance(value, list):
        return [_without(v, keys) for v in value]
    return value


def web_consumers(i, d):
    """The web_service / planner / test_sessions entry points the pages call, over files in temp dir `d`."""
    from tests import round14_support as S
    from security_plus_engine import evidence, planner, test_sessions as ts, web_service as ws
    (d / "study_history.json").write_text(json.dumps(i.study), encoding="utf-8")
    (d / "pbq_history.json").write_text(json.dumps(i.pbq), encoding="utf-8")
    (d / "mock_exam_history.json").write_text(json.dumps(i.mock), encoding="utf-8")
    (d / "exposure_ledger.json").write_text(json.dumps(i.ledger), encoding="utf-8")
    out = {}
    with patch.object(ws, "HISTORY_PATH", d / "study_history.json"), \
            patch.object(ws, "PBQ_HISTORY_PATH", d / "pbq_history.json"), \
            patch.object(ws, "MOCK_HISTORY_PATH", d / "mock_exam_history.json"), \
            patch.object(ws, "MOCK_PROGRESS_PATH", d / "mock_exam_in_progress.json"), \
            patch.object(evidence, "open_session_showings", lambda directory=None: []):
        hist, pool = ws.read_history(), list(ws.questions_by_id().values())
        calls = {
            "ws_readiness_report": lambda: {k: v for k, v in ws.readiness_report(
                pool, hist, ws.read_pbq_history(), ws.read_mock_history(), S.WEIGHTS, i.now,
                exposure_ledger=ws.read_exposure_ledger()).items() if k != "generated_at"},
            "ws_tracker_report": lambda: ws.tracker_report(hist, i.now),
            "ws_concept_mastery": lambda: ws.concept_mastery(pool, hist, ws.read_pbq_history(), i.now),
            "ws_review_queue": lambda: ws.review_queue(hist, None, 200, now=i.now),
            "ws_next_review": lambda: ws.next_review(hist, None, now=i.now),
            "ws_adaptive_queue": lambda: [getattr(q, "question_id", q) for q in ws.adaptive_queue(hist, None, 200)],
            "ws_dashboard": lambda: ws.dashboard(hist, now=i.now, context=ws.evidence_context(hist, i.now)),
            "ws_coverage_summary": lambda: ws.coverage_summary(hist, context=ws.evidence_context(hist, i.now)),
            "planner": lambda: planner.plan_for_web(minutes=60, exam_date=date(2027, 1, 11), now=i.now),
            # the plan minus its fresh random attempt and session ids (secrets.token_*: new on every build, by design)
            "fixed_form_session": lambda: _without(ts.build_session("all", 40, seed=5, history=hist, now=i.now,
                                                                    mode="custom_quiz", include_pbqs=True),
                                                   {"attempt_id", "session_id"}),
            "spacing_holds": lambda: (lambda held: sorted(q.question_id for q in pool if held(q)))(
                ts.holds_for(hist, i.now)),
        }
        for name, fn in calls.items():
            try:
                out[name] = [True, S.jsonable(fn())]
            except Exception as exc:  # noqa: BLE001 - reported, compared like any output
                out[name] = [False, f"{type(exc).__name__}: {exc}"]
    return out


def main(target):
    from tests import round14_support as S
    from security_plus_engine import study_release
    results = {}
    for name, inputs in learners().items():
        row = {c: list(S.run(c, inputs)) for c in S.CONSUMERS}
        with tempfile.TemporaryDirectory() as d:
            row.update(web_consumers(inputs, Path(d)))
        results[name] = row
    Path(target).write_text(json.dumps({"study_release": study_release.enabled(), "results": results},
                                       sort_keys=True, default=str), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
