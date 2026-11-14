"""Install a reviewed mastery-repair batch and record its REVIEWER-assigned evidence levels (2026-11-08).

  PYTHONPATH=src python3 tools/mr_install.py STAGED.json REVIEW.json

Runs tools/new_items.py install (gate + review verdicts), then, for every item that was installed, records the
independent reviewer's `evidence_level` (never the drafter's target) in
docs/completion/mastery-repair/evidence_levels.staged.json. An installed item without a reviewer level is an error.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import new_items  # noqa: E402

LEVELS = {"foundational", "understanding", "application", "advanced"}
EVIDENCE = ROOT / "docs" / "completion" / "mastery-repair" / "evidence_levels.staged.json"
LIVE = ROOT / "src" / "security_plus_engine" / "data" / "evidence_levels.json"


def main(staged_path, review_path):
    accepted, left_out = new_items.install(staged_path, review_path)
    review = json.loads(Path(review_path).read_text(encoding="utf-8"))
    levels = {i["question_id"]: i.get("evidence_level") for i in review["items"]}
    data = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    batch = json.loads(Path(staged_path).read_text(encoding="utf-8"))["batch"]
    for q in accepted:
        lvl = levels.get(q["question_id"])
        if lvl not in LEVELS:
            raise ValueError(f"{q['question_id']}: reviewer gave no valid evidence_level")
        data["items"][q["question_id"]] = {"level": lvl, "reviewer": review.get("reviewer", "independent AI agent"),
                                           "batch": batch, "basis": str(review_path)}
    EVIDENCE.write_text(json.dumps(data, indent=1), encoding="utf-8")
    # FA-01 (final audit): keep the installed engine file in step with the staged ledger once it is live
    if LIVE.exists():
        LIVE.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return accepted, left_out


if __name__ == "__main__":
    acc, out = main(sys.argv[1], sys.argv[2])
    print(f"installed {len(acc)}; left out {out}")
