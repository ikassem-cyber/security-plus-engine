"""Mastery v2 preview (roadmap M5; decision D-1 proposal). Synthetic in-memory histories only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import unittest

from security_plus_engine import mastery, mastery_v2 as v2
from security_plus_engine.main import QUESTIONS

NOW = datetime(2027, 4, 1, 12, tzinfo=timezone.utc)
REVIEWED = [q for q in QUESTIONS if q.purpose == "assessment"
            and (q.content_review or {}).get("status") == "independent_agent_reviewed"]
CID = next(c for c in sorted({q.concept_id for q in REVIEWED}) if sum(q.concept_id == c for q in REVIEWED) >= 3)
ITEMS = [q for q in REVIEWED if q.concept_id == CID]


def att(q, days_ago, correct=True, confidence="sure", **extra):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct, "confidence": confidence,
            "answer": q.correct_answer if correct else q.correct_answer % 4 + 1,
            "timestamp": (NOW - timedelta(days=days_ago)).isoformat(), **extra}


OBJ = CID.split("-")[0]
# Other correct first exposures in the same objective: v2 also requires the objective's pooled first answers to be
# credibly right (95% Wilson lower bound > 50%), so tiny histories alone cannot reach "supported" (R4 review).
CONTEXT = [q for q in REVIEWED if q.objective_id == OBJ and q.concept_id != CID][:6]


def context(days_ago=5):
    return [att(q, days_ago) for q in CONTEXT]


def state(history, mocks=(), with_context=True):
    h = (context() if with_context else []) + list(history)
    return v2.concept_states(QUESTIONS, h, NOW, mocks).get(CID, {"state": "not_started"})


class StateTests(unittest.TestCase):
    def test_genuine_learner_progresses_to_supported_then_retained(self):
        a, b, c = ITEMS[:3]
        self.assertEqual(state([att(a, 3)])["state"], "learning")
        self.assertEqual(state([att(a, 3), att(b, 1)])["state"], "supported")
        self.assertEqual(state([att(a, 10), att(b, 9), att(c, 1)])["state"], "retained")

    def test_memorising_one_item_is_never_supported(self):
        a = ITEMS[0]
        s = state([att(a, 20, correct=False, confidence="guess"), att(a, 10), att(a, 2)])
        self.assertEqual(s["state"], "learning")

    def test_repeats_after_misses_are_not_fresh_evidence(self):
        a, b = ITEMS[:2]
        s = state([att(a, 9, correct=False), att(b, 9, correct=False), att(a, 3), att(b, 1)])
        self.assertEqual(s["state"], "learning")
        self.assertIn("first exposure", s["explanation"])

    def test_guesses_and_unsure_answers_are_never_strong(self):
        a, b, c = ITEMS[:3]
        s = state([att(a, 10, confidence="guess"), att(b, 9, confidence="unsure"), att(c, 1, confidence="guess")])
        self.assertEqual((s["state"], s["lucky_correct"]), ("learning", 3))

    def test_a_later_miss_drops_to_learning_and_flags_risk(self):
        a, b, c = ITEMS[:3]
        s = state([att(a, 10), att(b, 9), att(c, 1, correct=False)])
        self.assertEqual((s["state"], s["at_risk"]), ("learning", True))

    def test_items_revealed_by_a_mock_are_not_fresh(self):
        a, b = ITEMS[:2]
        mock = [{"record_type": "mock_exam", "submitted_at": (NOW - timedelta(days=5)).isoformat(),
                 "items": [{"kind": "mcq", "id": a.question_id}, {"kind": "mcq", "id": b.question_id}]}]
        # CDX2-02 (engine-notes section 15, intended change): the preview applies the engine's evidence rule, so
        # sure-correct answers within 7 days of the mock that revealed them are exposure only: no state at all
        # (was "learning", which counted those revealed answers as attempts).
        self.assertEqual(state([att(a, 3), att(b, 1)], mock)["state"], "not_started")

    def test_provisional_unreviewed_and_bad_records_count_for_nothing(self):
        a, b = ITEMS[:2]
        odd = [att(a, 3, provisional=True), {"question_id": ["x"]}, "junk", {"question_id": b.question_id,
                                                                            "timestamp": "yesterday"}]
        self.assertEqual(state(odd)["state"], "not_started")

    def test_depth_comes_from_measured_demand_of_fresh_answers(self):
        from security_plus_engine import assessment_demand as ad
        a, b = ITEMS[:2]
        s = state([att(a, 3), att(b, 1)])
        self.assertEqual(s["depth"], max((ad.classify(a)[0], ad.classify(b)[0]), key=v2.DEPTHS.index))

    def test_always_sure_inaccurate_learner_is_not_supported(self):
        """R2 review: no accuracy gate — sure-wrong first answers plus one fresh hit still gave 'retained'."""
        big = next(c for c in sorted({q.concept_id for q in REVIEWED}) if sum(q.concept_id == c for q in REVIEWED) >= 5)
        extra = [q for q in REVIEWED if q.concept_id == big][:5]
        h = [att(q, 20 - i, correct=False) for i, q in enumerate(extra[:3])] + [att(extra[3], 10), att(extra[4], 1)]
        s = v2.concept_states(QUESTIONS, h, NOW)[big]
        self.assertEqual(s["state"], "learning")
        self.assertIn("first answers not reliably right", s["explanation"])

    def test_provisional_sighting_makes_later_answers_not_fresh(self):
        a, b = ITEMS[:2]
        s = state([att(a, 9, provisional=True), att(b, 9, provisional=True), att(a, 3), att(b, 1)])
        self.assertEqual(s["state"], "learning")

    def test_evidence_decays_after_45_days(self):
        a, b, c = ITEMS[:3]
        old = [att(q, 330) for q in CONTEXT]  # objective evidence also old
        s = v2.concept_states(QUESTIONS, old + [att(a, 320), att(b, 319), att(c, 310)], NOW)[CID]
        self.assertEqual((s["state"], s["at_risk"]), ("stale", True), "met the bar once; now needs review")
        self.assertIn("45 days", s["explanation"])

    def test_unsure_first_misses_count_against_the_accuracy_gate(self):
        """R3 review: only 'sure' first answers were counted, so unsure/guess misses let a gamer through."""
        big = next(c for c in sorted({q.concept_id for q in REVIEWED}) if sum(q.concept_id == c for q in REVIEWED) >= 3)
        a, b, c = [q for q in REVIEWED if q.concept_id == big][:3]
        h = [att(a, 10, False, "unsure"), att(c, 10, False, "guess"), att(b, 9), att(a, 1), att(c, 1)]
        self.assertEqual(v2.concept_states(QUESTIONS, h, NOW)[big]["state"], "learning")

    def test_two_lucky_first_answers_are_not_enough_on_their_own(self):
        """R4 review: the gate had no minimum sample; 2/2 lucky answers passed."""
        a, b = ITEMS[:2]
        self.assertEqual(state([att(a, 3), att(b, 1)], with_context=False)["state"], "learning")
        self.assertEqual(state([att(a, 3), att(b, 1)])["state"], "supported", "with objective evidence it is")

    def test_concept_first_exposure_gate_alone_blocks(self):
        """R5 F2: with plenty of correct objective context, a concept whose own first answers are 2/5 stays learning."""
        big = next(c for c in sorted({q.concept_id for q in REVIEWED}) if sum(q.concept_id == c for q in REVIEWED) >= 5)
        obj = big.split("-")[0]
        items = [q for q in REVIEWED if q.concept_id == big][:5]
        ctx = [att(q, 6) for q in REVIEWED if q.objective_id == obj and q.concept_id != big][:20]
        h = ctx + [att(items[0], 9, False), att(items[1], 9, False), att(items[2], 9, False),
                   att(items[3], 8), att(items[4], 7)]
        # R6: correct repeats lift ALL answers to 80%, so only the first-exposure gate (40% < 70%) can block here.
        h += [att(items[i % 5], 6 - i * 0.3) for i in range(10)]
        s = v2.concept_states(QUESTIONS, h, NOW)[big]
        self.assertEqual(s["state"], "learning")
        rows = [a for a in h if a["concept_id"] == big]
        self.assertGreaterEqual(sum(a["correct"] for a in rows) / len(rows), v2.MIN_CONCEPT_ACCURACY)

    def test_overall_accuracy_gate_blocks_lucky_firsts_then_wrong_repeats(self):
        """R5 F1: four lucky first answers, then mostly-wrong 'sure' repeats, reached 'retained'."""
        big = next(c for c in sorted({q.concept_id for q in REVIEWED}) if sum(q.concept_id == c for q in REVIEWED) >= 4)
        items = [q for q in REVIEWED if q.concept_id == big][:4]
        h = [att(q, 20 - i) for i, q in enumerate(items)]
        h += [att(items[i % 4], 12 - i * 0.5, correct=(i % 3 == 0)) for i in range(12)] + [att(items[0], 1)]
        self.assertEqual(v2.concept_states(QUESTIONS, h, NOW)[big]["state"], "learning")

    def test_objective_wilson_floor_alone_blocks(self):
        a, b = ITEMS[:2]
        self.assertEqual(state([att(a, 3), att(b, 1)], with_context=False)["state"], "learning")

    def test_deterministic_and_never_mutates_history(self):
        h = [att(q, 9 - i) for i, q in enumerate(ITEMS[:3])]
        snap = deepcopy(h)
        self.assertEqual(v2.concept_states(QUESTIONS, h, NOW), v2.concept_states(QUESTIONS, h, NOW))
        self.assertEqual(h, snap)

    def test_preview_is_inactive_and_v1_is_unchanged(self):
        """D-1: v2 must not change v1 semantics; it only reports side by side."""
        h = [att(q, 9 - i) for i, q in enumerate(ITEMS[:3])]
        before = mastery.concept_mastery(QUESTIONS, h, (), NOW)
        report = v2.compare_with_v1(QUESTIONS, h, NOW)
        self.assertEqual(mastery.concept_mastery(QUESTIONS, h, (), NOW), before)
        self.assertEqual(v2.STATUS, "preview_inactive")
        self.assertIn(CID, report["concepts"])


if __name__ == "__main__":
    unittest.main()
