"""Multidimensional mastery (derived from history; synthetic data only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import unittest

from security_plus_engine import mastery

NOW = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)


@dataclass
class Q:
    question_id: str
    concept_id: str
    difficulty: str
    question_type: str = "scenario"
    purpose: str = "assessment"
    content_review: dict = field(default_factory=lambda: {"status": "independent_agent_reviewed"})


BANK = [Q("E1", "X-C1", "easy", "MCQ"), Q("E2", "X-C1", "easy", "MCQ"), Q("M1", "X-C1", "medium"),
        Q("M2", "X-C1", "medium"), Q("H1", "X-C1", "hard"), Q("H2", "X-C1", "hard"),
        Q("K1", "X-C1", "foundational", "MCQ", "knowledge_check")]


def att(qid, correct, conf, days_ago, answer=None):
    q = next(q for q in BANK if q.question_id == qid)
    return {"question_id": qid, "concept_id": q.concept_id, "correct": correct, "confidence": conf,
            "answer": answer or (1 if correct else 2), "timestamp": (NOW - timedelta(days=days_ago)).isoformat()}


# CDX4-01 (engine-notes section 17): an attempt on a PBQ ID absent from the catalog is exposure only, so these
# synthetic PBQ records are declared in a reviewed stand-in catalog (fixture change only; assertions unchanged).
STUB_PBQS = [{"pbq_id": pid, "content_review": {"status": "independent_agent_reviewed"}, "tasks": [],
              "concept_ids": ["X-C1"]} for pid in ("PBQ-X", "PBQ-Y", "P1", "P2", "P3")]


def state(history, pbq=(), policy=None):
    return mastery.concept_mastery(BANK, history, pbq, NOW, compatibility={}, policy=policy, pbqs=STUB_PBQS)["X-C1"]


# Policy v6 (Codex CX-1, intended): PBQ records without subitem results give no concept evidence, so the whole-PBQ
# fraction tests below run under the v5 reproduction (policy_v5 in the policy file); v6 is checked separately.
_P = mastery.load_policy()
POLICY_V5 = {**_P, **{k: v for k, v in _P["policy_v5"].items() if k in _P}}


class MasteryTests(unittest.TestCase):
    def test_dimensions_follow_difficulty_and_shape(self):
        p = mastery.load_policy()
        self.assertEqual(mastery.dimension_for(BANK[0], p), "foundational")
        self.assertEqual(mastery.dimension_for(BANK[2], p), "application")
        self.assertEqual(mastery.dimension_for(BANK[4], p), "advanced")
        self.assertEqual(mastery.dimension_for(Q("Z", "X-C1", "medium", "MCQ"), p), "understanding")

    def test_correct_guess_is_never_demonstrated(self):
        s = state([att("M1", True, "guess", 3), att("M2", True, "unsure", 1)])
        self.assertEqual(s["application"]["level"], "emerging")
        self.assertIsNone(s["stage"])
        self.assertEqual(s["calibration"]["correct_but_unsure_or_guess"], 2)

    def test_demonstrated_needs_two_spaced_sure_correct_questions(self):
        same_day = state([att("M1", True, "sure", 1), att("M2", True, "sure", 1)])  # application needs 2, spaced
        self.assertEqual(same_day["application"]["level"], "emerging", "spacing is required")
        spaced = state([att("M1", True, "sure", 3), att("M2", True, "sure", 1)])
        self.assertEqual(spaced["application"]["level"], "demonstrated")
        self.assertEqual(spaced["stage"], "application")
        repeat = state([att("M1", True, "sure", 3), att("M1", True, "sure", 1)])
        self.assertEqual(repeat["application"]["level"], "emerging", "the same question twice is not two questions")
        # Policy v2 (O-1, 2026-11-08; intended change): both items on one day, one again two days later is NOT spaced
        # evidence; the repeat of an already revealed item never supplies the spread. (Policy v1 accepted it.)
        resat = state([att("M1", True, "sure", 3), att("M2", True, "sure", 3), att("M1", True, "sure", 1)])
        self.assertEqual(resat["application"]["level"], "emerging", "a repeated item never counts twice (v2)")
        guessed_later = state([att("M1", True, "sure", 3), att("M2", True, "sure", 3), att("M1", True, "guess", 1)])
        self.assertEqual(guessed_later["application"]["level"], "emerging", "only sure-correct answers give spread")
        # Review H: a miss on one item, then re-answering the other (already revealed) item later is not spaced evidence.
        mem = state([att("M1", True, "sure", 3), att("M2", True, "sure", 3), att("M2", False, "sure", 1),
                     att("M1", True, "sure", 1)])
        self.assertEqual(mem["application"]["level"], "emerging")
        # Demonstrated, then a miss on a counted item: at_risk (not silently emerging); a new sure-correct clears it.
        lost = state([att("M1", True, "sure", 3), att("M2", True, "sure", 1), att("M2", False, "sure", 0.5)])
        self.assertEqual(lost["application"]["level"], "at_risk")
        # Policy v4 (AC-01, 2026-11-08; intended change): re-answering the just-missed (revealed) item does not
        # clear at_risk; a sure-correct answer on a DIFFERENT item does (same item: only after the policy gap).
        same_item = state([att("M1", True, "sure", 3), att("M2", True, "sure", 1), att("M2", False, "sure", 0.5),
                           att("M2", True, "sure", 0.1)])
        self.assertEqual(same_item["application"]["level"], "at_risk")
        # Policy v7 (final audit FA-03, intended): M1 was answered (key revealed) 2.9 days before its re-answer, so
        # that re-answer is exposure only and clears nothing; M1 first answered 10 days earlier does clear it.
        not_fresh = state([att("M1", True, "sure", 3), att("M2", True, "sure", 1), att("M2", False, "sure", 0.5),
                           att("M1", True, "sure", 0.1)])
        self.assertEqual(not_fresh["application"]["level"], "at_risk")
        regained = state([att("M1", True, "sure", 10), att("M2", True, "sure", 1), att("M2", False, "sure", 0.5),
                          att("M1", True, "sure", 0.1)])
        self.assertEqual(regained["application"]["level"], "demonstrated")

    def test_failing_hard_does_not_erase_foundations(self):
        history = [att("E1", True, "sure", 10), att("E2", True, "sure", 8), att("H1", False, "sure", 1)]
        s = state(history)
        self.assertEqual(s["foundational"]["level"], "demonstrated")
        self.assertEqual(s["advanced"]["level"], "none")
        self.assertEqual(s["stage"], "foundational")
        # Policy v2 (O-1; intended change): advanced needs 2 distinct spaced questions, like every core dimension.
        one_hard = state([att("H1", True, "sure", 2)])
        self.assertEqual(one_hard["advanced"]["level"], "emerging", "one hard item is not advanced mastery (v2)")
        two_hard = state([att("H1", True, "sure", 3), att("H2", True, "sure", 2)])
        self.assertEqual(two_hard["advanced"]["level"], "demonstrated")
        one_easy = state([att("E1", True, "sure", 2)])
        self.assertEqual(one_easy["foundational"]["level"], "emerging", "one easy item is not foundational mastery (v2)")

    def test_at_risk_after_a_later_miss_or_decay(self):
        miss = state([att("M1", True, "sure", 5), att("M2", True, "sure", 3), att("M1", False, "sure", 1)])
        self.assertEqual(miss["application"]["level"], "at_risk")
        old = state([att("M1", True, "sure", 80), att("M2", True, "sure", 60)])
        self.assertEqual(old["application"]["level"], "at_risk")
        renewed = state([att("M1", True, "sure", 80), att("M2", True, "sure", 60), att("M1", True, "sure", 2)])
        self.assertEqual(renewed["application"]["level"], "demonstrated", "decay measured from the latest strong answer")

    def test_only_a_new_sure_correct_clears_at_risk(self):
        base = [att("M1", True, "sure", 10), att("M2", True, "sure", 8), att("M1", False, "sure", 5)]
        self.assertEqual(state(base + [att("M2", True, "guess", 1)])["application"]["level"], "at_risk")
        self.assertEqual(state(base + [att("M2", True, "unsure", 1)])["application"]["level"], "at_risk")
        self.assertEqual(state(base + [att("M2", True, "sure", 1)])["application"]["level"], "demonstrated")

    def test_retention_counts_only_after_a_gap(self):
        s = state([att("M1", True, "sure", 20), att("M2", True, "sure", 10), att("E1", True, "sure", 2)])
        self.assertEqual([e["question_id"] for e in s["retention"]["evidence"]], ["M2", "E1"])
        self.assertEqual(s["retention"]["level"], "demonstrated")
        guessed_first = state([att("M1", False, "guess", 30), att("M2", True, "sure", 2), att("E1", True, "sure", 1)])
        self.assertEqual(guessed_first["retention"]["level"], "none", "retention needs an earlier sure-correct answer")

    def test_calibration_and_misconception_signals(self):
        s = state([att("H1", False, "sure", 5, answer=3), att("H1", False, "sure", 3, answer=3),
                   att("M1", True, "sure", 2)])
        self.assertEqual(s["calibration"]["level"], "overconfident", "2 of 3 sure answers wrong")
        more = state([att("H1", False, "sure", 6, answer=3), att("H1", False, "sure", 5, answer=3),
                      att("M1", True, "sure", 3), att("M2", True, "sure", 2)])
        self.assertEqual(more["calibration"]["level"], "overconfident")
        self.assertEqual(state([att("M1", False, "sure", 2)])["calibration"]["level"], "insufficient")
        kinds = [x["type"] for x in s["misconception_signals"]]
        self.assertIn("confident_errors", kinds)
        self.assertIn("repeated_option", kinds)
        cleared = state([att("H1", False, "unsure", 5, answer=3), att("H1", False, "unsure", 3, answer=3), att("H1", True, "sure", 1)])
        self.assertEqual(cleared["misconception_signals"], [], "a later correct answer clears the repeated-option signal")
        self.assertIn("policy v7", s["explanation"])  # O-1 1 -> 2; implication 2 -> 3; AC-01 3 -> 4; repair 4 -> 5; Codex 5 -> 6; FA 6 -> 7

    def test_pbq_dimension_and_ignored_records(self):
        pbq = [{"record_type": "pbq_attempt", "pbq_id": "PBQ-X", "concept_ids": ["X-C1"], "fraction": 0.85,
                "timestamp": (NOW - timedelta(days=1)).isoformat(), "confidence": "sure", "mode": "practice"}]
        self.assertEqual(state([att("E1", True, "sure", 2)], pbq)["pbq"]["level"], "none",
                         "policy v6: a whole-PBQ fraction is never concept evidence (CX-1)")
        s = state([att("E1", True, "sure", 2)], pbq, POLICY_V5)
        self.assertEqual(s["pbq"]["level"], "demonstrated")
        guessed = [dict(pbq[0], confidence="guess")]
        self.assertEqual(state([att("E1", True, "sure", 2)], guessed, POLICY_V5)["pbq"]["level"], "emerging")
        regressed = pbq + [dict(pbq[0], fraction=0.1, timestamp=NOW.isoformat())]
        self.assertEqual(state([att("E1", True, "sure", 2)], regressed, POLICY_V5)["pbq"]["level"], "at_risk")
        bad = [{"record_type": "pbq_attempt", "concept_ids": ["X-C1"], "fraction": None, "timestamp": NOW.isoformat()},
               {"record_type": "pbq_attempt", "concept_ids": ["X-C1"], "timestamp": NOW.isoformat()}]
        self.assertEqual(state([att("E1", True, "sure", 2)], pbq + bad, POLICY_V5)["pbq"]["level"], "demonstrated", "malformed records are skipped")
        legacy = mastery.concept_mastery(BANK, [att("E1", True, "sure", 2)], [dict(pbq[0], concept_ids=["OLD-C1"])], NOW,
                                         compatibility={"equivalent_concept_ids": {"OLD-C1": "X-C1"}}, policy=POLICY_V5,
                                         pbqs=STUB_PBQS)
        self.assertEqual(legacy["X-C1"]["pbq"]["level"], "demonstrated", "PBQ concept IDs follow compatibility rules")
        history = [att("E1", True, "sure", 2), {"question_id": "K1", "concept_id": "X-C1", "correct": True,
                                                 "confidence": "sure", "timestamp": NOW.isoformat()},
                   {"question_id": "E2", "concept_id": "X-C1", "correct": True, "confidence": "sure",
                    "timestamp": (NOW + timedelta(days=1)).isoformat()}]
        s = state(history)
        self.assertEqual(len(s["foundational"]["evidence"]), 1, "knowledge checks and future records ignored")

    def test_history_is_not_mutated_and_missing_confidence_is_unknown(self):
        history = [att("M1", True, None, 3)]
        snapshot = [dict(h) for h in history]
        s = state(history)
        self.assertEqual(history, snapshot)
        self.assertEqual(s["application"]["level"], "emerging")
        with self.assertRaises(ValueError):
            mastery.concept_mastery(BANK, history, now=datetime(2026, 11, 7), compatibility={})

    def test_provisional_and_unreviewed_items_never_count(self):
        draft = Q("D1", "X-C1", "medium", content_review={"status": "agent_draft"})
        bank = BANK + [draft]
        history = [att("M1", True, "sure", 3), {"question_id": "D1", "concept_id": "X-C1", "correct": True,
                   "confidence": "sure", "timestamp": (NOW - timedelta(days=1)).isoformat()}]
        s = mastery.concept_mastery(bank, history, (), NOW, compatibility={})["X-C1"]
        self.assertEqual(s["application"]["level"], "emerging", "the draft item is not evidence")
        prov = [att("M1", True, "sure", 3), dict(att("M2", True, "sure", 1), provisional=True)]
        self.assertEqual(state(prov)["application"]["level"], "emerging", "provisional attempts are not evidence")

    def test_pbq_order_confidence_and_clearing(self):
        def p(pid, frac, conf, days):
            return {"record_type": "pbq_attempt", "pbq_id": pid, "concept_ids": ["X-C1"], "fraction": frac,
                    "confidence": conf, "timestamp": (NOW - timedelta(days=days)).isoformat()}
        lvl = lambda recs: state([att("E1", True, "sure", 2)], recs, POLICY_V5)["pbq"]["level"]
        self.assertEqual(lvl([p("P1", 0.85, "sure", 3), p("P2", 0.9, "guess", 2)]), "demonstrated", "a sure 0.85 qualifies")
        self.assertEqual(lvl([p("P1", 0.9, "sure", 5), p("P2", 0.2, "sure", 3), p("P1", 0.6, "guess", 1)]), "at_risk",
                         "a guessed repeat cannot clear at_risk")
        self.assertEqual(lvl([p("P1", 0.9, "sure", 5), p("P2", 0.2, "sure", 3), p("P3", 0.85, "sure", 1)]), "demonstrated")
        self.assertEqual(lvl([p("P1", 0.2, "sure", 1), p("P1", 0.9, "sure", 10)]), "at_risk",
                         "sorted by time the 0.9 is the first attempt and the later 0.2 a regression (not file order)")
        self.assertEqual(lvl([p("P1", 0.9, "sure", 100)]), "at_risk", "PBQ evidence decays")

    def test_retention_decays(self):
        s = state([att("M1", True, "sure", 200), att("M2", True, "sure", 190)])
        self.assertEqual(s["retention"]["level"], "at_risk")

    def test_large_history_is_fast(self):
        import time
        # round 13 (CYC12-03 / owner Q5): DIFFERENT answers to one item at one instant are contradictory and rejected;
        # the 10,000 rows are now exact copies per item (as an imported duplicate file), which still exercises speed
        history = [att("M1" if i % 2 else "M2", i % 2 == 0, "sure", 0) for i in range(10000)]
        start = time.time()
        state(history)
        self.assertLess(time.time() - start, 5)

    def test_every_real_bank_item_has_a_dimension(self):
        from security_plus_engine.main import QUESTIONS
        p = mastery.load_policy()
        for q in QUESTIONS:
            if q.purpose == "assessment":
                mastery.dimension_for(q, p)


def v1_policy():
    """Policy v1 rebuilt from the previous_policy record kept in the policy file (O-1)."""
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p["previous_policy"].items() if k in p}}


def v3_policy():
    """Policy v3 rebuilt from the policy_v3 record (v4 only changed at_risk clearing, AC-01, 2026-11-08)."""
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p["policy_v3"].items() if k in p}}


def v2_policy():
    """Policy v2 rebuilt from the policy_v2 record (v3 only added foundational_implied_by, 2026-11-08)."""
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p["policy_v2"].items() if k in p}}


class PolicyV2Tests(unittest.TestCase):
    """O-1 (2026-11-08): every core dimension needs 2 distinct spaced sure-correct reviewed questions."""

    def test_policy_file_records_v2_and_the_previous_values(self):
        p = mastery.load_policy()
        self.assertEqual(p["policy_version"], 7)  # 2026-11-08 final audit FA-02/FA-03 (intended change from 6; Codex gave 6)
        self.assertEqual(p["demonstrated_min_distinct_questions"], {d: 2 for d in mastery.CORE})
        self.assertIs(p["demonstrated_spacing_distinct_questions_only"], True)
        old = p["previous_policy"]
        self.assertEqual(old["policy_version"], 1)
        self.assertEqual(old["demonstrated_min_distinct_questions"],
                         {"foundational": 1, "understanding": 2, "application": 2, "advanced": 1})
        self.assertIs(old["demonstrated_spacing_distinct_questions_only"], False)
        self.assertIn("2026-11-08", p["change_note"])

    def test_previous_policy_reproduces_v1_levels(self):
        old = v1_policy()
        resat = [att("M1", True, "sure", 3), att("M2", True, "sure", 3), att("M1", True, "sure", 1)]
        level = lambda h, pol, dim: mastery.concept_mastery(BANK, h, (), NOW, policy=pol, compatibility={})["X-C1"][dim]["level"]
        self.assertEqual(level(resat, old, "application"), "demonstrated")
        self.assertEqual(level(resat, mastery.load_policy(), "application"), "emerging")
        self.assertEqual(level([att("H1", True, "sure", 2)], old, "advanced"), "demonstrated")
        self.assertEqual(level([att("H1", True, "sure", 2)], mastery.load_policy(), "advanced"), "emerging")

    def test_repeats_never_count_twice(self):
        # One item answered sure-correct on five separate days plus a second item once: the spread must come from
        # different questions, so it is the gap between the FIRST sure-correct answers of M1 and M2.
        many = [att("M1", True, "sure", d) for d in (1, 2, 3, 4, 5)] + [att("M2", True, "sure", 5)]
        self.assertEqual(state(many)["application"]["level"], "emerging", "M1 and M2 first answered the same day")
        spaced = [att("M1", True, "sure", 5), att("M2", True, "sure", 2)]
        self.assertEqual(state(spaced)["application"]["level"], "demonstrated")
        # Missing an item and re-answering it later never manufactures spacing (no incentive to miss on purpose).
        rerun = [att("M1", True, "sure", 5), att("M2", True, "sure", 5), att("M2", False, "sure", 2),
                 att("M2", True, "sure", 1)]
        self.assertEqual(state(rerun)["application"]["level"], "emerging")
        self.assertEqual(mastery.concept_mastery(BANK, rerun, (), NOW, policy=v1_policy(), compatibility={})
                         ["X-C1"]["application"]["level"], "demonstrated", "v1 accepted it")
        for conf in ("guess", "unsure", None):
            self.assertEqual(state([att("M1", True, conf, 5), att("M2", True, conf, 2)])["application"]["level"],
                             "emerging", conf)

    def test_v2_is_never_less_conservative_than_v1(self):
        """Reinterpretation check: on random histories, v2 is demonstrated/at_risk only where v1 says the same.
        (Compares v1 with v2 as before; since v3 the current file needs policy_v2 applied to reproduce v2. The v3
        difference is checked by FoundationalImplicationTests.)"""
        import random
        rng = random.Random(701)
        old, new = v1_policy(), v2_policy()
        ids = ["E1", "E2", "M1", "M2", "H1", "H2"]
        checked = 0
        for _ in range(400):
            hist = [att(rng.choice(ids), rng.random() < 0.7, rng.choice(["sure", "sure", "unsure", "guess", None]),
                        rng.uniform(0, 90)) for _ in range(rng.randint(1, 12))]
            a = mastery.concept_mastery(BANK, hist, (), NOW, policy=old, compatibility={})["X-C1"]
            b = mastery.concept_mastery(BANK, hist, (), NOW, policy=new, compatibility={})["X-C1"]
            for dim in mastery.CORE:
                if b[dim]["level"] in {"demonstrated", "at_risk"}:
                    self.assertEqual(b[dim]["level"], a[dim]["level"], (hist, dim))
                    checked += 1
            order = (None,) + mastery.CORE
            self.assertLessEqual(order.index(b["stage"]), order.index(a["stage"]), hist)
        self.assertGreater(checked, 20)

    def test_unreviewed_pbqs_never_count_and_malformed_pbq_fields_do_not_crash(self):
        pbq = {"record_type": "pbq_attempt", "pbq_id": "PBQ-X", "concept_ids": ["X-C1"], "fraction": 0.9,
               "timestamp": (NOW - timedelta(days=1)).isoformat(), "confidence": "sure", "mode": "practice"}
        run = lambda recs, skip=(): mastery.concept_mastery(BANK, [att("E1", True, "sure", 2)], recs, NOW,
                                                            compatibility={}, unreviewed_pbqs=skip,
                                                            policy=POLICY_V5, pbqs=STUB_PBQS)["X-C1"]["pbq"]
        self.assertEqual(run([pbq])["level"], "demonstrated")
        self.assertEqual(run([pbq], {"PBQ-X"})["level"], "none", "an unreviewed PBQ is not evidence")
        self.assertEqual(mastery.unreviewed_pbq_ids() & {"PBQ-X"}, set(), "unknown IDs carry no review information")
        odd = [dict(pbq, pbq_id=["PBQ-X"]), dict(pbq, mode=["x"], confidence=["sure"], pbq_id="PBQ-Y")]
        # FV-02: never a crash; round 13 (owner Q1): list-valued fields make the record malformed (rejected, no PBQ
        # evidence), never silently reinterpreted as "missing"
        out = mastery.concept_mastery(BANK, [att("E1", True, "sure", 2)], odd, NOW, compatibility={},
                                      policy=POLICY_V5, pbqs=STUB_PBQS).get("X-C1", {}).get("pbq", {"level": "none"})
        self.assertEqual(out["level"], "none")

    def test_list_valued_confidence_or_answer_is_missing_not_a_crash(self):
        hist = [dict(att("M1", False, "sure", 3), confidence=["sure"], answer=[2]),
                dict(att("M1", False, "sure", 2), answer={"a": 1}), att("M2", True, "sure", 1)]
        snapshot = [dict(h) for h in hist]
        s = state(hist)
        # round 13 (owner Q1): the list / dict-valued rows are malformed: rejected (never evidence), still no crash
        self.assertEqual([e["confidence"] for e in s["application"]["evidence"]], ["sure"])
        self.assertEqual(hist, snapshot, "history is never mutated")


class FoundationalImplicationTests(unittest.TestCase):
    """Policy v3 (2026-11-08): no live concept has 2 reviewed foundational-tier items, so foundational could never be
    demonstrated under v2; a demonstrated higher core dimension now implies it (own evidence still wins)."""

    def level(self, hist, policy=None):
        return mastery.concept_mastery(BANK, hist, (), NOW, policy=policy, compatibility={})["X-C1"]

    def test_policy_records_the_implication_and_v2_reproduction(self):
        p = mastery.load_policy()
        self.assertEqual(p["foundational_implied_by"], ["understanding", "application", "advanced"])
        self.assertEqual(p["policy_v2"]["policy_version"], 2)
        self.assertEqual(p["policy_v2"]["foundational_implied_by"], [])
        self.assertEqual(p["previous_policy"]["foundational_implied_by"], [])
        self.assertEqual(p["demonstrated_min_distinct_questions"], {d: 2 for d in mastery.CORE}, "thresholds unchanged")

    def test_demonstrated_higher_dimension_implies_foundational(self):
        spaced = [att("M1", True, "sure", 5), att("M2", True, "sure", 2)]
        s = self.level(spaced)
        self.assertEqual(s["application"]["level"], "demonstrated")
        self.assertEqual((s["foundational"]["level"], s["foundational"]["basis"], s["foundational"]["implied_by"]),
                         ("demonstrated", "implied", ["application"]))
        self.assertEqual(s["foundational"]["evidence"], [], "own evidence is reported as it is")
        self.assertIn("implied by application", s["explanation"])
        self.assertEqual(s["stage"], "application", "stage unchanged")
        self.assertEqual(self.level(spaced, v2_policy())["foundational"]["level"], "none", "v2 had no implication")

    def test_no_implication_without_a_demonstrated_higher_dimension(self):
        for hist in ([att("M1", True, "sure", 5)],  # one item only
                     [att("M1", True, "sure", 5), att("M2", True, "sure", 5)],  # not spaced
                     [att("M1", True, "guess", 5), att("M2", True, "unsure", 2)],  # not sure
                     [att("H1", True, "sure", 5)]):
            with self.subTest(hist=hist):
                s = self.level(hist)
                self.assertNotIn(s["foundational"]["level"], {"demonstrated", "at_risk"})
                self.assertEqual(s["foundational"]["basis"], "own")

    def test_own_foundational_miss_after_the_implying_evidence_is_at_risk(self):
        hist = [att("M1", True, "sure", 5), att("M2", True, "sure", 2), att("E1", False, "sure", 1)]
        f = self.level(hist)["foundational"]
        self.assertEqual((f["level"], f["basis"]), ("at_risk", "implied"))
        earlier_miss = [att("E1", False, "sure", 6), att("M1", True, "sure", 5), att("M2", True, "sure", 2)]
        self.assertEqual(self.level(earlier_miss)["foundational"]["level"], "demonstrated")

    def test_at_risk_higher_dimension_gives_at_risk_foundational(self):
        hist = [att("M1", True, "sure", 5), att("M2", True, "sure", 3), att("M1", False, "sure", 1)]
        s = self.level(hist)
        self.assertEqual(s["application"]["level"], "at_risk")
        self.assertEqual((s["foundational"]["level"], s["foundational"]["basis"]), ("at_risk", "implied"))

    def test_v3_differs_from_v2_only_in_implied_foundational(self):
        import random
        rng = random.Random(703)
        ids = ["E1", "E2", "M1", "M2", "H1", "H2"]
        implied = 0
        for _ in range(400):
            hist = [att(rng.choice(ids), rng.random() < 0.7, rng.choice(["sure", "sure", "unsure", "guess", None]),
                        rng.uniform(0, 90)) for _ in range(rng.randint(1, 12))]
            a, b = self.level(hist, v2_policy()), self.level(hist, v3_policy())  # v4 vs v3: acceptance-review tests
            for dim in mastery.CORE[1:] + ("retention", "pbq", "calibration"):
                self.assertEqual(a[dim]["level"], b[dim]["level"], (hist, dim))
            self.assertEqual(a["stage"], b["stage"], hist)
            if a["foundational"]["level"] != b["foundational"]["level"]:
                implied += 1
                self.assertEqual(b["foundational"]["basis"], "implied", hist)
                self.assertTrue(any(b[d]["level"] in {"demonstrated", "at_risk"} for d in b["foundational"]["implied_by"]))
            else:
                self.assertEqual(b["foundational"]["basis"], "own", hist) if a["foundational"]["level"] in \
                    {"demonstrated", "at_risk"} else None
        self.assertGreater(implied, 10)


if __name__ == "__main__":
    unittest.main()
