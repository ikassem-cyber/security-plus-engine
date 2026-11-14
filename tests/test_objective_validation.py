"""Malformed JSON values must be reported with a concept and field, not crash."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
import json
from pathlib import Path
import unittest
from security_plus_engine.objective_validation import validate_objectives

DATA = Path(__file__).resolve().parents[1] / "src/security_plus_engine/data"


class TestMalformedConcepts(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DATA / "sy0_701_objectives.json").read_text())
        self.coverage = json.loads((DATA / "sy0_701_coverage.json").read_text())

    def test_malformed_lists_and_provenance_report_location_without_mutation(self):
        for field in ("question_types", "related_concepts", "provenance"):
            for invalid in (None, 42, "MCQ", [None], {"wrong": []} if field != "provenance" else []):
                with self.subTest(field=field, value=invalid):
                    data = deepcopy(self.data)
                    concept = data["domains"][0]["objectives"][0]["concepts"][0]
                    concept[field] = invalid
                    before = deepcopy(data)
                    errors = validate_objectives(data, self.coverage)
                    self.assertTrue(any("1.1-C01" in e and field in e for e in errors), errors)
                    self.assertEqual(data, before)

    def test_empty_relationships_are_valid_but_empty_question_types_are_not(self):
        c = self.data["domains"][0]["objectives"][0]["concepts"][0]
        c["related_concepts"] = []
        self.assertEqual(validate_objectives(self.data, self.coverage), [])
        c["question_types"] = []
        self.assertTrue(any("question_types must not be empty" in e for e in validate_objectives(self.data, self.coverage)))

    def test_malformed_provenance_members_are_reported(self):
        c = self.data["domains"][0]["objectives"][0]["concepts"][0]
        for key in ("content_origin", "alignment", "source_topics"):
            with self.subTest(key=key):
                original = c["provenance"][key]
                c["provenance"][key] = {"invalid": []}
                self.assertTrue(validate_objectives(self.data, self.coverage))
                c["provenance"][key] = original
