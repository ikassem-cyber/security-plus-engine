"""Repair round 14 acceptance oracles at scale (investigation #3 §9.4). MEASUREMENT ONLY; synthetic data; data/user is
never read (every consumer runs with explicit inputs; tests/round14_support.CONSUMERS).

  fuzz SEED N       type-space fuzz: N single-field mutations (tests/test_round14.fuzz_cases) x every registered
                    consumer; prints the number of calls and every unhandled exception (HistoryFormatError allowed)
  neutral SEED N    neutrality + order oracle: for N fuzz cases H, every consumer's output on H equals its output on
                    accepted(H) + bare showings of rejected(H) (outside the registered diagnostic paths), and on H with
                    every input list reversed
Usage: PYTHONPATH=src:. python3 tools/round14_oracles.py fuzz 777 140"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]


def fuzz(seed, n):
    from security_plus_engine import history
    from tests import round14_support as S
    from tests.test_round14 import fuzz_cases
    calls, crashes = 0, {}
    for which, field, i in fuzz_cases(seed, n):
        for name, fn in S.CONSUMERS.items():
            calls += 1
            try:
                fn(i)
            except history.HistoryFormatError:
                pass
            except Exception as exc:  # noqa: BLE001
                crashes.setdefault((name, which, field, type(exc).__name__), str(exc)[:80])
    print(f"seed {seed}: calls {calls} unhandled {len(crashes)}")
    for k, v in sorted(crashes.items()):
        print("  ", k, v)
    return 1 if crashes else 0


def neutral(seed, n):
    from security_plus_engine import evidence
    from security_plus_engine.main import QUESTIONS
    from tests import round14_support as S
    from tests.test_round14 import fuzz_cases
    bad, cases = [], 0
    for which, field, i in fuzz_cases(seed, n):
        try:
            ctx = evidence.build_context(QUESTIONS, i.study, i.pbq, i.mock, i.ledger, now=i.now, session_showings=[])
        except Exception:  # noqa: BLE001 - a malformed ledger / mock file: HistoryFormatError, no report at all
            continue
        cases += 1
        bare = [b for b in (S.bare(r["record"], r["kind"]) for r in ctx.rejected) if b]
        ref = S.Inputs(list(ctx.accepted_study), list(ctx.accepted_pbq), i.mock, i.ledger + bare, i.now)
        rev = S.Inputs(i.study[::-1], i.pbq[::-1], i.mock[::-1], i.ledger[::-1], i.now)
        for name in S.CONSUMERS:
            ok, a = S.run(name, i)
            ok2, b = S.run(name, ref)
            ok3, c = S.run(name, rev)
            d = S.meaningful(name, S.diff(a, b)) if ok and ok2 else ["crash"]
            e = S.diff(a, c) if ok and ok3 else ["crash"]
            if d or e:
                bad.append((which, field, name, d[:3], e[:3]))
    print(f"seed {seed}: cases {cases} consumers {len(S.CONSUMERS)} neutrality/order violations {len(bad)}")
    for x in bad[:40]:
        print("  ", x)
    return 1 if bad else 0


if __name__ == "__main__":
    mode, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    raise SystemExit(fuzz(seed, n) if mode == "fuzz" else neutral(seed, n))
