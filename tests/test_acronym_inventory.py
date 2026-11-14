"""Compare inventory rows to a separate official-source transcription, not counts alone."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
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

    def test_individually_reviewed_deferred_rows_have_scoped_links(self):
        expected = {
            "BPDU": ["4.1-C07"], "CSU": ["3.2-C04"], "DSL": ["3.2-C04"], "ESN": ["4.1-C21"],
            "IDF": ["3.2-C04"], "MDF": ["3.2-C04"], "IEEE": ["3.2-C16", "4.1-C22"],
            "ISP": ["3.2-C04", "2.3-C16"], "MPLS": ["3.2-C04"], "P2P": ["3.1-C06"],
            "POTS": ["3.2-C04"], "PPP": ["4.1-C27"], "RACE": ["1.4-C23"],
            "RAD": ["5.1-C08"], "SDLM": ["5.1-C08"], "VLSM": ["3.1-C19"],
        }
        for term, ids in expected.items():
            with self.subTest(term=term):
                entry = next(r for r in self.inventory["entries"] if r["term"] == term)
                self.assertEqual(entry["disposition"], "supplemental")
                self.assertEqual(entry["concept_ids"], ids)
                self.assertIs(entry["independently_verified"], False)
                self.assertIn("not an objective crosswalk supplied by CompTIA", entry["rationale"])
        # Consistency with pre-existing precedents for the same study context.
        by_term = {r["term"]: r for r in self.inventory["entries"]}
        self.assertEqual(by_term["PPP"]["concept_ids"], by_term["CHAP"]["concept_ids"])
        self.assertEqual(by_term["RACE"]["concept_ids"], by_term["RIPEMD"]["concept_ids"])
        self.assertEqual(by_term["ESN"]["concept_ids"], by_term["SIM"]["concept_ids"])

    def test_semantic_review_remaps_link_the_intended_sense(self):
        # docs/completion/final-run/review-acronym-semantics.json (AI review, not SME verification).
        by_id = {r["entry_id"]: r for r in self.inventory["entries"]}
        self.assertIn("3.2-C30", by_id["ACR-141"]["concept_ids"])  # MAC address: port security
        self.assertNotIn("3.2-C16", by_id["ACR-141"]["concept_ids"])
        self.assertNotIn("4.1-C27", by_id["ACR-189"]["concept_ids"])  # wireless EAP is not Linux PAM
        self.assertNotIn("3.4-C11", by_id["ACR-239"]["concept_ids"])
        self.assertTrue(any("docs/sources/sy0-701-v5-acronyms.tsv" in n for n in by_id["ACR-162"]["notes"]))
        notes = json.loads((DATA / "acronym_notes.json").read_text())["notes"]
        an23 = next(n for n in notes if n["note_id"] == "AN-23")
        self.assertNotIn("4.6-C36", an23["concept_ids"])  # 4.6-C36 is privileged access management

    def test_link_caveats_prevent_known_misconceptions(self):
        by_term = {r["term"]: r for r in self.inventory["entries"]}
        self.assertTrue(any("not by themselves encrypt" in n for n in by_term["MPLS"]["notes"]))
        self.assertNotIn("4.5-C01", by_term["SHTTP"]["concept_ids"])
        self.assertIn("distinct from HTTPS", by_term["SHTTP"]["rationale"])
        for term in ("BPDU", "ESN"):
            self.assertTrue(any("fetch failed" in n for n in by_term[term]["notes"]), term)

    def test_remaining_unresolved_rows_state_a_specific_review_reason(self):
        unresolved = [r for r in self.inventory["entries"] if r["disposition"] == "unresolved"]
        self.assertEqual(
            sorted(r["term"] for r in unresolved),
            ["AI", "CIO", "CMS", "CSO", "CTO", "ERP", "ISSO", "ML", "MTU", "PBX", "SHTTP", "UAV"],
        )
        for entry in unresolved:
            with self.subTest(term=entry["term"]):
                self.assertEqual(entry["concept_ids"], [])
                self.assertNotIn("Retain for focused review rather than force", entry["rationale"])
                reviewed = entry["rationale"] + " ".join(entry["notes"])
                self.assertIn("Reviewed 2026-11-05", reviewed)

    def test_uncertain_terms_can_remain_unassigned(self):
        entry = next(r for r in self.inventory["entries"] if r["term"] == "UAV")
        self.assertEqual(entry["disposition"], "unresolved")
        self.assertEqual(entry["concept_ids"], [])
        self.assertTrue(entry["rationale"])
