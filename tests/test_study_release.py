"""Study Release setting (owner approval 2026-11-11; docs/completion/study-release.md). Standard library only.

  * the setting: SPE_STUDY_RELEASE parsing (default ON; only explicit off values turn it off);
  * the sidebar grouping keeps every page name and classifies each page exactly once;
  * isolation: no calculation module imports the setting (only web_app.py, the page-drawing layer, does);
  * computation neutrality: on synthetic learners (all study modes, PBQs, a full and a short mock, revised items,
    repeats) every mastery, readiness, review-schedule, progress, planner, selection and spacing-hold output is
    identical with the setting ON and OFF (two child processes, tests/study_release_probe.py).
Synthetic data only; data/user is never read: the children run in a temporary cwd and SPE_DATA_DIR."""
import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from security_plus_engine import study_release as sr

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "security_plus_engine"


class SettingTests(unittest.TestCase):
    def test_default_is_on(self):
        self.assertTrue(sr.enabled({}))
        self.assertTrue(sr.enabled({sr.ENV_VAR: ""}))

    def test_explicit_off_values(self):
        for value in ("0", "false", "FALSE", "off", "Off", "no", " no "):
            with self.subTest(value=value):
                self.assertFalse(sr.enabled({sr.ENV_VAR: value}))

    def test_on_and_unrecognised_values_stay_on(self):
        for value in ("1", "true", "on", "yes", "maybe", "2"):
            with self.subTest(value=value):
                self.assertTrue(sr.enabled({sr.ENV_VAR: value}))

    def test_reads_the_process_environment_by_default(self):
        old = os.environ.get(sr.ENV_VAR)
        try:
            os.environ[sr.ENV_VAR] = "0"
            self.assertFalse(sr.enabled())
            os.environ[sr.ENV_VAR] = "1"
            self.assertTrue(sr.enabled())
        finally:
            if old is None:
                os.environ.pop(sr.ENV_VAR, None)
            else:
                os.environ[sr.ENV_VAR] = old


class GroupingTests(unittest.TestCase):
    PAGES = ("Dashboard", "Today", "Objective Mastery", "Study", "Sequential Learning", "Objective Test",
             "Domain Test", "Mixed Practice", "Custom Quiz", "Adaptive Session", "Adaptive Quiz", "Spaced Review",
             "PBQ Practice", "Mock Exam", "Readiness", "Progress Analytics", "Readiness Tracker", "Study Planner")

    def web_app_pages(self):
        tree = ast.parse((SRC / "web_app.py").read_text(encoding="utf-8"))
        node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "PAGES")
        return ast.literal_eval(node.value)

    def test_page_names_unchanged(self):
        self.assertEqual(self.web_app_pages(), self.PAGES)

    def test_every_page_classified_once(self):
        self.assertEqual(sorted(sr.RELIABLE_PAGES + sr.EXPERIMENTAL_PAGES), sorted(self.PAGES))
        self.assertFalse(set(sr.RELIABLE_PAGES) & set(sr.EXPERIMENTAL_PAGES))

    def test_owner_classification(self):
        self.assertEqual(set(sr.RELIABLE_PAGES), {"Study", "Sequential Learning", "Objective Test", "Domain Test",
                                                  "Mixed Practice", "Custom Quiz", "PBQ Practice", "Mock Exam"})
        self.assertEqual(set(sr.EXPERIMENTAL_PAGES), {"Dashboard", "Today", "Objective Mastery", "Adaptive Session",
                                                      "Adaptive Quiz", "Spaced Review", "Readiness",
                                                      "Progress Analytics", "Readiness Tracker", "Study Planner"})

    def test_landing_page_is_reliable_study(self):
        """Owner directive 2026-11-12: the Study Release opens on a reliable page (Study), not the Dashboard."""
        self.assertEqual(sr.LANDING_PAGE, "Study")
        self.assertIn(sr.LANDING_PAGE, sr.RELIABLE_PAGES)
        self.assertFalse(sr.is_experimental(sr.LANDING_PAGE))

    def test_sidebar_order_keeps_every_name_reliable_first(self):
        order = sr.sidebar_order(self.PAGES)
        self.assertEqual(sorted(order), sorted(self.PAGES))
        self.assertEqual(order[:len(sr.RELIABLE_PAGES)], tuple(p for p in self.PAGES if p in sr.RELIABLE_PAGES))
        with self.assertRaises(ValueError):
            sr.sidebar_order(self.PAGES + ("New Page",))
        with self.assertRaises(ValueError):
            sr.sidebar_order(self.PAGES[1:])

    def test_labels(self):
        for page in self.PAGES:
            label = sr.sidebar_label(page)
            if page in sr.EXPERIMENTAL_PAGES:
                self.assertEqual(label, page + " (experimental)")
            else:
                self.assertEqual(label, page)
        self.assertIn(sr.TAG, sr.PAGE_BANNER)
        self.assertTrue(sr.embedded_label("X").startswith(f"**{sr.TAG}:** X"))


class IsolationTests(unittest.TestCase):
    def test_only_the_page_layer_reads_the_setting(self):
        """No calculation can depend on the setting: only web_app.py (drawing) and study_release.py mention it."""
        users = sorted(p.name for p in SRC.glob("*.py")
                       if ("study_release" in p.read_text(encoding="utf-8")
                           or sr.ENV_VAR in p.read_text(encoding="utf-8")))
        # 2026-11-12: main.py (the CLI drawing/dispatch layer) prints study_release.cli_banner; checked below
        self.assertEqual(users, ["main.py", "study_release.py", "web_app.py"])

    def test_the_cli_only_prints_the_banner(self):
        """main.py's only uses of the setting module: the import, cli_banner(...) and nothing that feeds a value
        anywhere but print."""
        tree = ast.parse((SRC / "main.py").read_text(encoding="utf-8"))
        uses = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Attribute)
                and isinstance(n.value, ast.Name) and n.value.id == "study_release"]
        self.assertEqual(uses, ["study_release.cli_banner"])
        self.assertNotIn(sr.ENV_VAR, (SRC / "main.py").read_text(encoding="utf-8"))
        tools = [p.name for p in (ROOT / "tools").glob("*.py") if sr.ENV_VAR in p.read_text(encoding="utf-8")]
        self.assertEqual(tools, [])

    def test_study_release_imports_nothing_from_the_engine(self):
        tree = ast.parse((SRC / "study_release.py").read_text(encoding="utf-8"))
        mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(mods, {"os"})


class CliBannerTests(unittest.TestCase):
    def test_experimental_cli_modes_get_the_banner_and_reliable_ones_do_not(self):
        for mode, flag in sr.CLI_EXPERIMENTAL_MODES.items():
            text = sr.cli_banner(mode, {})
            self.assertTrue(text.startswith(sr.TAG) and flag in text, mode)
            self.assertIsNone(sr.cli_banner(mode, {sr.ENV_VAR: "off"}), mode)
        for mode in (None, "study", "lesson", "exercise", "pbq", "mock", "lessons", "coverage", "acronyms"):
            self.assertIsNone(sr.cli_banner(mode, {}), mode)

    def test_the_cli_prints_it_before_an_experimental_mode_only(self):
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT)])}
        env.pop(sr.ENV_VAR, None)
        with tempfile.TemporaryDirectory() as tmp:
            env["SPE_DATA_DIR"] = tmp
            run = lambda *a, **kw: subprocess.run([sys.executable, "-m", "security_plus_engine.main", *a], cwd=tmp,
                                                  env={**env, **kw}, capture_output=True, text=True, timeout=600)
            out = run("--progress")
            self.assertEqual(out.returncode, 0, out.stderr[-2000:])
            self.assertTrue(out.stdout.startswith(sr.TAG), out.stdout[:300])
            self.assertNotIn(sr.TAG, run("--progress", **{sr.ENV_VAR: "0"}).stdout)
            self.assertNotIn(sr.TAG, run("--lessons").stdout)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [])  # nothing written


class ComputationNeutralityTests(unittest.TestCase):
    """The same synthetic learners, computed in two fresh processes, one with the Study Release ON and one OFF."""

    @classmethod
    def setUpClass(cls):
        cls.out = {}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name, value in (("on", "1"), ("off", "0")):
                data, cwd = tmp / f"data-{name}", tmp / f"cwd-{name}"
                data.mkdir()
                cwd.mkdir()
                env = {**os.environ, sr.ENV_VAR: value, "SPE_DATA_DIR": str(data),
                       "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT)])}
                target = tmp / f"{name}.json"
                done = subprocess.run([sys.executable, "-m", "tests.study_release_probe", str(target)], cwd=cwd,
                                      env=env, capture_output=True, text=True, timeout=1800)
                if done.returncode:
                    raise AssertionError(f"probe ({name}) failed:\n{done.stderr[-4000:]}")
                cls.out[name] = json.loads(target.read_text(encoding="utf-8"))
                cls.leftover = sorted(p.name for p in data.iterdir())  # the probe writes nothing to the data dir

    def test_each_child_saw_its_setting(self):
        self.assertIs(self.out["on"]["study_release"], True)
        self.assertIs(self.out["off"]["study_release"], False)

    def test_every_output_identical_on_and_off(self):
        from tests.round14_support import diff
        on, off = self.out["on"]["results"], self.out["off"]["results"]
        self.assertEqual(sorted(on), sorted(off))
        for learner in on:
            self.assertEqual(sorted(on[learner]), sorted(off[learner]))
            for consumer in on[learner]:
                with self.subTest(learner=learner, consumer=consumer):
                    self.assertEqual(diff(on[learner][consumer], off[learner][consumer]), [])

    def test_coverage_of_the_comparison(self):
        """The comparison is not vacuous: several learners, every consumer group, and real (non-empty) outputs."""
        on = self.out["on"]["results"]
        self.assertEqual(set(on), {"empty", "honest", "all_modes", "mock_taker", "revised", "repeater"})
        needed = {"concept_mastery", "readiness", "review_schedule", "due_queue", "progress", "tracker", "study_plan",
                  "adaptive_start", "dashboard", "ws_readiness_report", "ws_tracker_report", "ws_concept_mastery",
                  "ws_review_queue", "planner", "fixed_form_session", "spacing_holds"}
        for learner, row in on.items():
            self.assertLessEqual(needed, set(row), learner)
        for learner in ("honest", "all_modes", "mock_taker", "revised", "repeater"):
            ok = {c for c, (good, _) in on[learner].items() if good}
            self.assertLessEqual(needed, ok, f"{learner}: consumers that raised: {sorted(needed - ok)}")
            self.assertTrue(on[learner]["concept_mastery"][1], f"{learner}: no mastery state computed")
        self.assertTrue(on["mock_taker"]["readiness"][1]["mock_exams"]["count"] >= 2)
        self.assertTrue(on["all_modes"]["ws_review_queue"][1] or on["repeater"]["ws_review_queue"][1])


if __name__ == "__main__":
    unittest.main()
