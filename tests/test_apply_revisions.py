"""tools/apply_revisions.py: refuses drift and identity changes, honours rejects; temp files only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apply_revisions as ar  # noqa: E402


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.bank = d / "bank.json"
        self.q = {"question_id": "Q9", "concept_id": "1.1-C01", "purpose": "assessment", "correct_answer": 2,
                  "prompt": "old", "options": ["a", "b", "c", "d"]}
        self.bank.write_text(json.dumps([self.q], indent=1))
        self.batch, self.review = d / "batch.json", d / "review.json"
        self.q["option_explanations"] = ["w", "Correct.", "x", "y"]
        self.q["explanation"] = "Because."
        self.bank.write_text(json.dumps([self.q], indent=1))
        old_root = ar.ALLOWED_ROOT
        ar.ALLOWED_ROOT = d.resolve()  # the temp "bank" directory
        self.addCleanup(setattr, ar, "ALLOWED_ROOT", old_root)
        # refactor V1: a temp bank records its versions in a temp ledger (never the live one)
        real_apply = ar.apply
        ledger = d / "content_revisions.json"
        self.addCleanup(setattr, ar, "apply", real_apply)
        ar.apply = lambda *a, **k: real_apply(*a, **{"revisions_path": ledger, **k})

    def stage(self, after, verdict="approve", edits=()):
        # refactor V1: a staged revision needs a reason (it becomes the content-version row's reason)
        self.batch.write_text(json.dumps({"revisions": [{"question_id": "Q9", "file": str(self.bank),
                                                         "before": self.q, "after": after, "reason": "test"}]}))
        self.review.write_text(json.dumps({"items": [{"question_id": "Q9", "verdict": verdict, "edits": list(edits)}]}))

    def test_applies_with_edits_and_records_outcome(self):
        self.stage(dict(self.q, prompt="new"), "approve_with_minor_edits",
                   [{"field": "options[0]", "from": "a", "to": "A"}])
        ar.apply(self.batch, self.review)
        live = json.loads(self.bank.read_text())[0]
        self.assertEqual((live["prompt"], live["options"][0]), ("new", "A"))
        self.assertIn("applied", json.loads(self.batch.read_text())["revisions"][0])

    def test_refuses_answer_change_and_drift_and_skips_rejects(self):
        self.stage(dict(self.q, correct_answer=3))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.stage(dict(self.q, prompt="new"))
        self.bank.write_text(json.dumps([dict(self.q, prompt="edited elsewhere")], indent=1))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.bank.write_text(json.dumps([self.q], indent=1))
        self.stage(dict(self.q, prompt="new"), "reject")
        done, rejected = ar.apply(self.batch, self.review)
        self.assertEqual((done, [q for q, _ in rejected]), ([], ["Q9"]))
        self.assertEqual(json.loads(self.bank.read_text())[0]["prompt"], "old")

    def test_only_explicit_approvals_apply_and_structure_is_checked(self):
        """R2 review: any verdict other than 'reject' was applied; malformed records were written."""
        self.stage(dict(self.q, prompt="new"), "needs_major_rework")
        self.assertEqual(ar.apply(self.batch, self.review)[0], [])
        self.stage(dict(self.q, options=["a", "b", "c"]))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.assertEqual(json.loads(self.bank.read_text())[0]["prompt"], "old")

    def test_objective_and_empty_explanations_are_protected_and_verdicts_recorded(self):
        """R3 review: objective_id could change; empty explanations passed; mistyped verdicts were logged as reject."""
        self.q.update(objective_id="3.4", domain="3.0", explanation="ok")
        self.bank.write_text(json.dumps([self.q], indent=1))
        self.stage(dict(self.q, objective_id="1.1"))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.stage(dict(self.q, explanation=""))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.stage(dict(self.q, prompt="new"), "Approve")
        ar.apply(self.batch, self.review)
        self.assertEqual(json.loads(self.batch.read_text())["revisions"][0]["applied"]["verdict"], "not applied (Approve)")

    def test_refuses_files_outside_the_bank(self):
        ar.ALLOWED_ROOT = (ROOT / "src" / "security_plus_engine" / "data" / "questions").resolve()
        self.stage(dict(self.q, prompt="new"))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)


if __name__ == "__main__":
    unittest.main()
