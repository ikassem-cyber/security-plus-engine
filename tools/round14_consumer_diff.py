"""Repair round 14: old-vs-new CONSUMER-OUTPUT comparison (docs/completion/mastery-repair/round14-verdict-diff.md).

MEASUREMENT ONLY. No learner file is read (data/user is never touched): every input is a synthetic data dir written by
the production writers under the round-11 controlled clock (tests/round11_harness.Workflow), or an IMPORTED mutant.

  corpus OUT
      Writes the comparison corpus, one data dir per history (study_history.json, pbq_history.json,
      mock_exam_history.json, exposure_ledger.json, meta.json):
        * every web / CLI mode: Adaptive Session, Adaptive Quiz, Spaced Review (then a sibling), PBQ Practice with
          "Try again", the four fixed forms x immediate / end-of-session feedback (results page reopened), Custom Quiz
          with PBQs, Sequential, CLI quiz, CLI PBQ practice, CLI Adaptive;
        * web and CLI mocks with answered, partial and blank PBQs;
        * records predating EACH of the revision rows (answer = key / not key x stored correct / incorrect) and one
          synthetic unrecorded edit (meta "bank_edit": the installed bank with that item's prompt changed);
        * the same histories with ledger provenance stripped (reveal_kind, attempt_id, content_fingerprint,
          session_id removed: legacy rows, owner Q6);
        * imported mutants from the round-14 type-space fuzz (tests/test_round14.fuzz_cases, seed 14).
  dump DIR [DIR ...] --out FILE.json
      Consumer OUTPUTS for every data dir under the evidence code on sys.path: mastery levels, learning_state,
      review schedule, due queues (now, +3 d), readiness (verdict, gates, mock_exams.results[*].qualifying /
      rejected, PBQ first attempts), the tracker, the study plan and progress. BOTH context constructors
      (evidence.build_context and evidence.consumer_context) are hooked: every context any consumer builds is
      recorded with its record counts and rejected reasons. Run once with the pre-round-14 tree first on PYTHONPATH
      and once with the current tree.
  compare OLD.json NEW.json [--out FILE.json]
      Every changed consumer output path per history, plus the per-constructor rejection counts.

Usage:
  PYTHONPATH=src:. python3 tools/round14_consumer_diff.py corpus OUT
  PYTHONPATH=<old>/src:. python3 tools/round14_consumer_diff.py dump OUT/* [VALIDITY_RUNS/*] --out old.json
  PYTHONPATH=src:. python3 tools/round14_consumer_diff.py dump OUT/* [VALIDITY_RUNS/*] --out new.json
  python3 tools/round14_consumer_diff.py compare old.json new.json --out diff.json
Synthetic histories only; nothing here is a real learner."""
from __future__ import annotations

import argparse
import copy
import dataclasses
import json
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))


def _rows(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


# ===================================================================================================== corpus

def _generator():
    import unittest
    from tests.round11_harness import Workflow

    class Gen(Workflow):
        def runTest(self):
            pass
    g = Gen()
    g.setUp()
    return g


def _save(g, out, name, now, **meta):
    d = Path(out) / name
    d.mkdir(parents=True, exist_ok=True)
    for f in ("study_history.json", "pbq_history.json", "mock_exam_history.json", "exposure_ledger.json"):
        src = g.dir / f
        (d / f).write_text(src.read_text(encoding="utf-8") if src.exists() else "[]", encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"now": now.isoformat(), **meta}), encoding="utf-8")
    return d


def corpus(out):
    from tests.round11_harness import Clock
    from tests import round14_support as S
    from security_plus_engine.main import QUESTIONS
    from security_plus_engine import evidence, history, mock_exam, reveal_gate as gate, test_sessions as ts
    from security_plus_engine import web_service as ws, adaptive_session, main as cli
    from unittest.mock import patch
    B, PBQS = S.B, S.PBQS
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    made = []

    def scenario(name, fn, **meta):
        g = _generator()
        try:
            fn(g)
            Clock.advance(minutes=1)
            made.append(_save(g, out, name, Clock.current, **meta))
        except Exception as exc:  # noqa: BLE001 - recorded, never hidden
            made.append(_save(g, out, name + "__writer_error", Clock.current, error=f"{type(exc).__name__}: {exc}"))
        finally:
            g.doCleanups()
            g.tmp.cleanup()

    def adaptive(g):
        for qid in ("Q0082", "Q4017", "Q3283", "Q6506"):
            q = B[qid]
            g.adaptive(q, q.correct_answer if qid != "Q3283" else q.correct_answer % 4 + 1, "sure")
            Clock.advance(minutes=3)
        Clock.advance(days=2)
        g.adaptive(B["Q3830"], B["Q3830"].correct_answer, "sure")
        Clock.advance(minutes=4)
        g.adaptive(B["Q0090"], B["Q0090"].correct_answer, "sure")
    scenario("web_adaptive_session", adaptive)

    def quiz(g):
        for qid, conf in (("Q6502", "sure"), ("Q1728", "unsure"), ("Q0016", "guess"), ("Q2551", "sure")):
            q = B[qid]
            g.quiz(q, q.correct_answer, conf)
            Clock.advance(minutes=2)
        g.quiz(B["Q1303"], B["Q1303"].correct_answer % 4 + 1, "sure")
    scenario("web_adaptive_quiz", quiz)

    def spaced(g):
        a, sib = B["Q0082"], B["Q4017"]
        g.quiz(a, a.correct_answer, "sure")
        Clock.advance(days=8)
        g.quiz(a, a.correct_answer, "sure", where="spaced_review")
        Clock.advance(minutes=10)
        g.quiz(sib, sib.correct_answer, "sure")
    scenario("web_spaced_review_then_sibling", spaced)

    def pbq_again(g):
        p = PBQS["PBQ-0002"]
        g.pbq(p, S.solution_responses(p, partial=True), "unsure")
        Clock.advance(minutes=5)
        g.pbq(p, S.solution_responses(p), "sure")  # "Try again"
        Clock.advance(minutes=5)
        g.pbq(PBQS["PBQ-0009"], S.solution_responses(PBQS["PBQ-0009"]), "sure")
    scenario("web_pbq_practice_try_again", pbq_again)

    for mode in ts.MODES:
        for feedback in ("immediate", "end"):
            def fixed(g, mode=mode, feedback=feedback):
                plan = ts.build_session({"objectives": ["2.1"]}, 8, mode=mode, seed=1, feedback=feedback,
                                        include_pbqs=mode == "custom_quiz")
                state = ts.start_session(plan, accept_shortfall=True)
                for i, it in enumerate(state["items"]):
                    Clock.advance(seconds=40)
                    if it["kind"] == "mcq":
                        q = B[it["id"]]
                        state = ts.answer_mcq(state, i, q.correct_answer if i % 3 else q.correct_answer % 4 + 1,
                                              "sure")[0]
                    else:
                        state = ts.answer_pbq(state, i, S.solution_responses(PBQS[it["id"]]), "sure")[0]
                    if feedback == "immediate":
                        Clock.advance(seconds=5)
                        gate.session_item_feedback(mode, state["session_id"], i)
                Clock.advance(minutes=1)
                ts.finish_session(mode, state["session_id"])
                Clock.advance(minutes=1)
                gate.session_review(ts.load_session(mode))  # the results page
                Clock.advance(days=9)
                gate.session_review(ts.load_session(mode))  # reopened later
            scenario(f"web_{mode}_{feedback}", fixed)

    def sequential(g):  # what page_sequential does: goto, lesson read, next -> serve -> answer
        ts.sequential_goto("1.1")
        ts.sequential_mark_lesson("1.1")
        for _ in range(3):
            step = ts.sequential_next("1.1")
            if not isinstance(step, dict) or step.get("kind") != "question":
                break
            served = step if step.get("attempt_id") else ts.sequential_serve("1.1", step)
            Clock.advance(seconds=30)
            q = B[served["question_id"]]
            ts.sequential_answer("1.1", served["attempt_id"], q.correct_answer, "sure")
            Clock.advance(minutes=1)
    scenario("web_sequential", sequential)

    def cli_quiz(g):
        with patch.object(cli, "HISTORY_PATH", g.dir / "study_history.json"):
            for qid in ("Q6502", "Q1728"):
                rec, _ = ws.record_attempt(B[qid], B[qid].correct_answer, "sure", ws.new_attempt_id(), interface="cli")
                Clock.advance(seconds=2)
                cli._record_cli_reveal(rec)
                Clock.advance(minutes=1)
    scenario("cli_quiz", cli_quiz)

    def cli_pbq(g):
        p = PBQS["PBQ-0009"]
        responses = S.solution_responses(p)
        fp = evidence.pbq_fingerprint(p)
        rec, _ = ws.record_pbq_attempt(p, __import__("security_plus_engine.pbq", fromlist=["x"]).grade(p, responses),
                                       "sure", ws.new_attempt_id(), interface="cli", content_fingerprint=fp,
                                       responses=responses)
        Clock.advance(seconds=2)
        ts.reveal_exposure("cli_pbq_practice", rec["attempt_id"], [(rec["attempt_id"], p["pbq_id"], "pbq",
                                                                    rec["attempt_id"], fp)], ts.minute_bucket(),
                           ledger_path=ws.exposure_ledger_path(), reveal_kind="immediate")
    scenario("cli_pbq_practice", cli_pbq)

    def cli_adaptive(g):
        sid = "clisess"
        for qid in ("Q0082", "Q4017"):
            q = B[qid]
            aid = ws.new_attempt_id()
            now = Clock.current
            record, _ = adaptive_session.after_answer(q, q.correct_answer, "sure", ws.read_history(),
                                                      ws.read_pbq_history(), now, None, session_id=sid,
                                                      questions=QUESTIONS, attempt_id=aid)
            extras = {k: record.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
            saved, _ = ws.record_attempt(q, q.correct_answer, "sure", aid, extras=extras, interface="cli")
            Clock.advance(seconds=2)
            ts.reveal_exposure("cli_adaptive_session", sid, [(aid, qid, "mcq", aid, saved.get("content_fingerprint"))],
                               ts.minute_bucket(), ledger_path=ws.exposure_ledger_path(), reveal_kind="immediate")
            Clock.advance(minutes=2)
    scenario("cli_adaptive_session", cli_adaptive)

    for interface in ("web", "cli"):
        for mode in ("full", "partial", "blank"):
            def mock(g, interface=interface, mode=mode):
                from tests.test_round14 import HonestMockQualifiesTests
                HonestMockQualifiesTests.sit(g, mode, interface)
                Clock.advance(days=1)
            scenario(f"{interface}_mock_{mode}", mock)

    rows = json.loads(evidence.REVISIONS_PATH.read_text(encoding="utf-8"))["revisions"]
    for n, row in enumerate(rows):
        def pre(g, row=row):
            q = B[row["question_id"]]
            t0 = evidence.utc_time(row["revised_at"]) - timedelta(days=2)
            recs = []
            for k, (answer, stored) in enumerate(((q.correct_answer, True), (q.correct_answer % 4 + 1, False),
                                                  (q.correct_answer, False), (q.correct_answer % 4 + 1, True))):
                rec = history.create_attempt_record(q, answer, stored, "sure", timestamp=(t0 + timedelta(hours=k))
                                                    .isoformat())
                rec.update(content_fingerprint=row["previous_fingerprint"], attempt_id=f"pre{k}")
                rec["mastery_evidence"]["sure_correct"] = stored
                recs.append(rec)
            g.write_hist(recs)
            Clock.current = max(Clock.current, evidence.utc_time(row["revised_at"]) + timedelta(days=1))
            if q.purpose == "assessment":  # a knowledge check is never saved to quiz history
                g.quiz(q, q.correct_answer, "sure")
        scenario(f"revision_{n:02d}_{row['question_id']}", pre)

    def unrecorded(g):
        q = B["Q3283"]
        g.quiz(q, q.correct_answer, "sure")
    scenario("revision_unrecorded_edit_Q3283", unrecorded, bank_edit={"Q3283": " UNRECORDED EDIT"})

    for d in list(made):  # provenance stripped (legacy-shaped ledger rows, owner Q6)
        if d.name.startswith(("web_", "cli_")):
            s = out / (d.name + "__stripped")
            shutil.copytree(d, s)
            led = _rows(s / "exposure_ledger.json")
            (s / "exposure_ledger.json").write_text(json.dumps([
                {k: v for k, v in r.items() if k not in ("reveal_kind", "attempt_id", "content_fingerprint",
                                                         "session_id")} for r in led]), encoding="utf-8")
            made.append(s)

    from tests.test_round14 import fuzz_cases
    for n, (which, field, i) in enumerate(fuzz_cases(14, 100)):
        d = out / f"fuzz_{n:03d}_{which}_{field}"
        d.mkdir(parents=True)
        for f, rows_ in (("study_history.json", i.study), ("pbq_history.json", i.pbq),
                         ("mock_exam_history.json", i.mock), ("exposure_ledger.json", i.ledger)):
            (d / f).write_text(json.dumps(rows_, default=str), encoding="utf-8")
        (d / "meta.json").write_text(json.dumps({"now": i.now.isoformat(), "imported": True}), encoding="utf-8")
        made.append(d)
    print(f"wrote {len(made)} histories to {out}")
    return 0


# ===================================================================================================== dump

def _hook():
    """Wrap both context constructors: every context built is recorded (constructor, rows, rejected reasons)."""
    from security_plus_engine import evidence
    log = []
    for name in ("build_context", "consumer_context"):
        orig = getattr(evidence, name)

        def wrapped(*a, __orig=orig, __name=name, **kw):
            ctx = __orig(*a, **kw)
            try:
                rej = sorted(r["reason"] for r in ctx.rejected)
            except Exception as exc:  # noqa: BLE001
                rej = [f"error:{type(exc).__name__}"]
            log.append((__name, len(rej), tuple(rej)))
            return ctx
        setattr(evidence, name, wrapped)
    return log


def _levels(m):
    return {c: {d: v.get("level") for d, v in dims.items() if isinstance(v, dict) and "level" in v}
            for c, dims in m.items()}


def dump_dir(d, log):
    from security_plus_engine.main import QUESTIONS
    from security_plus_engine import evidence, learning, mastery, readiness, progress, study_plan, curriculum
    from security_plus_engine import readiness_tracker as rt, pbq as pbq_engine
    from tests.round14_support import jsonable
    d = Path(d)
    meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else {}
    if "error" in meta:
        return {"writer_error": meta["error"]}
    now = datetime.fromisoformat(meta.get("now") or "2026-12-01T00:00:00+00:00")
    study, pbqh = _rows(d / "study_history.json"), _rows(d / "pbq_history.json")
    mocks, ledger = _rows(d / "mock_exam_history.json"), _rows(d / "exposure_ledger.json")
    bank = list(QUESTIONS)
    for qid, suffix in (meta.get("bank_edit") or {}).items():
        bank = [dataclasses.replace(q, prompt=q.prompt + suffix) if q.question_id == qid else q for q in bank]
    cids = {q.concept_id for q in bank}
    weights = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}
    out = {}
    start = len(log)

    def run(name, fn):
        try:
            out[name] = jsonable(fn())
        except Exception as exc:  # noqa: BLE001 - recorded as the output
            out[name] = f"EXC {type(exc).__name__}: {str(exc)[:120]}"
    page = lambda: evidence.consumer_context((), mock=mocks, ledger=ledger, session_showings=[],  # noqa: E731
                                             now=now).exposures
    run("mastery", lambda: _levels(mastery.concept_mastery(bank, study, pbqh, now, exposures=page())))
    run("learning_state", lambda: {c: [s["status"], s["distinct_sure_correct"],
                                       {q: v["due"] for q, v in s["questions"].items()}]
                                   for c, s in learning.learning_state(study, cids, now, context=evidence.build_context(
                                       bank, study, pbqh, mocks, ledger, now=now, session_showings=[])).items()})
    run("schedule", lambda: learning.review_schedule(study, cids, now, questions=bank))
    run("due_now", lambda: learning.due_question_ids(bank, study, now))
    run("due_+3d", lambda: learning.due_question_ids(bank, study, now + timedelta(days=3)))

    def ready():
        r = readiness.readiness(bank, study, pbqh, mocks, weights, now, exposure_ledger=ledger, session_showings=[])
        return {"verdict": r["verdict"], "gates": {g["gate"]: g["met"] for g in r["gates"]},
                "concepts_supported": r["concepts_supported"], "concepts_with_evidence": r["concepts_with_evidence"],
                "mcq_unseen": r["mcq"].get("unseen"), "pbq_by_pbq": r["pbq"]["by_pbq"],
                "pbq_not_first": r["pbq"]["not_first_attempts"],
                "mock_exams": [{"qualifying": m["qualifying"], "rejected": m["rejected"],
                                "ineligible_items": m.get("ineligible_items")} for m in r["mock_exams"]["results"]]}
    run("readiness", ready)
    run("tracker", lambda: rt.build_tracker(bank, study, pbqh, mocks, ledger, now=now, session_showings=[], matrix={}))
    run("study_plan", lambda: study_plan.build_plan(bank, study, pbqh, pbq_engine.load_pbqs()[:5], now=now,
                                                    exposures=page()))
    run("progress", lambda: progress.build_report(bank, study, curriculum.load_blueprint(), now=now,
                                                  context=evidence.build_context(bank, study, pbqh, mocks, ledger,
                                                                                 now=now, session_showings=[])))
    out["_contexts"] = [list(x) for x in log[start:]]
    return out


def dump(dirs, path):
    from unittest.mock import patch
    from security_plus_engine import evidence
    log = _hook()
    res = {}
    with patch.object(evidence, "open_session_showings", lambda directory=None: []):
        for d in dirs:
            if Path(d).is_dir() and (Path(d) / "study_history.json").exists():
                res[Path(d).name] = dump_dir(d, log)
    Path(path).write_text(json.dumps(res, sort_keys=True, default=str), encoding="utf-8")
    print(f"dumped {len(res)} histories to {path}")
    return 0


# ===================================================================================================== compare

def compare(old_path, new_path, out=None):
    from tests.round14_support import diff
    old, new = json.loads(Path(old_path).read_text()), json.loads(Path(new_path).read_text())
    report = {"histories": len(new), "changed": {}, "by_consumer": Counter(), "contexts": {}}
    for name in sorted(set(old) | set(new)):
        o, n = old.get(name, {}), new.get(name, {})
        changes = {}
        for consumer in sorted((set(o) | set(n)) - {"_contexts"}):
            paths = diff(o.get(consumer), n.get(consumer))
            if paths:
                changes[consumer] = paths[:40]
                report["by_consumer"][consumer] += 1
        if changes:
            report["changed"][name] = changes
        ro = Counter(r for c in o.get("_contexts", ()) for r in c[2])
        rn = Counter(r for c in n.get("_contexts", ()) for r in c[2])
        report["contexts"][name] = {"old_contexts": len(o.get("_contexts", ())),
                                    "new_contexts": len(n.get("_contexts", ())),
                                    "old_rejected": dict(ro), "new_rejected": dict(rn)}
    report["by_consumer"] = dict(report["by_consumer"])
    text = json.dumps(report, indent=1, sort_keys=True)
    if out:
        Path(out).write_text(text, encoding="utf-8")
    print(f"{len(report['changed'])} of {report['histories']} histories differ; by consumer {report['by_consumer']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("corpus")
    c.add_argument("out")
    d = sub.add_parser("dump")
    d.add_argument("dirs", nargs="+")
    d.add_argument("--out", required=True)
    m = sub.add_parser("compare")
    m.add_argument("old")
    m.add_argument("new")
    m.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "corpus":
        return corpus(a.out)
    if a.cmd == "dump":
        return dump(a.dirs, a.out)
    return compare(a.old, a.new, a.out)


if __name__ == "__main__":
    raise SystemExit(main())
