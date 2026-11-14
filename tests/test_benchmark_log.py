"""External benchmark log (benchmark_log.py): validation, locked atomic idempotent appends, mode preservation,
recovery from malformed or interrupted files, and isolation from every existing learner file. Temp dirs only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never touch a pre-set learner data dir
import hashlib
import json
import stat
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import benchmark_log as bl, history

NOW = datetime(2026, 11, 9, 12, tzinfo=timezone.utc)


def record(**over):
    kw = dict(provider="Vendor A", taken_on="2026-11-01", score="78", domains={"1.0": "80"}, notes="timed")
    kw.update(over)
    return bl.make_record(kw.pop("provider"), kw.pop("taken_on"), kw.pop("score"), kw.pop("domains"),
                          kw.pop("notes"), now=NOW, **kw)


class ValidationTests(unittest.TestCase):
    def test_valid_record_has_only_whitelisted_fields(self):
        r = record(score="70/90", domains=["1=80", "3.0=12/15"])
        self.assertEqual(set(r), set(bl.FIELDS))
        self.assertEqual(r["score_percent"], 77.8)
        self.assertEqual(r["score_raw"], {"correct": 70, "total": 90})
        self.assertEqual(r["domains"], {"1.0": 80.0, "3.0": 80.0})
        self.assertEqual(bl.validate_record(r), [])

    def test_invalid_inputs_are_rejected(self):
        for over, needle in ((dict(provider=""), "Provider is required"),
                             (dict(provider="x" * 81), "longer than 80"),
                             (dict(provider="a\nb"), "one line"),
                             (dict(taken_on="11/01/2026"), "not a valid YYYY-MM-DD"),
                             (dict(taken_on="2026-12-01"), "in the future"),
                             (dict(score="750"), "not a scaled score"),
                             (dict(score="-1"), "between 0 and 100"),
                             (dict(score="91/90"), "correct <= total"),
                             (dict(score="abc"), "not a number"),
                             (dict(score=""), "required"),
                             (dict(domains={"6.0": "50"}), "Unknown domain"),
                             (dict(domains=["1.0=80", "1=70"]), "given twice"),
                             (dict(domains=["1.0:80"]), "must look like"),
                             (dict(notes="n" * 501), "longer than 500"),
                             (dict(notes="bell\x07"), "control characters")):
            with self.subTest(over=over), self.assertRaises(bl.BenchmarkError) as cm:
                record(**over)
            self.assertIn(needle, str(cm.exception))

    def test_stored_rows_with_extra_fields_are_not_usable(self):
        r = record()
        self.assertIn("unexpected fields: question_text", bl.validate_record({**r, "question_text": "copied"}))
        self.assertTrue(bl.validate_record({**r, "score_percent": 120}))
        self.assertTrue(bl.validate_record({**r, "domains": {"1.0": True}}))


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="spe-bench-")
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.path = bl.benchmark_path(self.dir)
        self.history_files = {"study_history.json": "[]", "pbq_history.json": "[]", "mock_exam_history.json": "[]",
                              "exposure_ledger.json": "[]"}
        for name, text in self.history_files.items():
            (self.dir / name).write_text(text, encoding="utf-8")

    def digests(self):
        return {n: hashlib.sha256((self.dir / n).read_bytes()).hexdigest() for n in self.history_files}

    def test_append_is_idempotent_and_never_touches_history_files(self):
        before = self.digests()
        r = record()
        stored, created = bl.append_benchmark(r, self.path)
        self.assertTrue(created)
        again, created2 = bl.append_benchmark(r, self.path)
        self.assertFalse(created2)
        self.assertEqual(again, stored)
        self.assertEqual(len(json.loads(self.path.read_text())), 1)
        self.assertEqual(self.digests(), before)
        self.assertEqual(self.path.name, "external_benchmarks.json")

    def test_new_file_is_private_and_existing_mode_is_preserved(self):
        bl.append_benchmark(record(), self.path)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.path.chmod(0o640)
        bl.append_benchmark(record(provider="Vendor B"), self.path)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o640)
        self.assertEqual(len(bl.load_benchmarks(self.path)["records"]), 2)

    def test_concurrent_appends_are_all_kept(self):
        records = [record(provider=f"Vendor {i}") for i in range(12)]
        threads = [threading.Thread(target=bl.append_benchmark, args=(r, self.path)) for r in records]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        stored = {r["benchmark_id"] for r in json.loads(self.path.read_text())}
        self.assertEqual(stored, {r["benchmark_id"] for r in records})

    def test_malformed_file_is_left_untouched_and_nothing_is_written(self):
        for text in ("{oops", '{"a": 1}', "[1, 2]"):
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(history.HistoryFormatError):
                    bl.append_benchmark(record(), self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), text)
                with self.assertRaises(history.HistoryFormatError):
                    bl.load_benchmarks(self.path)

    def test_failed_write_keeps_the_previous_file_and_leaves_no_temp_file(self):
        bl.append_benchmark(record(), self.path)
        good = self.path.read_bytes()
        with patch("security_plus_engine.history.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                bl.append_benchmark(record(provider="Vendor B"), self.path)
        self.assertEqual(self.path.read_bytes(), good, "atomic: the old file is intact")
        self.assertEqual([p.name for p in self.dir.iterdir() if p.name.startswith(".external_benchmarks_")], [])

    def test_stray_temp_file_and_invalid_rows_are_ignored_on_read(self):
        bl.append_benchmark(record(), self.path)
        (self.dir / ".external_benchmarks_crash.tmp").write_text("[garbage", encoding="utf-8")
        rows = json.loads(self.path.read_text())
        rows.append({**rows[0], "benchmark_id": "bm-hand-edited", "score_percent": "high"})
        self.path.write_text(json.dumps(rows), encoding="utf-8")
        loaded = bl.load_benchmarks(self.path)
        self.assertEqual(len(loaded["records"]), 1)
        self.assertEqual(loaded["invalid"], 1)
        bl.append_benchmark(record(provider="Vendor B"), self.path)  # recovery: appending still works
        self.assertEqual(len(bl.load_benchmarks(self.path)["records"]), 2)

    def test_missing_file_is_empty(self):
        self.assertEqual(bl.load_benchmarks(self.path)["records"], [])
        self.assertFalse(self.path.exists())

    def test_records_sort_by_date_taken(self):
        bl.append_benchmark(record(taken_on="2026-11-05"), self.path)
        bl.append_benchmark(record(taken_on="2026-10-01"), self.path)
        self.assertEqual([r["taken_on"] for r in bl.load_benchmarks(self.path)["records"]],
                         ["2026-10-01", "2026-11-05"])


if __name__ == "__main__":
    unittest.main()
