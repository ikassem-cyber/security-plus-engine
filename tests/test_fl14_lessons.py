"""FL-14 (owner-approved 2026-11-14): structured lesson completeness.

  DepthTests      every one of the 28 modules teaches at a beginner depth (median concept explanation >= 40 words,
                  <= 20 % of explanations under 40 words; the gap check's measure); the Domain 3 and 5 modules also have
                  >= 3 worked examples and >= 3 exercises and no explanation under 60 words.
  HonestyTests    owner decision P-14: the FL-14 text is labelled AI-written; a deepened module stays "agent_draft" until
                  a recorded independent review dated on or after its FL-14 self-review; never "human_verified".
  RecordTests     every FL-14 module's current bytes equal the sha256_after of its latest row in
                  docs/completion/fl14/applied.json (no unrecorded edits).
  LedgerEvidenceTests  read-only: the preserved ledger docs/completion/fl14/applied.json is well formed (row fields,
                  nested definition records, per-objective hash chain).
  AuthoringToolRemovedTests  owner decision 2026-11-16: tools/apply_lesson_depth.py is REMOVED (preserved in Git
                  history only); no executable code may contain, import or invoke it. Its transaction/recovery/
                  containment tests were removed with it. ADVFL14U-01/U-02 and ADVFL14C-01/C-02 stay OPEN against
                  the removed implementation.
Structural guards; they cannot prove accuracy (that is the independent review's job)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import ast
import hashlib
import importlib
import json
import os
import re
import statistics
import sys
import unittest
from datetime import date
from pathlib import Path

from security_plus_engine import curriculum
from security_plus_engine.main import QUESTIONS

ROOT = Path(__file__).resolve().parents[1]

# Frozen values of the removed authoring tool (last version: commit d65588e, tools/apply_lesson_depth.py), kept so the
# content and evidence checks below stay exactly as strict without the tool.
FL14 = ("3.1", "3.2", "3.3", "3.4", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6")
CAVEAT = ("FL-14 (2026-11-14): the concept explanations, the added examples, worked examples and exercises of this "
          "lesson were expanded by an AI agent (Claude Code) to teach beginners. They are AI-written, NOT yet "
          "independently reviewed and NOT human-verified; they follow the official objective and the sources listed "
          "here, and anything a source does not support should be treated as explanatory, not authoritative.")
DEFINITION_EDITS_APPROVED = {("3.1-C01", "ADVFL14R-01"), ("5.3-C09", "ADVFL14R-08"), ("3.2-C09", "ADVFL14S-01"),
                             ("3.2-C10", "ADVFL14S-01"), ("3.3-C01", "ADVFL14S-02"), ("3.3-C22", "ADVFL14S-03")}
DEFINITION_CHANGE_FIELDS = ("objective_id", "concept_id", "finding_id", "original", "replacement", "reason", "source",
                            "verification_status")
ROW_FIELDS = ("objective_id", "file", "staged", "sha256_before", "sha256_after", "staged_sha256", "applied_on")
REMOVED_TOOL = "apply_lesson_depth"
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
                self.assertIn(CAVEAT, m["caveats"])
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
            self.assertTrue(all(isinstance(d[f], str) and d[f].strip() for f in DEFINITION_CHANGE_FIELDS))
            self.assertIn((d["concept_id"], d["finding_id"]), DEFINITION_EDITS_APPROVED)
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


def removed_tool_references(tree):
    """Nodes of a parsed Python file that import, name or invoke the removed tool (comments are not in the tree)."""
    hits = []
    for node in ast.walk(tree):
        named = (isinstance(node, ast.Import) and any(REMOVED_TOOL in a.name for a in node.names)) or \
            (isinstance(node, ast.ImportFrom) and (REMOVED_TOOL in (node.module or "") or any(
                REMOVED_TOOL in a.name for a in node.names))) or \
            (isinstance(node, ast.Name) and REMOVED_TOOL in node.id) or \
            (isinstance(node, ast.Attribute) and REMOVED_TOOL in node.attr) or \
            (isinstance(node, ast.Constant) and isinstance(node.value, str) and REMOVED_TOOL in node.value)
        if named:  # ADVFL14D-01: ImportFrom aliases (`from tools import apply_lesson_depth`) are names too
            hits.append(node)
    return hits


class LedgerEvidenceTests(unittest.TestCase):
    """Read-only (the ledger is preserved evidence; nothing writes it any more)."""

    def test_the_preserved_ledger_is_well_formed_and_chained(self):
        data = json.loads(RECORD.read_text(encoding="utf-8"))
        self.assertEqual(set(data), {"applied"})
        rows = data["applied"]
        self.assertEqual(len(rows), 41)
        hexd = re.compile(r"[0-9a-f]{64}")
        last = {}
        for n, r in enumerate(rows):
            with self.subTest(row=n):
                self.assertEqual(set(r) - {"definition_changes"}, set(ROW_FIELDS))
                self.assertIn(r["objective_id"], FL14)
                self.assertTrue(all(isinstance(r[f], str) and r[f] for f in ("file", "staged")))
                self.assertEqual(Path(r["file"]).name, f"objective_{r['objective_id'].replace('.', '_')}.json")
                for f in ("sha256_before", "sha256_after", "staged_sha256"):
                    self.assertRegex(r[f], hexd)
                date.fromisoformat(r["applied_on"])
                for d in r.get("definition_changes", []):
                    self.assertEqual(set(d), set(DEFINITION_CHANGE_FIELDS))
                    self.assertTrue(all(isinstance(d[f], str) and d[f].strip() == d[f] and d[f]
                                        for f in DEFINITION_CHANGE_FIELDS))
                    self.assertEqual(d["objective_id"], r["objective_id"])
                    self.assertTrue(d["concept_id"].startswith(r["objective_id"] + "-"))
                    self.assertIn((d["concept_id"], d["finding_id"]), DEFINITION_EDITS_APPROVED)
                    self.assertNotEqual(d["original"], d["replacement"])
                if r["objective_id"] in last:
                    self.assertEqual(r["sha256_before"], last[r["objective_id"]], "per-objective hash chain")
                last[r["objective_id"]] = r["sha256_after"]

    def test_staged_inputs_named_by_the_ledger_are_preserved(self):
        for r in json.loads(RECORD.read_text(encoding="utf-8"))["applied"]:
            staged = ROOT / r["staged"] if not Path(r["staged"]).is_absolute() else Path(r["staged"])
            if staged.is_relative_to(ROOT) and staged.exists():
                with self.subTest(staged=r["staged"]):
                    self.assertEqual(hashlib.sha256(staged.read_bytes()).hexdigest(), r["staged_sha256"])


class AuthoringToolRemovedTests(unittest.TestCase):
    """Owner decision 2026-11-16: the FL-14 authoring tool is removed, not contained."""
    SKIP_DIRS = {".git", "docs", "__pycache__", ".venv", ".venv-web", "node_modules", ".mypy_cache", ".pytest_cache"}
    CODE_SUFFIXES = {".py", ".pyw", ".sh", ".bash", ".toml", ".cfg", ".ini", ".yml", ".yaml", ".json", ".txt", ""}

    def _files(self, base):
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in self.SKIP_DIRS and not d.startswith(".venv")]
            for name in filenames:
                yield Path(dirpath) / name

    def test_no_implementation_remains_anywhere_in_the_repository(self):
        hits = [str(p.relative_to(ROOT)) for p in ROOT.rglob(f"*{REMOVED_TOOL}*")
                if ".git" not in p.relative_to(ROOT).parts and p.suffix in {".py", ".pyc", ".pyo", ".pyw", ".sh", ""}]
        self.assertEqual(hits, [], "no source, byte-code or script of the removed tool")
        for sub in ("src", "tools", "tests"):
            self.assertEqual(list((ROOT / sub).rglob(f"{REMOVED_TOOL}.py")), [])

    def test_no_executable_code_imports_or_invokes_it(self):
        me = Path(__file__).resolve()
        offenders = []
        for p in self._files(ROOT):
            if p.resolve() == me or p.suffix not in self.CODE_SUFFIXES or not p.is_file():
                continue
            if p.name == ".gitignore":  # ignore patterns only (the old lock path); git config cannot run code
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if REMOVED_TOOL not in text:
                continue
            if p.suffix in {".py", ".pyw"}:  # Python: any import, name, attribute or string naming it (comments excluded)
                offenders += [f"{p.relative_to(ROOT)}:{getattr(n, 'lineno', '?')}"
                              for n in removed_tool_references(ast.parse(text))]
            else:  # scripts and configuration: any mention
                offenders.append(str(p.relative_to(ROOT)))
        self.assertEqual(offenders, [], "only documentation, comments and this guard may name the removed tool")
        tree = ast.parse(me.read_text(encoding="utf-8"))  # this guard names it only as data, never imports it
        imports = [n for n in removed_tool_references(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertEqual(imports, [])
        import importlib.util
        self.assertIsNone(importlib.util.find_spec(REMOVED_TOOL))
        with self.assertRaises(ModuleNotFoundError):
            importlib.import_module(REMOVED_TOOL)

    def test_the_detector_finds_every_import_form(self):
        """ADVFL14D-01: aliases in ImportFrom.names (e.g. `from tools import apply_lesson_depth`) are detected."""
        flagged = ["import apply_lesson_depth", "import tools.apply_lesson_depth", "import apply_lesson_depth as x",
                   "from apply_lesson_depth import apply", "from tools import apply_lesson_depth",
                   "from tools import apply_lesson_depth as t", "from tools import other, apply_lesson_depth",
                   "from . import apply_lesson_depth", "import importlib; importlib.import_module('apply_lesson_depth')",
                   "x = __import__('apply_lesson_depth')", "subprocess.run(['python3', 'tools/apply_lesson_depth.py'])",
                   "apply_lesson_depth.apply()", "m.apply_lesson_depth"]
        allowed = ["# apply_lesson_depth is removed", "import tools.other", "from tools import other_tool"]
        for src in flagged:
            with self.subTest(flagged=src):
                self.assertTrue(removed_tool_references(ast.parse(src)), src)
        for src in allowed:
            with self.subTest(allowed=src):
                self.assertEqual(removed_tool_references(ast.parse(src)), [], src)

    def test_documentation_references_cannot_execute_it(self):
        docs = ROOT / "docs"
        runnable = [str(p.relative_to(ROOT)) for p in docs.rglob("*")
                    if p.is_file() and (p.suffix in {".py", ".pyc", ".sh"} or os.access(p, os.X_OK))
                    and REMOVED_TOOL in p.read_text(encoding="utf-8", errors="ignore")]
        self.assertEqual(runnable, [], "docs may mention the tool only in non-executable records")

    def test_content_registry_no_longer_lists_it(self):
        from security_plus_engine import content_versions as cv
        self.assertNotIn(REMOVED_TOOL, cv.CONTENT_TOOLS)

    def test_learner_facing_modules_load_without_it(self):
        import importlib
        for name in ("security_plus_engine.main", "security_plus_engine.curriculum", "security_plus_engine.workflow",
                     "security_plus_engine.web_service", "security_plus_engine.adaptive_session"):
            importlib.import_module(name)
        self.assertNotIn(REMOVED_TOOL, sys.modules)
        blueprint = curriculum.load_blueprint()
        for entry in curriculum.load_index()["modules"]:
            with self.subTest(objective=entry["objective_id"]):
                self.assertEqual(curriculum.validate_module(curriculum.load_module(entry["objective_id"]), blueprint,
                                                            QUESTIONS), [])


if __name__ == "__main__":
    unittest.main()
