"""Phase 3 B1 — learner-data integrity (audit H1, M7, M8, M9; G1 D7, D12; G4 D1, D3, D4, D5, D9).

Every test works in a temporary working directory: all default history paths are relative (data/user/...), so the
real learner files can never be touched even if a patch were missing.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from security_plus_engine import exam_cli, history, learning, main, mastery, pbq, web_service as ws
from security_plus_engine.main import QUESTIONS

Q = next(q for q in QUESTIONS if q.question_id == "Q0769")  # reviewed assessment
# A second reviewed, live assessment for two-item quizzes. It must be of ANOTHER concept: since the reviewed evidence
# levels were installed (mastery policy v6), Q0770 (4.5-C01, like Q0769) is an application item too, so a sure-correct
# answer to Q0769 rightly holds it for 12 h (CX-2 spacing hold) and the quiz would serve only one item.
Q2 = next(q for q in QUESTIONS if q.purpose == "assessment" and q.concept_id != Q.concept_id
          and (q.content_review or {}).get("status") in mastery.VALIDATED and not learning.is_retired(q))
STUDY = Path("data/user/study_history.json")
PBQS = Path("data/user/pbq_history.json")
MOCKS = Path("data/user/mock_exam_history.json")


class InTempDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self.old)
        STUDY.parent.mkdir(parents=True)

    def rows(self, path=STUDY):
        return json.loads(path.read_text()) if path.exists() else []


class AppendTests(InTempDir):
    def test_concurrent_processes_lose_nothing(self):
        """Four independent OS processes append at the same time through the shared lock."""
        src = str(Path(history.__file__).resolve().parents[1])
        script = ("import sys; from security_plus_engine import history; from security_plus_engine.main import QUESTIONS\n"
                  "q = next(x for x in QUESTIONS if x.question_id == 'Q0769')\n"
                  "for i in range(25):\n"
                  "    r = history.create_attempt_record(q, q.correct_answer, True, 'sure'); r['attempt_id'] = sys.argv[1] + str(i)\n"
                  "    history.append_record(r, history.HISTORY_PATH)\n")
        env = {k: v for k, v in os.environ.items() if k != "SPE_DATA_DIR"}  # final-run CS-03
        env["PYTHONPATH"] = src
        procs = [subprocess.Popen([sys.executable, "-c", script, f"w{w}-"], cwd=self.tmp.name, env=env)
                 for w in range(4)]
        self.assertEqual([p.wait(timeout=120) for p in procs], [0, 0, 0, 0])
        ids = [r["attempt_id"] for r in self.rows()]
        self.assertEqual(len(ids), 100)
        self.assertEqual(len(set(ids)), 100)

    def test_retry_is_idempotent(self):
        record = history.create_attempt_record(Q, 1, False, "guess")
        record["attempt_id"] = "same"
        self.assertTrue(history.append_record(dict(record), STUDY)[1])
        self.assertFalse(history.append_record(dict(record), STUDY)[1])
        self.assertEqual(len(self.rows()), 1)

    def test_cli_quiz_save_preserves_a_concurrent_web_attempt(self):
        """Audit H1: the quiz rewrote its in-memory history and erased attempts saved meanwhile."""
        answers = iter(["1", "sure", "2", "sure"])

        def fake_input(prompt=""):
            value = next(answers)
            if prompt.startswith("Confidence") and value == "sure" and not self.rows():
                pass
            return value
        # A web attempt lands between quiz start (history loaded) and the first CLI save.
        real_save = main.save_quiz_attempt

        def save_then_check(session_history, attempt):
            if not any(r.get("interface") == "web" for r in self.rows()):
                ws.record_attempt(Q, Q.correct_answer, "sure", "web-concurrent", STUDY)
            real_save(session_history, attempt)
        with patch.object(main, "save_quiz_attempt", side_effect=save_then_check), \
                patch("builtins.input", side_effect=fake_input), redirect_stdout(StringIO()):
            main.run_quiz(limit=2, question_ids=[Q.question_id, Q2.question_id])
        rows = self.rows()
        self.assertIn("web-concurrent", [r.get("attempt_id") for r in rows])
        self.assertEqual(sum(r.get("interface") == "cli" for r in rows), 2)
        self.assertEqual(len({r["attempt_id"] for r in rows}), 3)


class ValidationTests(InTempDir):
    BAD = {"invalid json": "{oops", "not a list": "{}", "non-object entries": '[1, "x"]', "empty file": "",
           "partial write": '[{"question_id": "Q0001"', "not utf-8": b"\xff\xfe[]"}

    def test_load_history_rejects_malformed_files_without_touching_them(self):
        for name, content in self.BAD.items():
            with self.subTest(name):
                STUDY.write_bytes(content if isinstance(content, bytes) else content.encode())
                before = STUDY.read_bytes()
                with self.assertRaises(history.HistoryFormatError):
                    history.load_history(STUDY)
                with self.assertRaises(ws.HistoryError):
                    ws.read_history(STUDY)
                self.assertEqual(STUDY.read_bytes(), before)

    def test_directory_or_unreadable_history_gives_a_message(self):
        """B1 review: a history path that is a directory raised IsADirectoryError tracebacks in 12 CLI cases."""
        for path in (STUDY, PBQS, MOCKS):
            for mode, over in {"quiz": {"adaptive": True, "limit": 1}, "readiness": {"readiness": True},
                               "mock": {"mock": True}, "adaptive-session": {"adaptive_session": "ALL"},
                               "pbq": {"pbq": "PBQ-0003"}}.items():
                with self.subTest(path=str(path), mode=mode):
                    for p in (STUDY, PBQS, MOCKS):
                        if p.is_dir():
                            p.rmdir()
                        p.unlink(missing_ok=True)
                    path.mkdir()
                    out = StringIO()
                    with redirect_stdout(out), patch("sys.stdin", StringIO("")):
                        main.main(self.args(**over))
                    self.assertNotIn("Traceback", out.getvalue())
                    self.assertTrue(path.is_dir(), "left in place")
                    path.rmdir()

    def test_records_missing_fields_never_crash_ordering_or_progress(self):
        """B1 review: [{}] crashed --adaptive (KeyError 'concept_id')."""
        STUDY.write_text('[{}, {"concept_id": 5}, {"question_id": "Q0769"}]')
        out = StringIO()
        with redirect_stdout(out), patch("sys.stdin", StringIO("")):
            main.main(self.args(adaptive=True, limit=1))
        self.assertNotIn("Traceback", out.getvalue())
        self.assertEqual(json.loads(STUDY.read_text())[:3], [{}, {"concept_id": 5}, {"question_id": "Q0769"}],
                         "malformed old records are preserved, never rewritten")

    def test_append_refuses_to_write_over_a_malformed_file(self):
        STUDY.write_text('[1, "x"]')
        record = history.create_attempt_record(Q, 1, False, "guess")
        record["attempt_id"] = "a"
        with self.assertRaises(history.HistoryFormatError):
            history.append_record(record, STUDY)
        self.assertEqual(STUDY.read_text(), '[1, "x"]')

    @staticmethod
    def args(**over):
        base = dict(adaptive=False, limit=None, objective=None, review=False, lessons=False, lesson=None,
                    exercise=None, coverage=None, study=None, progress=False, pbq=None, mock=False, readiness=False,
                    acronyms=None, adaptive_session=None)
        base.update(over)
        return argparse.Namespace(**base)

    def test_every_history_mode_gives_a_message_not_a_traceback(self):
        modes = {"quiz": {}, "review": {"review": True}, "readiness": {"readiness": True}, "mock": {"mock": True},
                 "adaptive-session": {"adaptive_session": "ALL"}, "pbq": {"pbq": "PBQ-0003"}}
        files = {"study": STUDY, "pbq": PBQS, "mock": MOCKS}
        for fname, path in files.items():
            for bad in ("{oops", '[1, "x"]'):
                for mode, over in modes.items():
                    with self.subTest(file=fname, bad=bad, mode=mode):
                        for p in files.values():
                            p.unlink(missing_ok=True)
                        path.write_text(bad)
                        out = StringIO()
                        # exam_cli binds `ask=input` at import, so an empty stdin (EOF) is what stops prompts.
                        with redirect_stdout(out), patch("sys.stdin", StringIO("")):
                            code = main.main(self.args(**over))
                        text = out.getvalue()
                        self.assertNotIn("Traceback", text)
                        if mode == "pbq" and fname == "mock" or mode in {"quiz", "review"} and fname != "study" \
                                or mode == "adaptive-session" and fname == "mock":
                            continue  # this mode does not read that file
                        self.assertEqual(code, 1, text)
                        self.assertRegex(text, r"(?i)could not (be used|read)")
                        self.assertNotIn("Score", text, "stops before the learner does any work")
                        self.assertEqual(path.read_text(), bad, "the file is left untouched")

    def test_cli_pbq_validates_history_before_grading(self):
        """Audit M7: --pbq graded and showed feedback, then crashed before saving."""
        STUDY.write_text("{oops")
        out = StringIO()
        with redirect_stdout(out), patch("sys.stdin", StringIO("")):
            code = main.main(self.args(pbq="PBQ-0003"))
        self.assertEqual(code, 1)
        self.assertNotIn("Score", out.getvalue(), "nothing graded")
        self.assertFalse(PBQS.exists())


class CliWriterTests(InTempDir):
    def test_cli_pbq_and_mock_use_locked_idempotent_appends_with_interface(self):
        item = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0003")
        # A non-blank answer to every prompt ("1"), and "sure" when asked for confidence.
        ask = lambda prompt="": "s" if prompt.startswith("Confidence") else "1"  # noqa: E731
        with redirect_stdout(StringIO()):
            exam_cli.run_pbq("PBQ-0003", ask=ask, out=lambda *a: None, history_path=PBQS)
        saved = self.rows(PBQS)
        self.assertEqual(len(saved), 1)
        self.assertEqual((saved[0]["interface"], bool(saved[0]["attempt_id"])), ("cli", True))
        feed2 = iter(["s", "y"])
        exam_cli.run_mock(QUESTIONS, ask=lambda prompt="": next(feed2), out=lambda *a: None, seed=4,
                          study_history_path=STUDY, pbq_history_path=PBQS, mock_history_path=MOCKS)
        self.assertEqual(len(self.rows(MOCKS)), 1)
        self.assertEqual(len(self.rows(PBQS)), 1, "an unanswered mock PBQ adds no PBQ evidence")

    def test_interrupt_keeps_answers_already_given(self):
        feed = iter(["1", "sure", KeyboardInterrupt])

        def ask(prompt=""):
            value = next(feed)
            if value is KeyboardInterrupt:
                raise KeyboardInterrupt
            return value
        out = StringIO()
        with patch("builtins.input", side_effect=ask), redirect_stdout(out):
            code = main.main(ValidationTests.args(limit=3))
        self.assertEqual(code, 1)
        self.assertIn("Every answer already given was saved", out.getvalue())
        self.assertNotIn("Traceback", out.getvalue())
        self.assertEqual(len(self.rows()), 1)


class TimestampTests(unittest.TestCase):
    def test_z_and_offsets_parse_naive_and_garbage_are_ignored(self):
        self.assertEqual(learning.utc_time("2026-11-01T10:00:00Z"), learning.utc_time("2026-11-01T10:00:00+00:00"))
        self.assertEqual(learning.utc_time("2026-11-01T12:00:00+02:00").hour, 10)
        for bad in ("2026-11-01T10:00:00", "yesterday", None, 5, "9999-12-31T23:59:59-14:00"):
            self.assertIsNone(learning.utc_time(bad), bad)

    def test_z_records_count_as_evidence(self):
        rows = [{"question_id": q.question_id, "concept_id": q.concept_id, "correct": True, "confidence": "sure",
                 "answer": q.correct_answer, "timestamp": ts}
                for q, ts in zip([q for q in QUESTIONS if q.concept_id == "4.5-C02" and q.purpose == "assessment"][:2],
                                 ("2026-11-01T10:00:00Z", "2026-11-02T10:00:00Z"))]
        from datetime import datetime, timezone
        state = mastery.concept_mastery(QUESTIONS, rows, (), datetime(2026, 11, 3, tzinfo=timezone.utc))
        self.assertIn("4.5-C02", state)


if __name__ == "__main__":
    unittest.main()
