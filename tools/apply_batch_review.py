"""Merge an independent batch review into tools/acronym_supplement_batches/<batch>.json.

Usage: python tools/apply_batch_review.py REVIEW.json [--allow-key-text QID ...] [--dry-run]

Question changes follow the same safety rules as tools/apply_review_changes.py (correct_answer and IDs never
change; keyed option text only with --allow-key-text; key problems are held), plus "prompt" may change.
Note changes may replace explanation, when_to_use, distinctions, misconceptions, sources or title.
When the review reports ready and every change applied, review_status becomes independent_agent_reviewed and
the review file name is recorded; otherwise the batch stays agent_draft.
Afterwards run tools/integrate_acronym_batch.py checks implicitly via tools/acronym_supplement_source.py.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from apply_review_changes import problems  # noqa: E402

BATCH_DIR = ROOT / "tools" / "acronym_supplement_batches"
NOTE_FIELDS = {"explanation", "when_to_use", "distinctions", "misconceptions", "sources", "title", "uncertain"}


def main(argv):
    dry = "--dry-run" in argv
    allow, paths, args = set(), [], iter(argv)
    for a in args:
        if a == "--allow-key-text":
            allow.add(next(args))
        elif a != "--dry-run":
            paths.append(a)
    review = json.loads(Path(paths[0]).read_text(encoding="utf-8"))
    path = BATCH_DIR / f"{review['batch']}.json"
    batch = json.loads(path.read_text(encoding="utf-8"))
    questions = {q["question_id"]: q for q in batch["questions"]}
    notes = {n["note_id"]: n for n in batch["notes"]}
    applied, held, skipped = [], [], []
    for row in review.get("questions", []):
        qid = row["question_id"]
        if qid not in questions:
            skipped.append((qid, "not in batch"))
            continue
        changes = dict(row.get("changes") or {})
        if (row.get("key_correct") is False or row.get("key_problem")) and qid not in allow:
            held.append((qid, row.get("key_problem")))
            continue
        prompt = changes.pop("prompt", None)
        errors = problems(questions[qid], changes, qid in allow) if changes else []
        if prompt is not None and (not isinstance(prompt, str) or not prompt.strip()):
            errors.append("empty prompt")
        if errors:
            skipped.append((qid, "; ".join(errors)))
            continue
        questions[qid].update(changes)
        if prompt is not None:
            questions[qid]["prompt"] = prompt
        if changes or prompt is not None:
            applied.append(qid)
    for row in review.get("notes", []):
        nid = row["note_id"]
        changes = row.get("changes") or {}
        if nid not in notes or set(changes) - NOTE_FIELDS:
            skipped.append((nid, "unknown note or disallowed note field"))
            continue
        notes[nid].update(changes)
        if changes:
            applied.append(nid)
    ready = review.get("summary", {}).get("ready") is True and not held and not skipped
    batch["review_status"] = "independent_agent_reviewed" if ready else "agent_draft"
    batch.setdefault("reviews", []).append({"file": Path(paths[0]).name, "ready": ready,
                                            "applied": len(applied), "held": len(held), "skipped": len(skipped)})
    if not dry:
        path.write_text(json.dumps(batch, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{review['batch']}: applied {len(applied)}, held {len(held)}, skipped {len(skipped)}, "
          f"status -> {batch['review_status']}" + (" (dry run)" if dry else ""))
    for qid, why in held + skipped:
        print("  ", qid, why)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
