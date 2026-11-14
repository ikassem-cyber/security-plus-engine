"""Real-browser timed mock exam: countdown visible and decreasing (13), refresh resume (16), full server stop/start with
the same SPE_DATA_DIR resumes the mock (17), and the explicit time-expired submission (13, seeded near deadline)."""
import json
import re
import unittest
from datetime import datetime, timedelta, timezone

from tests_e2e import support
from tests_e2e.support import BrowserCase, Server, expect

LEFT = re.compile(r"^Time left: (\d+):(\d\d):(\d\d)")


def seconds(text):
    h, m, s = LEFT.match(text).groups()
    return int(h) * 3600 + int(m) * 60 + int(s)


class TimedMockExam(BrowserCase):
    shared_page = True

    def progress_file(self):
        return self.data_dir / "mock_exam_in_progress.json"

    def countdown(self):
        loc = self.main.get_by_text(LEFT)
        expect(loc).to_be_visible()
        return loc

    def position(self):
        loc = self.main.get_by_text(re.compile(r"^Item \d+ of \d+ · answered \d+"))
        expect(loc).to_be_visible()
        m = re.match(r"Item (\d+) of (\d+) · answered (\d+)", loc.inner_text())
        return tuple(int(x) for x in m.groups())

    def answer_current(self):
        """Answer the current item (MCQ: option 1; PBQ: skip) with confidence Sure, then Save."""
        if self.main.get_by_role("radiogroup", name="Answer", exact=True).count():
            self.pick_radio("Answer", 0)
            self.pick_radio("Confidence", 0)
            self.wait_idle()
            self.click_button("Save answer")
            expect(self.main.get_by_text("Saved: this answer and confidence are stored", exact=True)).to_be_visible()
            self.wait_idle()
            return True
        return False

    def test_13a_start_countdown_refresh_restart(self):
        self.open_app()
        self.go("Mock Exam")
        self.pick_select("Length", "10")
        self.click_button("Start mock exam")
        clock = self.countdown()
        self.assertEqual(self.position(), (1, 10, 0))
        first = seconds(clock.inner_text())
        self.assertGreater(first, 89 * 60 - 60)
        self.shot("13-mock-countdown-start")
        # the timer fragment refreshes every 15 s; auto-wait (no sleep) until the shown value changes
        expect(clock).not_to_have_text(clock.inner_text(), timeout=45_000)
        later = seconds(self.countdown().inner_text())
        self.assertLess(later, first, "countdown did not decrease")
        # answer until one MCQ is saved, moving with Next
        answered = False
        for _ in range(10):
            if self.answer_current():
                answered = True
                break
            self.click_button("Next")
            self.wait_idle()
        self.assertTrue(answered, "no MCQ item found in the 10-item form")
        pos, _, count = self.position()
        self.assertEqual(count, 1)
        self.click_button("Next")
        expect(self.main.get_by_text(re.compile(rf"^Item {pos + 1} of 10 · answered 1"))).to_be_visible()
        self.wait_idle()
        saved = json.loads(self.progress_file().read_text())
        self.assertEqual(saved["position"], pos)
        # 16: browser refresh resumes the same item and answers
        self.page.reload()
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.go("Mock Exam")
        self.assertEqual(self.position(), (pos + 1, 10, 1))
        self.shot("16-mock-after-refresh")
        self.assert_clean()
        # 17: full server stop/start with the same SPE_DATA_DIR
        self.page.goto("about:blank")  # leave the app first so the page does not retry the stopped server
        old = self.server
        old.stop()
        type(self).server = Server(data_dir=self.data_dir, log_name="TimedMockExam-restart").start()
        self.events.clear()
        self.mark = 0
        self.open_app()
        self.go("Mock Exam")
        self.assertEqual(self.position(), (pos + 1, 10, 1))
        self.countdown()
        self.click_button("Previous")
        expect(self.main.get_by_text(re.compile(rf"^Item {pos} of 10 · answered 1"))).to_be_visible()
        expect(self.main.get_by_text("Saved: this answer and confidence are stored", exact=True)).to_be_visible()
        self.shot("17-mock-resumed-after-restart")
        self.assert_clean()

    def test_13b_expiry_message(self):
        state = json.loads(self.progress_file().read_text())
        minutes = state["form"]["duration_minutes"]
        state["started_at"] = (datetime.now(timezone.utc) - timedelta(minutes=minutes) + timedelta(seconds=25)).isoformat()
        self.progress_file().write_text(json.dumps(state), encoding="utf-8")
        self.page.reload()
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.go("Mock Exam")
        expect(self.main.get_by_text(re.compile(r"^Less than 5 minutes left"))).to_be_visible()
        self.shot("13-mock-last-minutes-warning")
        note = self.main.get_by_text(re.compile(r"^Time expired at \d\d:\d\d UTC, so the exam was submitted automatically"))
        expect(note).to_be_visible(timeout=90_000)
        expect(self.main.get_by_role("heading", name=re.compile(r"^Result: [\d.]+% raw"))).to_be_visible()
        self.wait_idle()
        self.no_exception()
        self.assertFalse(self.progress_file().exists(), "in-progress file should be removed after submission")
        hist = json.loads((self.data_dir / "mock_exam_history.json").read_text())
        self.assertEqual(len(hist), 1)
        # BR-01: result tables show rounded points and "%" percentages, never raw floats such as 0.0000
        table_cells = self.main.locator('[data-testid="stTable"] td')
        # S4 gate 2026-11-14: all_inner_texts() does not wait; the tables can render after the heading and idle check
        expect(table_cells.first).to_be_visible(timeout=30_000)
        cells = table_cells.all_inner_texts()
        self.assertTrue(cells, "no result table cells")
        raw = [c for c in cells if re.fullmatch(r"\d+\.\d{3,}", c.strip())]
        self.assertEqual(raw, [], f"unrounded numbers in the mock result tables: {raw[:5]}")
        self.assertTrue(any(re.fullmatch(r"\d+(\.\d)?%", c.strip()) for c in cells), "no percentage cells")
        self.shot("13-mock-time-expired")
        self.assert_clean()


if __name__ == "__main__":
    unittest.main()
