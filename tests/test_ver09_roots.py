"""Design VER-09 (FL-08, 2026-11-12): a newly installed item gets a ROOT version in the content baseline, written in the
same atomic commit as the item, and the integrity check reports any installed item without a root. Before this, the
baseline only learned of new items when it was regenerated, and revision_integrity skips items absent from it, so an
unrecorded edit to a new item made between its install and the next regeneration went undetected.

Content only, in temporary directories: no learner data is read and no tool runs against the live tree."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import new_items  # noqa: E402
import new_pbqs  # noqa: E402
from security_plus_engine import content_versions as cv, evidence, pbq  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402
from tests.test_new_items import item  # noqa: E402
from tests.test_new_pbqs import candidate, others  # noqa: E402


def mcq_fixture(d):
    staged = {"batch": "v9", "target": "domain_5_scenario_v9.json", "allow_demand": None, "items": [item()]}
    review = {"items": [{"question_id": "Q9001", "verdict": "approve"}]}
    (d / "s.json").write_text(json.dumps(staged))
    (d / "r.json").write_text(json.dumps(review))
    base = d / "baseline.json"
    base.write_text(json.dumps({"schema": 1, "mcq": {}, "pbq": {}}))
    return base


def pbq_fixture(d):
    a, sub_a = candidate("PBQ-0007", "PBQ-0900")
    pdir = d / "pbqs"; pdir.mkdir()
    for p in others("PBQ-0007"):
        (pdir / f"{p['pbq_id']}.json").write_text(json.dumps([p]))
    subs = d / "sub.json"; subs.write_text(json.dumps({"schema_version": 1, "tasks": {}}))
    (d / "s.json").write_text(json.dumps({"batch": "pv9", "target": "pbq_v9.json", "pbqs": [a], "subskills": sub_a}))
    (d / "r.json").write_text(json.dumps({"items": [{"pbq_id": "PBQ-0900", "verdict": "approve"}]}))
    base = d / "baseline.json"
    base.write_text(json.dumps({"schema": 1, "mcq": {}, "pbq": {}}))
    return pdir, subs, base


class UnrootedCheckTests(unittest.TestCase):
    def test_live_bank_has_a_root_for_every_installed_item(self):
        self.assertEqual(cv.unrooted(evidence.load_content_baseline(evidence.BASELINE_PATH), QUESTIONS,
                                     pbq.load_pbqs()), [])

    def test_an_item_missing_from_the_baseline_is_reported(self):
        base = evidence.load_content_baseline(evidence.BASELINE_PATH)
        base = copy.deepcopy(base)
        del base["mcq"]["Q0002"]
        some_pbq = next(iter(base["pbq"]))
        del base["pbq"][some_pbq]
        problems = cv.unrooted(base, QUESTIONS, pbq.load_pbqs())
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(any(p.startswith("Q0002:") for p in problems))
        self.assertTrue(any(p.startswith(f"{some_pbq}:") for p in problems))

    def test_content_baseline_check_reports_unrooted_items(self):
        src = (ROOT / "tools" / "content_baseline.py").read_text(encoding="utf-8")
        self.assertIn("content_versions.unrooted(", src)


class AddRootsTests(unittest.TestCase):
    def test_roots_equal_the_loaded_fingerprints(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "b.json"
            base.write_text(json.dumps({"schema": 1, "mcq": {}, "pbq": {}}))
            q = item()
            data = json.loads(cv.add_roots(base, mcqs=[q]))
            view = cv.loaded_view(q)
            self.assertEqual(data["mcq"]["Q9001"], {"graded": evidence.content_fingerprint(view),
                                                    "display": evidence.display_fingerprint(view)})

    def test_an_existing_root_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "b.json"
            base.write_text(json.dumps({"schema": 1, "mcq": {"Q9001": {"graded": "x", "display": "y"}}, "pbq": {}}))
            with self.assertRaises(ValueError):
                cv.add_roots(base, mcqs=[item()])

    def test_baseline_for_never_mixes_live_and_temp(self):
        with self.assertRaises(ValueError):  # temp content, no explicit baseline
            cv.baseline_for([Path(tempfile.gettempdir()) / "x.json"])
        with self.assertRaises(ValueError):  # temp content recorded in the live baseline
            cv.baseline_for([Path(tempfile.gettempdir()) / "x.json"], evidence.BASELINE_PATH)
        with self.assertRaises(ValueError):  # live content recorded in a temp baseline
            cv.baseline_for([cv.DATA_ROOT / "questions" / "x.json"], Path(tempfile.gettempdir()) / "b.json")
        self.assertEqual(cv.baseline_for([cv.DATA_ROOT / "questions" / "x.json"]), cv.LIVE_BASELINE)


class InstallWritesRootsTests(unittest.TestCase):
    def test_new_items_install_writes_roots_and_later_edits_are_detected(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = mcq_fixture(d)
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"):
                acc, _ = new_items.install(d / "s.json", d / "r.json", baseline_path=base)
            saved = json.loads((d / "domain_5_scenario_v9.json").read_text())
            baseline = json.loads(base.read_text())
            self.assertEqual(set(baseline["mcq"]), {"Q9001"})
            loaded = [cv.loaded_view(q) for q in saved]  # as the loader presents them (the live check uses QUESTIONS)
            self.assertEqual(evidence.revision_integrity(baseline, loaded, [], {}), [])
            edited = copy.deepcopy(saved)
            edited[0]["options"][1] = "Vendor X, because one breach proves a determined attacker"
            self.assertTrue(evidence.revision_integrity(baseline, [cv.loaded_view(q) for q in edited], [], {}),
                            "an unrecorded edit to a newly installed item is detected")

    def test_new_items_install_refuses_a_temp_install_without_an_explicit_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            mcq_fixture(d)
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"):
                with self.assertRaises(ValueError):
                    new_items.install(d / "s.json", d / "r.json")
            self.assertFalse((d / "domain_5_scenario_v9.json").exists())

    def test_new_items_install_rolls_back_the_baseline_when_a_later_write_fails(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base = mcq_fixture(d)
            before = base.read_bytes()
            real = cv.atomic_write

            def failing(path, text):
                if Path(path).name == "m.json":
                    raise OSError("manifest write failed")
                return real(path, text)
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"), \
                    mock.patch.object(cv, "atomic_write", failing):
                with self.assertRaises(OSError):
                    new_items.install(d / "s.json", d / "r.json", baseline_path=base)
            self.assertEqual(base.read_bytes(), before)
            self.assertFalse((d / "domain_5_scenario_v9.json").exists())

    def test_new_pbqs_install_writes_roots(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir, subs, base = pbq_fixture(d)
            with mock.patch.object(new_pbqs, "PBQ_DIR", pdir), mock.patch.object(new_pbqs, "SUBSKILLS", subs), \
                    mock.patch.object(new_pbqs, "MANIFEST", d / "m.json"):
                acc, _ = new_pbqs.install(d / "s.json", d / "r.json", baseline_path=base)
            saved = json.loads((pdir / "pbq_v9.json").read_text())
            baseline = json.loads(base.read_text())
            self.assertEqual(baseline["pbq"], {"PBQ-0900": {"graded": evidence.pbq_fingerprint(saved[0])}})
            self.assertEqual(cv.unrooted(baseline, [], saved), [])

    def test_new_pbqs_install_refuses_a_temp_install_without_an_explicit_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir, subs, _ = pbq_fixture(d)
            with mock.patch.object(new_pbqs, "PBQ_DIR", pdir), mock.patch.object(new_pbqs, "SUBSKILLS", subs), \
                    mock.patch.object(new_pbqs, "MANIFEST", d / "m.json"):
                with self.assertRaises(ValueError):
                    new_pbqs.install(d / "s.json", d / "r.json")
            self.assertFalse((pdir / "pbq_v9.json").exists())

    def test_a_baseline_path_colliding_with_an_output_is_refused(self):
        """Advisory ADV4-03: baseline_path == the bank file (or manifest) must not install items without roots."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            mcq_fixture(d)
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"):
                for collide in (d / "domain_5_scenario_v9.json", d / "m.json"):
                    with self.assertRaises(ValueError):
                        new_items.install(d / "s.json", d / "r.json", baseline_path=collide)
            self.assertFalse((d / "domain_5_scenario_v9.json").exists())
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pdir, subs, _ = pbq_fixture(d)
            with mock.patch.object(new_pbqs, "PBQ_DIR", pdir), mock.patch.object(new_pbqs, "SUBSKILLS", subs), \
                    mock.patch.object(new_pbqs, "MANIFEST", d / "m.json"):
                for collide in (pdir / "pbq_v9.json", subs):
                    with self.assertRaises(ValueError):
                        new_pbqs.install(d / "s.json", d / "r.json", baseline_path=collide)
            self.assertFalse((pdir / "pbq_v9.json").exists())

    def test_adding_tools_use_the_shared_writer(self):
        for name, role in cv.CONTENT_TOOLS.items():
            if role == "adds_items" and name != "mr_install":
                src = (ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8")
                self.assertIn("content_versions.add_roots(", src, name)
                self.assertIn("content_versions.commit(", src, name)
                tree = ast.parse(src)
                writes = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Attribute) and n.func.attr == "write_text"
                          and any(isinstance(a, ast.Name) and a.id in {"target"} for a in [n.func.value])]
                self.assertEqual(writes, [], f"{name}: the item file is written only through content_versions.commit")


if __name__ == "__main__":
    unittest.main()
