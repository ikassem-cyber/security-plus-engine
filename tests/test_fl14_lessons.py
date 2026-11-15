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
import tempfile
import unittest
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

    def test_tool_is_registered_as_lessons_only(self):
        from security_plus_engine import content_versions as cv
        self.assertEqual(cv.CONTENT_TOOLS["apply_lesson_depth"], "lessons_only")


if __name__ == "__main__":
    unittest.main()
