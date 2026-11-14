"""Refactor stage V1 (design.md §3.2; MODES13-01): every content tool records a content-version row.

Content only, temp files only: no test here writes the live bank, the live PBQs or the live revision ledger, and no
learner data is read."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import ast
import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from security_plus_engine import content_versions as cv, evidence  # noqa: E402
from security_plus_engine import pbq as pbq_engine  # noqa: E402
import apply_revisions as ar  # noqa: E402

T = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
Q = {"question_id": "Q9", "concept_id": "1.1-C01", "purpose": "assessment", "correct_answer": 2, "domain": "1.0",
     "objective_id": "1.1", "prompt": "Which control?", "options": ["a", "b", "c", "d"], "explanation": "Because.",
     "option_explanations": ["w", "Correct.", "x", "y"]}


def live_hashes():
    import hashlib
    files = [cv.LIVE_LEDGER, *sorted((cv.DATA_ROOT / "questions").glob("*.json")),
             *sorted((cv.DATA_ROOT / "pbqs").glob("*.json"))]
    return {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


class ChangeRowTests(unittest.TestCase):
    def test_display_only_change_never_invalidates_evidence(self):
        row = cv.change_row("mcq", Q, dict(Q, explanation="Better."), tool="t", reason="r", invalidates=True, at=T)
        self.assertIs(row["invalidates_prior_evidence"], False)
        self.assertEqual(row["invalidated_fingerprints"], [])
        self.assertEqual(row["previous_fingerprint"], row["fingerprint_after"])
        self.assertNotEqual(row["previous_display_fingerprint"], row["display_fingerprint_after"])
        self.assertEqual(evidence.validate_content_revisions({"revisions": [row]}), [])

    def test_graded_change_invalidates_by_default_and_records_the_old_key(self):
        after = dict(Q, options=["a", "b", "c (reworded)", "d"])
        row = cv.change_row("mcq", Q, after, tool="t", reason="r", at=T)
        self.assertIs(row["invalidates_prior_evidence"], True)
        self.assertEqual(row["invalidated_fingerprints"], [evidence.content_fingerprint(Q)])
        self.assertEqual((row["previous_key_index"], row["key_index_after"], row["key_preserved"]), (2, 2, True))
        self.assertIs(cv.change_row("mcq", Q, after, tool="t", reason="r", invalidates=False,
                                    at=T)["invalidates_prior_evidence"], False)

    def test_no_change_identity_change_and_missing_reason(self):
        self.assertIsNone(cv.change_row("mcq", Q, copy.deepcopy(Q), tool="t", reason="r", at=T))
        for kwargs in ({"tool": "t", "reason": " "}, {"tool": "", "reason": "r"}):
            with self.assertRaises(ValueError):
                cv.change_row("mcq", Q, dict(Q, prompt="x"), at=T, **kwargs)
        with self.assertRaises(ValueError):
            cv.change_row("mcq", Q, dict(Q, question_id="Q10"), tool="t", reason="r", at=T)
        with self.assertRaises(ValueError):
            cv.change_row("mcq", Q, dict(Q, prompt="x"), tool="t", reason="r", at=datetime(2026, 1, 1))

    def test_ledger_paths_never_mix_live_and_temp(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "bank.json"
            with self.assertRaises(ValueError):
                cv.ledger_for([tmp])  # temp content needs an explicit ledger
            with self.assertRaises(ValueError):
                cv.ledger_for([tmp], cv.LIVE_LEDGER)  # ...and never the live one
            self.assertEqual(cv.ledger_for([tmp], Path(d) / "rev.json"), Path(d) / "rev.json")
            live = cv.DATA_ROOT / "questions" / "x.json"
            self.assertEqual(cv.ledger_for([live]), cv.LIVE_LEDGER)
            with self.assertRaises(ValueError):
                cv.ledger_for([live], Path(d) / "rev.json")
            with self.assertRaises(ValueError):
                cv.ledger_for([live, tmp], Path(d) / "rev.json")


class LoadedViewTests(unittest.TestCase):
    def test_fingerprints_of_every_bank_record_equal_the_loaded_bank(self):
        """The writer reads JSON records; the engine and the baseline fingerprint loaded Question objects. They must
        agree for EVERY live record, or a recorded row would never match the bank (first live apply, 2026-11-12)."""
        from security_plus_engine.main import QUESTIONS
        loaded = {q.question_id: q for q in QUESTIONS}
        bad = []
        for f in sorted((cv.DATA_ROOT / "questions").glob("domain_*.json")):
            for rec in json.loads(f.read_text(encoding="utf-8")):
                q, v = loaded[rec["question_id"]], cv.loaded_view(rec)
                if (evidence.content_fingerprint(v), evidence.display_fingerprint(v)) != \
                        (evidence.content_fingerprint(q), evidence.display_fingerprint(q)):
                    bad.append(rec["question_id"])
        self.assertEqual(bad, [])
        self.assertEqual(len(loaded), sum(len(json.loads(f.read_text(encoding="utf-8")))
                                          for f in (cv.DATA_ROOT / "questions").glob("domain_*.json")))


class ApplyRevisionsRecordsTests(unittest.TestCase):
    """VER-01 for tools/apply_revisions.py: one row per applied item, written with the content."""

    def setUp(self):
        self.before_live = live_hashes()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.bank, self.batch, self.review, self.ledger = d / "bank.json", d / "batch.json", d / "r.json", d / "rev.json"
        self.bank.write_text(json.dumps([Q], indent=1))
        old_root = ar.ALLOWED_ROOT
        ar.ALLOWED_ROOT = d.resolve()
        self.addCleanup(setattr, ar, "ALLOWED_ROOT", old_root)
        self.addCleanup(lambda: self.assertEqual(live_hashes(), self.before_live))

    def stage(self, after, **extra):
        self.batch.write_text(json.dumps({"revisions": [{"question_id": "Q9", "file": str(self.bank), "before": Q,
                                                         "after": after, "reason": "fix", **extra}]}))
        self.review.write_text(json.dumps({"items": [{"question_id": "Q9", "verdict": "approve"}]}))

    def test_an_explanation_fix_records_a_display_edge_that_satisfies_integrity(self):
        after = dict(Q, explanation="Because (corrected).")
        self.stage(after)
        base = evidence.content_baseline([cv.loaded_view(Q)], [])  # the engine fingerprints LOADED questions
        ar.apply(self.batch, self.review, revisions_path=self.ledger)
        rows = json.loads(self.ledger.read_text())["revisions"]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["tool"], rows[0]["invalidates_prior_evidence"]), ("apply_revisions", False))
        live = [cv.loaded_view(r) for r in json.loads(self.bank.read_text())]
        revisions = evidence.load_content_revisions(self.ledger)
        self.assertEqual(evidence.revision_integrity(base, live, [], revisions), [])
        self.assertNotEqual(evidence.revision_integrity(base, live, [], {}), [])  # without the row: detected
        # an answer on the old display version keeps full credit (graded version unchanged)
        fp = evidence.content_fingerprint(Q)
        self.assertEqual(evidence.version_class(revisions, "Q9", fp, {evidence.content_fingerprint(live[0])}),
                         "current")

    def test_a_graded_fix_supersedes_old_answers(self):
        after = dict(Q, options=["a", "b", "c (offensive scan)", "d"])
        self.stage(after)
        ar.apply(self.batch, self.review, revisions_path=self.ledger)
        revisions = evidence.load_content_revisions(self.ledger)
        old, new = evidence.content_fingerprint(Q), evidence.content_fingerprint(after)
        self.assertEqual(evidence.version_class(revisions, "Q9", old, {new}), "superseded")
        self.assertEqual(evidence.version_key(revisions, "Q9", old), 2)  # OQ-1: checked against its own key

    def test_a_reviewed_non_invalidating_decision_is_carried(self):
        after = dict(Q, prompt="Which control applies?")
        self.stage(after, invalidates_prior_evidence=False)
        ar.apply(self.batch, self.review, revisions_path=self.ledger)
        row = json.loads(self.ledger.read_text())["revisions"][0]
        self.assertIs(row["invalidates_prior_evidence"], False)
        revisions = evidence.load_content_revisions(self.ledger)
        self.assertEqual(evidence.version_class(revisions, "Q9", evidence.content_fingerprint(Q),
                                                {evidence.content_fingerprint(after)}), "gradable")

    def test_temp_bank_without_explicit_ledger_writes_nothing(self):
        self.stage(dict(Q, explanation="x"))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review)
        self.assertEqual(json.loads(self.bank.read_text()), [Q])
        self.assertFalse(self.ledger.exists())

    def test_dry_run_and_rejected_items_record_nothing(self):
        self.stage(dict(Q, explanation="x"))
        ar.apply(self.batch, self.review, dry_run=True, revisions_path=self.ledger)
        self.assertFalse(self.ledger.exists())
        self.review.write_text(json.dumps({"items": [{"question_id": "Q9", "verdict": "reject"}]}))
        ar.apply(self.batch, self.review, revisions_path=self.ledger)
        self.assertFalse(self.ledger.exists())

    def test_the_bank_file_keeps_its_exact_format(self):
        """2026-11-12: the indent detector compared line counts (equal for every indent) and rewrote 2-space files with
        indent 1; only the revised record may change."""
        other = dict(Q, question_id="Q10", prompt="Another — question")
        for indent, ascii_ in ((2, False), (1, True), (4, False)):
            with self.subTest(indent=indent, ascii_=ascii_):
                self.bank.write_text(json.dumps([Q, other], indent=indent, ensure_ascii=ascii_) + "\n")
                self.ledger.unlink(missing_ok=True)
                self.stage(dict(Q, explanation="Because (corrected)."))
                ar.apply(self.batch, self.review, revisions_path=self.ledger)
                expected = json.dumps([dict(Q, explanation="Because (corrected)."), other], indent=indent,
                                      ensure_ascii=ascii_) + "\n"
                self.assertEqual(self.bank.read_text(), expected)

    def test_a_reason_is_required(self):
        self.batch.write_text(json.dumps({"revisions": [{"question_id": "Q9", "file": str(self.bank), "before": Q,
                                                         "after": dict(Q, explanation="x")}]}))
        self.review.write_text(json.dumps({"items": [{"question_id": "Q9", "verdict": "approve"}]}))
        with self.assertRaises(ValueError):
            ar.apply(self.batch, self.review, revisions_path=self.ledger)
        self.assertEqual(json.loads(self.bank.read_text()), [Q])


class CommitOrderAndRollbackTests(unittest.TestCase):
    """Advisory ADV-01/ADV-05: the ledger is written FIRST; a failed content write restores every file, so no orphan
    invalidating row survives; an orphan row (hard crash) is reported by revision_integrity."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.bank, self.batch, self.review, self.ledger = d / "bank.json", d / "batch.json", d / "r.json", d / "rev.json"
        self.bank.write_text(json.dumps([Q], indent=1))
        self.ledger.write_text(json.dumps({"revisions": []}))
        old_root = ar.ALLOWED_ROOT
        ar.ALLOWED_ROOT = d.resolve()
        self.addCleanup(setattr, ar, "ALLOWED_ROOT", old_root)
        after = dict(Q, prompt="Which control applies here?")  # graded: an invalidating row
        self.batch.write_text(json.dumps({"revisions": [{"question_id": "Q9", "file": str(self.bank), "before": Q,
                                                         "after": after, "reason": "fix"}]}))
        self.review.write_text(json.dumps({"items": [{"question_id": "Q9", "verdict": "approve"}]}))

    def spy(self, fail_on=None):
        from unittest import mock
        order, real = [], cv.atomic_write

        def fake(path, text):
            order.append(Path(path).name)
            if fail_on and Path(path).name == fail_on and order.count(fail_on) == 1:
                raise OSError("simulated failure")
            return real(path, text)
        return order, mock.patch.object(cv, "atomic_write", side_effect=fake)

    def test_ledger_is_written_before_the_bank(self):
        order, patch = self.spy()
        with patch:
            ar.apply(self.batch, self.review, revisions_path=self.ledger)
        self.assertEqual(order, ["rev.json", "bank.json"])

    def test_a_failed_bank_write_restores_the_ledger(self):
        ledger_before, bank_before = self.ledger.read_bytes(), self.bank.read_bytes()
        order, patch = self.spy(fail_on="bank.json")
        with patch, self.assertRaises(OSError):
            ar.apply(self.batch, self.review, revisions_path=self.ledger)
        self.assertEqual((self.ledger.read_bytes(), self.bank.read_bytes()), (ledger_before, bank_before))
        revisions = evidence.load_content_revisions(self.ledger)
        fp = evidence.content_fingerprint(Q)
        self.assertEqual(evidence.version_class(revisions, "Q9", fp, {fp}), "current")

    def test_an_orphan_row_is_reported_by_the_integrity_check(self):
        after = dict(Q, prompt="Which control applies here?")
        row = cv.change_row("mcq", Q, after, tool="t", reason="r", at=T)
        revisions = {"Q9": [dict(row, revised_at=T)]}
        base = evidence.content_baseline([cv.loaded_view(Q)], [])
        problems = evidence.revision_integrity(base, [cv.loaded_view(Q)], [], revisions)  # the bank never changed
        self.assertTrue(any("Q9" in p and "latest revision row" in p for p in problems), problems)
        self.assertEqual(evidence.revision_integrity(base, [cv.loaded_view(after)], [], revisions), [])


class CommitRecoveryTests(unittest.TestCase):
    """Advisory ADV2-01/ADV2-03: multi-file recovery restores EVERY attempted file, keeps going when one restore fails,
    and covers a replace that completed before an interrupt."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.files = {n: d / n for n in ("ledger.json", "bank1.json", "bank2.json")}
        for n, f in self.files.items():
            f.write_text(f"old {n}")
        self.originals = {n: f.read_bytes() for n, f in self.files.items()}

    def run_commit(self, fail):
        """fail(name, text, real) may raise; returns the call order."""
        from unittest import mock
        order, real = [], cv.atomic_write

        def fake(path, text):
            order.append((Path(path).name, text.startswith("old")))
            return fail(Path(path).name, text, real, path)
        with mock.patch.object(cv, "atomic_write", side_effect=fake):
            try:
                cv.commit(self.files["ledger.json"], "new ledger",
                          {self.files["bank1.json"]: "new bank1", self.files["bank2.json"]: "new bank2"})
            except BaseException as exc:  # noqa: BLE001
                return order, exc
        return order, None

    def restored(self):
        return {n: f.read_bytes() for n, f in self.files.items()} == self.originals

    def test_every_written_file_is_restored_when_the_last_write_fails(self):
        def fail(name, text, real, path):
            if name == "bank2.json" and not text.startswith("old"):
                raise OSError("bank2 write failed")
            return real(path, text)
        order, exc = self.run_commit(fail)
        self.assertIsInstance(exc, OSError)
        self.assertTrue(self.restored())
        self.assertEqual(order[-1], ("ledger.json", True))  # the ledger is restored last

    def test_a_failed_restore_does_not_stop_the_others(self):
        def fail(name, text, real, path):
            if name == "bank2.json" and not text.startswith("old"):
                raise OSError("bank2 write failed")
            if name == "bank1.json" and text.startswith("old"):
                raise OSError("bank1 rollback failed")
            return real(path, text)
        order, exc = self.run_commit(fail)
        self.assertIsInstance(exc, cv.IncompleteRecovery)
        self.assertIn("bank1.json", str(exc))
        self.assertEqual(self.files["ledger.json"].read_bytes(), self.originals["ledger.json"])
        self.assertEqual(self.files["bank2.json"].read_bytes(), self.originals["bank2.json"])

    def test_an_interrupt_after_a_completed_replace_is_restored(self):
        def fail(name, text, real, path):
            real(path, text)
            if name == "ledger.json" and not text.startswith("old"):
                raise KeyboardInterrupt("after ledger replace")
        order, exc = self.run_commit(fail)
        self.assertIsInstance(exc, KeyboardInterrupt)
        self.assertTrue(self.restored())


class OrphanCheckOrderingTests(unittest.TestCase):
    """Advisory ADV2-02: rows with equal timestamps are ordered by ledger position."""

    def test_same_instant_revert_and_unapplied_transition(self):
        a = dict(Q)
        b, c = dict(Q, prompt="B?"), dict(Q, prompt="C?")
        base = evidence.content_baseline([cv.loaded_view(a)], [])
        for target, live, expect_problem in ((a, a, False), (c, b, True)):
            r1 = cv.change_row("mcq", a, b, tool="t", reason="1", at=T)
            r2 = cv.change_row("mcq", b, target, tool="t", reason="2", at=T)  # the SAME instant
            revs = {"Q9": [dict(r, revised_at=evidence.utc_time(r["revised_at"])) for r in (r1, r2)]}
            problems = evidence.revision_integrity(base, [cv.loaded_view(live)], [], revs)
            self.assertEqual(any("latest revision row" in p for p in problems), expect_problem, problems)

    def test_rows_keep_microseconds(self):
        row = cv.change_row("mcq", Q, dict(Q, prompt="x"), tool="t", reason="r",
                            at=T + timedelta(microseconds=123456))
        self.assertTrue(row["revised_at"].endswith(".123456+00:00"))


class ReplacePbqRecordsTests(unittest.TestCase):
    """VER-01 for tools/replace_pbq.py (MODES13-01: it wrote no version row, so an old attempt kept current credit)."""

    def test_replacement_records_an_invalidating_edge(self):
        import replace_pbq
        import new_pbqs
        before_live = live_hashes()
        allp = pbq_engine.load_pbqs()
        sub_all = json.loads(new_pbqs.SUBSKILLS.read_text(encoding="utf-8"))["tasks"]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir = d / "pbqs"; pdir.mkdir()
            live = [p for p in allp if p["pbq_id"] in ("PBQ-0006", "PBQ-0007")]
            (pdir / "x.json").write_text(json.dumps(live, indent=1))
            subs = d / "sub.json"; subs.write_text(json.dumps({"schema_version": 1, "tasks": dict(sub_all)}))
            old = next(p for p in allp if p["pbq_id"] == "PBQ-0007")
            rev = copy.deepcopy(old)
            rev["debrief"] = "REVISED " + rev["debrief"]
            rev["competency"] = "vulnerability_management"  # as tests/test_new_pbqs.ReplaceTests (gate vocabulary)
            (d / "rev.json").write_text(json.dumps({"pbq": rev, "subskills": sub_all["PBQ-0007"],
                                                    "reason": "debrief correction"}))
            (d / "r.json").write_text(json.dumps({"items": [{"pbq_id": "PBQ-0007", "verdict": "approve"}]}))
            with self.assertRaises(ValueError):  # temp PBQ dir: an explicit ledger is required
                replace_pbq.replace(d / "rev.json", d / "r.json", pdir, subs, d / "m.json")
            self.assertEqual(json.loads((pdir / "x.json").read_text()), live)
            ledger = d / "rev-ledger.json"
            replace_pbq.replace(d / "rev.json", d / "r.json", pdir, subs, d / "m.json", revisions_path=ledger)
            rows = json.loads(ledger.read_text())["revisions"]
            self.assertEqual([(r["question_id"], r["tool"], r["invalidates_prior_evidence"]) for r in rows],
                             [("PBQ-0007", "replace_pbq", True)])
            revisions = evidence.load_content_revisions(ledger)
            new = next(p for p in json.loads((pdir / "x.json").read_text()) if p["pbq_id"] == "PBQ-0007")
            self.assertEqual(evidence.version_class(revisions, "PBQ-0007", evidence.pbq_fingerprint(old),
                                                    evidence.pbq_fingerprints(new)), "superseded")
            base = evidence.content_baseline([], live)
            self.assertEqual(evidence.revision_integrity(base, [], [new], revisions), [])
        self.assertEqual(live_hashes(), before_live)

    def test_replacement_writes_the_ledger_first_and_restores_everything_on_failure(self):
        """Advisory ADV2-03: PBQ ordering and recovery (the surviving 'content first' mutant)."""
        import replace_pbq
        import new_pbqs
        from unittest import mock
        allp = pbq_engine.load_pbqs()
        sub_all = json.loads(new_pbqs.SUBSKILLS.read_text(encoding="utf-8"))["tasks"]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir = d / "pbqs"; pdir.mkdir()
            live = [p for p in allp if p["pbq_id"] in ("PBQ-0006", "PBQ-0007")]
            (pdir / "x.json").write_text(json.dumps(live, indent=1))
            subs = d / "sub.json"; subs.write_text(json.dumps({"schema_version": 1, "tasks": dict(sub_all)}))
            rev = copy.deepcopy(next(p for p in allp if p["pbq_id"] == "PBQ-0007"))
            rev["debrief"] = "REVISED " + rev["debrief"]
            rev["competency"] = "vulnerability_management"
            (d / "rev.json").write_text(json.dumps({"pbq": rev, "subskills": sub_all["PBQ-0007"], "reason": "r"}))
            (d / "r.json").write_text(json.dumps({"items": [{"pbq_id": "PBQ-0007", "verdict": "approve"}]}))
            ledger, manifest = d / "ledger.json", d / "m.json"
            before = {f: (f.read_bytes() if f.exists() else None) for f in (pdir / "x.json", subs, ledger, manifest)}
            order, real = [], cv.atomic_write

            def fake(path, text):
                order.append(Path(path).name)
                if Path(path).name == "m.json":
                    raise OSError("manifest write failed")
                return real(path, text)
            with mock.patch.object(cv, "atomic_write", side_effect=fake), self.assertRaises(OSError):
                replace_pbq.replace(d / "rev.json", d / "r.json", pdir, subs, manifest, revisions_path=ledger)
            self.assertEqual(order[:4], ["ledger.json", "x.json", "sub.json", "m.json"])
            self.assertEqual({f: (f.read_bytes() if f.exists() else None) for f in before}, before)

    def test_every_old_fingerprint_form_is_superseded_and_non_invalidating_pbq_rows_are_refused(self):
        """Advisory ADV-02/ADV-03."""
        p = next(p for p in pbq_engine.load_pbqs() if p["pbq_id"] == "PBQ-0007")
        a = copy.deepcopy(p)
        a["debrief"] = "REVISED " + a["debrief"]
        row = cv.change_row("pbq", p, a, tool="replace_pbq", reason="debrief correction", at=T)
        revs = {p["pbq_id"]: [dict(row, revised_at=T)]}
        forms = evidence.pbq_fingerprints(p)
        self.assertGreater(len(forms), 1)
        for fp in forms:
            self.assertEqual(evidence.version_class(revs, p["pbq_id"], fp, evidence.pbq_fingerprints(a)),
                             "superseded", fp)
        with self.assertRaises(ValueError):
            cv.change_row("pbq", p, a, tool="replace_pbq", reason="r", invalidates=False, at=T)


# Every tools/*.py that writes ANY file and is not a content tool (reports, simulations, staging docs, backups,
# coverage data). Advisory ADV-04: the earlier content-marker heuristic missed the stale PBQ generators, so now EVERY
# writing tool must be classified, here or in content_versions.CONTENT_TOOLS.
NON_CONTENT_TOOLS = {
    "acronym_coverage", "acceptance_matrix", "content_audit", "attainability_sim", "content_baseline",
    "coverage_matrix", "mcq_quality_audit", "pilot_demo", "round11_b27_measure", "round14_consumer_diff",
    "expert_review_package", "mastery_validity_sim", "adaptive_policy_doc", "simulate_learners",
    "round11_verdict_diff", "content_backlog", "application_gap", "audit_loop", "backup_progress",
    "build_coverage_matrix",  # the official-objective coverage matrix (blueprint data; no answer evidence attaches)
    "d1_comparison", "hard_bank_progress", "round12a_consumer_diff", "scenario_families", "uat_viewports",
    "diff04_selection_pin",  # DIFF-04 (2026-11-12): writes only its own output file and temp copies of the corpus
    "fast_suite",  # 2026-11-13: writes only its verified test baseline (docs/completion/fast-suite) and run logs
}
WRITE_MARKERS = ("write_text", "json.dump(", "_atomic_write(", "atomic_write(", ".unlink(", '"w")', "'w')", '"a")',
                 "write_bytes", "shutil.copy", "os.replace(")


class ContentToolRegistryTests(unittest.TestCase):
    """VER-02: every writing tool is classified; recording tools use the shared writer; retired tools refuse."""

    def test_every_writing_tool_is_classified(self):
        unclassified = sorted(p.stem for p in (ROOT / "tools").glob("*.py")
                              if any(w in p.read_text(encoding="utf-8") for w in WRITE_MARKERS)
                              and p.stem not in cv.CONTENT_TOOLS and p.stem not in NON_CONTENT_TOOLS)
        self.assertEqual(unclassified, [])
        for name in list(cv.CONTENT_TOOLS) + sorted(NON_CONTENT_TOOLS):
            self.assertTrue((ROOT / "tools" / f"{name}.py").exists(), name)
        self.assertEqual(set(cv.CONTENT_TOOLS) & NON_CONTENT_TOOLS, set())

    def test_recording_tools_call_the_shared_writer(self):
        for name, role in cv.CONTENT_TOOLS.items():
            if role == "records":
                self.assertIn("content_versions.commit(", (ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8"),
                              name)

    def test_retired_tools_refuse_before_doing_anything(self):
        """Static check (no tool is executed against the live tree): the guard is the first substantive statement of
        the main block, or (a script without one) of the module; only imports / sys.path set-up may precede it."""
        prep = lambda c: c.startswith(("import ", "from ")) or "sys.path" in c  # noqa: E731
        for name, role in cv.CONTENT_TOOLS.items():
            if role != "retired":
                continue
            tree = ast.parse((ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8"))
            mains = [n for n in tree.body if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test)]
            body = mains[0].body if mains else tree.body
            calls = [ast.unparse(st) for st in body if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant))]
            guard = next(i for i, c in enumerate(calls) if "retired_tool_guard(" in c and not prep(c))
            self.assertTrue(all(prep(c) for c in calls[:guard]), (name, calls[:guard]))

    def test_the_guard_refuses_live_targets_only(self):
        with self.assertRaises(SystemExit):
            cv.retired_tool_guard("x", [cv.DATA_ROOT])
        with self.assertRaises(SystemExit):
            cv.retired_tool_guard("x", [cv.DATA_ROOT / "questions" / "a.json"])
        with tempfile.TemporaryDirectory() as d:
            cv.retired_tool_guard("x", [Path(d) / "questions"])


if __name__ == "__main__":
    unittest.main()
