"""Regression tests for the 2026-11-08 browser/acceptance web fixes (docs/completion/browser-test-report.md):
AC-02 reachability shown honestly, AC-04 full bank to after_pbq, BR-01 rounded mock tables, policy versions derived from the policy files, BR-05 text status markers, BR-03 focus ring CSS.

Service-level checks run everywhere; AppTest checks need .venv-web. Every path is a temp file; learner data is never
touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from security_plus_engine import adaptive_session, learning, mastery, pbq as pbq_engine, web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
GLYPHS = ("✅", "❌", "⚠️", "✓", "✗")
UNREACHABLE = "Cannot be demonstrated yet: not enough reviewed questions"


class PolicyVersionWordingTests(unittest.TestCase):
    """The adaptive explanation names the policy versions read from the policy sources, never hard-coded ones."""

    _objective = None

    @classmethod
    def objective(cls):
        """The mastery version is named where the spacing hold is explained. 1.1 triggered that hold within three
        sure-correct answers while levels came from the labels; with the reviewed evidence levels installed (policy v6)
        1.1-C01's next item is of another dimension, so the first objective whose session reaches the hold is used
        (1.1 first). The behaviour under test is unchanged."""
        if cls._objective is None:
            objectives = sorted({q.objective_id for q in ws.questions_by_id().values()},
                                key=lambda o: tuple(int(x) for x in o.split(".")))
            cls._objective = next(o for o in ["1.1"] + objectives
                                  if "kept for a later sitting (mastery policy" in cls._run(o))
        return cls._objective

    def _explanations(self):
        return self._run(self.objective())

    @staticmethod
    def _run(objective):
        qs = list(ws.questions_by_id().values())
        by_id = ws.questions_by_id()
        now = datetime.now(timezone.utc)
        step = adaptive_session.start(qs, [], [], now, objective)
        hist, texts = [], []
        for _ in range(3):
            q = by_id[step.question_id]
            rec, step = adaptive_session.after_answer(q, q.correct_answer, "sure", hist, [], now, step.to_dict(),
                                                      session_id="t", objective=objective, questions=qs)
            hist.append(rec)
            texts.append(step.explanation)
            if not step.question_id:
                break
        return " ".join(texts)

    def test_versions_follow_the_policy_sources(self):
        real = mastery.load_policy()
        fake = copy.deepcopy(real)
        fake["policy_version"] = 77
        with patch.object(mastery, "load_policy", return_value=fake), patch.object(learning, "POLICY_VERSION", 5):
            text = self._explanations()
        self.assertIn("mastery policy v77", text)
        self.assertIn("review policy v5", text)
        self.assertNotIn("mastery policy v2", text)
        self.assertNotIn("review policy v1", text)

    def test_current_wording_matches_the_policy_file(self):
        text = self._explanations()
        version = json.loads(mastery.POLICY_PATH.read_text(encoding="utf-8"))["policy_version"]
        self.assertIn(f"mastery policy v{version}", text)
        self.assertIn(f"review policy v{learning.POLICY_VERSION}", text)


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class WebBrowserFixTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.paths = {"HISTORY_PATH": d / "study_history.json", "PBQ_HISTORY_PATH": d / "pbq_history.json",
                      "MOCK_HISTORY_PATH": d / "mock.json", "MOCK_PROGRESS_PATH": d / "mock_in_progress.json"}
        for name, value in self.paths.items():
            p = patch.object(ws, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def app(self, page):
        at = self.AppTest.from_file(APP, default_timeout=120).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value(page).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def load(self, name):
        p = self.paths[name]
        return json.loads(p.read_text()) if p.exists() else []

    @staticmethod
    def text(at):
        kinds = ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader", "code")
        return "\n".join(str(e.value) for k in kinds for e in getattr(at, k))

    @staticmethod
    def tables(at):
        return [t.value for t in at.table]

    # --- AC-02 ------------------------------------------------------------------------------------------------------

    def test_objective_mastery_says_unreachable_concepts_cannot_be_demonstrated(self):
        # 4.5-C01 was the example under mastery policy v4; a PBQ makes it reachable under v5 (intended), and content
        # batches keep shrinking the set, so the example is the first live unreachable concept.
        reach = mastery.reachability(list(ws.questions_by_id().values()))
        unreachable = mastery.reachability_summary(reach)["unreachable_concepts"]
        if not unreachable:
            self.skipTest("no unreachable concept left in the live bank")
        EX = unreachable[0]
        OBJ = EX.split("-")[0]
        self.assertIn(EX, unreachable)
        at = self.app("Objective Mastery")
        summary = self.tables(at)[0]
        self.assertIn("cannot be demonstrated yet", summary.columns)
        row = summary[summary["objective"] == OBJ].iloc[0]
        self.assertEqual(int(row["cannot be demonstrated yet"]),
                         sum(1 for c in unreachable if c.startswith(OBJ + "-")))
        self.assertIn("not a sign that you are weak", self.text(at))
        at.selectbox(key="mastery-objective").set_value(OBJ).run()
        self.assertFalse(at.exception, at.exception)
        detail = self.tables(at)[1]
        c01 = detail[detail["concept"] == EX].iloc[0]
        for d in mastery.CORE:  # no learner data: every dimension states the bank reason, not "no evidence"
            r = reach[EX][d]
            self.assertEqual(c01[d], f"{UNREACHABLE} ({r['reviewed_items']} of {r['needed']})")
        # a reachable dimension of another concept shows the learner state, never the unreachable reason
        reachable = next(c for c in reach if c.startswith(OBJ + "-") and reach[c]["application"]["reachable"])
        self.assertEqual(detail[detail["concept"] == reachable].iloc[0]["application"], "No evidence yet")

    def test_learner_level_and_unreachable_reason_are_both_shown(self):
        from security_plus_engine import web_app
        self.assertEqual(web_app.dimension_text({"level": "emerging"}, {"reachable": False, "reviewed_items": 1,
                                                                         "needed": 2}),
                         "Emerging; cannot be demonstrated yet: not enough reviewed questions (1 of 2)")
        self.assertEqual(web_app.dimension_text({"level": "demonstrated", "basis": "implied"}, {"reachable": True}),
                         "Demonstrated (implied)")
        self.assertEqual(web_app.dimension_text(None, {"reachable": True}), "No evidence yet")

    def test_readiness_lists_unreachable_concepts_as_a_content_gap(self):
        at = self.app("Readiness")
        text = self.text(at)
        live = mastery.reachability_summary(mastery.reachability(list(ws.questions_by_id().values())))
        if not live["unreachable_concepts"]:
            # Reviewed levels installed (policy v6): 718/718 reachable. The page must then claim no content gap; the
            # gap wording itself is checked with a synthetic unreachable concept below.
            self.assertNotIn(UNREACHABLE, text)
            fake = {**live, "unreachable_concepts": ["9.9-C99"]}
            with patch.object(mastery, "reachability_summary", return_value=fake):
                text = self.text(self.app("Readiness"))
            live = fake
        self.assertIn(UNREACHABLE, text)
        self.assertIn(live["unreachable_concepts"][0], text)  # was 4.5-C01 under mastery policy v4
        self.assertIn("gap in the question bank", text)

    def test_objective_mastery_caption_uses_the_policy_file_version(self):
        version = mastery.load_policy()["policy_version"]
        text = self.text(self.app("Objective Mastery"))
        self.assertIn(f"mastery policy v{version}", text)
        self.assertNotIn("mastery policy v2 thresholds", text)

    # --- AC-04 --------------------------------------------------------------------------------------------------

    def _pbq(self, pid):
        at = self.app("PBQ Practice")
        at.selectbox(key="pbq-choice").set_value(pid).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def _submit(self, at, confidence="guess"):
        next(r for r in at.radio if (r.key or "").startswith("pbq-conf-")).set_value(confidence)
        at.run()
        for c in at.checkbox:
            if (c.key or "").startswith("pbq-incomplete-"):
                c.check()
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        self.assertFalse(at.exception, at.exception)

    def test_pbq_remediation_receives_the_whole_bank_including_retired_items(self):
        retired = {q.question_id for q in ws.questions_by_id().values() if learning.is_retired(q)}
        self.assertTrue(retired, "the bank has retired items (O-3)")
        seen = []
        real = adaptive_session.after_pbq

        def spy(item, result, questions, *args, **kwargs):
            seen.append({q.question_id for q in questions})
            return real(item, result, questions, *args, **kwargs)
        with patch.object(adaptive_session, "after_pbq", spy):
            at = self._pbq("PBQ-0003")
            w = next(w for w in at.selectbox if (w.key or "").startswith("pbq-") and w.key != "pbq-choice")
            w.set_value(w.options[1])
            self._submit(at)
        self.assertEqual(len(self.load("PBQ_HISTORY_PATH")), 1)
        self.assertEqual(len(seen), 1)
        self.assertTrue(retired <= seen[0], "retired-item history must reach PBQ remediation")
        self.assertEqual(seen[0], set(ws.questions_by_id()))

    # --- BR-05 ------------------------------------------------------------------------------------------------------

    def test_feedback_status_is_text_not_glyphs(self):
        at = self.app("Adaptive Session")
        at.selectbox(key="adaptive-objective").set_value("1.1")
        at.button(key="adaptive-start").click().run()
        next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(1)
        next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value("unsure")
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)
        text = self.text(at)
        self.assertIn("[Correct]**", text)
        self.assertIn("[Wrong]**", text)
        self.assertIn("(your answer)", text)
        for g in GLYPHS:
            self.assertNotIn(g, text)

    def test_pbq_result_status_is_text_not_glyphs(self):
        at = self._pbq("PBQ-0001")
        ms = next(w for w in at.multiselect if (w.key or "").startswith("pbq-"))
        ms.set_value([ms.options[0]])
        self._submit(at)
        text = self.text(at)
        self.assertIn("Debrief", text)
        self.assertRegex(text, r"\[(Correct|Wrong)\]\*\*")
        for g in GLYPHS:
            self.assertNotIn(g, text)

    # --- BR-01 ------------------------------------------------------------------------------------------------------

    def test_mock_result_tables_are_rounded_percentages(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        items = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["form"]["items"]
        if items[0]["kind"] == "mcq":
            next(r for r in at.radio if (r.key or "").endswith("-0-a")).set_value(1)
            next(r for r in at.radio if (r.key or "").endswith("-0-c")).set_value("sure")
            next(b for b in at.button if (b.key or "").endswith("-0-save")).click().run()
            self.assertIn("Saved: this answer and confidence are stored", self.text(at))
            self.assertNotIn("✓", self.text(at))
        next(c for c in at.checkbox if (c.key or "").endswith("-confirm")).check()
        next(b for b in at.button if (b.key or "").endswith("-submit")).click().run()
        at.run()
        self.assertFalse(at.exception, at.exception)
        self.assertRegex(next(s.value for s in at.subheader if s.value.startswith("Result:")),
                         r"^Result: \d+(\.\d)?% raw \(")
        parts, domains = self.tables(at)[:2]
        for frame in (parts, domains):
            for value in frame["percent"]:
                self.assertIsInstance(value, str)
                self.assertRegex(value, r"^(-|\d+(\.\d)?%)$")
            for col in ("points", "max"):
                for value in frame[col]:
                    self.assertRegex(str(value), r"^\d+(\.\d{1,2})?$", f"{col} not rounded: {value!r}")
        at.button(key="mock-close").click().run()
        past = self.tables(at)[0]  # past results: same formatting
        self.assertRegex(str(past["raw %"].iloc[0]), r"^\d+(\.\d)?%$")

    # --- BR-03 ------------------------------------------------------------------------------------------------------

    def test_focus_ring_css_is_injected(self):
        at = self.app("Dashboard")
        html = " ".join(str(getattr(e, "proto", e)) for e in at.get("html")) + \
            " ".join(str(m.value) for m in at.markdown)
        self.assertIn(":focus-visible", html)
        self.assertRegex(html, r"outline: ?3px solid")


if __name__ == "__main__":
    unittest.main()
