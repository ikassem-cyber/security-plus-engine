"""Coverage matrix: committed report is current; levels never treat a single mention as coverage."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
from pathlib import Path
import unittest

from security_plus_engine import coverage_matrix as cm

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("coverage_matrix_tool", ROOT / "tools" / "coverage_matrix.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def q(difficulty, qtype="scenario", prompt="p"):
    return {"difficulty": difficulty, "question_type": qtype, "prompt": prompt}


class CoverageMatrixTests(unittest.TestCase):
    def test_committed_report_is_current(self):
        js, md = tool.outputs()
        self.assertEqual(tool.JSON_PATH.read_text(encoding="utf-8"), js, "run: python tools/coverage_matrix.py")
        self.assertEqual(tool.MD_PATH.read_text(encoding="utf-8"), md, "run: python tools/coverage_matrix.py")

    def test_levels(self):
        """Levels follow MEASURED demand (assessment_demand), not difficulty/type labels (Phase 3 B6)."""
        self.assertEqual(cm.concept_level([]), "none")
        self.assertEqual(cm.concept_level([q("hard")]), "thin", "one question is never coverage")
        self.assertEqual(cm.concept_level([q("easy"), q("medium", "MCQ")]), "basic")
        a = ("A retailer's partner traffic is blocked after an edge firewall change last night. The change ticket lists "
             "only new rules. Which step should the administrator take FIRST?")
        b = ("An auditor finds interactive weekend logons by a service account on a payroll server. No change was "
             "approved. What should the security team do NEXT?")
        c = ("A hospital's imaging devices cannot be patched before next quarter, must stay reachable by radiology "
             "workstations, and the vendor forbids agents. Budget allows only network changes this month, while an "
             "audit still requires documented risk treatment. Which plan BEST meets every constraint?")
        recall1, recall2 = "Which control MOST directly prevents tailgating?", "What is the purpose of a honeypot?"
        self.assertEqual(cm.concept_level([q("medium", prompt=recall1), q("medium", prompt=recall2)]), "basic",
                         "scenario/medium labels on one-line recall items are not applied coverage")
        self.assertEqual(cm.concept_level([q("easy"), q("medium", prompt=a)]), "basic", "one applied scenario is not enough")
        self.assertEqual(cm.concept_level([q("medium", prompt=a), q("medium", prompt=a)]), "basic", "near-copies do not count twice")
        self.assertEqual(cm.concept_level([q("medium", prompt=a), q("medium", prompt=b)]), "applied")
        self.assertEqual(cm.concept_level([q("medium", prompt=a), q("hard", prompt=b)]), "applied",
                         "deep needs an advanced-demand item beyond two scenarios")
        self.assertEqual(cm.concept_level([q("medium", prompt=a), q("medium", prompt=b), q("hard", prompt=c)]), "deep")
        self.assertEqual(cm.concept_level([q("medium", prompt=a), q("medium", prompt=a), q("hard", prompt=c)]), "applied",
                         "deep needs two OTHER distinct scenarios besides the advanced item")

    def test_distinct_scenarios_ignores_near_copies(self):
        a = "A hospital network team must segment unpatchable infusion pumps from clinical workstations"
        b = "A hospital network team must segment unpatchable infusion pumps from clinical laptops"
        c = "An auditor reviews quarterly access recertification evidence for finance applications"
        self.assertEqual(cm.distinct_scenarios([q("medium", prompt=a), q("medium", prompt=b), q("medium", prompt=c)]), 2)

    def test_full_build_accounts_for_every_item_and_concept(self):
        data = cm.build()
        self.assertEqual(data["summary"]["items"], 797)
        self.assertEqual(data["summary"]["concepts"], 718)
        for item in data["items"]:
            self.assertTrue(item["concept_ids"], item["item_id"])
        self.assertEqual(sum(data["summary"]["concept_levels"].values()), 718)


if __name__ == "__main__":
    unittest.main()
