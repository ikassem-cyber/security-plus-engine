"""Objective 4.8 (incident response activities): complete module, coverage, question guards, integration.

Structural and statistical guards only; they cannot prove accuracy. The module's review record states what
review happened (AI agent review, not human/SME verification).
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
CONCEPTS = [f"4.8-C{n:02d}" for n in range(1, 21)]
ASSESS_IDS = [f"Q{n:04d}" for n in range(380, 424)]
CHECK_IDS = [f"Q{n:04d}" for n in range(424, 444)]
PRIMARY = {"4.8-C19", "4.8-C11", "4.8-C09", "4.8-C20", "4.8-C15", "4.8-C14"}
CUES = re.compile(r"\b(BEST|MOST|FIRST|MAIN|MAINLY|PRIMARILY|LEAST|NEXT|EASIEST|BOTH)\b")
BANK = {q.question_id: q for q in QUESTIONS}


def records(name):
    return json.loads((QDIR / name).read_text(encoding="utf-8"))


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None, coverage=None)
    values.update(overrides)
    return SimpleNamespace(**values)


class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("4.8")

    def test_validates_as_a_complete_module(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertEqual(self.module["scope"], {"status": "complete"})
        self.assertEqual(sorted(c["concept_id"] for c in self.module["concepts"]), sorted(CONCEPTS))
        self.assertEqual(set(CONCEPTS), set(self.blueprint["4.8"]["concepts"]))
        self.assertFalse(self.module["independently_verified"])

    def test_every_official_item_taught_and_assessed(self):
        rows = [r for r in coverage.item_status(coverage.load_matrix(), QUESTIONS) if r["objective_id"] == "4.8"]
        self.assertEqual(len(rows), 21)
        for row in rows:
            with self.subTest(item=row["item_id"]):
                self.assertTrue(row["taught"] and row["assessed"])

    def test_definition_basis_is_honest(self):
        basis = {c["concept_id"]: c["definition_basis"] for c in self.module["concepts"]}
        c1 = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "c1"
        upgraded = {c for p in sorted(c1.glob("applied*.json"))  # documented C1 source upgrades
                    for c in json.loads(p.read_text(encoding="utf-8"))["applied"]["upgraded"] if c.startswith("4.8-")}
        self.assertEqual({c for c, b in basis.items() if b == "primary_source"}, PRIMARY | upgraded)
        caveats = " ".join(self.module["caveats"]).lower()
        for concept in self.module["concepts"]:
            if concept["definition_basis"] == "official_term_only":
                self.assertIn(concept["name"].lower(), caveats)
        self.assertIn("800-61 rev. 2", caveats, "the withdrawn NIST lifecycle is disclosed")
        self.assertIn("rfc 3227", caveats, "the unfetched order-of-volatility source is disclosed")

    def test_sources_are_official_or_fetched_primary_references(self):
        self.assertEqual(Counter(s["authority"] for s in self.module["sources"])["official_objective"], 1)
        for source in self.module["sources"]:
            allowed = ("https://csrc.nist.gov/", "https://assets.ctfassets.net/")
            if re.match(r"c1(b\d+)?-", source["id"]):  # any Phase 3 C1 batch  # Phase 3 C1 fetched primary publishers
                allowed += ("https://nvlpubs.nist.gov/", "https://www.archives.gov/", "https://www.law.cornell.edu/",
                            "https://www.rfc-editor.org/", "https://learn.microsoft.com/", "https://attack.mitre.org/",
                            "https://cwe.mitre.org/", "https://owasp.org/", "https://eur-lex.europa.eu/")
            self.assertTrue(source["url"].startswith(allowed), source["id"])

    def test_sections_and_question_lists(self):
        self.assertEqual([q for s in self.module["sections"] for q in s["knowledge_checks"]], CHECK_IDS)
        self.assertEqual(sorted(BANK[q].concept_id for q in CHECK_IDS), sorted(CONCEPTS))
        self.assertEqual(self.module["check_questions"], ASSESS_IDS)

    def test_phase_order_is_taught_exactly(self):
        process = next(c for c in self.module["concepts"] if c["concept_id"] == "4.8-C19")
        self.assertIn("preparation, detection, analysis, containment, eradication, recovery and lessons learned", process["definition"])
        order = next(d for d in self.module["diagrams"] if d["title"] == "Order of volatility")["text"]
        self.assertLess(order.index("registers"), order.index("memory"))
        self.assertLess(order.index("memory"), order.index("Disk"))
        self.assertLess(order.index("Disk"), order.index("Archival"))


class QuestionQualityTests(unittest.TestCase):
    def setUp(self):
        self.assessment = records("domain_4_objective_4_8.json")
        self.checks = records("domain_4_objective_4_8_checks.json")

    def test_ids_mapping_and_purpose(self):
        self.assertEqual([r["question_id"] for r in self.assessment], ASSESS_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], CHECK_IDS)
        for r in self.assessment + self.checks:
            self.assertEqual((r["domain"], r["objective_id"]), ("4.0", "4.8"))
            self.assertIn(r["concept_id"], CONCEPTS)
        self.assertTrue(all(r["purpose"] == "assessment" for r in self.assessment))
        self.assertTrue(all(r["purpose"] == "knowledge_check" for r in self.checks))

    def test_two_or_three_assessment_questions_per_concept(self):
        counts = Counter(r["concept_id"] for r in self.assessment)
        self.assertEqual(set(counts), set(CONCEPTS))
        self.assertGreaterEqual(min(counts.values()), 2)
        self.assertLessEqual(max(counts.values()), 3)

    def test_every_option_explained_and_cues_reasoned(self):
        for r in self.assessment + self.checks:
            with self.subTest(question=r["question_id"]):
                self.assertEqual(len(set(r["options"])), 4)
                self.assertEqual(len(r["option_explanations"]), 4)
                if CUES.search(r["prompt"]):
                    self.assertTrue(r.get("selection_explanation", "").strip())
                self.assertEqual(r["source"], "Original Security+ SY0-701 practice question")
                self.assertFalse(r["content_review"]["independently_verified"])

    def test_answer_positions_and_lengths_are_not_give_aways(self):
        for batch in (self.assessment, self.checks):
            self.assertLessEqual(max(Counter(r["correct_answer"] for r in batch).values()) / len(batch), 0.4)
            key = lambda r: len(r["options"][r["correct_answer"] - 1])
            ranks = Counter(sorted(map(len, r["options"]), reverse=True).index(key(r)) for r in batch)
            self.assertLessEqual(max(ranks.values()) / len(batch), 0.4, "no single key-length rank may dominate")
            self.assertLessEqual(sum(key(r) >= max(map(len, r["options"])) for r in batch) / len(batch), 0.3)
            self.assertLessEqual(sum(key(r) <= min(map(len, r["options"])) for r in batch) / len(batch), 0.35)

    def test_assessment_is_scenario_based(self):
        self.assertTrue(all(r["question_type"] == "scenario" for r in self.assessment))

    def test_key_decision_rules(self):
        bank = {r["question_id"]: r for r in self.assessment}
        key = lambda qid: bank[qid]["options"][bank[qid]["correct_answer"] - 1].lower()
        self.assertIn("isolate", key("Q0393"), "a confirmed spreading infection is contained first")
        self.assertIn("legal hold", key("Q0410"))
        self.assertIn("ram", key("Q0415"), "memory-only malware: acquire RAM before shutdown")
        self.assertTrue(key("Q0409").startswith("cache and registers, then ram"), "order of volatility")
        self.assertIn("credentials", key("Q0397"))


class IntegrationTests(unittest.TestCase):
    def test_cli_lesson_renders_every_concept(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="4.8")), 0)
        text = out.getvalue()
        self.assertNotIn("Scope: PARTIAL", text)
        for concept in curriculum.load_module("4.8")["concepts"]:
            self.assertIn(concept["name"], text)

    def test_cli_exercises_run_and_save_nothing(self):
        module = curriculum.load_module("4.8")
        replies = [str(e["axes"][0]["options"].index(i["accepted"][0][0]) + 1) for e in module["exercises"] for i in e["items"]]
        with patch("builtins.input", side_effect=replies), patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("security_plus_engine.history.save_history") as save2, patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(exercise="4.8")), 0)
        save.assert_not_called()
        save2.assert_not_called()
        self.assertEqual(out.getvalue().count("Correct"), len(replies))

    def test_guided_study_and_web_service_see_the_module(self):
        session = workflow.StudySession(curriculum.load_module("4.8"), BANK)
        self.assertEqual(session.current()["section_id"], "4.8-S01")
        checks = [q for _, qs in web_service.knowledge_checks(web_service.load_lesson("4.8")) for q in qs]
        self.assertEqual([q.question_id for q in checks], CHECK_IDS)
        row = next(o for o in web_service.dashboard([])["objectives"] if o["objective_id"] == "4.8")
        self.assertEqual((row["has_lesson"], row["concepts"], row["concepts_with_questions"]), (True, 20, 20))


if __name__ == "__main__":
    unittest.main()
