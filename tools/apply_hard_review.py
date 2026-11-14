"""Stage drafted hard questions through two independent reviews into tools/hard_batches/<batch>.json.

Usage:
  python tools/apply_hard_review.py stage DRAFT.json REVIEW_A.json      # first (rubric) review
  python tools/apply_hard_review.py confirm BATCH_NAME REVIEW_B.json     # second, confirming review

Review A verdicts: pass_hard / revise_hard -> provisional hard; relabel -> recommended difficulty; reject -> excluded.
Review B verdicts (same vocabulary): an item stays "hard" only if A and B both accept it as hard; if B relabels it,
the lower recommended difficulty is used; if B rejects it, it is excluded. Changes never alter correct_answer;
keyed-option rewordings are printed for a human-style meaning check. A key problem reported by either review
excludes the item unless the review supplies changes and key_correct is true after them.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BATCH_DIR = ROOT / "tools" / "hard_batches"
EDITABLE = {"prompt", "options", "option_explanations", "explanation", "selection_explanation"}
ORDER = {"easy": 0, "medium": 1, "hard": 2}


def apply_changes(item, review, log):
    changes = review.get("changes") or {}
    bad = set(changes) - EDITABLE
    if bad:
        return f"disallowed fields {sorted(bad)}"
    options = changes.get("options", item["options"])
    reasons = changes.get("option_explanations", item["option_explanations"])
    key = item["correct_answer"] - 1
    if len(options) != 4 or len(set(options)) != 4 or len(reasons) != 4 or not reasons[key].startswith("Correct"):
        return "malformed options/explanations after changes"
    if options[key] != item["options"][key]:
        log.append(f"{item['draft_id']} KEY: {item['options'][key]} => {options[key]}")
    item.update(changes)
    return None


def stage(draft_path, review_path):
    draft = json.loads(Path(draft_path).read_text(encoding="utf-8"))
    reviews = {r["draft_id"]: r for r in json.loads(Path(review_path).read_text(encoding="utf-8"))}
    log, items = [], []
    for q in draft["questions"]:
        r = reviews.get(q["draft_id"])
        item = dict(q)
        if r is None:
            item.update(status="unreviewed", difficulty="hard")
        elif r["verdict"] == "reject" or (r.get("key_correct") is False and not r.get("changes")):
            item.update(status="rejected", reason="; ".join(r.get("issues", [])) or r.get("key_problem") or "rejected")
        else:
            problem = apply_changes(item, r, log)
            if problem:
                item.update(status="rejected", reason=f"unsafe change: {problem}")
            elif r["verdict"] in {"pass_hard", "revise_hard"}:
                item.update(status="accepted", difficulty="hard")
            else:
                item.update(status="accepted", difficulty=r.get("recommended_difficulty", "medium"))
        item["review_a"] = {k: r.get(k) for k in ("verdict", "hard_criteria_confirmed", "issues", "recommended_difficulty")} if r else None
        item["original_difficulty_claim"] = q.get("difficulty")
        items.append(item)
    out = {"batch": draft["batch"], "items": items}
    BATCH_DIR.mkdir(exist_ok=True)
    (BATCH_DIR / f"{draft['batch']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report(out, log)


def confirm(batch_name, review_path):
    path = BATCH_DIR / f"{batch_name}.json"
    batch = json.loads(path.read_text(encoding="utf-8"))
    reviews = {r["draft_id"]: r for r in json.loads(Path(review_path).read_text(encoding="utf-8"))}
    log = []
    for item in batch["items"]:
        r = reviews.get(item["draft_id"])
        if item["status"] != "accepted" or r is None:
            continue
        if r["verdict"] == "reject" or (r.get("key_correct") is False and not r.get("changes")):
            item.update(status="rejected", reason="confirmation review: " + ("; ".join(r.get("issues", [])) or "rejected"))
        else:
            problem = apply_changes(item, r, log)
            if problem:
                item.update(status="rejected", reason=f"confirmation unsafe change: {problem}")
            elif item["difficulty"] == "hard" and r["verdict"] not in {"pass_hard", "revise_hard"}:
                item["difficulty"] = min(r.get("recommended_difficulty", "medium"), "medium", key=ORDER.get)
        item["review_b"] = {k: r.get(k) for k in ("verdict", "hard_criteria_confirmed", "issues", "recommended_difficulty")}
        item["hard_confirmed"] = item["status"] == "accepted" and item["difficulty"] == "hard"
    path.write_text(json.dumps(batch, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report(batch, log)


def report(batch, log):
    items = batch["items"]
    accepted = [i for i in items if i["status"] == "accepted"]
    print(f"{batch['batch']}: {len(items)} drafts, accepted {len(accepted)} "
          f"(hard {sum(i['difficulty'] == 'hard' for i in accepted)}), "
          f"rejected {sum(i['status'] == 'rejected' for i in items)}, unreviewed {sum(i['status'] == 'unreviewed' for i in items)}")
    for line in log:
        print("  ", line)


def patch(batch_name, review_path, label):
    """Apply text-only changes (e.g. length balancing, final-verification fixes) without changing verdicts.
    A patch row with verdict "reject" or a key problem excludes the item."""
    path = BATCH_DIR / f"{batch_name}.json"
    batch = json.loads(path.read_text(encoding="utf-8"))
    rows = {r["draft_id"]: r for r in json.loads(Path(review_path).read_text(encoding="utf-8"))}
    log = []
    for item in batch["items"]:
        r = rows.get(item["draft_id"])
        if item["status"] != "accepted" or r is None:
            continue
        if r.get("verdict") == "reject" or (r.get("key_correct") is False and not r.get("changes")):
            item.update(status="rejected", hard_confirmed=False, reason=f"{label}: " + "; ".join(r.get("issues", [])))
            continue
        if r.get("verdict") == "relabel" and item["difficulty"] == "hard":
            item["difficulty"] = min(r.get("recommended_difficulty", "medium"), "medium", key=ORDER.get)
            item["hard_confirmed"] = False
        problem = apply_changes(item, r, log)
        if problem:
            item.update(status="rejected", hard_confirmed=False, reason=f"{label} unsafe change: {problem}")
        item.setdefault("patches", []).append({"label": label, "issues": r.get("issues", [])})
    path.write_text(json.dumps(batch, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report(batch, log)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "patch":
        patch(sys.argv[2], sys.argv[3], sys.argv[4])
        raise SystemExit(0)
    if mode == "stage":
        stage(sys.argv[2], sys.argv[3])
    elif mode == "confirm":
        confirm(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("mode must be stage or confirm")
