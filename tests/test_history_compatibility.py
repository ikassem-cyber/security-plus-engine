import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
from dataclasses import replace
import unittest
from security_plus_engine.history import create_attempt_record, summarize_historical_evidence
from security_plus_engine.main import QUESTIONS, get_adaptive_question_order, load_valid_concept_ids


class TestHistoricalMeaning(unittest.TestCase):
    def setUp(self):
        self.https = next(q for q in QUESTIONS if q.question_id == "Q0001")
        self.other = next(q for q in QUESTIONS if q.question_id == "Q0002")
        self.valid = load_valid_concept_ids()

    def test_old_https_attempt_influences_actual_adaptive_priority(self):
        # HTTPS would come first by input order without alias-aware evidence.
        history = [
            {"question_id": "Q0001", "concept_id": "4.1-C01", "correct": True},
            {"question_id": "Q0002", "concept_id": "1.2-C06", "correct": False},
        ]
        before = deepcopy(history)
        ordered = get_adaptive_question_order([self.https, self.other], history)
        self.assertEqual([q.question_id for q in ordered], ["Q0002", "Q0001"])
        self.assertEqual(history, before)

    def test_old_and_current_https_attempts_are_counted_once_each(self):
        history = [
            {"concept_id": "4.1-C01", "correct": True},
            {"concept_id": "4.5-C01", "correct": False},
        ]
        summary = summarize_historical_evidence(history, self.valid)
        self.assertEqual(summary["current"], {"4.5-C01": {"correct": 1, "total": 2, "accuracy": 50.0}})
        self.assertEqual(summary["legacy"], {})

    def test_semantic_correction_keeps_legacy_evidence_separate(self):
        history = [
            {"concept_id": "1.2-C15", "correct": True},
            {"concept_id": "1.2-C15", "concept_revision": 1, "correct": True},
            {"concept_id": "1.2-C15", "concept_revision": 2, "correct": False},
        ]
        before = deepcopy(history)
        summary = summarize_historical_evidence(history, self.valid)
        self.assertEqual(summary["current"]["1.2-C15"], {"correct": 0, "total": 1, "accuracy": 0.0})
        self.assertEqual(summary["legacy"]["1.2-C15"], {"correct": 2, "total": 2, "accuracy": 100.0})
        self.assertEqual(history, before)

    def test_legacy_c15_mastery_does_not_change_corrected_adaptive_priority(self):
        corrected = replace(self.other, question_id="TEST_C15", concept_id="1.2-C15")
        history = [{"concept_id": "1.2-C15", "correct": True}, {"concept_id": "1.2-C06", "correct": False}]
        ordered = get_adaptive_question_order([self.other, corrected], history)
        self.assertEqual(ordered[0].concept_id, "1.2-C15")  # Corrected meaning is unseen.

    def test_new_c15_attempts_are_revision_stamped_without_changing_question_id(self):
        corrected = replace(self.other, concept_id="1.2-C15")
        record = create_attempt_record(corrected, 2, True)
        self.assertEqual(record["concept_revision"], 2)
        self.assertEqual(record["question_id"], self.other.question_id)
        self.assertNotIn("concept_revision", create_attempt_record(self.https, 2, True))
