"""Replace ONE live PBQ with an independently reviewed revision (completion plan; e.g. PBQ-0016 cross-task leak).

  PYTHONPATH=src python3 tools/replace_pbq.py REVISION.json REVIEW.json

REVISION.json: {"pbq": {...}, "subskills": {task_id: [concept_ids]}}. REVIEW.json: {"items": [{"pbq_id", "verdict",
"edits"}]} — only approve / approve_with_minor_edits apply. The revision must keep the pbq_id, pass the new-PBQ gate
against the other live PBQs, and is written back into the same live file (format preserved); subskills replaced;
the change is appended to docs/completion/installed-pbqs.json ("replaced"). Historical attempts are not regraded.

Refactor V1 (design §3.2, MODES13-01): the replacement also writes a content-version row (security_plus_engine.
content_versions; old and new PBQ fingerprints computed here) to the revision ledger BEFORE the live file is
replaced, so attempts on the old version become SUPERSEDED (historical practice: schedule only, never current credit;
OQ-1); every fingerprint form of the old version is invalidated. REVISION.json needs a "reason". A non-invalidating PBQ
revision is refused (a PBQ has no key index, so its edge could never be gradable). A temp PBQ directory must name its
own ledger (revisions_path).
"""
from __future__ import annotations

import copy
import json
import os
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import new_pbqs  # noqa: E402
from security_plus_engine import content_versions  # noqa: E402


def _atomic_write(path, text):
    """Final-run F-D03: write via a temp file in the same directory + os.replace, so a crash never leaves a
    half-written live file. All three outputs are prepared before the first replace."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if path.exists():  # keep the live file's permissions (mkstemp creates 0600)
            os.chmod(tmp, path.stat().st_mode & 0o777)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def replace(revision_path, review_path, pbq_dir=None, subskills_path=None, manifest=None, revisions_path=None,
            at=None):
    from security_plus_engine import pbq as engine
    pbq_dir = Path(pbq_dir or new_pbqs.PBQ_DIR)
    subskills_path = Path(subskills_path or new_pbqs.SUBSKILLS)
    manifest = Path(manifest or new_pbqs.MANIFEST)
    rev = json.loads(Path(revision_path).read_text(encoding="utf-8"))
    item = copy.deepcopy(rev["pbq"])
    pid = item["pbq_id"]
    verdict = {i["pbq_id"]: i for i in json.loads(Path(review_path).read_text(encoding="utf-8"))["items"]}.get(pid)
    if not verdict or verdict.get("verdict") not in {"approve", "approve_with_minor_edits"}:
        raise ValueError(f"{pid}: no approving review")
    for e in verdict.get("edits") or []:
        new_pbqs._apply_edit(item, e["path"], e["from"], e["to"])
    item["content_review"] = {"batch": item["content_review"]["batch"], "status": "independent_agent_reviewed",
                              "independently_verified": False}
    live_file = next(f for f in sorted(pbq_dir.glob("*.json"))
                     if any(p["pbq_id"] == pid for p in json.loads(f.read_text(encoding="utf-8"))))
    others = [p for p in engine.load_pbqs(pbq_dir) if p["pbq_id"] != pid]
    result = new_pbqs.check([item], {pid: rev["subskills"]}, existing=others)
    if not result["passed"]:
        raise ValueError(f"revision fails the gate: {result}")
    raw = live_file.read_text(encoding="utf-8")
    records = json.loads(raw)
    indent = next((i for i in (1, 2) if json.dumps(records, indent=i) in (raw, raw.rstrip("\n"))), 1)
    old = next(p for p in records if p["pbq_id"] == pid)
    inv = rev.get("invalidates_prior_evidence")
    row = content_versions.change_row("pbq", old, item, tool="replace_pbq", reason=rev.get("reason") or "",
                                      invalidates=inv, at=at, batch=str(revision_path),
                                      judgement=f"review verdict {verdict['verdict']} ({review_path})")
    ledger = content_versions.ledger_for([live_file], revisions_path)
    ledger_text = content_versions.prepare_ledger([row], ledger) if row else None
    records = [item if p["pbq_id"] == pid else p for p in records]
    live_text = json.dumps(records, indent=indent) + ("\n" if raw.endswith("\n") else "")
    sub = json.loads(subskills_path.read_text(encoding="utf-8"))
    sub["tasks"][pid] = rev["subskills"]
    sub_text = json.dumps(sub, indent=2) + "\n"
    log = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"batches": []}
    log.setdefault("replaced", []).append({"pbq_id": pid, "file": live_file.name, "revision": str(revision_path),
                                           "review": str(review_path)})
    log_text = json.dumps(log, indent=1)
    # ledger first, then the PBQ, subskills and manifest files; any failure restores every file already written
    # (advisory ADV-01)
    content_versions.commit(ledger, ledger_text, {live_file: live_text, subskills_path: sub_text, manifest: log_text})
    return live_file


if __name__ == "__main__":
    print(f"replaced in {replace(sys.argv[1], sys.argv[2])}")
