"""Student Readiness Tracker (readiness_tracker.py, GitHub issue #2) and the shared weak-concept rule.

Synthetic histories in temporary data dirs only (never data/user). Every expected value is taken from the existing
engine function the tracker claims to reuse (no parallel calculation), and every disallowed evidence class is shown
to give no credit next to a passing control. Learner-simulation scenarios: no-mastery start, progressive learner,
forgetting learner, mock-only learner, and the control learner that reaches the top readiness verdict."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never touch a pre-set learner data dir
import argparse
import hashlib
import json
import re
import tempfile
import unittest
from collections import defaultdict
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import (benchmark_log, curriculum, evidence, history, learning, main, mastery, mock_exam,
                                  planner, progress, readiness, readiness_tracker as rt)
from security_plus_engine.main import QUESTIONS

NOW = datetime(2026, 11, 9, 12, tzinfo=timezone.utc)
WEIGHTS = mock_exam.load_profile()["published_facts"]["domain_weights"]
BY_ID = {q.question_id: q for q in QUESTIONS}
REVIEWED = [q for q in QUESTIONS if q.purpose == "assessment" and not learning.is_retired(q)
            and (q.content_review or {}).get("status") == "independent_agent_reviewed"]
DISTINCT = list({q.concept_id: q for q in REVIEWED}.values())
FILES = ("study_history.json", "pbq_history.json", "mock_exam_history.json", "exposure_ledger.json")
FORBIDDEN = re.compile(r"exam[- ]ready\b|\byou are ready\b|\bready to (pass|book|sit)\b|\bwill pass\b|guarantee|"
                       r"\b750\b|100\s*-\s*900|pass(ing)? probability", re.I)
POLICY = mastery.load_policy()
UNITS = evidence.unit_map(QUESTIONS)


def _pairs():
    """(family pair, control pair): two reviewed items of one concept and one mastery dimension that the installed
    scenario-family file puts in ONE independence unit, and two that are in DIFFERENT units."""
    groups = defaultdict(lambda: defaultdict(list))
    for q in REVIEWED:
        groups[(q.concept_id, mastery.dimension_for(q, POLICY))][UNITS[q.question_id]].append(q)
    fam = ctl = None
    for key in sorted(groups):
        units = groups[key]
        if fam is None:
            same = [v for u, v in sorted(units.items()) if u.startswith("family:") and len(v) >= 2]
            if same:
                fam = same[0][:2]
        if ctl is None and len(units) >= 2:
            a, b = sorted(units)[:2]
            ctl = [units[a][0], units[b][0]]
        if fam and ctl and fam[0].concept_id != ctl[0].concept_id:
            return fam, ctl
    return fam, ctl


FAMILY_PAIR, CONTROL_PAIR = _pairs()
_n = [0]


def rec(q, when, correct=True, confidence="sure", **extras):
    _n[0] += 1
    answer = q.correct_answer if correct else q.correct_answer % len(q.options) + 1
    if isinstance(when, (int, float)):
        when = NOW - timedelta(days=when)
    r = history.create_attempt_record(q, answer, correct, confidence, extras=extras or None, timestamp=when.isoformat())
    r["attempt_id"] = f"synthetic-{_n[0]}"
    return r


class DataDir:
    def __init__(self, study=None, pbq=None, mocks=None, ledger=None, extra=None):
        self.tmp = tempfile.TemporaryDirectory(prefix="spe-tracker-")
        self.path = Path(self.tmp.name)
        for name, rows in zip(FILES, (study, pbq, mocks, ledger)):
            if rows is not None:
                (self.path / name).write_text(json.dumps(rows, indent=1), encoding="utf-8")
        for name, text in (extra or {}).items():
            (self.path / name).write_text(text, encoding="utf-8")

    def snapshot(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.path.rglob("*")) if p.is_file()}

    def tracker(self, now=NOW):
        return rt.tracker_for_data_dir(QUESTIONS, self.path, now=now)

    def cleanup(self):
        self.tmp.cleanup()


def text_of(tr):
    """Every learner-facing claim string the tracker emits (CLI render + notes, help, reasons, actions)."""
    parts = [rt.render_tracker(tr), json.dumps(tr["overall"]), json.dumps(tr["help"]),
             json.dumps(tr["next_actions"]), json.dumps(tr["benchmarks"]), json.dumps(tr["mocks"])]
    return "\n".join(parts)


class Case(unittest.TestCase):
    def data(self, **kw):
        d = DataDir(**kw)
        self.addCleanup(d.cleanup)
        return d

    def assert_no_claims(self, tr):
        found = FORBIDDEN.findall(text_of(tr))
        self.assertEqual(found, [], "the tracker never claims exam readiness, a scaled score or a pass")


def reference(study=(), pbqh=(), mocks=(), ledger=(), now=NOW):
    """The engine's own outputs over the same inputs (what the tracker must agree with)."""
    ctx = evidence.build_context(QUESTIONS, study, pbqh, mocks, ledger, now=now, session_showings=[])
    ready = readiness.readiness(QUESTIONS, study, pbqh, mocks, WEIGHTS, now, exposure_ledger=list(ledger),
                                session_showings=[])
    rep = progress.build_report(QUESTIONS, study, curriculum.load_blueprint(), now=now,
                                lesson_ids=planner._lesson_objectives(), context=ctx)
    state = mastery.concept_mastery(QUESTIONS, study, pbqh, now,
                                    exposures=evidence.collect_exposures((), (), mocks, ledger, [], now))
    return ctx, ready, rep, state


# --------------------------------------------------------------------------- structure, states, claims

class EmptyLearnerTests(Case):
    """Learner simulation 1: no-mastery start."""

    def test_no_history_gives_insufficient_data_states_everywhere(self):
        tr = self.data().tracker()
        self.assertEqual(tr["overall"]["verdict"], "insufficient_evidence")
        self.assertEqual(tr["overall"]["state"], "insufficient_data")
        self.assertEqual(len(tr["objectives"]), 28)
        self.assertEqual({o["state"] for o in tr["objectives"]} - {"insufficient_data", "no_content"}, set())
        for section in ("reviews", "weak", "at_risk", "mocks", "pbqs", "evidence_accounting", "freshness",
                        "benchmarks", "lesson_progress"):
            self.assertEqual(tr[section]["state"], "insufficient_data", section)
        self.assertEqual(tr["totals"]["demonstrated"], 0)
        self.assertEqual(tr["totals"]["practised"], 0)
        self.assertIsNone(tr["freshness"]["latest_valid_evidence_at"])
        self.assertIn("criterion 6", tr["benchmarks"]["no_results_note"])
        self.assertTrue(any("Start objective 1.1" in a["action"] for a in tr["next_actions"]))
        self.assertTrue(set(rt.STATES) >= {c["state"] for c in tr["concepts"].values()})
        json.dumps(tr)
        self.assert_no_claims(tr)

    def test_every_rejection_code_and_blocker_has_plain_text(self):
        src = Path(readiness.__file__).read_text(encoding="utf-8")
        codes = set(re.findall(r'reasons\.append\("([a-z_]+)"\)', src))
        self.assertGreater(len(codes), 8)
        self.assertEqual(codes - set(rt.REASON_TEXT), set(), "every mock rejection code is explained")
        self.assertEqual(set(evidence.STATUS_BLOCKERS) - set(rt.BLOCKER_TEXT), set())
        for b in ("revealed_repeat", "prior_exposure", "stale"):
            self.assertIn(b, rt.BLOCKER_TEXT)
        self.assertTrue(rt._reason_text("item_retired").endswith(rt.BLOCKER_TEXT["retired"]))

    def test_metric_help_covers_every_displayed_metric(self):
        for key in ("overall status", "practised", "lesson studied", "supported", "demonstrated", "retention",
                    "due / overdue", "weak", "valid evidence", "qualifying mock", "reassessment dates",
                    "benchmark comparison"):
            self.assertIn(key, rt.METRIC_HELP)


# --------------------------------------------------------------------------- agreement with the engine

class AgreementTests(Case):
    def setUp(self):
        a, b = CONTROL_PAIR
        self.study = [rec(a, 5), rec(b, 2), rec(DISTINCT[0], 3, False), rec(DISTINCT[1], 1, True, "guess"),
                      rec(DISTINCT[4], NOW - timedelta(hours=1))]
        self.d = self.data(study=self.study)
        self.tr = self.d.tracker()
        self.ctx, self.ready, self.rep, self.state = reference(self.study)

    def test_verdict_and_gates_are_readiness_verbatim(self):
        self.assertEqual(self.tr["overall"]["verdict"], self.ready["verdict"])
        self.assertEqual([(g["gate"], g["met"], g["detail"]) for g in self.tr["gates"]],
                         [(g["gate"], g["met"], g["detail"]) for g in self.ready["gates"]])
        self.assertEqual(self.tr["overall"]["scope"], readiness.SCOPE_NOTE)

    def test_objective_counts_equal_progress_and_mastery(self):
        by = {o["objective_id"]: o for o in self.rep["objectives"]}
        for o in self.tr["objectives"]:
            self.assertEqual(o["supported"], by[o["objective_id"]]["supported_concepts"])
            self.assertEqual(o["due_now"], len(by[o["objective_id"]]["due"]))
            self.assertEqual(o["practice_attempts"], by[o["objective_id"]]["attempts"])
        for cid, s in self.state.items():
            if cid in self.tr["concepts"]:
                for d in mastery.CORE:
                    self.assertEqual(self.tr["concepts"][cid]["dimensions"][d]["level"], s[d]["level"], (cid, d))
                self.assertEqual(self.tr["concepts"][cid]["retention"], s["retention"]["level"])

    def test_reviews_equal_the_review_queue(self):
        sched = learning.schedulable_questions([q for q in QUESTIONS if q.purpose == "assessment"])
        due = learning.due_review_queue(sched, self.study, NOW)
        self.assertEqual([r["question_id"] for r in self.tr["reviews"]["due"]], [q for q, _, _ in due])
        self.assertEqual(self.tr["reviews"]["next_review_at"],
                         learning.next_review_time(sched, self.study, NOW).isoformat(timespec="minutes"))

    def test_accounting_identity_and_first_attempts_match_readiness(self):
        a = self.tr["evidence_accounting"]["mcq"]
        self.assertEqual(a["eligible"] + a["excluded_total"], a["attempts"])
        self.assertEqual(a["attempts"], len(self.study))
        self.assertEqual(a["correct_not_sure"], 1, "a guessed correct answer is valid but never positive")
        self.assertEqual(self.tr["evidence_accounting"]["first_attempts"]["first_attempts_counted"],
                         self.ready["mcq"]["unseen"]["total"])

    def test_tracker_is_read_only(self):
        before = self.d.snapshot()
        self.d.tracker()
        self.assertEqual(self.d.snapshot(), before, "no learner file changed or created")


class SharedWeakRuleTests(Case):
    def test_planner_and_tracker_use_one_weak_rule(self):
        study = [rec(DISTINCT[0], 2, False), rec(DISTINCT[1], 3, False, "unsure"), rec(DISTINCT[2], 40, False),
                 rec(DISTINCT[3], 20, True), rec(DISTINCT[3], 1, False, "sure")]
        d = self.data(study=study)
        tr = d.tracker()
        ctx = evidence.build_context(QUESTIONS, study, now=NOW, session_showings=[])
        s = planner._learner_state(QUESTIONS, study, [], [], [], ctx,
                                   evidence.collect_exposures((), (), [], [], [], NOW), NOW,
                                   curriculum.load_blueprint(), WEIGHTS)
        self.assertEqual([w["concept_id"] for w in tr["weak"]["concepts"]], s["weak"])
        self.assertIn(DISTINCT[0].concept_id, s["weak"])
        self.assertNotIn(DISTINCT[2].concept_id, s["weak"], "a miss older than 30 days is not 'currently missed'")
        plan = planner.plan_for_data_dir(QUESTIONS, d.path, minutes=300, now=NOW)
        self.assertEqual(plan["status"]["weak_concepts"], len(tr["weak"]["concepts"]))
        rem = next(b for b in plan["blocks"] if b["kind"] == "remediation")
        for item in rem["items"]:
            row = next(w for w in tr["weak"]["concepts"] if w["concept_id"] == item["concept_id"])
            self.assertEqual(item["reasons"], row["reasons"], "same reasons text in both views")

    def test_planner_has_no_private_weak_rule_left(self):
        src = Path(planner.__file__).read_text(encoding="utf-8")
        self.assertIn("readiness_tracker.weak_concepts(", src)
        self.assertNotIn("missed = defaultdict(list)", src)
        self.assertNotIn("import streamlit", Path(rt.__file__).read_text(encoding="utf-8"))

    def test_weak_rule_requires_a_context(self):
        with self.assertRaises(ValueError):
            rt.weak_concepts(QUESTIONS, [], context=None, mastery_state={}, now=NOW, concept_info={}, weights=WEIGHTS)


# --------------------------------------------------------------------------- disallowed evidence never credited

class DisallowedEvidenceTests(Case):
    def judged(self, rows, **kw):
        tr = self.data(study=rows, **kw).tracker()
        return tr, tr["evidence_accounting"]["mcq"]

    def assert_no_credit(self, tr, cid):
        c = tr["concepts"][cid]
        self.assertFalse(c["supported"])
        self.assertTrue(all(v["level"] != "demonstrated" for v in c["dimensions"].values()), cid)
        self.assertEqual(tr["totals"]["demonstrated"], 0)

    def test_control_two_independent_items_are_credited(self):
        a, b = CONTROL_PAIR
        tr, acc = self.judged([rec(a, 6), rec(b, 2)])
        c = tr["concepts"][a.concept_id]
        self.assertTrue(c["supported"])
        self.assertEqual(c["dimensions"][mastery.dimension_for(a, POLICY)]["level"], "demonstrated")
        self.assertEqual(acc["positive_evidence"], 2)

    def test_non_independent_family_pair_counts_once(self):
        a, b = FAMILY_PAIR
        self.assertEqual(UNITS[a.question_id], UNITS[b.question_id], "fixture: one scenario family")
        tr, acc = self.judged([rec(a, 6), rec(b, 2)])
        self.assertEqual(acc["positive_evidence"], 2, "both answers are valid answers...")
        self.assert_no_credit(tr, a.concept_id)  # ...but one independence unit: no support, no demonstrated level

    def test_guessed_and_unsure_correct_answers_are_never_positive(self):
        a, b = CONTROL_PAIR
        for conf in ("guess", "unsure"):
            with self.subTest(conf=conf):
                tr, acc = self.judged([rec(a, 6, True, conf), rec(b, 2, True, conf)])
                self.assertEqual((acc["positive_evidence"], acc["correct_not_sure"]), (0, 2))
                self.assert_no_credit(tr, a.concept_id)

    def test_revealed_repeat_is_excluded(self):
        a, b = CONTROL_PAIR
        miss = rec(a, 6, False)
        repeat = rec(a, NOW - timedelta(days=6) + timedelta(minutes=10))
        tr, acc = self.judged([miss, repeat, rec(b, 2)])
        self.assertEqual(acc["excluded"].get("revealed_repeat"), 1)
        self.assertFalse(tr["concepts"][a.concept_id]["supported"])
        self.assertIn(a.concept_id, [w["concept_id"] for w in tr["weak"]["concepts"]],
                      "a correct answer right after the reveal does not clear the miss")

    def test_status_blocked_answers_are_excluded_by_reason(self):
        a, b = CONTROL_PAIR
        revisions = evidence.load_content_revisions()
        sup_id = next(i for i, rows in sorted(revisions.items()) if i in BY_ID and BY_ID[i] in REVIEWED
                      and any(r["invalidates_prior_evidence"] for r in rows))
        sup = BY_ID[sup_id]
        revised = min(r["revised_at"] if isinstance(r["revised_at"], datetime) else learning.utc_time(r["revised_at"])
                      for r in revisions[sup_id] if r["invalidates_prior_evidence"])
        pre = rec(sup, revised - timedelta(days=1))
        # OQ-1 owner decision 2026-11-11: the pre-revision answer records its DOCUMENTED old version (an unknown
        # fingerprint is no longer assumed superseded; it is rejected as unverified_version)
        pre["content_fingerprint"] = next(r["previous_fingerprint"] for r in revisions[sup_id]
                                          if r["invalidates_prior_evidence"])
        retired = [q for q in QUESTIONS if q.purpose == "assessment" and learning.is_retired(q)]
        unreviewed = [q for q in QUESTIONS if q.purpose == "assessment" and not learning.is_retired(q)
                      and q.question_id in learning.unreviewed_question_ids([q])]
        malformed = {**rec(b, 4), "answer": b.correct_answer % len(b.options) + 1}  # correct=True, wrong answer
        no_time = {**rec(b, 3), "timestamp": "yesterday"}
        rows = [rec(a, 6, provisional=True), rec(b, 2, provisional=True), pre, malformed, no_time]
        expect = {"provisional": 2, "superseded_version": 1, "inconsistent_record": 1, "no_timestamp": 1}
        if retired:
            rows.append(rec(retired[0], 2))
            expect["retired"] = 1
        if unreviewed:
            rows.append(rec(unreviewed[0], 2))
            expect["unreviewed"] = 1
        tr, acc = self.judged(rows)
        self.assertEqual(acc["excluded"], dict(sorted(expect.items())))
        self.assertEqual(acc["positive_evidence"], 0)
        self.assertEqual(acc["eligible"] + acc["excluded_total"], acc["attempts"])
        self.assertIsNone(tr["freshness"]["latest_valid_answer_at"], "excluded answers are not 'valid evidence'")
        self.assert_no_credit(tr, a.concept_id)
        self.assertFalse(tr["concepts"][a.concept_id]["practised"], "provisional practice is exposure only")

    def test_mock_with_an_excluded_item_is_not_counted_and_says_why(self):
        from tests import test_b3_readiness as b3
        m = b3.mock(1)
        m["items"][0]["provisional"] = True
        d = self.data(mocks=[m])
        tr = d.tracker(now=b3.NOW)
        row = tr["mocks"]["results"][0]
        self.assertFalse(row["qualifying"])
        self.assertIn("item_provisional", row["reasons"])
        self.assertTrue(any("provisional" in t for t in row["reasons_text"]))
        self.assertEqual(tr["mocks"]["qualifying"], 0)

    def test_malformed_sources_fail_closed(self):
        bad_ledger = self.data(extra={"exposure_ledger.json": json.dumps([{"record_type": "exposure",
                                                                            "timestamp": NOW.isoformat()}])})
        with self.assertRaises(history.HistoryFormatError):
            bad_ledger.tracker()
        broken = self.data(extra={"mock_exam_history.json": "[1, 2"})
        before = broken.snapshot()
        with self.assertRaises(history.HistoryFormatError):
            broken.tracker()
        self.assertEqual(broken.snapshot(), before, "a malformed file is left untouched")

    def test_unreadable_side_files_only_withhold_their_section(self):
        d = self.data(study=[rec(DISTINCT[0], 2)], extra={benchmark_log.FILE_NAME: "{not json",
                                                           "learning_progress.json": "[]"})
        before = d.snapshot()
        tr = d.tracker()
        self.assertEqual(tr["benchmarks"]["state"], "withheld_error")
        self.assertEqual(tr["lesson_progress"]["state"], "withheld_error")
        self.assertEqual(tr["evidence_accounting"]["mcq"]["attempts"], 1, "the evidence report is still shown")
        self.assertEqual(d.snapshot(), before)


# --------------------------------------------------------------------------- learner simulations

class LearnerSimulationTests(Case):
    def test_progressive_learner_gains_evidence_monotonically(self):
        """Learner simulation 2: answers arrive over days; the tracker never runs ahead of the engine."""
        a, b = CONTROL_PAIR
        rows = [rec(a, 9), rec(b, 5)]
        dim = mastery.dimension_for(a, POLICY)
        early = self.data(study=rows[:1]).tracker(now=NOW - timedelta(days=8))
        late = self.data(study=rows).tracker()
        ce, cl = early["concepts"][a.concept_id], late["concepts"][a.concept_id]
        self.assertEqual(ce["dimensions"][dim]["level"], "emerging")
        self.assertTrue(ce["practised"] and not ce["supported"])
        self.assertEqual(cl["dimensions"][dim]["level"], "demonstrated")
        self.assertTrue(cl["supported"])
        self.assertGreaterEqual(late["totals"]["any_dimension_demonstrated"], early["totals"]["any_dimension_demonstrated"])
        latest = learning.utc_time(rows[1]["timestamp"])
        self.assertEqual(cl["dimensions"][dim]["turns_at_risk_on"],
                         (latest + timedelta(days=POLICY["at_risk_after_days"])).date().isoformat(),
                         "reassessment date = latest sure-correct + mastery policy at_risk_after_days")
        self.assertIn(a.concept_id, [x["concept_id"] for x in late["reassessment"]["demonstrated_turns_at_risk"]])
        self.assertEqual(late["overall"]["verdict"], "insufficient_evidence", "two answers never reach readiness")
        self.assert_no_claims(late)

    def test_forgetting_learner_is_at_risk_with_a_reason(self):
        """Learner simulation 3: demonstrated long ago (age) and demonstrated then missed (miss)."""
        a, b = CONTROL_PAIR
        old = self.data(study=[rec(a, 70), rec(b, 66)]).tracker()
        dim = mastery.dimension_for(a, POLICY)
        d = old["concepts"][a.concept_id]["dimensions"][dim]
        self.assertEqual(d["level"], "at_risk")
        self.assertIn(f"more than {POLICY['at_risk_after_days']} days", d["at_risk_reason"])
        self.assertTrue(old["concepts"][a.concept_id]["weak"])
        self.assertIn(a.concept_id, [r["concept_id"] for r in old["at_risk"]["rows"]])
        missed = self.data(study=[rec(a, 9), rec(b, 5), rec(a, 1, False)]).tracker()
        d = missed["concepts"][a.concept_id]["dimensions"][dim]
        self.assertEqual(d["level"], "at_risk")
        self.assertIn("miss", d["at_risk_reason"])
        self.assertTrue(any("at risk" in m for m in missed["concepts"][a.concept_id]["missing_evidence"]))

    def test_mock_only_learner(self):
        """Learner simulation 4: three fresh qualifying mocks and nothing else."""
        from tests import test_b3_readiness as b3
        mocks = [b3.mock(3), b3.mock(2), b3.mock(1)]
        tr = self.data(mocks=mocks).tracker(now=b3.NOW)
        self.assertEqual(tr["mocks"]["qualifying"], 3)
        self.assertEqual(sum(r["counted"] for r in tr["mocks"]["results"]), 3)
        self.assertEqual(tr["overall"]["verdict"], "insufficient_evidence", "mocks alone are not enough evidence")
        self.assertEqual(tr["evidence_accounting"]["mcq"]["attempts"], 0)
        gates = {m["gate"] for m in tr["missing_evidence"]}
        self.assertIn("sufficiency", gates)
        self.assertNotIn("mock_exams", gates)
        newest = learning.utc_time(mocks[-1]["submitted_at"])
        self.assertEqual(tr["reassessment"]["newest_qualifying_mock_must_be_repeated_by"],
                         (newest + timedelta(days=readiness.THRESHOLDS["last_mock_within_days"])).date().isoformat())
        oldest = learning.utc_time(mocks[0]["submitted_at"])
        self.assertEqual(tr["reassessment"]["oldest_counted_mock_leaves_window_on"],
                         (oldest + timedelta(days=readiness.THRESHOLDS["mock_window_days"])).date().isoformat())
        # a later study answer on an item served in those mocks is a repeat, never a first attempt
        q = BY_ID[mocks[0]["items"][0]["id"]]
        after = self.data(study=[rec(q, b3.NOW - timedelta(hours=1))], mocks=mocks).tracker(now=b3.NOW)
        self.assertEqual(after["evidence_accounting"]["first_attempts"]["first_attempts_counted"], 0)
        self.assertEqual(after["evidence_accounting"]["first_attempts"]["repeats_not_counted"], 1)

    def test_control_learner_reaches_only_the_top_verdict_wording(self):
        from tests import test_b3_readiness as b3
        study, pbqs, mocks = b3.control()
        tr = self.data(study=study, pbq=pbqs, mocks=mocks).tracker(now=b3.NOW)
        self.assertEqual(tr["overall"]["verdict"], readiness.TOP_VERDICT)
        self.assertEqual(tr["overall"]["verdict_text"], "Bank targets met; external criteria not verified")
        self.assertEqual(tr["blockers"]["learner"], [])
        self.assertTrue(tr["blockers"]["not_measured"], "criteria 5 and 6 stay listed as not measured")
        self.assertIsNotNone(tr["reassessment"]["oldest_counted_first_attempt_leaves_window_on"])
        self.assert_no_claims(tr)


# --------------------------------------------------------------------------- benchmarks in the tracker

class BenchmarkComparisonTests(Case):
    def test_comparison_is_labelled_uncalibrated_and_respects_insufficient_data(self):
        d = self.data(study=[rec(DISTINCT[0], 2)])
        rec_ = benchmark_log.make_record("Vendor A", "2026-11-01", "70/90", {"1.0": "80", "4": "65"}, "timed",
                                         now=NOW)
        benchmark_log.append_benchmark(rec_, benchmark_log.benchmark_path(d.path))
        tr = d.tracker()
        b = tr["benchmarks"]
        self.assertEqual(b["state"], "available")
        self.assertIn("Uncalibrated", b["note"])
        comp = b["comparison"][0]
        self.assertEqual(comp["score_percent"], 77.8)
        row = next(r for r in comp["domains"] if r["domain"] == "1.0")
        self.assertEqual(row["benchmark_percent"], 80.0)
        self.assertIsNone(row["engine_first_attempt_percent"], "1 first attempt < 15 per domain: insufficient")
        self.assertIsNone(row["difference_points"])
        self.assertFalse(row["comparable"])
        self.assert_no_claims(tr)

    def test_difference_uses_readiness_domain_accuracy_when_sufficient(self):
        from tests import test_b3_readiness as b3
        study, pbqs, mocks = b3.control()
        d = self.data(study=study, pbq=pbqs, mocks=mocks)
        benchmark_log.append_benchmark(benchmark_log.make_record("Vendor B", "2027-02-20", 82, {"2.0": 70}, now=b3.NOW),
                                       benchmark_log.benchmark_path(d.path))
        tr = d.tracker(now=b3.NOW)
        ready = readiness.readiness(QUESTIONS, study, pbqs, mocks, WEIGHTS, b3.NOW, session_showings=[])
        row = next(r for r in tr["benchmarks"]["comparison"][0]["domains"] if r["domain"] == "2.0")
        self.assertEqual(row["engine_first_attempt_percent"], ready["mcq"]["by_domain"]["2.0"]["accuracy"])
        self.assertEqual(row["difference_points"], round(70 - row["engine_first_attempt_percent"], 1))


# --------------------------------------------------------------------------- CLI

class CliTests(Case):
    @staticmethod
    def args(**over):
        base = dict(adaptive=False, limit=None, objective=None, review=False, lessons=False, lesson=None,
                    exercise=None, coverage=None, study=None, progress=False, pbq=None, mock=False, readiness=False,
                    acronyms=None, adaptive_session=None, plan=False, minutes=None, exam_date=None, tracker=False,
                    benchmark_add=None, benchmark_date=None, benchmark_score=None, benchmark_domain=None,
                    benchmark_notes=None)
        base.update(over)
        return argparse.Namespace(**base)

    def run_main(self, d, **over):
        out = StringIO()
        with patch.dict(_os.environ, {"SPE_DATA_DIR": str(d.path)}), redirect_stdout(out):
            code = main.main(self.args(**over))
        return code, out.getvalue()

    def test_tracker_flag_prints_and_writes_nothing(self):
        d = self.data(study=[rec(DISTINCT[0], 3, False)])
        before = d.snapshot()
        code, text = self.run_main(d, tracker=True)
        self.assertEqual(code, 0)
        self.assertIn("Readiness Tracker", text)
        self.assertIn("insufficient_evidence", text)
        self.assertIn("Attempts vs valid evidence", text)
        self.assertEqual(d.snapshot(), before)
        self.assertIsNone(FORBIDDEN.search(text))

    def test_benchmark_add_records_only_into_the_benchmark_log(self):
        d = self.data(study=[rec(DISTINCT[0], 3)])
        before = d.snapshot()
        code, text = self.run_main(d, benchmark_add="Vendor C", benchmark_date="2026-11-05", benchmark_score="81",
                                   benchmark_domain=["1.0=90", "5=7/10"], benchmark_notes="first try")
        self.assertEqual(code, 0, text)
        self.assertIn("Recorded Vendor C", text)
        self.assertIn("Uncalibrated", text)
        after = d.snapshot()
        self.assertEqual({k: v for k, v in after.items() if k in before}, before, "existing files untouched")
        stored = json.loads((d.path / benchmark_log.FILE_NAME).read_text())
        self.assertEqual(stored[0]["domains"], {"1.0": 90.0, "5.0": 70.0})

    def test_benchmark_options_are_validated(self):
        d = self.data()
        for over, needle in ((dict(benchmark_add="X", benchmark_score="80"), "needs --benchmark-date"),
                             (dict(benchmark_add="X", benchmark_date="2026-11-01", benchmark_score="750"),
                              "not a scaled score"),
                             (dict(tracker=True, benchmark_score="80"), "can only be used with --benchmark-add"),
                             (dict(tracker=True, plan=True), "Choose one mode")):
            with self.subTest(over=over):
                code, text = self.run_main(d, **over)
                self.assertEqual(code, 2)
                self.assertIn(needle, text)
        self.assertFalse((d.path / benchmark_log.FILE_NAME).exists())


if __name__ == "__main__":
    unittest.main()
