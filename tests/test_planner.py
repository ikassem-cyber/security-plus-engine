"""Personalised daily study planner (planner.py, QUEUED #2 item 2). Synthetic histories in temp data dirs only
(never data/user). Core tests run under python3; PlannerPageTests (AppTest) need Streamlit (.venv-web)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never touch a pre-set learner data dir
import argparse
import hashlib
import importlib.util
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import curriculum, evidence, history, learning, main, mastery, planner
from security_plus_engine.main import QUESTIONS

NOW = datetime(2026, 11, 9, 12, tzinfo=timezone.utc)
REVIEWED = [q for q in QUESTIONS if q.purpose == "assessment" and not learning.is_retired(q)
            and (q.content_review or {}).get("status") == "independent_agent_reviewed"]
DISTINCT = list({q.concept_id: q for q in REVIEWED}.values())  # one reviewed item per concept
BY_ID = {q.question_id: q for q in QUESTIONS}
HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
FILES = ("study_history.json", "pbq_history.json", "mock_exam_history.json", "exposure_ledger.json")


def rec(q, days_ago, correct, confidence="sure", n=[0], **extras):
    n[0] += 1
    answer = q.correct_answer if correct else q.correct_answer % len(q.options) + 1
    r = history.create_attempt_record(q, answer, correct, confidence, extras=extras or None,
                                      timestamp=(NOW - timedelta(days=days_ago)).isoformat())
    r["attempt_id"] = f"synthetic-{n[0]}"
    return r


class DataDir:
    """A temporary learner data dir with the given files (only files that are passed are created)."""

    def __init__(self, study=None, pbq=None, mocks=None, ledger=None):
        self.tmp = tempfile.TemporaryDirectory(prefix="spe-planner-")
        self.path = Path(self.tmp.name)
        for name, rows in zip(FILES, (study, pbq, mocks, ledger)):
            if rows is not None:
                (self.path / name).write_text(json.dumps(rows, indent=1), encoding="utf-8")

    def snapshot(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.path.rglob("*")) if p.is_file()}

    def plan(self, **kw):
        kw.setdefault("now", NOW)
        return planner.plan_for_data_dir(QUESTIONS, self.path, **kw)

    def cleanup(self):
        self.tmp.cleanup()


def block(plan, kind):
    return next((b for b in plan["blocks"] if b["kind"] == kind), None)


def remediated(plan):
    return [i["concept_id"] for i in block(plan, "remediation")["items"]]


class PlannerCase(unittest.TestCase):
    def data(self, **kw):
        d = DataDir(**kw)
        self.addCleanup(d.cleanup)
        return d


class NoHistoryTests(PlannerCase):
    def test_no_history_learner_gets_new_material_in_official_order(self):
        plan = self.data().plan(minutes=300)
        self.assertEqual([b["kind"] for b in plan["blocks"]][:3], ["review", "remediation", "new"])
        self.assertEqual(block(plan, "review")["count"], 0)
        self.assertEqual(block(plan, "remediation")["count"], 0)
        new = block(plan, "new")
        self.assertGreater(new["count"], 0)
        self.assertEqual(plan["ordering"], "official")
        bp = curriculum.load_blueprint()
        official = [c for o in sorted(bp, key=lambda o: tuple(map(int, o.split(".")))) for c in sorted(bp[o]["concepts"])
                    if c not in bp[o]["retired"]]
        today = [c for item in new["items"] for c in item["concepts"].split(", ")]
        self.assertEqual(today, official[:len(today)], "new material follows official objective order")
        self.assertEqual(plan["status"]["concepts_started"], 0)
        self.assertEqual(plan["status"]["concepts_remaining"], plan["status"]["concepts_total"])
        self.assertTrue(plan["pacing"]["on_track"])
        self.assertEqual(plan["exam_date"], "2027-01-11", "default exam date")
        self.assertTrue(plan["advisory"])
        self.assertIn("does not mean exam readiness", plan["note"])
        self.assertLessEqual(plan["planned_minutes"], 300)
        self.assertEqual(len(plan["calendar"]), (date(2027, 1, 11) - NOW.date()).days)

    def test_calendar_phases_and_mock_days_follow_the_exam_date(self):
        plan = self.data().plan(minutes=300)
        phases = [d["phase"] for d in plan["calendar"]]
        self.assertEqual(phases[0], "build")
        self.assertEqual(phases[-1], "final")
        self.assertEqual(plan["calendar"][-1]["date"], "2027-01-10", "the calendar ends the day before the exam")
        mocks = [d["date"] for d in plan["calendar"] if d["mock_exam"]]
        self.assertEqual(mocks, ["2026-12-14", "2026-12-21", "2026-12-28", "2027-01-04", "2027-01-08"])
        build_mixed = [d for d in plan["calendar"] if d["phase"] == "build" and d["mixed_practice"]]
        self.assertEqual(build_mixed, [], "mixed practice starts in the consolidation phase")
        total = sum(d["new_concepts"] for d in plan["calendar"])
        self.assertEqual(total, plan["status"]["concepts_remaining"])
        target = plan["pacing"]["content_target_date"]
        self.assertTrue(all(d["new_concepts"] == 0 for d in plan["calendar"] if d["date"] > target))


class WeakAndReviewTests(PlannerCase):
    def test_weak_concepts_get_lesson_plus_targeted_practice(self):
        qs = DISTINCT[:3]
        d = self.data(study=[rec(q, 2, False) for q in qs])
        plan = d.plan(minutes=120)
        rem = block(plan, "remediation")
        self.assertEqual(set(remediated(plan)), {q.concept_id for q in qs})
        for item in rem["items"]:
            self.assertIn("currently missed", item["reasons"])
            self.assertIn("'sure'", item["reasons"])
            self.assertIn("--adaptive-session", item["cli"])
            self.assertIn("Study", item["web"])
        self.assertEqual(rem["minutes"], 3 * planner.MIN_PER_REMEDIATION)
        self.assertEqual(plan["status"]["weak_concepts"], 3)
        self.assertEqual(plan["status"]["concepts_started"], 3)

    def test_a_corrected_miss_is_no_longer_weak(self):
        q = DISTINCT[0]
        later = rec(q, 1, True)  # 9 days after the miss: beyond the 7-day revealed-repeat gap
        plan = self.data(study=[rec(q, 10, False), later]).plan(minutes=120)
        self.assertNotIn(q.concept_id, remediated(plan))

    def test_overdue_reviews_come_first_most_overdue_first(self):
        qs = DISTINCT[:5]
        rows = [rec(q, 10 + i, False) for i, q in enumerate(qs)]
        plan = self.data(study=rows).plan(minutes=120)
        self.assertEqual(plan["blocks"][0]["kind"], "review")
        rev = block(plan, "review")
        expected = learning.due_review_queue(learning.schedulable_questions(
            [q for q in QUESTIONS if q.purpose == "assessment"]), rows, NOW)
        self.assertEqual(rev["due_total"], len(expected))
        self.assertEqual([i["question_id"] for i in rev["items"]], [qid for qid, _, _ in expected])
        overdue = [i["days_overdue"] for i in rev["items"]]
        self.assertEqual(overdue, sorted(overdue, reverse=True))
        self.assertGreater(overdue[0], 0)
        self.assertEqual(rev["minutes"], math.ceil(len(expected) * planner.MIN_PER_REVIEW))


class TimeTests(PlannerCase):
    def test_limited_time_caps_blocks_and_warns_honestly(self):
        rows = [rec(q, 12, False) for q in DISTINCT[:20]]
        d = self.data(study=rows)
        plan = d.plan(minutes=10)
        rev = block(plan, "review")
        self.assertEqual(rev["count"], int(10 * planner.REVIEW_SHARE_CAP // planner.MIN_PER_REVIEW))
        self.assertLess(rev["count"], rev["due_total"])
        text = " ".join(plan["warnings"])
        self.assertIn("carry over", text)
        self.assertIn("Not enough time", text)
        self.assertFalse(plan["pacing"]["on_track"])
        self.assertGreater(plan["pacing"]["required_minutes_per_day"] or planner.MAX_MINUTES + 1, 10)
        self.assertGreater(plan["pacing"]["concepts_not_reached"], 0)
        self.assertEqual(plan["ordering"], "weight_priority", "insufficient time: highest-weight domains first")
        for minutes in (10, 25, 60, 120, 300, 720):
            with self.subTest(minutes=minutes):
                p = d.plan(minutes=minutes)
                self.assertLessEqual(p["planned_minutes"], minutes)
                self.assertTrue(all(day["planned_minutes"] <= minutes for day in p["calendar"]))

    def test_weight_priority_puts_the_heaviest_domain_first(self):
        plan = self.data().plan(minutes=30)
        self.assertEqual(plan["ordering"], "weight_priority")
        self.assertEqual({i["domain"] for i in block(plan, "new")["items"]}, {"4.0"})
        self.assertIn("HIGHEST-WEIGHT", block(plan, "new")["why"])

    def test_more_time_never_reaches_fewer_concepts(self):
        d = self.data()
        reached = [d.plan(minutes=m)["status"]["concepts_remaining"] - d.plan(minutes=m)["pacing"]["concepts_not_reached"]
                   for m in (20, 60, 120, 240)]
        self.assertEqual(reached, sorted(reached))

    def test_invalid_inputs_are_rejected(self):
        d = self.data()
        for bad in (0, 5, 721, "abc", True):
            with self.subTest(minutes=bad), self.assertRaises(planner.PlanInputError):
                d.plan(minutes=bad)
        with self.assertRaises(planner.PlanInputError):
            d.plan(exam_date="2027-13-40")
        self.assertEqual(d.plan(exam_date="2027-02-01")["exam_date"], "2027-02-01", "configurable exam date")


class ExamDateTests(PlannerCase):
    def test_past_exam_date_warns_and_plans_no_new_material(self):
        q = DISTINCT[0]
        plan = self.data(study=[rec(q, 10, False)]).plan(exam_date="2026-10-01")
        self.assertEqual(plan["phase"], "past")
        self.assertLess(plan["days_left"], 0)
        self.assertIn("in the past", plan["warnings"][0])
        self.assertEqual(plan["calendar"], [])
        self.assertEqual(block(plan, "new")["count"], 0)
        self.assertGreaterEqual(block(plan, "review")["count"], 1, "reviews still offered")
        self.assertIsNone(block(plan, "mock"))

    def test_exam_today_is_light_review_only(self):
        plan = self.data(study=[rec(DISTINCT[0], 10, False)]).plan(exam_date=NOW.date())
        self.assertEqual(plan["phase"], "exam_day")
        self.assertEqual(block(plan, "new")["count"], 0)
        self.assertEqual(block(plan, "remediation")["count"], 0)
        self.assertIsNone(block(plan, "mock"))
        self.assertIsNone(block(plan, "pbq"))
        self.assertLessEqual(block(plan, "review")["minutes"], 30)

    def test_near_exam_adds_mixed_practice_and_mocks(self):
        d = self.data()
        near = d.plan(exam_date=NOW.date() + timedelta(days=10), minutes=60)
        self.assertEqual(near["phase"], "final")
        mixed = block(near, "mixed")
        self.assertIsNotNone(mixed)
        self.assertEqual(sum(i["questions"] for i in mixed["items"]), 10)
        self.assertEqual({i["domain"] for i in mixed["items"]}, {"1.0", "2.0", "3.0", "4.0", "5.0"})
        self.assertTrue(any("Not enough time" in w or "final-review phase" in w for w in near["warnings"]))
        self.assertTrue(all(day["mixed_practice"] or day["mock_exam"] or day["mock_needs_longer_session"]
                            for day in near["calendar"]))
        mock_day = d.plan(exam_date=NOW.date() + timedelta(days=7), minutes=150)
        self.assertEqual(block(mock_day, "mock")["minutes"], planner.MIN_MOCK)
        self.assertTrue(mock_day["calendar"][0]["mock_exam"])
        short = d.plan(exam_date=NOW.date() + timedelta(days=7), minutes=60)
        self.assertIsNone(block(short, "mock"))
        self.assertIsNotNone(block(short, "mixed"))
        self.assertTrue(any("cannot be split" in w for w in short["warnings"]))
        far = d.plan(exam_date=NOW.date() + timedelta(days=100), minutes=60)
        self.assertIsNone(block(far, "mixed"))
        self.assertIsNone(block(far, "mock"))

    def test_a_recent_mock_postpones_the_next_one(self):
        mock = {"record_type": "mock_exam", "schema_version": 1, "started_at": (NOW - timedelta(days=1, hours=2)).isoformat(),
                "submitted_at": (NOW - timedelta(days=1)).isoformat(), "items": []}
        plan = self.data(mocks=[mock]).plan(exam_date=NOW.date() + timedelta(days=7), minutes=150)
        self.assertIsNone(block(plan, "mock"))
        self.assertIn("mock was taken in the last 2 days", block(plan, "mixed")["why"])


class DeterminismAndReadOnlyTests(PlannerCase):
    def test_output_is_deterministic_and_json_serialisable(self):
        rows = [rec(q, 3 + i, i % 2 == 0, "sure" if i % 3 else "guess") for i, q in enumerate(DISTINCT[:12])]
        d = self.data(study=rows)
        a, b = d.plan(minutes=75), d.plan(minutes=75)
        self.assertEqual(a, b)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertEqual(planner.render_plan(a), planner.render_plan(b))

    def test_read_only_files_unchanged_byte_for_byte_and_nothing_created(self):
        rows = [rec(q, 5 + i, i % 2 == 0) for i, q in enumerate(DISTINCT[:8])]
        pbq_rows = [{"record_type": "pbq_attempt", "pbq_id": "PBQ-0001", "fraction": 0.5, "confidence": "sure",
                     "timestamp": (NOW - timedelta(days=3)).isoformat(), "attempt_id": "p1"}]
        ledger = [{"record_type": "exposure", "item_id": DISTINCT[20].question_id, "kind": "mcq",
                   "timestamp": (NOW - timedelta(days=2)).isoformat(), "context": "mock_exam"}]
        d = self.data(study=rows, pbq=pbq_rows, mocks=[], ledger=ledger)
        before = d.snapshot()
        plan = d.plan(minutes=90)
        main.show_plan(90, None, directory=d.path, now=NOW, out=lambda *_: None)
        self.assertEqual(d.snapshot(), before, "history files unchanged byte-for-byte; no file created")
        self.assertTrue(plan["blocks"])

    def test_build_plan_does_not_mutate_inputs_and_requires_a_context(self):
        rows = [rec(q, 4, False) for q in DISTINCT[:3]]
        snap = deepcopy(rows)
        ctx = evidence.build_context(QUESTIONS, rows, now=NOW)
        exp = evidence.collect_exposures((), (), [], [], [], NOW)
        planner.build_plan(QUESTIONS, rows, [], [], [], context=ctx, mastery_exposures=exp, now=NOW)
        self.assertEqual(rows, snap)
        with self.assertRaises(ValueError):
            planner.build_plan(QUESTIONS, rows, [], [], [], context=None, mastery_exposures=exp, now=NOW)

    def test_malformed_history_fails_closed(self):
        d = self.data()
        (d.path / "study_history.json").write_text("{not json", encoding="utf-8")
        before = d.snapshot()
        with self.assertRaises(history.HistoryFormatError):
            d.plan()
        out = StringIO()
        self.assertEqual(main.show_plan(directory=d.path, now=NOW, out=out.write), 1)
        self.assertIn("nothing was changed", out.getvalue())
        self.assertEqual(d.snapshot(), before)


class EvidenceIntegrityTests(PlannerCase):
    def test_provisional_attempts_are_never_evidence_or_progress(self):
        q = DISTINCT[1]
        plan = self.data(study=[rec(q, 2, False, provisional=True)]).plan(minutes=120)
        self.assertNotIn(q.concept_id, remediated(plan))
        self.assertEqual(plan["status"]["concepts_started"], 0)
        control = self.data(study=[rec(q, 2, False)]).plan(minutes=120)
        self.assertIn(q.concept_id, remediated(control), "control: the same miss, not provisional, is weak")

    def test_retired_and_unreviewed_items_are_never_evidence(self):
        retired = [BY_ID[i] for i in ("Q2285", "Q2341") if i in BY_ID and learning.is_retired(BY_ID[i])]
        unreviewed = [q for q in QUESTIONS if q.purpose == "assessment" and q.question_id in
                      learning.unreviewed_question_ids([q])]
        items = retired + unreviewed
        if not items:
            self.skipTest("the bank has no retired or unreviewed assessment items")
        plan = self.data(study=[rec(q, 2, False) for q in items]).plan(minutes=120)
        self.assertEqual(plan["status"]["concepts_started"], 0)
        self.assertEqual(remediated(plan), [])
        self.assertEqual(block(plan, "review")["due_total"], 0, "never scheduled for review")

    def test_revealed_repeat_does_not_clear_a_weakness(self):
        q = DISTINCT[2]
        miss = rec(q, 2, False)
        repeat = {**rec(q, 2, True), "timestamp": (NOW - timedelta(days=2) + timedelta(minutes=5)).isoformat()}
        ctx = evidence.build_context(QUESTIONS, [miss, repeat], now=NOW)
        self.assertEqual(ctx.verdict(repeat).blocker, "revealed_repeat", "fixture: the engine calls it a repeat")
        plan = self.data(study=[miss, repeat]).plan(minutes=120)
        self.assertIn(q.concept_id, remediated(plan), "a correct answer right after the reveal is not evidence")

    def test_ledger_exposure_makes_a_later_correct_answer_a_repeat(self):
        q = DISTINCT[3]
        shown = {"record_type": "exposure", "item_id": q.question_id, "kind": "mcq", "context": "mock_exam",
                 "timestamp": (NOW - timedelta(days=3)).isoformat()}
        miss, fix = rec(q, 20, False), rec(q, 2, True)  # the 'fix' comes one day after a ledger showing
        control = self.data(study=[miss, fix]).plan(minutes=120)
        self.assertNotIn(q.concept_id, remediated(control), "control: 18 days after the miss the fix counts")
        plan = self.data(study=[miss, fix], ledger=[shown]).plan(minutes=120)
        self.assertIn(q.concept_id, remediated(plan), "the exposure ledger is part of the evidence context")

    def test_at_risk_matches_mastery_v7(self):
        rows = [rec(q, 20 + i, True) for i, q in enumerate(DISTINCT[:4])] + [rec(q, 1, False) for q in DISTINCT[:4]]
        plan = self.data(study=rows).plan(minutes=240)
        state = mastery.concept_mastery(QUESTIONS, rows, [], NOW, exposures=evidence.collect_exposures((), (), [], [], [], NOW))
        at_risk = {c for c, s in state.items() if any(s[d]["level"] == "at_risk" for d in mastery.CORE)}
        self.assertEqual(plan["status"]["at_risk_concepts"], len(at_risk))
        self.assertTrue(at_risk <= set(remediated(plan)), "every at-risk concept is remediated (4 fit in 240 min)")


class CliTests(PlannerCase):
    @staticmethod
    def args(**over):
        base = dict(adaptive=False, limit=None, objective=None, review=False, lessons=False, lesson=None,
                    exercise=None, coverage=None, study=None, progress=False, pbq=None, mock=False, readiness=False,
                    acronyms=None, adaptive_session=None, plan=False, minutes=None, exam_date=None)
        base.update(over)
        return argparse.Namespace(**base)

    def test_plan_flag_prints_the_plan_from_the_data_dir(self):
        d = self.data(study=[rec(DISTINCT[0], 10, False)])
        before = d.snapshot()
        out = StringIO()
        with patch.dict(_os.environ, {"SPE_DATA_DIR": str(d.path)}), redirect_stdout(out):
            self.assertEqual(main.main(self.args(plan=True, minutes=45, exam_date="2027-01-11")), 0)
        text = out.getvalue()
        self.assertIn("Study plan for", text)
        self.assertIn("45 min/day", text)
        self.assertIn("Overdue spaced reviews", text)
        self.assertIn("Calendar to the exam", text)
        self.assertIn("Advisory only", text)
        self.assertEqual(d.snapshot(), before)

    def test_plan_options_are_validated(self):
        for over, needle in ((dict(plan=True, exam_date="11/01/2027"), "not a valid YYYY-MM-DD"),
                             (dict(plan=True, minutes=3), "between"),
                             (dict(minutes=30), "can only be used with --plan"),
                             (dict(progress=True, exam_date="2027-01-11"), "can only be used with --plan"),
                             (dict(plan=True, progress=True), "Choose one mode")):
            out = StringIO()
            with self.subTest(over=over), patch.dict(_os.environ, {"SPE_DATA_DIR": tempfile.gettempdir() + "/spe-none"}), \
                    redirect_stdout(out):
                self.assertEqual(main.main(self.args(**over)), 2)
                self.assertIn(needle, out.getvalue())


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class PlannerPageTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        from security_plus_engine import web_service as ws
        self.AppTest, self.ws = AppTest, ws
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                            ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            p = patch.object(ws, name, self.dir / fname)
            p.start()
            self.addCleanup(p.stop)
        self.app_path = str(Path(ws.__file__).with_name("web_app.py"))

    def open(self):
        at = self.AppTest.from_file(self.app_path, default_timeout=120).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value("Study Planner").run()
        self.assertFalse(at.exception, at.exception)
        return at

    @staticmethod
    def text(at):
        return "\n".join(str(e.value) for kind in ("markdown", "caption", "info", "warning", "error", "header",
                                                   "subheader") for e in getattr(at, kind))

    def digest(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.dir.iterdir()) if p.is_file()}

    def test_page_renders_plan_with_inputs_and_never_writes(self):
        q = DISTINCT[0]
        miss = history.create_attempt_record(q, q.correct_answer % len(q.options) + 1, False, "sure",
                                             timestamp=(datetime.now(timezone.utc) - timedelta(days=10)).isoformat())
        (self.dir / "study_history.json").write_text(json.dumps([miss]), encoding="utf-8")
        before = self.digest()
        at = self.open()
        text = self.text(at)
        self.assertIn("Study Planner", [h.value for h in at.header])
        self.assertIn("Advisory only", text)
        self.assertIn("1. Overdue spaced reviews", text)
        self.assertIn("2. Weak-concept remediation", text)
        self.assertIn("3. New material", text)
        self.assertIn("Calendar to the exam", text)
        self.assertIn(q.question_id, json.dumps([str(t.value) for t in at.table]))
        at.number_input(key="planner-minutes").set_value(15).run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("Not enough time" in w.value for w in at.warning))
        at.date_input(key="planner-exam-date").set_value(date(2026, 1, 1)).run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("in the past" in w.value for w in at.warning))
        self.assertNotIn("Calendar to the exam", self.text(at))
        self.assertEqual(self.digest(), before, "the page never writes learner files")

    def test_malformed_history_shows_an_error_not_a_plan(self):
        (self.dir / "study_history.json").write_text("[1, 2", encoding="utf-8")
        before = self.digest()
        at = self.open()
        self.assertTrue(at.error)
        self.assertNotIn("Overdue spaced reviews", self.text(at))
        self.assertEqual(self.digest(), before)


class PagesListTests(unittest.TestCase):
    def test_study_planner_is_appended_at_the_end_of_pages(self):
        src = (Path(planner.__file__).with_name("web_app.py")).read_text(encoding="utf-8")
        start = src.index("PAGES = (")
        pages = src[start:src.index(")", start)]
        self.assertTrue(pages.rstrip().endswith('"Study Planner"'))
        self.assertIn('"Study Planner": page_planner', src)
        self.assertNotIn("import streamlit", Path(planner.__file__).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
