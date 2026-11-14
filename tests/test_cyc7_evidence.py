"""Codex cycle-7 (high-effort) re-audit CYC7-01..CYC7-06 regression tests (2026-11-09; synthetic data, nothing
written). Each reproduction is the audit's own probe; all fail on the pre-cycle-7 copy (engine-notes section 19).

Root causes fixed once in evidence.py: one strict exposure source (collect_exposures, tagged and fail-closed), a
verdict that re-derives correctness / concept / purpose, own-showing-aware prior exposure with an answer-time cutoff,
and independence units (scenario family, else content) for every distinctness count."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, learning, mastery, pbq, readiness, web_service

T = datetime(2026, 11, 9, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}
VALID = [q for q in QUESTIONS if q.purpose == "assessment" and not q.retired
         and q.content_review.get("status") in evidence.VALIDATED]


def attempt(q, when, correct=True, confidence="sure", **extra):
    return dict(question_id=q.question_id, concept_id=q.concept_id,
                answer=q.correct_answer if correct else q.correct_answer % 4 + 1, correct=correct,
                confidence=confidence, timestamp=when.isoformat(), content_fingerprint=evidence.content_fingerprint(q),
                **extra)


def pair(ids):
    qs = [B[i] for i in ids]
    return qs, [attempt(q, T - timedelta(days=2 - i)) for i, q in enumerate(qs)]


def snapshot(qs, rows, cid=None):
    cid = cid or qs[0].concept_id
    ctx = evidence.build_context(qs, rows, now=T)
    m = mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={})
    s = learning.learning_state(rows, {q.concept_id for q in qs}, now=T, context=ctx)
    r = readiness.mcq_evidence(qs, rows, T).get("unseen_sure", {})
    return ([ctx.verdict(a).blocker for a in rows], m.get(cid, {}).get("foundational", {}).get("level", "absent"),
            s.get(cid, {}).get("status"), r.get("correct", 0), r.get("total", 0))


def make_mock(qs, chosen=True):
    """The audit's mock; `chosen` adds the learner's recorded choice, as mock_exam.score_session stores it."""
    items = [dict(id=q.question_id, kind="mcq", points=1, max=1, correct=True, answered=True, confidence="sure",
                  domain=q.domain, content_fingerprint=evidence.content_fingerprint(q),
                  **({"chosen": q.correct_answer} if chosen else {})) for q in qs]
    return dict(record_type="mock_exam", started_at=(T - timedelta(hours=2)).isoformat(),
                submitted_at=(T - timedelta(hours=1)).isoformat(), minutes_used=60,
                overall=dict(percent=100, items=len(items)), unseen=dict(percent=100), items=items)


def assess(m, qs, study=()):
    return readiness.mock_evidence([m], T, validated_ids={q.question_id for q in qs}, questions=qs,
                                   study_history=study, duration_minutes=90)["results"][0]


class CYC701OpenSittingExposureTests(unittest.TestCase):
    """CYC7-01: reveals in another mode during an open mock, and PBQ first-attempt ordering by shown_at."""

    def test_codex_reproduction_reveal_during_the_sitting_is_not_fresh(self):
        qs = VALID[:90]
        m = make_mock(qs)
        self.assertTrue(assess(m, qs)["qualifying"], "control: a clean mock qualifies")
        for minutes in (-1, 20):
            when = learning.utc_time(m["started_at"]) + timedelta(minutes=minutes)
            r = assess(m, qs, [attempt(q, when, False, provisional=True) for q in qs])
            self.assertFalse(r["qualifying"], minutes)
            self.assertEqual(r["fresh_items"], 0, minutes)
            self.assertIn("not_fresh", r["rejected"])

    def test_codex_reproduction_interleaved_practice_leaves_no_pbq_first_attempt(self):
        qs = VALID[:90]
        m = make_mock(qs)
        # FL-11a (2026-11-12): a PBQ with no revision row. PBQ-0001 (the first) was revised by replace_pbq, so these
        # fingerprint-less rows dated before that revision are rightly historical practice (OQ-1), not first attempts.
        from security_plus_engine import evidence
        revised = evidence.load_content_revisions()
        p = next(x for x in pbq.load_pbqs() if not revised.get(x["pbq_id"]))
        practice = dict(record_type="pbq_attempt", pbq_id=p["pbq_id"], mode="practice",
                        timestamp=(T - timedelta(hours=1, minutes=40)).isoformat(), fraction=0, confidence="sure")
        pm = dict(m, items=m["items"] + [dict(id=p["pbq_id"], kind="pbq", points=0.9, max=1, confidence="sure")],
                  overall=dict(percent=round(100 * 90.9 / 91, 1), items=91))
        # round 13 (owner Q7): the mock PBQ's ORIGINAL RESPONSE RECORD (the native PBQ row the mock submit writes) is
        # its first attempt; the mock record's points are derived from it
        native = dict(record_type="pbq_attempt", pbq_id=p["pbq_id"], mode="mock_exam", fraction=0.9, confidence="sure",
                      timestamp=m["submitted_at"], shown_at=m["started_at"])
        r = readiness.pbq_evidence([practice, native], T, mock_history=[pm])
        self.assertEqual(r["by_pbq"], {})
        self.assertEqual(readiness.pbq_evidence([native], T, mock_history=[pm])["by_pbq"], {p["pbq_id"]: 90.0},
                         "control: without the interleaved practice the mock is the first attempt")


class CYC702ReDerivedCorrectnessTests(unittest.TestCase):
    """CYC7-02: stored correct / concept_id were trusted."""

    def test_codex_reproduction_malformed_attempts_give_no_evidence(self):
        # data update (W-APPLY step 3): Q1733/Q1734 are one installed scenario family (FAM-D235-0182, CYC8-04), so the
        # control uses Q1733 + Q3771 (same concept 5.4-C16 and level, different independence units)
        qs, base = pair(("Q1733", "Q3771"))
        self.assertEqual(snapshot(qs, base)[1:], ("demonstrated", "supported", 2, 2), "control")
        for mode in ("missing_answer", "wrong_answer", "wrong_concept"):
            rows, used, cid = [dict(a) for a in base], qs, qs[0].concept_id
            if mode == "missing_answer":
                for a in rows:
                    a.pop("answer")
            if mode == "wrong_answer":
                for a, q in zip(rows, qs):
                    a["answer"] = q.correct_answer % 4 + 1
            if mode == "wrong_concept":
                used, cid = qs + [B["Q0084"]], B["Q0084"].concept_id
                for a in rows:
                    a["concept_id"] = cid
            blockers, level, status, correct, total = snapshot(used, rows, cid)
            with self.subTest(mode=mode):
                self.assertTrue(all(blockers), blockers)
                # round 13 (owner Q2): a non-conforming record never changes the review schedule, so the concept has
                # no learning state at all (previously "learning": the rejected rows still scheduled reviews)
                self.assertEqual((level, status, correct), ("absent", None, 0))

    def test_verdict_carries_bank_concept_and_derived_correctness(self):
        q = VALID[0]
        v = evidence.attempt_verdict(q, attempt(q, T - timedelta(days=1)), now=T, exposures={})
        self.assertEqual((v.eligible, v.correct, v.concept_id), (True, True, q.concept_id))
        miss = dict(attempt(q, T - timedelta(days=1)), correct=False)  # contradicts its answer
        v = evidence.attempt_verdict(q, miss, now=T, exposures={})
        # round 13 (owner decision 2026-11-11): a stored "incorrect" whose answer is the key is REJECTED, not a miss
        self.assertEqual((v.eligible, v.blocker), (False, "inconsistent_record"))


class CYC703KnowledgeCheckTests(unittest.TestCase):
    """CYC7-03: knowledge checks established displayed support and qualified as mock assessments."""

    def test_codex_reproduction_knowledge_checks_never_support_or_qualify(self):
        qs, rows = pair(("Q0141", "Q0142"))
        self.assertEqual([q.purpose for q in qs], ["knowledge_check", "knowledge_check"])
        ctx = evidence.build_context(QUESTIONS, rows, now=T)
        self.assertEqual([ctx.verdict(a).blocker for a in rows], ["not_assessment", "not_assessment"])
        s = web_service.concept_evidence(qs[0].concept_id, rows, now=T, context=ctx)
        self.assertEqual((s["status"], s["distinct_sure_correct"]), ("learning", 0))
        kcs = [q for q in QUESTIONS if q.purpose == "knowledge_check"
               and q.content_review.get("status") in evidence.VALIDATED][:90]
        r = assess(make_mock(kcs), kcs)
        self.assertFalse(r["qualifying"])
        self.assertIn("item_not_assessment", r["rejected"])


class CYC704MalformedExposureTests(unittest.TestCase):
    """CYC7-04: a ledger row with an invalid timestamp was silently dropped (fail open)."""

    def test_codex_reproduction_malformed_exposure_taints_the_item(self):
        qs, rows = pair(("Q1733", "Q1734"))
        good = [dict(record_type="exposure", item_id=a["question_id"],
                     timestamp=(learning.utc_time(a["timestamp"]) - timedelta(hours=1)).isoformat()) for a in rows]
        bad = [dict(r, timestamp={}) for r in good]
        for ledger in (good, bad):
            ctx = evidence.build_context(qs, rows, ledger=ledger, now=T)
            s = learning.learning_state(rows, {qs[0].concept_id}, now=T, context=ctx)
            m = mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={}, exposures=ctx.exposures)
            self.assertTrue(all(ctx.verdict(a).blocker for a in rows))
            self.assertEqual(s[qs[0].concept_id]["status"], "learning")
            self.assertEqual(m.get(qs[0].concept_id, {}).get("foundational", {}).get("level", "absent"), "absent")
        self.assertEqual(evidence.build_context(qs, rows, ledger=bad, now=T).exposures.tainted,
                         {"Q1733", "Q1734"})

    def test_rows_that_name_no_item_cannot_build_a_context(self):
        for row in ({"record_type": "exposure", "item_id": None, "timestamp": T.isoformat()},
                    {"record_type": "not_exposure", "item_id": "Q1733", "timestamp": T.isoformat()}, "junk"):
            with self.subTest(row=row), self.assertRaises(evidence.MalformedExposure):
                evidence.build_context(VALID[:2], [], ledger=[row], now=T)
        with self.assertRaises(evidence.MalformedExposure):
            evidence.collect_exposures(mock_history=[{"record_type": "mock_exam", "items": [{"kind": "mcq"}]}])


class CYC705MockFlagTests(unittest.TestCase):
    """CYC7-05: contradictory answered flags and lost provisional flags in mock validation."""

    def test_codex_reproduction(self):
        qs = VALID[:90]
        for mode in ("all_guess", "guesses_marked_unanswered", "provisional_mock"):
            m = make_mock(qs)
            for it in m["items"]:
                it["confidence"] = "guess" if mode != "provisional_mock" else "sure"
                if mode == "guesses_marked_unanswered":
                    it["answered"] = False
                if mode == "provisional_mock":
                    it["provisional"] = True
            if mode == "provisional_mock":
                m["provisional"] = True
            r = assess(m, qs)
            with self.subTest(mode=mode):
                self.assertFalse(r["qualifying"], r["rejected"])
        self.assertIn("contradictory_answered", assess(
            dict(make_mock(qs), items=[dict(it, answered=False) for it in make_mock(qs)["items"]]), qs)["rejected"])
        prov = make_mock(qs)
        prov["provisional"] = True
        self.assertIn("item_provisional", assess(prov, qs)["rejected"], "a provisional sitting flag survives")


class CYC706IndependenceTests(unittest.TestCase):
    """CYC7-06: distinctness by question_id only."""

    def test_codex_reproduction_identical_content_is_one_question(self):
        q = B["Q6502"]
        clone = replace(q, question_id="AUDIT-CLONE")
        rows = [attempt(q, T - timedelta(days=2)), attempt(clone, T - timedelta(days=1))]
        m = mastery.concept_mastery([q, clone], rows, now=T, pbqs=[], subitems={})[q.concept_id]
        self.assertTrue(evidence.content_fingerprint(q) == evidence.content_fingerprint(clone))
        self.assertNotEqual(m["advanced"]["level"], "demonstrated")

    def test_synthetic_family_counts_once_everywhere(self):
        qs, rows = pair(("Q1733", "Q1734"))
        cid = qs[0].concept_id
        fam = {"Q1733": "FAM-X", "Q1734": "FAM-X"}
        # data update (W-APPLY step 3): the families file is now installed (it groups this very pair), so "no family
        # file" is stated explicitly as families={}
        self.assertEqual(mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={}, families={})[cid]
                         ["foundational"]["level"], "demonstrated", "control: no family file, two distinct contents")
        m = mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={}, families=fam)[cid]
        self.assertNotEqual(m["foundational"]["level"], "demonstrated")
        ctx = evidence.build_context(qs, rows, now=T, families=fam)
        self.assertEqual(learning.learning_state(rows, {cid}, now=T, context=ctx)[cid]["status"], "learning")
        reach = mastery.reachability(qs, families=fam)[cid]["foundational"]
        self.assertLess(reach["mcq_items"], 2)
        other = {"Q1733": "FAM-X"}  # an item outside every family is its own family
        self.assertEqual(mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={}, families=other)[cid]
                         ["foundational"]["level"], "demonstrated")

    def test_family_file_validation_fails_closed(self):
        self.assertTrue(evidence.validate_families({"families": {"A": ["Q1"], "B": ["Q1"]}}))
        self.assertTrue(evidence.validate_families({"families": {"A": "Q1"}}))
        self.assertEqual(evidence.validate_families({"families": {"A": ["Q1", "Q2"]}}), [])
        self.assertEqual(evidence.independence_unit(B["Q1733"], {"Q1733": "F"}), "family:F")


class OneExposureSourceTests(unittest.TestCase):
    """Cycle 7 (3): collect_exposures is the one source; open test-session showings join it, and a showing tagged
    with the answer's own attempt_id is that answer's own showing (never prior exposure)."""

    def test_session_showings_and_own_showing(self):
        q = VALID[0]
        a = dict(attempt(q, T - timedelta(hours=1)), attempt_id="A-1")
        before = {"record_type": "exposure", "item_id": q.question_id,
                  "timestamp": (T - timedelta(hours=1, minutes=2)).isoformat()}
        seen = evidence.collect_exposures([a], session_showings=[dict(before, attempt_id="A-1")], now=T)
        self.assertIsNone(evidence.attempt_verdict(q, a, exposures=seen, now=T).blocker, "own showing")
        seen = evidence.collect_exposures([a], session_showings=[before], now=T)
        self.assertEqual(evidence.attempt_verdict(q, a, exposures=seen, now=T).blocker, "revealed_repeat")
        ctx = evidence.build_context([q], [a], session_showings=[before], now=T)
        self.assertEqual(ctx.verdict(a).blocker, "revealed_repeat")


class OpenSessionShowingTests(unittest.TestCase):
    """MODES6-02: open test-session showings (test_sessions.open_showing_exposures rows) join the one exposure
    source; the owner attempt stays eligible, every other attempt sees the showing; malformed docs fail closed."""

    def test_owner_exemption_and_other_attempts(self):
        q = VALID[0]
        shown = (T - timedelta(hours=2)).isoformat()
        row = {"item_id": q.question_id, "kind": "mcq", "shown_at": shown, "sitting": "S-1",
               "owner_attempt_id": "OWN-1", "context": "objective_test_open"}
        own = dict(attempt(q, T - timedelta(hours=1)), attempt_id="OWN-1")
        other = dict(attempt(q, T - timedelta(hours=1)), attempt_id="OTHER-1")
        ctx = evidence.build_context([q], [own], session_showings=[row], now=T)
        self.assertIsNone(ctx.verdict(own).blocker, "the owner's own first answer stays eligible")
        ctx = evidence.build_context([q], [other], session_showings=[row], now=T)
        self.assertEqual(ctx.verdict(other).blocker, "revealed_repeat")
        bad = dict(row, shown_at="not a time")
        self.assertIn(q.question_id, evidence.collect_exposures(session_showings=[bad]).tainted)
        with self.assertRaises(evidence.MalformedExposure):
            evidence.collect_exposures(session_showings=[dict(row, item_id=None)])

    def test_load_context_reads_open_sessions_and_fails_closed(self):
        import tempfile
        from security_plus_engine import test_sessions as ts
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(evidence.open_session_showings(d), [])
            ctx = evidence.load_context(VALID[:1], [], now=T, directory=d)
            self.assertEqual(dict(ctx.exposures), {})
            (_Path(d) / ts.SESSIONS_NAME).write_text("{not json")
            with self.assertRaises(evidence.MalformedExposure):
                evidence.load_context(VALID[:1], [], now=T, directory=d)

    def test_real_open_showing_rows_are_consumed(self):
        from security_plus_engine import test_sessions as ts
        q = VALID[0]
        doc = {"schema": 1, "sessions": {"objective_test": {
            "status": "in_progress", "session_id": "S-9", "responses": {},
            "shown": {"0": (T - timedelta(hours=3)).isoformat()},
            "items": [{"id": q.question_id, "kind": "mcq", "attempt_id": "OWN-9"}]}}}
        rows = ts.open_showing_exposures(doc, {"schema": 1, "objectives": {}})
        seen = evidence.collect_exposures(session_showings=rows, now=T)
        self.assertEqual(seen.tagged[q.question_id][0][1], ("open", "OWN-9"))


if __name__ == "__main__":
    unittest.main()
