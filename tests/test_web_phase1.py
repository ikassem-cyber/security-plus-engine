"""Streamlit UI tests for Phase 1 pages (AppTest; needs .venv-web). Every path is a temp file; learner data untouched.

    .venv-web/bin/python -m unittest tests.test_web_phase1 -v
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class Phase1PageTests(unittest.TestCase):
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
        at = self.AppTest.from_file(APP, default_timeout=90).run()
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

    def test_new_pages_render_without_writing(self):
        for page in ("Adaptive Session", "PBQ Practice", "Mock Exam", "Readiness"):
            with self.subTest(page=page):
                at = self.app(page)
        self.assertFalse(any(p.exists() for p in self.paths.values()), "viewing pages must not write anything")
        self.assertIn("insufficient evidence", self.text(self.app("Readiness")))

    def test_adaptive_session_requires_confidence_saves_once_and_explains(self):
        at = self.app("Adaptive Session")
        at.selectbox(key="adaptive-objective").set_value("2.4")
        at.button(key="adaptive-start").click().run()
        self.assertIn("Why this question", self.text(at))
        answer = next(r for r in at.radio if (r.key or "").startswith("answer-"))
        answer.set_value(1)
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertEqual(self.load("HISTORY_PATH"), [], "no confidence: nothing saved or revealed")
        self.assertNotIn("Every option", self.text(at))
        conf = next(r for r in at.radio if (r.key or "").startswith("confidence-"))
        answer = next(r for r in at.radio if (r.key or "").startswith("answer-"))
        answer.set_value(1)
        conf.set_value("unsure")
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)
        saved = self.load("HISTORY_PATH")
        self.assertEqual(len(saved), 1)
        self.assertIn("adaptive_decision", saved[0])
        self.assertIn("Next step", self.text(at))
        at.run()  # a rerun (e.g. refresh of the same session) must not save again
        self.assertEqual(len(self.load("HISTORY_PATH")), 1)
        at.button(key="adaptive-next").click().run()
        self.assertFalse(at.exception, at.exception)

    def test_every_pbq_renders_without_error_or_leaks(self):
        """Completion plan: 33+ PBQs; each must render in the browser (exhibits shown, no solution text, no exception)."""
        from security_plus_engine import pbq as pbq_engine
        at = self.app("PBQ Practice")
        for item in pbq_engine.load_pbqs():
            with self.subTest(item["pbq_id"]):
                at.selectbox(key="pbq-choice").set_value(item["pbq_id"]).run()
                self.assertFalse(at.exception, at.exception)
                shown = self.text(at)
                for ex in item.get("exhibits", []):
                    self.assertIn(ex["title"], shown)
                self.assertNotIn(item["debrief"][:60], shown, "debrief must not show before submission")
        self.assertEqual(self.load("PBQ_HISTORY_PATH"), [])

    def test_pbq_hides_solutions_requires_confidence_and_records(self):
        at = self.app("PBQ Practice")
        at.selectbox(key="pbq-choice").set_value("PBQ-0003").run()
        before = self.text(at)
        self.assertNotIn("Debrief", before)
        self.assertNotIn("SFTP is file transfer over SSH on one port", before, "no explanation before submission")
        submit = next(b for b in at.button if (b.key or "").startswith("pbq-submit-"))
        submit.click().run()
        self.assertEqual(self.load("PBQ_HISTORY_PATH"), [])
        conf = next(r for r in at.radio if (r.key or "").startswith("pbq-conf-"))
        conf.set_value("guess")
        w = next(w for w in at.selectbox if (w.key or "").startswith("pbq-") and w.key != "pbq-choice")
        w.set_value(w.options[1])
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        # final-run WA-01: a partly blank PBQ needs an explicit confirmation before it is graded and saved
        self.assertIn("blank or incomplete", self.text(at))
        self.assertEqual(self.load("PBQ_HISTORY_PATH"), [])
        next(c for c in at.checkbox if (c.key or "").startswith("pbq-incomplete-")).check()
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        self.assertFalse(at.exception, at.exception)
        saved = self.load("PBQ_HISTORY_PATH")
        self.assertEqual((len(saved), saved[0]["pbq_id"], saved[0]["confidence"]), (1, "PBQ-0003", "guess"))
        text = self.text(at)
        self.assertIn("Debrief", text)
        self.assertIn("Next step", text)

    def test_mock_exam_persists_resumes_after_refresh_and_submits_once(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        progress = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())
        self.assertEqual(len(progress["form"]["items"]), 10)
        text = self.text(at)
        self.assertNotIn("Why:", text)
        first = progress["form"]["items"][0]
        if first["kind"] == "mcq":
            ans = next(r for r in at.radio if (r.key or "").endswith("-0-a"))
            ans.set_value(1)
            next(r for r in at.radio if (r.key or "").endswith("-0-c")).set_value("sure")
            next(b for b in at.button if (b.key or "").endswith("-0-save")).click().run()
            self.assertEqual(json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["responses"], {"0": 1})
        next(b for b in at.button if (b.key or "").endswith("-0-next")).click().run()
        # Refresh / restart: a brand-new app instance resumes from the saved file at the same position.
        at2 = self.app("Mock Exam")
        self.assertIn("Item 2 of 10", self.text(at2))
        self.assertIn("resumes after refresh", self.text(at2))
        next(c for c in at2.checkbox if (c.key or "").endswith("-confirm")).check()
        next(b for b in at2.button if (b.key or "").endswith("-submit")).click().run()
        at2.run()
        self.assertFalse(at2.exception, at2.exception)
        results = self.load("MOCK_HISTORY_PATH")
        self.assertEqual(len(results), 1)
        self.assertFalse(self.paths["MOCK_PROGRESS_PATH"].exists(), "in-progress file removed after submission")
        self.assertIn("raw", self.text(at2))
        self.assertTrue(all(q["kind"] != "mcq" or q["id"] for q in results[0]["items"]))

    def _mock_with_pbq_first(self):
        """Start a 10-item mock and move to its PBQ item; returns (app, index of the PBQ)."""
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        items = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["form"]["items"]
        idx = next(i for i, it in enumerate(items) if it["kind"] == "pbq")
        for _ in range(idx):
            next(b for b in at.button if (b.key or "").endswith("-next")).click().run()
        return at, idx

    def test_mock_pbq_answer_restored_and_blank_pbq_never_saved(self):
        at, idx = self._mock_with_pbq_first()
        next(b for b in at.button if (b.key or "").endswith(f"-{idx}-save")).click().run()  # blank, no confidence
        self.assertNotIn(str(idx), json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["responses"])
        next(r for r in at.radio if (r.key or "").endswith(f"-{idx}-c")).set_value("sure")
        next(b for b in at.button if (b.key or "").endswith(f"-{idx}-save")).click().run()
        self.assertNotIn(str(idx), json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["responses"],
                         "an empty PBQ is unanswered even with a confidence")
        # Fill the first input widget of the PBQ, save, navigate away and back: the answer must still be there.
        widgets = [w for w in list(at.selectbox) + list(at.multiselect) + list(at.text_input) + list(at.text_area)
                   if (w.key or "").startswith(f"mock-") and f"-{idx}-T" in (w.key or "")]
        w = widgets[0]
        if w.type == "selectbox":
            w.set_value(w.options[1])
        elif w.type == "multiselect":
            w.set_value([w.options[0]])
        else:
            w.input("10" if w.type == "text_input" else "deny any any")
        at.run()
        next(b for b in at.button if (b.key or "").endswith(f"-{idx}-save")).click().run()
        saved = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["responses"][str(idx)]
        nav = "-prev" if idx else "-next"
        next(b for b in at.button if (b.key or "").endswith(f"-{idx}{nav}")).click().run()
        back = "-next" if idx else "-prev"
        next(b for b in at.button if (b.key or "").endswith(back)).click().run()
        conf = next(r for r in at.radio if (r.key or "").endswith(f"-{idx}-c"))
        self.assertEqual(conf.value, "sure", "saved confidence restored")
        next(b for b in at.button if (b.key or "").endswith(f"-{idx}-save")).click().run()
        self.assertEqual(json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["responses"][str(idx)], saved,
                         "saving again after navigation must not wipe the answer")

    def test_mock_mcq_choice_kept_on_navigation_and_submit_needs_confirmation(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        items = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())["form"]["items"]
        i = next(n for n, it in enumerate(items) if it["kind"] == "mcq")
        for _ in range(i):
            next(b for b in at.button if (b.key or "").endswith("-next")).click().run()
        next(r for r in at.radio if (r.key or "").endswith(f"-{i}-a")).set_value(2)
        next(r for r in at.radio if (r.key or "").endswith(f"-{i}-c")).set_value("sure")
        next(b for b in at.button if (b.key or "").endswith(f"-{i}-next")).click().run()
        state = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())
        self.assertEqual((state["responses"][str(i)], state["confidence"][str(i)]), (2, "sure"), "kept without Save")
        next(b for b in at.button if (b.key or "").endswith("-submit")).click().run()
        self.assertIn("Tick the confirmation box", self.text(at))
        self.assertTrue(self.paths["MOCK_PROGRESS_PATH"].exists())
        self.assertEqual(self.load("MOCK_HISTORY_PATH"), [])

    def test_corrupt_files_show_errors_not_tracebacks(self):
        # (file, content, page, start button or None). Every case must show st.error, never an exception.
        bad_mock = '[{"record_type": "mock_exam", "submitted_at": "2026-01-01T00:00:00+00:00"}]'
        cases = [("PBQ_HISTORY_PATH", "{not json", "Readiness", None),
                 ("PBQ_HISTORY_PATH", "{not json", "Adaptive Session", "adaptive-start"),
                 ("PBQ_HISTORY_PATH", "{not json", "Mock Exam", "mock-start"),
                 ("PBQ_HISTORY_PATH", "[1]", "Readiness", None),
                 ("PBQ_HISTORY_PATH", "[1]", "Mock Exam", "mock-start"),
                 ("MOCK_HISTORY_PATH", "", "Readiness", None),
                 ("MOCK_HISTORY_PATH", "[1]", "Readiness", None),
                 ("MOCK_HISTORY_PATH", bad_mock, "Readiness", None)]
        for name, content, page, button in cases:
            with self.subTest(file=name, content=content[:12], page=page):
                self.paths[name].write_text(content)
                at = self.app(page)
                if button:
                    at.button(key=button).click().run()
                self.assertFalse(at.exception, at.exception)
                if content == bad_mock:  # a malformed record is ignored as evidence, the page still renders
                    self.assertIn("Verdict", self.text(at))
                else:
                    self.assertTrue(at.error, "a clear error is shown")
                self.assertEqual(self.paths[name].read_text(), content, "the damaged file is left untouched")
                self.paths[name].unlink()

    def test_unresumable_mock_progress_is_kept_aside_with_a_warning(self):
        for content in ("{bad", '{"form": {"items": [{"kind": "mcq", "id": "Q-REMOVED"}]}, "started_at": '
                                '"2026-01-01T00:00:00+00:00", "responses": {}, "confidence": {}, "flagged": [], "position": 0}',
                        '{"form": {"items": [{"kind": "mcq", "id": "Q0001"}]}, "started_at": "x"}'):
            with self.subTest(content=content[:30]):
                self.paths["MOCK_PROGRESS_PATH"].write_text(content)
                at = self.app("Mock Exam")
                self.assertIn("could not be resumed", self.text(at))
                self.assertFalse(self.paths["MOCK_PROGRESS_PATH"].exists())
                kept = list(self.paths["MOCK_PROGRESS_PATH"].parent.glob("mock_in_progress.json.corrupt-*"))
                self.assertTrue(any(k.read_text() == content for k in kept), "original content preserved")
                for k in kept:
                    k.unlink()

    def test_pbq_choice_and_result_survive_page_switch(self):
        at = self.app("PBQ Practice")
        at.selectbox(key="pbq-choice").set_value("PBQ-0003").run()
        next(r for r in at.radio if (r.key or "").startswith("pbq-conf-")).set_value("guess")
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        self.assertIn("A blank PBQ is not graded or saved", self.text(at))
        self.assertEqual(self.load("PBQ_HISTORY_PATH"), [])
        w = next(w for w in at.selectbox if (w.key or "").startswith("pbq-") and w.key != "pbq-choice")
        w.set_value(w.options[1]).run()
        next(c for c in at.checkbox if (c.key or "").startswith("pbq-incomplete-")).check()  # final-run WA-01
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        at.sidebar.radio(key="page").set_value("Readiness").run()
        at.sidebar.radio(key="page").set_value("PBQ Practice").run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(at.selectbox(key="pbq-choice").value, "PBQ-0003")
        self.assertIn("Debrief", self.text(at))
        self.assertEqual(len(self.load("PBQ_HISTORY_PATH")), 1)

    def test_stale_submit_flag_never_submits_a_new_mock(self):
        """Audit M6: a leftover 'mock-submit' flag instantly submitted the next mock (near-zero readiness record)."""
        at = self.app("Mock Exam")
        at.session_state["mock-submit"] = True  # left over from an exam another tab already finished
        at.run()
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(self.load("MOCK_HISTORY_PATH"), [], "nothing submitted")
        self.assertTrue(self.paths["MOCK_PROGRESS_PATH"].exists(), "the new exam is in progress")
        self.assertIn("Item 1 of 10", self.text(at))

    def test_unreadable_progress_file_is_never_overwritten_by_start(self):
        self.paths["MOCK_PROGRESS_PATH"].mkdir()
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(self.paths["MOCK_PROGRESS_PATH"].is_dir(), "left in place")
        self.assertTrue(at.error)
        self.paths["MOCK_PROGRESS_PATH"].rmdir()

    def test_mock_results_survive_refresh_and_tabs_warn_when_moved_elsewhere(self):
        """Audit G4 D6 (result lost on refresh) and D11 (another tab moved the shared exam silently)."""
        a = self.app("Mock Exam")
        a.selectbox(key="mock-size").set_value(10)
        a.button(key="mock-start").click().run()
        b = self.app("Mock Exam")  # second tab on the same exam
        next(x for x in b.button if (x.key or "").endswith("-0-next")).click().run()
        a.run()  # tab A reruns: its exam position was changed elsewhere
        self.assertIn("moved to item 2 in another tab", self.text(a))
        next(c for c in b.checkbox if (c.key or "").endswith("-confirm")).check()
        next(x for x in b.button if (x.key or "").endswith("-submit")).click().run()
        b.run()
        fresh = self.app("Mock Exam")  # refresh / restart: the result is still listed
        self.assertIn("Past mock results (1)", "\n".join(e.label for e in fresh.expander))

    def test_own_navigation_never_shows_the_other_tab_warning(self):
        """Combined review C1: clicking Next in a single tab showed the 'moved in another tab' warning."""
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        next(b for b in at.button if (b.key or "").endswith("-0-next")).click().run()
        next(b for b in at.button if (b.key or "").endswith("-1-prev")).click().run()
        self.assertNotIn("another tab", self.text(at))

    def test_mock_page_tolerates_odd_history_records(self):
        self.paths["MOCK_HISTORY_PATH"].write_text('[{"record_type": "mock_exam", "submitted_at": 5, "overall": 3}]')
        at = self.app("Mock Exam")
        self.assertFalse(at.exception, at.exception)

    def test_today_and_objective_mastery_pages_render_read_only(self):
        for page in ("Today", "Objective Mastery"):
            with self.subTest(page=page):
                at = self.app(page)
                self.assertFalse(at.exception, at.exception)
        self.assertIn("Why:", self.text(self.app("Today")))
        self.assertIn("PREVIEW", self.text(self.app("Objective Mastery")))
        self.assertFalse(any(p.exists() for p in self.paths.values()), "viewing never writes")

    def test_every_page_renders_on_synthetic_pilot_data_without_writing(self):
        """Pilot rehearsal: realistic synthetic history (tools/pilot_demo.py) on every page; viewing never writes."""
        import hashlib
        import sys as _sys
        _sys.path.insert(0, str(Path(ws.__file__).resolve().parents[2] / "tools"))
        import pilot_demo
        base = Path(self.tmp.name) / "pilot"
        pilot_demo.generate(base, days=4)
        files = {"HISTORY_PATH": "study_history.json", "PBQ_HISTORY_PATH": "pbq_history.json",
                 "MOCK_HISTORY_PATH": "mock_exam_history.json", "MOCK_PROGRESS_PATH": "mock_exam_in_progress.json"}
        for name, fname in files.items():
            p = patch.object(ws, name, base / fname)
            p.start()
            self.addCleanup(p.stop)
        digest = lambda: {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in base.iterdir()}
        before = digest()
        from security_plus_engine import web_app  # noqa: F401  (PAGES)
        for page in web_app.PAGES:
            with self.subTest(page=page):
                at = self.app(page)
                self.assertFalse(at.exception, at.exception)
        self.assertEqual(digest(), before, "viewing pages must not modify learner files")

    def test_dollar_amounts_are_not_rendered_as_math(self):
        from security_plus_engine import web_app
        self.assertEqual(web_app.md("SLE $120,000 and ALE $60,000"), "SLE \\$120,000 and ALE \\$60,000")


if __name__ == "__main__":
    unittest.main()
