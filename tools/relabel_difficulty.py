"""Reviewed difficulty relabels for LIVE assessment MCQs (final run; content audit finding CA-10).

  PYTHONPATH=src python3 tools/relabel_difficulty.py candidates OUT.json        # writes the candidate list only
  PYTHONPATH=src python3 tools/relabel_difficulty.py apply REVIEW.json [...]     # applies reviewed relabels

Candidates: assessment items whose label disagrees with measured demand (assessment_demand.classify):
labelled medium but measured recall -> proposed easy; labelled hard but measured recall/understanding -> proposed
medium. A candidate is only a question for a reviewer; nothing changes without a review.

REVIEW.json: {"reviewer", "batch", "items": [{"question_id", "verdict": "relabel" | "keep", "from", "to", "reason"}]}.
apply: changes ONLY items with verdict "relabel" whose live label still equals "from" and whose "to" is one of
easy/medium/hard; keys, text and mapping are never touched. Each file is rewritten in its own detected JSON format
(byte-identical apart from the changed labels) via temp file + os.replace. Every change is appended to
docs/completion/final-run/difficulty-relabels.json with the review path. Historical attempts are not regraded.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
QDIR = ROOT / "src" / "security_plus_engine" / "data" / "questions"
LOG = ROOT / "docs" / "completion" / "final-run" / "difficulty-relabels.json"
PROPOSE = {("medium", "recall"): "easy", ("hard", "recall"): "medium", ("hard", "understanding"): "medium"}
LEVELS = {"easy", "medium", "hard"}


def candidates():
    from security_plus_engine import assessment_demand
    from security_plus_engine.main import QUESTIONS
    out = []
    for q in QUESTIONS:
        if q.purpose != "assessment":
            continue
        demand = assessment_demand.classify(q)[0]
        to = PROPOSE.get((q.difficulty, demand))
        if to:
            out.append({"question_id": q.question_id, "objective_id": q.objective_id, "concept_id": q.concept_id,
                        "from": q.difficulty, "proposed": to, "measured_demand": demand,
                        "question_type": q.question_type, "prompt": q.prompt, "options": list(q.options),
                        "correct_answer": q.correct_answer})
    return out


def _format(raw, data):
    for indent in (1, 2, 4):
        for ascii_ in (True, False):
            text = json.dumps(data, indent=indent, ensure_ascii=ascii_)
            if text in (raw, raw.rstrip("\n")):
                return indent, ascii_, raw.endswith("\n")
    raise ValueError("unrecognised JSON layout; refusing to rewrite")


def _atomic_write(path, text):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        if path.exists():  # keep the live file's permissions (mkstemp creates 0600)
            os.chmod(tmp, path.stat().st_mode & 0o777)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def apply(review_paths, qdir=QDIR, log_path=LOG):
    qdir, log_path = Path(qdir), Path(log_path)
    wanted = {}
    for rp in review_paths:
        review = json.loads(Path(rp).read_text(encoding="utf-8"))
        for v in review["items"]:
            if v.get("verdict") == "relabel" and v.get("to") in LEVELS and v.get("from") in LEVELS \
                    and v["to"] != v["from"]:
                wanted[v["question_id"]] = dict(v, review=str(rp), reviewer=review.get("reviewer"))
    changed, skipped = [], []
    for path in sorted(qdir.glob("*.json")):
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, list):
            continue
        hits = [q for q in data if q.get("question_id") in wanted]
        if not hits:
            continue
        indent, ascii_, newline = _format(raw, data)
        touched = False
        for q in hits:
            v = wanted[q["question_id"]]
            if q.get("purpose", "assessment") != "assessment" or q.get("difficulty") != v["from"]:  # loader default
                skipped.append((q["question_id"], f"purpose {q.get('purpose', 'assessment')!r}, live label {q.get('difficulty')!r}, review from {v['from']!r}"))
                continue
            q["difficulty"] = v["to"]
            touched = True
            changed.append({"question_id": q["question_id"], "file": path.name, "from": v["from"], "to": v["to"],
                            "reason": v.get("reason", ""), "reviewer": v.get("reviewer"), "review": v["review"]})
        if touched:
            _atomic_write(path, json.dumps(data, indent=indent, ensure_ascii=ascii_) + ("\n" if newline else ""))
    found = {c["question_id"] for c in changed} | {s[0] for s in skipped}
    skipped += [(qid, "not found in bank") for qid in sorted(set(wanted) - found)]
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {
        "note": "Reviewed difficulty relabels (tools/relabel_difficulty.py). Keys, text and mappings unchanged.",
        "relabels": []}
    log["relabels"].extend(changed)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(log_path, json.dumps(log, indent=1) + "\n")
    return changed, skipped


if __name__ == "__main__":
    if sys.argv[1] == "candidates":
        items = candidates()
        Path(sys.argv[2]).write_text(json.dumps(items, indent=1), encoding="utf-8")
        print(f"{len(items)} candidates -> {sys.argv[2]}")
    elif sys.argv[1] == "apply":
        done, skip = apply(sys.argv[2:])
        print(f"relabelled {len(done)}; skipped {skip}")
    else:
        raise SystemExit(__doc__)
