"""Back up private learner files (roadmap M9) — copy-only: the source files are only READ, never modified.

  python tools/backup_progress.py                 -> data/backups/<UTC timestamp>/ (git-ignored) + manifest.json
  python tools/backup_progress.py --verify DIR    -> re-hash a backup against its manifest
Every copied file is re-hashed after copying; a mismatch aborts with an error. An existing destination is never
overwritten. There is deliberately no automatic restore: restoring would overwrite live learner files, so it is a
manual step (copy the files back yourself after checking the manifest).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine.history import data_dir  # noqa: E402

SOURCE = data_dir() if data_dir().is_absolute() else Path.cwd() / data_dir()  # same resolution as the app
DEST = ROOT / "data" / "backups"
SKIP_SUFFIXES = (".lock", ".tmp")
MANIFEST = ".backup-manifest.json"  # hidden name: never collides with a learner file (hidden files are not copied)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def backup(source=SOURCE, dest_root=DEST, now=None):
    source, dest_root = Path(source), Path(dest_root)
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S%fZ")
    dest = dest_root / stamp
    if dest.exists():
        raise FileExistsError(f"{dest} already exists; refusing to overwrite a backup")
    if not source.is_dir():  # never create (or lock inside) a directory that does not exist (R5)
        raise FileNotFoundError(f"learner data directory {source} does not exist; nothing to back up")
    from security_plus_engine import history
    with history.locked(source / "study_history.json"):  # the writers' shared lock: no write lands mid-copy
        files = sorted(p for p in source.iterdir() if p.is_file() and not p.name.endswith(SKIP_SUFFIXES)
                       and not p.name.startswith(".")) if source.exists() else []  # listed under the lock (R4)
        dest.mkdir(parents=True)
        before = {}
        for p in files:
            try:
                before[p.name] = sha256(p)
                shutil.copy2(p, dest / p.name)
            except FileNotFoundError:
                before.pop(p.name, None)  # removed by a writer that does not take the lock: skip it
        copied = {name: sha256(dest / name) for name in before}
    if copied != before:
        raise RuntimeError("backup verification failed (copy corrupted)")
    manifest = {"created_at": stamp, "source": str(source), "files": before,
                "note": "Copy-only backup; restore manually after checking hashes."}
    (dest / MANIFEST).write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return dest, manifest


def verify(directory):
    directory = Path(directory)
    manifest = json.loads((directory / MANIFEST).read_text(encoding="utf-8"))
    result = {name: (directory / name).is_file() and sha256(directory / name) == digest
              for name, digest in manifest["files"].items()}
    for extra in sorted(p.name for p in directory.iterdir() if p.is_file() and p.name != MANIFEST
                        and p.name not in manifest["files"]):
        result[extra] = False  # a file not in the manifest is unexplained
    return result


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        result = verify(sys.argv[2])
        print(result)
        sys.exit(0 if all(result.values()) else 1)
    path, info = backup()
    print(f"Backed up {len(info['files'])} file(s) to {path}")
