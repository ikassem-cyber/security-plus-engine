"""Design DIFF-04 (FL-07 guard, 2026-11-12): the Study Release SELECTION PIN.

The owner said quiz selection (including the spacing holds) must not change until its purpose is explained. The
evidence refactor moves every consumer onto the typed ledger; this tool proves, for every synthetic corpus history,
that the item lists the reliable quiz pages would build are byte-identical before and after each stage.

MEASUREMENT ONLY. No learner file is read: the inputs are the synthetic data dirs of the round-14 comparison corpus
(tools/round14_corpus.tar.gz, written by the production writers under the round-11 controlled clock), each COPIED to
a temporary directory, so nothing here writes into the corpus or the repository.

  pin OUT.json [--corpus tools/round14_corpus.tar.gz]
      For every history: test_sessions.build_session for the four fixed forms (objective_test, domain_test,
      mixed_practice, custom_quiz with PBQs) x two seeds, at the history's own `now` -> chosen item ids, the held
      count and the shortfall message; and Sequential Learning's next step for three objectives (lesson marked read).
  compare GOLDEN.json NEW.json   -> exit 1 and print every difference

tests/test_diff04_selection_pin.py runs `pin` and compares with tests/fixtures/diff04_selection_golden.json (recorded
on the pre-refactor tree). A difference means the stage changed what a learner is served: stop and explain it."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tarfile
import tempfile
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))  # appended: an engine tree on PYTHONPATH (e.g. a frozen snapshot) wins
# Before any engine import: the engine's default learner dir is never data/user while this tool runs.
os.environ.setdefault("SPE_DATA_DIR", tempfile.mkdtemp(prefix="diff04-empty-"))
CORPUS = ROOT / "tools" / "round14_corpus.tar.gz"
# (mode, scope, include PBQs, count). The last form asks for more than objective 2.1's whole eligible pool (121), so
# its plan also pins the ORDER of already-seen items and the shortfall (2.1 is among the corpus's most-answered).
FORMS = (("objective_test", {"objectives": ["1.2"]}, False, 10), ("domain_test", {"domains": ["4.0"]}, False, 10),
         ("mixed_practice", "all", False, 10), ("custom_quiz", {"domains": ["2.0", "3.0"]}, True, 10),
         ("objective_test", {"objectives": ["2.1"]}, False, 200))
SEEDS = (11, 701)
SEQ_OBJECTIVES = ("1.1", "2.2", "5.4")


def _histories(root: Path):
    return sorted(d for d in root.rglob("*") if d.is_dir() and (d / "study_history.json").exists())


def _strip_ids(value):
    """Selection facts only: attempt ids are fresh random values and a served item's shown_at is the wall clock."""
    if isinstance(value, dict):
        return {k: _strip_ids(v) for k, v in value.items() if k not in ("attempt_id", "shown_at")}
    if isinstance(value, list):
        return [_strip_ids(v) for v in value]
    return value


def _pin_one(src: Path) -> dict:
    from security_plus_engine import history, test_sessions as ts, web_service as ws
    meta = json.loads((src / "meta.json").read_text()) if (src / "meta.json").exists() else {}
    if "error" in meta or meta.get("bank_edit"):
        return {"skipped": "writer error" if "error" in meta else "bank_edit history (needs an edited bank)"}
    now = datetime.fromisoformat(meta.get("now") or "2026-12-01T00:00:00+00:00")
    out = {}
    with tempfile.TemporaryDirectory(prefix="diff04-") as tmp:
        d = Path(tmp) / "data"
        shutil.copytree(src, d)
        with ExitStack() as stack:  # every learner path of the engine points into the temporary copy
            for mod, name, fname in ((history, "HISTORY_PATH", "study_history.json"),
                                     (ws, "HISTORY_PATH", "study_history.json"),
                                     (ws, "PBQ_HISTORY_PATH", "pbq_history.json"),
                                     (ws, "MOCK_HISTORY_PATH", "mock_exam_history.json"),
                                     (ws, "MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
                stack.enter_context(patch.object(mod, name, d / fname))
            hist = ws.read_history()
            for mode, scope, pbqs, count in FORMS:
                for seed in SEEDS:
                    key = f"{mode}/{count}/{seed}"
                    try:
                        plan = ts.build_session(scope, count, include_pbqs=pbqs, seed=seed, history=hist, now=now,
                                                mode=mode)
                        # selection facts only: the item records also carry a fresh random attempt id
                        out[key] = {"items": [f"{i.get('kind')}:{i.get('id')}:{'unseen' if i.get('unseen') else 'seen'}"
                                              for i in plan.get("items", [])],
                                    "held": plan.get("held_for_spacing"),
                                    "shortfall": (plan.get("shortfall") or {}).get("message")}
                    except Exception as exc:  # noqa: BLE001 - recorded as the output
                        out[key] = f"EXC {type(exc).__name__}: {str(exc)[:160]}"
            seq = d / ts.SEQUENTIAL_NAME
            for obj in SEQ_OBJECTIVES:
                # advisory ADV4-01: every level (reached by skipping). Remediation is NOT pinned: it needs a real
                # answer, which sequential_answer stamps with the wall clock (the golden would depend on the run date).
                try:
                    ts.sequential_mark_lesson(obj, path=seq)
                    for level in ts.LEVELS:
                        out[f"sequential/{obj}/{level}"] = _strip_ids(
                            ts.sequential_next(obj, history_rows=hist, now=now, path=seq))
                        if level != ts.LEVELS[-1]:
                            ts.sequential_skip_level(obj, path=seq)
                except Exception as exc:  # noqa: BLE001
                    out[f"sequential/{obj}"] = f"EXC {type(exc).__name__}: {str(exc)[:160]}"
            # Last action of the history (its wall-clock shown time can then affect nothing else pinned): the saved
            # current item is re-checked before it is shown again (MODES1-03).
            obj = SEQ_OBJECTIVES[-1]
            try:
                step = out.get(f"sequential/{obj}/{ts.LEVELS[-1]}")
                if isinstance(step, dict) and step.get("kind") == "question":
                    ts.sequential_serve(obj, ts.sequential_next(obj, history_rows=hist, now=now, path=seq), path=seq)
                    out[f"sequential/{obj}/current"] = _strip_ids(
                        ts.sequential_next(obj, history_rows=hist, now=now, path=seq))
            except Exception as exc:  # noqa: BLE001
                out[f"sequential/{obj}/current"] = f"EXC {type(exc).__name__}: {str(exc)[:160]}"
    return json.loads(json.dumps(out, sort_keys=True, default=str))


def pin(out_path, corpus=CORPUS) -> dict:
    with tempfile.TemporaryDirectory(prefix="diff04-corpus-") as tmp:
        with tarfile.open(corpus) as tar:
            tar.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(tmp)  # noqa: S202
        root = Path(tmp)
        res = {str(d.relative_to(root)): _pin_one(d) for d in _histories(root)}
    if out_path:
        Path(out_path).write_text(json.dumps(res, sort_keys=True, indent=0) + "\n", encoding="utf-8")
    return res


def compare(golden: dict, new: dict) -> list[str]:
    diffs = [f"missing history {k}" for k in sorted(set(golden) - set(new))]
    diffs += [f"new history {k}" for k in sorted(set(new) - set(golden))]
    for k in sorted(set(golden) & set(new)):
        for part in sorted(set(golden[k]) | set(new[k])) if isinstance(golden[k], dict) else ["*"]:
            g = golden[k].get(part) if isinstance(golden[k], dict) else golden[k]
            n = new[k].get(part) if isinstance(new[k], dict) else new[k]
            if g != n:
                diffs.append(f"{k} {part}: {json.dumps(g)[:200]} -> {json.dumps(n)[:200]}")
    return diffs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pin"); p.add_argument("out"); p.add_argument("--corpus", default=str(CORPUS))
    c = sub.add_parser("compare"); c.add_argument("golden"); c.add_argument("new")
    a = ap.parse_args(argv)
    if a.cmd == "pin":
        res = pin(a.out, Path(a.corpus))
        print(f"pinned {len(res)} histories to {a.out}")
        return 0
    diffs = compare(json.loads(Path(a.golden).read_text()), json.loads(Path(a.new).read_text()))
    print("\n".join(diffs) or "selection identical")
    return 1 if diffs else 0


if __name__ == "__main__":
    raise SystemExit(main())
