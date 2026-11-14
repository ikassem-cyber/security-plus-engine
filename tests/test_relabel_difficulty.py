"""tools/relabel_difficulty.py: reviewed difficulty relabels change only the label, only when the live label still
matches, preserve each file's JSON layout byte-for-byte otherwise, and are logged (final run, finding CA-10)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import relabel_difficulty as rd  # noqa: E402


class RelabelToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.qdir = self.tmp / "questions"
        self.qdir.mkdir()
        recs = [{"question_id": "Q9001", "purpose": "assessment", "difficulty": "medium", "prompt": "p1 – ü"},
                {"question_id": "Q9002", "purpose": "assessment", "difficulty": "medium", "prompt": "p2"},
                {"question_id": "Q9003", "purpose": "knowledge_check", "difficulty": "medium", "prompt": "p3"}]
        self.raw = json.dumps(recs, indent=2, ensure_ascii=False) + "\n"
        (self.qdir / "bank.json").write_text(self.raw, encoding="utf-8")
        self.review = self.tmp / "review.json"
        self.review.write_text(json.dumps({"reviewer": "test", "items": [
            {"question_id": "Q9001", "verdict": "relabel", "from": "medium", "to": "easy", "reason": "recall"},
            {"question_id": "Q9002", "verdict": "keep", "from": "medium", "to": "medium", "reason": "plausible"},
            {"question_id": "Q9003", "verdict": "relabel", "from": "medium", "to": "easy", "reason": "kc"},
            {"question_id": "Q9004", "verdict": "relabel", "from": "hard", "to": "medium", "reason": "missing"},
            {"question_id": "Q9002", "verdict": "relabel", "from": "hard", "to": "trivial", "reason": "bad"}]}))
        self.log = self.tmp / "log.json"

    def test_only_reviewed_matching_assessment_labels_change_and_are_logged(self):
        changed, skipped = rd.apply([self.review], qdir=self.qdir, log_path=self.log)
        self.assertEqual([c["question_id"] for c in changed], ["Q9001"])
        self.assertIn("Q9003", {s[0] for s in skipped})  # knowledge checks are never relabelled here
        self.assertIn(("Q9004", "not found in bank"), skipped)
        text = (self.qdir / "bank.json").read_text(encoding="utf-8")
        self.assertEqual(text, self.raw.replace('"difficulty": "medium",\n    "prompt": "p1', '"difficulty": "easy",\n    "prompt": "p1'))
        self.assertEqual(json.loads(self.log.read_text())["relabels"][0]["to"], "easy")
        self.assertEqual([p.name for p in self.qdir.iterdir()], ["bank.json"])  # no temp files left

    def test_reapplying_is_a_no_op(self):
        rd.apply([self.review], qdir=self.qdir, log_path=self.log)
        changed, skipped = rd.apply([self.review], qdir=self.qdir, log_path=self.log)
        self.assertEqual(changed, [])
        self.assertIn("Q9001", {s[0] for s in skipped})


class LiveRelabelLogTests(unittest.TestCase):
    def test_every_logged_relabel_is_live_and_reviewed(self):
        if not rd.LOG.exists():
            self.skipTest("no relabels applied")
        from security_plus_engine.main import QUESTIONS
        by_id = {q.question_id: q for q in QUESTIONS}
        for r in json.loads(rd.LOG.read_text(encoding="utf-8"))["relabels"]:
            with self.subTest(r["question_id"]):
                self.assertTrue(Path(ROOT / r["review"]).exists() or Path(r["review"]).exists())
                q = by_id[r["question_id"]]
                self.assertEqual(q.purpose, "assessment")
                self.assertEqual(q.difficulty, r["to"])  # a later relabel would need a new log entry


if __name__ == "__main__":
    unittest.main()
