"""Wording must not predict the key: no common qualifier word may mark options as right or wrong.

Added 2026-11-07 after an audit found "always/never/guarantee" in distractors were almost never keys, and a
first fix then reversed the cue ("only" became mostly keys). Words used in at least MIN_USES assessment options
must have a key rate between LOW and HIGH percent (25% = no information). See docs/qa-audit-2026-11-07.md.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mcq_quality_audit", ROOT / "tools" / "mcq_quality_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

MIN_USES, LOW, HIGH = 20, 10.0, 45.0


class AnswerCueTests(unittest.TestCase):
    def test_qualifier_words_do_not_predict_the_key(self):
        records = [r for r in audit.load() if r.get("purpose", "assessment") == "assessment"]
        rates = audit.qualifier_key_rates(records)
        offenders = {w: v for w, v in rates.items() if v["options"] >= MIN_USES and not LOW <= v["key_rate_pct"] <= HIGH}
        self.assertEqual(offenders, {}, "qualifier words acting as answer cues")

    def test_key_length_is_not_a_bankwide_cue(self):
        records = [r for r in audit.load() if r.get("purpose", "assessment") == "assessment"]
        stats = audit.pool_stats(records)
        self.assertLessEqual(stats["key_is_longest_pct"], 30.0)
        self.assertLessEqual(stats["key_is_shortest_pct"], 30.0)


if __name__ == "__main__":
    unittest.main()
