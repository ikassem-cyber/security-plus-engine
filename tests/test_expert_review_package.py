"""Phase 3 C3: the human/SME review package never claims verification and never pre-fills reviewer fields."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import expert_review_package as pkg  # noqa: E402


class PackageTests(unittest.TestCase):
    def test_package_is_stratified_and_blank_for_humans(self):
        rows = pkg.build()
        sections = {r["section"] for r in rows}
        self.assertTrue({"A representative", "B difficult keys", "D PBQs", "E acronyms"} <= sections)
        self.assertTrue(all(not r[k] for r in rows for k in ("reviewer_verdict", "reviewer_name",
                                                              "reviewer_qualification", "review_date")))
        _, md = pkg.outputs(rows)
        self.assertIn("Gate status: PENDING", md)
        self.assertIn("No item in this repository is human- or SME-verified", md)

    def test_no_human_verified_status_exists_anywhere(self):
        from security_plus_engine.main import QUESTIONS
        from security_plus_engine import pbq
        self.assertFalse(any((q.content_review or {}).get("status") == "human_verified" for q in QUESTIONS))
        self.assertFalse(any((p.get("content_review") or {}).get("status") == "human_verified" for p in pbq.load_pbqs()))


if __name__ == "__main__":
    unittest.main()
