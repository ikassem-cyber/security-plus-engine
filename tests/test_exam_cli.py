"""Terminal PBQ, mock-exam, readiness and acronym front-ends, driven by scripted input and temp paths only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from security_plus_engine import exam_cli, pbq
from security_plus_engine.main import QUESTIONS

BY_ID = {q.question_id: q for q in QUESTIONS}


def scripted(answers):
    answers = iter(answers)
    return lambda prompt="": next(answers)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.out = []

    def tearDown(self):
        self.tmp.cleanup()

    def text(self):
        return "\n".join(map(str, self.out))

    def test_pbq_list_and_unknown(self):
        self.assertEqual(exam_cli.run_pbq("LIST", out=self.out.append, save=False), 0)
        self.assertIn("PBQ-0007", self.text())
        self.assertEqual(exam_cli.run_pbq("PBQ-9999", out=self.out.append, save=False), 1)

    def test_interactive_firewall_pbq_full_marks_and_saved_separately(self):
        rules = ["allow internet web_server https", "allow internet mail_relay smtp", "allow mail_relay mail_server smtp",
                 "allow user_lan internet https", "allow mgmt_lan web_server ssh", "allow mgmt_lan mail_relay ssh",
                 "allow web_server db_server sql", ""]
        path = self.dir / "pbq_history.json"
        # Choices are shuffled per attempt (B4); find the displayed numbers of R1 and R3 for this seed.
        item = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0001")
        shown = [c["id"] for c in pbq.public_view(item, seed="t")["tasks"][0]["choices"]]
        picks = " ".join(str(shown.index(r) + 1) for r in ("R1", "R3"))
        code = exam_cli.run_pbq("PBQ-0001", ask=scripted([picks, *rules, "s"]), out=self.out.append, history_path=path,
                                seed="t", study_history_path=self.dir / "study.json")
        self.assertEqual(code, 0)
        self.assertIn("Score: 10/10", self.text().replace(".0", ""))
        record = json.loads(path.read_text())[0]
        self.assertEqual((record["record_type"], record["confidence"], record["fraction"]), ("pbq_attempt", "sure", 1.0))
        # The scenario was shown but no solution text appeared before the answers were collected.
        before = self.text().split("Score:")[0]
        self.assertNotIn("Required: public HTTPS", before)

    def test_bad_rule_lines_are_ignored_and_feedback_explains_failures(self):
        exam_cli.run_pbq("PBQ-0001", ask=scripted(["", "allow any any", "allow any any any", "", "x", "g"]),
                         history_path=self.dir / "p.json", study_history_path=self.dir / "study.json",
                         out=self.out.append, save=False)
        text = self.text()
        self.assertIn("expected 4 values", text)
        self.assertIn("XX internet -> web_server -> http", text)
        self.assertIn("Debrief:", text)

    def test_mock_exam_session_end_to_end(self):
        clock = [datetime(2026, 11, 7, 9, tzinfo=timezone.utc)]

        def now():
            clock[0] += timedelta(seconds=30)
            return clock[0]
        paths = dict(study_history_path=self.dir / "study.json", pbq_history_path=self.dir / "pbq.json",
                     mock_history_path=self.dir / "mock.json")
        validated = [q for q in QUESTIONS if (q.content_review or {}).get("status")
                     in {"independent_agent_reviewed", "human_verified"}]  # run_mock's pool (B1)
        form = exam_cli.mock_exam.assemble_form(validated, exam_cli.pbq.load_pbqs(), [], [],
                                                exam_cli.mock_exam.load_profile(), 11, 4, 0)
        first = BY_ID[form["items"][0]["id"]]
        answers = ["a", str(first.correct_answer), "s", "f", "g 4", "r", "s", "n", "s", "y"]
        exam_cli.run_mock(QUESTIONS, ask=scripted(answers), out=self.out.append, now=now, seed=11,
                          total_items=4, pbq_count=0, **paths)
        text = self.text()
        self.assertIn("No feedback until you submit", text)
        self.assertIn("Unanswered: [2, 3, 4]; flagged: [2]", text)
        self.assertIn("Overall                1/4 = 25.0%", text)
        self.assertIn("Not a CompTIA scaled score", text)
        record = json.loads(paths["mock_history_path"].read_text())[0]
        self.assertEqual((record["record_type"], record["unanswered"]), ("mock_exam", 3))
        self.assertFalse(paths["study_history_path"].exists(), "mock answers never enter spaced-review history")
        # No correctness feedback appeared before submission.
        self.assertNotIn(first.explanation, text.split("=== Mock exam result")[0])

    def test_readiness_and_acronym_reports(self):
        exam_cli.show_readiness(QUESTIONS, out=self.out.append, study_history_path=self.dir / "none.json",
                                pbq_history_path=self.dir / "p.json", mock_history_path=self.dir / "m.json")
        self.assertIn("insufficient_evidence", self.text())
        self.out.clear()
        self.assertEqual(exam_cli.show_acronym("tacacs+", out=self.out.append), 0)
        self.assertIn("ACR-280 TACACS+", self.text())
        self.assertIn("PBQ-0004", self.text())
        self.assertEqual(exam_cli.show_acronym("NOPE", out=self.out.append), 1)


if __name__ == "__main__":
    unittest.main()
