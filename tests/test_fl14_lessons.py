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
import contextlib
import hashlib
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import contextlib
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
    """EVERY learner-facing string of the module (FL-14 r6, ADVFL14T-01 root cause): definitions, explanations,
    examples, misconceptions, exam cues, diagrams and their text alternatives, overview, learning outcomes,
    prerequisites, sections, comparisons, summaries, caveats, worked examples and exercise instructions, prompts and
    rationales. Only review records and source citations are excluded."""
    m = curriculum.load_module(oid)
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk({k: v for k, v in m.items() if k not in ("review", "sources")})
    return "\n".join(out)


class AdvFl14CorrectionTests(unittest.TestCase):
    """Regression checks for the independent Codex review advisory-fl14-20261115 (ADVFL14-01..20): each flagged
    claim stays corrected (the inaccurate wording is gone and the corrected concept is present). Wording-level
    guards: they cannot prove accuracy; the independent re-review judges that."""

    def absent(self, oid, *phrases):
        text = _all_text(oid).lower()
        for p in phrases:  # case-insensitive, every learner-facing field
            self.assertNotIn(p.lower(), text, f"{oid}: flagged wording returned: {p!r}")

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


class AdvFl14RCorrectionTests(unittest.TestCase):
    """Regression checks for the independent re-review advisory-fl14r3-20261115 (ADVFL14R-01..10, -13..-16; the tool
    findings -11, -12, -17 are covered by ToolTests). Each flagged claim is checked in EVERY field type of the module
    (definitions, explanations, examples, misconceptions, exam cues, comparisons, summaries, worked examples, exercise
    items). Wording-level guards; accuracy is judged by the independent re-review."""

    def absent(self, oid, *phrases):
        text = (_all_text(oid) + "\n" + "\n".join(c["definition"] for c in curriculum.load_module(oid)["concepts"])).lower()
        for p in phrases:  # case-insensitive (ADVFL14T-01 was missed as 'OBSERVE only')
            self.assertNotIn(p.lower(), text, f"{oid}: flagged wording returned: {p!r}")

    def test_r01_cloud_is_not_only_rented(self):
        self.assertIn("private cloud", _concept("3.1", "3.1-C01")["definition"])
        self.absent("3.1", "over the internet from a provider", "servers you rent rather than own",
                    "on-demand rented resources", "Cloud: rented, elastic, shared responsibility; operating cost.",
                    "cloud (rented, elastic, shared responsibility)")

    def test_r02_rtos_resource_limits_are_not_inherent(self):
        self.assertIn("not inherent to every RTOS", _concept("3.1", "3.1-C11")["explanation"])
        self.absent("3.1", "an RTOS is small and runs on limited hardware")

    def test_r03_out_of_band_responses_everywhere(self):
        self.absent("3.2", "Only inline can enforce", "an IDS cannot disrupt it", "which requires it to be inline.",
                    "a passive IDS cannot.", "yet cannot stop it")

    def test_r04_ipsec_confidentiality_is_conditional(self):
        self.absent("3.2", "Both encrypt data in transit", "IPsec: network-layer encryption/authentication")

    def test_r05_tokenization_is_not_only_vault_based(self):
        self.absent("3.3", "Only the secure vault can map it back", "mapped back only in a vault", "real value in a vault",
                    "it is not an algorithmic cipher")

    def test_r06_regulated_includes_binding_industry_rules(self):
        self.absent("3.3", "specifically required by law", "Regulated: handling required by law",
                    "regulated (handling required by law)")

    def test_r07_location_and_residency_are_not_decisive(self):
        self.absent("3.3", "Location determines the governing laws", "picks the governing rules",
                    "subject to the laws of wherever it is stored")
        self.absent("5.4", "still bound when it serves EU residents")

    def test_r08_moa_title_does_not_decide_enforceability(self):
        self.assertIn("not on its title", _concept("5.3", "5.3-C09")["definition"])
        self.absent("5.3", "more binding than an MOU", "into binding commitments")

    def test_r09_examinations_include_commissioned_engagements(self):
        self.absent("5.5", "in-depth external authority inspections", "examinations are authority-driven;")

    def test_r10_metrics_do_not_presuppose_value(self):
        self.absent("5.6", "the investment in awareness is worthwhile", "to prove the effort works",
                    "click rate trending down")

    def test_r13_kris_can_be_leading_or_lagging(self):
        c18 = _concept("5.2", "5.2-C18")["explanation"]
        self.assertIn("leading indicators", c18)
        self.assertIn("lagging indicators", c18)

    def test_r14_processor_can_become_controller(self):
        self.assertIn("treated as a controller", _concept("5.1", "5.1-C29")["explanation"])

    def test_r15_course_classification_convention(self):
        self.assertIn("most specific", _concept("3.3", "3.3-C07")["explanation"])
        self.assertIn("labeled private", _concept("3.3", "3.3-C08")["explanation"])
        self.absent("3.3", "Personal details, internal financial reports", "contracts, employee records")

    def test_r16_playbooks_are_tested(self):
        self.assertIn("exercised or tested periodically", _concept("5.1", "5.1-C16")["explanation"])

    def test_definitions_are_locked_except_recorded_finding_named_changes(self):
        """Owner rule (r4): every definition equals its pre-FL-14 text except the recorded ADVFL14R changes."""
        rows = json.loads(RECORD.read_text(encoding="utf-8"))["applied"]
        recorded = {(d["concept_id"]): d for r in rows for d in r.get("definition_changes", [])}
        self.assertEqual(set(recorded), {"3.1-C01", "5.3-C09", "3.2-C09", "3.2-C10", "3.3-C01", "3.3-C22"},
                         "only the owner-authorised, finding-named definitions (r4: R-01, R-08; r5: S-01..S-03)")
        for d in recorded.values():
            self.assertTrue(all(isinstance(d[f], str) and d[f].strip() for f in tool.DEFINITION_CHANGE_FIELDS))
            self.assertIn((d["concept_id"], d["finding_id"]), tool.DEFINITION_EDITS_APPROVED)
        for oid in FL14:
            old = json.loads((ROOT / "docs/completion/fl14/pre-fl14-reference"
                              / f"objective_{oid.replace('.', '_')}.json").read_text(encoding="utf-8"))
            old_defs = {c["concept_id"]: c["definition"] for c in old["concepts"]}
            for c in curriculum.load_module(oid)["concepts"]:
                with self.subTest(concept=c["concept_id"]):
                    if c["concept_id"] in recorded:
                        self.assertEqual(old_defs[c["concept_id"]], recorded[c["concept_id"]]["original"])
                        self.assertEqual(c["definition"], recorded[c["concept_id"]]["replacement"])
                    else:
                        self.assertEqual(c["definition"], old_defs[c["concept_id"]])


class AdvFl14SCorrectionTests(unittest.TestCase):
    """Regression checks for advisory-fl14r4-20261115 content findings ADVFL14S-01..03 (every field type of the affected
    concepts) and the S-07 note corrections. Tool findings S-04..S-07 are covered by ToolTests (test_s0*)."""

    def absent(self, oid, *phrases):
        AdvFl14RCorrectionTests.absent(self, oid, *phrases)

    def test_s01_passive_and_tap_definitions_and_aids_allow_indirect_responses(self):
        for cid in ("3.2-C09", "3.2-C10"):
            self.assertIn("request blocking", _concept("3.2", cid)["definition"])
        self.absent("3.2", "at most it can attempt to reset sessions", "observes only", "(observe only)",
                    "the other only watches", "and only alerts", "passive/tap devices only observe",
                    "detects and alerts only", "that it cannot act on")

    def test_t01_diagrams_and_text_alternatives_match_the_corrected_teaching(self):
        m = curriculum.load_module("3.2")
        diagrams = " ".join(d["text"] + " " + d["text_alternative"] for d in m["diagrams"])
        self.assertNotIn("OBSERVE only; cannot block", diagrams)
        self.assertNotIn("can observe and alert but cannot block", diagrams)
        self.assertIn("cannot drop", diagrams.lower())

    def test_s02_regulated_definition_includes_binding_industry_requirements(self):
        self.assertIn("binding industry requirements", _concept("3.3", "3.3-C01")["definition"])
        self.absent("3.3", "governed by laws or regulations,")

    def test_s03_tokenization_reversible_and_irreversible(self):
        c22 = _concept("3.3", "3.3-C22")
        self.assertIn("irreversible", c22["definition"])
        self.assertIn("irreversible", c22["explanation"])
        self.absent("3.3", "not an encrypted copy", "with a random substitute", "unlike tokenization or encryption")

    def test_s07_inaccurate_earlier_notes_are_corrected_and_preserved(self):
        data = json.loads((ROOT / "docs/completion/fl14/review-note-corrections-20261115.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted({r["objective_id"] for r in data["corrections"]}), sorted(FL14))
        for oid in FL14:
            reviews = curriculum.load_module(oid)["review"]["reviews"]
            with self.subTest(objective=oid):
                originals = [r for r in reviews if "every concept explanation rewritten" in r["outcome"]
                             and not r["outcome"].startswith("Correction (")]
                self.assertTrue(originals, "the original inaccurate notes are preserved")
                fixes = [r for r in reviews if r["outcome"].startswith("Correction (2026-11-15)")]
                self.assertEqual(len(fixes), 1)
                self.assertIn("review-note-corrections-20261115.md", fixes[0]["outcome"])
                self.assertGreater(reviews.index(fixes[0]), reviews.index(originals[-1]), "correction follows the note")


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

    # ---- r4 (Codex advisory-fl14r3-20261115): ADVFL14R-11 recovery, -12 record rows, -17 review notes; definitions
    def test_recover_after_an_interrupted_cleanup_keeps_the_committed_batch(self):
        """ADVFL14R-11: a crash during cleanup of a COMMITTED batch must not roll back part of it."""
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        record = self.tmp / "applied.json"
        def crash_after_first_backup(journal, journal_path):
            Path(journal["entries"][0]["backup"]).unlink()
            raise KeyboardInterrupt("simulated crash during cleanup")
        with unittest.mock.patch.object(tool, "_cleanup", crash_after_first_backup), \
                self.assertRaises(KeyboardInterrupt):
            tool.apply([a, b], self.cur, record, QUESTIONS)
        lessons = lambda: {k: v for k, v in self.curriculum_bytes().items() if k.endswith(".json")}  # noqa: E731
        committed = lessons()
        self.assertTrue(tool.recover(self.cur, record))
        self.assertEqual(lessons(), committed, "the committed batch stays applied")
        self.assertFalse([n for n in self.curriculum_bytes() if n.endswith((".fl14bak", ".tmp"))], "cleanup finished")
        rows = json.loads(record.read_text(encoding="utf-8"))["applied"]
        self.assertEqual([r["objective_id"] for r in rows], ["3.1", "3.2"], "and stays recorded")
        self.assertFalse((self.tmp / tool.JOURNAL_NAME).exists())

    def test_recover_refuses_to_roll_back_when_a_backup_is_missing(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        record = self.tmp / "applied.json"
        real = os.replace

        def crash(src, dst):
            if str(dst).endswith("objective_3_2.json"):
                raise KeyboardInterrupt("simulated crash")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", crash), \
                unittest.mock.patch.object(tool, "_abort", lambda *a, **k: None), self.assertRaises(KeyboardInterrupt):
            tool.apply([a, b], self.cur, record, QUESTIONS)
        journal = json.loads((self.tmp / tool.JOURNAL_NAME).read_text(encoding="utf-8"))
        Path(journal["entries"][0]["backup"]).unlink()
        with self.assertRaisesRegex(RuntimeError, "backup"):
            tool.recover(self.cur, record)
        self.assertTrue((self.tmp / tool.JOURNAL_NAME).exists(), "recovery material is kept")

    def test_malformed_record_rows_and_broken_continuity_are_refused(self):
        """ADVFL14R-12: every existing row is validated, and the target's latest row must match its current bytes."""
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        good = tool.apply([a], self.cur, record, QUESTIONS)[0]
        before, good_record = self.curriculum_bytes(), record.read_text(encoding="utf-8")
        bad_rows = [None, {}, dict(good, sha256_after="xyz"), dict(good, objective_id=3),
                    dict(good, applied_on="yesterday"), {k: v for k, v in good.items() if k != "staged_sha256"}]
        b = self.write_staged(self.staged_for("3.1"), "b.json")
        for row in bad_rows:
            record.write_text(json.dumps({"applied": [row]}), encoding="utf-8")
            with self.subTest(row=row), self.assertRaises(ValueError):
                tool.apply([b], self.cur, record, QUESTIONS)
            self.assertEqual(self.curriculum_bytes(), before)
        stale = dict(good, sha256_after="0" * 64)  # the file changed without a recorded write
        record.write_text(json.dumps({"applied": [stale]}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "continuity"):
            tool.apply([b], self.cur, record, QUESTIONS)
        self.assertEqual(self.curriculum_bytes(), before)
        record.write_text(good_record, encoding="utf-8")
        tool.apply([b], self.cur, record, QUESTIONS)  # a well-formed, continuous record is accepted

    def test_review_notes_list_what_actually_changed(self):
        """ADVFL14R-17: the generated self-review note is derived from the operations performed."""
        cid = self.module["concepts"][0]["concept_id"]
        ex = self.module["exercises"][0]
        plain = tool.build(self.module, self.staged_for("3.1"))["review"]["reviews"][-1]["outcome"]
        self.assertIn("Definitions and source references were preserved", plain)
        self.assertNotIn("misconceptions", plain.split("Definitions")[0].lower())
        staged = dict(self.staged_for("3.1"), concept_items_replace={cid: {"misconceptions": {"0": "Fixed."}}},
                      exercise_items_replace={ex["id"]: {"0": {"prompt": "New."}}})
        note = tool.build(self.module, staged)["review"]["reviews"][-1]["outcome"]
        self.assertIn("1 misconceptions item", note)
        self.assertIn("1 exercise item", note)
        self.assertNotIn("all questions unchanged", note)

    def definition_change(self, **over):
        c = next(c for c in self.module["concepts"] if c["concept_id"] == "3.1-C01")
        change = {"objective_id": "3.1", "concept_id": "3.1-C01", "finding_id": "ADVFL14R-01",
                  "original": c["definition"], "replacement": "A new definition.", "reason": "R-01.",
                  "source": "NIST SP 800-145", "verification_status": "AI-written; awaiting independent re-review"}
        change.update(over)
        return change

    def test_only_finding_named_definitions_may_change_with_a_full_record(self):
        ok = tool.build(self.module, dict(self.staged_for("3.1"), definition_changes=[self.definition_change()]))
        self.assertEqual(ok["concepts"][0]["definition"], "A new definition.")
        self.assertIn("1 definition (3.1-C01, ADVFL14R-01)", ok["review"]["reviews"][-1]["outcome"])
        for bad in (dict(finding_id="ADVFL14R-02"), dict(finding_id="ADVFL14-01"), dict(concept_id="3.1-C02"),
                    dict(original="not the current text"), dict(source=""), dict(verification_status=" "),
                    dict(objective_id="3.2")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tool.build(self.module, dict(self.staged_for("3.1"), definition_changes=[self.definition_change(**bad)]))
        missing = self.definition_change()
        missing.pop("reason")
        with self.assertRaises(ValueError):
            tool.build(self.module, dict(self.staged_for("3.1"), definition_changes=[missing]))

    def test_definition_changes_are_written_to_the_record(self):
        a = self.write_staged(dict(self.staged_for("3.1"), definition_changes=[self.definition_change()]), "a.json")
        row = tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS)[0]
        self.assertEqual(row["definition_changes"], [self.definition_change()])

    # ---- r5 (Codex advisory-fl14r4-20261115): S-04 lock, S-05 interruption windows, S-06 records, S-07 key changes
    CHILD = """
import sys, time, json
from pathlib import Path
sys.path[:0] = [sys.argv[1] + "/src", sys.argv[1] + "/tools"]
import apply_lesson_depth as tool
real_build = tool.build
def slow_build(*a, **k):
    Path(sys.argv[5]).write_text("holding")
    time.sleep(float(sys.argv[6]))
    return real_build(*a, **k)
tool.build = slow_build
rows = tool.apply([sys.argv[2]], Path(sys.argv[3]), Path(sys.argv[4]))
print(json.dumps([r["objective_id"] for r in rows]))
"""

    def start_child(self, staged, marker, seconds=4):
        import subprocess
        script = self.tmp / "child.py"
        script.write_text(self.CHILD, encoding="utf-8")
        proc = subprocess.Popen([_sys.executable, str(script), str(ROOT), str(staged), str(self.cur),
                                 str(self.tmp / "applied.json"), str(marker), str(seconds)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        import time
        deadline = time.time() + 60
        while not marker.exists():
            self.assertIsNone(proc.poll(), proc.stderr.read() if proc.poll() is not None else "")
            self.assertLess(time.time(), deadline, "child never started")
            time.sleep(0.05)
        return proc

    def test_s04_competing_processes_are_excluded_by_the_transaction_lock(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        record = self.tmp / "applied.json"
        child = self.start_child(a, self.tmp / "holding")  # process A holds the lock while planning
        with self.assertRaisesRegex(RuntimeError, "another apply or recover"):
            tool.apply([b], self.cur, record, QUESTIONS)  # process B: refused, nothing read or written
        with self.assertRaisesRegex(RuntimeError, "another apply or recover"):
            tool.recover(self.cur, record)
        out, err = child.communicate(timeout=120)
        self.assertEqual(child.returncode, 0, err)
        self.assertEqual(json.loads(out), ["3.1"])
        tool.apply([b], self.cur, record, QUESTIONS)  # after A: B succeeds and both writes are recorded
        rows = json.loads(record.read_text(encoding="utf-8"))["applied"]
        self.assertEqual([r["objective_id"] for r in rows], ["3.1", "3.2"])
        tool._load_record(record)  # the resulting ledger validates (identity, chain)

    def _interrupt_after_record(self, record, abort=True):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        real = os.replace

        def replace_then_interrupt(src, dst):
            real(src, dst)
            if Path(dst) == record:
                raise KeyboardInterrupt("interrupt right after the record replacement")
        patches = [unittest.mock.patch.object(tool.os, "replace", replace_then_interrupt)]
        if not abort:
            patches.append(unittest.mock.patch.object(tool, "_abort", lambda *x, **k: None))
        with patches[0], (patches[1] if len(patches) > 1 else contextlib.nullcontext()), \
                self.assertRaises(KeyboardInterrupt):
            tool.apply([a, b], self.cur, record, QUESTIONS)

    def test_s05_interrupt_after_record_replacement_never_leaves_a_false_ledger(self):
        for prior in (False, True):
            for abort in (True, False):
                with self.subTest(prior_record=prior, in_process_abort=abort):
                    self.setUp()
                    record = self.tmp / "applied.json"
                    if prior:
                        tool.apply([self.write_staged(self.staged_for("5.6"), "p.json")], self.cur, record, QUESTIONS)
                    before, old_record = self.curriculum_bytes(), (record.read_bytes() if prior else None)
                    self._interrupt_after_record(record, abort)
                    if not abort:
                        self.assertTrue(tool.recover(self.cur, record))
                    self.assertEqual(self.curriculum_bytes(), before, "all lessons back to their original bytes")
                    if prior:
                        self.assertEqual(record.read_bytes(), old_record, "the previous ledger is restored exactly")
                    else:
                        self.assertFalse(record.exists(), "a ledger created by the aborted batch is removed")
                    self.assertFalse((self.tmp / tool.JOURNAL_NAME).exists())

    def test_s05_recovery_verifies_hashes_and_stops_rather_than_guessing(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record = self.tmp / "applied.json"
        real = os.replace

        def crash(src, dst):
            if Path(dst) == record:
                raise KeyboardInterrupt("crash before the record")
            return real(src, dst)
        with unittest.mock.patch.object(tool.os, "replace", crash), \
                unittest.mock.patch.object(tool, "_abort", lambda *x, **k: None), self.assertRaises(KeyboardInterrupt):
            tool.apply([a], self.cur, record, QUESTIONS)
        journal = json.loads((self.tmp / tool.JOURNAL_NAME).read_text(encoding="utf-8"))
        backup = Path(journal["entries"][0]["backup"])
        good = backup.read_bytes()
        backup.write_bytes(b"tampered backup")
        with self.assertRaisesRegex(RuntimeError, "hash"):
            tool.recover(self.cur, record)
        self.assertTrue((self.tmp / tool.JOURNAL_NAME).exists(), "evidence preserved")
        backup.write_bytes(good)
        self.assertTrue(tool.recover(self.cur, record))

    def test_s05_a_committed_journal_whose_files_do_not_match_is_not_cleaned_up(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record = self.tmp / "applied.json"
        with unittest.mock.patch.object(tool, "_cleanup", lambda *x, **k: (_ for _ in ()).throw(KeyboardInterrupt())), \
                self.assertRaises(KeyboardInterrupt):
            tool.apply([a], self.cur, record, QUESTIONS)
        (self.cur / "objective_3_1.json").write_text("{}", encoding="utf-8")  # changed after the commit
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            tool.recover(self.cur, record)
        self.assertTrue((self.tmp / tool.JOURNAL_NAME).exists(), "evidence preserved")

    def test_s06_nested_identity_and_chain_validation(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record = self.tmp / "applied.json"
        good = tool.apply([a], self.cur, record, QUESTIONS)[0]
        current = self.curriculum_bytes()
        b = self.write_staged(self.staged_for("3.1"), "b.json")
        dc = {"objective_id": "3.1", "concept_id": "3.1-C01", "finding_id": "ADVFL14R-01", "original": "o",
              "replacement": "r", "reason": "x", "source": "s", "verification_status": "v"}
        bad_records = [
            [dict(good, definition_changes=[None])],
            [dict(good, definition_changes=[dict(dc, finding_id="ADVFL14R-02")])],
            [dict(good, definition_changes=[dict(dc, objective_id="3.2")])],
            [dict(good, definition_changes=[{k: v for k, v in dc.items() if k != "source"}])],
            [dict(good, objective_id="9.9")],
            [dict(good, file="src/unrelated.json")],
            [dict(good, sha256_after="1" * 64), good],  # chain: row 2 does not start where row 1 ended
        ]
        for rows in bad_records:
            record.write_text(json.dumps({"applied": rows}), encoding="utf-8")
            with self.subTest(rows=str(rows)[:80]), self.assertRaises(ValueError):
                tool.apply([b], self.cur, record, QUESTIONS)
            self.assertEqual(self.curriculum_bytes(), current)

    def test_s06_the_production_ledger_validates(self):
        data = tool._load_record(RECORD)
        self.assertGreaterEqual(len(data["applied"]), 30)

    def test_s07_key_change_declarations_must_match_actual_changes(self):
        ex = next(e for e in self.module["exercises"] if e["id"] == "3.1-EX03")
        other = [["3.1-C18"]] if ex["items"][5]["accepted"] != [["3.1-C18"]] else [["3.1-C17"]]
        base = self.staged_for("3.1")
        cases = [
            dict(base, exercise_items_replace={"3.1-EX03": {"5": {"accepted": other}}}, key_changes={"3.1-EX03#5": None}),
            dict(base, key_changes={"nonexistent#99": "reason"}),
            dict(base, exercise_items_replace={"3.1-EX03": {"0": {"prompt": "P."}}}, key_changes={"3.1-EX03#0": "no key changed"}),
        ]
        for staged in cases:
            with self.subTest(staged=str(staged.get("key_changes"))), self.assertRaises(ValueError):
                tool.build(self.module, staged)
        ok = tool.build(self.module, dict(base, exercise_items_replace={"3.1-EX03": {"5": {"accepted": other}}},
                                          key_changes={"3.1-EX03#5": "documented"}))
        self.assertIn("1 exercise answer-key change(s) (3.1-EX03#5)", ok["review"]["reviews"][-1]["outcome"])

    def test_s07_notes_are_derived_from_the_actual_diff(self):
        cid = self.module["concepts"][0]["concept_id"]
        same = self.module["concepts"][0]["misconceptions"][0]
        staged = dict(self.staged_for("3.1"), concept_items_replace={cid: {"misconceptions": {"0": same}}})
        note = tool.build(self.module, staged)["review"]["reviews"][-1]["outcome"]
        self.assertNotIn("misconceptions", note, "a no-op edit is not reported as a change")
        unchanged = {"objective_id": "3.1", "estimated_minutes": self.module["estimated_minutes"],
                     "explanations": {c["concept_id"]: c["explanation"] for c in self.module["concepts"]}}
        self.assertIn("no content change", tool.build(self.module, unchanged)["review"]["reviews"][-1]["outcome"])

    # ---- r6 (Codex advisory-fl14r5-20261115): T-02 canonical state, T-03 interruption grid, T-04 new records
    def test_t02_one_canonical_record_and_journal_per_curriculum(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        other = self.tmp / "elsewhere" / "applied.json"
        before = self.curriculum_bytes()
        with self.assertRaisesRegex(ValueError, "canonical"):
            tool.apply([a], self.cur, other, QUESTIONS)
        with self.assertRaisesRegex(ValueError, "canonical"):
            tool.recover(self.cur, other)
        self.assertEqual(self.curriculum_bytes(), before)
        self.assertFalse(other.parent.exists(), "nothing created in a non-canonical location")
        self.assertEqual(tool.canonical_state_dir(curriculum.CURRICULUM_DIRECTORY), tool.RECORD.parent)

    def _grid_fixture(self):
        self.setUp()
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        b = self.write_staged(self.staged_for("3.2"), "b.json")
        return [a, b], self.tmp / "applied.json"

    def _run_with_interrupts(self, paths, record, at):
        count = [0]

        def gate(fn):
            def wrapped(*a, **k):
                count[0] += 1
                if count[0] in at:
                    raise KeyboardInterrupt(f"interrupt at mutation {count[0]}")
                return fn(*a, **k)
            return wrapped
        with unittest.mock.patch.object(tool.os, "replace", gate(os.replace)), \
                unittest.mock.patch.object(Path, "write_bytes", gate(Path.write_bytes)), \
                unittest.mock.patch.object(Path, "write_text", gate(Path.write_text)), \
                unittest.mock.patch.object(Path, "unlink", gate(Path.unlink)):
            try:
                tool.apply(paths, self.cur, record, QUESTIONS)
            except KeyboardInterrupt:
                pass
        return count[0]

    def test_t03_every_single_and_double_interruption_recovers_to_a_whole_state(self):
        """ADVFL14T-03 / S-05: interrupt the k-th file mutation (and, for double interruptions, a later one that lands
        inside the abort or cleanup); after recover() the state must be wholly original or wholly committed, the
        ledger must agree, and no journal, backup or temporary file may remain."""
        paths, record = self._grid_fixture()
        original = self.curriculum_bytes()
        total = self._run_with_interrupts(paths, record, set())
        norm = lambda b: b.replace(str(self.tmp).encode(), b"<fixture>")  # noqa: E731 - ledger paths are per fixture
        committed, committed_record = self.curriculum_bytes(), norm(record.read_bytes())
        self.assertGreater(total, 8)
        plans = [{k} for k in range(1, total + 1)] + [{k, k + j} for k in range(1, total + 1) for j in (1, 2, 3, 5, 8)]
        outcomes = {"original": 0, "committed": 0}
        for plan in plans:
            with self.subTest(interrupt_at=sorted(plan)):
                paths, record = self._grid_fixture()
                self._run_with_interrupts(paths, record, plan)
                tool.recover(self.cur, record)
                state = self.curriculum_bytes()
                if state == original:
                    self.assertFalse(record.exists(), "an aborted batch leaves no ledger")
                    outcomes["original"] += 1
                else:
                    self.assertEqual(state, committed, "never a mixed state")
                    self.assertEqual(record.read_bytes().replace(str(self.tmp).encode(), b"<fixture>"), committed_record,
                                     "the ledger matches the committed lessons")
                    outcomes["committed"] += 1
                leftovers = [p.name for p in list(self.cur.iterdir()) + list(self.tmp.iterdir())
                             if p.name.endswith((".tmp", ".fl14bak")) or p.name == tool.JOURNAL_NAME]
                self.assertEqual(leftovers, [])
        self.assertGreater(outcomes["original"], 0)
        self.assertGreater(outcomes["committed"], 0)

    def test_t04_definition_records_are_normalised_once_and_validated_before_mutation(self):
        change = self.definition_change(replacement="  A new definition.  ")
        a = self.write_staged(dict(self.staged_for("3.1"), definition_changes=[change]), "a.json")
        row = tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS)[0]
        installed = next(c for c in curriculum.load_module("3.1", self.cur)["concepts"] if c["concept_id"] == "3.1-C01")
        self.assertEqual(row["definition_changes"][0]["replacement"], installed["definition"])
        self.assertEqual(installed["definition"], "A new definition.")
        tool._load_record(self.tmp / "applied.json")  # the ledger the tool wrote validates
        same = self.definition_change(replacement=self.definition_change()["original"] + "  ")
        with self.assertRaisesRegex(ValueError, "identical"):
            tool.build(self.module, dict(self.staged_for("3.1"), definition_changes=[same]))

    def test_t04_new_rows_and_the_combined_chain_are_checked_before_any_write(self):
        a = self.write_staged(dict(self.staged_for("3.1"), definition_changes=[self.definition_change()]), "a.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        real = tool._row_problem
        with unittest.mock.patch.object(tool, "_row_problem",
                                        lambda r: "injected" if r.get("definition_changes") else real(r)):
            with self.assertRaisesRegex(ValueError, "new ledger row"):
                tool.apply([a], self.cur, record, QUESTIONS)
        self.assertEqual(self.curriculum_bytes(), before)
        self.assertFalse(record.exists())

    def test_u_production_writes_are_disabled_in_code(self):
        """Owner rule after advisory-fl14r6-20261116 (ADVFL14U-01/U-02 open): apply and recover refuse the production
        curriculum before reading or writing anything. Exercised by pointing the production constant at a fixture,
        so the live tree is never touched."""
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        record, before = self.tmp / "applied.json", self.curriculum_bytes()
        with unittest.mock.patch.object(tool.curriculum, "CURRICULUM_DIRECTORY", self.cur), \
                unittest.mock.patch.object(tool, "_load_record", side_effect=AssertionError("ledger read")), \
                unittest.mock.patch.object(tool, "_transaction_lock", side_effect=AssertionError("lock taken")):
            for call in (lambda: tool.apply([a], self.cur, record, QUESTIONS), lambda: tool.recover(self.cur, record)):
                with self.assertRaisesRegex(RuntimeError, "disabled for the production curriculum"):
                    call()
        self.assertEqual(self.curriculum_bytes(), before)
        self.assertFalse(record.exists())
        self.assertFalse((self.tmp / tool.LOCK_NAME).exists())

    # ---- containment (owner rule after advisory-fl14r6-20261116): no path may reach the repository
    def _no_access(self):
        """Patches proving a refused call never reads a ledger or index, takes the lock or loads a module."""
        return [unittest.mock.patch.object(tool, "_load_record", side_effect=AssertionError("ledger read")),
                unittest.mock.patch.object(tool, "_transaction_lock", side_effect=AssertionError("lock taken")),
                unittest.mock.patch.object(tool.curriculum, "load_module", side_effect=AssertionError("module read"))]

    def _refused(self, call, pattern="protected|disabled|symlink|hard link"):
        with contextlib.ExitStack() as stack:
            for p in self._no_access():
                stack.enter_context(p)
            with self.assertRaisesRegex(RuntimeError, pattern):
                call()

    def test_u_containment_repository_paths_are_refused_in_every_form(self):
        live = Path(tool.ROOT) / "src/security_plus_engine/data/curriculum/objective_3_1.json"
        ledger = Path(tool.RECORD)
        before = {live: hashlib.sha256(live.read_bytes()).hexdigest(), ledger: hashlib.sha256(ledger.read_bytes()).hexdigest()}
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        rel = os.path.relpath(curriculum.CURRICULUM_DIRECTORY, self.tmp)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.tmp)  # relative path to the live curriculum from another working directory
        self._refused(lambda: tool.apply([a], Path(rel), self.tmp / "applied.json", QUESTIONS))
        self._refused(lambda: tool.recover(Path(rel), self.tmp / "applied.json"))
        os.chdir(cwd)
        self._refused(lambda: tool.main([str(a)]))                       # CLI defaults
        self._refused(lambda: tool.apply([a], self.cur, ledger, QUESTIONS))  # the live ledger as record
        link_cur = self.tmp / "linked-curriculum"
        link_cur.symlink_to(curriculum.CURRICULUM_DIRECTORY, target_is_directory=True)
        self._refused(lambda: tool.apply([a], link_cur, self.tmp / "applied.json", QUESTIONS))  # symlinked directory
        rec_link = self.tmp / "applied.json"
        rec_link.symlink_to(ledger)
        self._refused(lambda: tool.apply([a], self.cur, rec_link, QUESTIONS))  # symlinked record
        rec_link.unlink()
        mod = self.cur / "objective_3_1.json"
        saved = mod.read_bytes()
        mod.unlink()
        mod.symlink_to(live)
        self._refused(lambda: tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS))  # symlinked module
        mod.unlink()
        mod.write_bytes(saved)
        index = curriculum.load_index(self.cur)
        index["modules"][0]["file"] = os.path.relpath(live, self.cur)
        (self.cur / "index.json").write_text(json.dumps(index), encoding="utf-8")
        self._refused(lambda: tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS))  # path traversal
        self.assertEqual({p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before}, before)

    def test_u_containment_planted_links_and_crafted_journals_are_refused(self):
        a = self.write_staged(self.staged_for("3.1"), "a.json")
        victim = self.tmp / "victim.txt"
        victim.write_text("untouched", encoding="utf-8")
        for planted in (self.cur / "objective_3_1.json.tmp", self.cur / "objective_3_1.json.fl14bak",
                        self.tmp / (tool.JOURNAL_NAME + ".tmp"), self.tmp / tool.LOCK_NAME):
            with self.subTest(planted=planted.name):
                planted.symlink_to(victim)
                self._refused(lambda: tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS))
                planted.unlink()
        mod = self.cur / "objective_3_1.json"
        hard = self.tmp / "hard-copy.json"
        os.link(mod, hard)
        self._refused(lambda: tool.apply([a], self.cur, self.tmp / "applied.json", QUESTIONS))  # hard-linked target
        hard.unlink()
        self.assertEqual(victim.read_text(encoding="utf-8"), "untouched")
        live = Path(tool.ROOT) / "src/security_plus_engine/data/curriculum/objective_3_1.json"
        digest = hashlib.sha256(live.read_bytes()).hexdigest()
        journal = {"state": "prepared", "entries": [{"target": str(live), "tmp": str(self.tmp / "x.tmp"),
                                                     "backup": str(self.tmp / "x.bak"), "sha_before": "0" * 64,
                                                     "sha_after": digest}],
                   "record": {"path": str(self.tmp / "applied.json"), "tmp": None, "backup": None,
                              "sha_before": None, "sha_after": "0" * 64}}
        (self.tmp / tool.JOURNAL_NAME).write_text(json.dumps(journal), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "protected"):
            tool.recover(self.cur, self.tmp / "applied.json")
        self.assertEqual(hashlib.sha256(live.read_bytes()).hexdigest(), digest)
        self.assertTrue((self.tmp / tool.JOURNAL_NAME).exists(), "recovery material kept")

    def test_tool_is_registered_as_lessons_only(self):
        from security_plus_engine import content_versions as cv
        self.assertEqual(cv.CONTENT_TOOLS["apply_lesson_depth"], "lessons_only")


if __name__ == "__main__":
    unittest.main()
