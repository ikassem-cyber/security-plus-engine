"""Design DIFF-04 (FL-07 guard, 2026-11-12): the Study Release selection pin.

For every synthetic history of the round-14 comparison corpus (written by the production writers; no learner data),
the quiz pages' session plans (four fixed forms x two seeds, a whole-objective plan that also orders already-seen
items, and Sequential Learning's next step) must equal the golden recorded on the pre-refactor tree
(tests/fixtures/diff04_selection_golden.json.gz; re-recorded 2026-11-12 after advisory ADV4-01 added all four
Sequential levels and the saved-current-item re-check; the current tree and the frozen snapshot
snap-pre-pbqapply-20261112 produce identical pins).

If this fails during the evidence refactor, the stage changed what a learner is served: stop and explain it (the owner
said quiz selection and the spacing holds must not change until their purpose is explained). It can also fail after a
legitimate CONTENT change (an installed, retired or re-reviewed item changes the eligible pool): then regenerate the
golden with `tools/diff04_selection_pin.py pin`, check the diff is only that content change, and record why."""
import gzip
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import diff04_selection_pin as pin  # noqa: E402

GOLDEN = ROOT / "tests" / "fixtures" / "diff04_selection_golden.json.gz"


class SelectionPinTests(unittest.TestCase):
    def test_session_plans_match_the_pre_refactor_golden(self):
        golden = json.loads(gzip.decompress(GOLDEN.read_bytes()))
        new = pin.pin(None)
        diffs = pin.compare(golden, new)
        self.assertEqual(diffs[:20], [], f"{len(diffs)} selection differences")

    def test_the_golden_is_not_vacuous(self):
        golden = json.loads(gzip.decompress(GOLDEN.read_bytes()))
        plans = [x for v in golden.values() for k, x in v.items() if isinstance(x, dict) and "items" in x]
        self.assertGreaterEqual(len(golden), 170)
        self.assertGreaterEqual(len(plans), 1700)
        self.assertGreater(sum(i.endswith(":seen") for p in plans for i in p["items"]), 100, "seen-item order pinned")
        self.assertGreater(sum(bool(p["held"]) for p in plans), 1000, "spacing holds pinned")
        seq = [k for v in golden.values() for k in v if k.startswith("sequential/")]
        for level in ("foundational", "understanding", "application", "advanced"):  # advisory ADV4-01
            self.assertGreater(sum(k.endswith("/" + level) for k in seq), 500, level)
        self.assertGreater(sum(k.endswith("/current") for k in seq), 150, "saved current item re-check pinned")


if __name__ == "__main__":
    unittest.main()
