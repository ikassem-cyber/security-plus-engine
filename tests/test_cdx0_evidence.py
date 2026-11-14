"""Codex cycle-0 audit CDX0-02, CDX0-05..CDX0-08 regression tests and the cross-consumer consistency test
(2026-11-09; synthetic data and fixtures only, nothing written).

Root cause: evidence eligibility was decided separately in each consumer. evidence.attempt_verdict is now the one
rule; every test below fails on the pre-fix code (verified in a temp copy; engine-notes.md section 13)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from collections import Counter
from datetime import timedelta
import random
import unittest
from unittest.mock import patch

from security_plus_engine import evidence, mastery, pbq, readiness
from tests.test_codex_fixes import NOW, PB, REVIEWED, SUB_MAP, Q, att, master, pbq_attempt
from tests import test_b3_readiness as b3

GOOD = {"T1": {"S1": "c1", "S2": "c2", "S3": "c1"}}
POLICY = mastery.load_policy()


def gate(report, name):
    return next(g for g in report["gates"] if g["gate"] == name)


class CDX002PbqRevealedRepeatTests(unittest.TestCase):
    """CDX0-02: PBQ core and PBQ-dimension evidence bypassed the FA-03 revealed-repeat filter."""

    def run_case(self, exposures):
        q = Q("A0", "A-C1")
        r = pbq_attempt(GOOD, hours_ago=1)
        return master([q], [att(q, at=NOW - timedelta(days=3))], [r], pbqs=[PB], subitems=SUB_MAP,
                      exposures=exposures)["A-C1"]

    def test_codex_reproduction_pbq_just_after_exposure_is_not_evidence(self):
        s = self.run_case({"PB-X": [NOW - timedelta(hours=2)]})
        self.assertNotEqual(s["application"]["level"], "demonstrated", "PBQ shown 1 h earlier is a revealed repeat")
        self.assertNotEqual(s["pbq"]["level"], "demonstrated")
        self.assertFalse([e for e in s["application"]["evidence"] if e.get("source") == "pbq"])

    def test_control_without_prior_exposure_still_demonstrates(self):
        s = self.run_case({})
        self.assertEqual((s["application"]["level"], s["pbq"]["level"]), ("demonstrated", "demonstrated"))

    def test_a_miss_after_exposure_still_counts(self):
        q = Q("A0", "A-C1")
        bad = pbq_attempt({"T1": {"S1": "c2", "S2": "c1", "S3": "c2"}}, hours_ago=1)
        s = master([q], [], [bad], pbqs=[PB], subitems=SUB_MAP, exposures={"PB-X": [NOW - timedelta(hours=2)]})
        self.assertEqual([e["correct"] for e in s["A-C1"]["application"]["evidence"]], [False])


class CDX005PbqExposureLedgerTests(unittest.TestCase):
    """CDX0-05: readiness PBQ first attempts ignored the exposure ledger."""

    def test_codex_reproduction_previously_exposed_pbqs_are_not_first_attempts(self):
        h, p, m = b3.control()
        ledger = [{"record_type": "exposure", "item_id": x["pbq_id"], "kind": "pbq",
                   "timestamp": (b3.NOW - timedelta(days=2)).isoformat()} for x in p]
        rpt = readiness.readiness(b3.QUESTIONS, h, p, m, b3.WEIGHTS, b3.NOW, exposure_ledger=ledger)
        self.assertEqual(rpt["pbq"]["recent_distinct_pbqs"], 0)
        self.assertFalse(gate(rpt, "pbq")["met"])
        self.assertNotEqual(rpt["verdict"], b3.TOP)

    def test_ledger_rows_from_the_mock_sitting_itself_are_not_prior(self):
        pid = b3.VARIED_PBQS[0]
        start = b3.NOW - timedelta(days=1, hours=2)
        mock = {"record_type": "mock_exam", "started_at": start.isoformat(),
                "submitted_at": (start + timedelta(minutes=80)).isoformat(),
                "items": [{"kind": "pbq", "id": pid, "points": 9, "max": 10, "confidence": "sure"}]}
        # the mock's own unfinished-state row carries its sitting (evidence.mock_state_exposures does): own showing
        ledger = [{"record_type": "exposure", "item_id": pid, "timestamp": (start + timedelta(minutes=5)).isoformat(),
                   "sitting": start.isoformat()}]
        # round 13 (owner Q7): the native PBQ row the mock submit writes is the authoritative first attempt
        native = {"record_type": "pbq_attempt", "pbq_id": pid, "mode": "mock_exam", "fraction": 0.9,
                  "confidence": "sure", "timestamp": mock["submitted_at"], "shown_at": mock["started_at"]}
        out = readiness.pbq_evidence([native], b3.NOW, mock_history=[mock],
                                     exposures=evidence.all_exposures(ledger=ledger))
        self.assertEqual(out["by_pbq"], {pid: 90.0})
        before = [{"record_type": "exposure", "item_id": pid, "timestamp": (start - timedelta(days=1)).isoformat()}]
        out = readiness.pbq_evidence([native], b3.NOW, mock_history=[mock],
                                     exposures=evidence.all_exposures(ledger=before))
        self.assertEqual(out["by_pbq"], {}, "shown in an earlier sitting: no first attempt left")


class CDX006AcronymEvidenceTests(unittest.TestCase):
    """CDX0-06: acronym "demonstrated" accepted revealed repeats and stale evidence."""
    ENTRY = {"entry_id": "AC", "term": "AC", "competency": "apply", "applied_assessments": ["AC1", "AC2"],
             "recall_assessments": [], "pbqs": []}

    def status(self, hist):
        a, b = Q("AC1", "AC-C1"), Q("AC2", "AC-C1")
        rpt = readiness.readiness([a, b], hist, [], [], {"1.0": 100}, NOW, acronym_entries=[self.ENTRY],
                                  compatibility={})
        return rpt["acronyms"]["entries"]["AC"]["status"]

    def codex_history(self, age_days=0):
        h = []
        for i, q in enumerate([Q("AC1", "AC-C1"), Q("AC2", "AC-C1")]):
            t = NOW - timedelta(hours=4 - i, days=age_days)
            h.extend([att(q, False, "unsure", at=t), att(q, at=t + timedelta(minutes=1))])
        return h

    def test_codex_reproduction_revealed_repeats_do_not_demonstrate(self):
        self.assertNotEqual(self.status(self.codex_history(0)), "demonstrated")

    def test_codex_reproduction_stale_evidence_does_not_demonstrate(self):
        self.assertNotEqual(self.status(self.codex_history(100)), "demonstrated")
        genuine = [att(Q("AC1", "AC-C1"), at=NOW - timedelta(days=100)), att(Q("AC2", "AC-C1"), at=NOW - timedelta(days=99))]
        self.assertEqual(self.status(genuine), "no_evidence", "older than the evidence window")

    def test_control_genuine_first_attempts_demonstrate(self):
        genuine = [att(Q("AC1", "AC-C1"), at=NOW - timedelta(days=3)), att(Q("AC2", "AC-C1"), at=NOW - timedelta(days=1))]
        self.assertEqual(self.status(genuine), "demonstrated")


class CDX007MockVersionTests(unittest.TestCase):
    """CDX0-07: mock qualification checked current item IDs, not the versions answered."""

    def revisions(self, mocks, fingerprints=()):
        return {it["id"]: [{"revised_at": b3.NOW - timedelta(hours=12), "invalidates_prior_evidence": True,
                            "invalidated_fingerprints": list(fingerprints), "reason": "x"}]
                for exam in mocks for it in exam["items"]}

    def test_codex_reproduction_superseded_mock_versions_never_qualify(self):
        h, p, m = b3.control()
        with patch.object(evidence, "load_content_revisions", return_value=self.revisions(m)):
            rpt = readiness.readiness(b3.QUESTIONS, h, p, m, b3.WEIGHTS, b3.NOW)
        self.assertEqual(rpt["mock_exams"]["qualifying_count"], 0)
        self.assertNotEqual(rpt["verdict"], b3.TOP)
        self.assertIn("item_superseded_version", rpt["mock_exams"]["results"][0]["rejected"])

    def test_a_mock_that_answered_the_current_version_still_qualifies(self):
        h, p, m = b3.control()
        for exam in m:
            for it in exam["items"]:
                it["content_fingerprint"] = evidence.content_fingerprint(b3.BY_ID[it["id"]])
        with patch.object(evidence, "load_content_revisions", return_value=self.revisions(m)):
            rpt = readiness.readiness(b3.QUESTIONS, h, p, m, b3.WEIGHTS, b3.NOW)
        self.assertEqual(rpt["mock_exams"]["qualifying_count"], 3)
        self.assertEqual(rpt["verdict"], b3.TOP)

    def test_new_mock_records_carry_the_answered_version(self):
        from security_plus_engine import mock_exam
        q = b3.VALID[0]
        # CDX5-01 (engine-notes section 18): the fingerprint comes from the FORM (the version shown, as
        # assemble_form records it), not from the bank at scoring time; a form without one records none.
        shown = {"kind": "mcq", "id": q.question_id, "unseen": True,
                 "content_fingerprint": evidence.content_fingerprint(q)}
        for item, want in ((shown, evidence.content_fingerprint(q)),
                           ({"kind": "mcq", "id": q.question_id, "unseen": True}, None)):
            session = mock_exam.MockExamSession({"items": [item], "exam_code": "x", "seed": 1,
                                                 "duration_minutes": 90}, NOW)
            session.responses[0] = q.correct_answer
            session.submitted_at = NOW + timedelta(minutes=1)
            row = mock_exam.score_session(session, {q.question_id: q}, {}, mock_exam.load_profile())["items"][0]
            self.assertEqual(row.get("content_fingerprint"), want)


class CDX008RetiredPbqTests(unittest.TestCase):
    """CDX0-08: retired PBQs kept PBQ-dimension mastery."""

    def test_codex_reproduction_retired_pbq_gives_no_pbq_dimension(self):
        q = Q("A0", "A-C1")
        r = pbq_attempt(GOOD, hours_ago=1)
        s = master([q], [], [r], pbqs=[dict(PB, retired=True)], subitems=SUB_MAP).get("A-C1")
        self.assertTrue(s is None or s["pbq"]["level"] == "none", s and s["pbq"])
        live = master([q], [], [r], pbqs=[PB], subitems=SUB_MAP)["A-C1"]
        self.assertEqual(live["pbq"]["level"], "demonstrated", "control: the live PBQ still counts")


class CDX106RetentionSeedTests(unittest.TestCase):
    """CDX1-06: a revealed-repeat correction seeded readiness retention credit."""

    def test_codex_reproduction_revealed_correction_seeds_no_retention(self):
        a, b = Q("R1"), Q("R2")
        t = NOW - timedelta(days=8)
        h = [att(a, False, "unsure", at=t), att(a, at=t + timedelta(minutes=1)), att(b, at=NOW)]
        v = evidence.attempt_verdict(a, h[1], exposures=evidence.all_exposures(h), now=NOW)
        self.assertEqual(v.blocker, "revealed_repeat")
        r = readiness.mcq_evidence([a, b], h, NOW, compatibility={})
        self.assertEqual(r.get("retained", {}).get("total", 0), 0)

    def test_control_genuine_earlier_answer_seeds_retention(self):
        a, b = Q("R1"), Q("R2")
        h = [att(a, at=NOW - timedelta(days=8)), att(b, at=NOW)]
        self.assertEqual(readiness.mcq_evidence([a, b], h, NOW, compatibility={})["retained"]["total"], 1)


class CDX107V2PreviewTests(unittest.TestCase):
    """CDX1-07: the displayed v2 preview counted retired (and superseded) items."""

    def hist(self, qs):
        return [att(q, at=NOW - timedelta(days=8 if i < 4 else 1)) for i, q in enumerate(qs)]

    def test_codex_reproduction_retired_items_give_no_v2_state(self):
        from security_plus_engine import mastery_v2
        qs = [Q("V" + str(i), retired=True) for i in range(8)]
        self.assertEqual(mastery_v2.concept_states(qs, self.hist(qs), NOW, compatibility={}), {})
        self.assertEqual(mastery_v2.STATUS, "preview_inactive", "v2 stays preview-only")

    def test_superseded_versions_give_no_v2_state_and_live_items_still_do(self):
        from security_plus_engine import mastery_v2
        qs = [Q("V" + str(i)) for i in range(8)]
        rev = {q.question_id: [{"revised_at": NOW - timedelta(hours=1), "invalidates_prior_evidence": True,
                                "invalidated_fingerprints": [], "reason": "x"}] for q in qs}
        self.assertEqual(mastery_v2.concept_states(qs, self.hist(qs), NOW, compatibility={}, revisions=rev), {})
        live = mastery_v2.concept_states(qs, self.hist(qs), NOW, compatibility={}, revisions={})
        self.assertEqual(live[qs[0].concept_id]["attempts"], 8)


class CDX108MockPbqVersionTests(unittest.TestCase):
    """CDX1-08: a mock-served PBQ was version-checked at submission, not at the sitting start."""

    def test_codex_reproduction_revision_during_the_sitting_supersedes(self):
        pid = b3.VARIED_PBQS[0]
        start = b3.NOW - timedelta(days=1, hours=2)
        m = {"record_type": "mock_exam", "started_at": start.isoformat(),
             "submitted_at": (start + timedelta(minutes=80)).isoformat(),
             "items": [{"kind": "pbq", "id": pid, "points": 9, "max": 10, "confidence": "sure"}]}
        rev = {pid: [{"revised_at": start + timedelta(minutes=40), "invalidates_prior_evidence": True,
                      "invalidated_fingerprints": []}]}
        # round 13 (owner Q7): the native PBQ row the mock submit writes is the authoritative first attempt
        native = [{"record_type": "pbq_attempt", "pbq_id": pid, "mode": "mock_exam", "fraction": 0.9,
                   "confidence": "sure", "timestamp": m["submitted_at"], "shown_at": m["started_at"]}]
        self.assertEqual(readiness.pbq_evidence(native, b3.NOW, mock_history=[m], revisions=rev)["by_pbq"], {})
        before = {pid: [dict(rev[pid][0], revised_at=start - timedelta(minutes=1))]}
        self.assertEqual(readiness.pbq_evidence(native, b3.NOW, mock_history=[m], revisions=before)["by_pbq"],
                         {pid: 90.0}, "control: revised before the sitting, the version shown is current")


class CDX109DuplicateRowTests(unittest.TestCase):
    """CDX1-09: identical earliest-timestamp rows multiplied first-attempt evidence."""

    def test_codex_reproduction_duplicates_count_once(self):
        q = Q("D1")
        a = att(q)
        r = readiness.mcq_evidence([q], [dict(a) for _ in range(40)], NOW, compatibility={})
        self.assertEqual((r["unseen"]["total"], r["application"]["total"]), (1, 1))
        s = master([q], [dict(a) for _ in range(40)])
        self.assertEqual(len(s[q.concept_id]["application"]["evidence"]), 1)


class CDX201RetentionWindowTests(unittest.TestCase):
    """CDX2-01: a stale (pre-window) answer seeded readiness retention."""

    def test_codex_reproduction_stale_answer_seeds_no_retention(self):
        a, b = Q("S1"), Q("S2")
        h = [att(a, at=NOW - timedelta(days=70)), att(b, at=NOW)]
        r = readiness.mcq_evidence([a, b], h, NOW, compatibility={}, window_start=NOW - timedelta(days=60))
        self.assertEqual(r.get("retained", {}).get("total", 0), 0)
        self.assertEqual(r["stale_first_attempts"]["total"], 1)

    def test_control_in_window_answer_still_seeds(self):
        a, b = Q("S1"), Q("S2")
        h = [att(a, at=NOW - timedelta(days=30)), att(b, at=NOW)]
        r = readiness.mcq_evidence([a, b], h, NOW, compatibility={}, window_start=NOW - timedelta(days=60))
        self.assertEqual(r["retained"]["total"], 1)


class CDX202V2RevealedRepeatTests(unittest.TestCase):
    """CDX2-02: revealed-repeat corrections restored the displayed v2 preview to "retained"."""

    def test_codex_reproduction_revealed_corrections_do_not_restore_retained(self):
        from security_plus_engine import mastery_v2
        qs = [Q("V" + str(i)) for i in range(8)]
        h = [att(q, at=NOW - timedelta(days=8)) for q in qs]
        h += [att(q, False, "unsure", at=NOW - timedelta(minutes=1)) for q in qs]
        h += [att(q, at=NOW) for q in qs]
        s = mastery_v2.concept_states(qs, h, NOW, compatibility={})[qs[0].concept_id]
        self.assertNotIn(s["state"], {"retained", "supported"})
        self.assertEqual(s["attempts"], 16, "the 8 revealed corrections are exposure only")
        self.assertEqual(mastery_v2.STATUS, "preview_inactive")


class CDX203PlannerExposureTests(unittest.TestCase):
    """CDX2-03: the study planner stripped provisional attempts (their exposure) before mastery."""

    def test_codex_reproduction_planner_mastery_keeps_provisional_exposure(self):
        from security_plus_engine import study_plan
        a, b = Q("P1"), Q("P2")
        h = [att(a, False, "unsure", at=NOW - timedelta(days=2, minutes=1), provisional=True),
             att(a, at=NOW - timedelta(days=2)), att(b, at=NOW - timedelta(days=1))]
        real = mastery.concept_mastery
        self.assertEqual(real([a, b], h, (), NOW)[a.concept_id]["application"]["level"], "emerging")
        with patch.object(mastery, "concept_mastery", wraps=real) as spy:
            study_plan.build_plan([a, b], h, now=NOW)
        args, kw = spy.call_args
        self.assertEqual(len(args[1]), 3)
        self.assertEqual(real(*args, **kw)[a.concept_id]["application"]["level"], "emerging")


def _cdx3_two_corrections():
    qs = [Q("C1"), Q("C2")]
    h = []
    for q, d in zip(qs, (3, 1)):
        t = NOW - timedelta(days=d)
        h += [att(q, False, "unsure", at=t), att(q, at=t + timedelta(minutes=1))]
    return qs, h


def _cdx3_index(cid):
    return ({cid: "1.1"}, {"1.1": "independent_agent_reviewed"}, {cid: ["independent_agent_reviewed"]}, {})


class CDX301DisplayEvidenceTests(unittest.TestCase):
    """CDX3-01: coverage and answer feedback called learning_state without the shared rule."""

    def test_codex_reproduction_coverage_needs_context_and_rejects_corrections(self):
        from security_plus_engine import coverage
        qs, h = _cdx3_two_corrections()
        cid = qs[0].concept_id
        m = {"items": [{"item_id": "1.1-T01", "objective_id": "1.1", "text": "test", "mapping_basis": "manual",
                        "concept_ids": [cid]}]}
        with patch.object(coverage, "_teaching_index", return_value=_cdx3_index(cid)):
            with self.assertRaises(ValueError):
                coverage.item_status(m, qs, h, NOW)  # deliberate negative call (the Codex call): no context is no longer accepted
            row = coverage.item_status(m, qs, h, NOW, context=evidence.build_context(qs, h, now=NOW))[0]
        self.assertIs(row["evidence_supported"], False)

    def test_codex_reproduction_feedback_caption_needs_context_and_rejects_corrections(self):
        from security_plus_engine import web_service
        qs, h = _cdx3_two_corrections()
        with patch.object(web_service.engine, "QUESTIONS", qs):
            with self.assertRaises(TypeError):
                web_service.concept_evidence(qs[0].concept_id, h, NOW)  # deliberate negative call (the Codex call)
            s = web_service.concept_evidence(qs[0].concept_id, h, NOW, context=evidence.build_context(qs, h, now=NOW))
        self.assertEqual((s["status"], s["distinct_sure_correct"]), ("learning", 0))

    def test_control_genuine_answers_are_supported_in_both_displays(self):
        from security_plus_engine import coverage, web_service
        qs = [Q("C1"), Q("C2")]
        h = [att(qs[0], at=NOW - timedelta(days=3)), att(qs[1], at=NOW - timedelta(days=1))]
        cid = qs[0].concept_id
        m = {"items": [{"item_id": "1.1-T01", "objective_id": "1.1", "text": "t", "mapping_basis": "manual",
                        "concept_ids": [cid]}]}
        ctx = evidence.build_context(qs, h, now=NOW)
        with patch.object(coverage, "_teaching_index", return_value=_cdx3_index(cid)):
            self.assertIs(coverage.item_status(m, qs, h, NOW, context=ctx)[0]["evidence_supported"], True)
        with patch.object(web_service.engine, "QUESTIONS", qs):
            self.assertEqual(web_service.concept_evidence(cid, h, NOW, context=ctx)["status"], "supported")


class CDX302ProgressExposureTests(unittest.TestCase):
    """CDX3-02: progress built exposure from study history only (no mocks, no ledger)."""

    def test_codex_reproduction_ledger_showings_block_progress_support(self):
        from security_plus_engine import progress
        qs = [Q("C1"), Q("C2")]
        cid = qs[0].concept_id
        h = [att(q, at=NOW - timedelta(days=d)) for q, d in zip(qs, (3, 1))]
        ledger = [{"record_type": "exposure", "item_id": q.question_id,
                   "timestamp": (NOW - timedelta(days=d, hours=1)).isoformat()} for q, d in zip(qs, (3, 1))]
        bp = {"1.1": {"domain": "1.0", "title": "test", "concepts": {cid: {}}}}
        with self.assertRaises(TypeError):
            progress.build_report(qs, h, bp, NOW, compatibility={})  # deliberate negative call (the Codex call): context is required
        o = progress.build_report(qs, h, bp, NOW, compatibility={},
                                  context=evidence.build_context(qs, h, ledger=ledger, now=NOW))["objectives"][0]
        self.assertEqual(o["supported_concepts"], 0)
        self.assertNotEqual(o["status"], "supported")
        mock = [{"record_type": "mock_exam", "started_at": (NOW - timedelta(days=4)).isoformat(),
                 "submitted_at": (NOW - timedelta(days=4) + timedelta(minutes=30)).isoformat(),
                 "items": [{"kind": "mcq", "id": q.question_id} for q in qs]}]
        o = progress.build_report(qs, h, bp, NOW, compatibility={},
                                  context=evidence.build_context(qs, h, mock_history=mock, now=NOW))["objectives"][0]
        self.assertEqual(o["supported_concepts"], 0, "a mock showing blocks it too")
        o = progress.build_report(qs, h, bp, NOW, compatibility={},
                                  context=evidence.build_context(qs, h, now=NOW))["objectives"][0]
        self.assertEqual(o["supported_concepts"], 1, "control: no prior showing")


class EvidenceContextRequiredScanTests(unittest.TestCase):
    """CDX3 structural guard: every call of an evidence display/report API passes an evidence context, and contexts
    are only built by evidence.build_context / load_context. Scans src, tools and tests (AST)."""
    APIS = {"learning_state", "concept_evidence"}

    def test_no_evidence_api_call_without_context(self):
        import ast
        root = _Path(__file__).resolve().parents[1]
        bad = []
        for path in sorted(list((root / "src").rglob("*.py")) + list((root / "tools").rglob("*.py"))
                           + list((root / "tests").rglob("*.py"))):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
                owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else None
                kws = {k.arg for k in node.keywords}
                where = f"{path.relative_to(root)}:{node.lineno}"
                if name in self.APIS and "context" not in kws:
                    bad.append(f"{where} {name}")
                elif name == "build_report" and owner == "progress" and "context" not in kws:
                    bad.append(f"{where} progress.build_report")
                elif name == "item_status" and ("history" in kws or len(node.args) >= 3) and "context" not in kws:
                    bad.append(f"{where} item_status with history")
                elif name in {"EvidenceContext", "_learning_state"} and path.name not in {"evidence.py",
                                                                                         "learning.py"}:
                    bad.append(f"{where} {name} outside its module")
                elif "src" in path.relative_to(root).parts[:1]:
                    # CDX4: product code never calls an evidence engine without its exposure inputs
                    need = {("mastery", "concept_mastery"): "exposures", ("mastery_v2", "concept_states"): "exposures",
                            (None, "concept_states"): "exposures",
                            ("readiness", "readiness"): "exposure_ledger"}.get((owner, name))
                    if need and need not in kws:
                        bad.append(f"{where} {name} without {need}")
        # only the deliberate negative calls (marked, each asserted to raise) are exempt
        def marked(b):
            file, line = b.split()[0].rsplit(":", 1)
            return "deliberate negative call" in (root / file).read_text(encoding="utf-8").splitlines()[int(line) - 1]
        self.assertEqual([b for b in bad if not marked(b)], [])
        self.assertEqual(sum(marked(b) for b in bad), 4, "the four negative calls are still present")

    def test_no_history_error_is_swallowed_into_empty_evidence_inputs(self):
        """CDX4-02 guard: in product code, no `except HistoryError/HistoryFormatError` handler substitutes an empty
        history/ledger/mock list (fail closed: show the error, withhold evidence)."""
        import ast
        root = _Path(__file__).resolve().parents[1]
        bad = []
        for path in sorted((root / "src").rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(node, ast.ExceptHandler) or node.type is None:
                    continue
                names = {n.attr if isinstance(n, ast.Attribute) else getattr(n, "id", None)
                         for n in (node.type.elts if isinstance(node.type, ast.Tuple) else [node.type])}
                if not names & {"HistoryError", "HistoryFormatError"}:
                    continue
                for stmt in ast.walk(ast.Module(body=node.body, type_ignores=[])):
                    if isinstance(stmt, ast.Assign) and isinstance(stmt.value, (ast.List, ast.Tuple)) \
                            and not stmt.value.elts:
                        bad.append(f"{path.relative_to(root)}:{stmt.lineno}")
        self.assertEqual(bad, [])

    def test_missing_context_raises(self):
        from security_plus_engine import learning
        with self.assertRaises(ValueError):
            learning.learning_state([], {"X"}, NOW, context=None)
        with self.assertRaises(TypeError):
            evidence.EvidenceContext(object(), NOW, {}, {}, {}, {}, {})  # deliberate negative call


class CDX401UnknownItemTests(unittest.TestCase):
    """CDX4-01: IDs absent from the bank were eligible evidence through EvidenceContext.verdict."""

    def test_codex_reproduction_unknown_ids_never_show_support(self):
        from security_plus_engine import web_service
        qs = [Q("BANK")]
        cid = qs[0].concept_id
        h = [att(Q("REMOVED1"), at=NOW - timedelta(days=3)), att(Q("REMOVED2"), at=NOW - timedelta(days=1))]
        ctx = evidence.build_context(qs, h, now=NOW)
        self.assertEqual(ctx.verdict(h[0]).blocker, "unknown_item")
        self.assertTrue(ctx.verdict(h[0]).counts_as_exposure)
        self.assertNotEqual(web_service.concept_evidence(cid, h, NOW, context=ctx)["status"], "supported")
        bp = {"1.1": {"domain": "1.0", "title": "t", "concepts": {cid: {}}}}
        self.assertNotEqual(progress_status(qs, h, bp, ctx), "supported")

    def test_unknown_pbq_gives_no_pbq_dimension(self):
        q = Q("A0", "A-C1")
        rec = {"record_type": "pbq_attempt", "pbq_id": "PBQ-GONE", "concept_ids": ["A-C1"], "fraction": 0.95,
               "confidence": "sure", "timestamp": (NOW - timedelta(days=1)).isoformat()}
        from tests.test_codex_fixes import policy_v5
        s = master([q], [att(q, at=NOW - timedelta(days=2))], [rec], pbqs=[], policy=policy_v5())
        self.assertEqual(s["A-C1"]["pbq"]["level"], "none")


def progress_status(qs, h, bp, ctx):
    from security_plus_engine import progress
    return progress.build_report(qs, h, bp, NOW, compatibility={}, context=ctx)["objectives"][0]["status"]


class CDX402MalformedHistoryTests(unittest.TestCase):
    """CDX4-02: a malformed ledger / mock history was replaced by [] (exposures dropped) in web mastery."""

    def test_codex_reproduction_malformed_ledger_fails_closed(self):
        from security_plus_engine import web_service
        qs = [Q("C1"), Q("C2")]
        h = [att(q, at=NOW - timedelta(days=d)) for q, d in zip(qs, (3, 1))]
        with patch.object(web_service, "read_exposure_ledger", side_effect=web_service.HistoryError("bad ledger")), \
                patch.object(web_service, "read_mock_history", return_value=[]):
            with self.assertRaises(web_service.HistoryError):
                web_service.exposure_map()
            with self.assertRaises(web_service.HistoryError):
                web_service.concept_mastery(qs, h, (), NOW)
        with patch.object(web_service, "read_exposure_ledger", return_value=[]), \
                patch.object(web_service, "read_mock_history", side_effect=web_service.HistoryError("bad mocks")):
            with self.assertRaises(web_service.HistoryError):
                web_service.exposure_map()

    def test_malformed_files_mean_no_evidence_context(self):
        import tempfile
        from security_plus_engine import history
        for name in ("pbq_history.json", "mock_exam_history.json", "exposure_ledger.json"):
            for content in ("{not json", "[1]"):
                with self.subTest(file=name, content=content), tempfile.TemporaryDirectory() as d:
                    (_Path(d) / name).write_text(content)
                    with self.assertRaises(history.HistoryFormatError):
                        evidence.load_context([], [], now=NOW, directory=d)


class CDX501MockShownVersionTests(unittest.TestCase):
    """CDX5-01: a mock resumed after a key revision was scored and stamped with the submission-time version."""

    def run_case(self, strip_form_fingerprints=False):
        from dataclasses import replace
        from security_plus_engine import mock_exam
        qs = [Q(f"M{i}") for i in range(90)]
        p = mock_exam.load_profile()
        form = mock_exam.assemble_form(qs, [], [], [], p, 7, total_items=90, pbq_count=0)
        if strip_form_fingerprints:  # an older saved state, written before forms recorded versions
            form["items"] = [{k: v for k, v in it.items() if k != "content_fingerprint"} for it in form["items"]]
        s = mock_exam.MockExamSession(form, NOW - timedelta(hours=2))
        old = {q.question_id: q for q in qs}
        for i, it in enumerate(form["items"]):
            s.responses[i] = old[it["id"]].correct_answer
            s.confidence[i] = "sure"
        id0 = form["items"][0]["id"]
        s.responses[0] = 2  # wrong on the version originally shown
        current = dict(old)
        current[id0] = replace(old[id0], correct_answer=2)
        s.submitted_at = s.started_at + timedelta(minutes=80)
        rev = {id0: [{"revised_at": s.started_at + timedelta(minutes=40), "invalidates_prior_evidence": True,
                      "invalidated_fingerprints": [evidence.content_fingerprint(old[id0])]}]}
        r = mock_exam.score_session(s, current, {}, p)
        r["record_type"] = "mock_exam"
        x = readiness.mock_evidence([mock_exam.mock_record(r) | {"record_type": "mock_exam"}], NOW, set(current),
                                    questions=list(current.values()), duration_minutes=90,
                                    revisions=rev)["results"][0]
        return form, r, old, id0, x

    def test_codex_reproduction_revised_key_mid_sitting_never_qualifies(self):
        form, r, old, id0, x = self.run_case()
        self.assertIn("content_fingerprint", form["items"][0], "the form stores the version shown")
        self.assertEqual(r["items"][0]["content_fingerprint"], evidence.content_fingerprint(old[id0]))
        self.assertTrue(r["items"][0].get("version_changed_since_shown"))
        self.assertFalse(x["qualifying"])
        self.assertIn("item_superseded_version", x["rejected"])

    def test_old_saved_state_without_fingerprints_fails_closed(self):
        form, r, old, id0, x = self.run_case(strip_form_fingerprints=True)
        self.assertNotIn("content_fingerprint", r["items"][0], "unknown version: none recorded")
        self.assertFalse(x["qualifying"], "judged by the sitting start: revised during the sitting")

    def test_mock_pbq_attempts_record_the_sitting_start(self):
        import tempfile
        from security_plus_engine import web_service
        item = next(p for p in pbq.load_pbqs() if p["pbq_id"] == b3.VARIED_PBQS[0])
        result = pbq.grade(item, {})
        with tempfile.TemporaryDirectory() as d:
            rec, _ = web_service.record_pbq_attempt(item, result, "sure", "mock-x", mode="mock_exam",
                                                    path=_Path(d) / "pbq_history.json", shown_at=NOW.isoformat())
        self.assertEqual(rec["shown_at"], NOW.isoformat())


class SweepProgressReportTests(unittest.TestCase):
    """Codebase sweep: the progress report's "supported" status used every sure-correct answer."""

    def report(self, bank, hist):
        from security_plus_engine import progress
        blueprint = {"9.1": {"domain": "9.0", "title": "A", "concepts": {"9.1-C01": "One"}}}
        ctx = evidence.build_context(bank, hist, now=NOW)
        return progress.build_report(bank, hist, blueprint, now=NOW, compatibility={}, lesson_ids=set(),
                                     context=ctx)["objectives"][0]

    def test_retired_items_never_make_a_concept_supported(self):
        bank = [Q("P1", "9.1-C01", objective_id="9.1"), Q("P2", "9.1-C01", objective_id="9.1")]
        hist = [att(bank[0], at=NOW - timedelta(days=3)), att(bank[1], at=NOW - timedelta(days=1))]
        self.assertEqual(self.report(bank, hist)["status"], "supported", "control")
        retired = [Q("P1", "9.1-C01", objective_id="9.1", retired=True), Q("P2", "9.1-C01", objective_id="9.1",
                                                                            retired=True)]
        self.assertNotEqual(self.report(retired, hist)["status"], "supported")


# --------------------------------------------------------------------------- cross-consumer consistency

def _pbq(pid, status="independent_agent_reviewed", retired=False):
    return dict(PB, pbq_id=pid, content_review={"status": status}, retired=retired)


class CrossConsumerConsistencyTests(unittest.TestCase):
    """For randomised synthetic histories, every consumer's eligible set equals evidence.attempt_verdict's verdict."""
    SEEDS = range(12)

    def world(self, seed):
        rng = random.Random(seed)
        bank = []
        for i in range(14):
            bank.append(Q(f"R{i:02d}", f"R-C{i % 3}", rng.choice(["easy", "medium", "hard"]),
                          rng.choice(["scenario", "MCQ"]),
                          content_review={"status": rng.choice(["independent_agent_reviewed"] * 4 + ["agent_draft"])},
                          retired=rng.random() < 0.15))
        revisions = {q.question_id: [{"revised_at": NOW - timedelta(days=rng.randint(1, 40)),
                                      "invalidates_prior_evidence": True, "invalidated_fingerprints": [], "reason": "x"}]
                     for q in bank if rng.random() < 0.2}
        hist = []
        for _ in range(70):
            q = rng.choice(bank)
            t = NOW - timedelta(days=rng.randint(0, 90), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
            extra = {"provisional": True} if rng.random() < 0.08 else {}
            if rng.random() < 0.3:
                extra["content_fingerprint"] = evidence.content_fingerprint(q)
            hist.append(att(q, rng.random() < 0.7, rng.choice(["sure", "sure", "unsure", "guess"]), at=t, **extra))
        catalog = [_pbq("RP0"), _pbq("RP1"), _pbq("RP2", "agent_draft"), _pbq("RP3", retired=True), _pbq("RP4")]
        subitems = {p["pbq_id"]: SUB_MAP["PB-X"] for p in catalog}
        precs = []
        for _ in range(14):
            p = rng.choice(catalog)
            resp = {"T1": {s: rng.choice(["c1", "c2"]) for s in ("S1", "S2", "S3")}}
            precs.append(pbq_attempt(resp, rng.choice(["sure", "unsure"]), rng.randint(1, 24 * 80), item=p))
        ledger = [{"record_type": "exposure", "item_id": rng.choice([q.question_id for q in bank] + ["RP0", "RP1", "RP4"]),
                   "timestamp": (NOW - timedelta(days=rng.randint(0, 80), hours=rng.randint(0, 23))).isoformat()}
                  for _ in range(15)]
        # CDX1-06: a revealed correction 20 days ago, then a fresh item of the same concept (must NOT be retained)
        rx1, rx2 = Q("RX1", "R-CX"), Q("RX2", "R-CX")
        bank += [rx1, rx2]
        t = NOW - timedelta(days=20)
        hist += [att(rx1, False, "unsure", at=t), att(rx1, at=t + timedelta(minutes=1)), att(rx2, at=NOW - timedelta(days=2))]
        hist += [dict(rng.choice(hist)) for _ in range(5)]  # CDX1-09: imported exact duplicates
        # CDX4-01: attempts on IDs absent from the bank (removed items): exposure only, never evidence anywhere
        gone = [Q(f"GONE{i}", rng.choice(["R-C0", "R-C1", "R-C2"])) for i in range(3)]
        hist += [att(g, at=NOW - timedelta(days=d)) for g in gone for d in (1, 3)]
        precs += [dict(rng.choice(precs)) for _ in range(2)]
        revisions["RP0"] = [{"revised_at": NOW - timedelta(days=rng.randint(1, 20), minutes=30),
                             "invalidates_prior_evidence": True, "invalidated_fingerprints": [], "reason": "x"}]
        mocks = []
        for k in range(3):  # CDX1-08: mock-served PBQs, judged at the sitting start
            start = NOW - timedelta(days=rng.randint(1, 30), minutes=k)
            mocks.append({"record_type": "mock_exam", "started_at": start.isoformat(),
                          "submitted_at": (start + timedelta(minutes=80)).isoformat(),
                          "items": [{"kind": "pbq", "id": pid, "points": rng.randint(0, 10), "max": 10,
                                     "confidence": rng.choice(["sure", "unsure"])}
                                    for pid in rng.sample(["RP0", "RP1", "RP2", "RP4"], 2)]})
        # CDX1-08: a PBQ shown only in a sitting during which it was revised (version shown = superseded)
        catalog.append(_pbq("RP5"))
        subitems["RP5"] = SUB_MAP["PB-X"]
        start = NOW - timedelta(days=3)
        revisions["RP5"] = [{"revised_at": start + timedelta(minutes=30), "invalidates_prior_evidence": True,
                             "invalidated_fingerprints": [], "reason": "x"}]
        mocks.append({"record_type": "mock_exam", "started_at": start.isoformat(),
                      "submitted_at": (start + timedelta(minutes=80)).isoformat(),
                      "items": [{"kind": "pbq", "id": "RP5", "points": 9, "max": 10, "confidence": "sure"}]})
        self.mocks = mocks
        return bank, revisions, hist, catalog, subitems, precs, ledger

    def test_every_consumer_agrees_with_the_shared_verdict(self):
        for seed in self.SEEDS:
            with self.subTest(seed=seed):
                self.check(*self.world(seed))

    def check(self, bank, revisions, raw_hist, catalog, subitems, raw_precs, ledger):
        hist, precs = evidence.unique_attempts(raw_hist), evidence.unique_attempts(raw_precs, "pbq")
        hist = [a for a in hist if a["question_id"] in {q.question_id for q in bank}]  # unknown IDs: never evidence
        by_q = {q.question_id: q for q in bank}
        by_p = {p["pbq_id"]: p for p in catalog}
        extra = evidence.exposure_times((), (), (), ledger, NOW)
        seen = evidence.all_exposures(hist, precs, (), (), extra, NOW)
        verdict = lambda item, a, **kw: evidence.attempt_verdict(item, a, revisions=revisions, policy=POLICY,  # noqa
                                                                  now=NOW, **kw)
        state = master(bank, raw_hist, raw_precs, pbqs=catalog, subitems=subitems, revisions=revisions, exposures=extra)

        # 1. MCQ mastery dimensions
        got = Counter((e["question_id"], e["time"]) for row in state.values() for d in mastery.CORE
                      for e in row[d]["evidence"] if e.get("source") != "pbq")
        want = Counter((a["question_id"], evidence.utc_time(a["timestamp"]).isoformat()) for a in hist
                       if verdict(by_q[a["question_id"]], a, exposures=seen).eligible)
        self.assertEqual(got, want, "MCQ mastery")

        # 2. PBQ core subitem evidence: first attempt per PBQ, per (concept, level) row
        first = {}
        for r in sorted(precs, key=lambda r: r["timestamp"]):
            if verdict(by_p[r["pbq_id"]], r, kind="pbq", use="status").eligible:
                first.setdefault(r["pbq_id"], r)
        want = Counter()
        for pid, r in first.items():
            for cid, levels in mastery.pbq_subitem_results(r, subitems, by_p[pid], POLICY).items():
                for dim, oks in levels.items():
                    if oks and verdict(by_p[pid], r, kind="pbq", exposures=seen,
                                       positive=all(oks) and r["confidence"] == "sure").eligible:
                        want[(cid, dim, pid)] += 1
        got = Counter((cid, d, e["question_id"]) for cid, row in state.items() for d in mastery.CORE
                      for e in row[d]["evidence"] if e.get("source") == "pbq")
        self.assertEqual(got, want, "PBQ core evidence")

        # 3. PBQ dimension: every status-eligible attempt is listed; unblocked iff the verdict allows it
        want = Counter()
        for r in precs:
            if not verdict(by_p[r["pbq_id"]], r, kind="pbq", use="status").eligible:
                continue
            for cid, levels in mastery.pbq_subitem_results(r, subitems, by_p[r["pbq_id"]], POLICY).items():
                frac = sum(sum(v) for v in levels.values()) / sum(len(v) for v in levels.values())
                v = verdict(by_p[r["pbq_id"]], r, kind="pbq", exposures=seen,
                            positive=frac >= POLICY["pbq_emerging_fraction"])
                want[(cid, r["pbq_id"], r["timestamp"], v.eligible)] += 1
        got = Counter((cid, e["question_id"], evidence.utc_time(e["time"]).isoformat(), "blocked" not in e)
                      for cid, row in state.items() for e in row["pbq"]["evidence"])
        want = Counter({(c, p, evidence.utc_time(t).isoformat(), ok): n for (c, p, t, ok), n in want.items()})
        self.assertEqual(got, want, "PBQ dimension")

        # 4. readiness MCQ first attempts (unseen) and stale first attempts
        window = NOW - timedelta(days=readiness.THRESHOLDS["evidence_window_days"])
        mcq = readiness.mcq_evidence(bank, raw_hist, NOW, {}, exposures=extra, window_start=window, revisions=revisions)
        vs = [verdict(by_q[a["question_id"]], a, use="first_attempt", exposures=seen, window_start=window)
              for a in hist]
        self.assertEqual(mcq.get("unseen", {}).get("total", 0), sum(v.eligible for v in vs), "readiness unseen")
        self.assertEqual(mcq.get("stale_first_attempts", {}).get("total", 0),
                         sum(v.blocker == "stale" for v in vs), "readiness stale")

        # 5. readiness PBQ first attempts
        out = readiness.pbq_evidence(raw_precs, NOW, exposures=extra, catalog=by_p, revisions=revisions)
        want = {}
        for r in sorted(precs, key=lambda r: r["timestamp"]):
            if r["pbq_id"] not in want:
                want[r["pbq_id"]] = verdict(by_p[r["pbq_id"]], r, kind="pbq", use="first_attempt",
                                            exposures=seen).eligible
        self.assertEqual(set(out["by_pbq"]), {p for p, ok in want.items() if ok}, "readiness PBQ")

        # 6. acronym readiness: answered questions are exactly those with an eligible attempt
        entry = {"entry_id": "E", "term": "E", "competency": "apply", "applied_assessments": list(by_q),
                 "recall_assessments": [], "pbqs": []}
        acr = readiness.acronym_evidence([entry], bank, raw_hist, (), NOW, {}, exposures=extra, window_start=window,
                                         revisions=revisions)["E"]
        want = {a["question_id"] for a in hist
                if verdict(by_q[a["question_id"]], a, exposures=seen, window_start=window).eligible}
        self.assertEqual(acr["questions_answered"], len(want), "acronym")

        # 7. readiness supporting attempts (independent_concepts gate)
        got = readiness.validated_attempts(bank, raw_hist, revisions, exposures=seen, now=NOW)
        self.assertEqual(len(got), sum(verdict(by_q[a["question_id"]], a, exposures=seen).eligible for a in hist))

        # 4b. readiness retention seeding (CDX1-06): a fresh first attempt is "retained" only when the concept had an
        # EVIDENCE-eligible sure-correct answer >= 7 days earlier
        strong = [(by_q[a["question_id"]].concept_id, evidence.utc_time(a["timestamp"])) for a in hist
                  if a["correct"] is True and a["confidence"] == "sure"
                  and verdict(by_q[a["question_id"]], a, exposures=seen, window_start=window).eligible]  # CDX2-01
        want = sum(1 for a, v in zip(hist, [verdict(by_q[a["question_id"]], a, use="first_attempt", exposures=seen,
                                                    window_start=window) for a in hist])
                   if v.eligible and any(c == by_q[a["question_id"]].concept_id
                                         and evidence.utc_time(a["timestamp"]) - t >= readiness.RETENTION_GAP
                                         for c, t in strong))
        self.assertEqual(mcq.get("retained", {}).get("total", 0), want, "readiness retention seeding")

        # 5b. mock-served PBQs (CDX1-08): first attempts judged at the sitting start for version AND exposure
        out = readiness.pbq_evidence(raw_precs, NOW, mock_history=self.mocks, exposures=extra, catalog=by_p,
                                     revisions=revisions)
        conv = readiness.pbq_mock_attempts(self.mocks, NOW)
        mseen = evidence.all_exposures((), precs, self.mocks, (), extra, NOW)
        want = {}
        for r in sorted(precs + conv, key=lambda r: (evidence.utc_time(r.get("shown_at") or r["timestamp"]),
                                                     r.get("mode") != "mock")):
            if r["pbq_id"] not in want:
                want[r["pbq_id"]] = verdict(by_p[r["pbq_id"]], r, kind="pbq", use="first_attempt",
                                            exposures=mseen).eligible
        self.assertEqual(set(out["by_pbq"]), {p for p, ok in want.items() if ok}, "readiness PBQ with mocks")

        # 7b. v2 preview (CDX1-07, CDX2-02): its attempts are exactly the evidence-eligible ones (the engine's rule)
        from security_plus_engine import mastery_v2
        v2 = mastery_v2.concept_states(bank, raw_hist, NOW, compatibility={}, exposures=extra, revisions=revisions)
        want = Counter(by_q[a["question_id"]].concept_id for a in hist
                       if verdict(by_q[a["question_id"]], a, exposures=seen).eligible)
        self.assertEqual({c: r["attempts"] for c, r in v2.items()}, dict(want), "v2 preview")

        # 7c. study planner (CDX2-03): mastery receives every past attempt, provisional included (exposure);
        # eligibility is left to the shared verdict
        from unittest.mock import patch as _patch
        from security_plus_engine import study_plan
        with _patch.object(mastery, "concept_mastery", wraps=mastery.concept_mastery) as spy:
            study_plan.build_plan(bank, raw_hist, now=NOW)
        passed = spy.call_args[0][1]
        self.assertEqual(len(passed), sum(evidence.utc_time(a["timestamp"]) <= NOW for a in raw_hist), "planner")

        # 7d. evidence displays (CDX3): learning_state, coverage, answer-feedback caption and progress/dashboard all
        # judge "supported" from ONE context (study, PBQ, mock, ledger) and agree; and support never rests on an
        # answer the shared verdict rejects
        from security_plus_engine import coverage, learning, progress, web_service
        ctx = evidence.build_context(bank, raw_hist, raw_precs, self.mocks, ledger, now=NOW, revisions=revisions,
                                     policy=POLICY, pbqs=catalog)
        cids = sorted({q.concept_id for q in bank})
        ls = learning.learning_state(raw_hist, set(cids), NOW, {}, context=ctx)
        sup = {c for c in cids if ls.get(c, {}).get("status") == "supported"}
        m = {"items": [{"item_id": f"T-{c}", "objective_id": "1.1", "text": c, "mapping_basis": "manual",
                        "concept_ids": [c]} for c in cids]}
        idx = ({c: "1.1" for c in cids}, {"1.1": "independent_agent_reviewed"},
               {c: ["independent_agent_reviewed"] for c in cids}, {})
        with patch.object(coverage, "_teaching_index", return_value=idx):
            rows = coverage.item_status(m, bank, raw_hist, NOW, context=ctx)
        self.assertEqual({r["text"] for r in rows if r["evidence_supported"]}, sup, "coverage")
        with patch.object(web_service.engine, "QUESTIONS", bank):
            fb = {c for c in cids if (web_service.concept_evidence(c, raw_hist, NOW, context=ctx) or {})
                  .get("status") == "supported"}
        self.assertEqual(fb, sup, "feedback caption")
        bp = {f"9.{i}": {"domain": "9.0", "title": c, "concepts": {c: {}}} for i, c in enumerate(cids, 1)}
        rep = progress.build_report(bank, raw_hist, bp, NOW, compatibility={}, context=ctx)
        self.assertEqual({o["title"] for o in rep["objectives"] if o["supported_concepts"]}, sup, "progress")
        for c in sup:
            strong = sorted((evidence.utc_time(a["timestamp"]), a["question_id"]) for a in hist
                            if by_q[a["question_id"]].concept_id == c and a["correct"] is True
                            and a["confidence"] == "sure" and ctx.ok(a)
                            and NOW - evidence.utc_time(a["timestamp"]) <= timedelta(days=30))
            self.assertTrue(len({q for _, q in strong}) >= 2 and strong[-1][0] - strong[0][0] >= timedelta(days=1),
                            (c, strong))

        # 7e. independence units (CYC7-06): with every concept's items in ONE scenario family, no MCQ dimension and no
        # concept support can be demonstrated anywhere (one unit per concept), whatever the history
        fam = {q.question_id: f"FAM-{q.concept_id}" for q in bank}
        fstate = master(bank, raw_hist, [], pbqs=catalog, subitems=subitems, revisions=revisions, exposures=extra,
                        families=fam)
        self.assertFalse([(c, d) for c, row in fstate.items() for d in mastery.CORE
                          if row[d]["level"] in {"demonstrated", "at_risk"} and row[d].get("basis") != "implied"],
                         "families: one unit per concept")
        fctx = evidence.build_context(bank, raw_hist, raw_precs, self.mocks, ledger, now=NOW, revisions=revisions,
                                      policy=POLICY, pbqs=catalog, families=fam)
        self.assertFalse({c for c, row in learning.learning_state(raw_hist, set(cids), NOW, {}, context=fctx).items()
                          if row["status"] == "supported"}, "families: no concept support")

        # 8. mock qualification: an item blocker rejects the mock exactly when the verdict blocks an item
        start = NOW - timedelta(days=5)
        mock = {"record_type": "mock_exam", "started_at": start.isoformat(),
                "submitted_at": (start + timedelta(minutes=30)).isoformat(),
                "overall": {"percent": 100.0, "items": len(bank) + 1}, "unseen": {"percent": None},
                "items": [{"kind": "mcq", "id": q.question_id, "points": 1, "max": 1, "correct": True,
                           # cycle 7: the recorded choice (every 5th one contradicts the key: inconsistent)
                           "chosen": q.correct_answer if k % 5 else q.correct_answer % 4 + 1,
                           # CDX5-01: some items carry the fingerprint of the version shown, some none (old states)
                           **({"content_fingerprint": evidence.content_fingerprint(q)} if k % 2 else {})}
                          for k, q in enumerate(bank)] + [{"kind": "pbq", "id": "RP3", "points": 1, "max": 1}]}
        res = readiness.mock_evidence([mock], NOW, questions=bank, pbq_catalog=by_p, revisions=revisions,
                                      min_items=1)["results"][0]
        want = Counter(v.blocker for v in
                       [verdict(by_q[it["id"]] if it["kind"] == "mcq" else by_p[it["id"]],
                                {"timestamp": mock["started_at"], "content_fingerprint": it.get("content_fingerprint"),
                                 "provisional": False,
                                 **({"correct": it["correct"], "answer": it["chosen"]} if it["kind"] == "mcq" else {})},
                                kind=it["kind"], use="status")
                        for it in mock["items"]] if v.blocker)
        self.assertEqual(Counter(res["ineligible_items"]), want, "mock items")
        self.assertEqual({r for r in res["rejected"] if r.startswith("item_")}, {f"item_{b}" for b in want})


if __name__ == "__main__":
    unittest.main()
