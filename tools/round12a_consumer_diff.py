"""Repair round 12a: old-vs-new CONSUMER comparison for the K4 migration (docs/completion/mastery-repair/
round12a-verdict-diff.md). MEASUREMENT ONLY; synthetic data dirs and test fixtures only (data/user is never read).

  dump DIR [DIR ...] --out FILE.json
      For each synthetic data dir: the full outputs of the evidence consumers (mastery.concept_mastery, readiness.
      readiness incl. its MCQ / PBQ / mock / acronym evidence, readiness_tracker.build_tracker accounting,
      learning_state support) under the code on sys.path. Run once per tree, then `compare`.
  compare OLD.json NEW.json [--out FILE.json]
      Every differing figure (path into the output, old value, new value).
  suite --old-src DIR --pattern GLOB --out FILE.jsonl
      Runs test modules in-process with the migrated consumers hooked: every call is re-run by the PRE-round-12a
      consumer function (loaded from --old-src; it uses the current evidence core) with the same arguments, and the
      outputs are compared."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKED = {"mastery": ["concept_mastery"],
          "readiness": ["mcq_evidence", "pbq_evidence", "mock_evidence", "acronym_evidence", "validated_attempts"],
          "mastery_v2": ["concept_states"]}


def _norm(x):
    return json.loads(json.dumps(x, sort_keys=True, default=str))


def diff(a, b, path="", out=None, limit=200):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append((f"{path}/{k}", a.get(k, "<absent>"), b.get(k, "<absent>")))
            else:
                diff(a[k], b[k], f"{path}/{k}", out, limit)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out, limit)
    elif a != b:
        out.append((path, a, b))
    return out


def _rows(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def dump(dirs, out):
    from security_plus_engine import evidence, learning, mastery, readiness, readiness_tracker as rt
    from security_plus_engine.main import QUESTIONS
    res = {}
    for d in map(Path, dirs):
        now = datetime.fromisoformat(json.loads((d / "meta.json").read_text())["now"])
        st, pb = _rows(d / "study_history.json"), _rows(d / "pbq_history.json")
        mk, led = _rows(d / "mock_exam_history.json"), _rows(d / "exposure_ledger.json")
        ctx = evidence.build_context(QUESTIONS, st, pb, mk, led, now=now, session_showings=[])
        res[d.name] = _norm({
            "mastery": mastery.concept_mastery(QUESTIONS, st, pb, now, exposures=ctx.exposures),
            "readiness": readiness.readiness(QUESTIONS, st, pb, mk, {"1.0": 100}, now, exposure_ledger=led,
                                             session_showings=[]),
            "tracker": rt.build_tracker(QUESTIONS, st, pb, mk, led, now=now, session_showings=[],
                                        matrix={})["evidence_accounting"],
            "support": {c: [s["status"], s["distinct_sure_correct"]] for c, s in learning.learning_state(
                st, {q.concept_id for q in QUESTIONS}, now, context=ctx).items()}})
    Path(out).write_text(json.dumps(res, sort_keys=True), encoding="utf-8")
    print(f"dumped {len(res)} dirs -> {out}")


def compare(old_path, new_path, out=None):
    old, new = json.loads(Path(old_path).read_text()), json.loads(Path(new_path).read_text())
    rows = []
    for d in sorted(new):
        for path, a, b in diff(old.get(d), new[d]):
            rows.append({"dir": d, "path": path, "old": a, "new": b})
    if out:
        Path(out).write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    print(f"{len(new)} dirs compared, {len(rows)} differing figures")
    return rows


def suite(old_src, pattern, out):
    import unittest
    sys.path.insert(0, str(ROOT))
    import importlib
    current = {"test": None}
    real_run = unittest.TestCase.run

    def run(self, result=None):
        current["test"] = self.id()
        return real_run(self, result)
    unittest.TestCase.run = run
    sink = open(out, "a", encoding="utf-8")
    for modname, fns in HOOKED.items():
        mod = importlib.import_module(f"security_plus_engine.{modname}")
        spec = importlib.util.spec_from_file_location(f"spe_pre12a_{modname}",
                                                      Path(old_src) / "security_plus_engine" / f"{modname}.py")
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        for fn in fns:
            new_fn, old_fn = getattr(mod, fn), getattr(old, fn)

            def hooked(*a, _new=new_fn, _old=old_fn, _name=f"{modname}.{fn}", **k):
                res = _new(*a, **k)
                try:
                    ref = _old(*a, **k)
                    d = diff(_norm(ref), _norm(res), limit=20)
                    sink.write(json.dumps({"test": current["test"], "fn": _name, "differs": len(d),
                                           **({"diff": d} if d else {})}, default=str) + "\n")
                except Exception as exc:  # noqa: BLE001 - recorded, never hidden
                    sink.write(json.dumps({"test": current["test"], "fn": _name, "old_error": repr(exc)[:300]}) + "\n")
                sink.flush()
                return res
            setattr(mod, fn, hooked)
    suite_ = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=pattern, top_level_dir=str(ROOT))
    res = unittest.TextTestRunner(verbosity=0).run(suite_)
    sink.close()
    return 0 if res.wasSuccessful() else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump")
    d.add_argument("dirs", nargs="+")
    d.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("old")
    c.add_argument("new")
    c.add_argument("--out")
    s = sub.add_parser("suite")
    s.add_argument("--old-src", required=True)
    s.add_argument("--pattern", required=True)
    s.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "dump":
        dump(a.dirs, a.out)
    elif a.cmd == "compare":
        compare(a.old, a.new, a.out)
    else:
        return suite(a.old_src, a.pattern, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
