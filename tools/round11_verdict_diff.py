"""Repair round 11: old-vs-new verdict comparison (docs/completion/mastery-repair/round11-verdict-diff.md).

MEASUREMENT ONLY; no learner file is read (data/user is never touched: every input is a synthetic data dir or a test
fixture). Two modes:

  dump DIR [DIR ...] --out FILE.json
      For each synthetic data dir (study_history.json, pbq_history.json, mock_exam_history.json,
      exposure_ledger.json), the verdict blockers of every study and PBQ row under the evidence code on sys.path
      (use "evidence" and "first_attempt"; PBQ rows "evidence" and "status"). Run once with the pre-round-11 tree on
      PYTHONPATH and once with the current tree, then `compare`.
  compare OLD.json NEW.json [--out FILE.json]
      Every row whose verdict differs, with the row's shape (item, confidence, correctness, time).
  suite --old-src DIR --pattern GLOB --out FILE.jsonl [--tests DIR]
      Runs the matching test modules in-process with evidence.build_context hooked: every context a test builds is
      rebuilt by the pre-round-11 evidence module (loaded from --old-src) from the same arguments, and every study /
      PBQ row of that history is judged by both; differing verdicts are appended to FILE.jsonl with the test id.
Synthetic histories and test fixtures only; nothing here is a real learner."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rows(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _shape(r, kind):
    return {"item": r.get("pbq_id" if kind == "pbq" else "question_id"), "kind": kind,
            "confidence": r.get("confidence"), "correct": r.get("correct", r.get("fraction")),
            "timestamp": r.get("timestamp"), "attempt_id": r.get("attempt_id")}


def judge(ctx, study, pbq_rows):
    out = {}
    for n, r in enumerate(study):
        if isinstance(r, dict):
            key = r.get("attempt_id") or f"study-{n}"
            out[key] = {"shape": _shape(r, "mcq"),
                        "evidence": ctx.verdict(r).blocker, "first_attempt": ctx.verdict(r, use="first_attempt").blocker}
    for n, r in enumerate(pbq_rows):
        if isinstance(r, dict):
            key = r.get("attempt_id") or f"pbq-{n}"
            out[key] = {"shape": _shape(r, "pbq"), "evidence": ctx.verdict(r, kind="pbq").blocker,
                        "status": ctx.verdict(r, kind="pbq", use="status").blocker}
    return out


def dump(dirs, out):
    from security_plus_engine import evidence
    from security_plus_engine.main import QUESTIONS
    res = {}
    for d in dirs:
        d = Path(d)
        meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else {}
        now = datetime.fromisoformat(meta["now"]) if meta.get("now") else datetime.now(timezone.utc)
        study, pbqh = _rows(d / "study_history.json"), _rows(d / "pbq_history.json")
        ctx = evidence.build_context(QUESTIONS, study, pbqh, _rows(d / "mock_exam_history.json"),
                                     _rows(d / "exposure_ledger.json"), now=now, session_showings=[])
        res[d.name] = judge(ctx, study, pbqh)
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True), encoding="utf-8")
    print(f"dumped {sum(len(v) for v in res.values())} rows from {len(res)} dirs -> {out}")


def compare(old_path, new_path, out=None):
    old, new = json.loads(Path(old_path).read_text()), json.loads(Path(new_path).read_text())
    diffs, total = [], 0
    for d, rows in sorted(new.items()):
        for key, v in rows.items():
            total += 1
            o = old.get(d, {}).get(key)
            uses = [u for u in ("evidence", "first_attempt", "status") if u in v]
            if o is None or any(o.get(u) != v.get(u) for u in uses):
                diffs.append({"dir": d, "row": key, "shape": v["shape"],
                              **{f"old_{u}": (o or {}).get(u) for u in uses}, **{f"new_{u}": v[u] for u in uses}})
    if out:
        Path(out).write_text(json.dumps(diffs, indent=1), encoding="utf-8")
    print(f"{total} rows compared, {len(diffs)} differ")
    return diffs


def suite(old_src, pattern, out, tests_dir):
    import unittest
    sys.path.insert(0, str(ROOT))
    from security_plus_engine import evidence
    spec = importlib.util.spec_from_file_location("spe_pre_round11_evidence",
                                                  Path(old_src) / "security_plus_engine" / "evidence.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    current = {"test": None}
    real_run = unittest.TestCase.run

    def run(self, result=None):
        current["test"] = self.id()
        return real_run(self, result)
    unittest.TestCase.run = run
    orig = evidence.build_context
    sink = open(out, "a", encoding="utf-8")

    def hooked(questions, study_history=(), pbq_history=(), mock_history=(), ledger=(), **kw):
        questions = list(questions)
        ctx = orig(questions, study_history, pbq_history, mock_history, ledger, **kw)
        try:
            octx = old.build_context(questions, study_history, pbq_history, mock_history, ledger, **kw)
            a, b = judge(ctx, list(study_history or ()), list(pbq_history or ())), \
                judge(octx, list(study_history or ()), list(pbq_history or ()))
            for key, v in a.items():
                o = b.get(key, {})
                if any(o.get(u) != v.get(u) for u in ("evidence", "first_attempt", "status") if u in v):
                    sink.write(json.dumps({"test": current["test"], "row": key, "shape": v["shape"],
                                           "old": {u: o.get(u) for u in v if u != "shape"},
                                           "new": {u: v[u] for u in v if u != "shape"}}, default=str) + "\n")
            sink.write(json.dumps({"test": current["test"], "context_rows": len(a)}) + "\n")
        except Exception as exc:  # noqa: BLE001 - recorded, never hidden
            sink.write(json.dumps({"test": current["test"], "old_error": repr(exc)[:300]}) + "\n")
        sink.flush()
        return ctx
    evidence.build_context = hooked
    suite_ = unittest.defaultTestLoader.discover(str(tests_dir), pattern=pattern, top_level_dir=str(ROOT))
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
    s.add_argument("--tests", default=str(ROOT / "tests"))
    a = ap.parse_args(argv)
    if a.cmd == "dump":
        dump(a.dirs, a.out)
    elif a.cmd == "compare":
        compare(a.old, a.new, a.out)
    else:
        return suite(a.old_src, a.pattern, a.out, a.tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
