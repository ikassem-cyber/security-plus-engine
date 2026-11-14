"""Codex audit CX-1..CX-4, CX-6, CX-7 regression tests (2026-11-08; synthetic data and fixtures only).

Each test reproduces the audit claim against the engine and fails on the pre-fix code (verified in a temp copy with
the fix reverted; see docs/completion/mastery-repair/engine-notes.md section 9)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import glob
import json
from pathlib import Path
import tempfile
import copy
import unittest

from security_plus_engine import adaptive_session as session, evidence, mastery, mock_exam, pbq, readiness

ROOT = Path(__file__).resolve().parents[1]


def QUESTIONS_FOR_LEDGER():
    from security_plus_engine.main import QUESTIONS
    return QUESTIONS
NOW = datetime(2026, 11, 8, 12, tzinfo=timezone.utc)
REVIEWED = {"status": "independent_agent_reviewed"}
POLICY = mastery.load_policy()


def policy_v5():
    return {**POLICY, **{k: v for k, v in POLICY["policy_v5"].items() if k in POLICY}}


@dataclass
class Q:
    question_id: str
    concept_id: str = "1.1-C01"
    difficulty: str = "medium"
    question_type: str = "scenario"
    purpose: str = "assessment"
    content_review: dict = field(default_factory=lambda: dict(REVIEWED))
    retired: bool = False
    objective_id: str = "1.1"
    domain: str = "1.0"
    prompt: str = ""
    options: list = field(default_factory=lambda: ["alpha", "bravo", "charlie", "delta"])
    correct_answer: int = 1
    explanation: str = "x"
    option_explanations: list = field(default_factory=lambda: ["a", "b", "c", "d"])
    selection_explanation: str = ""

    def __post_init__(self):
        self.prompt = self.prompt or (f"A company analyst reviewing case {self.question_id} must decide which control "
                                      "should be applied first to reduce the risk described here?")


def att(q, correct=True, conf="sure", at=None, **extra):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct, "confidence": conf,
            "answer": q.correct_answer if correct else 2, "timestamp": (at or NOW).isoformat(), **extra}


def master(bank, hist, pbq_hist=(), now=NOW, **kw):
    kw.setdefault("compatibility", {})
    kw.setdefault("evidence_levels", {"items": {}, "concepts": {}})
    kw.setdefault("pbqs", [])
    kw.setdefault("subskills", {})
    kw.setdefault("revisions", {})
    return mastery.concept_mastery(bank, hist, pbq_hist, now, **kw)


# --------------------------------------------------------------------------- CX-1 PBQ subitem evidence

PB = {"pbq_id": "PB-X", "difficulty": "medium", "content_review": REVIEWED, "concept_ids": ["A-C1", "A-C2", "A-C3"],
      "objective_ids": ["1.1"], "debrief": "d",
      "tasks": [{"task_id": "T1", "kind": "match", "points": 3,
                 "items": [{"id": "S1", "label": "s1"}, {"id": "S2", "label": "s2"}, {"id": "S3", "label": "s3"}],
                 "choices": [{"id": "c1", "label": "c1"}, {"id": "c2", "label": "c2"}],
                 "solution": {"S1": "c1", "S2": "c2", "S3": "c1"},
                 "explanations": {"S1": "e", "S2": "e", "S3": "e"}}]}
TASK_MAP = {"PB-X": {"T1": ["A-C1", "A-C2", "A-C3"]}}  # the old task-level map: every concept gets the task score
SUB_MAP = mastery.normalize_subitem_map({"PB-X": {"T1": {"S1": {"concepts": ["A-C1"], "level": "application"},
                                                         "S2": {"concepts": ["A-C2"], "level": "advanced"},
                                                         "S3": {"concepts": []}}}})
BANK1 = [Q("A1", "A-C1", "easy"), Q("A2", "A-C2", "easy"), Q("A3", "A-C3", "easy")]


def pbq_attempt(responses, conf="sure", hours_ago=30, item=PB):
    result = pbq.grade(item, responses)
    return pbq.create_pbq_attempt(item, result, conf, timestamp=(NOW - timedelta(hours=hours_ago)).isoformat())


class CX1PbqSubitemEvidenceTests(unittest.TestCase):
    def run_m(self, recs, policy=None, subitems=SUB_MAP):
        return master(BANK1, [], recs, pbqs=[PB], subskills=TASK_MAP, subitems=subitems, policy=policy)

    def test_reproduction_task_score_credited_every_mapped_concept_under_v5(self):
        # rounds 9/10 (CYC9-03 / CYC10-04, intended fixture change): a forged task score is never evidence now, so
        # the v5 defect is reproduced with a GENUINE grader record: a 10-item, 4-choice variant of PB-X answered with
        # only S2 (A-C2's subitem) wrong scores a chance-corrected ~0.87 on T1 (>= the 0.8 v5 threshold)
        big = copy.deepcopy(PB)
        t1 = big["tasks"][0]
        t1["points"] = 10
        t1["items"] = [{"id": f"S{i}", "label": f"s{i}"} for i in range(1, 11)]
        t1["choices"] = [{"id": f"c{i}", "label": f"c{i}"} for i in range(1, 5)]
        t1["solution"] = {f"S{i}": ("c2" if i == 2 else "c1") for i in range(1, 11)}
        t1["explanations"] = {f"S{i}": "e" for i in range(1, 11)}
        rec = pbq_attempt({"T1": {f"S{i}": "c1" for i in range(1, 11)}}, item=big)
        self.assertFalse(rec["item_results"]["T1"]["S2"])
        self.assertGreaterEqual(rec["task_scores"]["T1"][0] / rec["task_scores"]["T1"][1], 0.8)
        old = master(BANK1, [], [rec], pbqs=[big], subskills=TASK_MAP, policy=policy_v5())
        self.assertIn("PB-X", [e["question_id"] for e in old["A-C2"]["application"]["evidence"] if e["correct"]],
                      "v5 credits A-C2 from the task score although its own subitem was wrong")

    def test_only_correct_mapped_subitems_give_evidence(self):
        rec = pbq_attempt({"T1": {"S1": "c1", "S2": "c1", "S3": "c1"}})
        self.assertEqual(rec["item_results"]["T1"], {"__task__": False, "S1": True, "S2": False, "S3": True})
        s = self.run_m([rec])
        pb = lambda cid, dim: [(e["question_id"], e["correct"]) for e in s.get(cid, {}).get(dim, {}).get("evidence", [])  # noqa: E731
                               if e.get("source") == "pbq"]
        self.assertEqual(pb("A-C1", "application"), [("PB-X", True)])
        self.assertEqual(pb("A-C2", "advanced"), [("PB-X", False)], "its own subitem was wrong: a miss")
        self.assertEqual(pb("A-C2", "application"), [], "level comes from the mapping")
        self.assertNotIn("A-C3", s, "S3 is deliberately unmapped: no evidence for A-C3")
        self.assertEqual(s["A-C1"]["pbq"]["evidence"][0]["fraction"], 1.0)
        self.assertEqual(s["A-C2"]["pbq"]["evidence"][0]["fraction"], 0.0, "pbq dimension follows the same rule")

    def test_no_subitem_mapping_or_no_item_results_gives_no_concept_evidence(self):
        rec = pbq_attempt({"T1": {"S1": "c1", "S2": "c2", "S3": "c1"}})
        self.assertEqual(self.run_m([rec], subitems={}), {})
        legacy = {k: v for k, v in rec.items() if k != "item_results"}
        self.assertEqual(self.run_m([legacy]), {}, "older attempts without item_results: no concept evidence")

    def test_unsure_correct_subitems_never_demonstrate_and_repeats_never_count(self):
        good = {"T1": {"S1": "c1", "S2": "c2", "S3": "c1"}}
        s = self.run_m([pbq_attempt(good, conf="unsure", hours_ago=40), pbq_attempt(good, hours_ago=20)])
        ev = [e for e in s["A-C1"]["application"]["evidence"] if e.get("source") == "pbq"]
        self.assertEqual([(e["correct"], e["confidence"]) for e in ev], [(True, "unsure")], "first attempt only")

    def test_reachability_counts_pbqs_only_through_subitem_mappings(self):
        r5 = mastery.reachability(BANK1, policy_v5(), {"items": {}, "concepts": {}}, [PB], TASK_MAP)
        self.assertEqual(r5["A-C3"]["application"]["pbq_items"], 1, "v5: task map")
        r6 = mastery.reachability(BANK1, None, {"items": {}, "concepts": {}}, [PB], TASK_MAP, SUB_MAP)
        self.assertEqual((r6["A-C1"]["application"]["pbq_items"], r6["A-C2"]["advanced"]["pbq_items"],
                          r6["A-C2"]["application"]["pbq_items"], r6["A-C3"]["application"]["pbq_items"]), (1, 1, 0, 0))
        self.assertEqual(mastery.reachability(BANK1, None, {"items": {}, "concepts": {}}, [PB], TASK_MAP, {})
                         ["A-C1"]["application"]["pbq_items"], 0)

    def test_pbq_0073_wrong_f2_never_credits_its_concept(self):
        """The audit's example: PBQ-0073 T1 at 11/12 with F2 wrong; F2's concept gets a miss, not credit."""
        item = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0073")
        t1 = next(t for t in item["tasks"] if t["task_id"] == "T1")
        resp = {k: v for k, v in t1["solution"].items()}
        resp["F2"] = next(c["id"] for c in t1["choices"] if c["id"] != t1["solution"]["F2"])
        rec = pbq_attempt({"T1": resp}, item=item)
        self.assertEqual(rec["task_scores"]["T1"][:2], [round(5 * 11 / 12, 4), 5])
        sub = mastery.normalize_subitem_map({"PBQ-0073": {"T1": {"F1": {"concepts": ["2.2-C02"], "level": "application"},
                                                                 "F2": {"concepts": ["2.2-C04"], "level": "application"}}}})
        res = mastery.pbq_subitem_results(rec, sub)
        self.assertEqual(res, {"2.2-C02": {"application": [True]}, "2.2-C04": {"application": [False]}})
        self.assertNotIn("2.2-C16", res, "a concept no subitem tests (e.g. Bluetooth) gets nothing")

    def test_subitem_results_per_kind(self):
        multi = {"pbq_id": "M", "tasks": [{"task_id": "T", "kind": "multi_select"}]}
        blank = {"tasks": {"T": {"status": "incomplete", "score": 0, "feedback": [
            {"item": "a", "selected": False, "should_select": False}]}}}
        self.assertEqual(pbq.subitem_results(multi, blank)["T"]["a"], False, "a blank multi-select earns nothing")
        order = {"pbq_id": "O", "tasks": [{"task_id": "T", "kind": "order"}]}
        res = {"tasks": {"T": {"status": "partial", "score": 0.5, "feedback": [
            {"solution": ["x", "y", "z"], "given": ["x", "z", "y"]}]}}}
        self.assertEqual(pbq.subitem_results(order, res)["T"], {"__task__": False, "x": True, "y": False, "z": False})
        rules = {"pbq_id": "R", "tasks": [{"task_id": "T", "kind": "rule_table"}]}
        crit = {"tasks": {"T": {"status": "incorrect", "score": 0, "feedback": [
            {"problem": "Critical"}, {"item": "F1", "correct": True}]}}}
        self.assertEqual(pbq.subitem_results(rules, crit)["T"]["F1"], False, "critical failure voids the flows")

    def test_subitem_map_validation(self):
        bad = {"items": {"NOPE": {}, "PB-X": {"T9": {}, "T1": {"S9": {"concepts": ["A-C1"], "level": "application"},
                                                             "S1": {"concepts": ["Z-C9"], "level": "application"},
                                                             "S2": {"concepts": ["A-C2"], "level": "expert"},
                                                             "S3": {"concepts": "A-C3"}}}}}
        text = "\n".join(mastery.validate_subitem_map(bad, [PB]))
        for needle in ("unknown PBQ NOPE", "unknown task T9", "S9: unknown subitem", "Z-C9 is not one of",
                       "S2: level must be", "S3: concepts must be a list"):
            self.assertIn(needle, text)
        ok = {"items": {"PB-X": {"T1": {"S1": {"concepts": ["A-C1"], "level": "application"}, "S3": {"concepts": []}}}}}
        self.assertEqual(mastery.validate_subitem_map(ok, [PB]), [])

    def test_installed_subitem_map_is_valid_if_present(self):
        if not mastery.SUBITEMS_PATH.is_file():
            self.skipTest("data/pbq_subitems.json not installed yet (coordinator)")
        data = json.loads(mastery.SUBITEMS_PATH.read_text(encoding="utf-8"))
        concepts = set(session.blueprint_concepts())
        self.assertEqual(mastery.validate_subitem_map(data, pbq.load_pbqs(), concepts), [])

    def test_staged_reviewed_mapping_validates(self):
        staged = ROOT / "docs" / "completion" / "mastery-repair" / "pbq-subitems.reviewed.json"
        if not staged.is_file():
            self.skipTest("no staged mapping")
        data = json.loads(staged.read_text(encoding="utf-8"))
        self.assertEqual(mastery.validate_subitem_map(data, pbq.load_pbqs(), set(session.blueprint_concepts())), [])


# --------------------------------------------------------------------------- CX-2 spacing

class CX2SpacingTests(unittest.TestCase):
    A, B = Q("SA", "S-C1"), Q("SB", "S-C1")

    def level(self, hist, now=NOW, policy=None):
        return master([self.A, self.B], hist, now=now, policy=policy)["S-C1"]["application"]["level"]

    def test_reproduction_and_recovery_by_delayed_retrieval(self):
        t0 = NOW - timedelta(days=20)
        pair = [att(self.A, at=t0), att(self.B, at=t0 + timedelta(minutes=1))]
        self.assertEqual(self.level(pair), "emerging", "one minute apart: no spaced evidence")
        later = pair + [att(self.A, at=t0 + timedelta(days=9))]
        self.assertEqual(self.level(later, policy=policy_v5()), "emerging", "v5: exhausted forever (CX-2)")
        self.assertEqual(self.level(later), "demonstrated", "v6: genuine delayed retrieval re-establishes the pair")

    def test_quick_repeats_and_recent_exposures_do_not_recover(self):
        t0 = NOW - timedelta(days=20)
        pair = [att(self.A, at=t0), att(self.B, at=t0 + timedelta(minutes=1))]
        self.assertEqual(self.level(pair + [att(self.A, at=t0 + timedelta(days=2))]), "emerging", "< 7 days")
        # a provisional (revealed) showing of A on day 6 resets A's delay: day 9 is only 3 days later
        seen = pair + [att(self.A, at=t0 + timedelta(days=6), provisional=True), att(self.A, at=t0 + timedelta(days=9))]
        self.assertEqual(self.level(seen), "emerging", "any exposure counts as the previous exposure")
        mock = {"SA": [t0 + timedelta(days=6)]}
        self.assertEqual(master([self.A, self.B], pair + [att(self.A, at=t0 + timedelta(days=9))], exposures=mock)
                         ["S-C1"]["application"]["level"], "emerging", "a mock showing counts as exposure")
        # round 13 (CYC12-03, owner Q5): two DIFFERENT answers to one item at the same instant contradict each other:
        # both are rejected (in any order), so the day-9 retrieval no longer counts (it was kept by dropping the
        # second row in file order)
        self.assertEqual(self.level(pair + [att(self.A, at=t0 + timedelta(days=9)), att(self.A, at=t0 + timedelta(days=9),
                                                                                    conf="guess")]), "emerging")

    def test_same_item_alone_never_supplies_spacing(self):
        t0 = NOW - timedelta(days=30)
        hist = [att(self.A, at=t0), att(self.A, at=t0 + timedelta(days=10)), att(self.B, at=t0 + timedelta(days=10))]
        # B answered once, minutes after A's delayed retrieval: A's first answer (day 0) and B (day 10) differ by 10 d
        self.assertEqual(self.level(hist), "demonstrated")
        self.assertEqual(self.level([att(self.A, at=t0), att(self.A, at=t0 + timedelta(days=10))]), "emerging")

    def bank(self):
        c = Q("SC", "S-C1")
        return [self.A, self.B, c]

    def test_start_second_pass_never_serves_a_held_item(self):
        """Reproduction: start() returned the held item from its second selection pass."""
        bank = [self.A, self.B]
        hist = [att(self.A, at=NOW - timedelta(minutes=1))]
        held = mastery.spacing_holds(bank, hist, NOW)
        self.assertTrue(held(self.B))
        step = session.start(bank, hist, (), NOW)
        self.assertNotEqual(step.question_id, "SB", step.explanation)
        after = session.start(bank, hist, (), NOW + timedelta(hours=12, minutes=2))
        self.assertEqual(after.question_id, "SB", "served once the spacing has passed")

    def test_after_answer_and_quiz_filters_hold_too(self):
        bank = self.bank()
        rec, nxt = session.after_answer(self.A, self.A.correct_answer, "sure", [], (), NOW, questions=bank)
        self.assertNotIn(nxt.question_id, {"SB", "SC"}, nxt.explanation)
        kept, dropped = mastery.filter_spacing_holds(bank, bank, [], NOW)
        self.assertEqual(([q.question_id for q in kept], dropped), (["SA"], ["SB", "SC"]),
                         "one unseen item per concept and dimension per quiz")
        kept, dropped = mastery.filter_spacing_holds(bank, bank, [rec], NOW + timedelta(minutes=5))
        self.assertEqual(([q.question_id for q in kept], dropped), (["SA"], ["SB", "SC"]))
        kept, _ = mastery.filter_spacing_holds(bank, bank, [rec], NOW + timedelta(hours=13))
        self.assertEqual([q.question_id for q in kept], ["SA", "SB"])

    def test_seen_items_are_never_held_so_reviews_are_unaffected(self):
        hist = [att(self.A, at=NOW - timedelta(minutes=2)), att(self.B, False, at=NOW - timedelta(minutes=1))]
        self.assertFalse(mastery.spacing_holds([self.A, self.B], hist, NOW)(self.B))


# --------------------------------------------------------------------------- CX-3 content versions

class CX3ContentVersionTests(unittest.TestCase):
    OLD = Q("QV1", "V-C1", options=["Check more often", "Log it", "Verify again at use", "Faster disk"], correct_answer=3)
    NEW = Q("QV1", "V-C1", options=["Check more often", "Log it", "Check and use atomically", "Faster disk"],
            correct_answer=3)
    OTHER = Q("QV2", "V-C1")
    REV_AT = NOW - timedelta(days=5)

    def revisions(self, invalidates=True):
        return {"QV1": [{"question_id": "QV1", "revised_at": self.REV_AT, "invalidates_prior_evidence": invalidates,
                         "reason": "key meaning changed",
                         # round 14 (A2): a non-invalidating edge is gradable only when it kept the key (unknown =
                         # not preserved); the fixture states it, as every ledger row now does
                         "key_preserved": True,
                         "invalidated_fingerprints": [evidence.content_fingerprint(self.OLD)]}]}

    def test_fingerprint_changes_with_key_text_and_is_recorded(self):
        self.assertNotEqual(evidence.content_fingerprint(self.OLD), evidence.content_fingerprint(self.NEW))
        from security_plus_engine.history import create_attempt_record
        rec = create_attempt_record(self.NEW, 3, True, "sure")
        self.assertEqual(rec["content_fingerprint"], evidence.content_fingerprint(self.NEW))

    def test_reproduction_old_key_credit_is_exposure_only(self):
        old_a = att(self.NEW, at=self.REV_AT - timedelta(days=3))  # answered the old key, no fingerprint (legacy row)
        other = att(self.OTHER, at=self.REV_AT - timedelta(days=2))
        v5 = master([self.NEW, self.OTHER], [old_a, other], revisions=self.revisions(), policy=policy_v5())
        self.assertEqual(v5["V-C1"]["application"]["level"], "demonstrated", "v5 kept credit for the old key")
        v6 = master([self.NEW, self.OTHER], [old_a, other], revisions=self.revisions())
        self.assertEqual(v6["V-C1"]["application"]["level"], "emerging")
        self.assertEqual([e["question_id"] for e in v6["V-C1"]["application"]["evidence"]], ["QV2"])
        fp_old = dict(att(self.NEW, at=NOW - timedelta(days=1)), content_fingerprint=evidence.content_fingerprint(self.OLD))
        self.assertTrue(evidence.superseded(self.NEW, fp_old, self.revisions()), "old fingerprint after revised_at")
        fp_new = dict(old_a, content_fingerprint=evidence.content_fingerprint(self.NEW))
        self.assertFalse(evidence.superseded(self.NEW, fp_new, self.revisions()), "current version counts")
        self.assertFalse(evidence.superseded(self.NEW, old_a, self.revisions(invalidates=False)))

    def test_misses_on_the_old_version_are_not_negative_evidence(self):
        hist = [att(self.NEW, at=self.REV_AT + timedelta(days=1)), att(self.OTHER, at=self.REV_AT + timedelta(days=2)),
                att(self.NEW, False, at=self.REV_AT + timedelta(days=3),
                    content_fingerprint=evidence.content_fingerprint(self.OLD))]
        s = master([self.NEW, self.OTHER], hist, revisions=self.revisions())
        self.assertEqual(s["V-C1"]["application"]["level"], "demonstrated")

    def test_retired_items_give_exposure_only_in_mastery_and_readiness(self):
        ret = Q("QR1", "V-C1", retired=True)
        hist = [att(ret, at=NOW - timedelta(days=3)), att(self.OTHER, at=NOW - timedelta(days=2))]
        s = master([ret, self.OTHER], hist)
        self.assertEqual([e["question_id"] for e in s["V-C1"]["application"]["evidence"]], ["QV2"])
        self.assertEqual(master([ret, self.OTHER], hist, policy=policy_v5())["V-C1"]["application"]["level"],
                         "demonstrated", "v5 reproduction: retired history counted")
        self.assertEqual([a["question_id"] for a in readiness.validated_attempts([ret, self.OTHER], hist, {})], ["QV2"])

    def test_bundled_revision_ledger_is_valid_and_lists_every_applied_key_change(self):
        data = json.loads(evidence.REVISIONS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(evidence.validate_content_revisions(data), [])
        listed = {(r["question_id"], r["batch"]) for r in data["revisions"]}
        self.assertIn("Q1194", {q for q, _ in listed})
        self.assertTrue(next(r for r in data["revisions"] if r["question_id"] == "Q1194")["invalidates_prior_evidence"])
        for f in sorted(glob.glob(str(ROOT / "docs/completion/final-run/revisions-*.json"))
                        + glob.glob(str(ROOT / "docs/completion/mastery-repair/revisions-*.json"))):
            batch = json.loads(Path(f).read_text(encoding="utf-8"))
            for r in (batch.get("revisions", []) if isinstance(batch, dict) else []):
                b, a = r.get("before"), r.get("after")
                if not (isinstance(b, dict) and isinstance(a, dict)) or not r.get("applied"):
                    continue
                if b["options"][b["correct_answer"] - 1] != a["options"][a["correct_answer"] - 1]:
                    self.assertIn((r["question_id"], str(Path(f).relative_to(ROOT))), listed,
                                  "an applied key change needs a content_revisions.json row "
                                  "(PYTHONPATH=src python3 tools/seed_content_revisions.py)")

    def test_reviewed_overrides_are_applied_to_the_ledger(self):
        """Verifier (review-codex-fixes.md): Q1831/Q2551/Q4853 must not invalidate; stem-only Q2073/Q2081/Q1324/Q1726
        must. The bundled ledger equals what the seed tool builds from the batches plus the overrides file."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("seed_cr", ROOT / "tools" / "seed_content_revisions.py")
        seed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed)
        overrides = seed.load_overrides()
        self.assertEqual(set(overrides), {"Q1831", "Q2551", "Q4853", "Q2073", "Q2081", "Q1324", "Q1726",
                                         "Q0916"})  # data update: Q0916 = CX-8 CYOD reviewed override (cyod-review.md §4)
        data = json.loads(evidence.REVISIONS_PATH.read_text(encoding="utf-8"))
        # 2026-11-12 (refactor V1): rows recorded since by content_versions (field "tool") are APPENDED after the
        # seeded rows; the seed tool is retired and rebuilds only its own prefix
        seeded = seed.build(data)["revisions"]
        self.assertEqual(data["revisions"][:len(seeded)], seeded, "the seeded rows are unchanged")
        self.assertTrue(all(r.get("tool") for r in data["revisions"][len(seeded):]), "later rows come from the writer")
        self.assertFalse(any(r.get("tool") for r in seeded))
        rows = {r["question_id"]: r for r in data["revisions"]}
        for qid, o in overrides.items():
            self.assertEqual(rows[qid]["invalidates_prior_evidence"], o["invalidates_prior_evidence"], qid)
            self.assertEqual((rows[qid]["judgement"], rows[qid]["reviewer"]), ("reviewed_override", o["reviewer"]))
            self.assertEqual(bool(rows[qid]["invalidated_fingerprints"]), o["invalidates_prior_evidence"], qid)
        for qid in ("Q2073", "Q2081", "Q1324", "Q1726", "Q0916"):  # stem-only (Q0916: CX-8 CYOD, cyod-review.md §4): an attempt on the old version is exposure only
            q = next(x for x in QUESTIONS_FOR_LEDGER() if x.question_id == qid)
            old = {"question_id": qid, "correct": True, "confidence": "sure", "timestamp": "2026-11-01T00:00:00+00:00",
                   "content_fingerprint": rows[qid]["previous_fingerprint"]}
            self.assertTrue(evidence.superseded(q, old), qid)
            self.assertFalse(evidence.superseded(q, {**old, "content_fingerprint": evidence.content_fingerprint(q),
                                                     "timestamp": "2026-11-20T00:00:00+00:00"}), qid)
        with self.assertRaises(SystemExit):  # an override that matches no applied revision is refused
            seed.build(data, {**overrides, "Q0000": {"invalidates_prior_evidence": True, "reason": "x",
                                                     "reviewer": "y"}})

    def test_history_files_are_never_rewritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "study_history.json"
            rows = [att(self.NEW, at=self.REV_AT - timedelta(days=1))]
            path.write_text(json.dumps(rows), encoding="utf-8")
            before = path.read_bytes()
            from security_plus_engine.history import load_history
            master([self.NEW], load_history(path), revisions=self.revisions())
            self.assertEqual(path.read_bytes(), before)


# --------------------------------------------------------------------------- CX-4 exposure independent of eligibility

class CX4ExposureTests(unittest.TestCase):
    def test_reproduction_provisional_reveal_then_unseen_first_attempt(self):
        q = Q("QE1", "E-C1")
        hist = [att(q, False, at=NOW - timedelta(days=3), provisional=True), att(q, at=NOW - timedelta(days=1))]
        m = readiness.mcq_evidence([q], hist, NOW, compatibility={})
        self.assertEqual(m.get("unseen", {}).get("total", 0), 0, "a revealed item is never an unseen first attempt")
        self.assertEqual(m["repeated"]["total"], 1)

    def test_retired_and_superseded_attempts_still_mark_seen(self):
        q = Q("QE2", "E-C1")
        rev = {"QE2": [{"question_id": "QE2", "revised_at": NOW - timedelta(days=2), "invalidates_prior_evidence": True,
                        "reason": "r", "invalidated_fingerprints": []}]}
        hist = [att(q, at=NOW - timedelta(days=3)), att(q, at=NOW - timedelta(days=1))]
        m = readiness.mcq_evidence([q], hist, NOW, compatibility={}, revisions=rev)
        self.assertEqual((m.get("unseen", {}).get("total", 0), m["repeated"]["total"]), (0, 1))

    def test_adaptive_selection_and_mock_assembly_treat_exposures_as_seen(self):
        a, b = Q("QE3", "E-C1"), Q("QE4", "E-C1")
        from security_plus_engine import sourcing
        pick = sourcing.choose(session._Pick("E-C1", "medium"), [a, b], [], NOW, exposures={"QE3": [NOW]})
        self.assertEqual(pick.question_id, "QE4")
        prof = mock_exam.load_profile()
        ledger = [{"record_type": "exposure", "exposure_id": "x", "item_id": "QE3", "kind": "mcq",
                   "timestamp": NOW.isoformat()}]
        for q in (a, b):
            q.domain = "1.0"
        form = mock_exam.assemble_form([a, b], [], [], [], prof, 1, total_items=2, pbq_count=0, exposure_ledger=ledger)
        self.assertEqual({it["id"]: it["unseen"] for it in form["items"]}, {"QE3": False, "QE4": True})


# --------------------------------------------------------------------------- CX-6 one cognitive-level accessor

class CX6CognitiveLevelTests(unittest.TestCase):
    LEVELS = {"items": {"QL1": {"level": "application", "reviewer": "r", "batch": "b"}}, "concepts": {}}

    def test_accessor_prefers_reviewed_level_and_flags_fallback(self):
        recall = Q("QL1", "L-C1", "easy", "MCQ", prompt="What is a firewall?")
        self.assertEqual(evidence.cognitive_level(recall, POLICY, self.LEVELS), ("application", "evidence_level"))
        self.assertEqual(evidence.cognitive_level(Q("QL2", "L-C1", "easy", "MCQ"), POLICY, self.LEVELS),
                         ("foundational", "label_fallback"))
        self.assertEqual(mastery.dimension_for(recall, POLICY, self.LEVELS), "application")

    def test_readiness_application_share_uses_the_reviewed_level(self):
        """Reproduction: readiness used the text heuristic, so a reviewed application item read as recognition."""
        recall = Q("QL1", "L-C1", "easy", "MCQ", prompt="What is a firewall?")
        from unittest import mock
        with mock.patch.object(mastery, "load_evidence_levels", return_value=self.LEVELS):
            m = readiness.mcq_evidence([recall], [att(recall, at=NOW - timedelta(days=1))], NOW, compatibility={})
        self.assertEqual(m["application"]["total"], 1)
        self.assertEqual(m["cognitive_level_basis"], {"evidence_level": 1})

    def test_coverage_level_uses_the_accessor(self):
        from unittest import mock
        from security_plus_engine import coverage_matrix
        items = [{"question_id": f"QC{i}", "prompt": p, "difficulty": "medium", "question_type": "scenario",
                  "options": ["a", "b", "c", "d"], "correct_answer": 1}
                 for i, p in enumerate(("What is a firewall?", "Which port does SSH use?"))]
        self.assertEqual(coverage_matrix.concept_level(items), "basic",
                         "label fallback on recall stems is capped by the text heuristic (B6)")
        levels = {"items": {q["question_id"]: {"level": "application"} for q in items}, "concepts": {}}
        with mock.patch.object(mastery, "load_evidence_levels", return_value=levels):
            self.assertEqual(coverage_matrix.concept_level(items), "applied", "reviewed levels decide (CX-6)")
            self.assertEqual(coverage_matrix.item_level(items[0]), ("application", "evidence_level"))
        self.assertEqual(evidence.applied_claim_level(items[0]), ("foundational", "label_fallback_capped"))


# --------------------------------------------------------------------------- CX-7 exposure ledger

class CX7ExposureLedgerTests(unittest.TestCase):
    STATE = {"form": {"items": [{"kind": "mcq", "id": "QM1", "unseen": True}, {"kind": "mcq", "id": "QM2", "unseen": True},
                                {"kind": "pbq", "id": "PBQ-0001", "unseen": True}], "seed": 7, "exam_code": "x",
                      "duration_minutes": 90},
             "started_at": NOW.isoformat(), "responses": {"1": 2}, "confidence": {"1": "sure"}, "flagged": [],
             "position": 0}

    def test_save_mock_progress_writes_idempotent_exposures(self):
        from security_plus_engine import web_service as ws
        with tempfile.TemporaryDirectory() as d:
            progress = Path(d) / "mock_exam_in_progress.json"
            ws.save_mock_progress(self.STATE, progress)
            ws.save_mock_progress(self.STATE, progress)
            rows = evidence.load_exposure_ledger(Path(d) / "exposure_ledger.json")
            self.assertEqual(sorted(r["item_id"] for r in rows), ["QM1", "QM2"], "shown + answered, once each")
            self.assertTrue(all(r["record_type"] == "exposure" and "correct" not in r for r in rows), "no credit")
            moved = dict(self.STATE, position=2)
            ws.save_mock_progress(moved, progress)
            rows = evidence.load_exposure_ledger(Path(d) / "exposure_ledger.json")
            self.assertEqual(sorted(r["item_id"] for r in rows), ["PBQ-0001", "QM1", "QM2"])

    def test_abandoned_mock_items_are_not_fresh_or_unseen_later(self):
        ledger = [{"record_type": "exposure", "exposure_id": "e1", "item_id": "QM1", "kind": "mcq",
                   "timestamp": (NOW - timedelta(days=2)).isoformat()}]
        q = Q("QM1", "M-C1")
        m = readiness.mcq_evidence([q], [att(q, at=NOW - timedelta(days=1))], NOW, compatibility={},
                                   exposures=evidence.exposure_times((), (), (), ledger, NOW))
        self.assertEqual(m.get("unseen", {}).get("total", 0), 0)
        seen = readiness._exposure_times([], [], [], ledger)
        self.assertIn("QM1", seen)

    def test_cli_keep_aside_records_exposures(self):
        from security_plus_engine import exam_cli, main
        bank = [q for q in main.QUESTIONS if (q.content_review or {}).get("status") == "independent_agent_reviewed"
                and q.purpose == "assessment" and not getattr(q, "retired", False)][:3]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            state = dict(self.STATE, form=dict(self.STATE["form"], items=[{"kind": "mcq", "id": q.question_id,
                                                                          "unseen": True} for q in bank]),
                         started_at=(datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat())
            (d / "mock_cli_in_progress.json").write_text(json.dumps(state), encoding="utf-8")
            answers = iter(["n", "s"])
            exam_cli.run_mock(bank, ask=lambda _p: next(answers, "y"), out=lambda *_a: None,
                              study_history_path=d / "study_history.json", pbq_history_path=d / "pbq_history.json",
                              mock_history_path=d / "mock_exam_history.json", seed=1, total_items=3, pbq_count=0)
            rows = evidence.load_exposure_ledger(d / "exposure_ledger.json")
            self.assertIn("mock_exam_archived", {r["context"] for r in rows})
            self.assertTrue(list(d.glob("mock_cli_in_progress.json.abandoned-*")))


# --------------------------------------------------------------------------- reachability with a full levels file

def synthetic_full_levels(questions, policy=POLICY):
    """A synthetic evidence-levels file giving EVERY reviewed, non-retired assessment item a level (its label
    dimension), advanced_applicable true for every concept: removes fallback so reachability reflects counts only."""
    items, concepts = {}, {}
    for q in questions:
        if q.purpose == "assessment" and not getattr(q, "retired", False) \
                and (q.content_review or {}).get("status") in mastery.VALIDATED:
            try:
                items[q.question_id] = {"level": mastery.label_dimension(q, policy), "reviewer": "synthetic",
                                        "batch": "synthetic"}
            except ValueError:
                continue
            concepts[q.concept_id] = {"advanced_applicable": True, "reviewer": "synthetic", "reason": "synthetic"}
    return {"policy": "synthetic", "items": items, "concepts": concepts, "present": True}


class ReachabilityWithFullLevelsTests(unittest.TestCase):
    def test_pbq_change_only_removes_or_relocates_pbq_items(self):
        from security_plus_engine.main import QUESTIONS
        levels = synthetic_full_levels(QUESTIONS)
        v5 = mastery.reachability(QUESTIONS, policy_v5(), levels)
        v6_none = mastery.reachability(QUESTIONS, None, levels, subitems={})
        for cid, row in v6_none.items():
            for d in mastery.CORE:
                self.assertEqual(row[d]["pbq_items"], 0, "no subitem map: PBQs give no reachability")
                self.assertEqual(row[d]["mcq_items"], v5[cid][d]["mcq_items"])
                self.assertLessEqual(row[d]["reachable"], v5[cid][d]["reachable"] or row[d]["basis"] == "implied")
        self.assertEqual(sum(r[d]["fallback_items"] for r in v6_none.values() for d in mastery.CORE), 0)


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------- CX-2 residual: display consumers

class CX2DisplayExposureTests(unittest.TestCase):
    """Independent verification (review-codex-fixes.md, CX-2 PARTIAL): the web Readiness stage counts, Objective
    Mastery and Today pages called mastery without mock/ledger exposures, so a mock showing was invisible and they
    could show 'demonstrated' where the adaptive engine (which passes exposures) does not. Every display now goes
    through web_service.concept_mastery / build_plan(exposures=web_service.exposure_map())."""

    def scenario(self):
        from security_plus_engine.main import QUESTIONS
        by_id = {q.question_id: q for q in QUESTIONS}
        a, b = by_id["Q0025"], by_id["Q1045"]  # same concept, both reviewed understanding items
        self.assertEqual((a.concept_id, mastery.dimension_for(a, POLICY)), (b.concept_id, mastery.dimension_for(b, POLICY)))
        now = datetime.now(timezone.utc).replace(microsecond=0)
        t0 = now - timedelta(days=20)
        hist = [att(a, at=t0), att(b, at=t0 + timedelta(minutes=1)), att(a, at=t0 + timedelta(days=9))]
        return QUESTIONS, a, hist, now, t0

    def test_web_mastery_uses_the_engine_exposures(self):
        from security_plus_engine import web_service as ws
        questions, a, hist, now, t0 = self.scenario()
        dim = mastery.dimension_for(a, POLICY)
        plain = mastery.concept_mastery(questions, hist, (), now)[a.concept_id][dim]["level"]
        self.assertEqual(plain, "demonstrated", "reproduction: without exposures the day-9 answer looks delayed")
        with tempfile.TemporaryDirectory() as d:
            near = Path(d) / "mock_exam_in_progress.json"
            evidence.record_exposures([{"record_type": "exposure", "exposure_id": "m:1", "item_id": a.question_id,
                                        "kind": "mcq", "context": "mock_exam",
                                        "timestamp": (t0 + timedelta(days=6)).isoformat()}],
                                      ws.exposure_ledger_path(near))
            exposures = ws.exposure_map(near, mock_history=[])
            engine = mastery.concept_mastery(questions, hist, (), now, exposures=exposures)[a.concept_id][dim]["level"]
            shown = ws.concept_mastery(questions, hist, (), now, near=near, mock_history=[])[a.concept_id][dim]["level"]
        self.assertEqual(engine, "emerging", "a mock showing 3 days before is not delayed retrieval")
        self.assertEqual(shown, engine, "the web display agrees with the adaptive engine")

    def test_today_plan_and_pages_pass_exposures(self):
        from unittest import mock
        from security_plus_engine import study_plan
        questions, a, hist, now, _ = self.scenario()
        marker = {a.question_id: [now - timedelta(days=1)]}
        real = mastery.concept_mastery
        with mock.patch.object(mastery, "concept_mastery", side_effect=real) as spy:
            study_plan.build_plan(questions, hist, (), (), now, exposures=marker)
        self.assertIs(spy.call_args.kwargs.get("exposures"), marker)
        source = (ROOT / "src" / "security_plus_engine" / "web_app.py").read_text(encoding="utf-8")
        self.assertNotIn("mastery.concept_mastery(", source, "web pages must use web_service.concept_mastery")
        self.assertIn("exposures=ws.exposure_map()", source[source.index("def page_today"):][:800])
