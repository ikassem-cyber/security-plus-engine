"""Acronym conceptual-coverage gate: committed report is current; gate rules and sense handling are sound."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import importlib.util
import json
from pathlib import Path
import unittest

from security_plus_engine import acronym_coverage as ac

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("acronym_coverage_tool", ROOT / "tools" / "acronym_coverage.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = ac.build_report()
        cls.by_term = {}
        for e in cls.report["entries"]:
            cls.by_term.setdefault(e["term"], []).append(e)

    def test_committed_report_is_current(self):
        js, md = tool.outputs()
        self.assertEqual(tool.JSON_PATH.read_text(encoding="utf-8"), js, "run: python tools/acronym_coverage.py")
        self.assertEqual(tool.MD_PATH.read_text(encoding="utf-8"), md, "run: python tools/acronym_coverage.py")

    def test_every_official_row_is_profiled_once(self):
        competency = json.loads((ac.DATA / "sy0_701_acronym_competency.json").read_text(encoding="utf-8"))
        inventory = json.loads((ac.DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
        self.assertEqual([e["entry_id"] for e in competency["entries"]], [e["entry_id"] for e in inventory["entries"]])
        self.assertIs(competency["independently_verified"], False)
        for row in competency["entries"]:
            self.assertIn(row["competency"], competency["levels"])
            self.assertTrue(row["pbq_skill_family"] or row["pbq_exception"], row["entry_id"])
        self.assertEqual(self.report["summary"]["inventoried"], 327)

    def test_pbq_mappings_flow_through(self):
        self.assertIn("PBQ-0001", self.by_term["ACL"][0]["pbqs"])
        # data update (W-APPLY, B-13): PBQ-0006 was re-targeted to 2.3 (no RAID); PBQ-0051 maps RAID
        self.assertIn("PBQ-0051", self.by_term["RAID"][0]["pbqs"])
        self.assertGreater(self.report["summary"]["pbq_assessed"], 0)

    def test_overloaded_abbreviations_need_sense_confirmation(self):
        # AV (antivirus) must not be credited by "SLE = AV x EF" (asset value) text.
        av = self.by_term["AV"][0]
        self.assertTrue(av["sense_confirmation_required"])
        risk_hits = [q for q in av["applied_assessments"] + av["recall_assessments"] if q.startswith("Q15")]
        self.assertEqual(risk_hits, [], "risk-formula questions are not antivirus evidence")
        self.assertEqual(len(self.by_term["MAC"]), 3)
        self.assertTrue(all(e["sense_confirmation_required"] for e in self.by_term["MAC"]))

    def test_mention_is_not_mastery(self):
        # Gate semantics are unit-tested in GateTests; here: every row reported as meeting an apply-level
        # gate really has teaching plus application evidence.
        for e in self.report["entries"]:
            if e["status"] == "meets" and e["competency"] == "apply":
                self.assertTrue(e["taught_in"] and (e["applied_assessments"] or e["pbqs"]), e["term"])


    def test_explicit_reviewed_targets_confirm_overloaded_senses(self):
        # MTU and OID are collision-prone abbreviations; batch questions that explicitly target them count.
        for term, qid in (("MTU", "Q2298"), ("OID", "Q2343")):
            entry = self.by_term[term][0]
            self.assertTrue(entry["sense_confirmation_required"])
            self.assertIn(qid, entry["applied_assessments"] + entry["recall_assessments"], term)

    def test_overloaded_rows_only_count_evidence_for_their_own_sense(self):
        # Regression (final-run semantics review): ALIASES["SAN"] = ["subject alternative name"] was keyed
        # by term, so certificate SAN content was credited to ACR-239 Storage Area Network.
        by_id = {e["entry_id"]: e for e in self.report["entries"]}
        storage, certificate = by_id["ACR-239"], by_id["ACR-240"]
        evidence = lambda e: set(e["lesson_mentions"] + e["taught_in"] + e["applied_assessments"]  # noqa: E731
                                 + e["recall_assessments"] + e["mention_only_assessments"] + e["knowledge_checks"])
        wrong_sense = {"1.4-C35", "1.4-C36", "1.4-C43", "Q0356", "Q0338", "Q0354"}
        self.assertEqual(evidence(storage) & wrong_sense, set())
        self.assertLessEqual({"1.4-C36", "Q0356"}, evidence(certificate))
        if not storage["taught_in"]:
            self.assertNotEqual(storage["status"], "meets")
        inventory = json.loads((ac.DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
        terms = [e["term"] for e in inventory["entries"]]
        shared = {t for t in terms if terms.count(t) > 1}
        self.assertEqual(shared & set(ac.ALIASES), set(), "sense-specific aliases belong in ENTRY_ALIASES")
        self.assertLessEqual(set(ac.ENTRY_ALIASES), {e["entry_id"] for e in inventory["entries"]})

    def test_reviewed_other_sense_evidence_is_excluded(self):
        by_id = {e["entry_id"]: e for e in self.report["entries"]}
        content = ac.load_static_content()
        known = {c["concept_id"] for m in content["modules"] for c in m["concepts"]}
        known |= {q["question_id"] for q in content["questions"]}
        for entry_id, excluded in ac.EVIDENCE_EXCLUSIONS.items():
            e = by_id[entry_id]
            found = set(e["lesson_mentions"] + e["taught_in"] + e["applied_assessments"] + e["recall_assessments"]
                        + e["mention_only_assessments"] + e["knowledge_checks"])
            for item, reason in excluded.items():
                with self.subTest(entry=entry_id, item=item):
                    self.assertIn(item, known, "stale exclusion")
                    self.assertTrue(reason)
                    self.assertNotIn(item, found)


class GateTests(unittest.TestCase):
    def test_gate_rules(self):
        self.assertEqual(ac.gate("apply", set(), set(), [], [], []), "gap_not_in_lessons")
        self.assertEqual(ac.gate("recognize", {"x"}, set(), [], [], []), "meets")
        self.assertEqual(ac.gate("explain", {"x"}, set(), [], [], []), "gap_mentioned_not_taught")
        self.assertEqual(ac.gate("explain", {"x"}, {"c"}, [], [], ["Q1"]), "meets")
        self.assertEqual(ac.gate("apply", {"x"}, {"c"}, [], ["Q1"], ["Q2"]), "gap_recall_only")
        self.assertEqual(ac.gate("apply", {"x"}, {"c"}, [], [], []), "gap_not_assessed")
        self.assertEqual(ac.gate("apply", {"x"}, {"c"}, ["Q1"], [], []), "meets")

    def test_expansion_matching_tolerates_punctuation(self):
        entry = {"term": "TTP", "expansion": "Tactics, Techniques, and Procedures"}
        _, expansions = ac.entry_patterns(entry)
        self.assertTrue(any(p.search("tactics techniques and procedures") for p in expansions))
        abbreviations, _ = ac.entry_patterns({"term": "IP", "expansion": "Internet Protocol"})
        self.assertFalse(any(p.search("ZIP files") for p in abbreviations))
        self.assertTrue(any(p.search("the IP address") for p in abbreviations))


if __name__ == "__main__":
    unittest.main()
