"""Objective 1.2 (complete): module, sections, questions and source-backed answer keys.

Partial-scope validation is tested on a synthetic partial copy of the module (Part A only),
because the real module is now complete.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import coverage, curriculum
from security_plus_engine.history import create_attempt_record
from security_plus_engine.main import QUESTIONS, main as cli_main

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src/security_plus_engine/data/questions"
PART_A = [f"1.2-C{n:02d}" for n in range(1, 21)]
PART_B = [f"1.2-C{n:02d}" for n in range(21, 39)]  # includes the C37/C38 heading concepts
PART_A_IDS = [f"Q{n:04d}" for n in range(54, 96)]
PART_B_IDS = [f"Q{n:04d}" for n in range(96, 132)]
CHECK_IDS = [f"Q{n:04d}" for n in range(143, 184)]
CUE_WORDS = ("BEST", "MOST", "FIRST", "PRIMARILY", "PREVENT", "MAIN")


def records(name):
    return json.loads((QDIR / name).read_text(encoding="utf-8"))


def partial_fixture(module):
    """The module as it was before Part B: Part A taught, Part B planned."""
    m = deepcopy(module)
    m["concepts"] = [c for c in m["concepts"] if c["concept_id"] in PART_A]
    m["sections"] = [s for s in m["sections"] if set(s["concept_ids"]) <= set(PART_A)]
    m["check_questions"] = ["Q0002"] + PART_A_IDS
    m["exercises"] = [e for e in m["exercises"] if e["id"] in ("1.2-EX01", "1.2-EX02", "1.2-EX03")]
    blueprint = curriculum.load_blueprint()["1.2"]["concepts"]
    m["scope"] = {"status": "partial", "planned_batches": [
        {"name": "Part B", "concept_ids": list(PART_B), "concept_names": [blueprint[c] for c in PART_B]}]}
    return m


class TestCompleteModule(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.2")

    def test_validates_and_teaches_every_concept(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertEqual(self.module["scope"], {"status": "complete"})
        self.assertEqual({s["concept_id"] for s in self.module["concepts"]}, set(self.blueprint["1.2"]["concepts"]))
        self.assertEqual(len(self.module["concepts"]), 38)

    def test_every_official_item_is_taught_and_assessed(self):
        rows = [r for r in coverage.item_status(coverage.load_matrix(), QUESTIONS) if r["objective_id"] == "1.2"]
        self.assertEqual(len(rows), 36)
        self.assertTrue(all(r["mapped"] and r["taught"] and r["assessed"] for r in rows),
                        [r["item_id"] for r in rows if not (r["taught"] and r["assessed"])])
        self.assertTrue(all(r["knowledge_check_count"] >= 1 for r in rows))

    def test_heading_concepts_are_taught(self):
        names = {c["concept_id"]: c["name"] for c in self.module["concepts"]}
        self.assertEqual(names["1.2-C37"], "Physical security")
        self.assertEqual(names["1.2-C38"], "Deception and disruption technology")

    def test_unsourced_terms_are_flagged_and_named_in_caveats(self):
        basis = {s["concept_id"]: s["definition_basis"] for s in self.module["concepts"]}
        unsourced = sorted(c for c, b in basis.items() if b == "official_term_only")
        self.assertIn("1.2-C34", unsourced)
        self.assertNotIn("1.2-C33", unsourced)  # honeypot cites the NIST glossary (CNSSI 4009)
        c1 = Path(__file__).resolve().parents[1] / "docs" / "phase3" / "c1"
        upgraded = {c for p in sorted(c1.glob("applied*.json"))  # documented C1 source upgrades
                    for c in json.loads(p.read_text(encoding="utf-8"))["applied"]["upgraded"] if c.startswith("1.2-")}
        self.assertEqual(len(unsourced), 22 - len(upgraded))

    def test_component_definitions_agree_with_source_semantic_fixture(self):
        sections = {s["concept_id"]: s for s in self.module["concepts"]}
        self.assertIn("ultimate decision to grant, deny or revoke", sections["1.2-C18"]["definition"])
        self.assertIn("establishing or shutting down the communication path", sections["1.2-C19"]["definition"])
        self.assertIn("enables, monitors and eventually terminates", sections["1.2-C20"]["definition"])
        fixture = json.loads((ROOT / "tests/fixtures/source_semantic_requirements.json").read_text())
        roles = {r["concept_id"]: r["semantic_facts"]["primary_role"] for r in fixture["requirements"]
                 if r["concept_id"] in ("1.2-C18", "1.2-C19", "1.2-C20")}
        self.assertEqual(roles, {"1.2-C18": "decide_access", "1.2-C19": "establish_terminate_path",
                                 "1.2-C20": "enforce_access"})

    def test_sections_follow_learning_order_and_use_checks_only(self):
        sections = self.module["sections"]
        self.assertEqual(len(sections), 12)
        self.assertEqual([q for s in sections for q in s["knowledge_checks"]], CHECK_IDS)
        bank = {q.question_id: q for q in QUESTIONS}
        for qid in CHECK_IDS:
            self.assertEqual(bank[qid].purpose, "knowledge_check")
        for qid in self.module["check_questions"]:
            self.assertEqual(bank[qid].purpose, "assessment")


class TestPartialScopeValidation(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = partial_fixture(curriculum.load_module("1.2"))

    def assertRejected(self, mutate, fragment):
        broken = deepcopy(self.module)
        mutate(broken)
        errors = curriculum.validate_module(broken, self.blueprint, QUESTIONS)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_partial_fixture_is_valid(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertIn("Scope: PARTIAL", curriculum.render_lesson(self.module))

    def test_deferred_concept_must_be_listed(self):
        def mutate(m):
            batch = m["scope"]["planned_batches"][0]
            batch["concept_ids"].pop()
            batch.pop("concept_names")
        self.assertRejected(mutate, "concepts without lesson sections: ['1.2-C38']")

    def test_taught_and_planned_cannot_overlap(self):
        def mutate(m):
            m["scope"]["planned_batches"][0]["concept_ids"].append("1.2-C01")
            m["scope"]["planned_batches"][0].pop("concept_names")
        self.assertRejected(mutate, "both taught and planned")

    def test_complete_scope_cannot_hide_missing_concepts(self):
        self.assertRejected(lambda m: m.update(scope={"status": "complete"}), "concepts without lesson sections")

    def test_complete_scope_rejects_planned_batches(self):
        self.assertRejected(lambda m: m["scope"].update(status="complete"), "cannot list planned_batches")

    def test_scope_required(self):
        self.assertRejected(lambda m: m.pop("scope"), "scope.status must be one of")

    def test_planned_names_must_match_blueprint(self):
        self.assertRejected(lambda m: m["scope"]["planned_batches"][0]["concept_names"].reverse(), "must match blueprint names")

    def test_check_question_for_untaught_concept(self):
        self.assertRejected(lambda m: m["check_questions"].append("Q0096"), "does not teach yet")

    def test_exercise_option_must_be_taught(self):
        self.assertRejected(lambda m: m["exercises"][0]["axes"][0]["options"].append("1.2-C21"), "concepts this module teaches")

    def test_single_axis_classification_allowed_two_axis_type_still_strict(self):
        self.assertRejected(lambda m: m["exercises"][0].update(type="two_axis_classification"), "needs 2 axes")

    def test_planned_batches_need_concept_lists(self):
        self.assertRejected(lambda m: m["scope"]["planned_batches"].append({"name": "Part C"}),
                            "planned_batches with names and concept_ids")


class TestSectionValidation(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.2")

    def assertRejected(self, mutate, fragment):
        broken = deepcopy(self.module)
        mutate(broken)
        errors = curriculum.validate_module(broken, self.blueprint, QUESTIONS)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_sections_required(self):
        self.assertRejected(lambda m: m.pop("sections"), "sections must be a nonempty list")

    def test_concept_in_two_sections(self):
        self.assertRejected(lambda m: m["sections"][1]["concept_ids"].append("1.2-C01"), "more than one section")

    def test_concept_missing_from_sections(self):
        def mutate(m):
            m["sections"][0]["concept_ids"].remove("1.2-C03")
            m["sections"][0]["knowledge_checks"].remove("Q0145")
        self.assertRejected(mutate, "sections must cover exactly the taught concepts")

    def test_check_count_limits(self):
        self.assertRejected(lambda m: m["sections"][1]["knowledge_checks"].pop(), "needs 2-5 knowledge checks")
        self.assertRejected(lambda m: m["sections"][7]["knowledge_checks"].append("Q0143"), "needs 2-5 knowledge checks")

    def test_each_concept_gets_an_immediate_check(self):
        def mutate(m):
            m["sections"][0]["knowledge_checks"] = ["Q0143", "Q0144"]  # Availability left unchecked
        self.assertRejected(mutate, "without an immediate knowledge check")

    def test_assessment_question_cannot_be_a_knowledge_check(self):
        self.assertRejected(lambda m: m["sections"][0]["knowledge_checks"].append("Q0054"), "is not a knowledge_check question")

    def test_knowledge_check_cannot_be_an_assessment(self):
        self.assertRejected(lambda m: m["check_questions"].append("Q0143"), "is a knowledge check")

    def test_check_outside_section(self):
        self.assertRejected(lambda m: m["sections"][0]["knowledge_checks"].append("Q0146"), "outside this section")

    def test_knowledge_check_reused_in_two_sections(self):
        def mutate(m):
            m["sections"][1]["concept_ids"].append("1.2-C01")
            m["sections"][0]["concept_ids"].remove("1.2-C01")
            m["sections"][1]["knowledge_checks"].append("Q0143")
        self.assertRejected(mutate, "used in more than one section")


class TestQuestionBatches(unittest.TestCase):
    def setUp(self):
        self.bank = {q.question_id: q for q in QUESTIONS}
        self.part_a = records("domain_1_objective_1_2.json")
        self.part_b = records("domain_1_objective_1_2_part_b.json")
        self.checks = records("domain_1_objective_1_2_checks.json")

    def test_ids_and_coverage(self):
        self.assertEqual([r["question_id"] for r in self.part_a], PART_A_IDS)
        self.assertEqual([r["question_id"] for r in self.part_b], PART_B_IDS)
        self.assertEqual([r["question_id"] for r in self.checks], CHECK_IDS)
        counts = Counter(r["concept_id"] for r in self.part_a + self.part_b)
        self.assertEqual(set(counts), set(PART_A + PART_B))
        self.assertTrue(all(n >= 2 for n in counts.values()))
        module = curriculum.load_module("1.2")
        self.assertEqual(sorted(module["check_questions"]), sorted(["Q0002"] + PART_A_IDS + PART_B_IDS))

    def test_purposes(self):
        self.assertTrue(all(r.get("purpose", "assessment") == "assessment" for r in self.part_a + self.part_b))
        self.assertTrue(all(r["purpose"] == "knowledge_check" for r in self.checks))

    def test_difficulty_mix_of_assessments(self):
        for batch in (self.part_a, self.part_b):
            mix = Counter(r["difficulty"] for r in batch)
            self.assertGreaterEqual(mix["medium"], 5, mix)
            # A minimum count of "hard" labels was dropped on 2026-11-07: an independent review found most
            # hard labels were not genuinely hard (docs/qa-audit-2026-11-07.md); labels follow that judgment.

    def test_answer_balance_and_option_quality(self):
        for batch in (self.part_a, self.part_b, self.checks):
            positions = Counter(r["correct_answer"] for r in batch)
            self.assertLessEqual(max(positions.values()), 0.4 * len(batch))
            self.assertEqual(len({r["prompt"] for r in batch}), len(batch))
            for record in batch:
                self.assertEqual(len(set(record["options"])), 4, record["question_id"])

    def test_correct_option_is_not_a_length_giveaway(self):
        for name, batch, share in (("A", self.part_a, 0.3), ("B", self.part_b, 0.3), ("checks", self.checks, 0.4)):
            longest = [r["question_id"] for r in batch
                       if len(r["options"][r["correct_answer"] - 1]) == max(map(len, r["options"]))]
            self.assertLessEqual(len(longest), share * len(batch), (name, longest))
            for record in batch:
                options = record["options"]
                correct = options[record["correct_answer"] - 1]
                others = [len(o) for o in options if o is not correct]
                if sum(map(len, options)) / 4 > 30:
                    self.assertLessEqual(len(correct), 1.15 * max(others), record["question_id"])

    def test_rationales_cues_and_review_metadata(self):
        for record in self.part_a + self.part_b + self.checks:
            with self.subTest(record["question_id"]):
                question = self.bank[record["question_id"]]
                self.assertEqual(len(question.option_explanations), 4)
                self.assertFalse(any(r.startswith(("Correct.", "Incorrect.")) for r in question.option_explanations))
                cue = any(c in question.prompt for c in CUE_WORDS) or (
                    question.purpose == "assessment"
                    and re.search(r"\b(best|most|first|primarily|main|mainly)\b", question.prompt, re.I))
                if cue:
                    self.assertTrue(question.selection_explanation, question.question_id)
                self.assertIs(question.content_review["independently_verified"], False)

    def test_source_backed_answer_keys(self):
        def answer(qid):
            q = self.bank[qid]
            return q.options[q.correct_answer - 1]
        self.assertTrue(answer("Q0088").startswith("Policy engine"))
        self.assertTrue(answer("Q0089").startswith("Evaluating the request"))
        self.assertTrue(answer("Q0090").startswith("Policy administrator"))
        self.assertTrue(answer("Q0091").startswith("Issuing a session-specific token"))
        self.assertTrue(answer("Q0092").startswith("Policy enforcement point"))
        self.assertTrue(answer("Q0094").startswith("Attribute-based"))
        self.assertTrue(answer("Q0069").startswith("Mandatory access control"))
        self.assertIn("same key", answer("Q0061"))
        self.assertTrue(answer("Q0124").startswith("A decoy system"))  # CNSSI 4009 honeypot definition

    def test_part_b_keys_match_sensor_and_decoy_definitions(self):
        def answer(qid):
            q = self.bank[qid]
            return q.options[q.correct_answer - 1]
        self.assertEqual(answer("Q0115"), "Active infrared beam sensor")
        self.assertEqual(answer("Q0116"), "Pressure sensor")
        self.assertEqual(answer("Q0119"), "Microwave sensor")
        self.assertEqual(answer("Q0120"), "Ultrasonic sensor")
        self.assertEqual(answer("Q0128"), "A honeyfile")
        self.assertEqual(answer("Q0130"), "A honeytoken")
        self.assertTrue(answer("Q0101").startswith("An access control vestibule"))

    def test_implicit_trust_zone_attempts_carry_revision_2(self):
        for qid in ("Q0082", "Q0083"):
            record = create_attempt_record(self.bank[qid], answer=1, correct=True, confidence="sure")
            self.assertEqual(record["concept_revision"], 2)


class TestExerciseCli(unittest.TestCase):
    def test_all_exercises_run(self):
        module = curriculum.load_module("1.2")
        replies = [str(e["axes"][0]["options"].index(i["accepted"][0][0]) + 1) for e in module["exercises"] for i in e["items"]]
        args = SimpleNamespace(adaptive=False, limit=None, objective=None, lessons=False, lesson=None,
                               exercise="1.2", coverage=None, study=None)
        with patch("builtins.input", side_effect=replies), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.main.save_quiz_attempt") as save:
            self.assertEqual(cli_main(args), 0)
        save.assert_not_called()
        text = out.getvalue()
        self.assertEqual(text.count("=== Exercise:"), len(module["exercises"]))
        for exercise in module["exercises"]:
            self.assertIn(f"Fully correct items: {len(exercise['items'])}/{len(exercise['items'])}", text)


if __name__ == "__main__":
    unittest.main()
