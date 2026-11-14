"""Item statistics from a history file (roadmap M9) — read-only; the history path must be given explicitly.

  PYTHONPATH=src python3 tools/item_statistics.py PATH/TO/study_history.json [--min-n 20]

Per assessment item: first-attempt n, proportion correct (p) and sure-correct rate. Flags only with enough data:
  too_hard  p < 0.20 with n >= min_n  (check the key, wording and distractors)
  too_easy  p > 0.95 with n >= min_n  (may be trivial, or cued)
With a single learner, n per item is tiny, so this mostly reports "insufficient data" — that is the honest result.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import history  # noqa: E402
from security_plus_engine.learning import utc_time  # noqa: E402


def item_stats(questions, records, min_n=20):
    by_id = {q.question_id: q for q in questions if q.purpose == "assessment"}
    first = {}
    for r in sorted((r for r in records if isinstance(r, dict) and isinstance(r.get("question_id"), str)
                     and r["question_id"] in by_id
                     and utc_time(r.get("timestamp")) and not r.get("provisional")),
                    key=lambda r: utc_time(r["timestamp"])):
        key = (r.get("learner", "local"), r["question_id"])  # first attempt per learner and item
        first.setdefault(key, r)
    agg = defaultdict(lambda: {"n": 0, "correct": 0, "sure_correct": 0})
    for (_, qid), r in first.items():
        a = agg[qid]
        a["n"] += 1
        a["correct"] += r.get("correct") is True
        a["sure_correct"] += r.get("correct") is True and r.get("confidence") == "sure"
    rows = {}
    for qid, a in agg.items():
        p = a["correct"] / a["n"]
        flag = None
        if a["n"] >= min_n:
            flag = "too_hard" if p < 0.20 else "too_easy" if p > 0.95 else None
        rows[qid] = {**a, "p": round(p, 3), "flag": flag}
    return {"items_with_data": len(rows), "items_with_enough_data": sum(r["n"] >= min_n for r in rows.values()),
            "min_n": min_n, "flags": {q: r for q, r in rows.items() if r["flag"]}, "items": rows}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Item statistics from an explicit history file (read-only).")
    parser.add_argument("history_path")
    parser.add_argument("--min-n", type=int, default=20)
    opts = parser.parse_args()
    if opts.min_n < 1:
        parser.error("--min-n must be at least 1")
    if not Path(opts.history_path).is_file():  # R6: a mistyped path silently produced an empty report
        parser.error(f"history file not found: {opts.history_path}")
    args, min_n = [opts.history_path], opts.min_n
    from security_plus_engine.main import QUESTIONS
    report = item_stats(QUESTIONS, history.load_history(Path(args[0])), min_n)
    print(json.dumps({k: v for k, v in report.items() if k != "items"}, indent=1))
