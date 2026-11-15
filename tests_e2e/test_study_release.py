"""Real-browser Study Release workflows (docs/completion/study-release.md), each against a private app server with
its own empty temporary SPE_DATA_DIR (never data/user/):

  StudyReleaseLearner (SPE_STUDY_RELEASE=1, the default): grouped sidebar with "(experimental)" marks; the Dashboard
  banner; a Study lesson with a knowledge check; a Custom Quiz to its result; a PBQ graded with its next-step label;
  a short (10-item) mock submitted with its raw result; every experimental page bannered.
  StudyReleaseOff (SPE_STUDY_RELEASE=0): the sidebar and pages carry no Study Release label.
Both check that data/user is unchanged (sha256sum of each file, contents never read)."""
import json
import re
import subprocess
import unittest

from tests_e2e import support
from tests_e2e.support import BrowserCase, Server, expect

from security_plus_engine import study_release as sr

CONF_LABEL = re.compile(r"^How confident are you\?")
BANNER = re.compile(r"^EXPERIMENTAL — UNVERIFIED \(Study Release\)\. The mastery, adaptive-selection")
USER = support.REPO / "data" / "user"


def user_hashes():
    """sha256sum of every file under data/user (names and digests only; the contents are never read here)."""
    if not USER.is_dir():
        return ""
    files = sorted(str(p) for p in USER.rglob("*") if p.is_file())
    return subprocess.run(["sha256sum", *files], capture_output=True, text=True, check=True).stdout if files else ""


class _ReleaseCase(BrowserCase):
    shared_page = True
    release = "1"

    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        cls.user_before = user_hashes()
        cls.main_mod, cls.pbq_mod = support.engine(cls.data_dir)
        cls.bank = {q.question_id: q for q in cls.main_mod.QUESTIONS}
        cls.server = Server(data_dir=cls.data_dir, log_name=cls.__name__, env={sr.ENV_VAR: cls.release}).start()

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            assert user_hashes() == cls.user_before, "data/user changed during the Study Release browser run"

    def read(self, name):
        path = self.data_dir / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def tags(self):
        return self.main.get_by_text(sr.TAG)

    def current_qid(self):
        caption = self.main.get_by_text(re.compile(r"^Q\d{4} · Objective")).first
        expect(caption).to_be_visible()
        return caption.inner_text().split(" ")[0]


class StudyReleaseLearner(_ReleaseCase):
    def test_01_sidebar_groups_and_dashboard_banner(self):
        self.open_app()
        for page in sr.RELIABLE_PAGES:
            expect(self.sidebar.get_by_text(page, exact=True)).to_be_visible()
        for page in sr.EXPERIMENTAL_PAGES:
            expect(self.sidebar.get_by_text(f"{page} (experimental)", exact=True)).to_be_visible()
        expect(self.sidebar.get_by_text(re.compile(r"^Reliable study \(listed first\)"))).to_be_visible()
        # owner 2026-11-12: the app opens on Study (reliable, no banner); the Dashboard carries the banner
        expect(self.main.get_by_text("Learning outcomes")).to_be_visible()
        expect(self.main.get_by_text(BANNER)).to_have_count(0)
        self.go("Dashboard")
        expect(self.main.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
        expect(self.main.get_by_text(BANNER)).to_be_visible()
        self.shot("sr-01-sidebar-and-dashboard-banner")
        self.assert_clean()

    def test_02_study_lesson_and_knowledge_check(self):
        self.go("Study")
        expect(self.main.get_by_text("Learning outcomes")).to_be_visible()
        expect(self.tags()).to_have_count(0)
        self.main.get_by_role("tab", name="Knowledge checks").click()
        self.wait_idle()
        self.main.locator('[data-testid="stExpander"] summary').filter(has_text=re.compile(r"\(\d+ checks\)")).first.click()
        self.wait_idle()
        group = self.main.get_by_role("radiogroup", name="Your answer", exact=True).first
        group.locator('[data-testid="stRadioOption"]').first.click()
        self.main.get_by_role("radiogroup", name=CONF_LABEL).first.locator('[data-testid="stRadioOption"]').first.click()
        self.main.get_by_role("button", name="Submit answer").first.click()
        self.wait_idle()
        expect(self.main.get_by_text("Every option:", exact=True).first).to_be_visible()
        expect(self.tags()).to_have_count(0)
        self.assertIsNone(self.read("study_history.json"), "knowledge checks are never saved")
        self.shot("sr-02-study-knowledge-check")
        self.assert_clean()

    def test_02b_study_lesson_exercises(self):
        """FL-14 (owner decision 2026-11-14): exercise prompts are shown read-only on the web Study page; no answer
        inputs, grading button, verdicts or explanations; nothing saved."""
        self.go("Study")
        self.main.get_by_role("tab", name="Exercises").click()
        self.wait_idle()
        expect(self.main.get_by_text(re.compile(r"^Practice prompts for self-study \(read-only\)"))).to_be_visible()
        summary = self.main.locator('[data-testid="stExpander"] summary').filter(
            has_text=re.compile(r"Exercise: .*\(\d+ prompts\)")).first
        summary.click()
        self.wait_idle()
        panel = self.main.get_by_role("tabpanel", name="Exercises")
        expect(panel.get_by_text(re.compile(r"choices:"))).not_to_have_count(0)
        expect(panel.get_by_role("radiogroup")).to_have_count(0)
        expect(panel.get_by_role("button", name="Check answers")).to_have_count(0)
        for verdict in ("Fully correct items", "Not the best fit", "Why:"):
            expect(panel.get_by_text(verdict)).to_have_count(0)
        expect(self.tags()).to_have_count(0)
        self.assertIsNone(self.read("study_history.json"), "nothing is saved")
        self.shot("sr-02b-study-exercises-prompts")
        self.assert_clean()

    def test_03_custom_quiz_to_result(self):
        from security_plus_engine import curriculum
        self.go("Custom Quiz")
        expect(self.tags()).to_have_count(0)
        box = self.main.get_by_role("combobox", name="Objectives")
        box.scroll_into_view_if_needed()
        self.wait_idle()
        box.click()
        self.page.get_by_role("option", name="1.1 " + curriculum.load_blueprint()["1.1"]["title"], exact=True).click()
        self.wait_idle()
        self.page.keyboard.press("Escape")
        self.wait_idle()
        count = self.main.get_by_role("spinbutton", name="Number of questions")
        count.fill("2")
        count.press("Enter")
        self.wait_idle()
        self.click_button("Build session")
        for n in range(2):
            expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
            q = self.bank[self.current_qid()]
            self.pick_radio("Your answer", q.correct_answer - 1)
            self.pick_radio(CONF_LABEL, 0)
            self.click_button("Submit answer")
            expect(self.main.get_by_text("Correct!", exact=True)).to_be_visible()
            self.click_button("Next question")
            self.wait_idle()
        expect(self.main.get_by_role("heading", name=re.compile(r"^Result: 100% correct"))).to_be_visible()
        expect(self.tags()).to_have_count(0)
        self.assertEqual(len(self.read("study_history.json")), 2)
        self.shot("sr-03-custom-quiz-result")
        self.assert_clean()

    def test_04_pbq_graded_with_next_step_label(self):
        item = next(p for p in self.pbq_mod.load_pbqs() if p["pbq_id"] == "PBQ-0001")
        tasks = {t["task_id"]: t for t in item["tasks"]}
        self.go("PBQ Practice")
        expect(self.tags()).to_have_count(0)
        box = self.main.get_by_role("combobox", name="Select every applicable option")
        for label in [c["label"] for c in tasks["T1"]["choices"] if c["id"] in tasks["T1"]["solution"]]:
            box.scroll_into_view_if_needed()
            self.wait_idle()
            box.click()
            self.page.get_by_role("option", name=label, exact=True).click()
            self.wait_idle()
            self.page.keyboard.press("Escape")
            self.wait_idle()
        fields = list(tasks["T2"]["columns"])
        area = self.main.get_by_label("Rules (top to bottom)")
        area.fill("\n".join(" ".join(r[f] for f in fields) for r in tasks["T2"]["reference_solution"]))
        area.press("Control+Enter")
        self.wait_idle()
        self.pick_radio("Confidence (required before grading)", 0)
        self.wait_idle()
        self.click_button("Submit PBQ")
        total = sum(t["points"] for t in item["tasks"])
        expect(self.main.get_by_role("heading", name=f"Score {total}/{total} (100%)")).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"^EXPERIMENTAL — UNVERIFIED: The next-step suggestion below"))) \
            .to_be_visible()
        expect(self.tags()).to_have_count(1)
        self.assertEqual(len(self.read("pbq_history.json")), 1)
        self.shot("sr-04-pbq-graded")
        self.assert_clean()

    def test_05_short_mock_raw_result(self):
        self.go("Mock Exam")
        expect(self.main.get_by_text(re.compile(r"^EXPERIMENTAL — UNVERIFIED: A mock's readiness qualification")))\
            .to_be_visible()
        self.pick_select("Length", "10")
        self.click_button("Start mock exam")
        expect(self.main.get_by_text(re.compile(r"^Item 1 of 10 · answered 0"))).to_be_visible()
        expect(self.tags()).to_have_count(0)
        if self.main.get_by_role("radiogroup", name="Answer", exact=True).count():
            self.pick_radio("Answer", 0)
            self.pick_radio("Confidence", 0)
            self.wait_idle()
            self.click_button("Save answer")
            expect(self.main.get_by_text("Saved: this answer and confidence are stored", exact=True)).to_be_visible()
        self.main.get_by_text(re.compile(r"^I understand \d+ items are unanswered")).click()
        self.wait_idle()
        self.click_button("Submit exam")
        expect(self.main.get_by_role("heading", name=re.compile(r"^Result: [\d.]+% raw"))).to_be_visible()
        self.wait_idle()
        expect(self.tags()).to_have_count(0)
        self.assertEqual(len(self.read("mock_exam_history.json")), 1)
        self.shot("sr-05-short-mock-result")
        self.assert_clean()

    def test_06_every_experimental_page_bannered(self):
        for page in sr.EXPERIMENTAL_PAGES:
            with self.subTest(page=page):
                self.go(page)
                expect(self.main.get_by_text(BANNER)).to_be_visible()
                self.no_exception()
        for page in sr.RELIABLE_PAGES:
            with self.subTest(page=page):
                self.go(page)
                expect(self.main.get_by_text(BANNER)).to_have_count(0)
        self.assert_clean()


class StudyReleaseOff(_ReleaseCase):
    release = "0"

    def test_01_no_labels_when_off(self):
        self.open_app()
        expect(self.sidebar.get_by_text("Dashboard", exact=True)).to_be_visible()
        expect(self.main.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()  # OFF: old landing
        expect(self.sidebar.get_by_text(re.compile(r"\(experimental\)"))).to_have_count(0)
        expect(self.sidebar.get_by_text(re.compile(r"^Reliable study"))).to_have_count(0)
        for page in ("Dashboard", "Readiness", "Mock Exam", "Study"):
            with self.subTest(page=page):
                self.go(page)
                expect(self.tags()).to_have_count(0)
        self.shot("sr-off-mock-exam")
        self.assert_clean()


if __name__ == "__main__":
    unittest.main()
