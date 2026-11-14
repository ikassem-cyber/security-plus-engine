"""Phase 3 B5 — reliability (audit G1 D5, D10, D11, D13, D14; G4 D6, D7, D11). Temp working directory only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import argparse
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from security_plus_engine import exam_cli, main, mock_exam, web_service as ws
from security_plus_engine.main import QUESTIONS


class InTemp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self.old)
        self.d = Path(self.tmp.name)


class MockProgressValidationTests(InTemp):
    def state(self, **over):
        s = {"form": {"items": [{"kind": "mcq", "id": "Q0769", "unseen": True}], "duration_minutes": 90, "seed": 1,
                      "exam_code": "SY0-701"},
             "started_at": datetime.now(timezone.utc).isoformat(), "responses": {}, "confidence": {}, "flagged": [],
             "position": 0}
        s.update(over)
        return s

    def test_offset_far_future_and_non_canonical_keys_are_unresumable(self):
        for name, st in {"offset overflow (G1 D5)": self.state(started_at="9999-12-31T23:00:00+14:00"),
                         "future start (G1 D14)": self.state(started_at="2099-01-01T00:00:00+00:00"),
                         "key 00 (G1 D13)": self.state(responses={"00": 1}, confidence={"00": "sure"}),
                         "arabic digit": self.state(responses={"٠": 1}, confidence={"٠": "sure"})}.items():
            with self.subTest(name):
                path = self.d / "p.json"
                path.write_text(json.dumps(st))
                with self.assertRaises(ws.HistoryError):
                    ws.load_mock_progress(path, {"Q0769"}, set())
                for kept in self.d.glob("p.json.corrupt-*"):
                    kept.unlink()

    def test_current_offset_start_is_accepted(self):
        path = self.d / "p.json"
        local = datetime.now(timezone(timedelta(hours=-5))).isoformat()
        path.write_text(json.dumps(self.state(started_at=local)))
        self.assertIsNotNone(ws.load_mock_progress(path, {"Q0769"}, set()))


class CliMockResumeTests(InTemp):
    def test_interrupted_cli_mock_resumes_and_finishes_once(self):
        """Audit G4 D7: an interrupted CLI mock lost the whole sitting."""
        paths = dict(study_history_path=self.d / "s.json", pbq_history_path=self.d / "p.json",
                     mock_history_path=self.d / "m.json")
        clock = [datetime.now(timezone.utc)]
        first = iter(["a", "2", "s", KeyboardInterrupt])

        def ask1(prompt=""):
            v = next(first)
            if v is KeyboardInterrupt:
                raise KeyboardInterrupt
            return v
        form_ids = None
        with self.assertRaises(KeyboardInterrupt):
            exam_cli.run_mock(QUESTIONS, ask=ask1, out=lambda *a: None, now=lambda: clock[0], seed=11,
                              total_items=10, pbq_count=0, **paths)
        progress = self.d / "mock_cli_in_progress.json"
        saved = json.loads(progress.read_text())
        form_ids = [i["id"] for i in saved["form"]["items"]]
        self.assertEqual(len(saved["responses"]), 1, "the answer given before the interrupt was kept")
        second = iter(["y", "s", "y"])
        out = []
        exam_cli.run_mock(QUESTIONS, ask=lambda prompt="": next(second), out=out.append, now=lambda: clock[0],
                          seed=99, total_items=10, pbq_count=0, **paths)
        self.assertIn("unfinished mock exam", "\n".join(out))
        records = json.loads(paths["mock_history_path"].read_text())
        self.assertEqual(len(records), 1)
        self.assertEqual([i["id"] for i in records[0]["items"]], form_ids, "the resumed form, not a new one")
        self.assertEqual(records[0]["unanswered"], 9)
        self.assertFalse(progress.exists())

    def test_declining_resume_keeps_the_old_sitting_aside(self):
        paths = dict(study_history_path=self.d / "s.json", pbq_history_path=self.d / "p.json",
                     mock_history_path=self.d / "m.json")

        def ask(prompt=""):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            exam_cli.run_mock(QUESTIONS, ask=ask, out=lambda *a: None, seed=1, total_items=10, pbq_count=0, **paths)
        answers = iter(["n", "s", "y"])
        exam_cli.run_mock(QUESTIONS, ask=lambda prompt="": next(answers), out=lambda *a: None, seed=2,
                          total_items=10, pbq_count=0, **paths)
        self.assertEqual(len(list(self.d.glob("mock_cli_in_progress.json.abandoned-*"))), 1)


class CliMockMessageTests(InTemp):
    def test_mistyped_resume_answer_never_abandons_and_interrupt_message_is_true(self):
        paths = dict(study_history_path=self.d / "s.json", pbq_history_path=self.d / "p.json",
                     mock_history_path=self.d / "m.json")

        def stop(prompt=""):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            exam_cli.run_mock(QUESTIONS, ask=stop, out=lambda *a: None, seed=1, total_items=10, pbq_count=0, **paths)
        answers = iter(["", "yes please", "y", "s", "y"])  # blank and a typo are re-asked; "y" resumes
        exam_cli.run_mock(QUESTIONS, ask=lambda prompt="": next(answers), out=lambda *a: None, seed=2,
                          total_items=10, pbq_count=0, **paths)
        self.assertEqual(list(self.d.glob("*.abandoned-*")), [])
        out = StringIO()
        with redirect_stdout(out), patch("sys.stdin", StringIO("")):
            main.main(CliArgumentTests.args(mock=True))
        self.assertIn("mock exam progress was saved", out.getvalue())


class CliArgumentTests(InTemp):
    @staticmethod
    def args(**over):
        base = dict(adaptive=False, limit=None, objective=None, review=False, lessons=False, lesson=None,
                    exercise=None, coverage=None, study=None, progress=False, pbq=None, mock=False, readiness=False,
                    acronyms=None, adaptive_session=None)
        base.update(over)
        return argparse.Namespace(**base)

    def test_adaptive_session_objective_is_validated_and_limit_is_accepted(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main.main(self.args(adaptive_session="9.9")), 2)
        self.assertIn("Unknown objective 9.9", out.getvalue())
        with redirect_stdout(StringIO()), patch.object(exam_cli, "run_adaptive_session", return_value=0) as run:
            self.assertEqual(main.main(self.args(adaptive_session="4.5", limit=5)), 0)
        self.assertEqual(run.call_args.kwargs["limit"], 5)


if __name__ == "__main__":
    unittest.main()
