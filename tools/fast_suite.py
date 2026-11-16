#!/usr/bin/env python3
"""Fast regression suite for routine development checks (owner-approved 2026-11-13; development-time only).

It NEVER replaces a release gate. Full core, web and browser runs stay mandatory at stage exits, before evidence-counting
Codex reviews, after content batches, and for the final student-readiness report (`gates` below runs them).

  python3 tools/fast_suite.py plan             # report the decision only (no tests run)
  python3 tools/fast_suite.py run   [--log-dir D] [--timeout S]
  python3 tools/fast_suite.py gates [--log-dir D]   # full core + web + browser; records the verified baseline

What `run` does:
  1. Compares the working tree with the VERIFIED BASELINE: a per-file SHA-256 manifest of src/, tests/, tests_e2e/ and
     tools/ (BASELINE below) written only by `gates` after every full suite passed on one unchanged tree. Detection
     walks the filesystem, so staged, unstaged and untracked edits are all seen; a rename is a delete plus an add.
     Git HEAD is never consulted.
  2. If the baseline is missing, unreadable, corrupt or does not verify, or the tree cannot be hashed completely (a
     symlink, an unreadable file, a missing root), it FAILS CLOSED: it runs the full gates instead.
  3. Otherwise it runs the whole core suite except the three exhaustive property tests in EXHAUSTIVE. An excluded test
     is put back when one of its triggers fires (DIFF-04: any change to an evidence, mastery, spaced-review or
     question-selection module, to a module those import, to package data, to an unclassified source file, or to
     DIFF-04's own files; the other two: a change to their own test module or a test helper module it imports).
     An exclusion that no longer matches a discovered test also fails closed (full gates).
  4. It prints what was compared, every trigger that fired, what was selected and the result. It never writes the
     baseline, and it does not edit or weaken any test.

Learner data is never read: data/ is outside the manifest, and every suite runs from a temporary working directory."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOTS = ("src", "tests", "tests_e2e", "tools")
BASELINE = Path("docs/completion/fast-suite/verified-baseline.json")  # relative to the repository root
SCHEMA = "spe-fast-suite-baseline/1"
PKG = "src/security_plus_engine/"

DIFF04 = "tests.test_diff04_selection_pin.SelectionPinTests.test_session_plans_match_the_pre_refactor_golden"
EXHAUSTIVE = {  # test id -> its test module file (the three tests the owner accepted running less often)
    "tests.test_modes_repair4.ConsumerPropertyTests.test_every_field_every_invalid_shape": "tests/test_modes_repair4.py",
    DIFF04: "tests/test_diff04_selection_pin.py",
    "tests.test_modes_repair5.ExhaustivePropertyTests.test_every_field_every_index_every_invalid_shape":
        "tests/test_modes_repair5.py",
}
DIFF04_OWN = ("tests/test_diff04_selection_pin.py", "tools/diff04_selection_pin.py", "tools/round14_corpus.tar.gz")
DIFF04_OWN_PREFIX = "tests/fixtures/diff04"
DIFF04_ENTRY_FILES = ("tools/diff04_selection_pin.py", "tests/test_diff04_selection_pin.py")
# Evidence, mastery, spaced-review and question-selection modules named explicitly (owner requirement 1). Modules the
# DIFF-04 pin imports, directly or transitively, are added from the CURRENT tree at run time (import_closure), so a new
# dependency cannot be missed; an unclassified new module also triggers.
DIFF04_FAMILIES = frozenset({
    "evidence", "evidence_ingest", "evidence_schema", "evidence_queries", "content_versions",  # evidence
    "mastery", "mastery_v2", "adaptive_policy", "readiness", "readiness_tracker",  # mastery
    "learning", "progress", "reveal_gate", "history",                              # spaced review / holds
    "test_sessions", "adaptive_session", "planner", "study", "study_plan", "study_release", "workflow",
    "question_bank", "question_validation", "sourcing", "curriculum", "web_service", "main",  # selection
})

CORE_LIMIT, WEB_LIMIT, E2E_LIMIT = 9000, 3600, 3600
_HEX = re.compile(r"[0-9a-f]{64}\Z")


# ---------------------------------------------------------------------------------------------------- manifest
def manifest(root: Path = ROOT) -> tuple[dict[str, str], list[str]]:
    """{relative posix path: sha256} for every regular file under ROOTS (bytecode caches excluded) + problems.
    Any problem makes the manifest incomplete, which the callers treat as 'cannot verify' (fail closed)."""
    files, problems = {}, []
    for top in ROOTS:
        base = root / top
        if base.is_symlink() or not base.is_dir():
            problems.append(f"root {top}/ is missing or not a plain directory")
            continue
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False, onerror=lambda e: problems.append(
                f"cannot list {e.filename}: {e.strerror}")):
            here = Path(dirpath)
            for d in list(dirnames):
                if (here / d).is_symlink():
                    problems.append(f"symlinked directory {(here / d).relative_to(root).as_posix()}")
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not (here / d).is_symlink())
            for name in sorted(filenames):
                if name.endswith(".pyc"):
                    continue
                p = here / name
                rel = p.relative_to(root).as_posix()
                if p.is_symlink() or not p.is_file():
                    problems.append(f"not a regular file: {rel}")
                    continue
                try:
                    files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
                except OSError as exc:
                    problems.append(f"unreadable: {rel} ({exc.strerror})")
    return files, problems


def tree_digest(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(sorted(files.items()), separators=(",", ":")).encode()).hexdigest()


def load_baseline(path: Path) -> tuple[dict | None, str | None]:
    """(baseline, None) only for a baseline that verifies completely; otherwise (None, why). Never falls back."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"baseline missing ({path})"
    except (OSError, UnicodeDecodeError, ValueError, RecursionError, MemoryError) as exc:  # ADVS4-06: nesting too
        return None, f"baseline unreadable ({type(exc).__name__})"
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return None, "baseline schema not recognised"
    if doc.get("roots") != list(ROOTS):
        return None, "baseline covers different roots"
    files = doc.get("files")
    if not isinstance(files, dict) or not files:
        return None, "baseline has no file table"
    for rel, digest in files.items():
        parts = rel.split("/") if isinstance(rel, str) else []
        if (not parts or parts[0] not in ROOTS or len(parts) < 2 or any(x in ("", ".", "..") for x in parts)
                or not isinstance(digest, str) or not _HEX.match(digest)):
            return None, f"baseline entry malformed: {rel!r}"
    if doc.get("file_count") != len(files) or doc.get("tree_digest") != tree_digest(files):
        return None, "baseline does not verify (file count or digest mismatch: corrupted or hand-edited)"
    gates = doc.get("verified_by", {}).get("gates") if isinstance(doc.get("verified_by"), dict) else None
    if not isinstance(gates, dict) or set(gates) != {"core", "web", "browser"} or any(
            not isinstance(g, dict) or g.get("rc") != 0 for g in gates.values()):
        return None, "baseline does not record three passing full gates"
    return doc, None


def compare(base: dict[str, str], cur: dict[str, str]) -> dict[str, list[str]]:
    return {"modified": sorted(p for p in base.keys() & cur.keys() if base[p] != cur[p]),
            "added": sorted(cur.keys() - base.keys()), "deleted": sorted(base.keys() - cur.keys())}


# ---------------------------------------------------------------------------------------------------- triggers
def _imports(source: str, modules: set[str]) -> set[str]:
    """Package modules a file imports (anywhere, including inside functions)."""
    out = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level and not mod:
                out |= {a.name for a in node.names if a.name in modules}
            elif node.level and mod.split(".")[0] in modules:
                out.add(mod.split(".")[0])
            elif mod == "security_plus_engine":
                out |= {a.name for a in node.names if a.name in modules}
            elif mod.startswith("security_plus_engine."):
                out.add(mod.split(".")[1])
        elif isinstance(node, ast.Import):
            out |= {a.name.split(".")[1] for a in node.names if a.name.startswith("security_plus_engine.")}
    return out & modules


def import_closure(root: Path = ROOT) -> set[str]:
    """Package modules the DIFF-04 pin reaches from its entry files, on the current tree. Raises on any parse or read
    error (the caller then treats every source change as a trigger)."""
    pkg = root / PKG
    modules = {p.stem for p in pkg.glob("*.py")}
    seen, todo = set(), set()
    for rel in DIFF04_ENTRY_FILES:
        todo |= _imports((root / rel).read_text(encoding="utf-8"), modules)
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        seen.add(mod)
        todo |= _imports((pkg / f"{mod}.py").read_text(encoding="utf-8"), modules) - seen
    return seen


def _test_helpers(root: Path, rel: str) -> set[str]:
    """tests/*.py helper modules a test module imports (`from tests.x import ...` / `import tests.x`)."""
    out = set()
    for node in ast.walk(ast.parse((root / rel).read_text(encoding="utf-8"))):
        names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [
            a.name for a in node.names] if isinstance(node, ast.Import) else []
        out |= {f"tests/{n.split('.')[1]}.py" for n in names if n.startswith("tests.") and n.count(".") == 1}
    return out


def triggers(changes: dict[str, list[str]], root: Path = ROOT) -> dict[str, list[str]]:
    """{excluded test id: [why it must run]} for every exhaustive test a change re-includes."""
    changed = changes["modified"] + changes["added"] + changes["deleted"]
    added = set(changes["added"])
    fired = {tid: [] for tid in EXHAUSTIVE}
    try:
        closure, closure_error = import_closure(root), None
    except (OSError, SyntaxError, UnicodeDecodeError, ValueError) as exc:
        closure, closure_error = set(), f"import graph could not be computed ({type(exc).__name__})"
    for path in changed:
        why = None
        if path in DIFF04_OWN or path.startswith(DIFF04_OWN_PREFIX):
            why = "DIFF-04's own test, tool, corpus or golden"
        elif path.startswith(PKG):
            name = path[len(PKG):]
            mod = name[:-3] if name.endswith(".py") and "/" not in name else None
            if mod is None:
                why = "package data or resource (the selection pool / content the pin serves)"
            elif closure_error:
                why = closure_error
            elif mod in DIFF04_FAMILIES:
                why = f"evidence/mastery/spaced-review/selection module {mod}"
            elif mod in closure:
                why = f"{mod} is imported (directly or transitively) by the DIFF-04 pin"
            elif mod == "__init__":
                why = "package __init__"
            elif path in added:
                why = f"new unclassified module {mod}"
            elif path in changes["deleted"]:
                why = f"deleted module {mod}"
        elif path.startswith("src/"):
            why = "unclassified source file outside the package"
        if why:
            fired[DIFF04].append(f"{path}: {why}")
    for tid, rel in EXHAUSTIVE.items():
        try:
            own = {rel} | (_test_helpers(root, rel) if (root / rel).is_file() else set())
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError) as exc:
            fired[tid].append(f"{rel}: test module could not be parsed ({type(exc).__name__})")
            continue
        fired[tid] += [f"{p}: the test's own module or a test helper it imports" for p in changed if p in own]
    return {tid: sorted(set(why)) for tid, why in fired.items() if why}


# ---------------------------------------------------------------------------------------------------- plan
@dataclass
class Plan:
    mode: str                      # "fast" or "full"
    reasons: list[str] = field(default_factory=list)
    baseline: dict | None = None
    changes: dict[str, list[str]] = field(default_factory=lambda: {"modified": [], "added": [], "deleted": []})
    fired: dict[str, list[str]] = field(default_factory=dict)
    excluded: list[str] = field(default_factory=list)


def make_plan(root: Path = ROOT, baseline_path: Path | None = None) -> Plan:
    files, problems = manifest(root)
    base, why = load_baseline(baseline_path or root / BASELINE)
    if why or problems:
        return Plan("full", ([why] if why else []) + [f"tree cannot be hashed completely: {p}" for p in problems])
    changes = compare(base["files"], files)
    fired = triggers(changes, root)
    return Plan("fast", baseline=base, changes=changes, fired=fired,
                excluded=sorted(t for t in EXHAUSTIVE if t not in fired))


def report(plan: Plan, out=print) -> None:
    out("== FAST SUITE REPORT (development-time only; full gates remain mandatory at milestones)")
    if plan.mode == "full":
        out("baseline: NOT USABLE -> fail closed: running the FULL core, web and browser suites")
        for r in plan.reasons:
            out(f"  reason: {r}")
        return
    b = plan.baseline
    out(f"baseline: {BASELINE} (valid; {b['file_count']} files; tree {b['tree_digest'][:16]}; "
        f"recorded {b['verified_by'].get('recorded_at')})")
    c = plan.changes
    out(f"changes vs baseline: {len(c['modified'])} modified, {len(c['added'])} added, {len(c['deleted'])} deleted "
        "(staged, unstaged and untracked alike; a rename shows as delete + add)")
    for kind, mark in (("modified", "M"), ("added", "A"), ("deleted", "D")):
        for p in c[kind]:
            out(f"  {mark} {p}")
    out("triggers fired: " + ("none" if not plan.fired else ""))
    for tid, whys in plan.fired.items():
        out(f"  re-included {tid}")
        for w in whys:
            out(f"    because {w}")
    out("excluded this run: " + ("none" if not plan.excluded else ""))
    for tid in plan.excluded:
        out(f"  {tid}")


# ---------------------------------------------------------------------------------------------------- running
def run_logged(cmd: list[str], log: Path, limit: int, cwd: str, env: dict | None = None) -> int:
    """Run cmd as a known child (own process group) with a bounded timeout; 124 = timed out. Output -> log."""
    with open(log, "w", encoding="utf-8") as fh:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True,
                                env=env)
        try:
            return proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            for sig, grace in ((signal.SIGTERM, 30), (signal.SIGKILL, 30)):
                try:
                    os.killpg(proc.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    proc.wait(timeout=grace)
                    break
                except subprocess.TimeoutExpired:
                    continue
            fh.write(f"\nTIMED OUT after {limit}s\n")
            return 124


def summary(log: Path) -> str:
    try:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "(no log)"
    keep = [ln for ln in lines if ln.startswith(("Ran ", "OK", "FAILED", "TIMED OUT", "SELECTED", "STALE"))]
    return " | ".join(keep[-4:]) or "(no unittest summary in log)"


def gate_commands(root: Path = ROOT) -> list[tuple[str, list[str], int]]:
    tests = str(root / "tests")
    return [("core", [sys.executable, "-m", "unittest", "discover", "-s", tests, "-t", str(root)], CORE_LIMIT),
            ("web", [str(root / ".venv-web/bin/python"), "-m", "unittest", "discover", "-s", tests, "-t", str(root),
                     "-p", "test_web*.py"], WEB_LIMIT),
            ("browser", ["bash", str(root / "tools/run_e2e.sh")], E2E_LIMIT)]


def write_baseline(files: dict[str, str], gates: dict, path: Path, note: str | None = None) -> None:
    doc = {"schema": SCHEMA, "roots": list(ROOTS), "file_count": len(files), "tree_digest": tree_digest(files),
           "verified_by": {"recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           "python": sys.version.split()[0], "gates": gates,
                           "rule": "written only after full core, web and browser suites all passed with the tree "
                                   "manifest identical before and after the runs", **({"note": note} if note else {})},
           "files": dict(sorted(files.items()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def freeze(root: Path, dest: Path) -> dict[str, str]:
    """ADVS4-05: an immutable source copy for the gates. The certified ROOTS are COPIED (regular files only, bytecode
    caches skipped) and made read-only; every other top-level entry except .git (docs, data, the web venv, packaging)
    is SYMLINKED, exactly as uncertified as when the gates ran on the live tree. Returns the copy's manifest."""
    dest.mkdir(parents=True)
    for entry in sorted(Path(root).iterdir()):
        if entry.name == ".git":
            continue
        if entry.name in ROOTS:
            shutil.copytree(entry, dest / entry.name, symlinks=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            (dest / entry.name).symlink_to(entry.resolve(), target_is_directory=entry.is_dir())
    for top in ROOTS:
        for dirpath, dirnames, filenames in os.walk(dest / top):
            for name in filenames:
                p = Path(dirpath) / name
                if not p.is_symlink():
                    p.chmod(p.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    files, problems = manifest(dest)
    if problems:
        raise RuntimeError(f"frozen copy is incomplete: {problems[:3]}")
    return files


def thaw(dest: Path) -> None:
    """Restore write permission on a frozen copy and remove it."""
    for dirpath, dirnames, filenames in os.walk(dest):
        for name in dirnames + filenames:
            p = Path(dirpath) / name
            if not p.is_symlink():
                p.chmod(p.stat().st_mode | stat.S_IWUSR)
    shutil.rmtree(dest, ignore_errors=True)


def _frozen_env(snap: Path) -> list[str]:
    """The command prefix that makes every gate import the package from the frozen copy (PYTHONPATH precedes the web
    venv's editable install) and write no bytecode into it."""
    return ["env", f"PYTHONPATH={snap / 'src'}", "PYTHONDONTWRITEBYTECODE=1"]


def import_probe(snap: Path, interpreters=None) -> str | None:
    """None when `security_plus_engine` imports from the frozen copy under every gate interpreter; else why not."""
    interpreters = interpreters or [sys.executable, str(snap / ".venv-web/bin/python")]
    want = (snap / "src" / "security_plus_engine").resolve()
    for py in interpreters:
        try:
            got = subprocess.run(_frozen_env(snap) + [py, "-c", "import security_plus_engine as m; print(m.__file__)"],
                                 cwd=tempfile.gettempdir(), capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"{py}: cannot run ({type(exc).__name__})"
        path = Path(got.stdout.strip()).resolve().parent if got.returncode == 0 and got.stdout.strip() else None
        if path != want:
            return f"{py}: security_plus_engine resolves to {path} instead of the frozen copy {want}"
    return None


def gates(root: Path = ROOT, log_dir: Path | None = None, runner=run_logged, baseline_path: Path | None = None,
          out=print, probe=import_probe) -> int:
    """Full core + web + browser in sequence (stop at the first failure), ALL against one frozen, read-only copy of the
    certified roots (ADVS4-05; freeze). The baseline records that copy's manifest, and only if all three passed, the
    package imported from the copy (probe), the copy was unchanged afterwards, and the live tree was complete and
    identical before and after the run (so the recorded tree is also the working tree)."""
    log_dir = Path(log_dir or tempfile.mkdtemp(prefix="spe-gates-"))
    log_dir.mkdir(parents=True, exist_ok=True)
    before, problems = manifest(root)
    results, rc, why = {}, 0, None
    holder = Path(tempfile.mkdtemp(prefix="spe-gates-src-"))
    snap = holder / "tree"
    try:
        frozen = freeze(root, snap)
        if frozen != before:
            why = "tree changed while it was being frozen"
        else:
            why = probe(snap)
        if why is None:
            with tempfile.TemporaryDirectory(prefix="spe-gates-cwd-") as cwd:
                for name, cmd, limit in gate_commands(snap):
                    log = log_dir / f"gate_{name}.log"
                    start = time.monotonic()
                    rc = runner(_frozen_env(snap) + cmd, log, limit, cwd)
                    results[name] = {"rc": rc, "seconds": round(time.monotonic() - start), "summary": summary(log)}
                    out(f"gate {name}: rc={rc} {results[name]['summary']} (log {log})")
                    if rc != 0:
                        break
        after_snap, snap_problems = manifest(snap)
    finally:
        thaw(holder)
    after, problems_after = manifest(root)
    path = baseline_path or root / BASELINE
    if why is None:
        why = ("a gate failed or did not run" if rc != 0 or len(results) != 3 else
               "tree could not be hashed completely" if problems or problems_after or snap_problems else
               "frozen copy changed during the run" if after_snap != frozen else
               "tree changed during the run" if before != after else None)
    if why is None:
        write_baseline(frozen, results, path, note="all gates ran against one frozen read-only copy (ADVS4-05)")
        out(f"baseline UPDATED: {path} ({len(frozen)} files, tree {tree_digest(frozen)[:16]})")
        return 0
    out(f"baseline NOT updated ({why}); previous baseline left as it was")
    return rc or 1


def fast(plan: Plan, root: Path = ROOT, log_dir: Path | None = None, limit: int = CORE_LIMIT,
         runner=run_logged, out=print) -> int:
    log_dir = Path(log_dir or tempfile.mkdtemp(prefix="spe-fast-"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log = log_dir / "fast_core.log"
    cmd = [sys.executable, str(root / "tools" / "fast_suite.py"), "_exec", "--root", str(root)]
    for tid in plan.excluded:
        cmd += ["--exclude", tid]
    with tempfile.TemporaryDirectory(prefix="spe-fast-cwd-") as cwd:
        start = time.monotonic()
        rc = runner(cmd, log, limit, cwd)
    out(f"result: rc={rc} in {round(time.monotonic() - start)}s: {summary(log)} (log {log})")
    return rc


STALE_RC = 3


def _exec(root: Path, exclude: list[str]) -> int:
    """Child process: discover the core suite exactly as `unittest discover -s tests -t ROOT` does, drop the excluded
    ids, run the rest. Exit STALE_RC if an exclusion matches no discovered test (the parent then fails closed)."""
    import unittest
    here = str(Path(__file__).resolve().parent)
    sys.path[:] = [p for p in sys.path if p != here]  # as with `python -m unittest`: tools/ is not importable
    suite = unittest.TestLoader().discover(str(root / "tests"), top_level_dir=str(root))

    def flat(s):
        for t in s:
            yield from (flat(t) if isinstance(t, unittest.TestSuite) else (t,))
    tests = list(flat(suite))
    ids = {t.id() for t in tests}
    stale = [x for x in exclude if x not in ids]
    if stale:
        print("STALE exclusion (no such discovered test): " + ", ".join(stale), flush=True)
        return STALE_RC
    kept = [t for t in tests if t.id() not in set(exclude)]
    print(f"SELECTED {len(kept)} of {len(tests)} discovered tests; excluded {len(exclude)}", flush=True)
    result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(kept))
    return 0 if result.wasSuccessful() else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r = sub.add_parser("run"); r.add_argument("--log-dir"); r.add_argument("--timeout", type=int, default=CORE_LIMIT)
    g = sub.add_parser("gates"); g.add_argument("--log-dir")
    x = sub.add_parser("_exec"); x.add_argument("--root", required=True); x.add_argument("--exclude", action="append",
                                                                                         default=[])
    a = ap.parse_args(argv)
    if a.cmd == "_exec":
        return _exec(Path(a.root), a.exclude)
    if a.cmd == "gates":
        return gates(log_dir=a.log_dir and Path(a.log_dir))
    plan = make_plan()
    report(plan)
    if a.cmd == "plan":
        return 0
    if plan.mode == "full":
        return gates(log_dir=a.log_dir and Path(a.log_dir))
    rc = fast(plan, log_dir=a.log_dir and Path(a.log_dir), limit=a.timeout)
    if rc == STALE_RC:
        print("exclusion list is stale -> fail closed: running the FULL core, web and browser suites")
        return gates(log_dir=a.log_dir and Path(a.log_dir))
    return rc


if __name__ == "__main__":
    sys.exit(main())
