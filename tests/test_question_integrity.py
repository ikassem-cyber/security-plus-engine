"""Bank-wide answer-key integrity guards.

Added after an independent review found knowledge checks whose `correct_answer` pointed at a distractor
(a generator placed options twice). These checks are structural; they cannot prove factual accuracy.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import json
from pathlib import Path
import re
import unittest

MARK = re.compile(r"^Correct\b")  # "Correct." but not "Corrective controls..."
QDIR = Path(__file__).resolve().parents[1] / "src/security_plus_engine/data/questions"


def all_records():
    for path in sorted(QDIR.glob("domain_*.json")):
        for record in json.loads(path.read_text(encoding="utf-8")):
            yield path.name, record


class AnswerKeyIntegrityTests(unittest.TestCase):
    def test_rationale_marked_correct_is_the_keyed_option(self):
        """Where rationales mark the answer with a leading "Correct.", exactly the keyed option carries it."""
        checked = 0
        for name, record in all_records():
            explanations = record.get("option_explanations") or []
            marked = [i + 1 for i, text in enumerate(explanations) if MARK.match(text.strip())]
            if not marked:
                continue
            checked += 1
            with self.subTest(file=name, question=record["question_id"]):
                self.assertEqual(marked, [record["correct_answer"]])
        self.assertGreater(checked, 100, "the guard must actually cover the authored batches")

    def test_options_distinct_and_key_in_range(self):
        for name, record in all_records():
            with self.subTest(file=name, question=record["question_id"]):
                options = record["options"]
                self.assertEqual(len(options), len(set(o.strip().lower() for o in options)))
                self.assertTrue(1 <= record["correct_answer"] <= len(options))
                if record.get("option_explanations"):
                    self.assertEqual(len(record["option_explanations"]), len(options))

    def test_no_duplicate_prompts_across_the_bank(self):
        seen = {}
        for name, record in all_records():
            prompt = " ".join(record["prompt"].lower().split())
            with self.subTest(question=record["question_id"]):
                self.assertNotIn(prompt, seen, f"same prompt as {seen.get(prompt)}")
            seen[prompt] = record["question_id"]


if __name__ == "__main__":
    unittest.main()
