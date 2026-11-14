"""Mastery policy v5: reviewed evidence levels, PBQ core evidence, intended levels (synthetic data only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from security_plus_engine import mastery, question_bank

NOW = datetime(2026, 11, 8, 12, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]
REVIEWED = {"status": "independent_agent_reviewed"}


@dataclass
class Q:
    question_id: str
    concept_id: str
    difficulty: str = "medium"
    question_type: str = "scenario"  # label says "application" for every item unless a reviewed level overrides it
    purpose: str = "assessment"
    content_review: dict = field(default_factory=lambda: dict(REVIEWED))
    retired: bool = False


CID = "Z-C1"
LEVELS = {"policy": "synthetic", "items": {
    "F1": {"level": "foundational", "reviewer": "r", "batch": "b"},
    "F2": {"level": "foundational", "reviewer": "r", "batch": "b"},
    "U1": {"level": "understanding", "reviewer": "r", "batch": "b"},
    "U2": {"level": "understanding", "reviewer": "r", "batch": "b"}},
    "concepts": {CID: {"advanced_applicable": True, "reviewer": "r", "reason": "multi-constraint decisions"}}}
# F = foundational, U = understanding, P = application, H = advanced (reviewed levels contradict every label).
BANK = [Q("F1", CID, "medium"), Q("F2", CID, "medium"), Q("U1", CID, "medium"), Q("U2", CID, "medium"),
        Q("P1", CID, "easy"), Q("P2", CID, "easy"), Q("H1", CID, "easy"), Q("H2", CID, "easy"),
        Q("L1", CID, "medium"), Q("L2", CID, "medium")]
LEVELS["items"].update({
    "P1": {"level": "application", "reviewer": "r", "batch": "b"},
    "P2": {"level": "application", "reviewer": "r", "batch": "b"},
    "H1": {"level": "advanced", "reviewer": "r", "batch": "b"},
    "H2": {"level": "advanced", "reviewer": "r", "batch": "b"}})
# L1/L2 have no reviewed level: label fallback (medium-scenario -> application).


def att(qid, correct=True, conf="sure", hours_ago=48, bank=BANK):
    q = next(q for q in bank if q.question_id == qid)
    return {"question_id": qid, "concept_id": q.concept_id, "correct": correct, "confidence": conf,
            "answer": 1 if correct else 2, "timestamp": (NOW - timedelta(hours=hours_ago)).isoformat()}


def pbq_rec(pid, scores, conf="sure", hours_ago=30):
    got = sum(s[0] for s in scores.values())
    total = sum(s[1] for s in scores.values())
    return {"record_type": "pbq_attempt", "pbq_id": pid, "concept_ids": [CID], "fraction": got / total,
            "confidence": conf, "mode": "practice", "timestamp": (NOW - timedelta(hours=hours_ago)).isoformat(),
            "task_scores": {k: [v[0], v[1], "x"] for k, v in scores.items()}}


PBQS = [
    {"pbq_id": "PB-MED", "difficulty": "medium", "content_review": REVIEWED,
     "tasks": [{"task_id": "T1", "kind": "match", "points": 5}, {"task_id": "T2", "kind": "order", "points": 5}]},
    {"pbq_id": "PB-HARD", "difficulty": "hard", "content_review": REVIEWED,
     "tasks": [{"task_id": "T1", "kind": "match", "points": 4}]},
    {"pbq_id": "PB-RULE", "difficulty": "medium", "content_review": REVIEWED,
     "tasks": [{"task_id": "T1", "kind": "rule_table", "points": 6}, {"task_id": "T2", "kind": "match", "points": 4}]},
    {"pbq_id": "PB-DRAFT", "difficulty": "hard", "content_review": {"status": "agent_draft"},
     "tasks": [{"task_id": "T1", "kind": "match", "points": 4}]},
]
SUBSKILLS = {"PB-MED": {"T1": [CID], "T2": [CID]}, "PB-HARD": {"T1": [CID]},
             "PB-RULE": {"T1": [CID], "T2": [CID]}, "PB-DRAFT": {"T1": [CID]}}


def run(hist, pbq=(), levels=LEVELS, policy=None, bank=BANK, pbqs=PBQS):
    return mastery.concept_mastery(bank, hist, pbq, NOW, policy=policy, compatibility={}, subskills=SUBSKILLS,
                                   evidence_levels=levels, pbqs=pbqs)[CID]


def policy_v5():
    """Policy v6 (Codex CX-1..CX-4) replaced the v5 task-level PBQ rule; policy_v5 reproduces v5 for these tests."""
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p["policy_v5"].items() if k in p}}


def policy_v4():
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p["policy_v4"].items() if k in p}}


class PolicyFileTests(unittest.TestCase):
    def test_v5_flags_and_thresholds_not_lowered(self):
        p = mastery.load_policy()
        self.assertEqual(p["policy_version"], 7)  # final audit FA-02/FA-03 (intended); v5 kept as policy_v5
        self.assertIs(p["use_evidence_levels"], True)
        self.assertIs(p["pbq_core_evidence"], True)
        self.assertEqual(p["demonstrated_min_distinct_questions"], {d: 2 for d in mastery.CORE})
        self.assertEqual(p["demonstrated_min_spacing_hours"], 12)
        self.assertEqual(p["demonstrated_requires_confidence"], "sure")
        self.assertIs(p["at_risk_clear_requires_new_evidence"], True)
        self.assertEqual((p["pbq_advanced_task_kinds"], p["pbq_advanced_min_task_points"]), (["rule_table", "order"], 6))
        for rec in ("policy_v4", "policy_v3", "policy_v2", "previous_policy"):
            self.assertIs(p[rec]["use_evidence_levels"], False, rec)
            self.assertIs(p[rec]["pbq_core_evidence"], False, rec)

    def test_generated_doc_documents_v5(self):
        doc = (ROOT / "docs" / "adaptive-policy.md").read_text(encoding="utf-8")
        self.assertIn("Mastery evidence policy v7", doc)  # heading follows policy_version
        self.assertIn("Policy v5 (mastery repair", doc)  # the v5 section is kept
        self.assertIn("advanced_applicable", doc)


class EvidenceLevelTests(unittest.TestCase):
    def test_each_intended_level_attainable_with_distinct_spaced_sure_evidence(self):
        for a, b, dim in (("F1", "F2", "foundational"), ("U1", "U2", "understanding"),
                          ("P1", "P2", "application"), ("H1", "H2", "advanced")):
            s = run([att(a, hours_ago=60), att(b, hours_ago=40)])
            self.assertEqual(s[dim]["level"], "demonstrated", dim)
        s = run([att(q, hours_ago=h) for q, h in (("F1", 90), ("F2", 70), ("U1", 60), ("U2", 40), ("P1", 39),
                                                 ("P2", 20), ("H1", 19), ("H2", 2))])
        self.assertTrue(s["intended_demonstrated"])
        self.assertEqual(s["stage"], "advanced")

    def test_reviewed_level_overrides_the_label(self):
        p = mastery.load_policy()
        self.assertEqual(mastery.dimension_for(BANK[0], p, LEVELS), "foundational")  # label: medium-scenario
        self.assertEqual(mastery.dimension_for(BANK[0], policy_v4(), LEVELS), "application")
        self.assertEqual(mastery.dimension_basis(BANK[0], p, LEVELS), "evidence_level")
        self.assertEqual(mastery.dimension_basis(BANK[8], p, LEVELS), "label_fallback")

    def test_not_attainable_by_repeats_guesses_unsure_one_item_or_unspaced(self):
        cases = {
            "repeat": [att("U1", hours_ago=60), att("U1", hours_ago=30), att("U1", hours_ago=2)],
            "guess": [att("U1", hours_ago=60), att("U2", conf="guess", hours_ago=30)],
            "unsure": [att("U1", hours_ago=60), att("U2", conf="unsure", hours_ago=30)],
            "one item": [att("U1", hours_ago=60)],
            "unspaced": [att("U1", hours_ago=10), att("U2", hours_ago=9)],
        }
        for name, hist in cases.items():
            self.assertEqual(run(hist)["understanding"]["level"], "emerging", name)

    def test_fresh_evidence_rule_kept(self):
        hist = [att("U1", hours_ago=60), att("U2", hours_ago=40), att("U2", False, hours_ago=20),
                att("U2", hours_ago=19)]
        self.assertEqual(run(hist)["understanding"]["level"], "at_risk", "re-answering the missed item clears nothing")
        # Policy v7 (FA-03, intended): U1 was answered 59 h before, so its re-answer is not fresh and clears nothing;
        # with U1 first answered 9 days earlier the same re-answer is fresh and clears the miss.
        self.assertEqual(run(hist + [att("U1", hours_ago=1)])["understanding"]["level"], "at_risk")
        old_u1 = [att("U1", hours_ago=24 * 9)] + hist[1:]
        self.assertEqual(run(old_u1 + [att("U1", hours_ago=1)])["understanding"]["level"], "demonstrated")

    def test_retired_and_unreviewed_items_never_count_even_with_a_level(self):
        bank = [Q("U1", CID), Q("U2", CID, content_review={"status": "agent_draft"})]
        s = run([att("U1", hours_ago=60, bank=bank), att("U2", hours_ago=40, bank=bank)], bank=bank)
        self.assertEqual(s["understanding"]["level"], "emerging")
        r = mastery.reachability([Q("U1", CID), Q("U2", CID, retired=True)], None, LEVELS, [], {})
        self.assertEqual(r[CID]["understanding"]["reviewed_items"], 1)
        self.assertFalse(r[CID]["understanding"]["reachable"])

    def test_foundational_implied_by_higher_reviewed_level(self):
        s = run([att("U1", hours_ago=60), att("U2", hours_ago=40)])
        self.assertEqual((s["foundational"]["level"], s["foundational"]["basis"]), ("demonstrated", "implied"))

    def test_fallback_for_items_without_a_level_is_counted(self):
        s = run([att("L1", hours_ago=60), att("L2", hours_ago=40)])
        self.assertEqual(s["application"]["level"], "demonstrated", "label fallback: medium scenario")
        r = mastery.reachability(BANK, None, LEVELS, [], {})[CID]
        self.assertEqual(r["application"]["fallback_items"], 2)
        self.assertEqual(r["application"]["mcq_items"], 4)
        self.assertEqual(r["understanding"]["fallback_items"], 0)
        self.assertEqual(mastery.intended_summary(mastery.reachability(BANK, None, LEVELS, [], {}))["fallback_items"], 2)

    def test_v4_reproduction_ignores_levels_and_pbqs(self):
        s = run([att("U1", hours_ago=60), att("U2", hours_ago=40)], policy=policy_v4())
        self.assertEqual(s["application"]["level"], "demonstrated", "v4: medium scenarios are application")
        self.assertEqual(s["understanding"]["level"], "none")
        s = run([att("P1", hours_ago=60)], [pbq_rec("PB-HARD", {"T1": (4, 4)})], policy=policy_v4())
        self.assertNotIn("pbq", {e.get("source") for e in s["application"]["evidence"]})

    def test_missing_file_means_every_item_falls_back(self):
        empty = mastery.load_evidence_levels(Path(tempfile.gettempdir()) / "no-such-evidence-levels.json")
        self.assertEqual((empty["items"], empty["concepts"], empty["present"]), ({}, {}, False))
        r = mastery.reachability(BANK, None, empty, [], {})[CID]
        self.assertEqual((r["application"]["fallback_items"], r["understanding"]["fallback_items"]), (6, 4),
                         "labels: medium scenario -> application, easy scenario -> understanding")
        self.assertEqual(r["intended_dimensions"], ["foundational", "understanding", "application"])

    def test_loader_drops_invalid_rows_and_rejects_malformed_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "levels.json"
            path.write_text(json.dumps({"items": {"U1": {"level": "expert"}, "U2": {"level": "understanding"}},
                                        "concepts": {CID: {"advanced_applicable": "yes"}}}), encoding="utf-8")
            loaded = mastery.load_evidence_levels(path)
            self.assertEqual(set(loaded["items"]), {"U2"})
            self.assertEqual(loaded["concepts"], {})
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                mastery.load_evidence_levels(path)


class PbqEvidenceTests(unittest.TestCase):
    """The v5 task-level PBQ rule, reproduced with policy_v5 (policy v6 uses subitem evidence only:
    tests/test_codex_fixes.py)."""
    def app_dim(self, hist, pbq):
        return run(hist, pbq, policy=policy_v5())["application"]

    def test_first_sure_pbq_attempt_is_one_application_item(self):
        hist = [att("P1", hours_ago=60)]
        self.assertEqual(self.app_dim(hist, ())["level"], "emerging")
        app = self.app_dim(hist, [pbq_rec("PB-MED", {"T1": (5, 5), "T2": (4, 5)})])
        self.assertEqual(app["level"], "demonstrated")
        self.assertEqual([e["question_id"] for e in app["evidence"] if e.get("source") == "pbq"], ["PB-MED"])

    def test_one_pbq_never_gives_two_items_and_repeats_never_count(self):
        recs = [pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)}, hours_ago=60),
                pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)}, hours_ago=30),
                pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)}, hours_ago=2)]
        app = self.app_dim([], recs)
        self.assertEqual(app["level"], "emerging")
        self.assertEqual(len([e for e in app["evidence"] if e.get("source") == "pbq"]), 1)
        first_low = [pbq_rec("PB-MED", {"T1": (3, 5), "T2": (3, 5)}, hours_ago=60),
                     pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)}, hours_ago=30)]
        self.assertEqual(self.app_dim([att("P1", hours_ago=10)], first_low)["level"], "emerging",
                         "a perfect repeat after a weak first attempt is not evidence")

    def test_unsure_unreviewed_and_untasked_pbqs_never_count(self):
        hist = [att("P1", hours_ago=60)]
        unsure = pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)}, conf="unsure")
        draft = pbq_rec("PB-DRAFT", {"T1": (4, 4)})
        untasked = dict(pbq_rec("PB-HARD", {"T1": (4, 4)}), task_scores=None)
        for name, rec in (("unsure", unsure), ("draft", draft), ("no task scores", untasked)):
            self.assertEqual(self.app_dim(hist, [rec])["level"], "emerging", name)

    def test_advanced_only_for_hard_pbq_or_big_rule_table_or_order_task(self):
        def adv(rec):
            return run([att("H1", hours_ago=60)], [rec], policy=policy_v5())["advanced"]["level"]
        self.assertEqual(adv(pbq_rec("PB-HARD", {"T1": (4, 4)})), "demonstrated", "hard PBQ")
        self.assertEqual(adv(pbq_rec("PB-RULE", {"T1": (6, 6), "T2": (0, 4)})), "demonstrated",
                         "rule_table with 6 points, scored over that task only")
        self.assertEqual(adv(pbq_rec("PB-RULE", {"T1": (3, 6), "T2": (4, 4)})), "emerging",
                         "the qualifying task itself must be at the fraction")
        self.assertEqual(adv(pbq_rec("PB-MED", {"T1": (5, 5), "T2": (5, 5)})), "emerging", "order task of 5 points")

    def test_failed_first_pbq_attempt_is_a_miss(self):
        hist = [att("P1", hours_ago=60), att("P2", hours_ago=40)]
        self.assertEqual(self.app_dim(hist, ())["level"], "demonstrated")
        failed = pbq_rec("PB-MED", {"T1": (1, 5), "T2": (1, 5)}, hours_ago=10)
        self.assertEqual(self.app_dim(hist, [failed])["level"], "at_risk")
        middling = pbq_rec("PB-MED", {"T1": (3, 5), "T2": (3, 5)}, hours_ago=10)
        self.assertEqual(self.app_dim(hist, [middling])["level"], "demonstrated", "between fractions: no evidence")

    def test_reachability_counts_one_item_per_pbq(self):
        r = mastery.reachability([Q("P1", CID, "easy")], policy_v5(), LEVELS, PBQS, SUBSKILLS)[CID]
        self.assertEqual(r["application"]["pbq_items"], 3, "PB-MED, PB-HARD, PB-RULE; not the draft")
        self.assertEqual(r["application"]["mcq_items"], 1)
        self.assertEqual(r["advanced"]["pbq_items"], 2, "PB-HARD and PB-RULE")
        self.assertTrue(r["advanced"]["reachable"])
        none = mastery.reachability([Q("P1", CID, "easy")], policy_v5(), LEVELS, [PBQS[0]], SUBSKILLS)[CID]
        self.assertEqual((none["application"]["reviewed_items"], none["advanced"]["pbq_items"]), (2, 0))


class IntendedLevelTests(unittest.TestCase):
    def levels(self, flag):
        concepts = {} if flag is None else {CID: {"advanced_applicable": flag, "reviewer": "r", "reason": "x"}}
        return dict(LEVELS, concepts=concepts)

    def test_intended_dimensions_follow_advanced_applicable(self):
        bank = [q for q in BANK if q.question_id not in {"H1", "H2"}]
        for flag, intended, complete in ((True, list(mastery.CORE), False),
                                         (False, list(mastery.INTENDED_ALWAYS), True),
                                         (None, list(mastery.INTENDED_ALWAYS), True)):
            r = mastery.reachability(bank, None, self.levels(flag), [], {})[CID]
            self.assertEqual(r["intended_dimensions"], intended, flag)
            self.assertEqual(r["complete"], complete, flag)
            self.assertEqual(r["advanced"]["not_applicable"], flag is False)
            self.assertEqual(r["incomplete_dimensions"], ["advanced"] if flag else [])
        r = mastery.reachability(BANK, None, self.levels(True), [], {})[CID]
        self.assertTrue(r["complete"])

    def test_incomplete_when_an_intended_level_is_short(self):
        bank = [q for q in BANK if q.question_id != "U2"]
        r = mastery.reachability(bank, None, self.levels(False), [], {})[CID]
        self.assertEqual((r["complete"], r["incomplete_dimensions"]), (False, ["understanding"]))

    def test_not_applicable_advanced_is_not_penalised(self):
        bank = [q for q in BANK if q.question_id not in {"H1", "H2"}]
        hist = [att(q, hours_ago=h) for q, h in (("U1", 90), ("U2", 70), ("P1", 60), ("P2", 40))]
        s = mastery.concept_mastery(bank, hist, (), NOW, compatibility={}, subskills={},
                                    evidence_levels=self.levels(False), pbqs=[])[CID]
        self.assertTrue(s["intended_demonstrated"])
        self.assertTrue(s["intended_complete"])
        self.assertFalse(s["advanced"]["intended"])
        self.assertEqual(s["stage"], "application")
        flagged = mastery.concept_mastery(bank, hist, (), NOW, compatibility={}, subskills={},
                                          evidence_levels=self.levels(True), pbqs=[])[CID]
        self.assertFalse(flagged["intended_demonstrated"])
        self.assertFalse(flagged["intended_complete"])

    def test_ui_text_for_not_applicable_advanced(self):
        try:
            from security_plus_engine import web_app
        except ImportError:
            self.skipTest("streamlit not installed in this interpreter")
        row = mastery.reachability([Q("P1", CID)], None, self.levels(False), [], {})[CID]["advanced"]
        self.assertEqual(web_app.dimension_text(None, row), web_app.NOT_APPLICABLE_TEXT)
        self.assertNotIn("Cannot be demonstrated", web_app.dimension_text(None, row))
        open_row = mastery.reachability([Q("P1", CID)], None, self.levels(None), [], {})[CID]["advanced"]
        self.assertIn("Cannot be demonstrated", web_app.dimension_text(None, open_row), "not reviewed: still a gap")


class ValidationTests(unittest.TestCase):
    CONCEPTS = {CID}

    def errors(self, data, bank=None):
        bank = bank if bank is not None else BANK + [Q("R1", CID, retired=True), Q("K1", CID, purpose="knowledge_check")]
        return question_bank.validate_evidence_levels(data, bank, self.CONCEPTS)

    def test_valid_file_has_no_errors(self):
        self.assertEqual(self.errors(LEVELS), [])

    def test_each_invalid_entry_is_reported(self):
        bad = {"items": {"NOPE": {"level": "application", "reviewer": "r", "batch": "b"},
                         "U1": {"level": "expert", "reviewer": "r", "batch": "b"},
                         "U2": {"level": "understanding", "reviewer": "", "batch": "b"},
                         "R1": {"level": "application", "reviewer": "r", "batch": "b"},
                         "K1": {"level": "foundational", "reviewer": "r", "batch": "b"}},
               "concepts": {"Q-C9": {"advanced_applicable": True, "reviewer": "r", "reason": "x"},
                            CID: {"advanced_applicable": "true", "reviewer": "r", "reason": ""}}}
        text = "\n".join(self.errors(bad))
        for needle in ("unknown question NOPE", "U1 has invalid level", "U2 needs a nonempty reviewer",
                       "R1 is retired", "K1 is a knowledge check", "unknown concept Q-C9",
                       f"concept {CID} advanced_applicable must be true or false", f"concept {CID} needs a nonempty reason"):
            self.assertIn(needle, text)
        self.assertTrue(self.errors([]))
        self.assertTrue(self.errors({"items": []}))

    def test_bundled_bank_load_rejects_a_bad_file(self):
        from security_plus_engine.main import Question
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "levels.json"
            path.write_text(json.dumps({"items": {"Q9999999": {"level": "application", "reviewer": "r",
                                                               "batch": "b"}}, "concepts": {}}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown question Q9999999"):
                question_bank.load_question_bank(question_bank.BUNDLED_QUESTION_DIRECTORY, Question,
                                                 evidence_levels_path=path)

    def test_bundled_evidence_level_file_is_valid_if_present(self):
        if not mastery.EVIDENCE_LEVELS_PATH.is_file():
            self.skipTest("evidence_levels.json not created yet (coordinator)")
        from security_plus_engine.main import QUESTIONS  # importing validates the bundled file
        self.assertTrue(QUESTIONS)


if __name__ == "__main__":
    unittest.main()
