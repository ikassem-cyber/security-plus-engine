"""Content backlog report is current and never empties a gap without the underlying content changing."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("content_backlog", ROOT / "tools" / "content_backlog.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class ContentBacklogTests(unittest.TestCase):
    def test_committed_backlog_is_current(self):
        js, md = tool.outputs()
        self.assertEqual(tool.JSON_PATH.read_text(encoding="utf-8"), js, "run: python tools/content_backlog.py")
        self.assertEqual(tool.MD_PATH.read_text(encoding="utf-8"), md, "run: python tools/content_backlog.py")

    def test_backlog_covers_all_objectives_and_known_debt(self):
        data = tool.build()
        objectives = {r["objective_id"] for r in data["backlog"]} - {"unassigned"}
        self.assertEqual(len(objectives), 28)
        self.assertEqual(data["totals"]["unverified_definitions"], 427)  # 580 minus 153 C1 upgrades (B1-B6 after withholdings, + 3 R6 RFC re-check)
        self.assertGreaterEqual(data["totals"]["ambiguous_acronyms"], 34, "every ambiguous/unresolved row is listed")
        self.assertTrue(all("no human/SME review" in r["standing_blockers"] for r in data["backlog"]))
        priorities = [r["priority"] for r in data["backlog"]]
        self.assertEqual(priorities, sorted(priorities, reverse=True))


if __name__ == "__main__":
    unittest.main()
