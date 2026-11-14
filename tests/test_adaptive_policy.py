"""Adaptive decision engine: all 18 base categories and history-aware modifiers (synthetic data only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
from dataclasses import dataclass
import copy
import unittest

from security_plus_engine import adaptive_policy as ap


@dataclass
class Q:
    question_id: str = "Q1"
    concept_id: str = "X-C1"
    difficulty: str = "medium"


# Documented expected base behaviour (docs/adaptive-policy.md): (action, target tier, teach, misconception)
EXPECTED = {
    "easy-correct-guess": ("confirm", "easy", False, False), "easy-correct-unsure": ("confirm", "easy", False, False),
    "easy-correct-sure": ("advance", "medium", False, False), "easy-incorrect-guess": ("teach", "easy", True, False),
    "easy-incorrect-unsure": ("teach", "easy", True, False), "easy-incorrect-sure": ("challenge_misconception", "easy", True, True),
    "medium-correct-guess": ("confirm", "medium", False, False), "medium-correct-unsure": ("confirm", "medium", False, False),
    "medium-correct-sure": ("advance", "hard", False, False), "medium-incorrect-guess": ("step_down", "easy", True, False),
    "medium-incorrect-unsure": ("teach", "medium", True, False), "medium-incorrect-sure": ("challenge_misconception", "easy", True, True),
    "hard-correct-guess": ("confirm", "hard", False, False), "hard-correct-unsure": ("confirm", "hard", False, False),
    "hard-correct-sure": ("confirm_transfer", "hard", False, False), "hard-incorrect-guess": ("step_down", "medium", False, False),
    "hard-incorrect-unsure": ("step_down", "medium", True, False), "hard-incorrect-sure": ("challenge_misconception", "hard", True, True),
}


class BaseCategoryTests(unittest.TestCase):
    def test_all_18_categories_match_documented_behaviour(self):
        self.assertEqual(len(EXPECTED), 18)
        for category, (action, tier, teach, mis) in EXPECTED.items():
            difficulty, outcome, confidence = category.split("-")
            with self.subTest(category):
                d = ap.decide(Q(difficulty=difficulty), outcome == "correct", confidence)
                self.assertEqual((d.category, d.action, d.difficulty, d.teach, d.misconception_check),
                                 (category, action, tier, teach, mis))
                self.assertTrue(d.new_scenario, "every follow-up uses a different scenario")
                self.assertIn(category, d.explanation)
                self.assertEqual(d.modifiers, [])

    def test_correct_guess_never_advances_and_confident_error_checks_misconception(self):
        for tier in ("easy", "medium", "hard"):
            self.assertNotIn(ap.decide(Q(difficulty=tier), True, "guess").action, {"advance", "move_on"})
            self.assertTrue(ap.decide(Q(difficulty=tier), False, "sure").misconception_check)

    def test_foundational_maps_to_easy_and_unknown_confidence_is_unsure(self):
        d = ap.decide(Q(difficulty="foundational"), True, None)
        self.assertEqual(d.category, "easy-correct-unsure")
        self.assertIn("unknown_confidence", d.modifiers)

    def test_policy_must_define_all_18(self):
        import json, tempfile
        policy = ap.load_policy()
        broken = copy.deepcopy(policy)
        del broken["categories"]["hard-incorrect-sure"]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(broken, f)
        with self.assertRaises(ValueError):
            ap.load_policy(f.name)


class ModifierTests(unittest.TestCase):
    def test_repeated_failure_changes_strategy(self):
        recent = [{"correct": False, "confidence": "unsure", "difficulty": "medium"}] * 2
        d = ap.decide(Q(difficulty="medium"), False, "unsure", context={"recent_attempts": recent})
        self.assertEqual((d.action, d.difficulty, d.teach), ("change_strategy", "easy", True))
        self.assertIn("repeated_failure", d.modifiers)
        # Misses at a different tier do not count as a streak at this tier.
        other = [{"correct": False, "confidence": "unsure", "difficulty": "hard"}] * 3
        self.assertNotIn("repeated_failure", ap.decide(Q(difficulty="medium"), False, "unsure",
                                                       context={"recent_attempts": other}).modifiers)

    def test_thresholds_count_the_current_attempt_once(self):
        one_prior = [{"correct": False, "confidence": "unsure", "difficulty": "medium"}]
        self.assertIn("repeated_failure", ap.decide(Q(difficulty="medium"), False, "unsure",
                                                    context={"recent_attempts": one_prior}).modifiers, "2 misses = threshold")
        self.assertNotIn("repeated_failure", ap.decide(Q(difficulty="medium"), False, "unsure").modifiers)
        two_guesses = [{"correct": True, "confidence": "guess", "difficulty": "easy"}] * 2
        self.assertIn("guess_streak", ap.decide(Q(difficulty="easy"), False, "guess",
                                                context={"recent_attempts": two_guesses}).modifiers)
        self.assertNotIn("guess_streak", ap.decide(Q(difficulty="easy"), False, "guess",
                                                   context={"recent_attempts": two_guesses[:1]}).modifiers)

    def test_policy_rejects_advancing_on_a_guess(self):
        import json, tempfile
        broken = copy.deepcopy(ap.load_policy())
        broken["categories"]["easy-correct-guess"]["action"] = "advance"
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(broken, f)
        with self.assertRaises(ValueError):
            ap.load_policy(f.name)

    def test_relearn_keeps_the_misconception_challenge_and_inventory_ignores_switched_concept(self):
        d = ap.decide(Q(difficulty="hard"), False, "sure", {"advanced": {"level": "at_risk"}})
        self.assertEqual(d.action, "relearn_misconception")
        self.assertTrue(d.misconception_check)
        recent = [{"correct": False, "confidence": "guess", "difficulty": "easy"}]
        d = ap.decide(Q(difficulty="easy"), False, "guess", context={"recent_attempts": recent, "related_concepts": ["X-C0"],
                                                                      "unseen_available": {"easy": 0}})
        self.assertEqual(d.concept_id, "X-C0")
        self.assertFalse(d.generation_candidate, "inventory counts describe the original concept only")

    def test_repeated_failure_at_easy_moves_to_related_concept(self):
        recent = [{"correct": False, "confidence": "guess", "difficulty": "easy"}] * 2
        d = ap.decide(Q(difficulty="easy"), False, "guess", context={"recent_attempts": recent, "related_concepts": ["X-C0"]})
        self.assertEqual((d.action, d.concept_id), ("change_strategy", "X-C0"))

    def test_misconception_signals_from_history(self):
        d = ap.decide(Q(difficulty="medium"), False, "unsure", {"misconception_signals": [{"type": "confident_errors"}]})
        self.assertTrue(d.misconception_check and d.teach)
        self.assertIn("confident_errors", d.modifiers)

    def test_forgetting_triggers_relearn_not_deep_step_down(self):
        d = ap.decide(Q(difficulty="hard"), False, "guess", {"advanced": {"level": "at_risk"}})
        self.assertEqual((d.action, d.difficulty, d.teach), ("relearn", "hard", True))

    def test_guess_streak_teaches_first(self):
        recent = [{"correct": True, "confidence": "guess", "difficulty": "easy"}] * 3
        d = ap.decide(Q(difficulty="easy"), True, "guess", context={"recent_attempts": recent})
        self.assertTrue(d.teach)
        self.assertIn("guess_streak", d.modifiers)

    def test_move_on_only_when_advanced_demonstrated(self):
        self.assertEqual(ap.decide(Q(difficulty="hard"), True, "sure").action, "confirm_transfer")
        d = ap.decide(Q(difficulty="hard"), True, "sure", {"advanced": {"level": "demonstrated"}})
        self.assertEqual(d.action, "move_on")
        self.assertGreater(d.review_in_minutes, ap.decide(Q(difficulty="hard"), True, "sure").review_in_minutes)

    def test_inventory_exhaustion_is_flagged_not_generated(self):
        d = ap.decide(Q(difficulty="easy"), True, "sure", context={"unseen_available": {"medium": 0, "easy": 3}})
        self.assertTrue(d.generation_candidate)
        self.assertIn("inventory", d.modifiers)
        self.assertFalse(ap.decide(Q(difficulty="easy"), True, "sure", context={"unseen_available": {"medium": 2}}).generation_candidate)


if __name__ == "__main__":
    unittest.main()


class DocTests(unittest.TestCase):
    def test_policy_doc_is_generated_from_the_policy(self):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("doc", root / "tools" / "adaptive_policy_doc.py")
        doc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(doc)
        self.assertEqual(doc.DOC.read_text(encoding="utf-8"), doc.render(), "run: python tools/adaptive_policy_doc.py")
