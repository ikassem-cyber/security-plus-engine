"""Table-driven guards for complete objective modules built from 2026-11-06 onward (4.9 and later).

Each SPEC row pins the module's concept set, question ID ranges and primary-sourced concepts, so silent loss or
remapping fails loudly. Structural and statistical guards only; they cannot prove accuracy. Review status means
independent AI-agent review, never human/SME verification.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from io import StringIO
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import coverage, curriculum, workflow, web_service
from security_plus_engine.main import QUESTIONS, main as cli_main

QDIR = Path(__file__).resolve().parents[1] / "src/security_plus_engine/data/questions"
CUES = re.compile(r"\b(BEST|MOST|FIRST|MAIN|MAINLY|PRIMARILY|LEAST|NEXT|EASIEST|BOTH)\b")
BANK = {q.question_id: q for q in QUESTIONS}


def ids(first, last):
    return [f"Q{n:04d}" for n in range(first, last + 1)]


_C1_DIR = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "c1"
C1_UPGRADED = {c for p in sorted(_C1_DIR.glob("applied*.json"))
               for c in json.loads(p.read_text(encoding="utf-8"))["applied"]["upgraded"]}

_C1_WITHHELD = {c for p in sorted(_C1_DIR.glob("applied*.json"))
                for c in json.loads(p.read_text(encoding="utf-8"))["applied"].get("withheld", {})} - C1_UPGRADED
# (a withheld upgrade may be applied by a later, documented re-check batch: R6 re-verified 3 RFC-based definitions in
#  applied-b7.json; the set equality below still requires every upgrade to come from a 'verified' check)
assert C1_UPGRADED == {d["concept_id"] for p in sorted(_C1_DIR.glob("verification*.json"))
                       for d in json.loads(p.read_text(encoding="utf-8"))["definitions"]
                       if d["verdict"] == "verified"} - _C1_WITHHELD, \
    "only definitions an independent source check marked 'verified' may be upgraded to primary_source"

SPEC = {
    "3.4": {"concepts": 27, "items": 30, "assessment": ids(2136, 2189), "checks": ids(2190, 2216),
            "primary": set()},
    "3.3": {"concepts": 25, "items": 30, "assessment": ids(2061, 2110), "checks": ids(2111, 2135),
            "primary": set()},
    "3.2": {"concepts": 30, "items": 34, "assessment": ids(1971, 2030), "checks": ids(2031, 2060),
            "primary": set()},
    "3.1": {"concepts": 32, "items": 35, "assessment": ids(1875, 1938), "checks": ids(1939, 1970),
            "primary": set()},
    "5.6": {"concepts": 19, "items": 22, "assessment": ids(1818, 1855), "checks": ids(1856, 1874),
            "primary": set()},
    "5.5": {"concepts": 18, "items": 21, "assessment": ids(1764, 1799), "checks": ids(1800, 1817),
            "primary": set()},
    "5.4": {"concepts": 21, "items": 24, "assessment": ids(1701, 1742), "checks": ids(1743, 1763),
            "primary": set()},
    "5.3": {"concepts": 18, "items": 20, "assessment": ids(1647, 1682), "checks": ids(1683, 1700),
            "primary": set()},
    "5.2": {"concepts": 38, "items": 38, "assessment": ids(1533, 1608), "checks": ids(1609, 1646),
            "primary": set()},
    "5.1": {"concepts": 33, "items": 36, "assessment": ids(1434, 1499), "checks": ids(1500, 1532),
            "primary": set()},
    "2.5": {"concepts": 20, "items": 20, "assessment": ids(1374, 1413), "checks": ids(1414, 1433),
            "primary": {"2.5-C08"}},
    "2.4": {"concepts": 40, "items": 47, "assessment": ids(1254, 1333), "checks": ids(1334, 1373),
            "primary": {"2.4-C02", "2.4-C03", "2.4-C04", "2.4-C06", "2.4-C08", "2.4-C09", "2.4-C13", "2.4-C18", "2.4-C28", "2.4-C31"}},
    "2.3": {"concepts": 23, "items": 29, "assessment": ids(1185, 1230), "checks": ids(1231, 1253),
            "primary": {"2.3-C02", "2.3-C09", "2.3-C10", "2.3-C11", "2.3-C20", "2.3-C21"}},
    "2.2": {"concepts": 30, "items": 32, "assessment": ids(1095, 1154), "checks": ids(1155, 1184),
            "primary": {"2.2-C19", "2.2-C26", "2.2-C29", "2.2-C30"}},
    # 2.1 reuses the 30 original questions Q0004-Q0033 (domain_2.json) as extra assessment items.
    "2.1": {"concepts": 19, "items": 22, "assessment": ids(1038, 1075), "checks": ids(1076, 1094), "extra": ids(4, 33),
            "primary": {"2.1-C04", "2.1-C10"}},
    "4.6": {"concepts": 36, "items": 41, "assessment": ids(930, 1001), "checks": ids(1002, 1037),
            "primary": {"4.6-C03", "4.6-C04", "4.6-C05", "4.6-C08", "4.6-C09", "4.6-C11", "4.6-C12", "4.6-C13", "4.6-C15",
                        "4.6-C17", "4.6-C18", "4.6-C25", "4.6-C26", "4.6-C28", "4.6-C35"}},
    # 4.1-C01 (HTTPS) is retired (replaced_by 4.5-C01) and intentionally untaught.
    "4.1": {"concepts": 33, "items": 41, "assessment": ids(831, 896), "checks": ids(897, 929),
            "primary": {"4.1-C34", "4.1-C11", "4.1-C14", "4.1-C17", "4.1-C19", "4.1-C23", "4.1-C32"}},
    # 4.5 also reuses the pre-existing original question Q0001 (HTTPS, domain_4.json) as an assessment item ("extra").
    "4.5": {"concepts": 32, "items": 33, "assessment": ids(735, 798), "checks": ids(799, 830), "extra": ["Q0001"],
            "primary": {"4.5-C29", "4.5-C03", "4.5-C05", "4.5-C07", "4.5-C09", "4.5-C01", "4.5-C20", "4.5-C21", "4.5-C22",
                        "4.5-C25"}},
    "4.3": {"concepts": 33, "items": 38, "assessment": ids(636, 701), "checks": ids(702, 734),
            "primary": {"4.3-C09", "4.3-C11", "4.3-C14", "4.3-C15", "4.3-C17", "4.3-C18", "4.3-C23", "4.3-C24", "4.3-C27"}},
    "4.7": {"concepts": 21, "items": 24, "assessment": ids(573, 614), "checks": ids(615, 635),
            "primary": {"4.7-C09", "4.7-C11"}},
    "4.2": {"concepts": 10, "items": 12, "assessment": ids(541, 562), "checks": ids(563, 572),
            "primary": {"4.2-C02", "4.2-C04", "4.2-C06", "4.2-C07"}},
    "4.4": {"concepts": 20, "items": 23, "assessment": ids(479, 520), "checks": ids(521, 540),
            "primary": {"4.4-C08", "4.4-C12", "4.4-C15", "4.4-C16", "4.4-C17", "4.4-C19", "4.4-C20"}},
    "4.9": {"concepts": 11, "items": 13, "assessment": ids(444, 467), "checks": ids(468, 478),
            "primary": {"4.9-C01", "4.9-C05", "4.9-C07", "4.9-C08"}},
}


def records(oid, suffix=""):
    dom, tag = oid.split(".")[0], oid.replace(".", "_")
    return json.loads((QDIR / f"domain_{dom}_objective_{tag}{suffix}.json").read_text(encoding="utf-8"))


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None, coverage=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class CompleteModuleTests(unittest.TestCase):
    blueprint = curriculum.load_blueprint()

    def test_modules_validate_and_cover_every_concept_and_item(self):
        rows = coverage.item_status(coverage.load_matrix(), QUESTIONS)
        for oid, spec in SPEC.items():
            with self.subTest(objective=oid):
                module = curriculum.load_module(oid)
                self.assertEqual(curriculum.validate_module(module, self.blueprint, QUESTIONS), [])
                self.assertEqual(module["scope"], {"status": "complete"})
                self.assertFalse(module["independently_verified"])
                concepts = sorted(c["concept_id"] for c in module["concepts"])
                self.assertEqual(concepts, sorted(c for c in self.blueprint[oid]["concepts"] if c not in self.blueprint[oid].get("retired", {})))
                self.assertEqual(len(concepts), spec["concepts"])
                items = [r for r in rows if r["objective_id"] == oid]
                self.assertEqual(len(items), spec["items"])
                self.assertTrue(all(r["taught"] and r["assessed"] for r in items), oid)

    def test_definition_basis_is_honest(self):
        for oid, spec in SPEC.items():
            with self.subTest(objective=oid):
                module = curriculum.load_module(oid)
                basis = {c["concept_id"]: c["definition_basis"] for c in module["concepts"]}
                upgraded = {c for c in C1_UPGRADED if c.startswith(oid + "-")}  # documented C1 source upgrades
                self.assertEqual({c for c, b in basis.items() if b == "primary_source"}, spec["primary"] | upgraded)
                caveats = " ".join(module["caveats"]).lower()
                for concept in module["concepts"]:
                    if concept["definition_basis"] == "official_term_only":
                        self.assertIn(concept["name"].lower(), caveats)
                self.assertEqual(Counter(s["authority"] for s in module["sources"])["official_objective"], 1)
                for source in module["sources"]:
                    self.assertTrue(source["url"].startswith(("https://csrc.nist.gov/", "https://pages.nist.gov/800-63", "https://assets.ctfassets.net/",
                                                              "https://www.rfc-editor.org/", "https://www.cisecurity.org/", "https://www.first.org/",
                                                              # Phase 3 C1 primary publishers (fetched sources, docs/phase3/c1)
                                                              "https://nvlpubs.nist.gov/", "https://www.wi-fi.org/", "https://attack.mitre.org/",
                                                              "https://standards.ieee.org/", "https://eur-lex.europa.eu/", "https://www.cisa.gov/",
                                                              "https://www.iana.org/", "https://learn.microsoft.com/",
                                                              "https://www.archives.gov/", "https://www.law.cornell.edu/",
                                                              "https://cheatsheetseries.owasp.org/", "https://owasp.org/", "https://cwe.mitre.org/", "https://docs.aws.amazon.com/", "https://docs.oasis-open.org/", "https://www.wipo.int/", "https://www.cisco.com/", "https://support.apple.com/",)), source["id"])
                    if source["url"].startswith("https://www.cisecurity.org/"):
                        self.assertEqual(source["authority"], "supplemental_reference")

    def test_question_lists_and_sections(self):
        for oid, spec in SPEC.items():
            with self.subTest(objective=oid):
                module = curriculum.load_module(oid)
                self.assertEqual(module["check_questions"], spec.get("extra", []) + spec["assessment"])
                self.assertEqual([q for s in module["sections"] for q in s["knowledge_checks"]], spec["checks"])
                self.assertEqual(sorted(BANK[q].concept_id for q in spec["checks"]), sorted(c for c in self.blueprint[oid]["concepts"] if c not in self.blueprint[oid].get("retired", {})))


class QuestionQualityTests(unittest.TestCase):
    def test_ids_mapping_purpose_and_counts(self):
        for oid, spec in SPEC.items():
            assessment, checks = records(oid), records(oid, "_checks")
            with self.subTest(objective=oid):
                self.assertEqual([r["question_id"] for r in assessment], spec["assessment"])
                self.assertEqual([r["question_id"] for r in checks], spec["checks"])
                for r in assessment + checks:
                    self.assertEqual((r["domain"], r["objective_id"]), (oid.split(".")[0] + ".0", oid))
                self.assertTrue(all(r["purpose"] == "assessment" and r["question_type"] == "scenario" for r in assessment))
                self.assertTrue(all(r["purpose"] == "knowledge_check" for r in checks))
                counts = Counter(r["concept_id"] for r in assessment)
                self.assertEqual(len(counts), spec["concepts"])
                self.assertTrue(2 <= min(counts.values()) and max(counts.values()) <= 3)

    def test_every_option_explained_and_cues_reasoned(self):
        for oid in SPEC:
            for r in records(oid) + records(oid, "_checks"):
                with self.subTest(question=r["question_id"]):
                    self.assertEqual(len(set(r["options"])), 4)
                    self.assertEqual(len(r["option_explanations"]), 4)
                    if CUES.search(r["prompt"]):
                        self.assertTrue(r.get("selection_explanation", "").strip())
                    self.assertEqual(r["source"], "Original Security+ SY0-701 practice question")
                    self.assertFalse(r["content_review"]["independently_verified"])

    def test_answer_positions_and_lengths_are_not_give_aways(self):
        for oid in SPEC:
            for batch in (records(oid), records(oid, "_checks")):
                with self.subTest(objective=oid, batch=batch[0]["question_id"]):
                    self.assertLessEqual(max(Counter(r["correct_answer"] for r in batch).values()) / len(batch), 0.4)
                    key = lambda r: len(r["options"][r["correct_answer"] - 1])
                    ranks = Counter(sorted(map(len, r["options"]), reverse=True).index(key(r)) for r in batch)
                    self.assertLessEqual(max(ranks.values()) / len(batch), 0.5)
                    self.assertLessEqual(sum(key(r) >= max(map(len, r["options"])) for r in batch) / len(batch), 0.3)
                    self.assertLessEqual(sum(key(r) <= min(map(len, r["options"])) for r in batch) / len(batch), 0.35)


class IntegrationTests(unittest.TestCase):
    def test_cli_lesson_exercises_study_and_web(self):
        for oid, spec in SPEC.items():
            with self.subTest(objective=oid):
                module = curriculum.load_module(oid)
                with patch("sys.stdout", new_callable=StringIO) as out:
                    self.assertEqual(cli_main(args(lesson=oid)), 0)
                for concept in module["concepts"]:
                    self.assertIn(concept["name"], out.getvalue())
                replies = [str(e["axes"][0]["options"].index(i["accepted"][0][0]) + 1) for e in module["exercises"] for i in e["items"]]
                with patch("builtins.input", side_effect=replies), patch("security_plus_engine.main.save_quiz_attempt") as save, \
                        patch("security_plus_engine.history.save_history") as save2, patch("sys.stdout", new_callable=StringIO) as out:
                    self.assertEqual(cli_main(args(exercise=oid)), 0)
                save.assert_not_called()
                save2.assert_not_called()
                self.assertEqual(out.getvalue().count("Correct"), len(replies))
                session = workflow.StudySession(module, BANK)
                self.assertEqual(session.current()["section_id"], module["sections"][0]["id"])
                checks = [q for _, qs in web_service.knowledge_checks(web_service.load_lesson(oid)) for q in qs]
                self.assertEqual([q.question_id for q in checks], spec["checks"])
                row = next(o for o in web_service.dashboard([])["objectives"] if o["objective_id"] == oid)
                self.assertEqual((row["has_lesson"], row["concepts_with_questions"]), (True, spec["concepts"]))


if __name__ == "__main__":
    unittest.main()
