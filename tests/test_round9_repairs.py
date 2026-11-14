"""Repair round 9 regression tests (2026-11-10): Codex cycle 9 CYC9-01..04 (docs/completion/codex/cycle9-result.md),
the Claude M7 re-review MODES8-01/02/04/05 (docs/completion/codex/modes7b-claude-review.md; MODES8-03 is in
tests/test_reveal_gate.py), B-21 (planner data dir) and MV-01 (docs/completion/mastery-validity/report.md). Each
reproduction is the auditor's / reviewer's own probe with a passing control; every test fails on the pre-round-9 copy
(engine-notes section 21). Synthetic data and temp dirs only; learner data is never touched."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, mastery, mock_exam, pbq, readiness
from security_plus_engine import test_sessions as ts, web_service as ws
from tests.test_test_sessions import TempData

T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq.load_pbqs()}


def answer(q, when, **extra):
    return dict(question_id=q.question_id, concept_id=q.concept_id, answer=q.correct_answer, correct=True,
                confidence="sure", timestamp=when.isoformat(), content_fingerprint=evidence.content_fingerprint(q),
                **extra)


def guess(q, when, **extra):
    return dict(answer(q, when, **extra), answer=q.correct_answer % len(q.options) + 1, correct=False,
                confidence="guess")


def level(qs, rows, dim=None, **kw):
    m = mastery.concept_mastery(qs, rows, now=T, pbqs=[], subitems={}, **kw)
    return m.get(qs[0].concept_id, {}).get(dim or evidence.cognitive_level(qs[0])[0], {}).get("level", "absent")


def full_pbq_record(pid="PBQ-0002", when=None, **extra):
    p = PBQS[pid]
    rec = pbq.create_pbq_attempt(p, pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}), "sure",
                                 timestamp=(when or T - timedelta(days=1)).isoformat())
    # FL-11a (2026-11-13): stamp the version shown, as production writers do; PBQ-0002 now has a recorded revision,
    # so an unstamped record is a superseded legacy attempt (OQ-1). Callers may still override it via **extra.
    rec["content_fingerprint"] = evidence.pbq_fingerprint(p)
    rec.update(extra)
    return p, rec


class Cyc901ReadinessStrictParsingTests(unittest.TestCase):
    def test_malformed_study_row_taints_readiness_too(self):
        q = B["Q6502"]
        a = answer(q, T - timedelta(days=1))
        malformed = dict(question_id=[q.question_id], timestamp={}, provisional=True)
        self.assertEqual(readiness.readiness([q], [a], [], [], {q.domain: 100}, T, session_showings=[])["mcq"]
                         ["unseen_sure"]["total"], 1, "control")
        self.assertEqual(evidence.build_context([q], [malformed, a], now=T).verdict(a).blocker, "exposure_unknown_time")
        r = readiness.readiness([q], [malformed, a], [], [], {q.domain: 100}, T, session_showings=[])
        self.assertNotIn("unseen_sure", r["mcq"])

    def test_non_object_ledger_row_fails_closed(self):
        q = B["Q6502"]
        with self.assertRaises(evidence.MalformedExposure):
            readiness.readiness([q], [answer(q, T - timedelta(days=1))], [], [], {q.domain: 100}, T,
                                exposure_ledger=[None], session_showings=[])


class Cyc902ShowingTimeTests(unittest.TestCase):
    def history(self, shown_at):
        h = []
        for i, q in enumerate([B["Q6502"], B["Q6960"]]):
            when = T - timedelta(days=3 - i)
            h.append(dict(answer(q, when - timedelta(minutes=1)), provisional=True))
            h.append(answer(q, when, attempt_id=q.question_id, **({"shown_at": shown_at(when)} if shown_at else {})))
        return h

    def test_impossible_showing_times_never_make_a_reveal_look_old(self):
        qs = [B["Q6502"], B["Q6960"]]
        for label, f in (("future", lambda w: (T + timedelta(days=100)).isoformat()),
                         ("after the answer", lambda w: (w + timedelta(minutes=5)).isoformat()),
                         ("unparseable", lambda w: "not a time")):
            with self.subTest(label):
                h = self.history(f)
                ctx = evidence.build_context(qs, h, now=T)
                self.assertEqual([ctx.verdict(a).blocker for a in h[1::2]], ["invalid_shown_time"] * 2)
                self.assertEqual(level(qs, h), "absent")
        h = self.history(lambda w: (w - timedelta(seconds=30)).isoformat())  # control: a valid earlier showing
        self.assertEqual([evidence.build_context(qs, h, now=T).verdict(a).blocker for a in h[1::2]],
                         ["revealed_repeat"] * 2)

    def test_pbq_future_showing(self):
        p, rec = full_pbq_record()
        seen = evidence.collect_exposures(ledger=[dict(record_type="exposure", item_id=p["pbq_id"],
                                                       timestamp=(T - timedelta(days=1, minutes=1)).isoformat())], now=T)
        v = lambda r: evidence.attempt_verdict(p, r, kind="pbq", positive=True, exposures=seen, now=T).blocker  # noqa
        self.assertEqual(v(rec), "revealed_repeat")
        self.assertEqual(v(dict(rec, shown_at=(T + timedelta(days=100)).isoformat())), "invalid_shown_time")


class Cyc903PbqScoreConsistencyTests(unittest.TestCase):
    def eight(self):
        chosen, comps = [], set()
        for p in pbq.load_pbqs():
            c = p.get("competency") or p["pbq_id"]
            if c not in comps:
                chosen.append(p)
                comps.add(c)
            if len(chosen) == 8:
                break
        return [pbq.create_pbq_attempt(p, pbq.grade(p, {}), "sure", timestamp=(T - timedelta(days=1)).isoformat())
                for p in chosen]

    def test_fraction_contradicting_score_never_passes_the_pbq_gate(self):
        rows = [dict(r, fraction=1.0) for r in self.eight()]
        r = readiness.readiness([B["Q6502"]], [], rows, [], {"3.0": 100}, T, session_showings=[])
        self.assertFalse(next(g["met"] for g in r["gates"] if g["gate"] == "pbq"))
        self.assertEqual(r["pbq"]["by_pbq"], {})

    def test_zero_overall_with_full_task_results_promotes_nothing(self):
        q = B["Q2526"]
        _, good = full_pbq_record()
        m = mastery.concept_mastery(QUESTIONS, [answer(q, T - timedelta(days=3))], [good], T)[q.concept_id]
        self.assertEqual((m["advanced"]["level"], m["pbq"]["level"]), ("demonstrated", "demonstrated"), "control")
        bad = dict(good, score=0, fraction=0)
        m = mastery.concept_mastery(QUESTIONS, [answer(q, T - timedelta(days=3))], [bad], T)[q.concept_id]
        self.assertNotEqual(m["advanced"]["level"], "demonstrated")
        self.assertNotEqual(m["pbq"]["level"], "demonstrated")

    def test_score_problems(self):
        _, good = full_pbq_record()
        self.assertIsNone(evidence.pbq_score_problem(good))
        for p in pbq.load_pbqs():  # every grader output is consistent (no false rejections)
            for resp in ({}, {t["task_id"]: t.get("solution") for t in p["tasks"] if "solution" in t}):
                self.assertIsNone(evidence.pbq_score_problem(pbq.create_pbq_attempt(p, pbq.grade(p, resp), "sure")))
        tid = next(iter(good["task_scores"]))
        for bad in (dict(good, fraction=1.5), dict(good, score=good["max"] + 1), dict(good, max=0),
                    dict(good, task_scores={**good["task_scores"], tid: [9e9, 1, "x"]}),
                    dict(good, item_results={tid: {"__task__": True}},
                         task_scores={**good["task_scores"], tid: [0, good["task_scores"][tid][1], "incorrect"]},
                         score=good["score"] - good["task_scores"][tid][0],
                         fraction=round((good["score"] - good["task_scores"][tid][0]) / good["max"], 4))):
            self.assertTrue(evidence.pbq_score_problem(bad))
        self.assertIsNone(evidence.pbq_score_problem({"fraction": 0.9}), "a minimal record is checked for range only")


class Cyc904RevisionFingerprintTests(unittest.TestCase):
    def test_only_a_matching_revision_row_explains_a_fingerprint(self):
        revs = evidence.load_content_revisions()
        q = B["Q1194"]
        a = dict(answer(q, T - timedelta(days=1)), content_fingerprint="sha256:0000000000000000")
        self.assertTrue(revs.get("Q1194"), "the item has a revision row")
        self.assertEqual(evidence.build_context([q], [a], now=T).verdict(a).blocker, "unverified_version")
        self.assertNotIn("unseen_sure", readiness.mcq_evidence([q], [a], T))
        old = dict(a, content_fingerprint=revs["Q1194"][0]["previous_fingerprint"])
        self.assertEqual(evidence.build_context([q], [old], now=T).verdict(old).blocker, "superseded_version")
        kept = next(r for rows in revs.values() for r in rows if not r["invalidates_prior_evidence"]
                    and r["previous_fingerprint"])
        q2 = B[kept["question_id"]]
        a2 = dict(answer(q2, T - timedelta(days=1)), content_fingerprint=kept["previous_fingerprint"])
        self.assertIsNone(evidence.build_context([q2], [a2], now=T).verdict(a2).blocker,
                          "a version the ledger names as non-invalidating keeps its key (control)")


class Modes801PbqContentFingerprintTests(unittest.TestCase):
    def test_review_metadata_never_voids_evidence_but_content_does(self):
        p, rec = full_pbq_record(content_fingerprint=evidence.pbq_fingerprint(PBQS["PBQ-0002"]))
        v = lambda item: evidence.attempt_verdict(item, rec, kind="pbq", revisions={}, now=T).blocker  # noqa
        human = copy.deepcopy(p)
        human["content_review"]["status"] = "human_verified"
        self.assertIsNone(v(human), "a review upgrade alone")
        self.assertIsNone(v(dict(copy.deepcopy(p), difficulty="hard", estimated_minutes=99)), "other metadata")
        self.assertEqual(v(dict(p, debrief=p["debrief"] + " x")), "unverified_version", "a content change")
        t0 = copy.deepcopy(p)
        t0["tasks"][0]["points"] = t0["tasks"][0]["points"] + 1
        self.assertEqual(v(t0), "unverified_version", "a grading change")
        legacy = dict(rec, content_fingerprint=evidence._legacy_pbq_fingerprint(p))
        self.assertIsNone(evidence.attempt_verdict(p, legacy, kind="pbq", revisions={}, now=T).blocker,
                          "a record written before MODES8-01 on an unchanged PBQ stays verifiable")

    def test_mock_with_upgraded_pbqs_still_qualifies(self):
        form = mock_exam.assemble_form(QUESTIONS, list(PBQS.values()), [], [], mock_exam.load_profile(), seed=9,
                                       total_items=90, pbq_count=3)
        s = mock_exam.MockExamSession(form, T - timedelta(hours=2))
        s.submit(T - timedelta(hours=1))
        rec = mock_exam.mock_record(mock_exam.score_session(s, ws.questions_by_id(), PBQS, mock_exam.load_profile()))
        up = copy.deepcopy(PBQS)
        for it in form["items"]:
            if it["kind"] == "pbq":
                up[it["id"]]["content_review"]["status"] = "human_verified"
        for cat in (PBQS, up):
            me = readiness.mock_evidence([rec], T, questions=QUESTIONS, pbq_catalog=cat, reviewed_pbq_ids=set(cat),
                                         min_items=1)["results"][0]
            self.assertNotIn("item_unverified_version", me["rejected"])


class Modes802And805MockPbqWithdrawnTests(unittest.TestCase):
    def score(self, catalog):
        form = mock_exam.assemble_form(QUESTIONS, list(PBQS.values()), [], [], mock_exam.load_profile(), seed=7,
                                       total_items=10, pbq_count=1)
        i = next(k for k, it in enumerate(form["items"]) if it["kind"] == "pbq")
        pid = form["items"][i]["id"]
        s = mock_exam.MockExamSession(form, T - timedelta(hours=1))
        s.submit(T)
        return pid, lambda cat: next(r for r in mock_exam.score_session(s, ws.questions_by_id(), cat(pid),
                                                                         mock_exam.load_profile())["items"]
                                     if r["kind"] == "pbq")

    def test_changed_or_withdrawn_pbq_is_left_out_of_the_maximum(self):
        pid, row = self.score(None)
        self.assertEqual(row(lambda p: PBQS)["max"], mock_exam.load_profile()["practice_policy"]["pbq_point_weight"])
        edited = lambda p: {**PBQS, p: dict(PBQS[p], title=PBQS[p]["title"] + " (edited)")}  # noqa: E731
        retired = lambda p: {**PBQS, p: dict(PBQS[p], retired=True)}  # noqa: E731
        for cat in (edited, retired):
            r = row(cat)
            self.assertEqual((r["max"], r["points"], r["result"]), (0, 0.0, None))
            self.assertTrue(r["version_changed_since_shown"])


class Modes805ResumedMockPageTests(TempData):
    def test_resumed_mock_does_not_show_a_pbq_retired_after_assembly(self):
        from tests.test_modes7_repairs import load_web_app
        form = mock_exam.assemble_form(QUESTIONS, list(PBQS.values()), [], [], mock_exam.load_profile(), seed=7,
                                       total_items=10, pbq_count=1)
        i = next(k for k, it in enumerate(form["items"]) if it["kind"] == "pbq")
        pid = form["items"][i]["id"]
        ws.save_mock_progress({"form": form, "started_at": datetime.now(timezone.utc).isoformat(), "responses": {},
                               "confidence": {}, "flagged": [], "position": i})
        st, app = load_web_app()
        shown = []
        app["_exhibits"] = lambda view: shown.append(view["pbq_id"])
        app["_pbq_widgets"] = lambda *a, **k: None
        retired = [dict(p, retired=True) if p["pbq_id"] == pid else p for p in pbq.load_pbqs()]
        with patch.object(pbq, "load_pbqs", lambda *a, **k: retired), \
                patch.object(ts, "load_pbqs", lambda: {p["pbq_id"]: p for p in retired}):
            app["page_mock"]()
        self.assertEqual(shown, [])
        self.assertTrue(any("withdrawn or changed" in str(t) for c, t in st.log if c == "warning"))


class Modes804OrphanedAdaptiveShowingTests(TempData):
    def test_open_row_expires_and_is_closed_at_the_next_start(self):
        q = next(q for q in QUESTIONS if ts.eligible_mcq(q))
        ws.record_adaptive_showing("S-1", "A-orphan", q.question_id)
        ws.record_adaptive_showing("S-1", "A-answered", B["Q6502"].question_id)
        rows = ws.read_exposure_ledger()
        now = datetime.now(timezone.utc)
        self.assertNotIn(q.question_id, evidence.seen_ids(evidence.collect_exposures(ledger=rows, now=now)),
                         "control: on screen, not yet spent")
        later = evidence.collect_exposures(ledger=rows, now=now + evidence.OPEN_LEDGER_ROW_TTL + timedelta(minutes=1))
        self.assertIn(q.question_id, evidence.seen_ids(later), "an orphaned open showing expires")
        written = ws.close_orphaned_adaptive_showings([{"question_id": "Q6502", "attempt_id": "A-answered"}])
        self.assertEqual(written, 1, "only the unanswered one is closed")
        self.assertEqual(ws.close_orphaned_adaptive_showings([{"question_id": "Q6502", "attempt_id": "A-answered"}]),
                         0, "idempotent")
        self.assertIn(q.question_id, evidence.seen_ids(ws.exposure_map()))


class B21PlannerDataDirTests(unittest.TestCase):
    def test_plan_readiness_uses_the_given_directory_for_session_showings(self):
        from security_plus_engine import planner
        with tempfile.TemporaryDirectory() as d:
            row = {"item_id": "Q6502", "kind": "mcq", "shown_at": (T - timedelta(hours=1)).isoformat(),
                   "sitting": "S-1", "owner_attempt_id": "OWN", "context": "objective_test_open"}
            seen = {}
            real = readiness.readiness

            def spy(*a, **k):
                seen["session_showings"] = k.get("session_showings")
                return real(*a, **k)
            with patch.object(evidence, "open_session_showings",
                              side_effect=lambda directory=None: [row] if directory is not None else []), \
                    patch.object(readiness, "readiness", side_effect=spy):
                planner.plan_for_data_dir(QUESTIONS, d, minutes=30, exam_date=(T + timedelta(days=30)).date(),
                                          now=T)
            self.assertEqual(seen["session_showings"], [row])


def page_shaped(rows, where="adaptive_quiz"):
    """Round 10 (MODES9-02): every answer followed by the reveal gate's feedback row exactly as the real page writes it
    (reveal_gate.question_feedback -> test_sessions.reveal_exposure: context reveal_<where>, sitting = attempt id).
    Round 14 (A3): `where` is a PRODUCTION context of the closed table (was "study", never a production writer's name;
    an unknown name now fails closed); the rows keep the legacy shape (no reveal_kind field)."""
    out, led = [], []
    for n, a in enumerate(rows):
        a = dict(a, attempt_id=a.get("attempt_id") or f"att-{n}")
        t = datetime.fromisoformat(a["timestamp"])
        # round 13 (owner Q6): the exposure_id carries the EXACT answer reference, as test_sessions._ledger_row writes
        # it for every page ("<context>:<sitting>:<attempt id>:<minute bucket>:<item>"); the earlier fixture's ref "0"
        # was owned only through the sitting fallback Q6 removed
        bucket = (t + timedelta(seconds=1)).strftime("%Y%m%dT%H%M")
        led.append(dict(record_type="exposure",
                        exposure_id=f"reveal_{where}:{a['attempt_id']}:{a['attempt_id']}:{bucket}:{a['question_id']}",
                        item_id=a["question_id"], kind="mcq", context=f"reveal_{where}", sitting=a["attempt_id"],
                        timestamp=(t + timedelta(seconds=1)).isoformat()))
        out.append(a)
    return out, led


class Mv01UnitRevealedRepeatTests(unittest.TestCase):
    """MV-01: the revealed-repeat rule per independence unit (scenario family / identical content). Round 10: the
    histories carry the real reveal-gate rows (page_shaped), as every page writes them."""

    def pair(self):
        units = evidence.unit_map(QUESTIONS)
        a, b = B["Q3830"], B["Q0090"]
        self.assertEqual(units[a.question_id], units[b.question_id], "one family")
        return a, b

    def ctx(self, rows, extra=()):
        rows, led = page_shaped(rows)
        return rows, evidence.build_context(QUESTIONS, rows, ledger=led + list(extra), now=T)

    def test_guess_on_a_family_member_then_its_mate_sure_is_not_fresh(self):
        a, b = self.pair()
        rows, ctx = self.ctx([guess(a, T - timedelta(days=1)), answer(b, T - timedelta(days=1) + timedelta(minutes=5))])
        self.assertEqual(ctx.verdict(rows[1]).blocker, "revealed_repeat")
        clean, ctx = self.ctx([answer(b, T - timedelta(days=1) + timedelta(minutes=5))])
        self.assertIsNone(ctx.verdict(clean[0]).blocker, "control")

    def test_ledger_showing_of_a_mate_blocks(self):
        a, b = self.pair()
        led = [dict(record_type="exposure", item_id=a.question_id, timestamp=(T - timedelta(days=2)).isoformat())]
        rows, ctx = self.ctx([answer(b, T - timedelta(days=1))], led)
        self.assertEqual(ctx.verdict(rows[0]).blocker, "revealed_repeat")
        old = [dict(record_type="exposure", item_id=a.question_id, timestamp=(T - timedelta(days=9)).isoformat())]
        rows, ctx = self.ctx([answer(b, T - timedelta(days=1))], old)
        self.assertIsNone(ctx.verdict(rows[0]).blocker, "a showing older than retention_gap_days is not a recent reveal")

    def test_a_mates_own_sure_correct_answer_reveals_nothing(self):
        a, b = self.pair()
        rows, ctx = self.ctx([answer(a, T - timedelta(days=1)), answer(b, T - timedelta(days=1) + timedelta(minutes=5))])
        self.assertIsNone(ctx.verdict(rows[1]).blocker, "the answer and the reveal that directly follows it")
        forged, ctx = self.ctx([dict(answer(a, T - timedelta(days=1)), answer=a.correct_answer % len(a.options) + 1),
                                answer(b, T - timedelta(days=1) + timedelta(minutes=5))])
        self.assertEqual(ctx.verdict(forged[1]).blocker, "revealed_repeat",
                         "a 'correct' claim the key does not support is a reveal")

    def test_mastery_consumes_the_unit_rule(self):
        reps, mates = [B["Q3830"], B["Q5027"]], [B["Q0090"], B["Q0091"]]
        qs = reps + mates
        rows = []
        for k, (r, m) in enumerate(zip(reps, mates)):
            t = T - timedelta(days=3) + timedelta(hours=13 * k)
            rows += [guess(r, t), answer(m, t + timedelta(minutes=5))]
        cid, dim = mates[0].concept_id, evidence.cognitive_level(mates[0])[0]
        h, led = page_shaped(rows)
        m = mastery.concept_mastery(qs, h, now=T, pbqs=[], subitems={},
                                    exposures=evidence.collect_exposures(ledger=led, now=T))
        self.assertNotEqual(m.get(cid, {}).get(dim, {}).get("level"), "demonstrated")
        h, led = page_shaped([r for r in rows if r["confidence"] == "sure"])
        self.assertEqual(mastery.concept_mastery(qs, h, now=T, pbqs=[], subitems={},
                                                 exposures=evidence.collect_exposures(ledger=led, now=T))[cid][dim]
                         ["level"], "demonstrated", "control: genuine first exposures, with their reveal rows")


if __name__ == "__main__":
    unittest.main()
