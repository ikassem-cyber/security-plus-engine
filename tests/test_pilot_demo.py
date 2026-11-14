"""tools/pilot_demo.py: synthetic data only; never writes into data/user; output loads in every reader."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pilot_demo  # noqa: E402
from security_plus_engine import history, mastery_v2, pbq, readiness, study_plan  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402


class PilotDemoTests(unittest.TestCase):
    def test_refuses_the_real_learner_directory(self):
        for target in (ROOT / "data" / "user", ROOT / "data" / "user" / "pilot", ROOT / "data"):
            with self.assertRaises(ValueError):
                pilot_demo._check_target(target)

    def test_generates_loadable_synthetic_data(self):
        with tempfile.TemporaryDirectory() as d:
            info = pilot_demo.generate(Path(d) / "pilot", days=3)
            base = Path(info["directory"])
            study = history.load_history(base / "study_history.json")
            pbqs = history.load_history(base / "pbq_history.json")
            mocks = history.load_history(base / "mock_exam_history.json")
            self.assertTrue(study and pbqs and mocks)
            now = datetime.now(timezone.utc)
            readiness.readiness(QUESTIONS, study, pbqs, mocks, {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}, now)
            study_plan.build_plan(QUESTIONS, study, pbqs, pbq.load_pbqs(), now)
            mastery_v2.concept_states(QUESTIONS, study, now, mocks)
            with self.assertRaises(ValueError):
                pilot_demo.generate(base)  # not empty


if __name__ == "__main__":
    unittest.main()
