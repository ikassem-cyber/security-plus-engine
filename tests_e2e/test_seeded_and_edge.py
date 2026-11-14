"""Real-browser checks that need a prepared data directory: spaced review of a seeded old miss (15) and
empty/malformed/edge inputs (18). Each class runs its own server with its own temporary SPE_DATA_DIR."""
import hashlib
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tests_e2e import support
from tests_e2e.support import BrowserCase, expect


class SpacedReviewSeeded(BrowserCase):
    """15: a miss from 10 days ago is due; Spaced Review serves it and the Dashboard counts it."""

    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        main, _ = support.engine(cls.data_dir)
        from security_plus_engine import history, web_service as ws
        q = next(x for x in ws.assessment_pool("1.2")  # unreviewed items are provisional and never scheduled
                 if (x.content_review or {}).get("status") == "independent_agent_reviewed")
        old = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        rec = history.create_attempt_record(q, q.correct_answer % 4 + 1, False, "sure", timestamp=old)
        rec.update(attempt_id="seed-old-miss", interface="web")
        cls.seed_qid = q.question_id
        (cls.data_dir / "study_history.json").write_text(json.dumps([rec], indent=2), encoding="utf-8")
        cls.expected_due = ws.review_queue([rec])
        cls.ws = ws

    def test_15_due_item_is_served(self):
        self.assertIn(self.seed_qid, self.expected_due, "fixture: the seeded miss should be due")
        self.open_app()
        self.go("Dashboard")  # the Study Release opens on Study (owner 2026-11-12)
        value = self.main.locator('[data-testid="stMetric"]').filter(has_text="Reviews due now") \
            .locator('[data-testid="stMetricValue"]')
        expect(value).to_have_text(str(len(self.expected_due)))
        self.shot("15-dashboard-review-due")
        self.go("Spaced Review")
        self.click_button("Start")
        expect(self.main.get_by_role("button", name="Submit answer")).to_be_visible()
        self.wait_idle()
        caption = self.main.get_by_text(re.compile(r"^Q\d{4} · Objective")).first
        self.assertEqual(caption.inner_text().split(" ")[0], self.expected_due[0])
        expect(self.main.get_by_text(f"Question 1 of {len(self.expected_due)}")).to_be_visible()
        self.shot("15-spaced-review-due-item")
        q = {x.question_id: x for x in support.engine(self.data_dir)[0].QUESTIONS}[self.expected_due[0]]
        self.pick_radio("Your answer", q.correct_answer - 1)
        self.pick_radio(re.compile(r"^How confident"), 0)
        self.click_button("Submit answer")
        expect(self.main.get_by_text("Correct!", exact=True)).to_be_visible()
        expect(self.main.get_by_text(re.compile(r"^Saved\. Concept evidence:"))).to_be_visible()
        saved = json.loads((self.data_dir / "study_history.json").read_text())
        self.assertEqual(len(saved), 2)
        self.assertEqual(saved[0]["attempt_id"], "seed-old-miss", "seeded record must be preserved")
        self.assert_clean()


class MalformedAndEdgeInputs(BrowserCase):
    """18: malformed files give a readable error, never a traceback, and are never modified."""

    BAD = {"not JSON": "{not valid json", "not a list": '{"a": 1}', "list of non-objects": "[1, 2]", "empty file": ""}

    @classmethod
    def prepare_data(cls):
        super().prepare_data()
        (cls.data_dir / "study_history.json").write_text(cls.BAD["not JSON"], encoding="utf-8")
        (cls.data_dir / "mock_exam_in_progress.json").write_text("garbage{", encoding="utf-8")

    def digest(self, name="study_history.json"):
        return hashlib.sha256((self.data_dir / name).read_bytes()).hexdigest()

    def test_18a_malformed_history_every_page(self):
        for label, text in self.BAD.items():
            (self.data_dir / "study_history.json").write_text(text, encoding="utf-8")
            before = self.digest()
            self.open_app()
            for name in ("Dashboard", "Today", "Objective Mastery", "Progress Analytics", "Readiness"):
                with self.subTest(content=label, page=name):
                    self.go(name)
                    expect(self.main.get_by_text(re.compile(r"Could not read study history at .*Nothing was changed\.",
                                                            re.S))).to_be_visible()
                    self.no_exception()
            self.go("Adaptive Session")
            self.click_button("Start adaptive session")
            expect(self.main.get_by_text(re.compile(r"Could not read study history at"))).to_be_visible()
            self.no_exception()
            self.shot(f"18-malformed-history-{label.replace(' ', '-')}")
            self.assertEqual(self.digest(), before, f"{label}: history file was modified")
        self.assert_clean()

    def test_18b_malformed_mock_progress_moved_aside(self):
        (self.data_dir / "study_history.json").write_text("[]", encoding="utf-8")
        original = (self.data_dir / "mock_exam_in_progress.json").read_bytes()
        self.open_app()
        self.go("Mock Exam")
        expect(self.main.get_by_text(re.compile(r"could not be resumed \(not valid JSON\)\. It was kept unchanged as"))) \
            .to_be_visible()
        self.no_exception()
        kept = list(self.data_dir.glob("mock_exam_in_progress.json.corrupt-*"))
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].read_bytes(), original)
        expect(self.main.get_by_role("button", name="Start mock exam")).to_be_visible()
        self.shot("18-malformed-mock-progress")
        self.assert_clean()

    def test_18c_edge_numeric_input_and_empty_review(self):
        (self.data_dir / "study_history.json").write_text("[]", encoding="utf-8")
        self.open_app()
        self.go("Adaptive Quiz")
        box = self.main.get_by_label("Questions in this session")
        for typed in ("0", "100000", "-5"):  # out of range: flagged invalid in the browser, not committed
            box.fill(typed)
            box.press("Enter")
            self.wait_idle()
            expect(box).to_have_attribute("aria-invalid", "true")
            self.no_exception()
        self.shot("18-edge-number-out-of-range")
        box.fill("2")
        box.press("Enter")
        self.wait_idle()
        self.click_button("Start")
        expect(self.main.get_by_text("Question 1 of 2")).to_be_visible()
        self.no_exception()
        self.go("Spaced Review")
        self.click_button("Start")
        expect(self.main.get_by_text("No reviews are due. Answer some questions first.")).to_be_visible()
        self.shot("18-edge-inputs")
        self.assertEqual((self.data_dir / "study_history.json").read_text(), "[]")
        self.assert_clean()


if __name__ == "__main__":
    unittest.main()
