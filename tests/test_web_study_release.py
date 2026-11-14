"""Study Release page tests (Streamlit AppTest; run with .venv-web/bin/python). docs/completion/study-release.md.

With SPE_STUDY_RELEASE ON (the default):
  * the sidebar keeps every page name (values), lists the reliable pages first and marks experimental ones;
  * every experimental page carries the one page banner; every reliable page carries none and still works
    (Study knowledge check, Custom Quiz, PBQ, short mock, Objective/Domain Test, Mixed Practice, Sequential Learning);
  * each experimental figure embedded in a page carries the one embedded label (mock readiness qualification, PBQ
    next-step suggestion, the concept-evidence caption after an Adaptive Quiz / Spaced Review answer).
With it OFF: the sidebar and every page are exactly as before (no label anywhere).
Display neutrality: on a synthetic history, every page shows the same values (text, metrics, tables, dataframes) ON
and OFF once the labels themselves are removed. Synthetic data only; data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import main as engine, study_release as sr, web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
BY_ID = {q.question_id: q for q in engine.QUESTIONS}
PAGES = sr.RELIABLE_PAGES + sr.EXPERIMENTAL_PAGES
KINDS = ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader", "code")
TIME = re.compile(r"\d{4}-\d\d-\d\d([ T]\d\d:\d\d(:\d\d(\.\d+)?)?)?(\+00:00|Z)?|\b\d\d:\d\d(:\d\d)?\b")


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class StudyReleasePageTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                            ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            p = patch.object(ws, name, self.dir / fname)
            p.start()
            self.addCleanup(p.stop)
        self.release(True)

    def release(self, on):
        p = patch.dict(_os.environ, {sr.ENV_VAR: "1" if on else "0"})
        p.start()
        self.addCleanup(p.stop)

    def app(self, page=None):
        at = self.AppTest.from_file(APP, default_timeout=120).run()
        self.assertFalse(at.exception, at.exception)
        if page:  # always select explicitly: the first page differs with the release ON (Study) and OFF (Dashboard)
            at.sidebar.radio(key="page").set_value(page).run()
            self.assertFalse(at.exception, at.exception)
        return at

    @staticmethod
    def texts(part):
        return [str(e.value) for k in KINDS for e in getattr(part, k)]

    def main_text(self, at):
        return "\n".join(self.texts(at.main))

    def load(self, name):
        p = self.dir / name
        return json.loads(p.read_text()) if p.exists() else []

    def answer(self, at, choice, confidence="sure"):
        next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(choice)
        next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value(confidence)
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)

    # ------------------------------------------------------------------------------------------- navigation

    def test_sidebar_on_groups_pages_and_keeps_names(self):
        at = self.app()
        radio = at.sidebar.radio(key="page")
        self.assertEqual(radio.value, sr.LANDING_PAGE, "owner 2026-11-12: Study Release opens on a reliable page")
        self.assertEqual(sr.LANDING_PAGE, "Study")
        self.assertEqual(list(radio.options), [sr.sidebar_label(p) for p in sr.sidebar_order(PAGES)])
        self.assertEqual(list(radio.options[:len(sr.RELIABLE_PAGES)]), list(sr.RELIABLE_PAGES))
        self.assertTrue(all(o.endswith(" (experimental)") for o in radio.options[len(sr.RELIABLE_PAGES):]))
        side = "\n".join(self.texts(at.sidebar))
        self.assertIn("Reliable study", side)
        self.assertIn("Experimental — unverified", side)
        for page in PAGES:  # every page still reachable by its unchanged name
            at.sidebar.radio(key="page").set_value(page).run()
            self.assertFalse(at.exception, (page, at.exception))
            self.assertEqual(at.sidebar.radio(key="page").value, page)

    def test_importing_web_app_draws_nothing(self):
        """Importing web_app (for PAGES or a helper) must not run the app in bare mode: with Study as the first page
        that run left a form on Streamlit's global main container and every later AppTest failed with 'Forms cannot be
        nested in other forms'."""
        import importlib
        from streamlit.delta_generator_singletons import get_dg_singleton_instance
        from streamlit.elements.lib.form_utils import current_form_id
        from security_plus_engine import web_app
        importlib.reload(web_app)  # re-executes the module body as an ordinary import (not __main__)
        main = get_dg_singleton_instance().main_dg
        self.assertEqual(current_form_id(main), "", "no form left on the main container")
        at = self.app("Study")  # and an AppTest after the import still draws forms
        self.assertTrue(any(b.label == "Submit answer" for b in at.button))

    def test_sidebar_off_is_unchanged(self):
        from security_plus_engine import web_app  # noqa: F401  (module attribute only; app drawn by AppTest)
        self.release(False)
        at = self.app()
        radio = at.sidebar.radio(key="page")
        self.assertEqual(tuple(radio.options), web_app.PAGES)
        self.assertEqual(radio.value, "Dashboard", "release OFF keeps the previous landing page")
        self.assertNotIn("Reliable study", "\n".join(self.texts(at.sidebar)))
        self.assertNotIn(sr.TAG, "\n".join(self.texts(at.sidebar)))

    # ------------------------------------------------------------------------------------------- page banners

    def test_every_experimental_page_has_the_banner_and_no_reliable_page_does(self):
        for page in PAGES:
            with self.subTest(page=page):
                at = self.app(page)
                banners = [w.value for w in at.main.warning if w.value == sr.PAGE_BANNER]
                self.assertEqual(len(banners), 1 if page in sr.EXPERIMENTAL_PAGES else 0)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), [], "viewing pages writes nothing")

    def test_off_no_label_on_any_page(self):
        self.release(False)
        for page in PAGES:
            with self.subTest(page=page):
                self.assertNotIn(sr.TAG, self.main_text(self.app(page)))

    def test_reliable_pages_show_no_label_at_first_render_except_the_mock_readiness_note(self):
        for page in sr.RELIABLE_PAGES:
            with self.subTest(page=page):
                text = self.main_text(self.app(page))
                if page == "Mock Exam":
                    self.assertEqual(text.count(sr.TAG), 1)
                    self.assertIn("readiness qualification", text)
                    self.assertIn("raw percentage and answer review are reliable", text)
                else:
                    self.assertNotIn(sr.TAG, text)

    # ------------------------------------------------------------------------------------------- reliable workflows

    def test_study_lesson_and_knowledge_check_work_unlabelled(self):
        at = self.app("Study")
        at.selectbox(key="study-objective").set_value("1.1").run()
        text = self.main_text(at)
        self.assertIn("Learning outcomes", text)
        kc = next(r for r in at.radio if (r.key or "").startswith("answer-kc-"))
        q = BY_ID.get(kc.key[len("answer-kc-"):])
        key = kc.key[len("answer-"):]
        kc.set_value(1)
        next(r for r in at.radio if r.key == f"confidence-{key}").set_value("sure")
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)
        text = self.main_text(at)
        self.assertIn("Every option", text)
        self.assertNotIn(sr.TAG, text)
        self.assertEqual(self.load("study_history.json"), [], "knowledge checks are never saved (unchanged)")
        self.assertTrue(q is None or q.purpose == "knowledge_check")

    def test_custom_quiz_completes_unlabelled(self):
        at = self.app("Custom Quiz")
        at.multiselect(key="custom_quiz-objectives").set_value(["1.1"])
        at.number_input(key="custom_quiz-count").set_value(2)
        at.button(key="custom_quiz-build").click().run()
        for _ in range(2):
            state = json.loads((self.dir / "test_sessions.json").read_text())["sessions"]["custom_quiz"]
            index = min(i for i in range(len(state["items"])) if str(i) not in state["responses"])
            self.answer(at, BY_ID[state["items"][index]["id"]].correct_answer)
            self.assertIn("Every option", self.main_text(at))
            at.button(key="custom_quiz-next").click().run()
            self.assertFalse(at.exception, at.exception)
        text = self.main_text(at)
        self.assertIn("Result: 100% correct", text)
        self.assertNotIn(sr.TAG, text)
        self.assertEqual(len(self.load("study_history.json")), 2)

    def test_other_fixed_form_pages_build_unlabelled(self):
        for page, mode in (("Objective Test", "objective_test"), ("Domain Test", "domain_test"),
                           ("Mixed Practice", "mixed_practice")):
            with self.subTest(page=page):
                at = self.app(page)
                at.number_input(key=f"{mode}-count").set_value(1)
                at.button(key=f"{mode}-build").click().run()
                self.assertFalse(at.exception, at.exception)
                self.assertTrue(any(b.label == "Submit answer" for b in at.button))
                self.assertNotIn(sr.TAG, self.main_text(at))
                at.button(key=f"{mode}-abandon").click().run()

    def test_sequential_learning_unlabelled(self):
        at = self.app("Sequential Learning")
        at.button(key="seq-lesson-done").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any(b.label == "Submit answer" for b in at.button))
        self.assertNotIn(sr.TAG, self.main_text(at))

    def submit_pbq(self, at):
        at.selectbox(key="pbq-choice").set_value("PBQ-0003").run()
        next(r for r in at.radio if (r.key or "").startswith("pbq-conf-")).set_value("guess")
        w = next(w for w in at.selectbox if (w.key or "").startswith("pbq-") and w.key != "pbq-choice")
        w.set_value(w.options[1]).run()
        next(c for c in at.checkbox if (c.key or "").startswith("pbq-incomplete-")).check()
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        self.assertFalse(at.exception, at.exception)
        return self.main_text(at)

    def test_pbq_grades_and_labels_only_the_next_step_suggestion(self):
        text = self.submit_pbq(self.app("PBQ Practice"))
        self.assertIn("Debrief", text)
        self.assertEqual(text.count(sr.TAG), 1)
        self.assertIn("next-step suggestion below (adaptive selection)", text)
        self.assertIn("**Next step:**", text)
        self.assertEqual(len(self.load("pbq_history.json")), 1)

    def test_pbq_off_has_no_label(self):
        self.release(False)
        text = self.submit_pbq(self.app("PBQ Practice"))
        self.assertIn("Debrief", text)
        self.assertNotIn(sr.TAG, text)

    def test_short_mock_submits_and_raw_result_is_unlabelled(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertNotIn(sr.TAG, self.main_text(at), "no label while sitting the mock")
        confirm = next(c for c in at.checkbox if (c.key or "").endswith("-confirm"))
        confirm.check()
        next(b for b in at.button if (b.key or "").endswith("-submit")).click().run()
        self.assertFalse(at.exception, at.exception)
        text = self.main_text(at)
        self.assertRegex(text, r"Result: [\d.]+% raw")
        self.assertNotIn(sr.TAG, text, "the raw result and review are reliable practice scoring")
        self.assertEqual(len(self.load("mock_exam_history.json")), 1)

    # ------------------------------------------------------------------------------------------- embedded figures

    def test_concept_evidence_caption_after_an_adaptive_quiz_answer_is_labelled(self):
        for on in (True, False):
            with self.subTest(on=on):
                self.release(on)
                at = self.app("Adaptive Quiz")
                at.selectbox(key="quiz-objective").set_value("1.1")
                at.number_input(key="quiz-limit").set_value(1)
                at.button(key="quiz-start").click().run()
                qid = at.session_state["session-quiz"]["queue"][0]
                self.answer(at, BY_ID[qid].correct_answer)
                captions = [c.value for c in at.main.caption]
                evidence = [i for i, c in enumerate(captions) if c.startswith("Saved. Concept evidence:")]
                self.assertEqual(len(evidence), 1)
                labelled = any(sr.TAG in c and "concept evidence status" in c for c in captions)
                self.assertEqual(labelled, on)

    # ------------------------------------------------------------------------------------------- display neutrality

    def snapshot(self, page):
        """Every value the page shows, minus the Study Release labels themselves and wall-clock times."""
        at = self.app(page)
        vals = [TIME.sub("<t>", t) for t in self.texts(at.main) if sr.TAG not in t]
        vals += [f"metric {m.label}={m.value}" for m in at.main.metric]
        vals += [TIME.sub("<t>", t.value.to_json()) for t in at.main.table]
        vals += [TIME.sub("<t>", d.value.to_json()) for d in at.main.dataframe]
        return vals

    def test_every_page_shows_the_same_values_on_and_off(self):
        from tests import round14_support as S
        honest = S.honest_history()
        (self.dir / "study_history.json").write_text(json.dumps(honest.study), encoding="utf-8")
        (self.dir / "pbq_history.json").write_text(json.dumps(honest.pbq), encoding="utf-8")
        (self.dir / "exposure_ledger.json").write_text(json.dumps(honest.ledger), encoding="utf-8")
        before = {p.name: p.read_bytes() for p in self.dir.iterdir()}
        for page in PAGES:
            with self.subTest(page=page):
                self.release(True)
                on = self.snapshot(page)
                self.release(False)
                off = self.snapshot(page)
                self.assertEqual(on, off)
                self.assertTrue(on, "page showed nothing")
        self.assertEqual({p.name: p.read_bytes() for p in self.dir.iterdir()}, before, "viewing writes nothing")


if __name__ == "__main__":
    unittest.main()
