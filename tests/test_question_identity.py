"""Phase 3 guard: every question that existed at the Phase 3 baseline keeps its ID, answer key, concept and purpose.

Baseline: docs/phase3/question-identity-baseline.json (2,611 items, 2026-11-08). Option wording may be revised only with
a documented correction; the answer index, concept and purpose may not change silently.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import json
from pathlib import Path
import unittest

from security_plus_engine.main import QUESTIONS

BASELINE = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "question-identity-baseline.json"


class QuestionIdentityTests(unittest.TestCase):
    def test_baseline_questions_keep_identity(self):
        base = json.loads(BASELINE.read_text(encoding="utf-8"))
        now = {q.question_id: q for q in QUESTIONS}
        missing = sorted(set(base) - set(now))
        self.assertEqual(missing, [], "historical question IDs must never disappear")
        changed = [qid for qid, b in base.items()
                   if (now[qid].correct_answer, now[qid].concept_id, now[qid].purpose)
                   != (b["correct_answer"], b["concept_id"], b["purpose"])]
        self.assertEqual(changed, [], "answer key / concept / purpose changed for historical IDs")


if __name__ == "__main__":
    unittest.main()
