"""Mastery attainability simulation: can an honest learner reach "demonstrated" on every INTENDED dimension of every
concept, through the REAL adaptive engine (adaptive_session.start / after_answer, which includes the real spaced-review
queue and the shared spacing hold) and the REAL installed reviewed data (data/evidence_levels.json for item levels and
advanced_applicable flags; data/pbq_subitems.json only matters for PBQ evidence, which no intended dimension needs:
see "static" in the report)?

For each objective, a fresh in-memory learner studies ONLY that objective (adaptive session scoped to it):
  pace      SITTINGS_PER_DAY sittings a day (09:00 and 21:00 UTC), QUESTIONS_PER_SITTING questions each,
            MINUTES_PER_QUESTION minutes per question, for up to --days days (stops early once every intended
            dimension of every concept of the objective has been demonstrated at least once)
  strong    always correct, confidence "sure"
  improving misses with probability 0.15 on day 1, falling linearly to 0 by day IMPROVE_DAYS (wrong answers are
            honestly "unsure"); correct answers are "sure"

After every sitting the real mastery state (mastery.concept_mastery) is read; the first day each (concept, intended
dimension) is "demonstrated" is recorded. Counters: steps where the engine had no servable item, steps whose next item
was a spacing-held unseen item kept for later (from the engine's own explanation) and unseen items held at sitting
start, and served repeats (split into spaced-review repeats and other repeats).

Speed: reachability(), the PBQ catalog and the history-compatibility rules are static content that concept_mastery
re-reads on every call; this tool memoizes those three pure loaders for the run only (the engine is not changed).
--check-memo re-runs a short simulation without the memo and asserts identical results.

Usage: PYTHONPATH=src python3 tools/attainability_sim.py [--days 30] [--objectives 1.1,4.2] [--variants strong] [--jobs 8]
       -> docs/completion/mastery-repair/attainability.md / .json (only when run over every objective and variant,
          or with --out)
Histories are in memory only; no learner file is read or written. Simulated behaviour, not learning outcomes.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import adaptive_session as session, history as hist_mod, mastery, sourcing  # noqa: E402

START = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)
SITTINGS_PER_DAY = 2
SITTING_HOURS = (0, 12)  # offsets from 09:00: 09:00 and 21:00
QUESTIONS_PER_SITTING = 20
MINUTES_PER_QUESTION = 1.5
DEFAULT_DAYS = 30
IMPROVE_DAYS = 10
OUT_DIR = ROOT / "docs" / "completion" / "mastery-repair"


def strong(day, rng):
    return True, "sure"


def improving(day, rng):
    p_miss = 0.15 * max(0.0, 1 - (day - 1) / (IMPROVE_DAYS - 1))
    return (False, "unsure") if rng.random() < p_miss else (True, "sure")


VARIANTS = {"strong": strong, "improving": improving}


@contextmanager
def memoized_static_loaders():
    """Memoize the pure static loaders concept_mastery calls on every read (content, never learner data)."""
    orig_reach, orig_cat, orig_compat = mastery.reachability, mastery.load_pbq_catalog, \
        mastery.load_history_compatibility
    cache = {}

    def reach(questions, policy=None, evidence_levels=None, pbqs=None, subskills=None, subitems=None):
        # Content-keyed (policy and subskills are re-read as new objects on every call); the cached tuple keeps
        # the keyed objects alive so their ids cannot be reused.
        key = (id(questions), json.dumps(policy, sort_keys=True, default=str), id(evidence_levels), id(pbqs),
               json.dumps(subskills, sort_keys=True, default=str), id(subitems))
        if key not in cache:
            cache[key] = (questions, evidence_levels, pbqs, subitems,
                          orig_reach(questions, policy, evidence_levels, pbqs, subskills, subitems))
        return cache[key][-1]
    catalog = orig_cat()
    compat = orig_compat()
    mastery.reachability = reach
    mastery.load_pbq_catalog = lambda: catalog
    mastery.load_history_compatibility = lambda: compat
    try:
        yield
    finally:
        mastery.reachability, mastery.load_pbq_catalog, mastery.load_history_compatibility = \
            orig_reach, orig_cat, orig_compat


def intended_targets(questions, objective, reach=None):
    """{concept_id: [intended dimension, ...]} for the objective's concepts (those with an assessment item)."""
    reach = reach or mastery.reachability(questions)
    concepts = {q.concept_id for q in questions if q.objective_id == objective and q.purpose == "assessment"}
    return {c: list(reach[c]["intended_dimensions"]) for c in sorted(concepts) if c in reach}


def _dim_items(questions, objective, policy, levels):
    """(concept, dimension) -> set of reviewed, non-retired assessment item IDs that mastery counts for it."""
    out = defaultdict(set)
    for q in questions:
        if q.objective_id != objective or q.purpose != "assessment" or session.learning.is_retired(q) \
                or sourcing._status(q) not in sourcing.VALIDATED:
            continue
        try:
            out[(q.concept_id, mastery.dimension_for(q, policy, levels))].add(q.question_id)
        except ValueError:
            continue
    return out


def simulate(objective, variant="strong", days=DEFAULT_DAYS, questions=None, seed=0, per_sitting=QUESTIONS_PER_SITTING,
             minutes=MINUTES_PER_QUESTION, stop_when_done=True):
    """One learner on one objective. Returns a result dict (JSON-serialisable)."""
    if questions is None:
        from security_plus_engine.main import QUESTIONS as questions
    behave = VARIANTS[variant]
    rng = random.Random(f"{objective}:{variant}:{seed}")
    policy, levels = mastery.load_policy(), mastery.load_evidence_levels()
    targets = intended_targets(questions, objective)
    by_id = {q.question_id: q for q in questions}
    history = []
    reached = {}  # (cid, dim) -> first day demonstrated
    counters = Counter()
    held_at_start = []
    day_done = None
    state = {}
    for day in range(1, days + 1):
        for offset in SITTING_HOURS[:SITTINGS_PER_DAY]:
            now = START + timedelta(days=day - 1, hours=offset)
            held_fn = mastery.spacing_holds(questions, history, now)
            held_at_start.append(sum(1 for q in questions if q.objective_id == objective
                                     and q.purpose == "assessment" and held_fn(q)))
            step = session.start(questions, history, (), now, objective)
            answered = 0
            while answered < per_sitting:
                if not step.question_id:
                    step = session.start(questions, history, (), now, objective)
                    if not step.question_id:
                        counters["no_servable_item"] += 1
                        break
                q = by_id[step.question_id]
                if q.question_id in {a["question_id"] for a in history}:
                    counters["repeat_review" if step.kind == "review" else "repeat_other"] += 1
                else:
                    counters["fresh_item"] += 1
                counters[f"kind_{step.kind}"] += 1
                correct, confidence = behave(day, rng)
                counters["misses"] += not correct
                answer = q.correct_answer if correct else q.correct_answer % 4 + 1
                record, nxt = session.after_answer(q, answer, confidence, history, (), now, step.to_dict(),
                                                   objective=objective, questions=questions)
                if "kept for a later sitting" in (nxt.explanation or ""):
                    counters["spacing_hold_deferrals"] += 1
                history.append(record)
                answered += 1
                counters["steps"] += 1
                now += timedelta(minutes=minutes)
                step = nxt
        state = mastery.concept_mastery(questions, history, (), now)
        for cid, dims in targets.items():
            for dim in dims:
                if (cid, dim) not in reached and state.get(cid, {}).get(dim, {}).get("level") == "demonstrated":
                    reached[(cid, dim)] = day
        if day_done is None and len(reached) == sum(len(d) for d in targets.values()):
            day_done = day
            if stop_when_done:
                break
    days_run = day
    items = _dim_items(questions, objective, policy, levels)
    seen = {a["question_id"] for a in history}
    final_held = mastery.spacing_holds(questions, history, now)
    rows = []
    for cid, dims in targets.items():
        for dim in dims:
            level = state.get(cid, {}).get(dim, {}).get("level", "none")
            row = {"concept_id": cid, "dimension": dim, "day_reached": reached.get((cid, dim)), "final_level": level}
            if row["day_reached"] is None:
                pool = items.get((cid, dim), set())
                strong_ids = {a["question_id"] for a in history if a["question_id"] in pool
                              and a.get("correct") is True and a.get("confidence") == "sure"}
                row.update(eligible_items=len(pool), served_items=len(pool & seen), sure_correct_items=len(strong_ids),
                           held_now=sum(final_held(by_id[x]) for x in pool),
                           reason=_reason(dim, level, pool, seen, strong_ids, state.get(cid, {})))
            rows.append(row)
    days_reached = [r["day_reached"] for r in rows if r["day_reached"] is not None]
    return {"objective": objective, "variant": variant, "days_run": days_run, "day_all_reached": day_done,
            "concepts": len(targets), "intended": len(rows), "reached": len(days_reached),
            "median_day": statistics.median(days_reached) if days_reached else None,
            "max_day": max(days_reached) if days_reached else None,
            "counters": dict(counters), "held_at_sitting_start_max": max(held_at_start, default=0),
            "held_at_sitting_start_total": sum(held_at_start),
            "by_dimension": {d: {"intended": sum(r["dimension"] == d for r in rows),
                                 "reached": sum(r["dimension"] == d and r["day_reached"] is not None for r in rows)}
                             for d in mastery.CORE},
            "never_reached": [r for r in rows if r["day_reached"] is None],
            "rows": rows}


def _reason(dim, level, pool, seen, strong_ids, cstate):
    if level == "at_risk":
        return "at_risk: threshold met but a miss is not yet cleared by fresh evidence"
    if dim == "foundational" and len(pool) < 2:
        higher = [d for d in mastery.CORE[1:] if cstate.get(d, {}).get("level") == "demonstrated"]
        return "foundational is implied only; no implying dimension demonstrated yet" if not higher else \
            "foundational implied but blocked (miss after implying evidence)"
    if not pool:
        return "no eligible item (static gap)"
    if not pool & seen:
        return "never served (selection did not reach this concept/dimension in the simulated time)"
    if len(pool - seen) and len(strong_ids) < 2:
        return "partly served; unserved items remain (time too short or selection)"
    if len(strong_ids) >= 2:
        return "2+ sure-correct items but spacing not met"
    return "all items served, fewer than 2 sure-correct (misses)"


def static_summary(questions):
    reach = mastery.reachability(questions)
    s = mastery.intended_summary(reach)
    mcq_only = sum(1 for r in reach.values() for d in r["intended_dimensions"]
                   if r[d]["mcq_items"] >= r[d]["needed"] or (d == "foundational" and r[d].get("basis") == "implied"))
    return {"concepts": s["concepts"], "complete_concepts": s["complete_concepts"],
            "intended_dimensions": sum(len(r["intended_dimensions"]) for r in reach.values()),
            "intended_reachable_by_mcq_alone": mcq_only, "by_dimension": s["by_dimension"],
            "advanced_applicable": s["advanced_applicable"]}


def objectives_of(questions):
    return sorted({q.objective_id for q in questions if q.purpose == "assessment"},
                  key=lambda o: tuple(int(x) for x in o.split(".")))


def render_md(report):
    lines = ["# Mastery attainability simulation", "",
             f"Generated by `tools/attainability_sim.py` (seeded, deterministic). Engine: real "
             f"`adaptive_session.start/after_answer` (spaced-review queue and spacing hold included), mastery policy "
             f"v{report['policy_version']}, installed `data/evidence_levels.json` and `data/pbq_subitems.json`. "
             "Simulated behaviour of the engine, NOT learning outcomes; AI-agent work, not SME verification.", "",
             "## Set-up", "",
             f"- One fresh learner per objective, adaptive session scoped to that objective; "
             f"{report['pace']['sittings_per_day']} sittings/day (09:00 and 21:00 UTC), "
             f"{report['pace']['questions_per_sitting']} questions per sitting, "
             f"{report['pace']['minutes_per_question']} min per question, up to {report['pace']['days']} days; stops "
             "once every intended dimension has been demonstrated.",
             "- `strong`: always correct, \"sure\". `improving`: misses 15% on day 1 falling linearly to 0% by day "
             f"{IMPROVE_DAYS} (misses answered \"unsure\"), otherwise correct and \"sure\".",
             "- Thresholds unchanged: >= 2 distinct reviewed items per dimension, first sure-correct answers >= 12 h "
             "apart, FR-01 fresh-evidence rule, foundational implied by a demonstrated higher dimension.", "",
             "## Static check", ""]
    st = report["static"]
    lines += [f"- {st['complete_concepts']}/{st['concepts']} concepts statically complete; "
              f"{st['intended_reachable_by_mcq_alone']}/{st['intended_dimensions']} intended dimensions are reachable "
              "from MCQs alone (or foundational implied), so PBQ evidence is never required for an intended "
              "dimension (the adaptive session does not serve PBQs).",
              f"- advanced_applicable: {st['advanced_applicable']}", "", "## Result", ""]
    for variant in report["variants"]:
        res = [r for r in report["results"] if r["variant"] == variant]
        tot, got = sum(r["intended"] for r in res), sum(r["reached"] for r in res)
        lines += [f"### {variant}: {got}/{tot} intended dimensions reached", "",
                  "| objective | concepts | intended | reached | median day | max day | all by day | steps | "
                  "no item | hold deferrals | review repeats | other repeats |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in res:
            c = r["counters"]
            lines.append(f"| {r['objective']} | {r['concepts']} | {r['intended']} | {r['reached']} | "
                         f"{r['median_day']} | {r['max_day']} | {r['day_all_reached'] or 'not reached'} | "
                         f"{c.get('steps', 0)} | {c.get('no_servable_item', 0)} | "
                         f"{c.get('spacing_hold_deferrals', 0)} | {c.get('repeat_review', 0)} | "
                         f"{c.get('repeat_other', 0)} |")
        lines += ["", "| dimension | intended | reached |", "|---|---|---|"]
        for d in mastery.CORE:
            i = sum(r["by_dimension"][d]["intended"] for r in res)
            g = sum(r["by_dimension"][d]["reached"] for r in res)
            lines.append(f"| {d} | {i} | {g} |")
        never = [n for r in res for n in r["never_reached"]]
        lines += ["", f"Never reached ({len(never)}):" if never else "Never reached: none.", ""]
        for n in never:
            lines.append(f"- {n['concept_id']} {n['dimension']} (final {n['final_level']}; "
                         f"{n['served_items']}/{n['eligible_items']} items served, {n['sure_correct_items']} "
                         f"sure-correct): {n['reason']}")
        lines.append("")
    if report.get("notes"):
        lines += ["## Findings", ""] + [f"- {n}" for n in report["notes"]] + [""]
    return "\n".join(lines)


def _job(spec):
    obj, variant, days, no_memo = spec
    from security_plus_engine.main import QUESTIONS
    t = time.time()
    ctx = memoized_static_loaders() if not no_memo else contextmanager(lambda: (yield))()
    with ctx:
        r = simulate(obj, variant, days=days, questions=QUESTIONS)
    r["seconds"] = round(time.time() - t, 1)
    print(f"{variant} {obj}: {r['reached']}/{r['intended']} by day {r['day_all_reached']} "
          f"(median {r['median_day']}, {r['counters'].get('steps')} steps, {r['seconds']} s)", flush=True)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS)
    ap.add_argument("--objectives", default="")
    ap.add_argument("--variants", default="strong,improving")
    ap.add_argument("--out", default="")
    ap.add_argument("--no-memo", action="store_true")
    ap.add_argument("--jobs", type=int, default=1, help="parallel processes (one objective/variant each)")
    ap.add_argument("--check-memo", action="store_true")
    ap.add_argument("--note", action="append", default=[])
    args = ap.parse_args(argv)
    from security_plus_engine.main import QUESTIONS
    if args.check_memo:
        plain = simulate("4.2", "improving", days=2, questions=QUESTIONS, stop_when_done=False)
        with memoized_static_loaders():
            memo = simulate("4.2", "improving", days=2, questions=QUESTIONS, stop_when_done=False)
        assert plain == memo, "memoized loaders changed the result"
        print("memo check: identical results")
        return 0
    objectives = [o for o in args.objectives.split(",") if o] or objectives_of(QUESTIONS)
    variants = [v for v in args.variants.split(",") if v]
    t0 = time.time()
    jobs = [(obj, variant, args.days, args.no_memo) for variant in variants for obj in objectives]
    if args.jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(args.jobs) as pool:
            results = list(pool.map(_job, jobs))
    else:
        results = [_job(j) for j in jobs]
    static = static_summary(QUESTIONS)
    report = {"policy_version": mastery.load_policy()["policy_version"],
              "pace": {"sittings_per_day": SITTINGS_PER_DAY, "questions_per_sitting": QUESTIONS_PER_SITTING,
                       "minutes_per_question": MINUTES_PER_QUESTION, "days": args.days, "start": START.isoformat()},
              "variants": variants, "static": static, "notes": args.note,
              "results": [{k: v for k, v in r.items() if k not in ("rows", "seconds")} |
                          {"day_reached": {f"{x['concept_id']}|{x['dimension']}": x["day_reached"] for x in r["rows"]}}
                          for r in results],
              "runtime_seconds": round(time.time() - t0, 1)}
    full = not args.objectives and set(variants) == set(VARIANTS)
    if args.out or full:
        base = Path(args.out) if args.out else OUT_DIR / "attainability"
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_suffix(".json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        base.with_suffix(".md").write_text(render_md(report), encoding="utf-8")
        print(f"wrote {base.with_suffix('.md')} and .json")
    tot = sum(r["intended"] for r in results)
    got = sum(r["reached"] for r in results)
    print(f"total {got}/{tot} intended dimensions reached; {round(time.time() - t0)} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
