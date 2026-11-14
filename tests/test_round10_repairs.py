"""Repair round 10 regression tests (2026-11-10): Codex cycle 10 CYC10-01..06 (docs/completion/codex/cycle10-result.md)
and the Claude M7 re-review MODES9-01..03 (docs/completion/codex/modes9-claude-review.md; MODES9-04 is in
tests/test_reveal_gate.py). Each reproduction is the auditor's / reviewer's own probe with a passing control; every
test fails on the pre-round-10 copy (engine-notes section 22). Histories that model a page carry the page's real
exposure rows (reveal-gate feedback rows, Adaptive owner showings). Synthetic data and temp dirs only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
import unittest
from datetime import datetime, timedelta, timezone

from security_plus_engine.main import QUESTIONS
from security_plus_engine import benchmark_log as bl, evidence, mastery, pbq, readiness
from security_plus_engine import readiness_tracker as rt, reveal_gate as gate
from security_plus_engine import test_sessions as ts, web_service as ws
from tests.test_test_sessions import TempData
from tests.test_round9_repairs import page_shaped

T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq.load_pbqs()}


def answer(q, t, **extra):
    return dict(question_id=q.question_id, concept_id=q.concept_id, answer=q.correct_answer, correct=True,
                confidence="sure", timestamp=t.isoformat(), content_fingerprint=evidence.content_fingerprint(q),
                **extra)


def showing(q, t, owner=None):
    r = dict(record_type="exposure", item_id=q.question_id, timestamp=t.isoformat())
    if owner:
        r.update(context="adaptive_open", owner_attempt_id=owner)
    return r


def family_mock(n=90):
    ui = evidence.UnitIndex(QUESTIONS)
    qs, mates, used = [], [], set()
    for q in QUESTIONS:
        if q.purpose != "assessment" or q.retired or (q.content_review or {}).get("status") not in evidence.VALIDATED:
            continue
        if not ui.mates(q.question_id) or ui.units[q.question_id] in used:
            continue
        qs.append(q)
        mates.append(ui.mates(q.question_id)[0])
        used.add(ui.units[q.question_id])
        if len(qs) == n:
            break
    m = dict(record_type="mock_exam", started_at=(T - timedelta(hours=2)).isoformat(),
             submitted_at=(T - timedelta(hours=1)).isoformat(), minutes_used=60, overall=dict(percent=100, items=n),
             unseen=dict(percent=100),
             items=[dict(id=q.question_id, kind="mcq", points=1, max=1, correct=True, answered=True,
                         chosen=q.correct_answer, confidence="sure", domain=q.domain,
                         content_fingerprint=evidence.content_fingerprint(q)) for q in qs])
    return m, mates


class Cyc1001ReadinessUnitRuleTests(unittest.TestCase):
    def test_family_reveal_gives_no_confident_first_attempt(self):
        a, b = B["Q3830"], B["Q0090"]
        rows = [answer(b, T - timedelta(hours=1))]
        for led, expect in (([], 1), ([showing(a, T - timedelta(hours=2))], 0)):
            r = readiness.readiness(QUESTIONS, rows, [], [], {b.domain: 100}, T, exposure_ledger=led,
                                    session_showings=[])
            tr = rt.build_tracker(QUESTIONS, rows, [], [], led, now=T, session_showings=[], matrix={})
            self.assertEqual(r["mcq"].get("unseen_sure", {}).get("total", 0), expect, led)
            self.assertEqual(tr["benchmarks"]["internal"][b.domain]["first_attempts"], expect, led)
            self.assertEqual(tr["evidence_accounting"]["mcq"]["positive_evidence"], expect, "tracker agrees")

    def test_all_family_revealed_mock_is_not_fresh(self):
        m, mates = family_mock()
        kw = dict(questions=QUESTIONS, validated_ids=set(B), duration_minutes=90)
        self.assertTrue(readiness.mock_evidence([m], T, **kw)["results"][0]["qualifying"], "control")
        led = [dict(record_type="exposure", item_id=i, timestamp=(T - timedelta(hours=3)).isoformat()) for i in mates]
        r = readiness.mock_evidence([m], T, exposure_ledger=led, **kw)["results"][0]
        self.assertFalse(r["qualifying"])
        self.assertEqual(r["fresh_items"], 0)


class Cyc1002AnsweredOwnerNeverExpiresTests(unittest.TestCase):
    def test_completed_answer_keeps_its_own_showing_exemption(self):
        q = B["Q6502"]
        t = T - timedelta(hours=2)
        row = answer(q, t, attempt_id="A")
        led = [showing(q, t - timedelta(minutes=1), "A")]
        for now in (t + timedelta(hours=1), t + timedelta(hours=13), t + timedelta(days=3)):
            ctx = evidence.build_context(QUESTIONS, [row], ledger=led, now=now)
            self.assertEqual((ctx.verdict(row).blocker, ctx.verdict(row, use="first_attempt").blocker), (None, None),
                             now)
        # every consumer agrees: the now=None exposure path (readiness) gives the same verdict
        legacy = readiness._exposure_times([row], (), (), led)
        self.assertIsNone(evidence.attempt_verdict(q, row, exposures=legacy, now=t + timedelta(hours=13)).blocker)

    def test_adaptive_ledger_keeps_spaced_mastery(self):
        qs = [B["Q6502"], B["Q6960"]]
        rows = [answer(q, T - timedelta(hours=15 - 13 * i), attempt_id=str(i)) for i, q in enumerate(qs)]
        led = [showing(q, T - timedelta(hours=15 - 13 * i, minutes=1), str(i)) for i, q in enumerate(qs)]
        for ledger in ([], led):
            ctx = evidence.build_context(QUESTIONS, rows, ledger=ledger, now=T)
            m = mastery.concept_mastery(QUESTIONS, rows, now=T, pbqs=[], subitems={}, exposures=ctx.exposures)
            self.assertEqual([ctx.verdict(r).blocker for r in rows], [None, None])
            self.assertEqual(m[qs[0].concept_id]["advanced"]["level"], "demonstrated", len(ledger))

    def test_orphaned_showing_still_expires_for_selection_only(self):
        q = B["Q6502"]
        led = [showing(q, T - timedelta(hours=13), "ORPHAN")]
        self.assertNotIn(q.question_id, evidence.seen_ids(evidence.collect_exposures(ledger=led,
                                                                                   now=T - timedelta(hours=12, minutes=5))))
        exp = evidence.collect_exposures(ledger=led, now=T)
        self.assertIn(q.question_id, evidence.seen_ids(exp))
        self.assertEqual(exp.tagged[q.question_id][0][1], ("open", "ORPHAN"), "the tag itself is never rewritten")
        other = answer(q, T - timedelta(hours=1), attempt_id="OTHER")
        self.assertEqual(evidence.attempt_verdict(q, other, exposures=exp, now=T).blocker, "revealed_repeat",
                         "another attempt still sees the orphaned showing")


class Cyc1003OwnShowingAndRevealTests(unittest.TestCase):
    def siblings(self):
        return B["Q3830"], B["Q0090"]

    def verdict(self, first, extra_ledger=()):
        a, b = self.siblings()
        t = T - timedelta(hours=2)
        rows, led = page_shaped([dict(first(a, t), attempt_id="A"),
                                 answer(b, t + timedelta(minutes=5), attempt_id="B")])
        led += [showing(a, t - timedelta(minutes=1), "A")] + list(extra_ledger)
        return evidence.build_context(QUESTIONS, rows, ledger=led, now=T).verdict(rows[1]).blocker

    def test_honest_correct_answer_with_its_own_showing_and_reveal(self):
        self.assertIsNone(self.verdict(answer))

    def test_every_other_reveal_still_blocks(self):
        wrong = lambda a, t: dict(answer(a, t), answer=a.correct_answer % len(a.options) + 1, correct=False)  # noqa
        cases = {"miss": wrong,
                 "guess": lambda a, t: dict(answer(a, t), confidence="guess"),
                 "unsure": lambda a, t: dict(answer(a, t), confidence="unsure")}
        for name, first in cases.items():
            with self.subTest(name):
                self.assertEqual(self.verdict(first), "revealed_repeat")
        a, _ = self.siblings()
        for name, row in (("mock", dict(record_type="exposure", item_id=a.question_id, context="reveal_mock_review",
                                        sitting="M", timestamp=(T - timedelta(hours=1, minutes=58)).isoformat())),
                          ("ledger", showing(a, T - timedelta(hours=1, minutes=58)))):
            with self.subTest(name):
                self.assertEqual(self.verdict(answer, [row]), "revealed_repeat")

    def test_real_writer_and_gate_flow(self):
        class Flow(TempData):
            def runTest(inner):
                a, b = self.siblings()
                ra, _ = ws.record_attempt(a, a.correct_answer, "sure", "fa-1")
                gate.question_feedback(a.question_id, a.correct_answer, where="adaptive_quiz", sitting="fa-1", ref="fa-1",
                                       shown_fingerprint=evidence.content_fingerprint(a))
                rb, _ = ws.record_attempt(b, b.correct_answer, "sure", "fb-1")
                self.assertIsNone(ws.evidence_context(ws.read_history()).verdict(rb).blocker)
        result = unittest.TestResult()
        Flow().run(result)
        self.assertEqual(result.failures + result.errors, [])


class Cyc1005InvalidClaimsAreExposureTests(unittest.TestCase):
    def test_only_a_valid_claim_uses_the_exemption(self):
        for label, change in (("clean", {}), ("provisional", {"provisional": True}),
                              ("unknown_version", {"content_fingerprint": "sha256:0000000000000000"}),
                              ("wrong_concept", {"concept_id": "AUDIT-WRONG"}),
                              ("future_shown", {"shown_at": (T + timedelta(days=9)).isoformat()})):
            rows = []
            for i, (a, b) in enumerate(zip([B["Q3830"], B["Q5027"]], [B["Q0090"], B["Q0091"]])):
                t = T - timedelta(days=3) + timedelta(hours=13 * i)
                rows += [dict(answer(a, t), **change), answer(b, t + timedelta(minutes=5))]
            h, led = page_shaped(rows)
            ctx = evidence.build_context(QUESTIONS, h, ledger=led, now=T)
            m = mastery.concept_mastery(QUESTIONS, h, now=T, pbqs=[], subitems={}, exposures=ctx.exposures)
            b = B["Q0091"]
            level = m.get(b.concept_id, {}).get(evidence.cognitive_level(b)[0], {}).get("level", "absent")
            with self.subTest(label):
                if label == "clean":
                    self.assertEqual(level, "demonstrated")
                else:
                    self.assertEqual([ctx.verdict(r).blocker for r in h][1::2], ["revealed_repeat"] * 2)
                    self.assertNotEqual(level, "demonstrated")


class Cyc1004PbqDefinitionIntegrityTests(unittest.TestCase):
    def good(self):
        p = PBQS["PBQ-0002"]
        rec = pbq.create_pbq_attempt(p, pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}), "sure",
                                     timestamp=(T - timedelta(days=1)).isoformat())
        rec["content_fingerprint"] = evidence.pbq_fingerprint(p)
        return p, rec

    def test_impossible_records_are_rejected(self):
        p, good = self.good()
        q = B["Q2526"]
        a = answer(q, T - timedelta(days=3))
        low = {**good, "score": .003, "fraction": round(.003 / good["max"], 4),
               "task_scores": {k: [.001, v[1], "incorrect"] for k, v in good["task_scores"].items()},
               "item_results": {k: {**v, "__task__": False} for k, v in good["item_results"].items()}}
        inf = {**good, "score": float("inf"), "max": float("inf"), "fraction": 1.0,
               "task_scores": {k: [float("inf"), float("inf"), "correct"] for k in good["task_scores"]}}
        nan = {**good, "fraction": float("nan")}
        tid = next(iter(good["task_scores"]))
        renamed = {**good, "task_scores": {"T-AUDIT": good["task_scores"][tid]} if len(good["task_scores"]) == 1 else
                   {**{k: v for k, v in good["task_scores"].items() if k != tid}, "T-AUDIT": good["task_scores"][tid]}}
        bigger = {**good, "score": good["score"] * 2, "max": good["max"] * 2,
                  "task_scores": {k: [v[0] * 2, v[1] * 2, v[2]] for k, v in good["task_scores"].items()}}
        m = mastery.concept_mastery(QUESTIONS, [a], [good], T)[q.concept_id]
        self.assertEqual((m["advanced"]["level"], m["pbq"]["level"]), ("demonstrated", "demonstrated"), "control")
        for label, r in (("low_score", low), ("nonfinite", inf), ("nan", nan), ("task ids", renamed),
                         ("max beyond the PBQ's points", bigger)):
            with self.subTest(label):
                self.assertTrue(evidence.pbq_score_problem(r, p))
                self.assertEqual(evidence.attempt_verdict(p, r, kind="pbq", now=T).blocker, "inconsistent_record")
                m = mastery.concept_mastery(QUESTIONS, [a], [r], T)[q.concept_id]
                self.assertNotEqual(m["advanced"]["level"], "demonstrated")
                self.assertEqual(readiness.pbq_evidence([r], T)["by_pbq"], {})

    def test_every_grader_output_still_passes(self):
        import random
        rnd = random.Random(10)
        for p in pbq.load_pbqs():
            for _ in range(5):
                resp = {}
                for t in p["tasks"]:
                    if "solution" in t and rnd.random() < .5:
                        resp[t["task_id"]] = t["solution"]
                    elif t["kind"] == "match":
                        resp[t["task_id"]] = {it["id"]: rnd.choice(t["choices"])["id"] for it in t["items"]}
                    elif t["kind"] == "multi_select":
                        resp[t["task_id"]] = [c["id"] for c in t["choices"] if rnd.random() < .5]
                rec = pbq.create_pbq_attempt(p, pbq.grade(p, resp), "sure")
                self.assertIsNone(evidence.pbq_score_problem(rec, p), (p["pbq_id"], resp))


class Cyc1006PbqInputGrammarFingerprintTests(unittest.TestCase):
    def test_rule_table_column_order_is_part_of_the_version(self):
        p = PBQS["PBQ-0001"]
        changed = copy.deepcopy(p)
        task = next(t for t in p["tasks"] if t["kind"] == "rule_table")
        edited = next(t for t in changed["tasks"] if t["kind"] == "rule_table")
        keys = list(task["columns"])
        i, j = keys.index("source"), keys.index("destination")
        keys[i], keys[j] = keys[j], keys[i]
        edited["columns"] = {k: edited["columns"][k] for k in keys}
        self.assertNotEqual(evidence.pbq_fingerprint(p), evidence.pbq_fingerprint(changed))
        planned = dict(kind="pbq", id=p["pbq_id"], content_fingerprint=evidence.pbq_fingerprint(p))
        self.assertTrue(ts._revised(planned, pbqs={p["pbq_id"]: changed}))
        r = pbq.create_pbq_attempt(p, pbq.grade(p, {task["task_id"]: task["reference_solution"]}), "sure",
                                   timestamp=(T - timedelta(days=1)).isoformat())
        r["content_fingerprint"] = evidence.pbq_fingerprint(p)
        self.assertIsNone(evidence.attempt_verdict(p, r, kind="pbq", now=T).blocker, "control")
        self.assertEqual(evidence.attempt_verdict(changed, r, kind="pbq", now=T).blocker, "unverified_version")
        for legacy in (evidence._legacy_pbq_fingerprint(p), evidence._sorted_content_fingerprint(p)):
            self.assertNotIn(legacy, evidence.pbq_fingerprints(changed), "order-blind fingerprints are not accepted")

    def test_every_grading_field_changes_the_fingerprint_and_metadata_does_not(self):
        for p in pbq.load_pbqs():
            base = evidence.pbq_fingerprint(p)
            for k in ("content_review", "difficulty", "estimated_minutes", "source", "competency", "objective_ids",
                      "concept_ids", "acronym_ids"):
                q = copy.deepcopy(p)
                q[k] = "AUDIT"
                self.assertEqual(evidence.pbq_fingerprint(q), base, (p["pbq_id"], k))
            for i, t in enumerate(p["tasks"]):
                for k in t:
                    q = copy.deepcopy(p)
                    q["tasks"][i][k] = ["AUDIT"] if not isinstance(t[k], list) else list(reversed(t[k])) + ["AUDIT"]
                    self.assertNotEqual(evidence.pbq_fingerprint(q), base, (p["pbq_id"], t["task_id"], k))
                for k, v in t.items():
                    if isinstance(v, dict) and len(v) > 1:  # any mapping's key order is grammar too
                        q = copy.deepcopy(p)
                        q["tasks"][i][k] = dict(reversed(list(v.items())))
                        self.assertNotEqual(evidence.pbq_fingerprint(q), base, (p["pbq_id"], t["task_id"], k, "order"))


class AdaptiveOwnShowingInAfterAnswerTests(unittest.TestCase):
    """Found while re-measuring with page-shaped histories (round 10): the record adaptive_session.after_answer judges
    lacked the page's attempt_id, so the Adaptive page's own owner-tagged showing made the just-given answer a
    revealed repeat; the 12 h spacing hold then had no eligible first answer and served a never-shown sibling minutes
    later, spending its first answer without spaced evidence (honest learners lost dimensions)."""

    def test_the_answer_judged_keeps_its_own_showing_and_the_hold_fires(self):
        from security_plus_engine import adaptive_session as session
        q, sib = B["Q0039"], B["Q3165"]
        self.assertEqual((q.concept_id, evidence.cognitive_level(q)[0]), (sib.concept_id,
                                                                          evidence.cognitive_level(sib)[0]))
        now = T - timedelta(hours=1)
        led = [showing(q, now - timedelta(seconds=30), "A-own")]
        exp = evidence.collect_exposures(ledger=led, now=now)
        rec, _ = session.after_answer(q, q.correct_answer, "sure", [], (), now, None, objective=q.objective_id,
                                      questions=QUESTIONS, exposures=exp, attempt_id="A-own")
        self.assertEqual(rec["attempt_id"], "A-own")
        self.assertIsNone(evidence.attempt_verdict(q, rec, exposures=evidence.all_exposures([rec], (), (), (), exp,
                                                                                            now), now=now).blocker)
        held = mastery.spacing_holds(QUESTIONS, [rec], now, exposures=exp)
        self.assertTrue(held(sib), "the never-shown sibling is held for the 12 h spacing")
        bare = {k: v for k, v in rec.items() if k != "attempt_id"}  # the pre-round-10 record shape
        self.assertFalse(mastery.spacing_holds(QUESTIONS, [bare], now, exposures=exp)(sib), "the defect (control)")


class Modes903ScaledScoreTests(unittest.TestCase):
    def test_scaled_scores_are_refused_raw_counts_kept(self):
        for value in ("750/900", "820/900", "100/900", "300/250"):
            with self.subTest(value), self.assertRaises(bl.BenchmarkError):
                bl.parse_score(value)
        with self.assertRaises(bl.BenchmarkError):
            bl.parse_domain_scores(["2=600/900"])
        self.assertEqual(bl.parse_score("68/90"), (75.6, {"correct": 68, "total": 90}))
        self.assertEqual(bl.parse_score("70/90")[0], 77.8)
        self.assertEqual(bl.parse_score("150/200")[0], 75.0)


if __name__ == "__main__":
    unittest.main()
