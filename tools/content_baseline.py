"""Round 13 (owner Q9): write the committed content fingerprint baseline (src/security_plus_engine/data/
content_baseline.json) from the installed bank and PBQs. Run it ONLY after every content change has its row in
data/content_revisions.json: tests/test_round13.RevisionIntegrityTests fails on any change the baseline and the
revision ledger do not account for. Content only; no learner data is read.

Round 14 (A2): writing is REFUSED while the --check integrity check reports a problem, so regenerating the baseline can
never absorb an unrecorded change.

Usage: PYTHONPATH=src python3 tools/content_baseline.py [--check]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import content_versions, evidence, pbq  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="report unrecorded changes; write nothing")
    a = ap.parse_args(argv)
    baseline = evidence.load_content_baseline(evidence.BASELINE_PATH)
    problems = evidence.revision_integrity(baseline, QUESTIONS, pbq.load_pbqs(), evidence.load_content_revisions())
    problems += content_versions.unrooted(baseline, QUESTIONS, pbq.load_pbqs())  # VER-09: every item has a root
    if a.check:
        print("\n".join(problems) or "baseline and revision ledger agree")
        return 1 if problems else 0
    if problems:  # round 14 (A2, investigation #3 §6.3): never absorb an unrecorded change into the baseline
        print("refusing to write the baseline: the integrity check fails (record a revision row documenting each "
              "transition first):\n" + "\n".join(problems))
        return 1
    data = evidence.content_baseline(QUESTIONS, pbq.load_pbqs())
    evidence.BASELINE_PATH.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {evidence.BASELINE_PATH} ({len(data['mcq'])} MCQs, {len(data['pbq'])} PBQs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
