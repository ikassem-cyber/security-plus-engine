"""Real-browser tests (Chromium) for the seven learning/testing modes, against a private app server with its own empty
temporary SPE_DATA_DIR: every mode page opens; Objective Test (confidence gate, every-option feedback, results and
resume after a browser refresh); shortfall acceptance and abandon; end-of-session review; Sequential Learning (lesson,
wrong answer, remediation, resume after refresh); the Adaptive Mastery and Full Mock Exam labels."""
import json
import re

from tests_e2e import support
from tests_e2e.support import BrowserCase, expect

MODE_PAGES = ("Sequential Learning", "Objective Test", "Domain Test", "Mixed Practice", "Custom Quiz",
              "Adaptive Session", "Mock Exam")
CONF_LABEL = re.compile(r"^How confident are you\?")


class LearningModes(BrowserCase):
    shared_page = True

    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        cls.main_mod, _ = support.engine(cls.data_dir)
        cls.bank = {q.question_id: q for q in cls.main_mod.QUESTIONS}

    def read(self, name):
        path = self.data_dir / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def history(self):
        return self.read("study_history.json") or []

    def current_qid(self):
        caption = self.main.get_by_text(re.compile(r"^Q\d{4} · Objective")).first
        expect(caption).to_be_visible()
        return caption.inner_text().split(" ")[0]

    def set_count(self, n):
        box = self.main.get_by_role("spinbutton", name="Number of questions")
        box.fill(str(n))
        box.press("Enter")
        self.wait_idle()

    def submit(self, correct, confidence=0, settle=False):
        q = self.bank[self.current_qid()]
        choice = q.correct_answer - 1 if correct else q.correct_answer % len(q.options)
        self.pick_radio("Your answer", choice)
        if confidence is not None:
            self.pick_radio(CONF_LABEL, confidence)
        if settle:  # owner-approved bounded wait (2026-11-16): the clicks on a freshly rerendered item can be lost
            # while Streamlit is still rerunning; wait (bounded) until both selections have registered and the app is
            # idle before submitting. No assertion or learner step changes. Original intermittent failure:
            # docs/completion/fl14/gate-logs-removal-attempt1-browser-flake/gate_browser.log
            expect(self.radio_group("Your answer").get_by_role("radio").nth(choice)).to_be_checked(timeout=30000)
            if confidence is not None:
                expect(self.radio_group(CONF_LABEL).get_by_role("radio").nth(confidence)).to_be_checked(timeout=30000)
            self.wait_idle()
        self.click_button("Submit answer")
        self.wait_idle()
        return q

    def test_01_every_mode_page_opens(self):
        self.open_app()
        for page in MODE_PAGES:
            with self.subTest(page=page):
                self.go(page)
                self.no_exception()
                expect(self.main.locator('[data-testid="stAlertContentError"]')).to_have_count(0)
        self.shot("modes-01-pages")
        self.assertIsNone(self.read("test_sessions.json"), "opening pages writes nothing")
        self.assert_clean()

    def test_02_objective_test_feedback_results_and_refresh_resume(self):
        self.go("Objective Test")
        from security_plus_engine import curriculum
        self.pick_select("Objective", "1.4 " + curriculum.load_blueprint()["1.4"]["title"])
        self.set_count(2)
        self.click_button("Build session")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        q = self.submit(correct=False, confidence=None)
        expect(self.main.get_by_text("Choose an answer and a confidence rating first. Nothing has been revealed or "
                                     "saved.")).to_be_visible()
        self.assertEqual(self.history(), [])
        self.pick_radio(CONF_LABEL, 0)
        self.click_button("Submit answer")
        expect(self.main.get_by_text(re.compile(r"^Not quite\. The best answer is \d"))).to_be_visible()
        expect(self.main.get_by_text("[Wrong]", exact=True)).to_have_count(len(q.options) - 1)
        expect(self.main.get_by_text("[Correct]", exact=True)).to_have_count(1)
        body = self.main.inner_text()
        for reason in q.option_explanations:
            s = support.snippet(reason, minimum=10)
            if s:
                self.assertIn(s, body)
        self.assertEqual(len(self.history()), 1)
        self.shot("modes-02-objective-test-feedback")
        self.click_button("Next question")
        expect(self.main.get_by_text("Item 2 of 2")).to_be_visible()
        self.page.reload()  # browser refresh: the saved session resumes on item 2
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.go("Objective Test")
        expect(self.main.get_by_text("Item 2 of 2")).to_be_visible()
        self.submit(correct=True)
        self.click_button("Next question")
        expect(self.main.get_by_role("heading", name=re.compile(r"^Result: 50% correct"))).to_be_visible()
        expect(self.main.get_by_text("Weak concepts:", exact=False)).to_be_visible()
        self.assertEqual(len(self.history()), 2)
        self.assertEqual(self.read("test_sessions.json")["sessions"]["objective_test"]["status"], "completed")
        self.shot("modes-02-objective-test-results")
        self.assert_clean()

    def test_03_shortfall_must_be_accepted_then_abandon(self):
        self.go("Objective Test")  # the completed test from test_02 shows its result first
        self.click_button("Start a new Objective Test")
        self.wait_idle()
        self.set_count(200)
        self.click_button("Build session")
        expect(self.main.get_by_text(re.compile(r"^Not enough eligible questions: 200 requested"))).to_be_visible()
        self.assertEqual(self.read("test_sessions.json")["sessions"]["objective_test"]["status"], "completed",
                         "nothing starts until the shorter session is accepted")
        self.main.get_by_role("button", name=re.compile(r"^Start the shorter session \(\d+ questions\)$")).click()
        self.wait_idle()
        expect(self.main.get_by_role("button", name="Abandon session")).to_be_visible()
        self.assertEqual(self.read("test_sessions.json")["sessions"]["objective_test"]["status"], "in_progress")
        self.click_button("Abandon session")
        # wait for the post-abandon page itself (wait_idle alone can return before the rerun starts under load)
        expect(self.main.get_by_role("button", name="Build session")).to_be_visible()
        self.wait_idle()
        saved = self.read("test_sessions.json")["sessions"]["objective_test"]
        self.assertEqual(saved["status"], "abandoned")
        # repair round 1 (MODES1-01): the item that was on screen, unanswered, is in the exposure ledger
        shown = {saved["items"][int(k)]["id"] for k in saved["shown"]}
        self.assertTrue(shown)
        self.assertTrue(shown <= {r["item_id"] for r in self.read("exposure_ledger.json")})
        expect(self.main.get_by_role("button", name="Build session")).to_be_visible()
        self.assert_clean()

    def test_04_end_of_session_review(self):
        self.go("Mixed Practice")
        self.set_count(2)
        self.radio_group("Feedback").get_by_text("Review everything at the end").click()
        self.wait_idle()
        self.click_button("Build session")
        first = self.submit(correct=True)
        expect(self.main.get_by_text(re.compile(r"^Item 2 of 2|Item \d of 2"))).to_be_visible()
        self.assertNotIn("[Correct]", self.main.inner_text(), "no reveal before the end")
        second = self.submit(correct=False, settle=True)
        expect(self.main.get_by_role("heading", name=re.compile(r"^Result: 50% correct"))).to_be_visible()
        body = self.main.inner_text()
        for q in (first, second):  # snippet() is None for text without a plain run (the journey tests' pattern)
            snippets = [x for x in [support.snippet(q.explanation, minimum=10)] +
                        [support.snippet(e, minimum=10) for e in q.option_explanations] if x]
            self.assertTrue(snippets, f"{q.question_id}: no checkable explanation text")
            for x in snippets:
                self.assertIn(x, body)
        self.shot("modes-04-end-review")
        self.assert_clean()

    def test_05_sequential_lesson_wrong_answer_and_refresh(self):
        self.go("Sequential Learning")
        expect(self.main.get_by_text("Learning outcomes")).to_be_visible()
        self.click_button("I have read the lesson: start the questions")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        q = self.submit(correct=False)
        expect(self.main.get_by_text(re.compile(r"^Not quite\. The best answer is \d"))).to_be_visible()
        expect(self.main.get_by_text("[Wrong]", exact=True)).to_have_count(len(q.options) - 1)
        expect(self.main.get_by_text(re.compile(r"^Not quite\. Read the explanation of the key and every distractor"))).to_be_visible()
        self.click_button("Continue")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        served = self.read("sequential_progress.json")["objectives"]["1.1"]["current"]
        self.page.reload()
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.go("Sequential Learning")
        self.assertEqual(self.current_qid(), served["question_id"], "a refresh resumes the same item")
        self.assertEqual(self.read("sequential_progress.json")["objectives"]["1.1"]["current"], served)
        self.shot("modes-05-sequential")
        self.assert_clean()

    def test_06_adaptive_mastery_and_full_mock_labels(self):
        self.go("Adaptive Session")
        expect(self.main.get_by_text(re.compile("Learning mode: Adaptive Mastery"))).to_be_visible()
        self.go("Mock Exam")
        expect(self.main.get_by_text(re.compile("are NOT reproduced here"))).to_be_visible()
        expect(self.main.get_by_role("combobox", name="Length")).to_have_value("90")
        self.assert_clean()
