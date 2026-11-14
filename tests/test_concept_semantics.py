"""Bounded source-derived assertions, independent of generated crosswalk/counts."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def semantic_errors(concepts, requirements):
    errors = []
    for requirement in requirements:
        cid = requirement["concept_id"]
        concept = concepts.get(cid, {})
        for field, expected in requirement.get("fields", {}).items():
            if concept.get(field) != expected:
                errors.append(f"{cid}: {field} disagrees with {requirement['source']}")
        for keyword in requirement.get("required_keywords", []):
            if keyword not in concept.get("keywords", []):
                errors.append(f"{cid}: missing source term {keyword}")
        for fact, expected in requirement.get("semantic_facts", {}).items():
            actual = concept.get("semantic_facts", {}).get(fact)
            if type(actual) is not type(expected) or actual != expected:
                errors.append(f"{cid}: {fact} disagrees with {requirement['source']}")
    return errors


class TestSourceSemantics(unittest.TestCase):
    def setUp(self):
        data = json.loads((ROOT / "src/security_plus_engine/data/sy0_701_objectives.json").read_text())
        self.concepts = {c["concept_id"]: c for d in data["domains"] for o in d["objectives"] for c in o["concepts"]}
        self.requirements = json.loads((ROOT / "tests/fixtures/source_semantic_requirements.json").read_text())["requirements"]

    def test_reviewed_source_requirements(self):
        self.assertEqual(semantic_errors(self.concepts, self.requirements), [])

    def test_swapped_roles_and_dangerous_claims_are_rejected(self):
        mutations = [
            ("1.2-C18", "primary_role", "enforce_access"),
            ("2.2-C09", "agentless_inherently_secure", True),
            ("2.4-C25", "csrf_requires_script_execution", True),
            ("2.4-C25", "https_alone_prevents_csrf", True),
            ("4.1-C29", "httponly_controls", "transport"),
            ("4.1-C29", "httponly_alone_prevents_csrf", True),
            ("4.3-C18", "artifact", "severity_score"),
            ("4.6-C09", "standalone_authentication_protocol", True),
            ("5.2-C30", "target", "recoverable_data_point"),
        ]
        for cid, fact, wrong in mutations:
            with self.subTest(concept=cid, fact=fact):
                broken = deepcopy(self.concepts)
                broken[cid]["semantic_facts"][fact] = wrong
                self.assertTrue(any(cid in e and fact in e for e in semantic_errors(broken, self.requirements)))

    def test_thin_topics_have_scoped_explanations_and_correct_keywords(self):
        for cid, keywords in {"2.2-C09": {"no dedicated endpoint agent"}, "2.4-C25": {"CSRF", "XSRF"}, "4.1-C29": {"Secure attribute", "HttpOnly", "SameSite"}}.items():
            c = self.concepts[cid]
            self.assertTrue(keywords.issubset(c["keywords"]))
            self.assertTrue(c["study_notes"]["official_scope"])
            self.assertTrue(c["study_notes"]["supplemental_explanation"])
            self.assertFalse(c["study_notes"]["independently_verified"])

    def test_mttr_source_discrepancy_is_preserved(self):
        c = self.concepts["5.2-C32"]
        self.assertEqual(c["source_discrepancy"]["objective_body"], {"pdf_page": 14, "expansion": "Mean time to repair"})
        self.assertEqual(c["source_discrepancy"]["acronym_appendix"], {"pdf_page": 19, "expansion": "Mean Time to Recover"})
        self.assertTrue(c["uncertainties"])

    def test_replacing_named_official_topic_with_unrelated_content_is_detected(self):
        self.concepts["2.3-C09"]["name"] = "Unrelated topic"
        self.concepts["2.3-C09"]["keywords"] = ["unrelated"]
        errors = semantic_errors(self.concepts, self.requirements)
        self.assertTrue(any("2.3-C09" in e and "name" in e for e in errors))
        self.assertTrue(any("SQLi" in e for e in errors))
