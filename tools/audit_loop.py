"""Frozen-snapshot + independent Codex CLI audit step for the final acceptance loop (coordinator tool, 2026-11-09).

Usage:
  python3 tools/audit_loop.py snapshot <audit-id>
      -> copies the working tree (excluding .git, data/user, .venv*, __pycache__, .claude, docs/references/*.pdf)
         to the scratchpad snapshots dir, writes MANIFEST.sha256 + docs/completion/codex/<audit-id>-snapshot.md
  python3 tools/audit_loop.py audit <audit-id> <prompt-file> [--snapshot <snap-id>]
      -> runs `codex exec --skip-git-repo-check --sandbox read-only -c model_reasoning_effort="high"`
         on the frozen snapshot, stores result/log under docs/completion/codex/, then classifies it.
  python3 tools/audit_loop.py classify <result-file> <log-file>
      -> prints JSON {status, findings[...], effort}; status is one of
         PASS | FAIL | REFUSED | INCOMPLETE  (only an explicit "Overall verdict: PASS" line is PASS).

Safety rules enforced here (owner instructions): a provider safety refusal is recorded as REFUSED and is NEVER
retried, rephrased or rerouted by this tool; a missing/empty result is INCOMPLETE; neither counts as PASS.
No network use other than the Codex CLI itself; never reads data/user.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CODEX_DIR = REPO / "docs" / "completion" / "codex"
SCRATCH = Path(os.environ.get("SPE_SNAPSHOT_ROOT",
                              "/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/"
                              "1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/snapshots"))
EXCLUDE_DIRS = {".git", "__pycache__", ".claude"}
REFUSAL_MARKERS = ("flagged for possible cybersecurity risk",)
FINDING = re.compile(r"^\*\*([A-Z0-9]+-\d+)\s+—\s+(critical|high|medium|low)\s+—\s+([A-Z ]+):\s*(.+?)\*\*",
                     re.M)
VERDICT = re.compile(r"\*\*Overall verdict:\s*(PASS|FAIL)\*\*")


def _excluded(rel: Path) -> bool:
    parts = rel.parts
    if any(p in EXCLUDE_DIRS or p.startswith(".venv") for p in parts):
        return True
    if parts[:2] == ("data", "user"):
        return True
    if parts[:2] == ("docs", "references") and rel.suffix.lower() == ".pdf":
        return True
    return False


def snapshot(audit_id: str) -> Path:
    dest = SCRATCH / audit_id
    if dest.exists():
        raise SystemExit(f"snapshot {dest} already exists (snapshots are immutable)")
    lines = []
    for src in sorted(REPO.rglob("*")):
        rel = src.relative_to(REPO)
        if src.is_dir() or _excluded(rel):
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)
        lines.append(f"{hashlib.sha256(out.read_bytes()).hexdigest()}  ./{rel.as_posix()}")
    manifest = "\n".join(lines) + "\n"
    mpath = SCRATCH / f"{audit_id}.MANIFEST.sha256"
    mpath.write_text(manifest)
    CODEX_DIR.mkdir(parents=True, exist_ok=True)
    (CODEX_DIR / mpath.name).write_text(manifest)
    # cycle-13 note: auditors run with -C <snapshot>; give them the manifest inside the snapshot too
    # (not listed in itself).
    (dest / "docs" / "completion" / "codex").mkdir(parents=True, exist_ok=True)
    (dest / "docs" / "completion" / "codex" / mpath.name).write_text(manifest)
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    porcelain = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], capture_output=True, text=True).stdout
    (CODEX_DIR / f"{audit_id}-snapshot.md").write_text(
        f"# Frozen audit snapshot {audit_id}\n- created: {datetime.now().isoformat(timespec='seconds')}\n"
        f"- HEAD: {head} (working tree uncommitted — porcelain below)\n- copy: {dest}\n- files: {len(lines)}; "
        f"MANIFEST sha256: {hashlib.sha256(manifest.encode()).hexdigest()}\n"
        "- excluded: .git, data/user, .venv*, __pycache__, .claude, docs/references/*.pdf\n"
        f"```\n{porcelain}```\n")
    return dest


def classify(result_file: Path, log_file: Path) -> dict:
    log = log_file.read_text(errors="replace") if log_file.exists() else ""
    res = result_file.read_text(errors="replace") if result_file.exists() else ""
    effort = (re.search(r"reasoning effort:\s*(\S+)", log) or [None, None])[1]
    if any(m in log.lower() or m in res.lower() for m in REFUSAL_MARKERS):
        return {"status": "REFUSED", "findings": [], "effort": effort}
    if not res.strip():
        return {"status": "INCOMPLETE", "findings": [], "effort": effort}
    findings = [{"id": m[0], "severity": m[1], "state": m[2].strip(), "title": m[3].strip()}
                for m in FINDING.findall(res)]
    v = VERDICT.findall(res)
    status = v[-1] if v else "INCOMPLETE"
    if status == "PASS" and any(f["severity"] in ("critical", "high", "medium") and f["state"] == "OPEN"
                                for f in findings):
        status = "FAIL"  # an explicit PASS line cannot override open critical/high/medium findings
    return {"status": status, "findings": findings, "effort": effort}


def audit(audit_id: str, prompt_file: Path, snap_id: str) -> dict:
    snap = SCRATCH / snap_id
    if not snap.is_dir():
        raise SystemExit(f"no snapshot {snap}")
    result = CODEX_DIR / f"{audit_id}-result.md"
    log = CODEX_DIR / f"{audit_id}-log.txt"
    if result.exists() or log.exists():
        raise SystemExit(f"{audit_id} already has evidence; choose a new audit id (no silent re-runs)")
    header = (f"AUDIT SNAPSHOT: you are auditing frozen snapshot {snap_id} (read-only copy; manifest "
              f"docs/completion/codex/{snap_id}.MANIFEST.sha256). Record the snapshot id in your result. "
              "data/user is intentionally absent.\n\n")
    with open(log, "w") as lf:
        subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only",
                        "-C", str(snap), "-c", 'model_reasoning_effort="high"', "-o", str(result),
                        header + prompt_file.read_text()],
                       stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT)
    out = classify(result, log)
    out.update({"audit_id": audit_id, "snapshot": snap_id})
    (CODEX_DIR / f"{audit_id}-classified.json").write_text(json.dumps(out, indent=1))
    return out


def main(argv):
    if argv[:1] == ["snapshot"] and len(argv) == 2:
        print(snapshot(argv[1]))
    elif argv[:1] == ["audit"] and len(argv) >= 3:
        snap = argv[argv.index("--snapshot") + 1] if "--snapshot" in argv else argv[1]
        print(json.dumps(audit(argv[1], Path(argv[2]), snap), indent=1))
    elif argv[:1] == ["classify"] and len(argv) == 3:
        print(json.dumps(classify(Path(argv[1]), Path(argv[2])), indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
