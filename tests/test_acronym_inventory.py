"""Compare inventory rows to a separate official-source transcription, not counts alone."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import unittest
from security_plus_engine.acronym_validation import validate_acronyms

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/security_plus_engine/data"


class TestAcronymInventory(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads((DATA / "sy0_701_acronyms.json").read_text())
        self.transcription_path = ROOT / "docs/sources/sy0-701-v5-acronyms.tsv"
        with self.transcription_path.open() as file:
            self.rows = list(csv.DictReader(file, delimiter="\t"))
        objectives = json.loads((DATA / "sy0_701_objectives.json").read_text())
        self.valid = {c["concept_id"] for d in objectives["domains"] for o in d["objectives"] for c in o["concepts"]}

    def test_all_official_rows_expansions_and_pages_are_accounted_for(self):
        self.assertEqual(validate_acronyms(self.inventory, self.valid, self.rows), [])
        self.assertEqual(Counter(int(r["pdf_page"]) for r in self.rows), {17: 69, 18: 92, 19: 87, 20: 79})
        self.assertEqual(hashlib.sha256(self.transcription_path.read_bytes()).hexdigest(), self.inventory["source_transcription"]["sha256"])

    def test_missing_or_silently_normalized_source_rows_are_rejected(self):
        broken = deepcopy(self.inventory)
        broken["entries"].pop(7)
        self.assertTrue(any("every source" in e for e in validate_acronyms(broken, self.valid, self.rows)))
        broken = deepcopy(self.inventory)
        next(r for r in broken["entries"] if r["term"] == "MTTR")["expansion"] = "Mean Time to Repair"
        self.assertTrue(any("differs from source" in e for e in validate_acronyms(broken, self.valid, self.rows)))

    def test_overloaded_acronyms_are_not_collapsed(self):
        for term, count in {"MAC": 3, "PAM": 2, "RA": 2, "RBAC": 2, "SAN": 2}.items():
            entries = [r for r in self.inventory["entries"] if r["term"] == term]
            self.assertEqual(len(entries), count)
            self.assertEqual(len({r["expansion"] for r in entries}), count)
            self.assertTrue(all(r["disposition"] == "ambiguous" for r in entries))
        self.assertTrue(any(r["term"] == "SoC" for r in self.inventory["entries"]))
        self.assertTrue(any(r["term"] == "SOC" for r in self.inventory["entries"]))

    def test_review_examples_have_defensible_scoped_links(self):
        expected = {
            "ASLR": "2.3-C02", "DEP": "2.3-C02", "CSRF": "2.4-C25",
            "HOTP": "4.6-C19", "TOTP": "4.6-C19", "S/MIME": "1.4-C25",
            "BGP": "4.1-C08", "OSPF": "4.1-C08", "OID": "1.4-C37",
            "STIX": "4.3-C07", "TAXII": "4.3-C07", "SOAR": "4.7-C09",
        }
        for term, cid in expected.items():
            with self.subTest(term=term):
                entry = next(r for r in self.inventory["entries"] if r["term"] == term)
                self.assertIn(cid, entry["concept_ids"])
                self.assertEqual(entry["disposition"], "supplemental")

    def test_unknown_links_and_unjustified_mapped_status_fail(self):
        broken = deepcopy(self.inventory)
        broken["entries"][0]["concept_ids"] = ["1.2-C999"]
        self.assertTrue(any("existing concepts" in e for e in validate_acronyms(broken, self.valid, self.rows)))
        broken["entries"][0]["concept_ids"] = []
        self.assertTrue(any("defensible concept" in e for e in validate_acronyms(broken, self.valid, self.rows)))

    def test_uncertain_terms_can_remain_unassigned(self):
        entry = next(r for r in self.inventory["entries"] if r["term"] == "UAV")
        self.assertEqual(entry["disposition"], "unresolved")
        self.assertEqual(entry["concept_ids"], [])
        self.assertTrue(entry["rationale"])
