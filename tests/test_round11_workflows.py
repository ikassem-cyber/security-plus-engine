"""Repair round 11 real-workflow regression tests (2026-11-10). docs/completion/mastery-repair/round11-traceability.md
maps every test to its finding (Codex cycle 11 CYC11-01..06, Claude M7 MODES10-01..03, investigation U1/U5/U8/X7) and
its failing output on the pre-round-11 tree.

Histories are written by the PRODUCTION writers in each page's order (tests/round11_harness.py: the real Adaptive
Session page function under a recording Streamlit stand-in, ws.record_attempt / record_pbq_attempt, the reveal gate,
the exposure ledger) under a controlled clock. Rows written by hand are labelled IMPORTED/MALFORMED: they model a
corrupted, merged or imported file (evidence-spec section 7.4: fail closed on detectable contradiction).
Synthetic data and temp dirs only; data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import ast
import copy
import inspect
import json
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import adaptive_session, benchmark_log as bl, curriculum, evidence, learning, mastery
from security_plus_engine import pbq as pbq_engine, planner, readiness, readiness_tracker as rt
from security_plus_engine import test_sessions as ts, web_service as ws
from tests import round11_harness as h
from tests.round11_harness import Clock, Workflow, wrong

B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
A_, B_, C_ = B["Q0009"], B["Q0023"], B["Q0031"]  # family FAM-D235-0004 (2.1-C06): one independence unit
WEB_APP = Path(ws.__file__).with_name("web_app.py")


class Page(Workflow):
    """Answers given on the REAL Adaptive Session page (web_app.page_adaptive): its showing row, after_answer,
    ws.record_attempt and the reveal gate, in the page's order. The learner reads for `read` seconds."""

    def setUp(self):
        super().setUp()
        self.st, self.app = h.load_web_app()
        h.install_clock(self, Clock.current, self.clock_step)  # the freshly executed web_app module too
        self.app["question_header"] = lambda q: None
        self.app["show_feedback"] = lambda fb: self.revealed.append(fb["question_id"])
        self.revealed = []

    def page(self, q, answer, confidence, read=30):
        from tests.test_modes7_repairs import Rerun
        aid = ws.new_attempt_id()
        self.st.session_state["adaptive"] = {
            "step": {"kind": "question", "question_id": q.question_id, "explanation": "probe",
                     "source": {"source": "bank", "provisional": False}},
            "result": None, "attempt_id": aid, "session_id": self.session_id, "objective": q.objective_id,
            "answered": 0, "next": None}

        def form(*a):
            Clock.advance(seconds=read)
            return answer, confidence
        self.app["answer_form"] = form
        with self.assertRaises(Rerun):
            self.app["page_adaptive"]()
        self.app["answer_form"] = lambda *a: None
        Clock.advance(seconds=1)
        self.app["page_adaptive"]()  # the feedback render (reveal gate)
        rows = [a for a in ws.read_history() if a.get("attempt_id") == aid]
        self.assertEqual(len(rows), 1, f"{q.question_id} was not recorded: {self.st.log[-3:]}")
        return rows[0]

    def rerender(self):
        Clock.advance(seconds=61)  # a later minute bucket: a new reveal row
        self.app["page_adaptive"]()

    def verdict(self, rec, use="evidence"):
        return self.context().verdict(rec, use=use).blocker


def days(n):
    return Clock.advance(days=n)


# ====================================================================================== the open findings

class Cyc1101DelayedRetrievalOwnShowingTests(Page):
    """CYC11-01: the Adaptive page's own showing of a delayed re-answer must not count as its previous exposure when
    mastery decides the delayed-retrieval spacing mark (evidence-spec 4.4, 8.2)."""

    def test_eight_day_adaptive_reanswer_repairs_a_too_close_pair(self):
        a, b = B["Q6502"], B["Q6960"]  # 3.4-C08 advanced, two units
        self.quiz(a, a.correct_answer, "sure")  # Adaptive Quiz writes (the page's hold applies at queue time)
        Clock.advance(minutes=5)
        self.quiz(b, b.correct_answer, "sure")  # first answers 5 min apart: no spacing yet
        Clock.advance(days=1)
        self.assertEqual(self.mastery(a.concept_id)["advanced"]["level"], "emerging", "control")
        days(8)
        rec = self.page(a, a.correct_answer, "sure")  # the real Adaptive page: its showing row precedes the answer
        self.assertIsNone(self.verdict(rec), "the delayed answer is evidence")
        Clock.advance(hours=1)
        self.assertEqual(self.mastery(a.concept_id)["advanced"]["level"], "demonstrated",
                         "the 8-day retrieval restores the pair (policy CX-2), as it does without the page's showing")


class Cyc1102ForgedOrReusedAttemptIdTests(unittest.TestCase):
    """CYC11-02 (IMPORTED/MALFORMED rows: an owner id on another item; one attempt_id on two answers)."""

    def test_owner_naming_another_item_does_not_hide_a_showing(self):
        from tests.test_round10_repairs import T, answer, showing
        out = {}
        for label, forge in (("other_owner", False), ("forged_owner", True)):
            rows, led = [], []
            for i, (aid, bid) in enumerate([("Q3830", "Q0090"), ("Q5027", "Q0091")]):
                a, b = B[aid], B[bid]
                at = T - timedelta(days=3) + timedelta(hours=13 * i)
                rows.append(answer(b, at, attempt_id=f"B{i}", session_id="ANSWER_SESSION"))
                led.append(dict(showing(a, at - timedelta(minutes=1), f"B{i}" if forge else f"OTHER{i}"),
                                sitting="OTHER_SESSION"))
            ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
            m = mastery.concept_mastery(QUESTIONS, rows, now=T, exposures=ctx.exposures, pbqs=[])
            r = readiness.readiness(QUESTIONS, rows, [], [], {"1.0": 100}, T, exposure_ledger=led,
                                    session_showings=[])
            out[label] = ([ctx.verdict(a).blocker is None for a in rows],
                          m.get("1.2-C19", {}).get("understanding", {}).get("level", "absent"),
                          r["mcq"].get("unseen_sure"))
        self.assertEqual(out["other_owner"][0], [False, False], "control")
        self.assertEqual(out["forged_owner"][0], [False, False], "a forged owner id is never an exemption")
        self.assertNotEqual(out["forged_owner"][1], "demonstrated")
        self.assertIsNone(out["forged_owner"][2])

    def test_reused_attempt_id_never_hides_the_earlier_answer(self):
        from tests.test_round10_repairs import T, answer
        q = B["Q6502"]
        at = T - timedelta(days=1)
        for same in (False, True):
            r = answer(q, at, attempt_id="A")
            miss = dict(r, correct=False, answer=wrong(q), timestamp=(at - timedelta(minutes=1)).isoformat(),
                        attempt_id="A" if same else "OTHER")
            ctx = evidence.build_context(QUESTIONS, [miss, r], now=T)
            with self.subTest(same=same):
                self.assertIsNotNone(ctx.verdict(r).blocker)
                self.assertIsNotNone(ctx.verdict(r, use="first_attempt").blocker)


class Cyc1103RevealProvenanceTests(Workflow):
    """CYC11-03: a reveal row is the own reveal of an answer only when it names that answer (and its version)."""

    def test_unrelated_reveal_is_not_covered_by_an_old_answer(self):
        from tests.test_round10_repairs import T, answer
        res = {}
        for label in ("plain", "unrelated_session", "different_version"):
            rows, led = [], []
            for i, (aid, bid) in enumerate([("Q3830", "Q0090"), ("Q5027", "Q0091")]):
                a, b = B[aid], B[bid]
                at = T - timedelta(days=3) + timedelta(hours=13 * i)
                rows += [answer(a, T - timedelta(days=9) + timedelta(minutes=i), attempt_id=f"old{i}",
                                session_id="OLD"),
                         answer(b, at, attempt_id=f"new{i}", session_id="NEW")]
                r = dict(record_type="exposure", item_id=a.question_id,  # IMPORTED: a reveal naming another ref
                         timestamp=(at - timedelta(minutes=1)).isoformat(),
                         context="plain" if label == "plain" else "reveal_study", sitting="UNRELATED",
                         exposure_id=f"reveal_study:UNRELATED:another-ref:{a.question_id}")
                if label == "different_version":
                    r["content_fingerprint"] = "sha256:0000000000000000"
                led.append(r)
            ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
            res[label] = [ctx.verdict(a).blocker for a in rows[1::2]]
        self.assertEqual(res["plain"], ["revealed_repeat"] * 2, "control")
        self.assertEqual(res["unrelated_session"], ["revealed_repeat"] * 2)
        self.assertEqual(res["different_version"], ["revealed_repeat"] * 2)

    def test_unrelated_reveals_leave_a_mock_unfresh(self):
        from tests.test_round10_repairs import T, answer, family_mock
        m, mates = family_mock()
        mates = [B[i] for i in mates]
        h_ = [answer(q, T - timedelta(days=9), attempt_id=f"OLD{i}", session_id="OLD") for i, q in enumerate(mates)]
        led = [dict(record_type="exposure", item_id=q.question_id, timestamp=(T - timedelta(hours=3)).isoformat(),
                    context="reveal_study", sitting="UNRELATED",
                    exposure_id=f"reveal_study:UNRELATED:OTHER:{q.question_id}") for q in mates]
        r = readiness.mock_evidence([m], T, questions=QUESTIONS, validated_ids=set(B), study_history=h_,
                                    exposure_ledger=led, duration_minutes=90)["results"][0]
        self.assertFalse(r["qualifying"])
        self.assertIn("not_fresh", r["rejected"])

    def test_page_reveals_name_their_answer(self):
        """C1: the gate's rows carry the attempt they reveal and the version shown (write-time provenance)."""
        q = B["Q6502"]
        saved = self.quiz(q, q.correct_answer, "sure")
        rows = [r for r in ws.read_exposure_ledger() if r.get("context", "").startswith("reveal_")]
        self.assertEqual([r.get("attempt_id") for r in rows], [saved["attempt_id"]])
        self.assertEqual(rows[0].get("content_fingerprint"), evidence.content_fingerprint(q))


class Cyc1104PbqPartialScoreTests(Workflow):
    """CYC11-04: contradictory partial PBQ scores (IMPORTED mutations of a genuine grader record) are never evidence;
    new records keep the learner's responses and are regraded."""

    def genuine(self):
        p = PBQS["PBQ-0002"]
        responses = {t["task_id"]: copy.deepcopy(t["solution"]) for t in p["tasks"]}
        responses["T1"].append("L00")
        responses["T2"]["A1"] = "benign"
        responses["T3"][-2:] = responses["T3"][-2:][::-1]
        return p, responses

    def test_tampered_partial_scores_are_inconsistent(self):
        from tests.test_round10_repairs import T, answer
        p, responses = self.genuine()
        good = pbq_engine.create_pbq_attempt(p, pbq_engine.grade(p, responses), "sure",
                                             timestamp=(T - timedelta(days=1)).isoformat())
        good["content_fingerprint"] = evidence.pbq_fingerprint(p)
        for label in ("graded", "tiny", "near_full"):
            r = copy.deepcopy(good)
            if label != "graded":
                for row in r["task_scores"].values():
                    row[0] = .001 if label == "tiny" else row[1] - .01
                r["score"] = round(sum(x[0] for x in r["task_scores"].values()), 4)
                r["fraction"] = round(r["score"] / r["max"], 4)
            v = evidence.attempt_verdict(p, r, kind="pbq", now=T).blocker
            with self.subTest(label):
                self.assertEqual(v, None if label == "graded" else "inconsistent_record")
                if label != "graded":
                    self.assertEqual(readiness.pbq_evidence([r], T)["by_pbq"], {})

    def test_new_records_store_responses_and_are_regraded(self):
        p, responses = self.genuine()
        rec = self.pbq_with_responses(p, responses)
        self.assertEqual(rec.get("responses"), responses, "C1: the learner's input is stored")
        self.assertIsNone(self.context().verdict(rec, kind="pbq", use="status").blocker)
        forged = dict(copy.deepcopy(rec), task_scores={k: [v[1], v[1], "correct"] for k, v in rec["task_scores"].items()},
                      score=rec["max"], fraction=1.0)  # IMPORTED: scores no longer match the stored responses
        forged["item_results"] = {k: {s: True for s in v} for k, v in rec["item_results"].items()}
        self.assertEqual(self.context().verdict(forged, kind="pbq", use="status").blocker, "inconsistent_record")

    def pbq_with_responses(self, p, responses):
        aid = ws.new_attempt_id()
        fp = evidence.pbq_fingerprint(p)
        kw = {"responses": responses} if "responses" in inspect.signature(ws.record_pbq_attempt).parameters else {}
        rec, _ = ws.record_pbq_attempt(p, pbq_engine.grade(p, responses), "sure", aid, content_fingerprint=fp, **kw)
        return rec


def negative_probe(fingerprint):
    from tests.test_round10_repairs import T, answer
    q, other = B["Q3283"], B["Q6506"]
    rows = [answer(q, T - timedelta(days=3)), answer(other, T - timedelta(days=1))]
    if fingerprint:  # IMPORTED: a miss recorded on an unknown / superseded version
        rows.append(dict(answer(q, T - timedelta(hours=1)), answer=wrong(q), correct=False,
                         content_fingerprint=fingerprint))
    ctx = evidence.build_context(QUESTIONS, rows, now=T)
    m = mastery.concept_mastery(QUESTIONS, rows, now=T)[q.concept_id]
    support = learning.learning_state(rows, {q.concept_id}, T, context=ctx)[q.concept_id]
    tr = rt.build_tracker(QUESTIONS, rows, [], [], [], now=T, session_showings=[], matrix={})
    plan = planner._learner_state(QUESTIONS, rows, [], [], [], ctx, evidence.collect_exposures(now=T), T,
                                  curriculum.load_blueprint(), {q.domain: 100}, [])
    return dict(blocker=ctx.verdict(rows[-1]).blocker, mastery=m["advanced"]["level"], support=support["status"],
                tracker_negative=tr["evidence_accounting"]["mcq"]["negative_evidence"],
                tracker_supported=tr["concepts"][q.concept_id]["supported"],
                planner_supported=plan["supported"][q.objective_id])


class Cyc1105UnknownVersionMissTests(unittest.TestCase):
    """CYC11-05: an unknown-version MISS is exposure only (validation is symmetric, evidence-spec section 2)."""

    def test_unknown_version_miss_changes_nothing(self):
        clean, unknown = negative_probe(None), negative_probe("sha256:0000000000000000")
        self.assertEqual(clean["mastery"], "demonstrated", "control")
        self.assertEqual(unknown["blocker"], "unverified_version")
        self.assertEqual({k: unknown[k] for k in clean if k != "blocker"}, {k: clean[k] for k in clean if k != "blocker"})


class Cyc1106SupersededMissSupportTests(unittest.TestCase):
    """CYC11-06: a rejected (superseded) miss never erases displayed support (learning_state, tracker, planner)."""

    def test_superseded_miss_keeps_support(self):
        clean, sup = negative_probe(None), negative_probe("sha256:3652b580d9e9d03c")
        self.assertEqual(sup["blocker"], "superseded_version")
        self.assertEqual((sup["support"], sup["tracker_supported"], sup["planner_supported"]),
                         (clean["support"], clean["tracker_supported"], clean["planner_supported"]))


# ------------------------------------------------------------------- B-27 timelines (evidence-spec section 12)

class FamilyChainTests(Page):
    """MODES10-01 (T1), U1 (T2) and the honest-learner protections T3-T6, all on the real Adaptive page. Family
    FAM-D235-0004: A=Q0009, B=Q0023, C=Q0031."""

    # B-27 PENDING OWNER DECISION (evidence-spec section 12): under the current authorised rule A the chain is still
    # accepted; rule C was measured to block honest answers (round11-b27-measurements.md), so A stays the interim
    # rule. These two tests are the intended behaviour under B/C/E and pass there (FamilyChainRuleOptionsTests).
    @unittest.expectedFailure
    def test_T1_memorised_sibling_chain_is_not_evidence(self):  # MODES10-01
        self.page(A_, wrong(A_), "guess")
        days(6)
        b = self.page(B_, B_.correct_answer, "sure")
        self.assertEqual(self.verdict(b), "revealed_repeat")
        Clock.advance(hours=36)
        c = self.page(C_, C_.correct_answer, "sure")
        self.assertEqual(self.verdict(c), "revealed_repeat", "B's key was revealed 1.5 days before C")
        self.assertEqual(self.verdict(c, "first_attempt"), "prior_exposure")

    @unittest.expectedFailure  # B-27 PENDING OWNER DECISION (see above)
    def test_T2_same_item_memorised_answer_does_not_launder_the_key(self):  # U1
        self.page(A_, wrong(A_), "guess")
        days(6)
        a2 = self.page(A_, A_.correct_answer, "sure")
        self.assertEqual(self.verdict(a2), "revealed_repeat")
        Clock.advance(hours=36)
        c = self.page(C_, C_.correct_answer, "sure")
        self.assertEqual(self.verdict(c), "revealed_repeat")
        self.assertEqual(self.verdict(c, "first_attempt"), "prior_exposure")

    def test_T3_honest_reserved_item_then_sibling_is_accepted(self):
        self.page(A_, A_.correct_answer, "sure")
        days(2)
        self.page(A_, A_.correct_answer, "sure")
        days(1)
        self.assertIsNone(self.verdict(self.page(B_, B_.correct_answer, "sure")))

    def test_T4_honest_sibling_two_minutes_later_is_accepted(self):
        self.page(A_, A_.correct_answer, "sure")
        Clock.advance(minutes=2)
        self.assertIsNone(self.verdict(self.page(B_, B_.correct_answer, "sure")))

    def test_T5_honest_recovery_after_the_gap_is_accepted(self):
        self.page(A_, wrong(A_), "guess")
        days(8)
        self.assertIsNone(self.verdict(self.page(B_, B_.correct_answer, "sure")))
        days(1)
        self.assertIsNone(self.verdict(self.page(C_, C_.correct_answer, "sure")))

    def test_T6_unsure_mate_reveals_the_key(self):
        self.page(A_, A_.correct_answer, "sure")
        days(1)
        self.page(B_, B_.correct_answer, "unsure")
        days(1)
        self.assertEqual(self.verdict(self.page(C_, C_.correct_answer, "sure")), "revealed_repeat")


class FamilyChainRuleOptionsTests(unittest.TestCase):
    """B-27: the exemption predicate is ONE switch (evidence.EXEMPTION_RULE); each option gives the evidence-spec
    section 12 table on the real Adaptive page (T1-T6). The installed default is the current authorised rule A."""
    EXPECTED = {  # True = the timeline test passes (its intended verdicts hold)
        "status_valid": dict(T1=False, T2=False, T3=True, T4=True, T5=True, T6=True),
        "evidence": dict(T1=True, T2=True, T3=False, T4=True, T5=True, T6=True),
        "key_honest": dict(T1=True, T2=True, T3=True, T4=True, T5=True, T6=True),
        "none": dict(T1=True, T2=True, T3=False, T4=False, T5=False, T6=True)}

    def test_default_is_the_current_rule(self):
        self.assertEqual(evidence.EXEMPTION_RULE, "status_valid")

    def test_each_rule_gives_the_spec_table(self):
        names = {n.split("_")[1]: n for n in dir(FamilyChainTests) if n.startswith("test_T")}
        for rule, expected in self.EXPECTED.items():
            with patch.object(evidence, "EXEMPTION_RULE", rule):
                for label, name in sorted(names.items()):
                    case = FamilyChainTests(name)  # run the body directly (no expectedFailure bookkeeping)
                    case.setUp()
                    try:
                        getattr(FamilyChainTests, name)(case)
                        passed = True
                    except AssertionError:
                        passed = False
                    finally:
                        case.doCleanups()
                    with self.subTest(rule=rule, timeline=label):
                        self.assertEqual(passed, expected[label])


# ------------------------------------------------------------------------- lows and unexpected findings

class Modes1002ScannerFormsTests(unittest.TestCase):
    """MODES10-02: ordinary leak forms the reveal-gate scanner must report (own rewrites of the reviewer's X1-X7,
    X10); the live web_app.py still scans clean."""

    FORMS = {
        "X1 dict.get() of the bank": "def page(i):\n    by_id = ws.questions_by_id()\n    q = by_id.get(i)\n"
                                     "    st.markdown(str(q))\n",
        "X2 for-loop over the bank": "def page():\n    for q in ws.questions_by_id().values():\n"
                                     "        st.markdown(str(q))\n",
        "X3 percent-format": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown('%s' % q)\n",
        "X4 str.format method": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown('{}'.format(q))\n",
        "X5 json.dumps of a raw PBQ": "def page():\n    p = ts.load_pbqs()['PBQ-0001']\n"
                                      "    st.markdown(json.dumps(p))\n",
        "X6 __str__ call": "def page():\n    q = ws.questions_by_id()['Q1']\n    st.markdown(q.__str__())\n",
        "X7 walrus": "def page(i):\n    if (q := ws.questions_by_id()[i]):\n        st.markdown(str(q))\n",
        "X10 raw record in session_state": "def page():\n    st.session_state['q'] = ws.questions_by_id()['Q1']\n",
    }

    def test_forms_are_caught_and_live_page_is_clean(self):
        from tests.test_reveal_gate import scan
        for name, src in self.FORMS.items():
            with self.subTest(name):
                self.assertTrue(scan(src), f"the scanner missed: {name}")
        ok = "def page(i):\n    q = ws.questions_by_id().get(i)\n    st.markdown(q.prompt)\n"
        self.assertEqual(scan(ok), [], "a non-key field is not a dump")
        self.assertEqual(scan(WEB_APP.read_text(encoding="utf-8")), [])


class Modes1003StoredScaledBenchmarkTests(Workflow):
    """MODES10-03: a stored 750/900 row (IMPORTED: the pre-MODES9-03 writer's output) is invalid at load time."""

    def test_stored_scaled_row_is_not_loaded(self):
        path = self.dir / "external_benchmarks.json"
        good = bl.make_record("VendorX", "2026-11-01", "68/90") if hasattr(bl, "make_record") else None
        rows = [] if good is None else [good]
        legacy = {"record_type": bl.RECORD_TYPE, "schema_version": bl.SCHEMA_VERSION, "benchmark_id": "bm-legacy-75",
                  "provider": "VendorX", "taken_on": "2026-11-01", "score_percent": 83.3,
                  "score_raw": {"correct": 750, "total": 900}, "domains": {}, "notes": ""}
        legacy = {k: v for k, v in legacy.items() if k in bl.FIELDS}
        path.write_text(json.dumps(rows + [legacy]), encoding="utf-8")
        out = bl.load_benchmarks(path)
        self.assertNotIn("bm-legacy-75", [r["benchmark_id"] for r in out["records"]])
        self.assertEqual(out["invalid"], 1)


class U5JudgedRecordIsPersistedTests(Page):
    """U5: the record after_answer judges is the record the Adaptive page persists (same timestamp)."""
    clock_step = timedelta(milliseconds=700)  # every now() call takes a little time, as on a real page

    def test_persisted_timestamp_equals_judged(self):
        judged = []
        real = adaptive_session.after_answer

        def spy(*a, **k):
            rec, nxt = real(*a, **k)
            judged.append(rec)
            return rec, nxt
        q = B["Q6502"]
        with patch.object(adaptive_session, "after_answer", spy):
            saved = self.page(q, q.correct_answer, "sure")
        self.assertEqual(saved["timestamp"], judged[0]["timestamp"])


class U8AfterPbqHoldSeesExposuresTests(unittest.TestCase):
    """U8 / X8: PBQ remediation selection uses the same exposures as every other selection path, and the PBQ page
    passes them."""

    def test_after_pbq_passes_exposures_to_the_hold_and_sourcing(self):
        self.assertIn("exposures", inspect.signature(adaptive_session.after_pbq).parameters)
        p = PBQS["PBQ-0002"]
        blank = pbq_engine.grade(p, {})
        seen = evidence.collect_exposures(ledger=[dict(record_type="exposure", item_id="Q0009",
                                                       timestamp=h.T0.isoformat())], now=h.T0 + timedelta(hours=1))
        got = []
        real = adaptive_session._spacing_holds
        with patch.object(adaptive_session, "_spacing_holds",
                          lambda qs, hist, now, exposures=None: got.append(exposures) or real(qs, hist, now, exposures)):
            adaptive_session.after_pbq(p, blank, QUESTIONS, [], [], h.T0 + timedelta(hours=1), exposures=seen)
        self.assertTrue(got and got[0] is seen)

    def test_pbq_page_passes_the_exposure_map(self):
        tree = ast.parse(WEB_APP.read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "after_pbq"]
        self.assertTrue(calls)
        self.assertTrue(all(any(k.arg == "exposures" for k in c.keywords) for c in calls))


class X7PlannerPbqFirstAttemptTests(unittest.TestCase):
    """X7: the planner never calls a PBQ shown in a mock 'not tried yet' (readiness counts no first attempt)."""

    def test_mock_shown_pbq_is_not_untried(self):
        from tests.test_round10_repairs import T
        p = PBQS["PBQ-0002"]
        led = [dict(record_type="exposure", exposure_id="mock_exam:S:1:3:PBQ-0002", item_id="PBQ-0002", kind="pbq",
                    context="mock_exam", sitting=(T - timedelta(days=1)).isoformat(),
                    timestamp=(T - timedelta(days=1)).isoformat())]
        ctx = evidence.build_context(QUESTIONS, [], ledger=led, now=T)
        pick, why = planner._pick_pbq([p], [], ctx, set())
        self.assertNotIn("not tried yet", why)


# ------------------------------------------------------------------------------ workflow scenarios S1-S11

class ScenarioTests(Page):
    """Real-workflow scenarios (architecture-investigation section 8). These pass before and after the repair
    unless a test above says otherwise."""

    def test_S1_answer_then_view_and_rerender_the_explanation(self):
        q = B["Q6502"]
        rec = self.page(q, q.correct_answer, "sure")
        self.rerender()
        Clock.advance(hours=1)
        self.rerender()
        self.assertEqual(self.revealed.count(q.question_id), 3, "each render goes through the gate")
        self.assertIsNone(self.verdict(rec), "the answer stays evidence after its own reveals")
        days(6)
        again = self.page(q, q.correct_answer, "sure")
        self.assertEqual(self.verdict(again), "revealed_repeat", "the gap runs from the latest re-render")

    def test_S2_return_after_12h_7d_30d(self):
        q = B["Q6502"]
        self.page(q, q.correct_answer, "sure")
        Clock.advance(hours=12)
        self.assertEqual(self.verdict(self.page(q, q.correct_answer, "sure")), "revealed_repeat")
        days(7)
        Clock.advance(minutes=1)
        self.assertIsNone(self.verdict(self.page(q, q.correct_answer, "sure")), "delayed retrieval (C9 allowance)")
        days(30)
        self.assertIsNone(self.verdict(self.page(q, q.correct_answer, "sure")))

    def test_S5_contradictory_records_change_no_consumer(self):
        """Invariant 3: a blocked (IMPORTED) row changes no consumer's output compared with deleting it."""
        q, other = B["Q3283"], B["Q6506"]
        self.page(q, q.correct_answer, "sure")
        days(1)
        self.page(other, other.correct_answer, "sure")
        Clock.advance(hours=2)
        base = self.consumers(q)
        rows = ws.read_history()
        for label, bad in (("unknown_version_miss", dict(rows[0], answer=wrong(q), correct=False,
                                                          content_fingerprint="sha256:0000000000000000",
                                                          attempt_id="IMP-1", timestamp=Clock.current.isoformat())),
                           ("superseded_miss", dict(rows[0], answer=wrong(q), correct=False,
                                                    content_fingerprint="sha256:3652b580d9e9d03c",
                                                    attempt_id="IMP-2", timestamp=Clock.current.isoformat()))):
            with self.subTest(label):
                self.write_hist(rows + [bad])
                self.assertEqual(self.consumers(q), base)
        self.write_hist(rows)

    def consumers(self, q):
        m = self.mastery(q.concept_id)
        ctx = self.context()
        sup = learning.learning_state(ws.read_history(), {q.concept_id}, Clock.current, context=ctx)[q.concept_id]
        tr = self.tracker()
        return (m["advanced"]["level"], sup["status"], tr["concepts"][q.concept_id]["supported"],
                tr["evidence_accounting"]["mcq"]["positive_evidence"])

    def test_S6_adaptive_orphan_restart_and_reload(self):
        q, o = B["Q6502"], B["Q0009"]
        rec = self.page(q, q.correct_answer, "sure")
        ws.record_adaptive_showing(self.session_id, "orphan-1", o.question_id)  # displayed, then the tab was closed
        Clock.advance(hours=13)
        ws.close_orphaned_adaptive_showings(ws.read_history())  # the next "Start adaptive session"
        ws.close_orphaned_adaptive_showings(ws.read_history())  # idempotent
        ledger = ws.read_exposure_ledger()
        self.assertEqual(sum(r.get("context") == "adaptive_unanswered" for r in ledger), 1)
        self.assertIsNone(self.verdict(rec), "own showing exempt forever")
        other, _ = ws.record_attempt(o, o.correct_answer, "sure", "later-1")
        self.assertEqual(self.verdict(other), "revealed_repeat", "another attempt sees the orphaned showing")
        before = self.verdicts()
        st2, app2 = h.load_web_app()  # a new browser session reloads everything from disk
        self.assertEqual(self.verdicts(), before)

    def test_S8_grading_rule_revision_invalidates_pbq_evidence(self):
        p = PBQS["PBQ-0002"]
        responses = {t["task_id"]: copy.deepcopy(t["solution"]) for t in p["tasks"]}
        rec = self.pbq(p, responses, "sure")
        self.assertIsNone(self.context().verdict(rec, kind="pbq").blocker)
        rev = {"PBQ-0002": [{"question_id": "PBQ-0002", "revised_at": Clock.current + timedelta(minutes=1),
                             "invalidates_prior_evidence": True, "reason": "grading rule changed",
                             "invalidated_fingerprints": [rec["content_fingerprint"]]}]}
        Clock.advance(hours=1)
        with patch.object(evidence, "load_content_revisions", lambda *a, **k: rev):
            self.assertEqual(self.context().verdict(rec, kind="pbq").blocker, "superseded_version")
            self.assertEqual(readiness.pbq_evidence(ws.read_pbq_history(), Clock.current, revisions=rev)["by_pbq"], {})

    def test_S9_tracker_accounting_equals_the_context(self):
        for q in (B["Q6502"], B["Q6960"], B["Q3283"]):
            self.page(q, q.correct_answer, "sure")
            Clock.advance(hours=13)
        self.page(B["Q6502"], B["Q6502"].correct_answer, "sure")  # a revealed repeat
        Clock.advance(hours=1)
        ctx = self.context()
        positive = sum(ctx.verdict(a).eligible for a in ws.read_history())
        tr = self.tracker()
        self.assertEqual(tr["evidence_accounting"]["mcq"]["positive_evidence"], positive)
        self.assertEqual(tr["evidence_accounting"]["mcq"]["excluded"].get("revealed_repeat"), 1)

    def test_S11_delayed_boundary_is_measured_from_the_reveal(self):
        q = B["Q6502"]
        self.page(q, q.correct_answer, "sure")
        reveal = max(evidence.utc_time(r["timestamp"]) for r in ws.read_exposure_ledger()
                     if r.get("context", "").startswith("reveal_"))
        Clock.current = reveal + timedelta(days=7) - timedelta(seconds=40)  # answered 1 s before reveal + 7 d
        self.assertEqual(self.verdict(self.page(q, q.correct_answer, "sure", read=39)), "revealed_repeat")


if __name__ == "__main__":
    unittest.main()
