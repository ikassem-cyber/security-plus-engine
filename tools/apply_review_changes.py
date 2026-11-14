"""Apply reviewer-proposed MCQ changes safely (QA tooling; never touches data/user/).

Usage: python tools/apply_review_changes.py REVIEW.json [REVIEW.json ...] [--dry-run]

Each review file is a JSON array of {"question_id", "key_correct", "key_problem", "changes": {...}}.
Rules enforced (a violating item is skipped and reported, never partially applied):
  * only options, option_explanations, explanation, selection_explanation and difficulty may change;
  * question_id, correct_answer, objective and concept never change;
  * the keyed option's text must stay identical unless --allow-key-text QID is given for that item
    (used only after a human/agent decision on a reported key problem);
  * items reporting key_correct=false or a key_problem are held for manual decision;
  * four distinct nonempty options and four explanations, the keyed one starting "Correct.".
Prints a log line per item. The review files themselves are the evidence record.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src" / "security_plus_engine" / "data" / "questions"
ALLOWED = {"options", "option_explanations", "explanation", "selection_explanation", "difficulty"}
DIFFICULTIES = {"foundational", "easy", "medium", "hard"}


def load_bank():
    files = {}
    index = {}
    for path in sorted(QDIR.glob("domain_*.json")):
        raw = path.read_text(encoding="utf-8")
        records = json.loads(raw)
        files[path] = (raw, records)
        for record in records:
            index[record["question_id"]] = (path, record)
    return files, index


def norm(text):
    """Comparison ignoring trailing punctuation and surrounding space."""
    return text.strip().rstrip(".")


def problems(record, changes, allow_key_text, allowed_unexplained=()):
    errors = []
    if set(changes) - ALLOWED:
        errors.append(f"disallowed fields {sorted(set(changes) - ALLOWED)}")
    options = changes.get("options", record["options"])
    reasons = changes.get("option_explanations", record.get("option_explanations", []))
    key = record["correct_answer"] - 1
    if len(options) != 4 or len(set(options)) != 4 or not all(isinstance(o, str) and o.strip() for o in options):
        errors.append("options must be four distinct nonempty strings")
    elif norm(options[key]) != norm(record["options"][key]) and not allow_key_text:
        errors.append("keyed option text changed")
    if len(reasons) != 4 or not all(isinstance(r, str) and r.strip() for r in reasons):
        errors.append("need four option explanations")
    elif record.get("option_explanations", [""] * 4)[key].startswith("Correct") and not reasons[key].startswith("Correct"):
        errors.append("keyed explanation must start with 'Correct'")  # only where the item already used the prefix
    if "options" in changes and "option_explanations" not in changes:
        changed = [i for i in range(4) if norm(options[i]) != norm(record["options"][i])
                   and i not in allowed_unexplained]
        if changed:
            errors.append(f"options {changed} changed without updated explanations")
    if "difficulty" in changes and changes["difficulty"] not in DIFFICULTIES:
        errors.append("invalid difficulty")
    for field in ("explanation", "selection_explanation"):
        if field in changes and (not isinstance(changes[field], str) or not changes[field].strip()):
            errors.append(f"{field} must be nonempty")
    return errors


def main(argv):
    dry = "--dry-run" in argv
    allow = set()
    paths = []
    args = iter(argv)
    for a in args:
        if a == "--allow-key-text":
            allow.add(next(args))
        elif a != "--dry-run":
            paths.append(a)
    files, index = load_bank()
    applied, held, skipped, unchanged = [], [], [], []
    for review_path in paths:
        for row in json.loads(Path(review_path).read_text(encoding="utf-8")):
            qid = row["question_id"]
            if qid not in index:
                skipped.append((qid, "unknown question"))
                continue
            path, record = index[qid]
            changes = row.get("changes") or {}
            if (row.get("key_correct") is False or row.get("key_problem")) and qid not in allow:
                held.append((qid, row.get("key_problem")))
                continue
            if not changes:
                unchanged.append(qid)
                continue
            errors = problems(record, changes, qid in allow)
            if errors:
                skipped.append((qid, "; ".join(errors)))
                continue
            record.update(changes)
            applied.append((qid, sorted(changes)))
    if not dry:
        for path, (raw, records) in files.items():
            indent = 2 if raw.startswith("[\n  ") else 1
            new = json.dumps(records, indent=indent, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
            if new != raw:
                path.write_text(new, encoding="utf-8")
    print(f"applied {len(applied)}, unchanged {len(unchanged)}, held {len(held)}, skipped {len(skipped)}"
          + (" (dry run)" if dry else ""))
    for qid, why in held:
        print(f"  HELD {qid}: {why}")
    for qid, why in skipped:
        print(f"  SKIPPED {qid}: {why}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    from security_plus_engine.content_versions import DATA_ROOT, retired_tool_guard  # refactor V1 (MODES13-01)
    retired_tool_guard(Path(__file__).stem, [DATA_ROOT])
    raise SystemExit(main(sys.argv[1:]))
