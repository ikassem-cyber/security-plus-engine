"""FL-14 (owner-approved 2026-11-14): structured lesson completeness.

  DepthTests      every one of the 28 modules teaches at a beginner depth (median concept explanation >= 40 words,
                  <= 20 % of explanations under 40 words; the gap check's measure); the Domain 3 and 5 modules also have
                  >= 3 worked examples and >= 3 exercises and no explanation under 60 words.
  HonestyTests    owner decision P-14: the FL-14 text is labelled AI-written; a deepened module stays "agent_draft" until
                  a recorded independent review dated on or after its FL-14 self-review; never "human_verified".
  RecordTests     every FL-14 module's current bytes equal the sha256_after of its latest row in
                  docs/completion/fl14/applied.json (no unrecorded edits).
  ToolTests       tools/apply_lesson_depth.py on TEMPORARY copies only (never the live tree): what it may and may not
                  change, fail-closed validation, all-or-nothing writes.
Structural guards; they cannot prove accuracy (that is the independent review's job)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import copy
import hashlib
import json
import shutil
import statistics
import os
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from security_plus_engine import curriculum
from security_plus_engine.main import QUESTIONS

ROOT = Path(__file__).resolve().parents[1]
sys_path = str(ROOT / "tools")
if sys_path not in _sys.path:
    _sys.path.insert(0, sys_path)
import apply_lesson_depth as tool  # noqa: E402

FL14 = tool.FL14_OBJECTIVES
RECORD = ROOT / "docs" / "completion" / "fl14" / "applied.json"
STAGED = ROOT / "docs" / "completion" / "fl14" / "staged"


def words(text):
    return len(text.split())


def modules():
    return [curriculum.load_module(e["objective_id"]) for e in curriculum.load_index()["modules"]]


class DepthTests(unittest.TestCase):
    def test_every_module_meets_the_beginner_depth_floor(self):
        for m in modules():
            counts = [words(c["explanation"]) for c in m["concepts"]]
            with self.subTest(objective=m["objective_id"]):
                self.assertGreaterEqual(statistics.median(counts), 40)
                self.assertLessEqual(sum(n < 40 for n in counts) / len(counts), 0.20)

    def test_domain_3_and_5_modules_have_worked_examples_exercises_and_full_explanations(self):
        for oid in FL14:
            m = curriculum.load_module(oid)
            with self.subTest(objective=oid):
                self.assertGreaterEqual(len(m["worked_examples"]), 3)
                self.assertGreaterEqual(len(m["exercises"]), 3)
                short = [c["concept_id"] for c in m["concepts"] if words(c["explanation"]) < 60]
                self.assertEqual(short, [])

    def test_all_28_modules_still_cover_every_official_concept_and_validate(self):
        blueprint = curriculum.load_blueprint()
        self.assertEqual(len(curriculum.load_index()["modules"]), 28)
        for m in modules():
            with self.subTest(objective=m["objective_id"]):
                self.assertEqual(curriculum.validate_module(m, blueprint, QUESTIONS), [])


class HonestyTests(unittest.TestCase):
    def test_fl14_text_is_labelled_and_not_overclaimed(self):
        for oid in FL14:
            m = curriculum.load_module(oid)
            with self.subTest(objective=oid):
                self.assertIn(tool.CAVEAT, m["caveats"])
                self.assertFalse(m["independently_verified"])
                self.assertNotEqual(m["module_status"], "human_verified")
                reviews = m["review"]["reviews"]
                fl14 = [r for r in reviews if r["type"] == "agent_self_review" and "FL-14" in r["reviewer"]]
                self.assertTrue(fl14, "the FL-14 self-review is recorded")
                later_independent = [r for r in reviews if r["type"] == "independent_agent_review"
                                     and "FL-14" in r["outcome"] and r["date"] >= fl14[-1]["date"]]
                if m["module_status"] == "independent_agent_reviewed":
                    self.assertTrue(later_independent, "reviewed status needs an independent review of the FL-14 text")
                else:
                    self.assertEqual(m["module_status"], "agent_draft")

    def test_the_web_lesson_shows_the_status_label(self):
        self.assertEqual(curriculum.STATUS_LABELS["agent_draft"], "draft (agent-written, not independently reviewed)")


class WebExercisesPromptOnlyTests(unittest.TestCase):
    """FL-14 owner decision 2026-11-14: render_exercises is prompt-only (feedback deferred to a scanner-approved
    design). Source guard: it never names answer or explanation fields and creates no inputs, forms or buttons."""

    def test_render_exercises_reads_no_answer_fields_and_creates_no_inputs(self):
        import ast
        tree = ast.parse((ROOT / "src/security_plus_engine/web_app.py").read_text(encoding="utf-8"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "render_exercises")
        strings = {n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        self.assertFalse(strings & {"accepted", "explanation", "explanations"}, strings)
        calls = {n.func.attr for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertFalse(calls & {"radio", "form", "form_submit_button", "button", "selectbox", "text_input",
                                  "multiselect", "checkbox"}, calls)


def _concept(oid, cid):
    return next(c for c in curriculum.load_module(oid)["concepts"] if c["concept_id"] == cid)


def _all_text(oid):
    m = curriculum.load_module(oid)
    parts = [m["overview"]] + m["summary"]
    for c in m["concepts"]:
        parts += [c["explanation"]] + c["examples"] + c["misconceptions"] + c["exam_cues"]
    parts += [p for comp in m["comparisons"] for p in comp["points"]]
    parts += [w["scenario"] + " " + w["analysis"] for w in m["worked_examples"]]
    parts += [i["prompt"] + " " + i["explanation"] for e in m["exercises"] for i in e["items"]]
    return "\n".join(parts)


class AdvFl14CorrectionTests(unittest.TestCase):
    """Regression checks for the independent Codex review advisory-fl14-20261115 (ADVFL14-01..20): each flagged
    claim stays corrected (the inaccurate wording is gone and the corrected concept is present). Wording-level
    guards: they cannot prove accuracy; the independent re-review judges that."""

    def absent(self, oid, *phrases):
        text = _all_text(oid)
        for p in phrases:
            self.assertNotIn(p, text, f"{oid}: flagged wording returned: {p!r}")

    def test_01_cloud_is_a_model_not_only_renting(self):
        c01, c05 = _concept("3.1", "3.1-C01")["explanation"], _concept("3.1", "3.1-C05")["explanation"]
        self.assertIn("private cloud", c01)
        self.assertIn("private cloud", c05)
        self.absent("3.1", "Cloud computing means renting", "opposite end of the scale from cloud")

    def test_02_centralization_failure_is_conditional(self):
        self.assertIn("redundant", _concept("3.1", "3.1-C06")["explanation"])
        self.absent("3.1", "no single failure stops everything", "It is simpler but a single point of failure")

    def test_03_rtos_provides_predictability_not_a_guarantee(self):
        self.absent("3.1", "guarantees that tasks finish", "It guarantees timing", "guarantees strict, predictable timing",
                    "break the timing guarantee")

    def test_04_air_gap_excludes_wireless_and_the_exercise_keys_follow(self):
        self.assertIn("wireless", _concept("3.1", "3.1-C18")["explanation"])
        ex = next(e for e in curriculum.load_module("3.1")["exercises"] if e["id"] == "3.1-EX03")
        self.assertIn("wired or wireless", ex["items"][3]["prompt"])
        self.assertEqual(ex["items"][5]["accepted"], [["3.1-C17"]], "documented key change (key_changes in r3)")
        self.absent("3.1", "no network cable to anything outside its room")

    def test_05_out_of_band_sensors_can_respond_indirectly(self):
        self.assertIn("TCP resets", _concept("3.2", "3.2-C06")["explanation"])
        self.absent("3.2", "only an active, inline device can block an attack", "never disrupts traffic",
                    "The IPS must be inline to block attacks", "they cannot block.", "it cannot block.")

    def test_06_ipsec_tunnel_mode_is_encapsulation(self):
        c26 = _concept("3.2", "3.2-C26")["explanation"]
        self.assertIn("integrity-only ESP", c26)
        self.absent("3.2", "the whole original packet is encrypted and wrapped")

    def test_07_enclaves_isolate_rather_than_compute_on_ciphertext(self):
        self.assertIn("decrypted for processing inside that", _concept("3.3", "3.3-C15")["explanation"])
        self.absent("3.3", "keep data encrypted and isolated even while it is being processed")

    def test_08_tokenization_has_more_than_one_implementation(self):
        self.assertIn("cryptographic", _concept("3.3", "3.3-C22")["explanation"])
        self.absent("3.3", "greatly reduces the number of systems", "swap for a vault-mapped token)")

    def test_09_segmentation_reduces_scope_conditionally(self):
        self.absent("3.3", "only the segment holding regulated data must meet")

    def test_10_pci_dss_is_not_described_as_law(self):
        self.absent("3.3", "a payment standard legally requires", "Legally governed handling")

    def test_11_offsite_location_alone_does_not_stop_ransomware(self):
        self.assertIn("immutable", _concept("3.4", "3.4-C16")["explanation"])
        self.absent("3.4", "ransomware spreading through the local network", "one fire or ransomware attack could destroy")

    def test_12_national_law_applicability_depends_on_scope(self):
        self.absent("5.1", "apply to every organization operating in that country")

    def test_13_location_and_nationality_are_not_the_legal_scope_tests(self):
        self.absent("3.3", "location decides which laws apply")
        self.absent("5.4", "A European customer of a US-based online shop")

    def test_14_rpo_and_synchronous_replication(self):
        self.absent("5.2", "near-zero RPO needs synchronous replication")
        self.absent("3.4", "so no data is lost")

    def test_15_memorandum_titles_do_not_decide_enforceability(self):
        self.absent("5.3", "more specific and binding than a memorandum", "A more formal, committing record")

    def test_16_erasure_after_withdrawn_consent_needs_no_other_ground(self):
        self.assertIn("no other legal ground", _concept("5.4", "5.4-C19")["explanation"])

    def test_17_soc2_type1_and_type2(self):
        c01 = _concept("5.5", "5.5-C01")["explanation"]
        self.assertIn("Type 1", c01)
        self.assertIn("Type 2", c01)

    def test_18_examination_selection(self):
        self.absent("5.5", "the organization does not choose the examiner or the scope")

    def test_19_no_unsupported_majority_claims(self):
        self.absent("3.1", "Most cloud breaches")
        self.absent("5.6", "defeats most of these tricks")

    def test_20_click_rates_alone_do_not_prove_effectiveness(self):
        self.absent("5.6", "These trends show whether the program is effective")

    def test_corrections_are_recorded_and_modules_stay_draft(self):
        rows = json.loads(RECORD.read_text(encoding="utf-8"))["applied"]
        for oid in FL14:
            m = curriculum.load_module(oid)
            with self.subTest(objective=oid):
                self.assertEqual(m["module_status"], "agent_draft")
                self.assertTrue(any("advisory-fl14-20261115" in r["outcome"] for r in m["review"]["reviews"]))
                self.assertTrue(any(r["objective_id"] == oid and r["staged"].endswith("-r3.json") for r in rows))
        staged = json.loads((STAGED / "objective_3_1-r3.json").read_text(encoding="utf-8"))
        self.assertIn("3.1-EX03#5", staged["key_changes"], "the one exercise key change is documented")


class RecordTests(unittest.TestCase):
    def test_every_fl14_module_matches_its_latest_recorded_write(self):
        rows = json.loads(RECORD.read_text(encoding="utf-8"))["applied"]
        for oid in FL14:
            mine = [r for r in rows if r["objective_id"] == oid]
            with self.subTest(objective=oid):
                self.assertTrue(mine)
                current = (ROOT / mine[-1]["file"]).read_text(encoding="utf-8")
                self.assertEqual(hashlib.sha256(current.encode("utf-8")).hexdigest(), mine[-1]["sha256_after"])


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fl14-tool-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cur = self.tmp / "curriculum"
        shutil.copytree(curriculum.CURRICULUM_DIRECTORY, self.cur)
        self.module = curriculum.load_module("3.1", self.cur)
        # a synthetic staging over the (already deepened) copy: new text for every concept, one extra worked example
        # and one extra exercise with a fresh id (re-applying the real staging would duplicate its additions)
        extra = copy.deepcopy(self.module["exercises"][-1])
        extra["id"] = "3.1-EX99"
        self.staged = {"objective_id": "3.1",
                       "explanations": {c["concept_id"]: c["explanation"] + " Test sentence." for c in self.module["concepts"]},
                       "worked_examples_add": [{"scenario": "Test scenario.", "analysis": "Test analysis."}],
                       "exercises_add": [extra], "estimated_minutes": self.module["estimated_minutes"]}

    def write_staged(self, data, name="s.json"):
        p = self.tmp / name
        p.write_text(json.dumps(data), encoding="utf-8")
        return p

    def test_build_changes_only_the_allowed_fields(self):
        before = copy.deepcopy(self.module)
        after = tool.build(self.module, self.staged)
        self.assertEqual(self.module, before, "build never mutates its input")
        for old, new in zip(before["concepts"], after["concepts"]):
            for field in ("concept_id", "name", "definition", "definition_basis", "misconceptions", "exam_cues",
                          "source_refs"):
                self.assertEqual(old[field], new[field], field)
            self.assertEqual(new["examples"][:len(old["examples"])], old["examples"], "examples are only appended")
        for field in ("sections", "check_questions", "sources", "diagrams", "learning_outcomes", "title", "scope"):
            self.assertEqual(before[field], after[field], field)
        self.assertEqual(after["worked_examples"][:len(before["worked_examples"])], before["worked_examples"])
        self.assertEqual(after["exercises"][:len(before["exercises"])], before["exercises"])
        self.assertEqual(after["module_status"], "agent_draft")

    def test_build_refuses_incomplete_or_foreign_staging(self):
        bad = []
        partial = copy.deepcopy(self.staged)
        partial["explanations"].pop(next(iter(partial["explanations"])))
        bad.append(partial)
        bad.append({**self.staged, "objective_id": "1.1"})
        bad.append({**self.staged, "definitions": {}})
        bad.append({**self.staged, "estimated_minutes": 1})
        empty = copy.deepcopy(self.staged)
        empty["explanations"][next(iter(empty["explanations"]))] = "  "
        bad.append(empty)
        for staged in bad:
            with self.assertRaises(ValueError):
                tool.build(self.module, staged)

    def test_apply_is_all_or_nothing_and_records_hashes(self):
        good = self.write_staged(self.staged, "good.json")
        broken = copy.deepcopy(json.loads((STAGED / "objective_5_6.json").read_text(encoding="utf-8")))
        broken["exercises_add"][0]["items"][0]["accepted"] = [["9.9-C99"]]  # fails validate_module
        bad = self.write_staged(broken, "bad.json")
        record = self.tmp / "applied.json"
        snapshot = {p.name: p.read_bytes() for p in self.cur.iterdir()}
        with self.assertRaises(ValueError):
            tool.apply([good, bad], self.cur, record, QUESTIONS)
        self.assertEqual({p.name: p.read_bytes() for p in self.cur.iterdir()}, snapshot, "nothing written")
        self.assertFalse(record.exists())
        rows = tool.apply([good], self.cur, record, QUESTIONS)
        written = (self.cur / "objective_3_1.json").read_text(encoding="utf-8")
        self.assertEqual(rows[0]["sha256_after"], hashlib.sha256(written.encode("utf-8")).hexdigest())
        self.assertEqual(json.loads(record.read_text(encoding="utf-8"))["applied"], rows)

    # ---- ADVFL14-21 / -22 (Codex advisory-fl14-20261115): batch safety, failure injection, duplicates
    def staged_for(self, oid):
        m = curriculum.load_module(oid, self.cur)
        return {"objective_id": oid, "estimated_minutes": m["estimated_minutes"],
                "explanations": {c["concept_id"]: c["explanation"] + " Injected." for c in m["concepts"]}}

    def curriculum_bytes(self):
        return {p.name: p.read_bytes() for p in sorted(self.cur.iterdir())}

    def assert_untouched(self, before, record):
        self.assertEqual(self.curriculum_bytes(), before, "every lesson file restored byte-for-byte")
        self.assertFalse(record.exists(), "no record written")
        leftovers = [p.name for p in list(self.cur.iterdir()) + list(self.tmp.iterdir())
                     if p.name.endswith((".tmp", ".fl14bak")) or p.name == tool.JOURNAL_NAME]
        self.assertEqual(leftovers, [], "no temporary, backup or journal files left behind")

    def test_duplicate_objective_in_one_batch_is_refused_before_any_write(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.1"), "b.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        with self.assertRaisesRegex(ValueError, "more than once"):
            tool.apply([a, b], self.cur, record, QUESTIONS)
        self.assert_untouched(before, record)

    def test_failure_on_a_later_replacement_rolls_back_the_whole_batch(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        real, calls = os.replace, []

        def flaky(src, dst):
            calls.append(dst)
            if str(dst).endswith("objective_3_2.json"):
                raise OSError("injected failure on the second lesson")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", flaky), self.assertRaises(OSError):
            tool.apply([a, b], self.cur, record, QUESTIONS)
        self.assertTrue(any(str(c).endswith("objective_3_1.json") for c in calls), "the first lesson was replaced")
        self.assert_untouched(before, record)

    def test_record_commit_failure_rolls_back_every_lesson(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        real = os.replace

        def flaky(src, dst):
            if Path(dst) == record:
                raise OSError("injected failure writing the record")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", flaky), self.assertRaises(OSError):
            tool.apply([a], self.cur, record, QUESTIONS)
        self.assert_untouched(before, record)

    def test_malformed_existing_record_is_refused_before_any_write(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        for bad in ("{", "[]", '{"applied": 3}'):
            record.write_text(bad, encoding="utf-8")
            with self.assertRaises(ValueError):
                tool.apply([a], self.cur, record, QUESTIONS)
            self.assertEqual(self.curriculum_bytes(), before)
            self.assertEqual(record.read_text(encoding="utf-8"), bad, "the existing record is not rewritten")

    def test_an_interrupted_commit_blocks_new_runs_until_recovered(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        real = os.replace

        def crash(src, dst):  # a crash mid-batch: no in-process rollback runs
            if str(dst).endswith("objective_3_2.json"):
                raise KeyboardInterrupt("simulated crash")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", crash), \
                unittest.mock.patch.object(tool, "_abort", lambda *a, **k: None), \
                self.assertRaises(KeyboardInterrupt):
            tool.apply([a, b], self.cur, record, QUESTIONS)
        self.assertNotEqual(self.curriculum_bytes(), before, "the simulated crash left a half-applied batch")
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            tool.apply([a], self.cur, record, QUESTIONS)
        tool.recover(self.cur, record)
        self.assert_untouched(before, record)

    def test_staged_bytes_are_frozen_at_planning(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        frozen = hashlib.sha256(a.read_bytes()).hexdigest()
        record = self.tmp / "applied.json"
        real = os.replace

        def mutate(src, dst):
            a.write_text("changed after planning", encoding="utf-8")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", mutate):
            rows = tool.apply([a], self.cur, record, QUESTIONS)
        self.assertEqual(rows[0]["staged_sha256"], frozen)

    def test_corrective_edits_and_documented_key_changes(self):
        """FL-14 corrections: worked examples and exercise items can be replaced in place; an accepted-answer change
        is refused unless key_changes records why (never a silent key change)."""
        ex = self.module["exercises"][0]
        staged = dict(self.staged_for("3.1"), revision_note="Correction test.",
                      worked_examples_replace={"0": {"scenario": "S.", "analysis": "A."}},
                      exercise_items_replace={ex["id"]: {"0": {"prompt": "New prompt."}}})
        out = tool.build(self.module, staged)
        self.assertEqual(out["worked_examples"][0], {"scenario": "S.", "analysis": "A."})
        self.assertEqual(out["exercises"][0]["items"][0]["prompt"], "New prompt.")
        self.assertEqual(out["exercises"][0]["items"][0]["accepted"], ex["items"][0]["accepted"])
        self.assertTrue(out["review"]["reviews"][-1]["outcome"].startswith("Correction test."))
        other = [o for o in ex["axes"][0]["options"] if [o] != ex["items"][0]["accepted"][0]][0]
        changed = dict(staged, exercise_items_replace={ex["id"]: {"0": {"accepted": [[other]]}}})
        with self.assertRaisesRegex(ValueError, "key_changes"):
            tool.build(self.module, changed)
        ok = tool.build(self.module, dict(changed, key_changes={f"{ex['id']}#0": "documented reason"}))
        self.assertEqual(ok["exercises"][0]["items"][0]["accepted"], [[other]])
        for bad in ({"worked_examples_replace": {"99": {"scenario": "S", "analysis": "A"}}},
                    {"exercise_items_replace": {"9.9-EX01": {"0": {"prompt": "x"}}}},
                    {"exercise_items_replace": {ex["id"]: {"0": {"answer": "x"}}}}):
            with self.assertRaises(ValueError):
                tool.build(self.module, dict(staged, **bad))

    def test_list_item_corrections_never_touch_definitions(self):
        cid = self.module["concepts"][0]["concept_id"]
        staged = dict(self.staged_for("3.1"), concept_items_replace={cid: {"misconceptions": {"0": "Fixed."}}},
                      comparison_points_replace={"0": {"0": "Fixed point."}}, summary_replace={"0": "Fixed summary."})
        out = tool.build(self.module, staged)
        self.assertEqual(out["concepts"][0]["misconceptions"][0], "Fixed.")
        self.assertEqual(out["comparisons"][0]["points"][0], "Fixed point.")
        self.assertEqual(out["summary"][0], "Fixed summary.")
        self.assertEqual([c["definition"] for c in out["concepts"]], [c["definition"] for c in self.module["concepts"]])
        for bad in ({"concept_items_replace": {cid: {"definition": {"0": "x"}}}},
                    {"concept_items_replace": {cid: {"exam_cues": {"99": "x"}}}},
                    {"comparison_points_replace": {"99": {"0": "x"}}}, {"summary_replace": {"0": " "}}):
            with self.assertRaises(ValueError):
                tool.build(self.module, dict(staged, **bad))

    def test_tool_is_registered_as_lessons_only(self):
        from security_plus_engine import content_versions as cv
        self.assertEqual(cv.CONTENT_TOOLS["apply_lesson_depth"], "lessons_only")


if __name__ == "__main__":
    unittest.main()
