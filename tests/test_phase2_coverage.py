"""Regression checks for source traceability, omissions, and historical identities.

These tests detect drift in the reviewed crosswalk, not exam completeness.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
import json
from pathlib import Path
import unittest

from security_plus_engine.objective_validation import validate_objectives
from security_plus_engine.main import QUESTIONS

DATA = Path(__file__).resolve().parents[1] / "src/security_plus_engine/data"
EXPECTED_OBJECTIVES = {
    f"{domain}.{number}"
    for domain, count in [(1, 4), (2, 5), (3, 4), (4, 9), (5, 6)]
    for number in range(1, count + 1)
}


class TestPhase2Coverage(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DATA / "sy0_701_objectives.json").read_text())
        self.coverage = json.loads((DATA / "sy0_701_coverage.json").read_text())
        self.objectives = {
            o["id"]: o for d in self.data["domains"] for o in d["objectives"]
        }
        self.concepts = {
            c["concept_id"]: c for o in self.objectives.values() for c in o["concepts"]
        }

    def test_every_objective_has_a_reviewed_nonempty_map(self):
        self.assertEqual(set(self.objectives), EXPECTED_OBJECTIVES)
        self.assertEqual(set(self.coverage["objectives"]), EXPECTED_OBJECTIVES)
        self.assertEqual(validate_objectives(self.data, self.coverage), [])

    def test_source_version_and_generated_content_are_explicit(self):
        source = self.coverage["source"]
        self.assertEqual(source["exam_code"], "SY0-701")
        self.assertEqual(source["document_version"], "5.0")
        self.assertRegex(source["sha256"], r"^[a-f0-9]{64}$")
        self.assertEqual(self.data["coverage_source"], source)
        for concept in self.concepts.values():
            with self.subTest(concept=concept["concept_id"]):
                p = concept["provenance"]
                self.assertFalse(p["independently_verified"])
                self.assertEqual(p["source_id"], source["id"])
                self.assertIn("generated", p["content_origin"])

    def test_deleting_a_mapped_topic_is_detected(self):
        self.objectives["4.1"]["concepts"] = [
            c for c in self.objectives["4.1"]["concepts"] if c["name"] != "Input validation"
        ]
        errors = validate_objectives(self.data, self.coverage)
        self.assertTrue(any("Input validation" in e for e in errors), errors)

    def test_missing_source_link_is_detected(self):
        self.concepts["1.2-C05"]["provenance"]["source_topics"].remove("AAA / Authenticating systems")
        errors = validate_objectives(self.data, self.coverage)
        self.assertTrue(any("Authenticating systems" in e for e in errors), errors)

    def test_duplicate_wrong_objective_and_dangling_ids_are_detected(self):
        self.objectives["2.2"]["concepts"].append(deepcopy(self.concepts["1.2-C01"]))
        self.concepts["4.2-C01"]["related_concepts"] = ["4.2-C999"]
        errors = validate_objectives(self.data, self.coverage)
        self.assertTrue(any("duplicate concept" in e for e in errors), errors)
        self.assertTrue(any("must belong to 2.2" in e for e in errors), errors)
        self.assertTrue(any("4.2-C999" in e for e in errors), errors)

    def test_supplemental_concepts_are_not_official_coverage(self):
        for cid in ["1.4-C37", "1.4-C38", "1.4-C39", "4.1-C01", "4.5-C01"]:
            self.assertEqual(self.concepts[cid]["provenance"]["alignment"], "supplemental")
            self.assertEqual(self.concepts[cid]["provenance"]["source_topics"], [])

    def test_empty_relationships_are_allowed(self):
        self.concepts["4.2-C01"]["related_concepts"] = []
        self.assertEqual(validate_objectives(self.data, self.coverage), [])

    def test_legacy_concept_ids_and_question_ids_are_preserved(self):
        for oid, count in [("1.1", 10), ("1.2", 36), ("1.3", 18), ("1.4", 39), ("2.1", 19)]:
            expected = {f"{oid}-C{i:02d}" for i in range(1, count + 1)}
            self.assertTrue(expected.issubset(self.concepts))
        # Original IDs preserved; later batches (e.g. the 1.1 pilot) may add new IDs.
        self.assertTrue({f"Q{i:04d}" for i in range(1, 34)} <= {q.question_id for q in QUESTIONS})
        self.assertEqual(self.concepts["1.2-C15"]["name"], "Implicit trust zones")
        correction = self.concepts["1.2-C15"]["semantic_correction"]
        self.assertEqual(correction["previous_name"], "Secured zones")
        self.assertNotIn("Secured zones", self.concepts["1.2-C15"].get("aliases", []))
        self.assertEqual(correction["current_revision"], 2)
        self.assertEqual(self.concepts["1.2-C15"]["category"], "Zero trust data plane")

    def test_q0001_matches_https_without_repurposing_historical_id(self):
        q = next(q for q in QUESTIONS if q.question_id == "Q0001")
        self.assertEqual((q.domain, q.objective_id, q.concept_id), ("4.0", "4.5", "4.5-C01"))
        self.assertEqual(self.concepts[q.concept_id]["name"], "HTTPS")
        old = self.concepts["4.1-C01"]
        self.assertEqual(old["name"], "HTTPS")
        self.assertEqual(old["replaced_by"], q.concept_id)
        self.assertTrue(old["legacy_reference"])

    def test_known_ambiguities_are_not_silently_certified(self):
        for oid, name in [("2.4", "Published/documented"), ("3.3", "Confidential"), ("4.6", "Somewhere you are"), ("5.4", "Right to be forgotten")]:
            concept = next(c for c in self.objectives[oid]["concepts"] if c["name"] == name)
            self.assertTrue(concept["uncertainties"], name)

    def test_reviewed_topic_inventory_does_not_silently_shrink(self):
        # Reviewed leaf/topic inventory sizes; grouped comparisons remain one entry.
        # These numbers guard crosswalk drift, not external exam completeness.
        counts = {
            # Batch 3 added one topic per new heading concept (37 in total).
            "1.1": 10, "1.2": 43, "1.3": 18, "1.4": 40,
            "2.1": 19, "2.2": 30, "2.3": 23, "2.4": 40, "2.5": 20,
            "3.1": 32, "3.2": 30, "3.3": 25, "3.4": 27,
            "4.1": 33, "4.2": 10, "4.3": 33, "4.4": 20, "4.5": 31,
            "4.6": 36, "4.7": 21, "4.8": 20, "4.9": 11,
            "5.1": 33, "5.2": 38, "5.3": 18, "5.4": 21, "5.5": 18, "5.6": 19,
        }
        for oid, count in counts.items():
            with self.subTest(objective=oid):
                self.assertEqual(len(self.coverage["objectives"][oid]["topics"]), count)

    def test_removing_coverage_in_each_objective_is_detected(self):
        for oid in EXPECTED_OBJECTIVES:
            with self.subTest(objective=oid):
                broken = deepcopy(self.data)
                objective = next(o for d in broken["domains"] for o in d["objectives"] if o["id"] == oid)
                official = next(c for c in objective["concepts"] if c["provenance"]["alignment"] == "source_checked")
                objective["concepts"].remove(official)
                self.assertTrue(validate_objectives(broken, self.coverage))
