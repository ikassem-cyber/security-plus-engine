"""The advisory lesson-overlap tool must detect a planted give-away and run on every module."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("lesson_overlap", ROOT / "tools" / "lesson_overlap.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class LessonOverlapToolTests(unittest.TestCase):
    def test_runs_on_every_authored_module(self):
        for entry in tool.curriculum.load_index()["modules"]:
            self.assertIsInstance(tool.hits(entry["objective_id"]), list)

    def test_detects_a_planted_give_away(self):
        module = tool.curriculum.load_module("4.9")
        bank = {q.question_id: q for q in tool.QUESTIONS}
        q = bank[module["check_questions"][0]]
        planted = copy.deepcopy(module)
        planted["concepts"][0]["examples"].append(q.prompt + " " + q.options[q.correct_answer - 1])
        with patch.object(tool.curriculum, "load_module", return_value=planted):
            self.assertTrue(any(hit[0] == q.question_id for hit in tool.hits("4.9")))


if __name__ == "__main__":
    unittest.main()
