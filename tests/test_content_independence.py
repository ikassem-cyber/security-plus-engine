"""Lesson examples must not give away their own concept's check questions.

Review finding (2026-11-05): many lesson examples and exercise items repeated the
scenario of a check question for the same concept, so answering the question measured
recall of the lesson rather than understanding. Concept evidence requires two distinct
questions, so near-copies undermine it. This is a word-overlap heuristic, not a
judgment of question quality.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import re
import unittest

from security_plus_engine import curriculum
from security_plus_engine.main import QUESTIONS

STOP = set("a an the and or of to in on for with by is are be as at from that this it its their they which what who "
           "when only one two each any all not no can may must after before into than then so if do does".split())
MAX_OVERLAP = 0.55


def words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def overlap(first, second):
    a, b = words(first), words(second)
    return len(a & b) / max(1, min(len(a), len(b)))


def near_copies(module, questions):
    bank = {q.question_id: q for q in questions}
    checks = [bank[qid] for qid in module["check_questions"] if qid in bank]
    texts = [(s["concept_id"], e) for s in module["concepts"] for e in s["examples"]]
    texts += [(cid, item["prompt"]) for exercise in module["exercises"] for item in exercise["items"]
              for accepted in item["accepted"] for cid in accepted]
    found = []
    for concept_id, text in texts:
        for question in checks:
            if question.concept_id != concept_id:
                continue
            key = question.prompt + " " + question.options[question.correct_answer - 1]
            score = overlap(text, key)
            if score >= MAX_OVERLAP:
                found.append((question.question_id, round(score, 2), text))
    return found


class TestLessonExamplesAreIndependent(unittest.TestCase):
    def test_no_example_or_exercise_copies_its_concepts_check_question(self):
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            with self.subTest(module=entry["objective_id"]):
                self.assertEqual(near_copies(module, QUESTIONS), [])

    def test_worked_examples_do_not_reuse_assessment_scenarios(self):
        for entry in curriculum.load_index()["modules"]:
            module = curriculum.load_module(entry["objective_id"])
            bank = {q.question_id: q for q in QUESTIONS}
            for example in module["worked_examples"]:
                for qid in module["check_questions"]:
                    with self.subTest(module=entry["objective_id"], question=qid):
                        self.assertLess(overlap(example["scenario"], bank[qid].prompt), 0.6)

    def test_boxed_diagrams_have_aligned_borders(self):
        for entry in curriculum.load_index()["modules"]:
            for diagram in curriculum.load_module(entry["objective_id"])["diagrams"]:
                lines = [line for line in diagram["text"].splitlines() if line.strip()]
                if all(line[0] in "+|" for line in lines):
                    with self.subTest(diagram=diagram["title"]):
                        self.assertEqual(len({len(line) for line in lines}), 1)

    def test_detector_catches_a_copied_example(self):
        module = curriculum.load_module("1.1")
        q = next(q for q in QUESTIONS if q.question_id == "Q0039")
        module["concepts"][2]["examples"].append(q.prompt)
        self.assertTrue(any(qid == "Q0039" for qid, _, _ in near_copies(module, QUESTIONS)))


if __name__ == "__main__":
    unittest.main()
