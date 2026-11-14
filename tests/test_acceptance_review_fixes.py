"""Regression tests for the acceptance-phase review findings AC-01, AC-02, AC-03 and AC-05
(docs/completion/final-run/review-acceptance-changes.md). Synthetic histories and static content only; never learner data."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import importlib.util
import itertools
import json
from pathlib import Path
import random
import unittest

from security_plus_engine import acronym_coverage, mastery
from security_plus_engine.main import QUESTIONS

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
BY_ID = {q.question_id: q for q in QUESTIONS}


@dataclass
class Q:
    question_id: str
    concept_id: str
    difficulty: str
    question_type: str = "scenario"
    purpose: str = "assessment"
    content_review: dict = field(default_factory=lambda: {"status": "independent_agent_reviewed"})
    retired: bool = False


BANK = [Q("M1", "X-C1", "medium"), Q("M2", "X-C1", "medium"), Q("M3", "X-C1", "medium"),
        Q("E1", "X-C1", "easy", "MCQ"), Q("E2", "X-C1", "easy", "MCQ"), Q("H1", "X-C1", "hard"),
        Q("H2", "X-C1", "hard")]


def att(qid, correct, conf, hours_ago, bank=None):
    bank = {q.question_id: q for q in (bank or BANK)}
    return {"question_id": qid, "concept_id": bank[qid].concept_id, "correct": correct, "confidence": conf,
            "answer": 1 if correct else 2, "timestamp": (NOW - timedelta(hours=hours_ago)).isoformat()}


def policy_with(record):
    p = mastery.load_policy()
    return {**p, **{k: v for k, v in p[record].items() if k in p}}


def level(hist, policy=None, bank=BANK, cid="X-C1"):
    return mastery.concept_mastery(bank, hist, (), NOW, policy=policy, compatibility={})[cid]


class AtRiskClearingTests(unittest.TestCase):
    """AC-01: re-answering the just-missed, just-revealed item must not clear at_risk."""

    BASE = [att("M1", True, "sure", 72), att("M2", True, "sure", 48), att("M2", False, "sure", 24)]

    def test_policy_records_v4_and_v3_reproduction(self):
        p = mastery.load_policy()
        self.assertEqual(p["policy_version"], 7)  # final audit FA-02/FA-03 v7 (intended); v4 rule kept and reproducible
        self.assertEqual(p["policy_v4"]["policy_version"], 4)
        self.assertIs(p["at_risk_clear_requires_new_evidence"], True)
        self.assertEqual(p["at_risk_clear_same_question_after_days"], p["retention_gap_days"])
        self.assertEqual(p["policy_v3"]["policy_version"], 3)
        self.assertIs(p["policy_v3"]["at_risk_clear_requires_new_evidence"], False)
        self.assertIs(p["policy_v2"]["at_risk_clear_requires_new_evidence"], False)
        self.assertIs(p["previous_policy"]["at_risk_clear_requires_new_evidence"], False)
        self.assertIn("AC-01", p["at_risk_clear_note"])

    def test_real_bank_repro_same_item_eleven_minutes_later_stays_at_risk(self):
        """Reviewer repro: Q0036 and Q3163 sure-correct 13 h apart; Q0036 missed, then sure-correct 11 min later."""
        # Mastery policy v6 runs on the reviewed evidence levels: Q0036 is now reviewed as an understanding item, so the
        # repro needs two real items of one concept whose reviewed level is application (Q0036/Q3163 when they still
        # are; otherwise the first such pair in the bank). The behaviour under test is unchanged.
        policy = mastery.load_policy()
        app = lambda q: q.purpose == "assessment" and not getattr(q, "retired", False) \
            and (q.content_review or {}).get("status") in mastery.VALIDATED \
            and mastery.dimension_for(q, policy) == "application"
        pairs = itertools.chain([("Q0036", "Q3163")], ((x.question_id, y.question_id) for x in QUESTIONS if app(x)
                                                       for y in QUESTIONS if y.concept_id == x.concept_id
                                                       and y.question_id > x.question_id and app(y)))
        first, second = next((x, y) for x, y in pairs if app(BY_ID[x]) and app(BY_ID[y])
                             and BY_ID[x].concept_id == BY_ID[y].concept_id)
        cid = BY_ID[first].concept_id
        # cycle 7 (engine-notes section 19): the recorded answer matches the stored correctness (was always 1)
        a = lambda qid, ok, h: {"question_id": qid, "concept_id": cid, "correct": ok, "confidence": "sure",
                                "answer": BY_ID[qid].correct_answer if ok else BY_ID[qid].correct_answer % 4 + 1,
                                "timestamp": (NOW - timedelta(hours=h)).isoformat()}
        hist = [a(first, True, 60), a(second, True, 47), a(first, False, 24), a(first, True, 24 - 11 / 60)]
        out = mastery.concept_mastery(QUESTIONS, hist, (), NOW)[cid]
        self.assertEqual(out["application"]["level"], "at_risk")
        self.assertIsNone(out["stage"])
        old = mastery.concept_mastery(QUESTIONS, hist, (), NOW, policy=policy_with("policy_v3"))[cid]
        self.assertEqual(old["application"]["level"], "demonstrated", "v3 (the old behaviour) cleared it")

    def test_same_item_does_not_clear_before_the_gap(self):
        for hours_later in (0.17, 1, 12, 24 * 6.9):
            with self.subTest(hours_later=hours_later):
                hist = self.BASE + [att("M2", True, "sure", 24 - hours_later)] if hours_later < 24 else \
                    [att("M1", True, "sure", 24 * 30), att("M2", True, "sure", 24 * 29),
                     att("M2", False, "sure", 24 * 10), att("M2", True, "sure", 24 * 10 - hours_later)]
                self.assertEqual(level(hist)["application"]["level"], "at_risk")

    def test_same_item_after_the_gap_clears(self):
        hist = [att("M1", True, "sure", 24 * 30), att("M2", True, "sure", 24 * 29), att("M2", False, "sure", 24 * 10),
                att("M2", True, "sure", 24 * 3)]
        self.assertEqual(level(hist)["application"]["level"], "demonstrated")

    def test_different_reviewed_item_of_the_dimension_clears(self):
        for qid in ("M1", "M3"):
            with self.subTest(qid=qid):
                # Policy v7 (FA-03, intended): M1 was answered 71 h before in BASE, so a re-answer is exposure only;
                # M1 first answered 9 days earlier (different item, outside the gap) clears, as M3 (never seen) does.
                base = self.BASE if qid == "M3" else [att("M1", True, "sure", 24 * 9)] + self.BASE[1:]
                self.assertEqual(level(base + [att(qid, True, "sure", 1)])["application"]["level"], "demonstrated")
        self.assertEqual(level(self.BASE + [att("M1", True, "sure", 1)])["application"]["level"], "at_risk")

    def test_guess_unsure_other_dimension_or_unreviewed_item_never_clears(self):
        bank = BANK + [Q("M9", "X-C1", "medium", content_review={"status": "agent_draft"})]
        for extra in (att("M1", True, "guess", 1), att("M3", True, "unsure", 1), att("H1", True, "sure", 1),
                      att("M9", True, "sure", 1, bank)):
            with self.subTest(extra=extra["question_id"]):
                self.assertEqual(level(self.BASE + [extra], bank=bank)["application"]["level"], "at_risk")

    def test_each_miss_needs_its_own_new_evidence(self):
        hist = [att("M1", True, "sure", 72), att("M2", True, "sure", 48), att("M1", False, "sure", 24),
                att("M2", False, "sure", 23), att("M2", True, "sure", 22)]
        self.assertEqual(level(hist)["application"]["level"], "at_risk", "M2's miss is not cleared by M2 itself")
        # FR-01 (final review): M1 was itself missed 3 h earlier, so its re-answer is not fresh evidence either —
        # missing both items and re-answering each shortly afterwards must NOT clear the misses.
        self.assertEqual(level(hist + [att("M1", True, "sure", 21)])["application"]["level"], "at_risk")
        # A sure-correct answer on a third, not-recently-missed item of the dimension is fresh and clears both.
        self.assertEqual(level(hist + [att("M1", True, "sure", 21), att("M3", True, "sure", 20)])
                         ["application"]["level"], "demonstrated")
        # The missed items themselves clear once the policy gap has passed (re-answered 8 days after the misses).
        late = [att("M1", False, "sure", 24 * 9), att("M2", False, "sure", 24 * 9 - 1), att("M1", True, "sure", 2)]
        base = [att("M1", True, "sure", 24 * 12), att("M2", True, "sure", 24 * 11)]
        self.assertEqual(level(base + late)["application"]["level"], "demonstrated")

    def test_v4_is_only_more_conservative_than_v3(self):
        rng = random.Random(704)
        ids = ["E1", "E2", "M1", "M2", "M3", "H1", "H2"]
        order = (None,) + mastery.CORE
        changed = 0
        for _ in range(400):
            hist = [att(rng.choice(ids), rng.random() < 0.7, rng.choice(["sure", "sure", "unsure", "guess", None]),
                        rng.uniform(0, 24 * 90)) for _ in range(rng.randint(1, 14))]
            # v4 is compared through its reproduction record: the live policy (v7) adds FA-03, tested separately
            a, b = level(hist, policy_with("policy_v3")), level(hist, policy_with("policy_v4"))
            for dim in mastery.CORE:
                if a[dim]["level"] != b[dim]["level"]:
                    changed += 1
                    self.assertEqual((a[dim]["level"], b[dim]["level"]), ("demonstrated", "at_risk"), (hist, dim))
            for dim in ("retention", "pbq", "calibration"):
                self.assertEqual(a[dim]["level"], b[dim]["level"], (hist, dim))
            self.assertLessEqual(order.index(b["stage"]), order.index(a["stage"]), hist)
        self.assertGreater(changed, 0)

    def test_policy_doc_documents_v4(self):
        doc = (ROOT / "docs" / "adaptive-policy.md").read_text(encoding="utf-8")
        self.assertIn("Mastery evidence policy v7", doc)  # heading follows policy_version; v4 section kept
        self.assertIn("Policy v4: at_risk is cleared only by new evidence", doc)
        self.assertIn("at_risk_clear_same_question_after_days", doc)


def independent_reachability():
    """Re-derive reachability from the live bank without mastery.reachability (cross-check)."""
    policy = mastery.load_policy()
    items = defaultdict(lambda: defaultdict(set))
    concepts = set()
    for q in QUESTIONS:
        if q.purpose != "assessment":
            continue
        concepts.add(q.concept_id)
        if getattr(q, "retired", False) or (q.content_review or {}).get("status") not in mastery.VALIDATED:
            continue
        items[q.concept_id][mastery.dimension_for(q, policy)].add(q.question_id)
    # policy v6 (Codex CX-1): one item per reviewed PBQ per concept and level, ONLY through reviewed subitem mappings
    # (data/pbq_subitems.json); the v5 task-level rule no longer counts (re-derived here)
    from security_plus_engine import pbq as pbq_engine
    subitems = json.loads(mastery.SUBITEMS_PATH.read_text(encoding="utf-8"))["items"] \
        if mastery.SUBITEMS_PATH.is_file() else {}
    for p in pbq_engine.load_pbqs():
        if (p.get("content_review") or {}).get("status") not in mastery.VALIDATED or p.get("retired"):
            continue
        for subs in subitems.get(p["pbq_id"], {}).values():
            for row in subs.values():
                if row.get("concepts") and row.get("level") in {"application", "advanced"}:
                    for cid in row["concepts"]:
                        if cid in concepts:
                            items[cid][row["level"]].add(p["pbq_id"])
    own = {c: {d for d in mastery.CORE if len(items[c][d]) >= 2} for c in concepts}
    return {c: own[c] | ({"foundational"} if own[c] & {"understanding", "application", "advanced"} else set())
            for c in concepts}


# 4.5-C01 was the example under v4; since policy v5 a PBQ makes it reachable. Content batches keep shrinking the
# unreachable set, so the example is the first concept the live bank cannot demonstrate (cross-checked below).
_LIVE_UNREACHABLE = mastery.reachability_summary(mastery.reachability(QUESTIONS))["unreachable_concepts"]
UNREACHABLE_EXAMPLE = _LIVE_UNREACHABLE[0] if _LIVE_UNREACHABLE else None


class ReachabilityTests(unittest.TestCase):
    """AC-02: concepts that can never demonstrate mastery with the live reviewed bank are reported, not hidden."""

    @classmethod
    def setUpClass(cls):
        if UNREACHABLE_EXAMPLE is None:
            raise unittest.SkipTest("every concept can demonstrate a core dimension; no unreachable example left")
        cls.reach = mastery.reachability(QUESTIONS)
        cls.summary = mastery.reachability_summary(cls.reach)
        cls.expected = independent_reachability()

    def test_live_bank_matches_an_independent_count(self):
        self.assertEqual(set(self.reach), set(self.expected))
        for cid, dims in self.expected.items():
            self.assertEqual(set(self.reach[cid]["reachable_dimensions"]), dims, cid)
        unreachable = sorted(c for c, d in self.expected.items() if not d)
        self.assertEqual(self.summary["unreachable_concepts"], unreachable)
        self.assertEqual(self.summary["unreachable_by_dimension"],
                         {d: sum(d not in v for v in self.expected.values()) for d in mastery.CORE})
        self.assertIn(UNREACHABLE_EXAMPLE, unreachable)
        # 41 under v4; 11 under v5 at its introduction (PBQ first attempts count as one application/advanced item),
        # then fewer as content batches landed. The literal pin became a moving target while batches are installed,
        # so the count is pinned to the committed report instead (regenerated by tools/content_backlog.py).
        committed = json.loads((ROOT / "docs" / "content-backlog.json").read_text(encoding="utf-8"))
        self.assertEqual(unreachable, committed["mastery_reachability"]["unreachable_concepts"],
                         "run: python3 tools/content_backlog.py")

    def test_unreachable_dimension_carries_reason_and_counts(self):
        row = self.reach[UNREACHABLE_EXAMPLE]
        self.assertFalse(row["reachable"])
        self.assertEqual(row["reason"], "insufficient_reviewed_items")
        for d in mastery.CORE:
            self.assertFalse(row[d]["reachable"])
            self.assertEqual(row[d]["reason"], "insufficient_reviewed_items")
            self.assertLess(row[d]["reviewed_items"], row[d]["needed"]) if d != "foundational" else None

    def test_concept_mastery_output_flags_unreachable_concept(self):
        cid = UNREACHABLE_EXAMPLE
        q = next(q for q in QUESTIONS if q.concept_id == cid and q.purpose == "assessment"
                 and (q.content_review or {}).get("status") in mastery.VALIDATED and not getattr(q, "retired", False))
        hist = [{"question_id": q.question_id, "concept_id": cid, "correct": True, "confidence": "sure", "answer": 1,
                 "timestamp": (NOW - timedelta(days=1)).isoformat()}]
        out = mastery.concept_mastery(QUESTIONS, hist, (), NOW)[cid]
        self.assertEqual(out["reachable_dimensions"], [])
        self.assertEqual(out["unreachable_reason"], "insufficient_reviewed_items")
        for d in mastery.CORE:
            self.assertEqual((out[d]["reachable"], out[d]["unreachable_reason"]), (False, "insufficient_reviewed_items"))
        self.assertIn("insufficient_reviewed_items", out["explanation"])

    def test_retired_unreviewed_and_knowledge_checks_never_make_a_dimension_reachable(self):
        bank = [Q("A1", "Y-C1", "medium"), Q("A2", "Y-C1", "medium", retired=True),
                Q("A3", "Y-C1", "medium", content_review={"status": "agent_draft"}),
                Q("A4", "Y-C1", "medium", purpose="knowledge_check"), Q("B1", "Y-C2", "medium"), Q("B2", "Y-C2", "medium")]
        r = mastery.reachability(bank)
        self.assertEqual(r["Y-C1"]["application"]["reviewed_items"], 1)
        self.assertEqual((r["Y-C1"]["reachable"], r["Y-C1"]["reason"]), (False, "insufficient_reviewed_items"))
        self.assertEqual(r["Y-C2"]["reachable_dimensions"], ["foundational", "application"])
        self.assertEqual(r["Y-C2"]["foundational"]["basis"], "implied")
        out = mastery.concept_mastery(bank, [att("A1", True, "sure", 2, bank)], (), NOW, compatibility={})["Y-C1"]
        self.assertEqual(out["unreachable_reason"], "insufficient_reviewed_items")
        reachable = mastery.concept_mastery(bank, [att("B1", True, "sure", 2, bank)], (), NOW, compatibility={})["Y-C2"]
        self.assertIsNone(reachable["unreachable_reason"])
        self.assertTrue(reachable["application"]["reachable"])
        self.assertEqual(reachable["understanding"]["unreachable_reason"], "insufficient_reviewed_items")

    def _tool(self, name):
        spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_content_backlog_reports_unreachable_concepts(self):
        data = self._tool("content_backlog").build()
        mr = data["mastery_reachability"]
        self.assertEqual(mr["unreachable_concepts"], self.summary["unreachable_concepts"])
        self.assertEqual(mr["unreachable_by_dimension"], self.summary["unreachable_by_dimension"])
        listed = sorted(c for r in data["backlog"] for c in r["mastery_unreachable"])
        self.assertEqual(listed, self.summary["unreachable_concepts"])
        committed = json.loads((ROOT / "docs" / "content-backlog.json").read_text(encoding="utf-8"))
        self.assertEqual(committed["mastery_reachability"], mr, "run: python3 tools/content_backlog.py")

    def test_acceptance_matrix_reports_unreachable_concepts(self):
        m = self._tool("acceptance_matrix").build()
        s = m["summary"]
        self.assertEqual(s["mastery_unreachable"], len(self.summary["unreachable_concepts"]))
        rows = {r["concept_id"]: r for r in m["concepts"]}
        self.assertFalse(rows[UNREACHABLE_EXAMPLE]["mastery_reachable"])
        self.assertEqual(rows[UNREACHABLE_EXAMPLE]["mastery_unreachable_reason"], "insufficient_reviewed_items")
        mi = s["mastery_intended"]  # policy v5 intended-level summary
        self.assertEqual(mi["complete_concepts"], sum(r["mastery_intended_complete"] for r in rows.values()))
        for d in mastery.CORE:
            self.assertEqual(mi["by_dimension"][d]["intended"],
                             sum(d in r["mastery_intended_dimensions"] for r in rows.values()))
            self.assertEqual(mi["by_dimension"][d]["reachable"],
                             sum(d in r["mastery_intended_dimensions"] and d in r["mastery_reachable_dimensions"]
                                 for r in rows.values()))
        self.assertEqual(sorted(c for c, r in rows.items() if not r["mastery_reachable"]),
                         [c for c in self.summary["unreachable_concepts"] if c in rows])
        for d in mastery.CORE:
            self.assertEqual(s["mastery_unreachable_by_dimension"][d],
                             sum(d in r["mastery_unreachable_dimensions"] for r in rows.values()))


class RetiredAcronymEvidenceTests(unittest.TestCase):
    """AC-03: retired items are never served, so they are never acronym evidence."""

    def test_live_retired_items_are_not_evidence(self):
        retired = {q.question_id for q in QUESTIONS if getattr(q, "retired", False)}
        self.assertTrue({"Q2285", "Q2341"} <= retired)
        keys = ("applied_assessments", "recall_assessments", "mention_only_assessments", "knowledge_checks")
        for e in acronym_coverage.build_report()["entries"]:
            for k in keys:
                self.assertFalse(retired & set(e[k]), (e["entry_id"], k))

    def test_analyze_skips_a_retired_question(self):
        content = acronym_coverage.load_static_content()
        inventory = json.loads((acronym_coverage.DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
        competency = json.loads((acronym_coverage.DATA / "sy0_701_acronym_competency.json").read_text(encoding="utf-8"))
        q = next(q for q in content["questions"] if q["question_id"] == "Q2341")
        live = dict(q, retired=False)
        content["questions"] = [x for x in content["questions"] if x["question_id"] != "Q2341"]
        entry = {"entries": [e for e in inventory["entries"] if e["entry_id"] == "ACR-251"]}
        with_live = acronym_coverage.analyze(entry, competency, dict(content, questions=content["questions"] + [live]))
        self.assertIn("Q2341", with_live[0]["applied_assessments"], "control: the unretired item would count")
        with_retired = acronym_coverage.analyze(entry, competency, dict(content, questions=content["questions"] + [q]))
        self.assertNotIn("Q2341", with_retired[0]["applied_assessments"])


class PolicyNoteWordingTests(unittest.TestCase):
    """AC-05: "only more conservative" is not true for v2 -> v3 (foundational implication)."""

    def test_change_note_and_doc_qualify_the_direction(self):
        note = mastery.load_policy()["change_note"]
        self.assertNotIn("levels can only become more conservative", note)
        self.assertIn("v2 -> v3 is NOT", note)
        doc = (ROOT / "docs" / "adaptive-policy.md").read_text(encoding="utf-8")
        self.assertIn("not for v2 -> v3", doc)

    def test_v3_really_relaxes_foundational(self):
        hist = [att("M1", True, "sure", 72), att("M2", True, "sure", 48)]
        self.assertEqual(level(hist, policy_with("policy_v2"))["foundational"]["level"], "none")
        self.assertEqual(level(hist)["foundational"]["level"], "demonstrated")


if __name__ == "__main__":
    unittest.main()
