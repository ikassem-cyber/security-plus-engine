"""Roadmap M9 audit tools: item statistics (explicit path, honest small-n) and the stale-source review queue."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import item_statistics  # noqa: E402
import source_staleness  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402

NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


class ItemStatsTests(unittest.TestCase):
    def test_missing_history_path_is_an_error_not_an_empty_report(self):
        """R6: a mistyped path printed an empty report and exited 0."""
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "item_statistics.py"), str(Path(d) / "nope.json")],
                               capture_output=True, text=True, cwd=d, env={"PYTHONPATH": str(ROOT / "src")})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not found", r.stderr)

    def test_flags_need_enough_first_attempts_and_ignore_repeats(self):
        q = next(x for x in QUESTIONS if x.purpose == "assessment")
        rec = lambda learner, ok, d: {"question_id": q.question_id, "correct": ok, "confidence": "sure",  # noqa: E731
                                      "learner": learner, "timestamp": (NOW - timedelta(days=d)).isoformat()}
        few = item_statistics.item_stats(QUESTIONS, [rec("me", False, 2), rec("me", True, 1)], min_n=20)
        self.assertEqual((few["items"][q.question_id]["n"], few["flags"]), (1, {}), "repeats and small n never flag")
        many = item_statistics.item_stats(QUESTIONS, [rec(f"l{i}", False, 1) for i in range(25)], min_n=20)
        self.assertEqual(many["flags"][q.question_id]["flag"], "too_hard")
        self.assertEqual(item_statistics.item_stats(QUESTIONS, [{"question_id": ["x"]}, "junk"])["items_with_data"], 0)


class StalenessTests(unittest.TestCase):
    def test_recorded_supersessions_are_found_and_disclosure_is_checked(self):
        rows = source_staleness.stale_citations()
        rfc = [r for r in rows if r["cites"] == "rfc7489"]
        self.assertTrue(rfc and all(r["disclosed_in_caveats"] for r in rfc), "4.5 discloses RFC 9989")


if __name__ == "__main__":
    unittest.main()
