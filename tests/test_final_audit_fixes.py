"""Final release audit FA-02..FA-05 regression tests (docs/completion/mastery-repair/final-audit.md, 2026-11-08).

Each FA-02/FA-03 test reproduces the audit claim under the policy v6 reproduction (policy_v6 in the policy file) and
checks the v7 fix; the FA-04/FA-05 tests fail on the pre-fix code (see engine-notes.md section 12)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from datetime import timedelta
import random
import unittest

from security_plus_engine import adaptive_session as session, mastery, pbq, readiness
from tests.test_codex_fixes import NOW, Q, att, master

POLICY = mastery.load_policy()
V6 = {**POLICY, **{k: v for k, v in POLICY["policy_v6"].items() if k in POLICY}}
RANK = {"none": 0, "emerging": 1, "at_risk": 2, "demonstrated": 3}


def real(pbq_id):
    return next(p for p in pbq.load_pbqs() if p["pbq_id"] == pbq_id)


def attempt(item, responses, conf="sure", hours_ago=1):
    return pbq.create_pbq_attempt(item, pbq.grade(item, responses), conf,
                                  timestamp=(NOW - timedelta(hours=hours_ago)).isoformat())


# --------------------------------------------------------------------------- FA-02 omission is not evidence

class FA02OmissionNeverPositiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from security_plus_engine.main import QUESTIONS
        cls.questions = QUESTIONS
        cls.item = real("PBQ-0007")
        levels = mastery.load_evidence_levels()
        cls.mcq = next(q for q in QUESTIONS if q.concept_id == "4.3-C17" and q.purpose == "assessment"
                       and not getattr(q, "retired", False)
                       and (q.content_review or {}).get("status") in mastery.VALIDATED
                       and mastery.dimension_for(q, POLICY, levels) == "application")

    def state(self, records, policy=None):
        hist = [{"question_id": self.mcq.question_id, "concept_id": self.mcq.concept_id, "correct": True,
                 "confidence": "sure", "answer": self.mcq.correct_answer,
                 "timestamp": (NOW - timedelta(days=3)).isoformat()}]
        return mastery.concept_mastery(self.questions, hist, records, NOW, policy=policy)["4.3-C17"]

    def test_audit_repro_zero_score_pbq_plus_one_mcq_is_not_demonstrated(self):
        """PBQ-0007 with only the wrong choice "ticket" picked (T2 scores 0, T1 blank), "sure", + one MCQ."""
        rec = attempt(self.item, {"T2": ["ticket"]})
        self.assertEqual(rec["task_scores"]["T2"][:2], [0.0, 3])
        self.assertIs(rec["item_results"]["T2"]["cvss"], True, "cvss was merely left unselected")
        self.assertEqual(self.state([rec], V6)["application"]["level"], "demonstrated", "v6: the audit's hole")
        s = self.state([rec])
        self.assertEqual(s["application"]["level"], "emerging", "v7: the MCQ alone")
        self.assertNotIn("PBQ-0007", [e["question_id"] for e in s["application"]["evidence"]])

    def test_omission_is_neutral_a_selected_distractor_is_a_miss(self):
        blank_ish = mastery.pbq_subitem_results(attempt(self.item, {"T2": ["ticket"]}), mastery.load_subitem_map(),
                                                self.item)
        self.assertNotIn("application", blank_ish.get("4.3-C17", {}), "unselected cvss: no evidence at all")
        self.assertEqual(blank_ish["4.3-C29"], {"application": [False]}, "rescan not selected: a miss")
        picked = mastery.pbq_subitem_results(attempt(self.item, {"T2": ["rescan", "retest", "cvss"]}),
                                             mastery.load_subitem_map(), self.item)
        self.assertEqual(picked["4.3-C17"]["application"], [False], "the distractor was selected: still a miss")
        self.assertEqual(picked["4.3-C29"], {"application": [True]}, "a selected correct choice in a scored task")

    def test_select_everything_gives_no_positive_evidence(self):
        every = [c["id"] for c in next(t for t in self.item["tasks"] if t["task_id"] == "T2")["choices"]]
        rec = attempt(self.item, {"T2": every})
        self.assertEqual(rec["task_scores"]["T2"][0], 0.0)
        res = mastery.pbq_subitem_results(rec, mastery.load_subitem_map(), self.item)
        self.assertNotIn("4.3-C29", res, "rescan 'right' only inside a 0-score select-all task: neutral")
        self.assertEqual(res["4.3-C17"]["application"], [False])
        self.assertEqual(mastery.pbq_subitem_results(rec, mastery.load_subitem_map(), self.item, V6)["4.3-C29"],
                         {"application": [True]}, "v6 credited it")

    def test_rule_table_deny_everything_gives_no_positive_evidence(self):
        item = real("PBQ-0001")
        task = next(t for t in item["tasks"] if t["kind"] == "rule_table")
        sub = mastery.load_subitem_map()
        deny_all = [{"action": "deny", "source": "any", "destination": "any", "service": "any"}]
        rec = attempt(item, {task["task_id"]: deny_all})
        self.assertEqual(rec["task_scores"][task["task_id"]][0], 0)
        res = mastery.pbq_subitem_results(rec, {item["pbq_id"]: {task["task_id"]: sub[item["pbq_id"]][task["task_id"]]}},
                                          item)
        self.assertFalse(any(any(v) for levels in res.values() for v in levels.values()), res)
        old = mastery.pbq_subitem_results(rec, {item["pbq_id"]: {task["task_id"]: sub[item["pbq_id"]][task["task_id"]]}},
                                          item, V6)
        self.assertTrue(any(any(v) for levels in old.values() for v in levels.values()), "v6 credited deny flows")
        ref = attempt(item, {task["task_id"]: task["reference_solution"]})
        good = mastery.pbq_subitem_results(ref, {item["pbq_id"]: {task["task_id"]: sub[item["pbq_id"]][task["task_id"]]}},
                                           item)
        self.assertTrue(good and all(all(v) for levels in good.values() for v in levels.values()),
                        "the reference rule base still credits the concepts of its required allow flows")

    def test_order_scoring_zero_gives_no_positive_evidence(self):
        item = {"pbq_id": "PB-O", "difficulty": "medium", "content_review": {"status": "independent_agent_reviewed"},
                "concept_ids": ["O-C1"], "objective_ids": ["1.1"], "debrief": "d",
                "tasks": [{"task_id": "T", "kind": "order", "points": 2, "explanation": "e",
                           "items": [{"id": i, "label": i} for i in "xyz"], "solution": ["x", "y", "z"]}]}
        sub = mastery.normalize_subitem_map({"PB-O": {"T": {"y": {"concepts": ["O-C1"], "level": "application"}}}})
        reverse = attempt(item, {"T": ["z", "y", "x"]})  # Kendall score 0; y lands at its position by chance
        self.assertIs(reverse["item_results"]["T"]["y"], True)
        self.assertEqual(mastery.pbq_subitem_results(reverse, sub, item), {})
        right = attempt(item, {"T": ["x", "y", "z"]})
        self.assertEqual(mastery.pbq_subitem_results(right, sub, item), {"O-C1": {"application": [True]}})

    def test_reachability_ignores_omission_subitems(self):
        item = {"pbq_id": "PB-M", "difficulty": "medium", "content_review": {"status": "independent_agent_reviewed"},
                "concept_ids": ["M-C1"], "objective_ids": ["1.1"], "debrief": "d",
                "tasks": [{"task_id": "T", "kind": "multi_select", "points": 2, "solution": ["a"],
                           "choices": [{"id": "a", "label": "a"}, {"id": "b", "label": "b"}],
                           "explanations": {"a": "e", "b": "e"}}]}
        sub = mastery.normalize_subitem_map({"PB-M": {"T": {"b": {"concepts": ["M-C1"], "level": "application"}}}})
        bank = [Q("M1", "M-C1")]
        empty = {"items": {}, "concepts": {}}
        self.assertEqual(mastery.reachability(bank, V6, empty, [item], {}, sub)["M-C1"]["application"]["pbq_items"], 1)
        self.assertEqual(mastery.reachability(bank, None, empty, [item], {}, sub)["M-C1"]["application"]["pbq_items"], 0)
        rec = attempt(item, {"T": ["a"]})
        s = master(bank, [], [rec], pbqs=[item], subitems=sub)
        self.assertNotIn("M-C1", s, "a fully correct task: the unselected distractor is still not evidence")

    def test_installed_bank_stays_complete(self):
        reach = mastery.reachability(self.questions)
        self.assertEqual(mastery.intended_summary(reach)["complete_concepts"], len(reach))


# --------------------------------------------------------------------------- FA-03 revealed repeats

class FA03RevealedRepeatTests(unittest.TestCase):
    A, B, C = Q("RA", "R-C1"), Q("RB", "R-C1"), Q("RC", "R-C1")

    def level(self, hist, policy=None, exposures=None):
        return master([self.A, self.B, self.C], hist, policy=policy, exposures=exposures)["R-C1"]["application"]["level"]

    def test_audit_repro_answer_minutes_after_own_miss_is_not_evidence(self):
        """Q2593 wrong, Q2593 sure-correct 1 minute later, Q3140 sure-correct 13 h later (real items)."""
        from security_plus_engine.main import QUESTIONS
        by = {q.question_id: q for q in QUESTIONS}
        a, b = by["Q2593"], by["Q3140"]
        t0 = NOW - timedelta(days=2)
        hist = [att(a, False, "unsure", at=t0), att(a, at=t0 + timedelta(minutes=1)),
                att(b, at=t0 + timedelta(hours=13))]
        dim = mastery.dimension_for(a, POLICY)
        self.assertEqual(dim, mastery.dimension_for(b, POLICY))
        old = mastery.concept_mastery(QUESTIONS, hist, (), NOW, policy=V6)[a.concept_id][dim]["level"]
        self.assertEqual(old, "demonstrated", "v6: the audit's hole")
        new = mastery.concept_mastery(QUESTIONS, hist, (), NOW)[a.concept_id][dim]
        self.assertEqual(new["level"], "emerging")
        self.assertEqual([e["question_id"] for e in new["evidence"] if e["correct"]], ["Q3140"])

    def test_first_exposures_unaffected_and_delayed_retrieval_counts(self):
        t0 = NOW - timedelta(days=20)
        self.assertEqual(self.level([att(self.A, at=t0), att(self.B, at=t0 + timedelta(hours=13))]), "demonstrated")
        missed = [att(self.A, False, "unsure", at=t0), att(self.A, at=t0 + timedelta(minutes=10)),
                  att(self.B, at=t0 + timedelta(hours=13))]
        self.assertEqual(self.level(missed), "emerging")
        self.assertEqual(self.level(missed + [att(self.A, at=t0 + timedelta(days=8))]), "demonstrated",
                         "A answered again 8 days after its last exposure is genuine retrieval")
        self.assertEqual(self.level(missed + [att(self.A, at=t0 + timedelta(days=3)),
                                              att(self.A, at=t0 + timedelta(days=8))]), "emerging",
                         "a re-exposure on day 3 restarts the gap")

    def test_mock_and_provisional_reveals_count_too(self):
        t0 = NOW - timedelta(days=20)
        later = [att(self.A, at=t0 + timedelta(days=5)), att(self.B, at=t0 + timedelta(days=5, hours=13))]
        self.assertEqual(self.level(later), "demonstrated")
        self.assertEqual(self.level(later, exposures={"RA": [t0 + timedelta(days=4)]}), "emerging", "mock showing")
        self.assertEqual(self.level([att(self.A, at=t0 + timedelta(days=4), provisional=True)] + later), "emerging",
                         "provisional reveal")

    def test_repeat_does_not_erase_earlier_evidence(self):
        t0 = NOW - timedelta(days=20)
        hist = [att(self.A, at=t0), att(self.B, at=t0 + timedelta(hours=13)), att(self.A, at=t0 + timedelta(days=1))]
        self.assertEqual(self.level(hist), "demonstrated")

    def test_retention_ignores_revealed_repeats(self):
        t0 = NOW - timedelta(days=20)
        hist = [att(self.A, at=t0), att(self.B, at=t0 + timedelta(days=6)), att(self.B, at=t0 + timedelta(days=8))]
        s = master([self.A, self.B, self.C], hist)["R-C1"]
        self.assertEqual(s["retention"]["level"], "none", "B re-answered 2 days after its own reveal")
        s6 = master([self.A, self.B, self.C], hist, policy=V6)["R-C1"]
        self.assertEqual(s6["retention"]["level"], "demonstrated")

    def test_v7_is_only_more_conservative_than_v6(self):
        rng = random.Random(709)
        items = [self.A, self.B, self.C]
        changed = 0
        for _ in range(300):
            hist = [att(rng.choice(items), rng.random() < 0.75, rng.choice(["sure", "sure", "sure", "unsure", "guess"]),
                        at=NOW - timedelta(hours=rng.uniform(0, 24 * 40))) for _ in range(rng.randint(1, 10))]
            new, old = master(items, hist).get("R-C1"), master(items, hist, policy=V6).get("R-C1")
            if old is None:
                continue
            for dim in mastery.CORE + ("retention",):
                a, b = (new or {}).get(dim, {}).get("level", "none"), old[dim]["level"]
                changed += a != b
                self.assertLessEqual(RANK[a], RANK[b], (dim, hist))
        self.assertGreater(changed, 0)

    def test_spacing_hold_ignores_revealed_repeats(self):
        t0 = NOW - timedelta(minutes=30)
        hist = [att(self.A, False, "unsure", at=t0), att(self.A, at=t0 + timedelta(minutes=10))]
        self.assertFalse(mastery.spacing_holds([self.A, self.B], hist, NOW)(self.B),
                         "A's re-answer is not evidence, so B is not spent by being served now")
        self.assertTrue(mastery.spacing_holds([self.A, self.B], hist, NOW, policy=V6)(self.B))


# --------------------------------------------------------------------------- FA-04 majority-guess mocks

class FA04GuessMajorityMockTests(unittest.TestCase):
    def test_all_guess_mock_never_qualifies_minority_guess_still_does(self):
        from tests.test_b3_readiness import control, verdict
        hist, pbqs, mocks = control()
        guessed = dict(mocks[0], items=[dict(i, confidence="guess") for i in mocks[0]["items"]])
        first = verdict(hist, pbqs, [guessed] + mocks[1:])["mock_exams"]["results"][0]
        self.assertFalse(first["qualifying"])
        self.assertIn("guess_majority", first["rejected"])
        self.assertEqual(first["guess_share"], 100.0)
        n = len(mocks[0]["items"])
        some = dict(mocks[0], items=[dict(i, confidence="guess") if k < n * 0.4 else i
                                     for k, i in enumerate(mocks[0]["items"])])
        row = verdict(hist, pbqs, [some] + mocks[1:])["mock_exams"]["results"][0]
        self.assertNotIn("guess_majority", row["rejected"])
        self.assertTrue(row["qualifying"], row["rejected"])
        self.assertTrue(row["guess_heavy"], "RM-09 still flags it")
        self.assertEqual(readiness.THRESHOLDS["mock_max_guess_share"], 50.0)

    def test_three_all_guess_mocks_cannot_reach_the_top_verdict(self):
        from tests.test_b3_readiness import control, verdict
        hist, pbqs, mocks = control()
        guessed = [dict(m, items=[dict(i, confidence="guess") for i in m["items"]]) for m in mocks]
        report = verdict(hist, pbqs, guessed)
        self.assertEqual(report["mock_exams"]["qualifying_count"], 0)
        self.assertNotEqual(report["verdict"], readiness.TOP_VERDICT)


# --------------------------------------------------------------------------- FA-05 explicit spacing reason

class FA05SpacingReasonTests(unittest.TestCase):
    A, B = Q("HA", "H-C1"), Q("HB", "H-C1")

    def test_empty_step_says_items_are_held_and_until_when(self):
        t = NOW - timedelta(minutes=1)
        step = session.start([self.A, self.B], [att(self.A, at=t)], (), NOW)
        self.assertEqual(step.kind, "none")
        self.assertIsNone(step.question_id)
        self.assertIn("all remaining items are held for spacing until", step.explanation)
        release = t + timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        self.assertIn(release.isoformat(timespec="minutes"), step.explanation)
        self.assertEqual(step.decision["reason"], "spacing_hold")
        self.assertEqual(step.decision["release_at"], release.isoformat())

    def test_a_guarded_item_no_longer_hides_the_concepts_other_servable_items(self):
        """Audit: when _rescue_guard skipped the item sourcing chose, the concept's other (unguarded) seen items were
        skipped too and start() returned an unexplained "none". Second pass only (no unseen items, nothing due):
        A (application, emerging, last shown 3 days ago) is guarded and is the least recently seen medium item; C1/C2
        (understanding, demonstrated) are not guarded and must be served instead."""
        a = Q("GA", "G-C1")
        c1, c2 = Q("GC1", "G-C1", question_type="MCQ"), Q("GC2", "G-C1", question_type="MCQ")
        d = lambda days: NOW - timedelta(days=days)  # noqa: E731
        hist = sorted([att(a, at=d(6)), att(a, at=d(5)), att(a, at=d(3)),
                       att(c1, at=d(6.5)), att(c1, at=d(5.5)), att(c1, at=d(2.5)),
                       att(c2, at=d(5.9)), att(c2, at=d(4.9)), att(c2, at=d(2)),
                       att(c2, at=d(0.1), source="review")], key=lambda r: r["timestamp"])
        # the last attempt was a review, so start() alternates to new material instead of the due review of GA
        state = mastery.concept_mastery([a, c1, c2], hist, (), NOW, compatibility={})["G-C1"]
        self.assertEqual((state["application"]["level"], state["understanding"]["level"]), ("emerging", "demonstrated"))
        step = session.start([a, c1, c2], hist, (), NOW)
        self.assertEqual(step.question_id, "GC1", step.explanation)

    def test_no_concepts_message_unchanged(self):
        step = session.start([self.A], [], (), NOW, exclude={"H-C1"})
        self.assertEqual(step.explanation, "no concepts left in scope")


if __name__ == "__main__":
    unittest.main()
