"""The committed content-status matrix must match what tools/content_audit.py generates from the repository."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("content_audit", ROOT / "tools" / "content_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ContentAuditTests(unittest.TestCase):
    def test_committed_matrix_is_current(self):
        js, md = audit.outputs()
        self.assertEqual(audit.JSON_PATH.read_text(encoding="utf-8"), js, "run: python tools/content_audit.py")
        self.assertEqual(audit.MD_PATH.read_text(encoding="utf-8"), md, "run: python tools/content_audit.py")

    def test_status_rules(self):
        base = {"lesson_module": {"scope": "complete", "module_status": "independent_agent_reviewed", "independently_verified": False},
                "official_items": 2, "items_taught": 2, "items_assessed": 2, "concepts": 1, "concepts_with_lesson": 1,
                "concepts_with_knowledge_check": 1, "concepts_with_2plus_assessment": 1, "assessment_questions": 2,
                "knowledge_checks": 1, "question_review": {"independent_agent_reviewed": 3}}
        self.assertEqual(audit._status(base), "complete_reviewed")
        self.assertEqual(audit._status({**base, "question_review": {"agent_draft": 1, "independent_agent_reviewed": 2}}), "complete_unreviewed")
        self.assertEqual(audit._status({**base, "question_review": {"not_recorded": 1, "independent_agent_reviewed": 2}}),
                         "complete_unreviewed", "a missing review record is not a review (Phase 2 audit)")
        self.assertEqual(audit._status({**base, "items_assessed": 1}), "partial")
        self.assertEqual(audit._status({**base, "lesson_module": {**base["lesson_module"], "scope": "partial"}}), "partial")
        self.assertEqual(audit._status({**base, "lesson_module": None, "assessment_questions": 0, "knowledge_checks": 0}), "missing")

    def test_never_reports_unreviewed_or_unverified_as_human_verified(self):
        data = audit.build()
        for o in data["objectives"]:
            if o["lesson_module"]:
                self.assertFalse(o["lesson_module"]["independently_verified"])
        self.assertIn("not human/SME", data["caveat"])


if __name__ == "__main__":
    unittest.main()
