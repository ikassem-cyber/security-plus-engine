"""Objective 1.2 Part A: partial-scope module, questions and source-backed answer keys."""
from collections import Counter
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from security_plus_engine import coverage, curriculum
from security_plus_engine.history import create_attempt_record
from security_plus_engine.main import QUESTIONS, main as cli_main

ROOT = Path(__file__).resolve().parents[1]
BATCH_FILE = ROOT / "src/security_plus_engine/data/questions/domain_1_objective_1_2.json"
PART_A = [f"1.2-C{n:02d}" for n in range(1, 21)]
PART_B = [f"1.2-C{n:02d}" for n in range(21, 37)]
BATCH_IDS = [f"Q{n:04d}" for n in range(54, 96)]
CUE_WORDS = ("BEST", "MOST", "FIRST", "PRIMARILY", "PREVENT", "MAIN")


class TestPartialModule(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.2")

    def test_validates_and_declares_partial_scope(self):
        self.assertEqual(curriculum.validate_module(self.module, self.blueprint, QUESTIONS), [])
        self.assertEqual(self.module["scope"]["status"], "partial")
        self.assertEqual([s["concept_id"] for s in self.module["concepts"]], PART_A)
        planned = [c for b in self.module["scope"]["planned_batches"] for c in b["concept_ids"]]
        self.assertEqual(planned, PART_B)

    def test_rendered_lesson_states_partial_scope_and_missing_topics(self):
        text = curriculum.render_lesson(self.module).replace("\n", " ")
        self.assertIn("Scope: PARTIAL", text)
        for name in ("Bollards", "Honeytoken", "Ultrasonic sensors"):
            self.assertIn(name, text)
        self.assertIn("PARTIAL MODULE", text)

    def test_coverage_marks_only_part_a_items_taught(self):
        rows = {r["item_id"]: r for r in coverage.item_status(coverage.load_matrix(), QUESTIONS)}
        taught = sorted(i for i, r in rows.items() if r["objective_id"] == "1.2" and r["taught"])
        self.assertEqual(taught, [f"1.2-T{n:02d}" for n in range(1, 19)])
        self.assertFalse(rows["1.2-T20"]["taught"])  # Bollards
        self.assertFalse(rows["1.2-T19"]["taught"])  # Physical security heading

    def test_unsourced_terms_are_flagged(self):
        basis = {s["concept_id"]: s["definition_basis"] for s in self.module["concepts"]}
        self.assertEqual(sorted(c for c, b in basis.items() if b == "official_term_only"),
                         ["1.2-C07", "1.2-C09", "1.2-C12", "1.2-C13", "1.2-C14"])

    def test_component_definitions_agree_with_source_semantic_fixture(self):
        """SP 800-207 roles, also pinned for the concept map in source_semantic_requirements.json."""
        sections = {s["concept_id"]: s for s in self.module["concepts"]}
        self.assertIn("ultimate decision to grant, deny or revoke", sections["1.2-C18"]["definition"])
        self.assertIn("establishing or shutting down the communication path", sections["1.2-C19"]["definition"])
        self.assertIn("enables, monitors and eventually terminates", sections["1.2-C20"]["definition"])
        fixture = json.loads((ROOT / "tests/fixtures/source_semantic_requirements.json").read_text())
        roles = {r["concept_id"]: r["semantic_facts"]["primary_role"] for r in fixture["requirements"]
                 if r["concept_id"] in ("1.2-C18", "1.2-C19", "1.2-C20")}
        self.assertEqual(roles, {"1.2-C18": "decide_access", "1.2-C19": "establish_terminate_path",
                                 "1.2-C20": "enforce_access"})


class TestPartialScopeValidation(unittest.TestCase):
    def setUp(self):
        self.blueprint = curriculum.load_blueprint()
        self.module = curriculum.load_module("1.2")

    def assertRejected(self, mutate, fragment):
        broken = deepcopy(self.module)
        mutate(broken)
        errors = curriculum.validate_module(broken, self.blueprint, QUESTIONS)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_deferred_concept_must_be_listed(self):
        def mutate(m):
            batch = m["scope"]["planned_batches"][0]
            batch["concept_ids"].pop()
            batch.pop("concept_names")
        self.assertRejected(mutate, "concepts without lesson sections: ['1.2-C36']")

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
        fake = SimpleNamespace(question_id="Q9000", objective_id="1.2", concept_id="1.2-C21")
        errors = curriculum.validate_module(deepcopy(self.module) | {"check_questions": self.module["check_questions"] + ["Q9000"]},
                                            self.blueprint, list(QUESTIONS) + [fake])
        self.assertTrue(any("does not teach yet" in e for e in errors), errors)

    def test_exercise_option_must_be_taught(self):
        def mutate(m):
            m["exercises"][0]["axes"][0]["options"].append("1.2-C21")
        self.assertRejected(mutate, "concepts this module teaches")

    def test_planned_batches_need_concept_lists(self):
        def mutate(m):
            m["scope"]["planned_batches"].append({"name": "Part C"})
        self.assertRejected(mutate, "planned_batches with names and concept_ids")

    def test_single_axis_classification_allowed_two_axis_type_still_strict(self):
        def mutate(m):
            m["exercises"][0]["type"] = "two_axis_classification"
        self.assertRejected(mutate, "needs 2 axes")


class TestPartAQuestions(unittest.TestCase):
    def setUp(self):
        self.records = json.loads(BATCH_FILE.read_text(encoding="utf-8"))
        self.bank = {q.question_id: q for q in QUESTIONS}
        self.module = curriculum.load_module("1.2")

    def test_ids_and_coverage(self):
        self.assertEqual([r["question_id"] for r in self.records], BATCH_IDS)
        counts = Counter(r["concept_id"] for r in self.records)
        self.assertEqual(set(counts), set(PART_A))
        self.assertTrue(all(n >= 2 for n in counts.values()))
        self.assertEqual(sorted(self.module["check_questions"]), sorted(["Q0002"] + BATCH_IDS))

    def test_difficulty_mix(self):
        mix = Counter(r["difficulty"] for r in self.records)
        for level in ("foundational", "medium", "hard"):
            self.assertGreaterEqual(mix[level], 5, mix)

    def test_correct_option_is_not_a_length_giveaway(self):
        """Review finding: correct options were usually the longest. Keep it near chance (25%)."""
        longest = [r["question_id"] for r in self.records
                   if len(r["options"][r["correct_answer"] - 1]) == max(map(len, r["options"]))]
        self.assertLessEqual(len(longest), 0.3 * len(self.records), longest)
        for record in self.records:
            options = record["options"]
            correct = options[record["correct_answer"] - 1]
            others = [len(o) for o in options if o is not correct]
            if sum(map(len, options)) / 4 > 30:
                self.assertLessEqual(len(correct), 1.15 * max(others), record["question_id"])

    def test_rationales_use_one_style(self):
        for record in self.records:
            for reason in record["option_explanations"]:
                self.assertFalse(reason.startswith(("Correct.", "Incorrect.")), record["question_id"])

    def test_answer_balance_and_option_quality(self):
        positions = Counter(r["correct_answer"] for r in self.records)
        self.assertLessEqual(max(positions.values()), 0.4 * len(self.records))
        self.assertEqual(set(positions), {1, 2, 3, 4})
        self.assertEqual(len({r["prompt"] for r in self.records}), len(self.records))
        for record in self.records:
            self.assertEqual(len(set(record["options"])), 4, record["question_id"])

    def test_rationales_cues_and_review_metadata(self):
        for record in self.records:
            with self.subTest(record["question_id"]):
                question = self.bank[record["question_id"]]
                self.assertEqual(len(question.option_explanations), 4)
                if any(cue in question.prompt for cue in CUE_WORDS):
                    self.assertTrue(question.selection_explanation)
                self.assertEqual(question.content_review["status"], self.module["module_status"])
                self.assertIs(question.content_review["independently_verified"], False)

    def test_source_backed_answer_keys(self):
        """Keys tied to SP 800-207 Section 3, SP 800-162 (ABAC), SP 800-53r5 (MAC) and the HMAC property."""
        def answer(qid):
            q = self.bank[qid]
            return q.options[q.correct_answer - 1]
        self.assertTrue(answer("Q0088").startswith("Policy engine"))
        self.assertTrue(answer("Q0089").startswith("Evaluating the request"))  # PE's part of a combined PE/PA
        self.assertTrue(answer("Q0090").startswith("Policy administrator"))
        self.assertTrue(answer("Q0091").startswith("Issuing a session-specific token"))  # PA, not PE
        self.assertTrue(answer("Q0092").startswith("Policy enforcement point"))
        self.assertIn("policy enforcement point", answer("Q0093"))
        self.assertTrue(answer("Q0094").startswith("Attribute-based"))
        self.assertTrue(answer("Q0069").startswith("Mandatory access control"))
        self.assertIn("same key", answer("Q0061"))
        self.assertEqual(answer("Q0075")[:24], "The policy administrator")

    def test_implicit_trust_zone_attempts_carry_revision_2(self):
        """C15 changed meaning in Phase 2; new attempts must be stamped so they count for the new meaning."""
        for qid in ("Q0082", "Q0083"):
            record = create_attempt_record(self.bank[qid], answer=1, correct=True, confidence="sure")
            self.assertEqual(record["concept_revision"], 2)


class TestExerciseCli(unittest.TestCase):
    def test_all_three_exercises_run(self):
        module = curriculum.load_module("1.2")
        replies = []
        for exercise in module["exercises"]:
            for item in exercise["items"]:
                replies.append(str(exercise["axes"][0]["options"].index(item["accepted"][0][0]) + 1))
        args = SimpleNamespace(adaptive=False, limit=None, objective=None, lessons=False, lesson=None,
                               exercise="1.2", coverage=None)
        with patch("builtins.input", side_effect=replies), patch("sys.stdout", new_callable=StringIO) as out, \
                patch("security_plus_engine.main.save_history") as save:
            self.assertEqual(cli_main(args), 0)
        save.assert_not_called()
        text = out.getvalue()
        self.assertEqual(text.count("=== Exercise:"), 3)
        for exercise in module["exercises"]:
            self.assertIn(f"Fully correct items: {len(exercise['items'])}/{len(exercise['items'])}", text)


if __name__ == "__main__":
    unittest.main()
