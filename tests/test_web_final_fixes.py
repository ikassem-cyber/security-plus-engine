"""Final-run web review fixes WA-01..WA-03 (docs/completion/final-run/review-web-app.md).

Service-level checks run everywhere; the AppTest checks need .venv-web. Every path is a temp file; learner data is
never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from security_plus_engine import pbq as pbq_engine, web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
ITEMS = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}


def rule_view(pid="PBQ-0001"):
    view = pbq_engine.public_view(ITEMS[pid], seed="t")
    return view, next(t for t in view["tasks"] if t["kind"] == "rule_table")


class RuleLineParsingTests(unittest.TestCase):
    def test_valid_lines_parse_and_reference_rules_round_trip(self):
        _, task = rule_view()
        ref = next(t for t in ITEMS["PBQ-0001"]["tasks"] if t["kind"] == "rule_table")["reference_solution"]
        fields = ["action"] + task["match_fields"]
        text = "\n".join(" ".join(r[f] for f in fields) for r in ref) + "\n\n"
        rules, problems = ws.parse_rule_lines(task, text)
        self.assertEqual(problems, [])
        self.assertEqual(rules, [{f: r[f] for f in fields} for r in ref])

    def test_malformed_lines_are_reported_not_silently_scored(self):
        _, task = rule_view()
        ref = next(t for t in ITEMS["PBQ-0001"]["tasks"] if t["kind"] == "rule_table")["reference_solution"][0]
        good = " ".join(ref[f] for f in ["action"] + task["match_fields"])
        for text in (good + " EXTRA TOKENS", good.replace(" ", ", "), "garbage line here",
                     good.replace(ref["action"], "permit", 1)):
            with self.subTest(text=text):
                rules, problems = ws.parse_rule_lines(task, text)
                self.assertEqual(len(problems), 1, problems)
                self.assertEqual(rules, [])
        _, problems = ws.parse_rule_lines(task, "\n".join([good] * (task["max_rules"] + 1)))
        self.assertTrue(any("at most" in p for p in problems))


class IncompleteTaskTests(unittest.TestCase):
    def test_partial_answers_are_listed(self):
        view = pbq_engine.public_view(ITEMS["PBQ-0003"], seed="t")
        t1, t2 = view["tasks"]
        first = t1["items"][0]["id"]
        self.assertEqual(ws.incomplete_pbq_tasks(view, {}), ["T1", "T2"])
        self.assertEqual(ws.incomplete_pbq_tasks(view, {"T1": {first: t1["choices"][0]["id"]}}), ["T1", "T2"])
        full = {it["id"]: t1["choices"][0]["id"] for it in t1["items"]}
        self.assertEqual(ws.incomplete_pbq_tasks(view, {"T1": full, "T2": [t2["choices"][0]["id"]]}), [])


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class WebFixPageTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.paths = {"HISTORY_PATH": d / "study_history.json", "PBQ_HISTORY_PATH": d / "pbq_history.json",
                      "MOCK_HISTORY_PATH": d / "mock.json", "MOCK_PROGRESS_PATH": d / "mock_in_progress.json"}
        for name, value in self.paths.items():
            p = patch.object(ws, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def app(self, page):
        at = self.AppTest.from_file(APP, default_timeout=90).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value(page).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def load(self, name):
        p = self.paths[name]
        return json.loads(p.read_text()) if p.exists() else []

    @staticmethod
    def text(at):
        kinds = ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader", "code")
        return "\n".join(str(e.value) for k in kinds for e in getattr(at, k))

    def test_invalid_rule_lines_block_grading_and_saving(self):
        at = self.app("PBQ Practice")
        at.selectbox(key="pbq-choice").set_value("PBQ-0001").run()
        ms = next(w for w in at.multiselect if (w.key or "").startswith("pbq-"))
        ms.set_value([ms.options[0]])
        next(w for w in at.text_area if (w.key or "").startswith("pbq-")).input("garbage line here")
        next(r for r in at.radio if (r.key or "").startswith("pbq-conf-")).set_value("guess")
        at.run()
        self.assertIn("fix these rule lines", self.text(at))
        for c in at.checkbox:
            if (c.key or "").startswith("pbq-incomplete-"):
                c.check()
        next(b for b in at.button if (b.key or "").startswith("pbq-submit-")).click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertIn("Some rule lines are invalid", self.text(at))
        self.assertEqual(self.load("PBQ_HISTORY_PATH"), [])

    def _start_mock(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        return at

    def _shift_start(self, remaining):
        state = json.loads(self.paths["MOCK_PROGRESS_PATH"].read_text())
        minutes = state["form"]["duration_minutes"]
        start = datetime.now(timezone.utc) - timedelta(minutes=minutes) + remaining
        state["started_at"] = start.isoformat()
        self.paths["MOCK_PROGRESS_PATH"].write_text(json.dumps(state))
        return state

    def test_mock_shows_time_left_and_warns_near_the_deadline(self):
        at = self._start_mock()
        self.assertIn("Time left: 1:29:", self.text(at))
        self._shift_start(timedelta(minutes=2))
        at.run()
        self.assertIn("Time left: 0:01:", self.text(at))
        self.assertIn("Less than 5 minutes left", self.text(at))

    def test_expired_mock_says_so_instead_of_silently_dropping_the_answer(self):
        at = self._start_mock()
        state = self._shift_start(timedelta(seconds=-5))  # the deadline passed while the learner was reading
        items = state["form"]["items"]
        if items[0]["kind"] == "mcq":
            next(r for r in at.radio if (r.key or "").endswith("-0-a")).set_value(1)
            next(r for r in at.radio if (r.key or "").endswith("-0-c")).set_value("sure")
        next(b for b in at.button if (b.key or "").endswith("-0-save")).click().run()
        at.run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(len(self.load("MOCK_HISTORY_PATH")), 1)
        self.assertIn("Time expired at", self.text(at))
        self.assertIn("was not counted", self.text(at))
        at.button(key="mock-close").click().run()
        self.assertNotIn("Time expired at", self.text(at))


if __name__ == "__main__":
    unittest.main()
