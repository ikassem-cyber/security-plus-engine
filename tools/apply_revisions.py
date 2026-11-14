"""Apply a reviewed, staged question-revision batch (docs/phase3/c2/revisions-*.json) to the bank.

Safety rules (any failure aborts before writing anything):
  * every staged "before" record must equal the live bank record exactly (no drift since staging);
  * question_id, concept_id, purpose and correct_answer must be unchanged;
  * the review file must give a verdict for every item; "reject" items are skipped and reported;
  * reviewer edits are applied as exact field replacements (field "options[2]" style; "from" must match).
The batch file is updated with the review outcome; bank files keep their JSON formatting.

Refactor V1 (design §3.2, MODES13-01): every applied item gets a content-version row from
security_plus_engine.content_versions (fingerprints and key indexes computed from the before/after content), written
atomically to the revision ledger BEFORE the bank file is replaced. Each staged revision needs a "reason"; an optional
"invalidates_prior_evidence" (bool) records a reviewed decision for a graded change (default: a graded change
invalidates; an explanation-only change never does). A temp/non-live bank must name its own ledger (revisions_path).
Usage: PYTHONPATH=src python tools/apply_revisions.py <batch.json> <review.json> [--dry-run]
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import content_versions  # noqa: E402

FIXED = ("question_id", "concept_id", "purpose", "correct_answer", "domain", "objective_id")
ALLOWED_ROOT = (ROOT / "src" / "security_plus_engine" / "data" / "questions").resolve()  # tests may override


def _set(record, field, old, new):
    m = re.fullmatch(r"(\w+)(?:\[(\d+)\])?(?: \(optional\))?", field.strip())
    if not m:
        raise ValueError(f"unsupported edit field {field!r}")
    name, index = m.group(1), m.group(2)
    if index is None:
        if record[name] != old:
            raise ValueError(f"edit 'from' does not match {name}")
        record[name] = new
    else:
        i = int(index)
        if record[name][i] != old:
            raise ValueError(f"edit 'from' does not match {name}[{i}]")
        record[name][i] = new


def plan(batch, review):
    verdicts = {i["question_id"]: i for i in review["items"]}
    applied, skipped = [], []
    for rev in batch["revisions"]:
        qid = rev["question_id"]
        v = verdicts.get(qid)
        if v is None:
            raise ValueError(f"{qid}: no review verdict")
        if v["verdict"] not in {"approve", "approve_with_minor_edits"}:  # anything else (reject, typos) is NOT applied
            skipped.append((qid, v.get("issues") or v["verdict"]))
            continue
        after = json.loads(json.dumps(rev["after"]))
        for e in v.get("edits") or []:
            _set(after, e["field"], e["from"], e["to"])
        for k in FIXED:
            if after.get(k) != rev["before"].get(k):
                raise ValueError(f"{qid}: {k} changed")
        opts, expl = after.get("options"), after.get("option_explanations")
        if not (isinstance(opts, list) and len(opts) == 4 and all(isinstance(o, str) and o.strip() for o in opts)
                and isinstance(expl, list) and len(expl) == len(opts) and 1 <= after["correct_answer"] <= len(opts)
                and all(isinstance(e, str) and e.strip() for e in expl) and len(set(opts)) == len(opts)
                and isinstance(after.get("explanation"), str) and after["explanation"].strip()):
            raise ValueError(f"{qid}: revised record is structurally invalid (options/explanations/key)")
        applied.append((rev, after, v["verdict"]))
    return applied, skipped


def apply(batch_path, review_path, dry_run=False, revisions_path=None, at=None):
    batch = json.loads(Path(batch_path).read_text(encoding="utf-8"))
    review = json.loads(Path(review_path).read_text(encoding="utf-8"))
    applied, skipped = plan(batch, review)
    rows = []
    for rev, after, verdict in applied:
        inv = rev.get("invalidates_prior_evidence")
        if inv is not None and type(inv) is not bool:
            raise ValueError(f"{rev['question_id']}: invalidates_prior_evidence must be true or false")
        row = content_versions.change_row("mcq", rev["before"], after, tool="apply_revisions",
                                          reason=rev.get("reason") or "", invalidates=inv, at=at,
                                          batch=str(batch.get("batch") or batch_path),
                                          judgement=f"review verdict {verdict} ({review_path})")
        if row:
            rows.append(row)
    by_file = {}
    for rev, after, verdict in applied:
        by_file.setdefault(rev["file"], []).append((rev, after, verdict))
    writes = {}
    for file, items in by_file.items():
        path = ROOT / file if not Path(file).is_absolute() else Path(file)
        if ALLOWED_ROOT is not None and ALLOWED_ROOT not in path.resolve().parents:
            raise ValueError(f"{path} is outside the question bank directory; refusing to write")
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        index = {q["question_id"]: n for n, q in enumerate(data)}
        for rev, after, _ in items:
            n = index[rev["question_id"]]
            if data[n] != rev["before"]:
                raise ValueError(f"{rev['question_id']}: live record differs from staged 'before' (drift)")
            data[n] = after
        # keep the file's exact format: the (indent, ensure_ascii) pair that reproduces the original bytes (a
        # line-count heuristic picked indent 1 for every file, since line counts do not depend on indent)
        original = json.loads(raw)
        nl = "\n" if raw.endswith("\n") else ""
        fmt = next(((i, a) for i in (1, 2, 4) for a in (True, False)
                    if json.dumps(original, indent=i, ensure_ascii=a) + nl == raw), None)
        if fmt is None:
            fmt = (next((i for i in (1, 2, 4) if json.dumps(original, indent=i).count("\n")
                         == raw.rstrip("\n").count("\n")), 1), "\\u" in raw or all(ord(c) < 128 for c in raw))
        indent, ascii_ = fmt
        writes[path] = json.dumps(data, indent=indent, ensure_ascii=ascii_) + ("\n" if raw.endswith("\n") else "")
    ledger = content_versions.ledger_for(list(writes), revisions_path) if writes else None
    ledger_text = content_versions.prepare_ledger(rows, ledger) if rows else None
    if not dry_run:
        # ledger first, then the bank files; any failure restores every file already written (advisory ADV-01)
        content_versions.commit(ledger, ledger_text, writes)
        for rev, after, verdict in applied:
            rev["applied"] = {"verdict": verdict, "review_file": str(review_path)}
            rev["after"] = after
        for qid, issues in skipped:
            verdict = next(i["verdict"] for i in review["items"] if i["question_id"] == qid)
            next(r for r in batch["revisions"] if r["question_id"] == qid)["applied"] = {
                "verdict": f"not applied ({verdict})", "issues": issues,
                "note": "only 'approve' and 'approve_with_minor_edits' apply; a reject's replacement must be re-staged"}
        Path(batch_path).write_text(json.dumps(batch, indent=1), encoding="utf-8")
    return [r["question_id"] for r, _, _ in applied], skipped


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    done, rejected = apply(args[0], args[1], dry_run="--dry-run" in sys.argv)
    print(f"applied {len(done)}: {done}\nrejected {len(rejected)}: {[q for q, _ in rejected]}")
