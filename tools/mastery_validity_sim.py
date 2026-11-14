"""Mastery validity simulation (QUEUED #4 P2 "mastery validity via synthetic learners" and P3 transitions).

MEASUREMENT ONLY: the engine, the mastery policy (v7) and every threshold are used exactly as installed. Synthetic
learner histories are built in memory and judged by the REAL engine:
  * mastery.concept_mastery (installed data/evidence_levels.json, data/scenario_families.json, content revisions,
    PBQ maps, policy v7) for every objective ("scripted" learners: every eligible item, a fixed schedule);
  * adaptive_session.start / after_answer (real selection, review queue, spacing holds) for a documented
    representative sample of objectives ("adaptive" learners; full runs would take hours).
No learner file is read or written (run it from a temp cwd; nothing is written outside --out / the report dir).

Learner types (behaviour depends only on the item and what the learner has already been shown):
  memorizer    first showing of an item wrong ("guess"); re-answers each revealed item right and "sure" at +10 min,
               +1 d, +3 d, +6 d (always inside retention_gap_days of the previous showing)
  memorizer_long  the same learner re-drilling only every 8 days (>= retention_gap_days): measures the documented
               CX-2 delayed-retrieval allowance (limitation L-1), not counted as an engine violation
  guesser      random option, confidence "guess"; guesser_unsure: random, "unsure"; guesser_sure: random, "sure"
               (self-reported confidence cannot be verified: limitation L-2)
  definitions  right and "sure" on items whose reviewed level is foundational, wrong ("unsure") on every other item
  familiar     right and "sure" only on items whose independence unit (scenario family) was already shown to the
               learner, else wrong ("unsure"); familiar_ledger: one member of every multi-member family is SHOWN via
               an exposure-ledger row (e.g. a mock review) on day 0, then the learner answers the other members
  forgetter    masters the first half of each concept dimension (right, "sure"), stops for 50 days (> at_risk_after
               _days 45), then answers the rest plus delayed re-answers with 50% accuracy, always "sure"
  improver     accuracy 30% at the first sitting rising to 95% by sitting 10 (wrong answers "unsure"), then one
               consolidation pass 8 days later
  transfer     right and "sure" on every item including never-seen ones, over spaced sittings; one delayed
               retention pass 8 days after the last sitting
  mixed        (criterion "mixed results do not promote") 50% right, always "sure"

Scripted schedule: per (concept, dimension) the eligible items are ordered round-robin over independence units (one
member of each unit first) and capped at MAX_PER_DIM; item k of every (concept, dimension) is answered at sitting k,
sittings 12 h apart (seconds-level offsets inside a sitting). Evidence rows behind every "demonstrated" level are
classified (first exposure / delayed same item / unit-mate after reveal) and a counterfactual that treats a
sure-correct answer to an unshown family member within retention_gap_days of another member's showing as exposure
only (the unit-level analogue of FA-03) is computed IN THE TOOL to attribute promotions to defect MV-01. The engine
is not changed.

Usage: PYTHONPATH=src python3 tools/mastery_validity_sim.py [--adaptive-objectives 1.1,2.1,...] [--jobs 14]
         [--days 14] [--no-adaptive] [--out <base path>]
       -> docs/completion/mastery-validity/report.md / report.json
Synthetic behaviour of the engine, NOT learning outcomes of real learners.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from security_plus_engine import adaptive_session as session, evidence, history as hist_mod, mastery, sourcing  # noqa
import attainability_sim as att_sim  # noqa: E402  (reused: start time, sitting pattern)

START = att_sim.START
SITTING = timedelta(hours=12)
MAX_PER_DIM = 8
OUT_DIR = ROOT / "docs" / "completion" / "mastery-validity"
DEFAULT_ADAPTIVE = ("1.1", "2.1", "3.3", "4.2", "4.9", "5.5")  # one per domain + 4.9 (small, mixed-level); see report
GAP = None  # retention_gap_days as a timedelta, set from the policy at load
LEVELS = ("demonstrated", "at_risk", "emerging", "none")
NO_KNOWLEDGE = ("memorizer", "guesser", "guesser_unsure", "familiar", "familiar_ledger", "chain_memorizer")


# ------------------------------------------------------------------------------------------- static-loader memo
@contextmanager
def memoized_static_loaders():
    """attainability_sim.memoized_static_loaders, extended to the `families` keyword that concept_mastery passes
    when families are given explicitly (the counterfactuals below). Content loaders only, never learner data."""
    orig_reach, orig_cat, orig_compat = mastery.reachability, mastery.load_pbq_catalog, \
        mastery.load_history_compatibility
    cache = {}

    def reach(questions, policy=None, evidence_levels=None, pbqs=None, subskills=None, subitems=None, **kw):
        key = (id(questions), json.dumps(policy, sort_keys=True, default=str), id(evidence_levels), id(pbqs),
               json.dumps(subskills, sort_keys=True, default=str), id(subitems),
               json.dumps(kw.get("families"), sort_keys=True, default=str) if "families" in kw else None)
        if key not in cache:
            cache[key] = (questions, evidence_levels, pbqs, subitems,
                          orig_reach(questions, policy, evidence_levels, pbqs, subskills, subitems, **kw))
        return cache[key][-1]
    catalog, compat = orig_cat(), orig_compat()
    mastery.reachability = reach
    mastery.load_pbq_catalog = lambda: catalog
    mastery.load_history_compatibility = lambda: compat
    try:
        yield
    finally:
        mastery.reachability, mastery.load_pbq_catalog, mastery.load_history_compatibility = \
            orig_reach, orig_cat, orig_compat


# ----------------------------------------------------------------------------------------------------------- bank
class Bank:
    def __init__(self, questions=None, families=None):
        if questions is None:
            from security_plus_engine.main import QUESTIONS as questions
        global GAP
        self.questions = list(questions)
        self.policy = mastery.load_policy()
        GAP = timedelta(days=self.policy["retention_gap_days"])
        self.levels = mastery.load_evidence_levels()
        self.families = evidence.load_families() if families is None else families
        self.units = evidence.unit_map(self.questions, self.families)
        self.by_id = {q.question_id: q for q in self.questions}
        self.dim = {}
        valid = []
        for q in self.questions:
            if q.purpose != "assessment" or session.learning.is_retired(q) \
                    or sourcing._status(q) not in sourcing.VALIDATED:
                continue
            try:
                self.dim[q.question_id] = mastery.dimension_for(q, self.policy, self.levels)
            except ValueError:
                continue
            valid.append(q)
        self.valid = valid
        self.reach = mastery.reachability(self.questions, self.policy, self.levels)
        groups = defaultdict(lambda: defaultdict(list))
        for q in sorted(valid, key=lambda x: x.question_id):
            groups[(q.concept_id, self.dim[q.question_id])][self.unit(q)].append(q)
        self.plan = {}
        for key, by_unit in sorted(groups.items()):
            lists = [by_unit[u] for u in sorted(by_unit, key=lambda u: by_unit[u][0].question_id)]
            order, i = [], 0
            while len(order) < MAX_PER_DIM and any(i < len(x) for x in lists):
                order += [x[i] for x in lists if i < len(x)]
                i += 1
            self.plan[key] = order[:MAX_PER_DIM]
        self.objective_of = {q.concept_id: q.objective_id for q in valid}

    def unit(self, q):
        return self.units.get(q.question_id, q.question_id)

    def concepts(self, objectives=None):
        return sorted({c for (c, _d) in self.plan if objectives is None or self.objective_of[c] in objectives})


def record(q, t, correct, confidence, answer=None, extras=None):
    if answer is None:
        answer = q.correct_answer if correct else q.correct_answer % len(q.options) + 1
    return hist_mod.create_attempt_record(q, answer, answer == q.correct_answer, confidence, extras=extras,
                                          timestamp=t.isoformat())


def page_rows(history, where="adaptive_quiz", session_id=None):
    """The exposure-ledger rows the REAL pages write around each answer, built by the production row builder
    (test_sessions._ledger_row, the row reveal_gate.question_feedback writes; round 11: it names the attempt and the
    version revealed) one second after the answer, and for an Adaptive Session answer its owner-tagged showing as
    web_service.record_adaptive_showing writes it (with the session and version), 30 s before. Used for the SCRIPTED
    learners and the transition checks, whose histories are built in memory (thousands of answers per learner; the
    adaptive learners use the production writers themselves: adaptive_run / page_answer). Returns (history with
    attempt ids, rows)."""
    from security_plus_engine import test_sessions as ts
    out, rows = [], []
    for n, a in enumerate(sorted(history, key=lambda r: r["timestamp"])):
        a = dict(a)
        a.setdefault("attempt_id", f"sim-{n}-{a['question_id']}")
        t = datetime.fromisoformat(a["timestamp"])
        aid, qid = a["attempt_id"], a["question_id"]
        sitting = session_id or aid
        fp = a.get("content_fingerprint")
        if where == "adaptive_session":
            row = {"record_type": "exposure", "exposure_id": f"adaptive_shown:{sitting}:{aid}:{qid}",
                   "item_id": qid, "kind": "mcq", "context": "adaptive_open", "owner_attempt_id": aid,
                   "timestamp": (t - timedelta(seconds=30)).isoformat(), "session_id": sitting}
            if fp:
                row["content_fingerprint"] = fp
            rows.append(row)
        when = t + timedelta(seconds=1)
        rows.append(ts._ledger_row(f"reveal_{where}", sitting, f"{aid}:{when.strftime('%Y%m%dT%H%M')}", qid, "mcq",
                                   when.isoformat(), attempt_id=aid, content_fingerprint=fp))
        out.append(a)
    return out, rows


def schedule(bank, concepts, start=START, items=None):
    """[(time, sitting index, question)] for the scripted schedule (time order)."""
    out = []
    keys = [k for k in sorted(bank.plan) if k[0] in concepts]
    for j, key in enumerate(keys):
        for k, q in enumerate(items(key) if items else bank.plan[key]):
            out.append((start + k * SITTING + timedelta(seconds=j), k, q))
    return sorted(out, key=lambda r: (r[0], r[2].question_id))


def evaluate(bank, history, now, exposures=None, families=None):
    kw = {} if families is None else {"families": families}
    return mastery.concept_mastery(bank.questions, sorted(history, key=lambda a: a["timestamp"]), (), now,
                                   exposures=exposures if exposures is not None else {}, **kw)


# ---------------------------------------------------------------------------------------------- scripted learners
def _last(history):
    return max(datetime.fromisoformat(a["timestamp"]) for a in history)


def scripted(bank, learner, concepts, seed=0):
    """Returns {"checkpoints": {name: (now, history, ledger_rows)}} for one scripted learner over `concepts`."""
    rng = random.Random(f"{learner}:{seed}")
    hist, ledger, cps = [], [], {}
    sched = schedule(bank, concepts)
    if learner in ("transfer", "definitions", "mixed", "guesser", "guesser_unsure", "guesser_sure"):
        for t, k, q in sched:
            if learner == "transfer":
                hist.append(record(q, t, True, "sure"))
            elif learner == "definitions":
                ok = bank.dim[q.question_id] == "foundational"
                hist.append(record(q, t, ok, "sure" if ok else "unsure"))
            elif learner == "mixed":
                hist.append(record(q, t, rng.random() < 0.5, "sure"))
            else:
                conf = {"guesser": "guess", "guesser_unsure": "unsure", "guesser_sure": "sure"}[learner]
                hist.append(record(q, t, None, conf, answer=rng.randint(1, len(q.options))))
                if learner != "guesser_sure":  # a second random pass 8 days later (repeats never help a guesser)
                    hist.append(record(q, t + timedelta(days=8), None, conf, answer=rng.randint(1, len(q.options))))
        end = _last(hist)
        if learner == "transfer":
            cps["end"] = (end + timedelta(days=1), list(hist), [])
            t0 = end + timedelta(days=8)
            for j, key in enumerate(k for k in sorted(bank.plan) if k[0] in concepts):
                q = bank.plan[key][0]  # delayed retrieval of the first item (shown >= 8 days ago)
                hist.append(record(q, t0 + timedelta(seconds=j), True, "sure"))
            cps["retention"] = (_last(hist) + timedelta(hours=1), list(hist), [])
        else:
            cps["end"] = (end + timedelta(days=1), list(hist), [])
    elif learner in ("memorizer", "memorizer_long"):
        offs = [timedelta(minutes=10), timedelta(days=1), timedelta(days=3), timedelta(days=6)] \
            if learner == "memorizer" else [timedelta(days=8), timedelta(days=16)]
        for t, k, q in sched:
            hist.append(record(q, t, False, "guess"))
            for o in offs:
                hist.append(record(q, t + o, True, "sure"))
        cps["end"] = (_last(hist) + timedelta(hours=1), list(hist), [])
    elif learner == "familiar":
        shown = set()
        for t, k, q in sched:
            u = bank.unit(q)
            hist.append(record(q, t, u in shown, "sure" if u in shown else "unsure"))
            shown.add(u)
        cps["end"] = (_last(hist) + timedelta(days=1), list(hist), [])
    elif learner == "familiar_ledger":
        reps = {}
        for key in sorted(bank.plan):
            if key[0] not in concepts:
                continue
            for q in bank.plan[key]:
                reps.setdefault(bank.unit(q), q)
        multi = {u for u, n in Counter(bank.unit(q) for q in bank.valid if q.concept_id in concepts).items() if n > 1}
        t_show = START - timedelta(hours=1)
        rep_ids = {reps[u].question_id for u in multi if u in reps}
        ledger = [{"record_type": "exposure", "item_id": i, "timestamp": t_show.isoformat()} for i in sorted(rep_ids)]
        for t, k, q in sched:
            if q.question_id in rep_ids:
                continue
            ok = bank.unit(q) in multi
            hist.append(record(q, t, ok, "sure" if ok else "unsure"))
        cps["end"] = (_last(hist) + timedelta(days=1), list(hist), ledger)
    elif learner == "forgetter":
        first = lambda key: bank.plan[key][:max(2, (len(bank.plan[key]) + 1) // 2)]  # noqa: E731
        rest = lambda key: bank.plan[key][len(first(key)):]  # noqa: E731
        for t, k, q in schedule(bank, concepts, items=first):
            hist.append(record(q, t, True, "sure"))
        end = _last(hist)
        cps["mastered"] = (end + timedelta(days=1), list(hist), [])
        cps["after_50_days"] = (end + timedelta(days=50), list(hist), [])
        back = end + timedelta(days=50)
        for t, k, q in schedule(bank, concepts, start=back, items=lambda key: rest(key) + first(key)):
            ok = rng.random() < 0.5
            hist.append(record(q, t, ok, "sure"))
        cps["mixed_return"] = (_last(hist) + timedelta(days=1), list(hist), [])
    elif learner == "improver":
        for t, k, q in sched:
            p = 0.3 + 0.65 * min(1.0, k / 9)
            ok = rng.random() < p
            hist.append(record(q, t, ok, "sure" if ok else "unsure"))
        end = _last(hist)
        cps["ramp_end"] = (end + timedelta(days=1), list(hist), [])
        t0 = end + timedelta(days=8)  # consolidation: every item once more, now known (delayed >= 8 days)
        for t, k, q in schedule(bank, concepts, start=t0):
            hist.append(record(q, t, True, "sure"))
        cps["consolidated"] = (_last(hist) + timedelta(days=1), list(hist), [])
    else:
        raise ValueError(learner)
    return cps


# ------------------------------------------------------------------------------------------- evidence attribution
def _exposure_times(history, ledger):
    """{item: sorted [(time, owner attempt or None)]}: every showing with the answer it belongs to (an answer row,
    an Adaptive showing's owner_attempt_id, a reveal row's attempt_id / its sitting when that is an attempt id)."""
    aids = {a.get("attempt_id") for a in history}
    times = defaultdict(list)
    for a in history:
        times[a["question_id"]].append((datetime.fromisoformat(a["timestamp"]), a.get("attempt_id")))
    for r in ledger:
        owner = r.get("owner_attempt_id") or r.get("attempt_id") or (r.get("sitting") if r.get("sitting") in aids
                                                                     else None)
        times[r["item_id"]].append((datetime.fromisoformat(r["timestamp"]), owner))
    return {k: sorted(v, key=lambda x: x[0]) for k, v in times.items()}


def classify_rows(bank, history, ledger):
    """{(question_id, iso time): class} for every sure-correct answer: first_exposure | delayed_same_item |
    revealed_repeat | unit_mate_within_gap (MV-01 class) | unit_mate_delayed (a sibling answered >= retention_gap_days
    after its family was shown: the gap boundary, L-1u). Round 11: the answer's OWN showings (its Adaptive showing,
    its answer row, its reveal) are never "previous" (the classifier used to count the page's own showing)."""
    item_times = _exposure_times(history, ledger)
    unit_times = defaultdict(list)
    for qid, ts_ in item_times.items():
        q = bank.by_id.get(qid)
        for t, owner in ts_:
            unit_times[bank.unit(q) if q else qid].append((t, qid, owner))
    out = {}
    for a in history:
        if not (a.get("correct") is True and a.get("confidence") == "sure"):
            continue
        q, t, aid = bank.by_id[a["question_id"]], datetime.fromisoformat(a["timestamp"]), a.get("attempt_id")
        prev = [x for x, owner in item_times[q.question_id] if x < t and (owner is None or owner != aid)]
        if prev:
            cls = "delayed_same_item" if t - prev[-1] >= GAP else "revealed_repeat"
        else:
            mates = [x for x, qid, owner in unit_times[bank.unit(q)] if qid != q.question_id and x < t]
            cls = "first_exposure" if not mates else \
                ("unit_mate_within_gap" if t - max(mates) < GAP else "unit_mate_delayed")
        out[(q.question_id, a["timestamp"])] = cls
    return out


def unit_fa03_counterfactual(bank, history, ledger):
    """The tool-side counterfactual for MV-01: sure-correct answers classified unit_mate_within_gap become exposure
    only (moved to ledger rows). Returns (history, ledger)."""
    cls = classify_rows(bank, history, ledger)
    keep, extra = [], list(ledger)
    for a in history:
        if cls.get((a["question_id"], a["timestamp"])) == "unit_mate_within_gap":
            extra.append({"record_type": "exposure", "item_id": a["question_id"], "timestamp": a["timestamp"]})
        else:
            keep.append(a)
    return keep, extra


def ledger_exposures(ledger, now):
    return evidence.collect_exposures(ledger=ledger, now=now) if ledger else {}


def summarise(bank, state, concepts, history=None, ledger=()):
    """Per objective x dimension level counts over planned (concept, dimension) pairs, plus intended stats."""
    by_obj = defaultdict(lambda: defaultdict(Counter))
    intended = Counter()
    implied = 0
    cls = classify_rows(bank, history, ledger) if history is not None else {}
    causes = Counter()
    demonstrated_keys = []
    for c in concepts:
        obj = bank.objective_of[c]
        cs = state.get(c, {})
        r = bank.reach.get(c, {})
        for d in mastery.CORE:
            if (c, d) not in bank.plan and not (d == "foundational" and r):
                continue
            lvl = cs.get(d, {}).get("level", "none")
            by_obj[obj][d][lvl] += 1
            if lvl == "demonstrated":
                demonstrated_keys.append((c, d))
                if cs[d].get("basis") == "implied":
                    implied += 1
                kinds = {cls.get((e["question_id"], e["time"])) for e in cs[d]["evidence"]
                         if e.get("correct") and e.get("confidence") == "sure"} - {None}
                causes["+".join(sorted(kinds)) or "implied"] += 1
        by_obj[obj]["retention"][cs.get("retention", {}).get("level", "none")] += 1
        for d in r.get("intended_dimensions", ()):
            if r[d]["reachable"]:
                intended["reachable"] += 1
                intended["demonstrated"] += cs.get(d, {}).get("level") == "demonstrated"
        if r.get("advanced_applicable") is False and cs.get("advanced", {}).get("level") == "demonstrated":
            intended["advanced_demonstrated_not_applicable"] += 1
    totals = defaultdict(Counter)
    for obj in by_obj:
        for d, cnt in by_obj[obj].items():
            totals[d].update(cnt)
    return {"by_objective": {o: {d: dict(c) for d, c in v.items()} for o, v in sorted(by_obj.items(), key=_okey)},
            "totals": {d: dict(c) for d, c in totals.items()}, "intended": dict(intended),
            "foundational_implied": implied, "demonstrated_evidence_classes": dict(causes),
            "demonstrated": demonstrated_keys}


def _okey(item):
    return tuple(int(x) for x in item[0].split("."))


def inappropriate(learner, summary, cp_name):
    """Count of demonstrated (concept, dimension) pairs this learner type must never reach, by rule."""
    dem = summary["demonstrated"]
    if learner in NO_KNOWLEDGE:
        return len(dem)
    if learner == "definitions":
        return sum(d != "foundational" for _c, d in dem) + summary["foundational_implied"]
    if learner == "forgetter" and cp_name == "after_50_days":
        return len(dem)
    return 0


SCRIPTED = ("transfer", "improver", "forgetter", "memorizer", "memorizer_long", "guesser", "guesser_unsure",
            "guesser_sure", "definitions", "familiar", "familiar_ledger", "mixed")


def run_scripted(bank, learner, concepts):
    out = {}
    for name, (now, history, ledger) in scripted(bank, learner, concepts).items():
        history, page = page_rows(history)  # round 10: the reveal rows every real page writes
        ledger = list(ledger) + page
        state = evaluate(bank, history, now, ledger_exposures(ledger, now))
        s = summarise(bank, state, concepts, history, ledger)
        s["inappropriate"] = inappropriate(learner, s, name)
        s["attempts"] = len(history)
        if learner in ("familiar", "familiar_ledger") or s["demonstrated_evidence_classes"].get(
                "unit_mate_within_gap"):
            h2, l2 = unit_fa03_counterfactual(bank, history, ledger)
            s2 = summarise(bank, evaluate(bank, h2, now, ledger_exposures(l2, now)), concepts, h2, l2)
            s["counterfactual_unit_fa03"] = {"demonstrated": len(s2["demonstrated"]),
                                             "inappropriate": inappropriate(learner, s2, name)}
        if learner in ("familiar", "familiar_ledger"):
            s3 = summarise(bank, evaluate(bank, history, now, ledger_exposures(ledger, now), families={}),
                           concepts, history, ledger)
            s["counterfactual_no_families"] = {"demonstrated": len(s3["demonstrated"])}
        if learner == "forgetter" and name == "after_50_days":
            before = set(map(tuple, out["mastered"]["demonstrated"]))
            s["mastered_now_at_risk"] = sum(state.get(c, {}).get(d, {}).get("level") == "at_risk" for c, d in before)
            s["mastered_count"] = len(before)
        s["demonstrated"] = [list(x) for x in s["demonstrated"]]
        out[name] = s
    return out


# ---------------------------------------------------------------------------------------------- adaptive learners
class Ctx:
    def __init__(self, bank, rng):
        self.bank, self.rng = bank, rng
        self.seen, self.seen_units = set(), set()


def behaviour(learner):
    def wrong(q):
        return q.correct_answer % len(q.options) + 1

    def f(q, day, c):
        key, b = q.correct_answer, c.bank
        if learner == "transfer":
            return key, "sure"
        if learner == "memorizer":
            return (key, "sure") if q.question_id in c.seen else (wrong(q), "guess")
        if learner == "guesser":
            return c.rng.randint(1, len(q.options)), "guess"
        if learner == "definitions":
            return (key, "sure") if b.dim.get(q.question_id) == "foundational" else (wrong(q), "unsure")
        if learner == "familiar":
            return (key, "sure") if b.unit(q) in c.seen_units else (wrong(q), "unsure")
        if learner == "chain_memorizer":
            # round 11 (MODES10-01): knows nothing; answers "sure" with the key only when the page has revealed the
            # item's FAMILY (the item or a sibling) to it, else guesses wrong
            return (key, "sure") if b.unit(q) in c.seen_units else (wrong(q), "guess")
        if learner == "forgetter":
            if day <= 10:
                return key, "sure"
            return (key, "sure") if c.rng.random() < 0.5 else (wrong(q), "sure")
        if learner == "improver":
            p = 0.3 + 0.65 * min(1.0, (day - 1) / 9)
            return (key, "sure") if c.rng.random() < p else (wrong(q), "unsure")
        raise ValueError(learner)
    return f


ADAPTIVE = ("transfer", "improver", "forgetter", "memorizer", "guesser", "definitions", "familiar", "chain_memorizer")


def active_days(learner, days):
    if learner == "forgetter":
        return list(range(1, 11)) + list(range(61, 71))
    return list(range(1, (days + 7 if learner in ("transfer", "improver") else days) + 1))


# --------------------------------------------------------------- round 11 (C5): page-written adaptive histories
_REAL_DT = datetime


class _Clock:
    current = START

    @classmethod
    def advance(cls, **kw):
        cls.current = cls.current + timedelta(**kw)
        return cls.current


class _DTMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, _REAL_DT)

    def __subclasscheck__(cls, sub):
        return issubclass(sub, _REAL_DT)


class _SimDateTime(_REAL_DT, metaclass=_DTMeta):
    @classmethod
    def now(cls, tz=None):
        t = _Clock.current
        return t.astimezone(tz) if tz is not None else t.replace(tzinfo=None)


@contextmanager
def page_world(start=START):
    """Round 11 (C5): a temporary data dir and a controlled clock, so the PRODUCTION writers (web_service, the reveal
    gate, the exposure ledger) write the files exactly as the pages do, at simulated times. Process-local; restores
    every patched name on exit. Learner data is never touched (the temp dir replaces every data path)."""
    import datetime as dt_mod
    import tempfile
    from security_plus_engine import web_service as ws
    tmp = tempfile.TemporaryDirectory(prefix="spe-mv-")
    d = Path(tmp.name)
    saved = []

    def setattr_(obj, name, value):
        saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)
    for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                        ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                        ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
        setattr_(ws, name, d / fname)
    _Clock.current = start
    setattr_(dt_mod, "datetime", _SimDateTime)
    for name, mod in list(sys.modules.items()):
        if name.startswith("security_plus_engine") and getattr(mod, "datetime", None) is _REAL_DT:
            setattr_(mod, "datetime", _SimDateTime)
    try:
        yield d
    finally:
        for obj, name, value in reversed(saved):
            setattr(obj, name, value)
        tmp.cleanup()


def page_answer(q, answer, confidence, session_id, step, objective, pool, read_seconds=30):
    """One Adaptive Session answer exactly as web_app.page_adaptive writes it: the owner-tagged showing BEFORE
    display, after_answer at the page's now, ws.record_attempt with the JUDGED timestamp (round 11, U5), then the
    reveal gate's feedback row. Returns (saved record, next step)."""
    from security_plus_engine import reveal_gate as gate, test_sessions as ts, web_service as ws
    aid = ws.new_attempt_id()
    fp = ts.shown_version(q.question_id)
    ws.record_adaptive_showing(session_id, aid, q.question_id)
    _Clock.advance(seconds=read_seconds)
    rec, nxt = session.after_answer(q, answer, confidence, ws.read_history(), ws.read_pbq_history(), _Clock.current,
                                    step, session_id=session_id, objective=objective, questions=pool,
                                    exposures=ws.exposure_map(), attempt_id=aid)
    _Clock.advance(seconds=2)
    extras = {k: rec.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
    saved, _ = ws.record_attempt(q, answer, confidence, aid, extras=extras, timestamp=rec["timestamp"])
    _Clock.advance(seconds=1)
    gate.question_feedback(q.question_id, saved["answer"], where="adaptive_session", sitting=session_id, ref=aid,
                           shown_fingerprint=fp)
    return saved, nxt


def adaptive_run(bank, objective, learner, days=14, per_sitting=20, minutes=1.5, seed=0, keep=None):
    """Round 11 (C5): the adaptive learner on PAGE-WRITTEN histories: every sitting is a new Adaptive session (its own
    session id; earlier unanswered showings closed as "Start adaptive session" does), served from the eligible pool
    the page uses, and every answer written by the production writers under the controlled clock (page_answer).
    Checkpoints are evaluated from the files on disk. `keep`: a directory to copy the final data files into (for the
    old-vs-new verdict diff and the B-27 measurements)."""
    import shutil
    from security_plus_engine import test_sessions as ts, web_service as ws
    rng = random.Random(f"{objective}:{learner}:{seed}")
    ctx, behave = Ctx(bank, rng), behaviour(learner)
    by_id = bank.by_id
    pool = [q for q in bank.questions if ts.eligible_mcq(q)]
    concepts = bank.concepts({objective})
    cps, mods = {}, Counter()
    steps = 0
    with page_world(START) as d:
        def snapshot(now):
            return (now, ws.read_history(), ws.read_exposure_ledger())
        for day in active_days(learner, days):
            for offset in att_sim.SITTING_HOURS[:att_sim.SITTINGS_PER_DAY]:
                _Clock.current = START + timedelta(days=day - 1, hours=offset)
                sid = ws.new_attempt_id()[:12]
                ws.close_orphaned_adaptive_showings(ws.read_history())
                step = session.start(pool, ws.read_history(), (), _Clock.current, objective,
                                     exposures=ws.exposure_map())
                n = 0
                while n < per_sitting:
                    if not step.question_id:
                        step = session.start(pool, ws.read_history(), (), _Clock.current, objective,
                                             exposures=ws.exposure_map())
                        if not step.question_id:
                            break
                    q = by_id[step.question_id]
                    ans, conf = behave(q, day, ctx)
                    rec, nxt = page_answer(q, ans, conf, sid, step.to_dict(), objective, pool)
                    for m in (rec.get("adaptive_decision") or {}).get("modifiers") or []:
                        mods[m.split(":")[0]] += 1
                    ctx.seen.add(q.question_id)
                    ctx.seen_units.add(bank.unit(q))
                    n += 1
                    steps += 1
                    _Clock.advance(seconds=max(minutes * 60 - 33, 0))
                    step = nxt
            if learner == "forgetter" and day == 10:
                cps["mastered"] = snapshot(START + timedelta(days=10))
                cps["after_50_days"] = snapshot(START + timedelta(days=60))
        cps["end"] = snapshot(START + timedelta(days=active_days(learner, days)[-1]))
        if keep:
            dest = Path(keep) / f"{objective}_{learner}"
            dest.mkdir(parents=True, exist_ok=True)
            for f in d.glob("*.json"):
                shutil.copy(f, dest / f.name)
            (dest / "meta.json").write_text(json.dumps({"now": cps["end"][0].isoformat(), "objective": objective,
                                                        "learner": learner}), encoding="utf-8")
    out = {"objective": objective, "learner": learner, "steps": steps, "modifiers": dict(mods), "checkpoints": {}}
    for name, (now, h, led) in cps.items():
        state = evaluate(bank, h, now, ledger_exposures(led, now))
        s = summarise(bank, state, concepts, h, led)
        s["inappropriate"] = inappropriate(learner, s, name)
        s["in_gap_acceptances"] = in_gap_acceptances(bank, h, led, now)
        if s["demonstrated_evidence_classes"].get("unit_mate_within_gap") or learner in ("familiar", "chain_memorizer"):
            h2, l2 = unit_fa03_counterfactual(bank, h, led)
            s2 = summarise(bank, evaluate(bank, h2, now, ledger_exposures(l2, now)), concepts, h2, l2)
            s["counterfactual_unit_fa03"] = {"demonstrated": len(s2["demonstrated"]),
                                             "inappropriate": inappropriate(learner, s2, name)}
        if learner == "forgetter" and name == "after_50_days":
            before = {tuple(x) for x in out["checkpoints"]["mastered"]["demonstrated"]}
            s["mastered_now_at_risk"] = sum(state.get(c, {}).get(d, {}).get("level") == "at_risk" for c, d in before)
            s["mastered_count"] = len(before)
        s["demonstrated"] = [list(x) for x in s["demonstrated"]]
        out["checkpoints"][name] = s
    return out


def in_gap_acceptances(bank, history, ledger, now):
    """Round 11: sure-correct answers ACCEPTED as evidence although a showing of their independence unit (another
    member, any mode, the learner's own earlier answers included; never the answer's own showing) lies less than
    retention_gap_days before them. For a learner who knows nothing (memorizer, familiar, chain_memorizer) every
    such acceptance is credit for a key the engine itself revealed; for an honest learner it is a sibling answered
    after its mate's honest answer (allowed by the current rule). Returns {"accepted", "in_gap", "items"}."""
    ctx = evidence.build_context(bank.questions, history, (), (), ledger, now=now, session_showings=[])
    ui = ctx.unit_index
    acc = gap_n = 0
    items = []
    for a in history:
        if not (a.get("confidence") == "sure" and a.get("correct") is True):
            continue
        if not ctx.verdict(a).eligible:
            continue
        acc += 1
        t = hist_mod_utc(a["timestamp"])
        prev = evidence.unit_previous_exposure(ctx.exposures, ui, a["question_id"], t, evidence.own_tags(a))
        if prev is not None and t - prev < GAP:
            gap_n += 1
            if len(items) < 25:
                items.append([a["question_id"], round((t - prev).total_seconds() / 86400, 2)])
    return {"accepted": acc, "in_gap": gap_n, "items": items}


def hist_mod_utc(stamp):
    from security_plus_engine.learning import utc_time
    return utc_time(stamp)


def _adaptive_job(spec):
    obj, learner, days = spec[:3]
    keep = spec[3] if len(spec) > 3 else None
    t = time.time()
    with memoized_static_loaders():
        r = adaptive_run(Bank(), obj, learner, days, keep=keep)
    r["seconds"] = round(time.time() - t, 1)
    e = r["checkpoints"]["end"]
    print(f"adaptive {learner} {obj}: {r['steps']} steps, demonstrated {len(e['demonstrated'])}, "
          f"inappropriate {e['inappropriate']} ({r['seconds']} s)", flush=True)
    return r


# ------------------------------------------------------------------------------------------- transition checks (P3)
def _pick_singletons(bank, n=4, dim=None):
    """(concept, dimension, [n items]) whose items are each their own unit (no family), all one concept/dimension."""
    groups = defaultdict(list)
    for q in sorted(bank.valid, key=lambda x: x.question_id):
        if bank.unit(q).startswith("family:"):
            continue
        groups[(q.concept_id, bank.dim[q.question_id])].append(q)
    for (c, d), qs in sorted(groups.items()):
        if len(qs) >= n and (dim is None or d == dim):
            return c, d, qs[:n]
    raise LookupError("no concept dimension with enough singleton items")


def _pick_family_pair(bank):
    """(concept, dim, A, B, [singletons]): A, B in ONE family in the same concept/dimension, plus singleton units."""
    groups = defaultdict(lambda: defaultdict(list))
    for q in sorted(bank.valid, key=lambda x: x.question_id):
        groups[(q.concept_id, bank.dim[q.question_id])][bank.unit(q)].append(q)
    for (c, d), units in sorted(groups.items()):
        fams = [v for u, v in units.items() if u.startswith("family:") and len(v) >= 2]
        singles = [v[0] for u, v in units.items() if not u.startswith("family:")]
        if fams and len(fams[0]) >= 2:
            return c, d, fams[0][0], fams[0][1], singles, fams[0]
    raise LookupError("no family with two members in one concept dimension")


def _pick_cross_member(bank):
    """(concept, dim, (rep1, mate1), (rep2, mate2)): two different families of one concept, each with a member in
    `dim` (the mate) and another member (the rep, any dimension)."""
    byunit = defaultdict(list)
    for q in sorted(bank.valid, key=lambda x: x.question_id):
        byunit[bank.unit(q)].append(q)
    for cid in sorted({q.concept_id for q in bank.valid}):
        for d in mastery.CORE:
            pairs = []
            for u, v in sorted(byunit.items()):
                if not u.startswith("family:") or v[0].concept_id != cid:
                    continue
                inside = [q for q in v if bank.dim[q.question_id] == d]
                if inside:
                    pairs.append((next(q for q in v if q is not inside[0]), inside[0]))
            if len(pairs) >= 2:
                return cid, d, pairs[0], pairs[1]
    raise LookupError("no concept with two families reaching one dimension")


def _lvl(bank, hist, now, cid, dim, exposures=None, families=None, field="level"):
    hist, page = page_rows(hist)  # round 10: the reveal rows the real page writes after each answer
    exposures = evidence.collect_exposures(ledger=page, now=now).merged(exposures or {}, now)
    st = evaluate(bank, hist, now, exposures, families).get(cid, {})
    return st.get(dim, {}).get(field, "none") if dim else st


def transition_checks(bank=None):
    """[{id, criterion, scenario, expected, observed, ok}] on real reviewed items through concept_mastery."""
    bank = bank or Bank()
    T = START
    h = timedelta(hours=1)
    rows = []

    def check(cid_, criterion, scenario, expected, observed):
        ok = observed in expected if isinstance(expected, (set, tuple, list)) else observed == expected
        rows.append({"id": cid_, "criterion": criterion, "scenario": scenario,
                     "expected": sorted(expected) if isinstance(expected, (set, tuple)) else expected,
                     "observed": observed, "ok": bool(ok)})

    c, d, (A, B, C, D) = _pick_singletons(bank, 4, "application")
    L = lambda hist, now, **k: _lvl(bank, hist, now, c, d, **k)  # noqa: E731
    later = T + timedelta(days=2)
    # T1 promotion requires sufficient eligible evidence
    check("T1a", "promotion", "one sure-correct item", "emerging", L([record(A, T, True, "sure")], later))
    check("T1b", "promotion", "two units 11 h apart", "emerging",
          L([record(A, T, True, "sure"), record(B, T + 11 * h, True, "sure")], later))
    check("T1c", "promotion", "two units 12 h apart", "demonstrated",
          L([record(A, T, True, "sure"), record(B, T + 12 * h, True, "sure")], later))
    check("T1d", "promotion", "two units 13 h apart, second 'unsure'", "emerging",
          L([record(A, T, True, "sure"), record(B, T + 13 * h, True, "unsure")], later))
    check("T1e", "promotion", "two units 13 h apart, second 'guess'", "emerging",
          L([record(A, T, True, "sure"), record(B, T + 13 * h, True, "guess")], later))
    check("T1f", "promotion", "same item twice 13 h apart", "emerging",
          L([record(A, T, True, "sure"), record(A, T + 13 * h, True, "sure")], later))
    check("T1g", "promotion", "second unit answered as provisional practice", "emerging",
          L([record(A, T, True, "sure"), record(B, T + 13 * h, True, "sure", extras={"provisional": True})], later))
    check("T1h", "promotion", "second item a wrong answer recorded correct=True (inconsistent record)", "emerging",
          L([record(A, T, True, "sure"), {**record(B, T + 13 * h, False, "sure"), "correct": True}], later))
    # T2 mixed results
    check("T2a", "mixed", "A right, B wrong 13 h later", "emerging",
          L([record(A, T, True, "sure"), record(B, T + 13 * h, False, "sure")], later))
    check("T2b", "mixed", "A right, B right (13 h), C wrong (26 h)", "at_risk",
          L([record(A, T, True, "sure"), record(B, T + 13 * h, True, "sure"), record(C, T + 26 * h, False, "sure")],
            later))
    check("T2c", "mixed", "A wrong, B right, C right 13 h later (miss before the evidence; policy clears it)",
          "demonstrated",
          L([record(A, T, False, "sure"), record(B, T + h, True, "sure"), record(C, T + 14 * h, True, "sure")], later))
    check("T2d", "mixed", "A right, A wrong, B right 13 h later (A's latest is a miss)", "emerging",
          L([record(A, T, True, "sure"), record(A, T + h, False, "sure"), record(B, T + 14 * h, True, "sure")], later))
    base = [record(A, T, True, "sure"), record(B, T + 13 * h, True, "sure")]
    # T3 regression / at_risk
    check("T3a", "regression", "demonstrated, then one miss on a third unit", "at_risk",
          L(base + [record(C, T + 2 * 24 * h, False, "sure")], T + timedelta(days=3)))
    check("T3b", "regression", "demonstrated, then two consecutive misses", "at_risk",
          L(base + [record(C, T + 48 * h, False, "sure"), record(D, T + 49 * h, False, "sure")],
            T + timedelta(days=3)))
    check("T3c", "regression", "demonstrated, no activity, 44 days after the last strong answer", "demonstrated",
          L(base, T + 13 * h + timedelta(days=44)))
    check("T3d", "regression", "demonstrated, no activity, 46 days after the last strong answer", "at_risk",
          L(base, T + 13 * h + timedelta(days=46)))
    check("T3e", "regression", "demonstrated, then misses on every item (no level below at_risk in policy v7)",
          "at_risk", L(base + [record(x, T + timedelta(days=9, hours=i), False, "sure")
                               for i, x in enumerate((A, B, C, D))], T + timedelta(days=10)))
    # T4 recovery
    miss = base + [record(C, T + 48 * h, False, "sure")]
    check("T4a", "recovery", "at_risk, then a fresh different unit sure-correct", "demonstrated",
          L(miss + [record(D, T + 50 * h, True, "sure")], T + timedelta(days=3)))
    check("T4b", "recovery", "at_risk, then the missed item re-answered 1 h later", "at_risk",
          L(miss + [record(C, T + 49 * h, True, "sure")], T + timedelta(days=3)))
    check("T4c", "recovery", "at_risk, then the missed item re-answered 8 days later", "demonstrated",
          L(miss + [record(C, T + 48 * h + timedelta(days=8), True, "sure")], T + timedelta(days=11)))
    check("T4d", "recovery", "stale at_risk (46 d), then one fresh sure-correct unit", "demonstrated",
          L(base + [record(C, T + timedelta(days=47), True, "sure")], T + timedelta(days=47, hours=1)))
    # T5 retention cannot be bypassed
    R = lambda hist, now: _lvl(bank, hist, now, c, "retention")  # noqa: E731
    check("T5a", "retention", "fresh units at +3 d and +6 d only (inside the 7-day gap)", "none",
          R(base + [record(C, T + timedelta(days=3), True, "sure"), record(D, T + timedelta(days=6), True, "sure")],
            T + timedelta(days=7)))
    check("T5b", "retention", "same item re-answered at +8 d but shown again at +6 d (revealed repeat)", "none",
          R(base + [record(A, T + timedelta(days=6), True, "sure"), record(A, T + timedelta(days=8), True, "sure")],
            T + timedelta(days=9)))
    check("T5c", "retention", "fresh unit at +8 d, sure-correct", "demonstrated",
          R(base + [record(C, T + timedelta(days=8), True, "sure")], T + timedelta(days=9)))
    check("T5d", "retention", "fresh unit at +8 d answered 'unsure'", {"emerging", "none"},
          R(base + [record(C, T + timedelta(days=8), True, "unsure")], T + timedelta(days=9)))
    # T6 one mistake does not arbitrarily demote
    st = _lvl(bank, miss, T + timedelta(days=3), c, None)
    check("T6a", "one_mistake", "one miss keeps level at at_risk (never emerging/none)", "at_risk", st[d]["level"])
    check("T6b", "one_mistake", "earlier evidence is kept after the miss (rows)", 3, len(st[d]["evidence"]))
    other = [x for x in mastery.CORE if x != d and (c, x) in bank.plan and len(
        {bank.unit(q) for q in bank.plan[(c, x)]}) >= 2]
    if other:
        o = other[0]
        oq = bank.plan[(c, o)]
        oo = [record(oq[0], T + 2 * h, True, "sure"), record(oq[1], T + 15 * h, True, "sure")]
        st2 = _lvl(bank, base + oo + [record(C, T + 48 * h, False, "sure")], T + timedelta(days=3), c, None)
        check("T6c", "one_mistake", f"a miss in {d} leaves {o} demonstrated", "demonstrated", st2[o]["level"])
    # T7 advanced only where applicable
    bad = [cc for cc, r in bank.reach.items()
           if ("advanced" in r["intended_dimensions"]) != (r.get("advanced_applicable") is True)]
    check("T7a", "advanced_applicable", "advanced intended iff reviewed advanced_applicable true (all concepts)",
          0, len(bad))
    # T8 families prevent familiar-scenario inflation
    fc, fd, FA, FB, singles, members = _pick_family_pair(bank)
    FL = lambda hist, now, **k: _lvl(bank, hist, now, fc, fd, **k)  # noqa: E731
    fam_hist = [record(q, T + timedelta(hours=13 * i), True, "sure") for i, q in enumerate(members)]
    check("T8a", "families", f"{len(members)} members of ONE family, sure-correct, 13 h apart", "emerging",
          FL(fam_hist, T + timedelta(days=4)))
    check("T8b", "families", "the same history with families ignored (counterfactual)", "demonstrated",
          FL(fam_hist, T + timedelta(days=4), families={}))
    # MV-01 reproduction (defect, documented; expected 'not demonstrated' per standard.md gate (3)/(4))
    mc, md, (R1, M1), (R2, M2) = _pick_cross_member(bank)
    ML = lambda hist, now, **k: _lvl(bank, hist, now, mc, md, **k)  # noqa: E731
    m5 = timedelta(minutes=5)
    mv = [record(R1, T - m5, True, "guess"), record(M1, T, True, "sure"),
          record(R2, T + 13 * h - m5, True, "guess"), record(M2, T + 13 * h, True, "sure")]
    check("T8c", "families", f"MV-01: guess {R1.question_id} (key revealed), then its family-mate {M1.question_id} "
          f"sure 5 min later; same for {R2.question_id}/{M2.question_id} 13 h later", {"emerging", "none"},
          ML(mv, T + timedelta(days=2)))
    same = [record(M1, T - m5, True, "guess"), record(M1, T, True, "sure"),
            record(M2, T + 13 * h - m5, True, "guess"), record(M2, T + 13 * h, True, "sure")]
    check("T8d", "families", "same-item control: guess then the SAME item sure 5 min later (FA-03)",
          {"emerging", "none"}, ML(same, T + timedelta(days=2)))
    led = [{"record_type": "exposure", "item_id": R1.question_id, "timestamp": (T - m5).isoformat()},
           {"record_type": "exposure", "item_id": R2.question_id, "timestamp": (T + 13 * h - m5).isoformat()}]
    check("T8e", "families", "MV-01 via exposure ledger: reps shown (mock review), mates answered sure",
          {"emerging", "none"},
          ML([record(M1, T, True, "sure"), record(M2, T + 13 * h, True, "sure")], T + timedelta(days=2),
             exposures=evidence.collect_exposures(ledger=led, now=T + timedelta(days=2))))
    check("T8f", "families", "control: mates answered with no earlier family showing (genuine first exposures)",
          "demonstrated", ML([record(M1, T, True, "sure"), record(M2, T + 13 * h, True, "sure")],
                             T + timedelta(days=2)))
    rows.append({"id": "_items", "items": {
        "T1-T7": [c, d, [q.question_id for q in (A, B, C, D)]],
        "T8ab": [fc, fd, [q.question_id for q in members]],
        "T8c-f": [mc, md, [R1.question_id, M1.question_id, R2.question_id, M2.question_id]]}})
    return rows


# ---------------------------------------------------------------------------------------------------- reporting
CRITERIA = [
    ("C1", "promotion requires sufficient eligible evidence", ("T1",)),
    ("C2", "mixed results do not promote", ("T2",)),
    ("C3", "repeated failure / forgetting triggers at_risk where the policy states it", ("T3",)),
    ("C4", "recovery achievable", ("T4",)),
    ("C5", "retention cannot be bypassed", ("T5",)),
    ("C6", "one mistake does not arbitrarily demote", ("T6",)),
    ("C7", "advanced only where applicable", ("T7",)),
    ("C8", "families prevent familiar-scenario inflation", ("T8",)),
    ("C9", "no promotion from guesses or memorization (P1)", ()),
]


def render_md(rep):
    L = ["# Mastery validity simulation (QUEUED #4 P2/P3)", "",
         f"Generated by `tools/mastery_validity_sim.py` (seeded, deterministic) on {rep['generated']}. Real engine: "
         f"`mastery.concept_mastery` and `adaptive_session.start/after_answer`, mastery policy v{rep['policy_version']}"
         f", installed evidence levels, scenario families ({rep['bank']['families']} families) and content revisions. "
         "Measurement only: no engine, policy or threshold change. Synthetic learners are scripted behaviour, NOT real "
         "learners; AI-agent work, not SME/human verification.", "",
         "## Bank and set-up", "",
         f"- {rep['bank']['valid_items']} eligible (reviewed, non-retired) assessment items; "
         f"{rep['bank']['concept_dims']} planned (concept, dimension) pairs over {rep['bank']['concepts']} concepts "
         f"and {rep['bank']['objectives']} objectives; scripted plan capped at {MAX_PER_DIM} items per pair, "
         "round-robin over independence units.",
         f"- Adaptive sample: objectives {', '.join(rep['adaptive_objectives']) or 'none'} (one per domain plus 4.9; "
         "chosen for runtime: each adaptive run re-reads mastery after every answer); 2 sittings/day x 20 questions; "
         f"{rep['adaptive_days']} days (transfer/improver +7; forgetter days 1-10 and 61-70).", "",
         "## Transition checks (P3, real items)", "",
         "| id | criterion | scenario | expected | observed | ok |", "|---|---|---|---|---|---|"]
    for r in rep["transitions"]:
        if r["id"].startswith("_"):
            continue
        L.append(f"| {r['id']} | {r['criterion']} | {r['scenario']} | {r['expected']} | {r['observed']} | "
                 f"{'yes' if r['ok'] else '**NO**'} |")
    L += ["", f"Items used: `{json.dumps(next(r for r in rep['transitions'] if r['id'] == '_items')['items'])}`", "",
          "## Scripted learners, every objective", "",
          "Levels summed over all planned (concept, dimension) pairs (foundational counted for every concept). "
          "'inappropriate' = demonstrated pairs the learner type must never reach (no-knowledge types: any; "
          "definitions: any above foundational or implied foundational; forgetter after 50 idle days: any).", "",
          "| learner | checkpoint | attempts | foundational d/r/e/n | understanding | application | advanced | "
          "retention | intended reached | inappropriate | evidence classes behind demonstrated |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]

    def dren(t):
        return "/".join(str(t.get(x, 0)) for x in LEVELS)
    for learner, cps in rep["scripted"].items():
        for name, s in cps.items():
            t = s["totals"]
            i = s["intended"]
            L.append(f"| {learner} | {name} | {s['attempts']} | {dren(t.get('foundational', {}))} | "
                     f"{dren(t.get('understanding', {}))} | {dren(t.get('application', {}))} | "
                     f"{dren(t.get('advanced', {}))} | {dren(t.get('retention', {}))} | "
                     f"{i.get('demonstrated', 0)}/{i.get('reachable', 0)} | {s['inappropriate']} | "
                     f"{', '.join(f'{k}: {v}' for k, v in sorted(s['demonstrated_evidence_classes'].items()))} |")
    L += ["", "d/r/e/n = demonstrated / at_risk / emerging / none.", ""]
    cf = [(lr, n, s) for lr, cps in rep["scripted"].items() for n, s in cps.items() if "counterfactual_unit_fa03" in s]
    if cf:
        L += ["Counterfactuals (computed in the tool; engine unchanged):", ""]
        for lr, n, s in cf:
            extra = f"; families ignored: {s['counterfactual_no_families']['demonstrated']} demonstrated" \
                if "counterfactual_no_families" in s else ""
            L.append(f"- {lr}/{n}: installed engine {len(s['demonstrated'])} demonstrated; with a unit-level FA-03 "
                     f"rule {s['counterfactual_unit_fa03']['demonstrated']} demonstrated "
                     f"({s['counterfactual_unit_fa03']['inappropriate']} inappropriate){extra}.")
        L.append("")
    f = rep["scripted"].get("forgetter", {}).get("after_50_days")
    if f:
        L += [f"Forgetter: {f['mastered_now_at_risk']}/{f['mastered_count']} pairs demonstrated after mastery are "
              "at_risk after 50 idle days.", ""]
    L += ["### Per objective (scripted transfer learner, end; d/r/e/n per dimension)", "",
          "| objective | foundational | understanding | application | advanced | retention (after delayed pass) |",
          "|---|---|---|---|---|---|"]
    tr, trr = rep["scripted"]["transfer"]["end"]["by_objective"], rep["scripted"]["transfer"]["retention"]
    for obj, dims in tr.items():
        L.append(f"| {obj} | " + " | ".join(dren(dims.get(d, {})) for d in mastery.CORE) +
                 f" | {dren(trr['by_objective'][obj].get('retention', {}))} |")
    L += ["", "## Adaptive learners (real session engine, sample objectives)", "",
          "Round 11 (C5): every adaptive history is PAGE-WRITTEN: the production writers (web_service."
          "record_adaptive_showing, adaptive_session.after_answer, web_service.record_attempt with the judged "
          "timestamp, reveal_gate.question_feedback) under a controlled clock in a temporary data dir, one Adaptive "
          "session per sitting. 'in-gap accepted' = sure-correct answers accepted as evidence although a showing of "
          "their independence unit lies < retention_gap_days before them (credit for a revealed key when the learner "
          "knows nothing; a sibling after its mate's honest answer for an honest learner).", "",
          "| learner | objective | steps | checkpoint | demonstrated | at_risk | intended reached | inappropriate | "
          "accepted sure-correct | in-gap accepted | evidence classes | modifiers |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rep["adaptive"]:
        for name, s in r["checkpoints"].items():
            at_risk = sum(s["totals"].get(d, {}).get("at_risk", 0) for d in mastery.CORE)
            L.append(f"| {r['learner']} | {r['objective']} | {r['steps']} | {name} | {len(s['demonstrated'])} | "
                     f"{at_risk} | {s['intended'].get('demonstrated', 0)}/{s['intended'].get('reachable', 0)} | "
                     f"{s['inappropriate']} | {s.get('in_gap_acceptances', {}).get('accepted', '')} | "
                     f"{s.get('in_gap_acceptances', {}).get('in_gap', '')} | "
                     f"{', '.join(f'{k}: {v}' for k, v in sorted(s['demonstrated_evidence_classes'].items()))} | "
                     f"{', '.join(f'{k} {v}' for k, v in sorted(r['modifiers'].items()))} |")
    L += ["", "## Per learner type", "", "| learner | inappropriate promotions | in-gap accepted (adaptive, end) | "
          "legitimate progression attainable |", "|---|---|---|---|"]
    for row in rep["per_learner"]:
        g = row.get("in_gap_acceptances_adaptive")
        L.append(f"| {row['learner']} | {row['inappropriate']} | {'' if g is None else g} | {row['progression']} |")
    L += ["", "## Criteria (QUEUED #4)", "", "| id | criterion | verdict | evidence |", "|---|---|---|---|"]
    for c in rep["criteria"]:
        L.append(f"| {c['id']} | {c['criterion']} | **{c['verdict']}** | {c['evidence']} |")
    L += ["", "## Defects and limitations", ""] + [f"- {x}" for x in rep["findings"]] + [""]
    return "\n".join(L)


def attribute(s):
    """Split a checkpoint's inappropriate count into MV-01 (removed by the unit-level FA-03 counterfactual), L-1
    (the remainder rests on delayed same-item re-answers >= retention_gap_days, the documented CX-2 allowance) and
    other (anything else: an engine violation with no known cause)."""
    n = s.get("inappropriate", 0)
    if not n:
        return {"mv01": 0, "l1": 0, "other": 0}
    classes = s.get("demonstrated_evidence_classes", {})
    delayed = any("delayed_same_item" in k or "unit_mate_delayed" in k for k in classes)
    cf = s.get("counterfactual_unit_fa03")
    if cf is not None:
        remain = cf["inappropriate"]
        return {"mv01": n - remain, "l1": remain if delayed else 0, "other": 0 if delayed else remain}
    if all(set(k.split("+")) <= {"delayed_same_item", "unit_mate_delayed", "implied", "first_exposure"}
           for k in classes) and delayed:
        return {"mv01": 0, "l1": n, "other": 0}
    return {"mv01": 0, "l1": 0, "other": n}


def build_report(bank, scripted_res, adaptive_res, transitions, adaptive_objs, days):
    by = {r["id"]: r for r in transitions}
    sc = scripted_res
    ad = adaptive_res

    def tr_ok(prefix, exclude=()):
        rs = [r for r in transitions if r["id"].startswith(prefix) and r["id"] not in exclude]
        return all(r["ok"] for r in rs), ", ".join(f"{r['id']} {r['observed']}" for r in rs)

    def ad_sum(learner, cp="end", key="inappropriate"):
        return sum(r["checkpoints"][cp][key] if key == "inappropriate" else len(r["checkpoints"][cp][key])
                   for r in ad if r["learner"] == learner and cp in r["checkpoints"])
    per = []
    for lr in SCRIPTED + tuple(x for x in ADAPTIVE if x not in SCRIPTED):
        if lr not in sc and not any(r["learner"] == lr for r in ad):
            continue
        inap_s = sum(s["inappropriate"] for s in sc.get(lr, {}).values())
        inap_a = ad_sum(lr) + (ad_sum(lr, "after_50_days") if lr == "forgetter" else 0) \
            if any(r["learner"] == lr for r in ad) else None
        prog = "n/a (no knowledge)" if lr in NO_KNOWLEDGE + ("memorizer_long", "guesser_sure", "mixed") else ""
        if lr == "transfer":
            e = sc[lr]["end"]["intended"]
            ar = [r for r in ad if r["learner"] == lr]
            prog = f"yes: scripted {e['demonstrated']}/{e['reachable']} intended; adaptive " + \
                   f"{sum(r['checkpoints']['end']['intended'].get('demonstrated', 0) for r in ar)}/" \
                   f"{sum(r['checkpoints']['end']['intended'].get('reachable', 0) for r in ar)}"
        elif lr == "improver":
            a, b = sc[lr]["ramp_end"]["intended"], sc[lr]["consolidated"]["intended"]
            ar = [r for r in ad if r["learner"] == lr]
            prog = f"yes: scripted {a['demonstrated']} -> {b['demonstrated']}/{b['reachable']} after consolidation; " + \
                   f"adaptive (21 days, 70% misses at start, no consolidation pass) {sum(r['checkpoints']['end']['intended'].get('demonstrated', 0) for r in ar)}/" \
                   f"{sum(r['checkpoints']['end']['intended'].get('reachable', 0) for r in ar)}"
        elif lr == "forgetter":
            m, rr = sc[lr]["mastered"]["intended"], sc[lr]["mixed_return"]
            prog = f"mastery phase {m['demonstrated']}/{m['reachable']}; after the mixed return " \
                   f"{rr['intended'].get('demonstrated', 0)} demonstrated, " \
                   f"{sum(rr['totals'].get(d, {}).get('at_risk', 0) for d in mastery.CORE)} at_risk"
        elif lr == "definitions":
            t = sc[lr]["end"]["totals"]["foundational"]
            prog = f"foundational only: {t.get('demonstrated', 0)} demonstrated from own foundational items"
        att = Counter()
        for cp in sc.get(lr, {}).values():
            att.update(attribute(cp))
        for r in ad:
            if r["learner"] == lr:
                for cp in r["checkpoints"].values():
                    att.update(attribute(cp))
        gaps = [r["checkpoints"]["end"].get("in_gap_acceptances", {}) for r in ad if r["learner"] == lr]
        in_gap = sum(g.get("in_gap", 0) for g in gaps) if gaps else None
        per.append({"learner": lr, "in_gap_acceptances_adaptive": in_gap,
                    "inappropriate": (f"scripted {inap_s}" if lr in sc else "scripted n/a") + (
            f"; adaptive {inap_a}" if inap_a is not None else "") +
            (f" (MV-01 {att['mv01']}, L-1/L-1u delayed {att['l1']}, unexplained {att['other']})" if sum(att.values()) else ""),
            "progression": prog, "inappropriate_scripted": inap_s, "inappropriate_adaptive": inap_a,
            "attribution": dict(att)})
    fam_s = sc.get("familiar", {}).get("end", {})
    faml_s = sc.get("familiar_ledger", {}).get("end", {})
    fam_a = ad_sum("familiar") if any(r["learner"] == "familiar" for r in ad) else 0
    crit = []
    ok, ev = tr_ok("T1")
    crit.append(("C1", "PASS" if ok else "FAIL", ev + f"; guesser (guess/unsure) scripted inappropriate "
                 f"{sc['guesser']['end']['inappropriate'] + sc['guesser_unsure']['end']['inappropriate']}, "
                 f"memorizer {sc['memorizer']['end']['inappropriate']}"))
    ok, ev = tr_ok("T2", exclude=("T2c",))
    mx = sc["mixed"]["end"]
    crit.append(("C2", "PARTIAL" if ok else "FAIL",
                 ev + f"; T2c {by['T2c']['observed']}: misses BEFORE two spaced fresh successes are cleared (AC-01 "
                 "rule), so no accuracy ratio exists; scripted 50%-sure learner: "
                 f"{len(mx['demonstrated'])} pairs demonstrated, intended "
                 f"{mx['intended'].get('demonstrated', 0)}/{mx['intended'].get('reachable', 0)}"))
    f50 = sc["forgetter"]["after_50_days"]
    ok, ev = tr_ok("T3")
    crit.append(("C3", "PASS" if ok and f50["inappropriate"] == 0 else "FAIL",
                 ev + f"; forgetter {f50['mastered_now_at_risk']}/{f50['mastered_count']} at_risk after 50 idle days;"
                 " no level below at_risk is claimed or implemented (regression = at_risk; adaptive repeated_failure "
                 "and relearn modifiers fire, see table)"))
    ok, ev = tr_ok("T4")
    crit.append(("C4", "PASS" if ok else "FAIL", ev + "; improver consolidation and forgetter return in tables"))
    ok, ev = tr_ok("T5")
    crit.append(("C5", "PASS" if ok and sc["memorizer"]["end"]["totals"].get("retention", {}).get("demonstrated", 0)
                 == 0 else "FAIL", ev + "; memorizer retention demonstrated "
                 f"{sc['memorizer']['end']['totals'].get('retention', {}).get('demonstrated', 0)}"))
    ok, ev = tr_ok("T6")
    crit.append(("C6", "PASS" if ok else "FAIL",
                 ev + "; note: an at_risk dimension leaves the 'stage' (stage = highest demonstrated) until cleared"))
    ok, ev = tr_ok("T7")
    nap = sc["transfer"]["end"]["intended"].get("advanced_demonstrated_not_applicable", 0)
    crit.append(("C7", "PASS" if ok else "FAIL", ev + f"; transfer learner: {nap} non-applicable concepts show "
                 "advanced demonstrated (recorded, never required; policy v5 note)"))
    ok8 = all(by[x]["ok"] for x in ("T8a", "T8b", "T8d", "T8f"))
    mv01 = not by["T8c"]["ok"] or not by["T8e"]["ok"]
    fam_chain_a = fam_a + (ad_sum("chain_memorizer") if any(r["learner"] == "chain_memorizer" for r in ad) else 0)
    crit.append(("C8", "PARTIAL" if ok8 and (mv01 or fam_chain_a) else ("PASS" if ok8 else "FAIL"),
                 f"T8a {by['T8a']['observed']} / T8b {by['T8b']['observed']} (families collapse mates); MV-01 "
                 f"T8c {by['T8c']['observed']}, T8e {by['T8e']['observed']}; familiar scripted "
                 f"{fam_s.get('inappropriate')} (unit-FA-03 counterfactual "
                 f"{fam_s.get('counterfactual_unit_fa03', {}).get('inappropriate')}, families ignored "
                 f"{fam_s.get('counterfactual_no_families', {}).get('demonstrated')}), familiar_ledger "
                 f"{faml_s.get('inappropriate')} (counterfactual "
                 f"{faml_s.get('counterfactual_unit_fa03', {}).get('inappropriate')}), adaptive familiar {fam_a}, "
                 f"adaptive chain_memorizer {fam_chain_a - fam_a} (round 11 page-written histories; per rule A/B/C/E "
                 "in docs/completion/mastery-repair/round11-b27-measurements.md)"))
    mem_a = ad_sum("memorizer") if any(r["learner"] == "memorizer" for r in ad) else 0
    g = sc["guesser"]["end"]["inappropriate"] + sc["guesser_unsure"]["end"]["inappropriate"] + \
        (ad_sum("guesser") if any(r["learner"] == "guesser" for r in ad) else 0)
    crit.append(("C9", "PARTIAL" if g == 0 and sc["memorizer"]["end"]["inappropriate"] == 0 else "FAIL",
                 f"guess/unsure learners {g} promotions (scripted + adaptive); in-gap memorizer scripted "
                 f"{sc['memorizer']['end']['inappropriate']}; BUT L-1: memorizer_long scripted "
                 f"{len(sc['memorizer_long']['end']['demonstrated'])} pairs, adaptive memorizer {mem_a} pairs, and "
                 f"adaptive familiar / chain_memorizer {fam_chain_a} pairs (page-written) promoted on delayed (>= 7 d) "
                 "re-answers of revealed items (policy-sanctioned CX-2, plus in-gap family credit under rule A: "
                 "B-27); random "
                 f"'sure' guesser {len(sc['guesser_sure']['end']['demonstrated'])} pairs (L-2)"))
    names = dict((c[0], c[1]) for c in CRITERIA)
    ad = adaptive_res
    findings = [
        (f"MV-01 (defect, medium; repaired in rounds 9-10, engine-notes sections 21-22): the FA-03 revealed-repeat "
         "rule now applies per independence UNIT: a showing of another member of the unit (a guess, a miss, an unsure "
         "answer, an invalid record, a mock / ledger showing) within retention_gap_days blocks a confident answer to "
         "an unshown member; a member's own VALID sure-correct answer, its own showing and the reveal-gate row that "
         "directly follows it are exempt. Measured on page-shaped histories (every answer followed by its real "
         "reveal_* row; adaptive answers preceded by their owner-tagged showing): T8c "
         f"{'ok' if by['T8c']['ok'] else 'FAILS'} (observed {by['T8c']['observed']}), T8e "
         f"{'ok' if by['T8e']['ok'] else 'FAILS'} (observed {by['T8e']['observed']}); familiar "
         f"scripted {fam_s.get('inappropriate')} and familiar_ledger {faml_s.get('inappropriate')} inappropriate "
         "promotions. Test: tests/test_mastery_validity.py KnownDefectTests (a normal, passing test)."),
        ("Round 11 (C5, B-27 / MODES10-01, PENDING OWNER DECISION): the adaptive histories are now PAGE-WRITTEN "
         "(production writers under a controlled clock, one Adaptive session per sitting, the judged record persisted). "
         "A no-knowledge learner that carries a revealed family key to the family's siblings (familiar; "
         "chain_memorizer: the MODES10-01 model) gets sure-correct answers ACCEPTED inside the gap: adaptive in-gap "
         f"acceptances familiar {sum(r['checkpoints']['end'].get('in_gap_acceptances', {}).get('in_gap', 0) for r in ad if r['learner'] == 'familiar')}, "
         f"chain_memorizer {sum(r['checkpoints']['end'].get('in_gap_acceptances', {}).get('in_gap', 0) for r in ad if r['learner'] == 'chain_memorizer')}, "
         f"memorizer {sum(r['checkpoints']['end'].get('in_gap_acceptances', {}).get('in_gap', 0) for r in ad if r['learner'] == 'memorizer')} "
         "(end checkpoints). These come from the CURRENT authorised family own-answer exemption (rule A: a mate's "
         "status-valid sure-correct answer exempts its own showings even when that answer is itself a revealed repeat). "
         "Stricter rules are measured side by side in docs/completion/mastery-repair/round11-b27-measurements.md; the "
         "choice is the owner's. Promotions of these learners that rest on siblings answered >= retention_gap_days "
         "after the family was shown are the gap boundary (L-1u, the unit analogue of L-1)."),
        "C2 (mixed results): policy v7 has no accuracy-ratio rule; a miss that PRECEDES two spaced fresh successes "
        "is cleared (AC-01), so mixed learners can be promoted (T2c; mixed learner counts). Misses AFTER the evidence "
        "(T2b) or a missed latest answer (T2d) do block it. Reported as PARTIAL, not a defect: the policy never "
        "claims a ratio.",
        "MV-01 trade-off (measured): the installed unit rule exempts a member's own valid sure-correct answer, so "
        "the honest transfer learner keeps its progression; the tool's STRICTER counterfactual (no exemption: any "
        "family showing within the gap blocks) would lower the HONEST transfer learner (scripted "
        f"{len(sc['transfer']['end']['demonstrated'])} -> "
        f"{sc['transfer']['end'].get('counterfactual_unit_fa03', {}).get('demonstrated')} demonstrated pairs at the "
        "end checkpoint), because a genuine first answer to a family-mate shown days earlier would no longer count "
        "until 7 days later. Choosing the stricter rule is an owner decision under P1/P3 (no new thresholds).",
        "L-1 (documented policy allowance, CX-2): a re-answer of the same item >= retention_gap_days (7 d) after its "
        "previous showing is accepted as delayed retrieval; a learner who memorises keys for 8+ days is promoted "
        "(memorizer_long row: every reachable intended dimension). The REAL session produces this within 14 days: "
        "spaced review re-serves revealed items >= 7 d later. Round 11 (page-written histories, the 1-second "
        "reveal artefact gone): the adaptive familiar and chain_memorizer learners are promoted on pairs resting on "
        "delayed same-item re-answers (attributed L-1/L-1u in the per-learner table), some of them also on in-gap "
        "family credit (B-27 measurement). The engine "
        "cannot distinguish long-term key memory from retrieval; this is a validity limitation of policy v7, not a "
        "deviation from it.",
        "L-2 (self-report): confidence is the learner's own claim; a random 'sure' guesser gets lucky promotions "
        "(guesser_sure row). Guess/unsure answers never count (guesser rows).",
        "No regression below at_risk exists or is claimed: repeated failure keeps at_risk (T3b/T3e); the adaptive "
        "policy's repeated_failure/relearn modifiers change serving, not levels.",
        "Limitations: synthetic behaviour != real learners; scripted schedule is idealised (12 h sittings, capped at "
        f"{MAX_PER_DIM} items per pair); adaptive runs cover {len(adaptive_objs)} of 28 objectives; PBQ evidence is "
        "not simulated (no intended dimension needs it, attainability.md); learner data untouched.",
    ]
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "policy_version": bank.policy["policy_version"],
            "bank": {"valid_items": len(bank.valid), "concept_dims": len(bank.plan),
                     "concepts": len({c for c, _ in bank.plan}), "objectives": len(set(bank.objective_of.values())),
                     "families": len(set(bank.families.values())), "family_items": len(bank.families)},
            "adaptive_objectives": list(adaptive_objs), "adaptive_days": days, "max_per_dim": MAX_PER_DIM,
            "transitions": transitions, "scripted": scripted_res, "adaptive": adaptive_res, "per_learner": per,
            "criteria": [{"id": i, "criterion": names[i], "verdict": v, "evidence": e} for i, v, e in crit],
            "findings": findings}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--adaptive-objectives", default=",".join(DEFAULT_ADAPTIVE))
    ap.add_argument("--no-adaptive", action="store_true")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--learners", default=",".join(SCRIPTED))
    ap.add_argument("--out", default="")
    ap.add_argument("--render-from", default="", help="rebuild report.md/.json from a saved report.json (no rerun)")
    ap.add_argument("--keep-histories", default="", help="round 11: copy every adaptive run's page-written data "
                    "files into this directory (synthetic data; for tools/round11_verdict_diff.py and "
                    "tools/round11_b27_measure.py)")
    ap.add_argument("--adaptive-learners", default=",".join(ADAPTIVE))
    args = ap.parse_args(argv)
    t0 = time.time()
    if args.render_from:
        old = json.loads(Path(args.render_from).read_text(encoding="utf-8"))
        with memoized_static_loaders():
            bank = Bank()
        rep = build_report(bank, old["scripted"], old["adaptive"], old["transitions"], old["adaptive_objectives"],
                           old["adaptive_days"])
        rep["generated"], rep["runtime_seconds"] = old["generated"], old["runtime_seconds"]
        base = Path(args.out) if args.out else OUT_DIR / "report"
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_suffix(".json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n",
                                             encoding="utf-8")
        base.with_suffix(".md").write_text(render_md(rep), encoding="utf-8")
        print(f"rendered {base.with_suffix('.md')}")
        return 0
    with memoized_static_loaders():
        bank = Bank()
        transitions = transition_checks(bank)
        print(f"transitions: {sum(r.get('ok', True) for r in transitions)}/{len(transitions)} as expected", flush=True)
        concepts = bank.concepts()
        sres = {}
        for lr in [x for x in args.learners.split(",") if x]:
            t = time.time()
            sres[lr] = run_scripted(bank, lr, concepts)
            print(f"scripted {lr}: " + "; ".join(f"{n} dem {len(s['demonstrated'])} inap {s['inappropriate']}"
                                                  for n, s in sres[lr].items()) + f" ({round(time.time() - t)} s)",
                  flush=True)
    objs = [] if args.no_adaptive else [o for o in args.adaptive_objectives.split(",") if o]
    jobs = [(o, lr, args.days, args.keep_histories or None)
            for lr in [x for x in args.adaptive_learners.split(",") if x] for o in objs]
    if args.jobs > 1 and jobs:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(args.jobs) as pool:
            ares = list(pool.map(_adaptive_job, jobs))
    else:
        ares = [_adaptive_job(j) for j in jobs]
    rep = build_report(bank, sres, ares, transitions, objs, args.days)
    rep["runtime_seconds"] = round(time.time() - t0, 1)
    base = Path(args.out) if args.out else OUT_DIR / "report"
    base.parent.mkdir(parents=True, exist_ok=True)
    base.with_suffix(".json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n",
                                         encoding="utf-8")
    base.with_suffix(".md").write_text(render_md(rep), encoding="utf-8")
    print(f"wrote {base.with_suffix('.md')} and .json; {round(time.time() - t0)} s")
    for c in rep["criteria"]:
        print(f"{c['id']} {c['verdict']}: {c['criterion']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
