"""Objective 1.3 (change management): module, coverage, question quality guards and integration.

Structural and statistical guards only. They cannot prove technical accuracy; the module's
review record states what review happened (AI agent review, not human/SME verification).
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

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src/security_plus_engine/data/questions"
CONCEPTS = [f"1.3-C{n:02d}" for n in range(1, 19)]
ASSESSMENT_IDS = [f"Q{n:04d}" for n in range(184, 224)]
CHECK_IDS = [f"Q{n:04d}" for n in range(224, 242)]
PRIMARY = {"1.3-C01", "1.3-C03", "1.3-C04", "1.3-C09"}
CUES = re.compile(r"\b(BEST|MOST|FIRST|MAIN|PRIMARILY|LEAST|NEXT)\b")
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
        self.module = curriculum.load_module("1.3")

    def test_validates_complete_and_teaches_every_concept_once(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertEqual(self.module["scope"], {"status": "complete"})
        self.assertEqual([c["concept_id"] for c in self.module["concepts"]], CONCEPTS)
        self.assertEqual(set(CONCEPTS), set(self.blueprint["1.3"]["concepts"]))
        self.assertFalse(self.module["independently_verified"])

    def test_every_official_item_is_taught_assessed_and_checked(self):
        rows = [r for r in coverage.item_status(coverage.load_matrix(), QUESTIONS) if r["objective_id"] == "1.3"]
        self.assertEqual(len(rows), 21)
        incomplete = [r["item_id"] for r in rows if not (r["mapped"] and r["taught"] and r["assessed"])]
        self.assertEqual(incomplete, [])
        self.assertTrue(all(r["knowledge_check_count"] >= 1 for r in rows))

    def test_definition_basis_is_honest_and_unsourced_terms_are_caveated(self):
        basis = {c["concept_id"]: c["definition_basis"] for c in self.module["concepts"]}
        c1 = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "c1"
        upgraded = {c for p in sorted(c1.glob("applied*.json"))  # documented C1 source upgrades
                    for c in json.loads(p.read_text(encoding="utf-8"))["applied"]["upgraded"] if c.startswith("1.3-")}
        self.assertEqual({c for c, b in basis.items() if b == "primary_source"}, PRIMARY | upgraded)
        caveats = " ".join(self.module["caveats"]).lower()
        for concept in self.module["concepts"]:
            if concept["definition_basis"] == "official_term_only":
                self.assertIn(concept["name"].lower(), caveats)
        self.assertIn("404", caveats, "failed source fetches are recorded, not hidden")

    def test_sources_are_official_or_fetched_primary_references(self):
        authorities = Counter(s["authority"] for s in self.module["sources"])
        self.assertEqual(authorities["official_objective"], 1)
        self.assertNotIn("supplemental_reference", authorities)
        for source in self.module["sources"]:
            self.assertTrue(source["url"].startswith(("https://csrc.nist.gov/", "https://assets.ctfassets.net/")), source["id"])

    def test_supplemental_material_is_labelled(self):
        titles = [c["title"] for c in self.module["comparisons"]]
        self.assertIn("Normal, emergency and pre-approved (standard) changes (supplemental)", titles)
        self.assertTrue(any("supplemental" in c.lower() for c in self.module["caveats"]))

    def test_sections_use_knowledge_checks_in_order_one_per_concept(self):
        sections = self.module["sections"]
        self.assertEqual(len(sections), 7)
        self.assertEqual([q for s in sections for q in s["knowledge_checks"]], CHECK_IDS)
        self.assertEqual(sorted(BANK[q].concept_id for q in CHECK_IDS), CONCEPTS)
        self.assertEqual(self.module["check_questions"], ASSESSMENT_IDS)

    def test_decision_rules_cover_exam_cue_words(self):
        rules = next(c for c in self.module["comparisons"] if c["title"].startswith("Decision rules"))
        text = " ".join(rules["points"])
        for cue in ("BEST", "FIRST", "MOST"):
            self.assertIn(cue, text)


class QuestionQualityTests(unittest.TestCase):
    def setUp(self):
        self.assessment = records("domain_1_objective_1_3.json")
        self.checks = records("domain_1_objective_1_3_checks.json")

    def test_ids_purposes_and_mapping(self):
        self.assertEqual([r["question_id"] for r in self.assessment], ASSESSMENT_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], CHECK_IDS)
        for record in self.assessment + self.checks:
            self.assertEqual((record["domain"], record["objective_id"]), ("1.0", "1.3"))
            self.assertIn(record["concept_id"], CONCEPTS)
        self.assertTrue(all(r["purpose"] == "assessment" for r in self.assessment))
        self.assertTrue(all(r["purpose"] == "knowledge_check" for r in self.checks))

    def test_at_least_two_assessment_questions_per_concept(self):
        counts = Counter(r["concept_id"] for r in self.assessment)
        self.assertEqual(set(counts), set(CONCEPTS))
        self.assertGreaterEqual(min(counts.values()), 2)
        self.assertLessEqual(max(counts.values()), 3, "no concept dominates the bank")

    def test_every_option_explained_and_cues_have_selection_reasoning(self):
        for r in self.assessment + self.checks:
            with self.subTest(question=r["question_id"]):
                self.assertEqual(len(r["options"]), 4)
                self.assertEqual(len(set(r["options"])), 4)
                self.assertEqual(len(r["option_explanations"]), 4)
                self.assertTrue(all(e.strip() for e in r["option_explanations"]))
                self.assertIn(r["correct_answer"], (1, 2, 3, 4))
                if CUES.search(r["prompt"]):
                    self.assertTrue(r.get("selection_explanation", "").strip())
                self.assertEqual(r["source"], "Original Security+ SY0-701 practice question")
                self.assertFalse(r["content_review"]["independently_verified"])

    def test_answer_positions_are_balanced(self):
        for batch in (self.assessment, self.checks):
            counts = Counter(r["correct_answer"] for r in batch)
            self.assertLessEqual(max(counts.values()) / len(batch), 0.4)

    def test_correct_option_length_is_not_a_give_away(self):
        for batch in (self.assessment, self.checks):
            longest = sum(len(r["options"][r["correct_answer"] - 1]) >= max(map(len, r["options"])) for r in batch)
            shortest = sum(len(r["options"][r["correct_answer"] - 1]) <= min(map(len, r["options"])) for r in batch)
            self.assertLessEqual(longest / len(batch), 0.25)
            self.assertLessEqual(shortest / len(batch), 0.35)

    def test_assessment_is_scenario_based(self):
        scenario = sum(r["question_type"] == "scenario" for r in self.assessment)
        self.assertGreaterEqual(scenario / len(self.assessment), 0.9)
        # The former minimum of 15 "hard" labels was removed on 2026-11-07: independent review relabelled
        # items whose reasoning was not genuinely hard (docs/qa-audit-2026-11-07.md).

    def test_no_duplicate_prompts(self):
        prompts = [r["prompt"] for r in self.assessment + self.checks]
        self.assertEqual(len(prompts), len(set(prompts)))


class IntegrationTests(unittest.TestCase):
    def test_cli_lesson_renders_every_section(self):
        with patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(lesson="1.3")), 0)
        text = out.getvalue()
        for concept in curriculum.load_module("1.3")["concepts"]:
            self.assertIn(concept["name"], text)
        self.assertIn("The change lifecycle", text)

    def test_cli_exercises_run_and_save_nothing(self):
        module = curriculum.load_module("1.3")
        replies = []
        for exercise in module["exercises"]:
            for item in exercise["items"]:
                replies.append(str(exercise["axes"][0]["options"].index(item["accepted"][0][0]) + 1))
        with patch("builtins.input", side_effect=replies), patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("security_plus_engine.history.save_history") as save2, \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(exercise="1.3")), 0)
        save.assert_not_called()
        save2.assert_not_called()
        self.assertEqual(out.getvalue().count("Correct"), len(replies))

    def test_guided_study_starts_with_first_section(self):
        module = curriculum.load_module("1.3")
        session = workflow.StudySession(module, BANK)
        step = session.current()
        self.assertEqual((step["phase"], step["section_id"]), ("learn", "1.3-S01"))
        self.assertEqual([d["title"] for d in step["diagrams"]], ["The change lifecycle"])

    def test_quiz_objective_filter_and_web_service_see_the_new_content(self):
        with patch("security_plus_engine.main.load_history", return_value=[]), \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("builtins.input", side_effect=["1", "sure"]), patch("sys.stdout", new_callable=StringIO):
            self.assertEqual(cli_main(args(objective="1.3", limit=1)), 0)
        self.assertEqual(save.call_args.args[0][0]["question_id"], "Q0184")
        self.assertEqual(len([q for _, qs in web_service.knowledge_checks(web_service.load_lesson("1.3")) for q in qs]), 18)
        # Codex CX-2 (intended): the queue applies the mastery spacing hold, so only the first unseen item of each
        # concept and dimension is queued; the order of what remains is unchanged.
        from security_plus_engine import main as engine_main, mastery
        held = set(mastery.filter_spacing_holds([engine_main.QUESTIONS_BY_ID[i] if hasattr(engine_main, "QUESTIONS_BY_ID")
                                                 else next(q for q in engine_main.QUESTIONS if q.question_id == i)
                                                 for i in ASSESSMENT_IDS], engine_main.QUESTIONS, [])[1])
        queue = web_service.adaptive_queue([], "1.3")
        kept = [i for i in ASSESSMENT_IDS if i not in held]
        extra = queue[len(kept):]
        self.assertEqual(queue[:len(kept)], kept)
        # Later reviewed banks (acronym supplement Q2217+, hard bank Q2351+) extend the pool; nothing else may.
        self.assertTrue(all(int(q[1:]) >= 2217 for q in extra), extra)
        row = next(o for o in web_service.dashboard([])["objectives"] if o["objective_id"] == "1.3")
        self.assertEqual((row["has_lesson"], row["questions"], row["status"]), (True, 47 + __import__("tests.test_curriculum", fromlist=["x"]).installed_count("1.3"), "not_started"))  # 40 module + 7 reviewed hard-bank items

    def test_wrong_answer_remediation_points_to_the_1_3_lesson(self):
        q = BANK["Q0210"]
        wrong = next(n for n in range(1, 5) if n != q.correct_answer)
        self.assertEqual(web_service.feedback(q, wrong)["remediation"]["concept_id"], "1.3-C12")


if __name__ == "__main__":
    unittest.main()
