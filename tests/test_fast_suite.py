"""Fast regression suite (tools/fast_suite.py; owner approval 2026-11-13, requirements 1-6).

Pins: per-file SHA-256 baseline of src/, tests/, tests_e2e/ and tools/ written only after all three full gates pass on
one unchanged tree; filesystem change detection (staged, unstaged, untracked, renamed = delete + add, deleted); a
missing / unreadable / corrupt / unverifiable baseline or an incompletely hashed tree fails closed to the full gates
(never a git-HEAD fallback); the DIFF-04 trigger for evidence, mastery, spaced-review and selection modules; the fast
run never writes the baseline. Synthetic temporary trees only; learner data is never touched."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fast_suite as fs  # noqa: E402

PASS = {"core": {"rc": 0}, "web": {"rc": 0}, "browser": {"rc": 0}}
# the fake gates' default per-test results and the matching expected inventory (ADVS4R-02)
DEFAULT_RESULTS = {"core": {"tests.test_a.A.test_1": ["pass", None], "tests.test_a.A.test_2": ["skip", "needs web venv"],
                            "tests.test_a.A.test_3": ["expected_failure", None]},
                   "web": {"tests.test_web_x.W.test_1": ["pass", None]},
                   "browser": {"tests_e2e.test_x.B.test_1": ["pass", None]}}
DEFAULT_RUNS = {"core": {"tests.test_a.A.test_1": 2}}  # one test id discovered and run twice (an imported class)
DEFAULT_INVENTORY = {"schema": "spe-gate-inventory/1", "gates": {
    g: {"tests": {t: o for t, (o, _) in r.items()}, "permitted_skips": {t: why for t, (o, why) in r.items() if o == "skip"},
        "runs": dict(DEFAULT_RUNS.get(g, {})),
        "tests_run": sum(DEFAULT_RUNS.get(g, {}).get(t, 1) for t, (o, _) in r.items() if not t.startswith("setUp"))}
    for g, r in DEFAULT_RESULTS.items()}, "changes": []}
R4 = "tests.test_modes_repair4.ConsumerPropertyTests.test_every_field_every_invalid_shape"
R5 = "tests.test_modes_repair5.ExhaustivePropertyTests.test_every_field_every_index_every_invalid_shape"

TREE = {
    "src/security_plus_engine/__init__.py": "",
    "src/security_plus_engine/evidence.py": "X = 1\n",
    "src/security_plus_engine/helper.py": "Y = 1\n",
    "src/security_plus_engine/test_sessions.py": "from . import helper\n",
    "src/security_plus_engine/history.py": "from security_plus_engine import evidence\n",
    "src/security_plus_engine/web_service.py": "import security_plus_engine.history\n",
    "src/security_plus_engine/web_app.py": "from security_plus_engine import web_service\n",
    "src/security_plus_engine/isolated.py": "Z = 1\n",
    "src/security_plus_engine/data/q.json": "[]\n",
    "tests/__init__.py": "",
    "tests/test_test_sessions.py": "BY_ID = {}\n",
    "tests/test_modes_repair4.py": "from tests.test_test_sessions import BY_ID\n",
    "tests/test_modes_repair5.py": "import json\n",
    "tests/test_diff04_selection_pin.py": "import json\n",
    "tests/test_other.py": "A = 1\n",
    "tests/fixtures/diff04_selection_golden.json.gz": "golden",
    "tests_e2e/test_x.py": "B = 1\n",
    "tools/diff04_selection_pin.py": "def f():\n    from security_plus_engine import history, test_sessions as ts, web_service as ws\n",
    "tools/other_tool.py": "C = 1\n",
}


class Tree(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="fast-suite-test-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        for rel, text in TREE.items():
            self.write(rel, text)
        self.base_path = self.root / fs.BASELINE
        files, problems = fs.manifest(self.root)
        self.assertEqual(problems, [])
        self.inv_path = self.root / fs.INVENTORY
        fs.write_inventory(DEFAULT_INVENTORY, self.inv_path)
        fs.write_baseline(files, PASS, self.base_path, inventory_sha256=fs.file_sha256(self.inv_path))

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def plan(self):
        return fs.make_plan(self.root, self.base_path)

    def fired_for(self, rel, text="changed = 1\n"):
        self.write(rel, text)
        return self.plan().fired


class ManifestAndDetectionTests(Tree):
    def test_unchanged_tree_runs_fast_with_all_three_excluded(self):
        plan = self.plan()
        self.assertEqual(plan.mode, "fast")
        self.assertEqual(plan.changes, {"modified": [], "added": [], "deleted": []})
        self.assertEqual((plan.fired, sorted(plan.excluded)), ({}, sorted(fs.EXHAUSTIVE)))

    def test_bytecode_caches_are_ignored(self):
        self.write("src/security_plus_engine/__pycache__/evidence.cpython-310.pyc", "x")
        self.write("tests/stray.pyc", "x")
        self.assertEqual(self.plan().changes["added"], [])

    def test_learner_data_and_docs_are_outside_the_manifest(self):
        self.write("data/user/progress.json", "{}")
        self.write("docs/x.md", "x")
        files, _ = fs.manifest(self.root)
        self.assertFalse([p for p in files if p.startswith(("data/", "docs/"))])

    def test_git_staged_unstaged_untracked_renamed_and_deleted_are_all_detected(self):
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(self.root.parent))
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            env.pop(k, None)

        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, env=env, check=True, capture_output=True)
        git("init", "-q")
        git("add", "-A")                       # the baseline tree is in the index (no commit, no HEAD at all)
        self.write("tests/test_other.py", "A = 2\n")
        git("add", "tests/test_other.py")      # staged
        self.write("tools/other_tool.py", "C = 2\n")  # unstaged
        self.write("tests/test_new.py", "N = 1\n")   # untracked
        git("mv", "src/security_plus_engine/isolated.py", "src/security_plus_engine/isolated2.py")  # renamed
        (self.root / "tests_e2e/test_x.py").unlink()  # deleted
        plan = self.plan()
        self.assertEqual(plan.mode, "fast")
        self.assertEqual(plan.changes, {
            "modified": ["tests/test_other.py", "tools/other_tool.py"],
            "added": ["src/security_plus_engine/isolated2.py", "tests/test_new.py"],
            "deleted": ["src/security_plus_engine/isolated.py", "tests_e2e/test_x.py"]})
        whys = plan.fired[fs.DIFF04]
        self.assertTrue(any("new unclassified module isolated2" in w for w in whys), whys)
        self.assertTrue(any("deleted module isolated" in w for w in whys), whys)

    def test_detection_does_not_consult_git(self):
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)
        self.write("tests/test_other.py", "A = 3\n")  # untracked in git, modified against the baseline
        self.assertEqual(self.plan().changes["modified"], ["tests/test_other.py"])


class FailClosedTests(Tree):
    def assert_full(self, fragment):
        plan = self.plan()
        self.assertEqual(plan.mode, "full")
        self.assertTrue(any(fragment in r for r in plan.reasons), plan.reasons)
        self.assertEqual(plan.excluded, [], "a full run excludes nothing")

    def doc(self):
        return json.loads(self.base_path.read_text())

    def save(self, doc):
        self.base_path.write_text(json.dumps(doc))

    def test_missing_baseline(self):
        self.base_path.unlink()
        self.assert_full("baseline missing")

    def test_missing_baseline_in_a_clean_git_tree_still_fails_closed(self):
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(self.root.parent))
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                                     "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=self.root, env=env, check=True, capture_output=True)
        self.base_path.unlink()
        self.assert_full("baseline missing")

    def test_a_deeply_nested_baseline_fails_closed(self):  # ADVS4-06: RecursionError is "unreadable"
        self.base_path.write_text("[" * 100000 + "0" + "]" * 100000)
        self.assert_full("baseline unreadable")
        doc, why = fs.load_baseline(self.base_path)
        self.assertIsNone(doc)

    def test_unreadable_or_corrupt_json(self):
        self.base_path.write_bytes(b"\xff\xfe{")
        self.assert_full("baseline unreadable")
        self.base_path.write_text('{"schema": ')
        self.assert_full("baseline unreadable")

    def test_wrong_schema_or_roots(self):
        doc = self.doc()
        self.save(dict(doc, schema="other/1"))
        self.assert_full("schema")
        self.save(dict(doc, roots=["src", "tests"]))
        self.assert_full("different roots")

    def test_tampered_hash_count_or_digest(self):
        doc = self.doc()
        files = dict(doc["files"])
        files["tests/test_other.py"] = "0" * 64
        self.save(dict(doc, files=files))
        self.assert_full("does not verify")
        self.save(dict(doc, file_count=doc["file_count"] + 1))
        self.assert_full("does not verify")
        self.save(dict(doc, tree_digest="f" * 64))
        self.assert_full("does not verify")

    def test_malformed_entries(self):
        doc = self.doc()
        for key, value in (("../etc/x", "0" * 64), ("data/user/progress.json", "0" * 64), ("tests/a", "XYZ"),
                           ("tests//a", "0" * 64), ("tests", "0" * 64)):
            files = dict(doc["files"], **{key: value})
            self.save(dict(doc, files=files, file_count=len(files), tree_digest=fs.tree_digest(files)))
            self.assert_full("malformed")
        self.save(dict(doc, files={}, file_count=0, tree_digest=fs.tree_digest({})))
        self.assert_full("no file table")

    def test_baseline_without_three_passing_gates(self):
        doc = self.doc()
        for gates in ({"core": {"rc": 0}, "web": {"rc": 0}}, dict(PASS, browser={"rc": 1}), None):
            self.save(dict(doc, verified_by={"gates": gates}))
            self.assert_full("three passing full gates")

    @unittest.skipIf(not hasattr(os, "symlink"), "no symlinks")
    def test_tree_that_cannot_be_hashed_completely(self):
        os.symlink(self.root / "tests/test_other.py", self.root / "tests/link.py")
        self.assert_full("not a regular file: tests/link.py")
        os.unlink(self.root / "tests/link.py")
        shutil.rmtree(self.root / "tests_e2e")
        self.assert_full("root tests_e2e/ is missing")


class Diff04TriggerTests(Tree):
    def test_named_evidence_mastery_review_and_selection_modules_fire(self):
        for mod in ("evidence", "history", "test_sessions"):
            with self.subTest(mod=mod):
                fired = self.fired_for(f"src/security_plus_engine/{mod}.py")
                self.assertIn(fs.DIFF04, fired)
                self.assertTrue(any(f"{mod}.py" in w for w in fired[fs.DIFF04]))
                self.assertNotIn(R4, fired, "the other two have no module trigger (owner-accepted risk)")

    def test_a_module_the_pin_imports_transitively_fires(self):
        fired = self.fired_for("src/security_plus_engine/helper.py")
        self.assertEqual(fired[fs.DIFF04], ["src/security_plus_engine/helper.py: helper is imported (directly or "
                                            "transitively) by the DIFF-04 pin"])

    def test_package_data_and_diff04_own_files_fire(self):
        for rel in ("src/security_plus_engine/data/q.json", "tests/fixtures/diff04_selection_golden.json.gz",
                    "tools/diff04_selection_pin.py", "tests/test_diff04_selection_pin.py",
                    "src/security_plus_engine/__init__.py"):
            with self.subTest(rel=rel):
                self.assertIn(fs.DIFF04, self.fired_for(rel, "x = 2\n"))
                self.write(rel, TREE[rel])

    def test_unrelated_changes_do_not_fire(self):
        for rel in ("src/security_plus_engine/web_app.py", "src/security_plus_engine/isolated.py",
                    "tests/test_other.py", "tools/other_tool.py", "tests_e2e/test_x.py"):
            with self.subTest(rel=rel):
                self.write(rel, "q = 9\n")
                plan = self.plan()
                self.assertEqual((plan.fired, len(plan.excluded)), ({}, 3))
                self.write(rel, TREE[rel])

    def test_unparseable_import_graph_makes_every_source_change_fire(self):
        self.write("src/security_plus_engine/test_sessions.py", "def broken(:\n")
        fired = self.fired_for("src/security_plus_engine/web_app.py")
        self.assertTrue(any("import graph could not be computed" in w for w in fired[fs.DIFF04]), fired)

    def test_other_exhaustive_tests_return_when_their_own_module_or_helper_changes(self):
        fired = self.fired_for("tests/test_test_sessions.py", "BY_ID = {1: 2}\n")
        self.assertEqual(set(fired), {R4})
        fired = self.fired_for("tests/test_modes_repair5.py", "import os\n")
        self.assertEqual(set(fired), {R4, R5})
        self.assertNotIn(R5, self.plan().excluded)


def frozen_root(cmd):
    """The frozen copy a gate command runs against: its PYTHONPATH=<copy>/src prefix (ADVS4-05)."""
    entry = next((a for a in cmd if isinstance(a, str) and a.startswith("PYTHONPATH=")), None)
    return Path(entry.split("=", 1)[1].split(os.pathsep)[0]).parent if entry else None


def results_path(cmd):
    """Where a gate command writes its per-test results (`--results P`, or SPE_GATE_RESULTS=P for the browser)."""
    for i, a in enumerate(cmd):
        if a == "--results":
            return Path(cmd[i + 1])
        if isinstance(a, str) and a.startswith("SPE_GATE_RESULTS="):
            return Path(a.split("=", 1)[1])
    return None


class GatesRecordBaselineTests(Tree):
    def run_gates(self, rcs, during=None, probe=None, results=None, accept=None, write_results=True, runs=None,
                  doc_extra=None):
        calls, self.seen = [], []
        results = results or DEFAULT_RESULTS
        runs = DEFAULT_RUNS if runs is None else runs

        def runner(cmd, log, limit, cwd):
            name = Path(log).stem.replace("gate_", "")
            calls.append(Path(log).stem)
            snap = frozen_root(cmd)
            self.seen.append((snap, fs.manifest(snap)[0] if snap else None, list(cmd)))
            Path(log).write_text("Ran 1 test in 0.0s\nOK\n")
            out_path = results_path(cmd)
            if write_results and out_path is not None:
                tests = [{"id": t, "outcome": o, "reason": why,  # a class-level skip never starts a test: 0 runs
                          "runs": 0 if t.startswith("setUp") else runs.get(name, {}).get(t, 1)}
                         for t, (o, why) in results[name].items()]
                total = sum(x["runs"] for x in tests if not x["id"].startswith("setUp"))
                doc = {"schema": fs.RESULTS_SCHEMA, "tests": tests, "tests_run": total, "successful": True}
                doc.update((doc_extra or {}).get(name, {}))
                out_path.write_text(json.dumps(doc))
            if during:
                during(len(calls), snap)
            return rcs.pop(0)
        out = []
        rc = fs.gates(self.root, self.root / "logs", runner, self.base_path, out.append,
                      probe=probe or (lambda snap: None), inventory_path=self.inv_path, accept_inventory=accept)
        return rc, calls, out

    # ---- ADVS4R-02: gate completeness (test inventory and skip classification)
    def results_with(self, gate, **changes):
        r = json.loads(json.dumps(DEFAULT_RESULTS))
        r[gate] = changes.pop("replace", r[gate])
        for t, v in changes.get("set", {}).items():
            r[gate][t] = v
        for t in changes.get("drop", ()):
            r[gate].pop(t)
        return r

    def assert_refused(self, fragment, **kw):
        before = (self.base_path.read_bytes(), self.inv_path.read_bytes())
        rc, calls, out = self.run_gates([0, 0, 0], **kw)
        self.assertNotEqual(rc, 0, out)
        self.assertEqual((self.base_path.read_bytes(), self.inv_path.read_bytes()), before)
        self.assertTrue(any(fragment in line for line in out), out)
        return calls

    def test_a_gate_that_executes_zero_tests_fails(self):
        skipped = {"setUpClass (tests_e2e.test_x.B)": ["skip", "playwright is not installed in this interpreter"]}
        self.assert_refused("executed zero tests", results=self.results_with("browser", replace=skipped))

    def test_any_browser_skip_fails_even_with_an_accepted_inventory_change(self):
        r = self.results_with("browser", set={"tests_e2e.test_x.B.test_2": ["skip", "chromium could not launch"]})
        self.assert_refused("browser gate permits no skips", results=r)
        self.assert_refused("browser gate permits no skips", results=r, accept="trying to accept a browser skip")

    def test_a_missing_or_added_test_fails(self):
        self.assert_refused("missing tests.test_a.A.test_1", results=self.results_with("core", drop=["tests.test_a.A.test_1"]))
        self.assert_refused("added tests.test_a.A.test_9",
                            results=self.results_with("core", set={"tests.test_a.A.test_9": ["pass", None]}))

    def test_a_reduced_or_changed_test_count_fails(self):
        """Test counts, not only ids: a test id that runs twice (a class imported into a second module) losing one
        run keeps every id but lowers the count."""
        self.assert_refused("test count changed", runs={})
        self.assert_refused("test count changed", runs={"core": {"tests.test_a.A.test_1": 3}})

    def test_an_unpermitted_or_changed_skip_fails(self):
        self.assert_refused("skip not permitted", results=self.results_with(
            "core", set={"tests.test_a.A.test_1": ["skip", "something broke"]}))
        self.assert_refused("skip reason changed", results=self.results_with(
            "core", set={"tests.test_a.A.test_2": ["skip", "a different reason"]}))

    def test_a_failure_error_or_missing_results_fails(self):
        for outcome in ("failure", "error", "unexpected_success"):
            with self.subTest(outcome=outcome):
                self.assert_refused("did not pass", results=self.results_with(
                    "web", set={"tests.test_web_x.W.test_1": [outcome, None]}))
        self.assert_refused("no per-test results", write_results=False)

    # ---- ADVS4S-03: absolute rules the acceptance flag can never override
    def test_unsuccessful_zero_run_or_zero_start_results_fail_even_when_accepting(self):
        never = {"browser": {"tests_e2e.never.N.test": ["pass", None]}}
        cases = {"run was not successful": dict(doc_extra={"web": {"successful": False}}),
                 "run was not successful (missing flag)": dict(doc_extra={"web": {"successful": None}}),
                 "executed zero tests": dict(results=self.results_with("browser", replace=never["browser"]),
                                             runs={**DEFAULT_RUNS, "browser": {"tests_e2e.never.N.test": 0}}),
                 "unknown outcome": dict(results=self.results_with("core", set={"tests.test_a.A.test_1": ["passed", None]}))}
        for fragment, kw in cases.items():
            for accept in (None, "trying to accept it"):
                with self.subTest(case=fragment, accept=accept):
                    self.assert_refused(fragment.split(" (")[0], accept=accept, **kw)

    def test_a_pass_record_with_zero_starts_fails_even_when_accepting(self):
        r = self.results_with("core", set={"tests.test_a.A.test_4": ["pass", None]})
        runs = {"core": {"tests.test_a.A.test_1": 2, "tests.test_a.A.test_4": 0}}
        for accept in (None, "trying to accept it"):
            with self.subTest(accept=accept):
                self.assert_refused("never started", results=r, runs=runs, accept=accept)

    # ---- ADVS4S-01 boundary: no ACCIDENTAL stale-result acceptance
    def test_a_leftover_results_file_is_never_read(self):
        logs = self.root / "logs"
        logs.mkdir(exist_ok=True)
        for name in ("core", "web", "browser"):  # an earlier (or interrupted) run's passing results in the log dir
            (logs / f"{name}.results.json").write_text(json.dumps({"schema": fs.RESULTS_SCHEMA, "successful": True,
                "tests_run": 1, "tests": [{"id": "t", "outcome": "pass", "reason": None, "runs": 1}]}))
        self.assert_refused("no per-test results", write_results=False)

    def test_an_overlapping_run_sharing_the_log_dir_cannot_supply_results(self):
        """Two `gates` runs started with the same --log-dir: the other run's results file in that directory is never
        read; each run reads only its own private results directory."""
        logs = self.root / "logs"

        def other_run_writes(n, snap):
            for name in ("core", "web", "browser"):
                tests = [{"id": t, "outcome": o, "reason": why, "runs": 0 if t.startswith("setUp") else
                          DEFAULT_RUNS.get(name, {}).get(t, 1)} for t, (o, why) in DEFAULT_RESULTS[name].items()]
                (logs / f"{name}.results.json").write_text(json.dumps({"schema": fs.RESULTS_SCHEMA, "successful": True,
                    "tests": tests, "tests_run": sum(x["runs"] for x in tests)}))
        self.assert_refused("no per-test results", write_results=False, during=other_run_writes)
        for _, _, cmd in self.seen:
            self.assertNotEqual(results_path(cmd).parent.resolve(), logs.resolve(), "results go to a private dir")

    def test_results_are_kept_in_the_log_dir_as_evidence(self):
        rc, _, out = self.run_gates([0, 0, 0])
        self.assertEqual(rc, 0, out)
        for name in ("core", "web", "browser"):
            self.assertIsNotNone(fs.read_results(self.root / "logs" / f"{name}.results.json"), name)

    def test_the_documented_inventory_passes(self):
        rc, calls, out = self.run_gates([0, 0, 0])
        self.assertEqual(rc, 0, out)
        doc, why = fs.load_baseline(self.base_path)
        self.assertIsNone(why)
        self.assertEqual(doc["verified_by"]["inventory_sha256"], fs.file_sha256(self.inv_path))

    def test_an_inventory_change_needs_an_explicit_reason_and_is_logged(self):
        r = self.results_with("core", set={"tests.test_a.A.test_9": ["pass", None]}, drop=["tests.test_a.A.test_1"])
        self.assert_refused("added tests.test_a.A.test_9", results=r)
        rc, _, out = self.run_gates([0, 0, 0], results=r, accept="new test 9 replaces test 1 (renamed)")
        self.assertEqual(rc, 0, out)
        inv = json.loads(self.inv_path.read_text())
        self.assertIn("tests.test_a.A.test_9", inv["gates"]["core"]["tests"])
        self.assertNotIn("tests.test_a.A.test_1", inv["gates"]["core"]["tests"])
        change = inv["changes"][-1]
        self.assertEqual(change["reason"], "new test 9 replaces test 1 (renamed)")
        self.assertEqual(change["gates"]["core"]["added"], ["tests.test_a.A.test_9"])
        self.assertEqual(change["gates"]["core"]["removed"], ["tests.test_a.A.test_1"])
        self.assertEqual(json.loads(self.base_path.read_text())["verified_by"]["inventory_sha256"],
                         fs.file_sha256(self.inv_path))
        with self.assertRaises(ValueError):
            fs.gates(self.root, self.root / "logs", lambda *a: 0, self.base_path, lambda *_: None,
                     probe=lambda s: None, inventory_path=self.inv_path, accept_inventory="  ")

    def test_a_hand_edited_or_missing_inventory_fails(self):
        inv = json.loads(self.inv_path.read_text())
        inv["gates"]["core"]["permitted_skips"]["tests.test_a.A.test_1"] = "quietly allowed"
        self.inv_path.write_text(json.dumps(inv))
        self.assert_refused("inventory does not match the verified baseline")
        self.inv_path.unlink()
        rc, _, out = self.run_gates([0, 0, 0])
        self.assertNotEqual(rc, 0)
        self.assertTrue(any("no expected test inventory" in line for line in out), out)

    def test_all_three_pass_on_an_unchanged_tree_updates_the_baseline(self):
        self.write("tests/test_other.py", "A = 5\n")
        self.assertEqual(self.plan().changes["modified"], ["tests/test_other.py"])
        rc, calls, out = self.run_gates([0, 0, 0])
        self.assertEqual((rc, calls), (0, ["gate_core", "gate_web", "gate_browser"]))
        doc, why = fs.load_baseline(self.base_path)
        self.assertIsNone(why)
        self.assertEqual(set(doc["verified_by"]["gates"]), {"core", "web", "browser"})
        self.assertEqual(self.plan().changes["modified"], [], "the new baseline is the verified tree")

    def test_a_failed_gate_leaves_the_previous_baseline_byte_identical(self):
        before = self.base_path.read_bytes()
        self.write("tests/test_other.py", "A = 6\n")
        for rcs, ran in (([1], 1), ([0, 1], 2), ([0, 0, 124], 3)):
            rc, calls, out = self.run_gates(list(rcs))
            self.assertNotEqual(rc, 0)
            self.assertEqual(len(calls), ran, "stops at the first failure")
            self.assertEqual(self.base_path.read_bytes(), before)
            self.assertIn("NOT updated", out[-1])

    def test_a_tree_change_during_the_run_blocks_the_update(self):
        before = self.base_path.read_bytes()
        rc, _, out = self.run_gates([0, 0, 0], during=lambda n, snap: n == 1 and self.write(
            "src/security_plus_engine/evidence.py", "X=2"))
        self.assertNotEqual(rc, 0)
        self.assertEqual(self.base_path.read_bytes(), before)
        self.assertIn("tree changed during the run", out[-1])

    # ---- ADVS4-05: every gate runs against ONE frozen copy; that verified copy is what the baseline records
    def test_every_gate_runs_against_one_frozen_copy_not_the_live_tree(self):
        tree_a = fs.manifest(self.root)[0]
        rel = "src/security_plus_engine/evidence.py"

        def edit_then_revert(n, snap):  # the reviewer's counterexample: B during core, A again afterwards
            self.write(rel, "X = 'B'\n" if n == 1 else TREE[rel])
        rc, calls, out = self.run_gates([0, 0, 0], during=edit_then_revert)
        self.assertEqual((rc, calls), (0, ["gate_core", "gate_web", "gate_browser"]), out)
        snaps = {s for s, _, _ in self.seen}
        self.assertEqual(len(snaps), 1, "one frozen copy for all three gates")
        snap = snaps.pop()
        self.assertIsNotNone(snap)
        self.assertNotEqual(snap.resolve(), self.root.resolve())
        self.assertEqual([m for _, m, _ in self.seen], [tree_a] * 3, "every gate saw tree A, never B")
        for _, _, cmd in self.seen:
            self.assertIn("PYTHONDONTWRITEBYTECODE=1", cmd)
            outputs = {str(results_path(cmd)), f"SPE_GATE_RESULTS={results_path(cmd)}"}  # the log dir (outputs only)
            self.assertFalse(any(str(self.root) == a or a.startswith(str(self.root) + os.sep)
                                 for a in cmd if isinstance(a, str) and not a.startswith("PYTHONPATH=")
                                 and a not in outputs),
                             "commands execute the frozen copy, not the live tree")
        doc, why = fs.load_baseline(self.base_path)
        self.assertIsNone(why)
        self.assertEqual(doc["files"], tree_a)
        self.assertFalse(snap.exists(), "the frozen copy is removed afterwards")

    def test_the_frozen_copy_is_read_only_and_a_change_to_it_blocks_the_update(self):
        before = self.base_path.read_bytes()
        writable = []

        def tamper(n, snap):
            target = snap / "src/security_plus_engine/evidence.py"
            writable.append(os.access(target, os.W_OK))
            if n == 2:
                os.chmod(target, 0o644)
                target.write_text("X = 'tampered'\n")
        rc, _, out = self.run_gates([0, 0, 0], during=tamper)
        self.assertNotEqual(rc, 0)
        self.assertEqual(writable[0], False, "copied files are read-only")
        self.assertEqual(self.base_path.read_bytes(), before)
        self.assertIn("frozen copy changed during the run", out[-1])

    def test_import_provenance_is_checked_before_any_gate(self):
        before = self.base_path.read_bytes()
        rc, calls, out = self.run_gates([0, 0, 0], probe=lambda snap: "security_plus_engine resolves outside the copy")
        self.assertNotEqual(rc, 0)
        self.assertEqual(calls, [])
        self.assertEqual(self.base_path.read_bytes(), before)
        self.assertIn("NOT updated", out[-1])

    def test_the_default_probe_requires_the_package_from_the_copy(self):
        snap = Path(tempfile.mkdtemp(prefix="fast-suite-probe-"))
        self.addCleanup(shutil.rmtree, snap, True)
        self.assertIsNotNone(fs.import_probe(snap, interpreters=[sys.executable]), "no package in the copy")
        (snap / "src/security_plus_engine").mkdir(parents=True)
        (snap / "src/security_plus_engine/__init__.py").write_text("")
        self.assertIsNone(fs.import_probe(snap, interpreters=[sys.executable]))

    def test_the_frozen_copy_holds_the_roots_and_links_the_rest(self):
        self.write("docs/readme.md", "docs\n")
        snap = Path(tempfile.mkdtemp(prefix="fast-suite-freeze-")) / "copy"
        self.addCleanup(shutil.rmtree, snap.parent, True)
        files = fs.freeze(self.root, snap)
        self.assertEqual(files, fs.manifest(self.root)[0])
        for top in fs.ROOTS:
            self.assertFalse((snap / top).is_symlink(), top)
        self.assertTrue((snap / "docs").is_symlink())
        self.assertFalse((snap / ".git").exists())
        fs.thaw(snap)

    def test_the_fast_run_never_writes_the_baseline(self):
        before = self.base_path.read_bytes()
        self.write("tests/test_other.py", "A = 7\n")
        seen = []
        rc = fs.fast(self.plan(), self.root, self.root / "logs", 60,
                     lambda cmd, log, limit, cwd: seen.append(cmd) or 0, out=lambda *_: None)
        self.assertEqual(rc, 0)
        self.assertEqual(self.base_path.read_bytes(), before)
        self.assertEqual(sorted(seen[0][i + 1] for i, a in enumerate(seen[0]) if a == "--exclude"),
                         sorted(fs.EXHAUSTIVE))


class ChildRunnerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="fast-suite-exec-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "tests").mkdir()
        (self.root / "tests/__init__.py").write_text("")
        (self.root / "tests/test_a.py").write_text(textwrap.dedent("""
            import unittest
            class T(unittest.TestCase):
                def test_kept(self): pass
                def test_dropped(self): self.fail("must have been excluded")
            """))

    def child(self, *exclude):
        cmd = [sys.executable, str(ROOT / "tools/fast_suite.py"), "_exec", "--root", str(self.root)]
        for x in exclude:
            cmd += ["--exclude", x]
        with tempfile.TemporaryDirectory() as cwd:
            return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)

    def test_excluded_ids_are_dropped_and_reported(self):
        res = self.child("tests.test_a.T.test_dropped")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("SELECTED 1 of 2 discovered tests; excluded 1", res.stdout)
        self.assertNotEqual(self.child().returncode, 0, "without the exclusion the failing test runs")

    def test_a_stale_exclusion_fails_closed(self):
        res = self.child("tests.test_a.T.test_renamed_away")
        self.assertEqual(res.returncode, fs.STALE_RC)
        self.assertIn("STALE exclusion", res.stdout)

    def test_runner_timeout_is_bounded_and_kills_the_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            start = time.monotonic()
            rc = fs.run_logged([sys.executable, "-c", "import time; time.sleep(60)"], Path(tmp) / "x.log", 1, tmp)
            self.assertEqual(rc, 124)
            self.assertLess(time.monotonic() - start, 30)
            self.assertIn("TIMED OUT", (Path(tmp) / "x.log").read_text())


class RealRepositoryTests(unittest.TestCase):
    def test_the_gate_runner_records_every_outcome(self):
        """`_gate` runs the whole discovered suite (no filtering) and records each test's outcome and skip reason,
        including class-level skips; its exit status is unittest's."""
        d = Path(tempfile.mkdtemp(prefix="fast-suite-gate-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "tests").mkdir()
        (d / "tests/__init__.py").write_text("")
        (d / "tests/test_mix.py").write_text(textwrap.dedent('''
            import unittest
            class M(unittest.TestCase):
                def test_ok(self): pass
                @unittest.skip("documented reason")
                def test_skip(self): pass
                @unittest.expectedFailure
                def test_xfail(self): self.fail()
            class K(unittest.TestCase):
                @classmethod
                def setUpClass(cls): raise unittest.SkipTest("whole class")
                def test_never(self): pass
            '''))
        out = d / "r.json"
        rc = subprocess.run([sys.executable, str(ROOT / "tools/fast_suite.py"), "_gate", "--start", str(d / "tests"),
                             "--top", str(d), "--results", str(out)], cwd=tempfile.gettempdir(),
                            capture_output=True, text=True).returncode
        self.assertEqual(rc, 0)
        got = {t["id"]: (t["outcome"], t["reason"]) for t in json.loads(out.read_text())["tests"]}
        self.assertEqual(got["tests.test_mix.M.test_ok"], ("pass", None))
        self.assertEqual(got["tests.test_mix.M.test_skip"], ("skip", "documented reason"))
        self.assertEqual(got["tests.test_mix.M.test_xfail"], ("expected_failure", None))
        self.assertEqual(got["setUpClass (tests.test_mix.K)"], ("skip", "whole class"))
        doc = json.loads(out.read_text())
        self.assertEqual(doc["tests_run"], 3)
        self.assertEqual({t["id"]: t["runs"] for t in doc["tests"]}["tests.test_mix.M.test_ok"], 1)
        (d / "tests/test_bad.py").write_text("import unittest\nclass F(unittest.TestCase):\n    def test_f(self): self.fail()\n")
        rc = subprocess.run([sys.executable, str(ROOT / "tools/fast_suite.py"), "_gate", "--start", str(d / "tests"),
                             "--top", str(d), "--results", str(out)], cwd=tempfile.gettempdir(),
                            capture_output=True, text=True).returncode
        self.assertNotEqual(rc, 0)
        self.assertEqual({t["id"]: t["outcome"] for t in json.loads(out.read_text())["tests"]}["tests.test_bad.F.test_f"],
                         "failure")

    def test_a_skipped_subtest_is_recorded_separately_and_its_parent_still_counts(self):
        """ADVS4S-04: unittest reports a skipped subTest on the subtest object and never calls addSuccess for the
        parent; the runner records the parent's execution and the subtest skip separately."""
        d = Path(tempfile.mkdtemp(prefix="fast-suite-sub-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "tests").mkdir()
        (d / "tests/__init__.py").write_text("")
        (d / "tests/test_sub.py").write_text(textwrap.dedent('''
            import unittest
            class M(unittest.TestCase):
                def test_mixed(self):
                    with self.subTest(part=1):
                        self.skipTest("permitted reason")
                    with self.subTest(part=2):
                        self.assertTrue(True)
            '''))
        out = d / "r.json"
        rc = subprocess.run([sys.executable, str(ROOT / "tools/fast_suite.py"), "_gate", "--start", str(d / "tests"),
                             "--top", str(d), "--results", str(out)], cwd=tempfile.gettempdir(),
                            capture_output=True, text=True).returncode
        self.assertEqual(rc, 0)
        obs = fs.read_results(out)
        self.assertIsNotNone(obs, "the runner's own valid results file is accepted")
        self.assertEqual(obs["tests.test_sub.M.test_mixed"], ("pass", None))
        self.assertEqual((obs.tests_run, obs.runs["tests.test_sub.M.test_mixed"]), (1, 1))
        key = "tests.test_sub.M.test_mixed (part=1)"
        self.assertEqual(obs.subtest_skips, {key: "permitted reason"})
        inv = fs.inventory_from({"core": obs})["core"]
        self.assertEqual(inv["permitted_subtest_skips"], {key: "permitted reason"})
        self.assertEqual(fs.check_gate("core", obs, inv), [])
        self.assertTrue(any("subtest skip not permitted" in p for p in fs.check_gate(
            "core", obs, dict(inv, permitted_subtest_skips={}))))
        self.assertTrue(any("permits no skips" in p for p in fs.check_gate("browser", obs, None)))

    def test_the_three_exclusions_name_real_tests(self):
        for tid in fs.EXHAUSTIVE:
            with self.subTest(tid=tid):
                suite = unittest.defaultTestLoader.loadTestsFromName(tid)
                self.assertEqual([t.id() for t in suite], [tid])
                self.assertTrue((ROOT / fs.EXHAUSTIVE[tid]).is_file())

    def test_named_families_are_real_modules_and_the_real_closure_is_sane(self):
        pkg = {p.stem for p in (ROOT / fs.PKG).glob("*.py")}
        self.assertEqual(fs.DIFF04_FAMILIES - pkg, set())
        closure = fs.import_closure(ROOT)
        self.assertTrue({"history", "test_sessions", "web_service", "evidence", "mastery"} <= closure, closure)
        self.assertNotIn("web_app", closure)

    def test_gate_commands_are_the_full_unfiltered_suites(self):
        res = Path("/r")
        cmds = {name: cmd for name, cmd, _ in fs.gate_commands(ROOT, res)}
        tool = str(ROOT / "tools" / "fast_suite.py")
        self.assertEqual(cmds["core"][1:], [tool, "_gate", "--start", str(ROOT / "tests"), "--top", str(ROOT),
                                            "--results", str(res / "core.results.json")])
        self.assertEqual(cmds["web"][1:], [tool, "_gate", "--start", str(ROOT / "tests"), "--top", str(ROOT),
                                           "--results", str(res / "web.results.json"), "-p", "test_web*.py"])
        self.assertEqual(cmds["browser"], ["env", f"SPE_GATE_RESULTS={res / 'browser.results.json'}", "bash",
                                           str(ROOT / "tools/run_e2e.sh")])
        for cmd in cmds.values():
            self.assertFalse({"_exec", "--exclude", "-k"} & set(cmd), "no filtering")
        script = (ROOT / "tools/run_e2e.sh").read_text()
        self.assertIn('_gate --start "$REPO/tests_e2e" --top "$REPO" --results "$SPE_GATE_RESULTS"', script)
        self.assertEqual((fs.CORE_LIMIT, fs.WEB_LIMIT, fs.E2E_LIMIT), (9000, 3600, 3600))


if __name__ == "__main__":
    unittest.main()
