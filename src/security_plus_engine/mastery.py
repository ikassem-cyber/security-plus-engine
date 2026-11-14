"""Multidimensional, explainable concept mastery derived from append-only history (never writes history).

Dimensions per concept:
  foundational   recognition (foundational items and easy direct MCQs); policy v3: also implied by a demonstrated
                 understanding/application/advanced dimension (basis "implied"; own evidence still shown)
  understanding  easy scenarios and medium direct MCQs
  application    medium scenarios
  advanced       hard items
  retention      sure-and-correct again >= retention_gap_days after an earlier sure-and-correct answer on the concept
  pbq            practical tasks (PBQ attempts mapped to the concept)
  calibration    confidence accuracy on this concept

Levels (core dimensions and retention): none / emerging / demonstrated / at_risk.
  demonstrated  >= N distinct questions answered correctly with confidence "sure" (N per dimension, policy; policy v2
                uses N = 2 for every core dimension) and, when N > 1, those questions spread over
                >= demonstrated_min_spacing_hours. Policy v2 measures the spread between DIFFERENT questions (each
                counts once, at its first sure-correct answer), so re-answering the same item never
                counts twice; policy v1 measured first-to-last over every sure-correct answer, repeats included. No
                miss after the latest sure-correct answer, and the latest sure-correct answer within at_risk_after_days.
                Levels are derived from history on every read; nothing about a level is ever written to a file.
  at_risk       the demonstrated threshold was met, but a miss has not been cleared, or the latest sure-correct
                answer is older than at_risk_after_days. Policy v4 (AC-01): a miss is cleared only by a later
                sure-correct answer on a DIFFERENT reviewed question of the dimension, or on the same question at
                least at_risk_clear_same_question_after_days after the miss (re-answering the just-revealed item is
                not evidence); a correct guess or unsure answer never restores "demonstrated".
  emerging      some correct answer (any confidence) but the threshold is not met.
PBQ levels: none / attempted / emerging / demonstrated / at_risk, scored on each PBQ's FIRST attempt (repeat practice
can be memorised); demonstrated also needs confidence "sure"; a later attempt below the emerging fraction marks at_risk.
Calibration levels: insufficient / calibrated / overconfident / underconfident.
A failure on a hard item affects only the advanced dimension. Knowledge checks are never stored in history, so they
never count as evidence. Every result cites its attempts and the policy version.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from bisect import bisect_left

from security_plus_engine import evidence
from security_plus_engine.learning import canonical_attempts, is_retired, utc_time
from security_plus_engine.history import HistoryFormatError, clean_attempt, load_history_compatibility

POLICY_PATH = Path(__file__).resolve().parent / "data" / "mastery_policy_v1.json"
SUBSKILLS_PATH = Path(__file__).resolve().parent / "data" / "pbq_subskills.json"
# Policy v5: optional reviewed evidence level per item and advanced_applicable per concept (independent AI reviews,
# created by the coordinator; validated by question_bank.load_question_bank for the bundled bank). Absent file = empty.
EVIDENCE_LEVELS_PATH = Path(__file__).resolve().parent / "data" / "evidence_levels.json"
_LEVELS_CACHE = {}


def load_evidence_levels(path: Path = EVIDENCE_LEVELS_PATH) -> dict:
    """{"policy", "items": {qid: {"level", ...}}, "concepts": {cid: {"advanced_applicable", ...}}, "present"}.
    A missing file gives empty maps (every item then falls back to the label mapping). Malformed JSON raises: a
    reviewed file must never be silently ignored. Entries with an unknown level, or a non-boolean
    advanced_applicable, are dropped here (load-time validation in question_bank reports them as errors)."""
    path = Path(path)
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return {"policy": None, "items": {}, "concepts": {}, "present": False}
    key = (str(path), stamp)
    if key not in _LEVELS_CACHE:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"Invalid evidence-level file {path}: {exc}") from exc
        items = data.get("items") if isinstance(data, dict) else None
        concepts = data.get("concepts") if isinstance(data, dict) else None
        _LEVELS_CACHE.clear()
        _LEVELS_CACHE[key] = {
            "policy": data.get("policy") if isinstance(data, dict) else None,
            "items": {q: v for q, v in (items or {}).items() if isinstance(v, dict) and v.get("level") in CORE},
            "concepts": {c: v for c, v in (concepts or {}).items()
                         if isinstance(v, dict) and type(v.get("advanced_applicable")) is bool},
            "present": True}
    return _LEVELS_CACHE[key]


def load_subskills(path: Path = SUBSKILLS_PATH) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))["tasks"]
    except (OSError, ValueError, KeyError):
        return {}


SUBITEM_LEVELS = ("application", "advanced")
# CX-1 (policy v6): reviewed subitem -> concept map, {"items": {pbq_id: {task_id: {subitem_id: {"concepts": [...],
# "level": "application"|"advanced"}}}}}; an empty concepts list = deliberately unmapped. Installed by the
# coordinator from docs/completion/mastery-repair/pbq-subitems.reviewed.json. Absent = PBQs give no concept evidence.
SUBITEMS_PATH = Path(__file__).resolve().parent / "data" / "pbq_subitems.json"
_SUBITEMS_CACHE = {}


def _subitem_ids(task) -> set:
    """Subitem IDs a task can have: match/order item IDs, multi_select choice IDs, numeric field IDs, rule_table
    test-flow IDs (pbq.subitem_results uses the same IDs)."""
    kind = task.get("kind")
    key, field = {"match": ("items", "id"), "order": ("items", "id"), "multi_select": ("choices", "id"),
                  "numeric": ("fields", "id"), "rule_table": ("test_flows", "id")}.get(kind, (None, None))
    return {e.get(field) for e in task.get(key) or [] if isinstance(e, dict)} if key else set()


def validate_subitem_map(data, pbqs, concept_ids=None) -> list[str]:
    """Errors in a subitem map: not an object with an "items" object; unknown PBQ, task or subitem ID (for the task's
    kind); concepts not a list of strings; a concept that is not one of the PBQ's concept_ids (or, when given, not a
    known concept); a mapped subitem whose level is not application/advanced. Empty concepts lists are allowed."""
    if not isinstance(data, dict) or not isinstance(data.get("items"), dict):
        return ["the file must be an object with an 'items' object"]
    by_id = {p.get("pbq_id"): p for p in pbqs if isinstance(p, dict)}
    errors = []
    for pbq_id, tasks in data["items"].items():
        item = by_id.get(pbq_id)
        if item is None:
            errors.append(f"unknown PBQ {pbq_id}")
            continue
        if not isinstance(tasks, dict):
            errors.append(f"{pbq_id} must map task IDs to subitems")
            continue
        task_by_id = {t.get("task_id"): t for t in item.get("tasks") or [] if isinstance(t, dict)}
        own = set(item.get("concept_ids") or ())
        for task_id, subs in tasks.items():
            task = task_by_id.get(task_id)
            if task is None or not isinstance(subs, dict):
                errors.append(f"{pbq_id} unknown task {task_id}" if task is None else f"{pbq_id} {task_id} must be an object")
                continue
            valid = _subitem_ids(task)
            for sub_id, row in subs.items():
                where = f"{pbq_id} {task_id} {sub_id}"
                if sub_id not in valid:
                    errors.append(f"{where}: unknown subitem for a {task.get('kind')} task")
                if not isinstance(row, dict) or not isinstance(row.get("concepts"), list) \
                        or not all(isinstance(c, str) for c in row["concepts"]):
                    errors.append(f"{where}: concepts must be a list of concept IDs")
                    continue
                if row["concepts"] and row.get("level") not in SUBITEM_LEVELS:
                    errors.append(f"{where}: level must be application or advanced")
                for c in row["concepts"]:
                    if c not in own:
                        errors.append(f"{where}: {c} is not one of the PBQ's concept_ids")
                    elif concept_ids is not None and c not in concept_ids:
                        errors.append(f"{where}: unknown concept {c}")
    return errors


def normalize_subitem_map(raw) -> dict:
    """{pbq_id: {task_id: {subitem_id: {"concepts": [...], "level": ...}}}}, keeping only MAPPED subitems (nonempty
    concepts and a level of application or advanced). Malformed rows are dropped here; validate_subitem_map reports
    them (tests/test_codex_fixes.py runs it on the installed file)."""
    out = {}
    for pbq_id, tasks in (raw or {}).items():
        if not isinstance(tasks, dict):
            continue
        for task_id, subs in tasks.items():
            if not isinstance(subs, dict):
                continue
            for sub_id, value in subs.items():
                if not isinstance(value, dict) or not isinstance(value.get("concepts"), list):
                    continue
                concepts = [c for c in value["concepts"] if isinstance(c, str)]
                if concepts and value.get("level") in SUBITEM_LEVELS:
                    out.setdefault(pbq_id, {}).setdefault(task_id, {})[sub_id] = {"concepts": concepts,
                                                                                  "level": value["level"]}
    return out


def load_subitem_map(path: Path = SUBITEMS_PATH) -> dict:
    """The installed reviewed subitem map, normalised ({} when the file is absent: then PBQs give NO concept
    evidence). Invalid JSON raises ValueError: a reviewed file is never silently ignored."""
    path = Path(path)
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return {}
    key = (str(path), stamp)
    if key not in _SUBITEMS_CACHE:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"Invalid PBQ subitem map {path}: {exc}") from exc
        _SUBITEMS_CACHE.clear()
        _SUBITEMS_CACHE[key] = normalize_subitem_map(data.get("items") if isinstance(data, dict) else None)
    return _SUBITEMS_CACHE[key]


def _task_scored_above_zero(record, task_id) -> bool:
    """Whether the attempt's task_scores give `task_id` a score > 0 (a genuinely attempted task). Missing or malformed
    task scores count as not attempted (conservative)."""
    row = (record.get("task_scores") or {}).get(task_id)
    return isinstance(row, (list, tuple)) and len(row) >= 2 and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) for x in row[:2]) and row[1] > 0 and row[0] > 0


def _omission_map(item):
    from security_plus_engine import pbq as pbq_engine
    return pbq_engine.omission_subitems(item) if isinstance(item, dict) else None


def pbq_subitem_results(record, subitems, item=None, policy=None) -> dict:
    """{concept_id: {level: [bool, ...]}} for one PBQ attempt: one entry per scored subitem mapped to the concept,
    True only when the attempt's item_results mark that subitem correct. Records without item_results (older attempts)
    or PBQs without a subitem mapping give {}: no concept-specific evidence (CX-1, conservative).

    Policy v7 (FA-02, pbq_subitem_omission_never_positive): a subitem answered right only by LEAVING IT ALONE (a
    should-not-select choice, a deny-expected flow: pbq.omission_subitems) is never positive evidence; it is left out
    when right and still a miss (False) when wrong. A should-select/positive subitem marked right in a task that
    scored 0 (select-everything, allow-everything, a random order) is left out too: only a task with a score > 0 is a
    genuine attempt. A wrong positive subitem is always a miss. `item`: the PBQ (default: looked up in the bundled
    catalog; an unknown PBQ gives {} under v7)."""
    mapping = subitems.get(record.get("pbq_id")) or {}
    results = record.get("item_results")
    if not mapping or not isinstance(results, dict):
        return {}
    policy = policy or load_policy()
    neutral_omission = policy.get("pbq_subitem_omission_never_positive")
    omitted = {}
    if neutral_omission:
        if item is None:
            item = next((p for p in load_pbq_catalog() if isinstance(p, dict)
                         and p.get("pbq_id") == record.get("pbq_id")), None)
        omitted = _omission_map(item)
        if omitted is None:
            return {}  # unknown PBQ: polarity cannot be checked, so no evidence (conservative)
    out = defaultdict(lambda: defaultdict(list))
    for task_id, subs in mapping.items():
        task_res = results.get(task_id)
        if not isinstance(task_res, dict):
            continue  # task not in this record: nothing scored
        attempted = _task_scored_above_zero(record, task_id) if neutral_omission else True
        leave_alone = omitted.get(task_id, set())
        for sub_id, row in subs.items():
            ok = task_res.get(sub_id) is True  # a mapped subitem missing from the results is not correct
            if ok and neutral_omission and (sub_id in leave_alone or not attempted):
                continue  # FA-02: right by omission, or right inside a 0-score task: neither credit nor miss
            for cid in row["concepts"]:
                out[cid][row["level"]].append(ok)
    return {c: dict(v) for c, v in out.items()}


def pbq_concept_fractions(record, subskills, subitems=None, item=None) -> dict:
    """Per-concept score for one PBQ attempt, for REMEDIATION only (after_pbq picks the weakest concept): from mapped
    subitems when a subitem map and item_results exist; otherwise from the tasks mapped to each concept when task
    scores and a task map exist; otherwise the whole-PBQ fraction for every concept. Policy v6 never uses the task or
    whole-PBQ fallbacks as mastery evidence (see pbq_subitem_results)."""
    if subitems:
        sub = pbq_subitem_results(record, subitems, item)
        if sub:
            return {cid: sum(sum(v) for v in levels.values()) / sum(len(v) for v in levels.values())
                    for cid, levels in sub.items()}
    tasks = subskills.get(record.get("pbq_id"), {})
    scores = record.get("task_scores") or {}
    out = {}
    if tasks and scores:
        for task_id, concepts in tasks.items():
            row = scores.get(task_id)
            if not (isinstance(row, (list, tuple)) and len(row) >= 2 and all(isinstance(x, (int, float)) for x in row[:2])
                    and row[1] > 0):
                continue
            for cid in concepts:
                got, total = out.get(cid, (0.0, 0.0))
                out[cid] = (got + row[0], total + row[1])
        return {cid: got / total for cid, (got, total) in out.items() if total}
    return {cid: record.get("fraction") for cid in record.get("concept_ids") or []}
DIMENSIONS = ("foundational", "understanding", "application", "advanced", "retention", "pbq", "calibration")
CORE = ("foundational", "understanding", "application", "advanced")
VALIDATED = {"independent_agent_reviewed", "human_verified"}


def load_policy(path: Path = POLICY_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dimension_for(question, policy, evidence_levels=None) -> str:
    """The core dimension an item's answers are evidence for. Policy v5 (use_evidence_levels): the item's reviewed
    evidence level from evidence_levels.json when it has one; otherwise (and under v1-v4) the v4 label mapping
    `dimension_of` (difficulty x question_type), reported as a fallback by reachability()."""
    return evidence.cognitive_level(question, policy, evidence_levels)[0]  # CX-6: one shared accessor


def dimension_basis(question, policy, evidence_levels=None) -> str:
    """"evidence_level" when dimension_for used a reviewed level for this item, else "label_fallback"."""
    try:
        return evidence.cognitive_level(question, policy, evidence_levels)[1]
    except ValueError:
        return "label_fallback"


def label_dimension(question, policy) -> str:
    shape = "scenario" if question.question_type == "scenario" else "MCQ"
    key = f"{question.difficulty}-{shape}"
    for dim, kinds in policy["dimension_of"].items():
        if key in kinds:
            return dim
    raise ValueError(f"No mastery dimension for {question.question_id}: difficulty/type {key}")


def _previous_exposure(exposures, qid, t):
    """Latest time item `qid` was shown strictly before `t` (any attempt or mock exposure), or None."""
    times = exposures.get(qid) or ()
    i = bisect_left(times, t)
    return times[i - 1] if i else None


def _spaced_evidence_marks(rows, policy, exposures):
    """ids of the rows usable for the spacing rule. Each item's FIRST sure-correct answer counts; policy v6
    (CX-2, demonstrated_spacing_allows_delayed_retrieval) also counts a LATER sure-correct answer to the same item when
    it came >= retention_gap_days after that item's previous exposure (any attempt, provisional or not, or a mock
    showing): genuine delayed retrieval, not re-answering a just-revealed key."""
    sure = policy["demonstrated_requires_confidence"]
    gap = timedelta(days=policy["retention_gap_days"])
    firsts, out = set(), set()
    for r in rows:  # time order; a mark depends only on earlier exposures, so it holds for every prefix too
        if not (r["correct"] and r["confidence"] == sure):
            continue
        qid = r["question_id"]
        if qid not in firsts:
            firsts.add(qid)
            out.add(id(r))
        elif policy.get("demonstrated_spacing_allows_delayed_retrieval"):
            # round 11 (C3, CYC11-01): the unit's previous NON-OWN exposure from the shared pass (evidence.
            # unit_previous_exposure) when the row carries it; the plain map only for callers passing bare rows
            prev = r["prev_exposure"] if "prev_exposure" in r else _previous_exposure(exposures, qid, r["time"])
            if prev is None or r["time"] - prev >= gap:
                out.add(id(r))
    return out


def _threshold_met(rows, needed, policy, exposures=None, marks=None):
    """>= N distinct questions whose LATEST attempt (in these rows) is sure-correct, and, when N > 1, spread over
    >= demonstrated_min_spacing_hours.

    Policy v2 (demonstrated_spacing_distinct_questions_only = true): each counted question contributes ONE time, its
    FIRST sure-correct answer, so re-answering an item already seen (and revealed) never supplies the spread, even
    after a miss on it; the spread is between different questions. Policy v1 (flag absent or false) measured
    first-to-last over every sure-correct answer on the counted items, repeats included. Either way a question
    re-answered after a miss on another counted item cannot supply the spread, because a missed item stops counting
    until answered sure-correct again."""
    sure = policy["demonstrated_requires_confidence"]
    delayed = policy.get("demonstrated_spacing_allows_delayed_retrieval")
    if delayed and marks is None:
        marks = _spaced_evidence_marks(rows, policy, exposures or {})
    latest, first_strong, last_mark = {}, {}, {}
    for r in rows:  # rows are in time order
        if r["correct"] and r["confidence"] == sure:
            first_strong.setdefault(r["question_id"], r["time"])
            if delayed and id(r) in marks:
                last_mark[r["question_id"]] = r["time"]
        latest[r["question_id"]] = r
    distinct = {q for q, r in latest.items() if r["correct"] and r["confidence"] == sure}
    if len(distinct) < needed:
        return False
    if needed <= 1:
        return True
    spacing = timedelta(hours=policy["demonstrated_min_spacing_hours"])
    if delayed:
        # Policy v6 (CX-2): each item's evidence spans its first sure-correct answer (always marked) to its latest
        # marked one; the spread must be between two DIFFERENT questions.
        lo = {q: first_strong[q] for q in distinct}
        hi = {q: last_mark.get(q, first_strong[q]) for q in distinct}
        return any(hi[a] - lo[b] >= spacing for a in hi for b in lo if a != b)
    if policy.get("demonstrated_spacing_distinct_questions_only"):
        times = sorted(first_strong[q] for q in distinct)
    else:
        times = sorted(r["time"] for r in rows if r["question_id"] in distinct and r["correct"] and r["confidence"] == sure)
    return times[-1] - times[0] >= timedelta(hours=policy["demonstrated_min_spacing_hours"])


def _met_at_some_prefix(rows, needed, policy, exposures, marks):
    """Whether _threshold_met held for some prefix ending at a sure-correct row. Incremental (linear in the rows
    times the distinct questions) for policy v2+ spacing; policy v1 keeps the direct prefix scan."""
    sure = policy["demonstrated_requires_confidence"]
    if not policy.get("demonstrated_spacing_distinct_questions_only"):
        return any(_threshold_met(rows[:k + 1], needed, policy, exposures, marks)
                   for k, r in enumerate(rows) if r["correct"] and r["confidence"] == sure)
    delayed = policy.get("demonstrated_spacing_allows_delayed_retrieval")
    spacing = timedelta(hours=policy["demonstrated_min_spacing_hours"])
    distinct, first_strong, last_mark = set(), {}, {}
    for r in rows:
        q, ok = r["question_id"], r["correct"] and r["confidence"] == sure
        if not ok:
            distinct.discard(q)
            continue
        distinct.add(q)
        first_strong.setdefault(q, r["time"])
        if delayed and id(r) in marks:
            last_mark[q] = r["time"]
        if len(distinct) < needed:
            continue
        if needed <= 1:
            return True
        if delayed:
            if any(last_mark.get(a, first_strong[a]) - first_strong[b] >= spacing
                   for a in distinct for b in distinct if a != b):
                return True
        else:
            times = [first_strong[x] for x in distinct]
            if max(times) - min(times) >= spacing:
                return True
    return False


def _level(rows, dim, policy, now, exposures=None):
    if not rows:
        return "none"
    rows = sorted(rows, key=lambda r: r["time"])
    sure = policy["demonstrated_requires_confidence"]
    strong = [r for r in rows if r["correct"] and r["confidence"] == sure]
    needed = policy["demonstrated_min_distinct_questions"][dim]
    marks = _spaced_evidence_marks(rows, policy, exposures or {})
    met_now = _threshold_met(rows, needed, policy, exposures, marks)
    # Was the threshold ever met (checked at each sure-correct answer)? If so, a later miss makes it at_risk rather
    # than silently dropping back to emerging.
    met_ever = met_now or _met_at_some_prefix(rows, needed, policy, exposures, marks)
    if not met_ever:
        return "emerging" if any(r["correct"] for r in rows) else "none"
    latest_strong = max(r["time"] for r in strong)
    # Once established, the reviewed contract applies: a miss not cleared by later NEW evidence (or age) is at_risk.
    cleared = _miss_clearing(strong, policy, [m for m in rows if not m["correct"]])
    if any(not cleared(m) for m in rows if not m["correct"]) \
            or now - latest_strong > timedelta(days=policy["at_risk_after_days"]):
        return "at_risk"
    return "demonstrated"


def _miss_clearing(strong, policy, misses=()):
    """Return miss -> bool: whether a later sure-correct answer (in `strong`) clears that miss.

    Policy v4 (AC-01, 2026-11-08; flag at_risk_clear_requires_new_evidence): a sure-correct answer is FRESH evidence
    only if its question had no miss in the at_risk_clear_same_question_after_days before it. A miss is cleared by a
    later fresh answer. So re-answering the item that was just missed (its answer was revealed, and review serves it
    again ~10 minutes later) clears nothing, and FR-01 (final review): missing two items and re-answering each of
    them shortly afterwards no longer clears both misses. The same question clears its own miss only after the gap.
    Policy v1-v3 (flag false): any later sure-correct answer cleared it."""
    newest = max((r["time"] for r in strong), default=None)
    if not policy.get("at_risk_clear_requires_new_evidence"):
        return lambda miss: newest is not None and newest > miss["time"]
    gap = timedelta(days=policy["at_risk_clear_same_question_after_days"])
    missed_at = {}
    for m in misses:
        missed_at.setdefault(m["question_id"], []).append(m["time"])
    fresh = [r["time"] for r in strong
             if not any(r["time"] - gap < t < r["time"] for t in missed_at.get(r["question_id"], ()))]
    latest_fresh = max(fresh, default=None)

    def cleared(miss):
        return latest_fresh is not None and latest_fresh > miss["time"]
    return cleared


def _apply_foundational_implication(out, dims, policy):
    """Policy v3 (2026-11-08): foundational is implied by a higher demonstrated core dimension.

    Only 19 foundational-MCQ + 349 easy-MCQ reviewed items exist and no concept has 2 of them, so under v2 (>= 2
    distinct items per dimension) foundational could never be demonstrated. A higher core dimension listed in
    `foundational_implied_by` that is itself demonstrated (>= 2 distinct, spaced, sure-correct reviewed items at a
    HARDER tier) is stronger evidence of recognition than two easy recall items, so it implies foundational. The
    learner's own foundational evidence still wins: the implication only lifts none/emerging, a miss on a
    foundational item after the latest implying sure-correct answer gives at_risk, and an implying dimension that is
    only at_risk gives at_risk. The dimension records `basis` ("own" or "implied") and `implied_by`. Nothing else
    (stage, other dimensions, readiness inputs) changes: the stage is already the higher dimension."""
    found = out["foundational"]
    found["basis"] = "own"
    implying = [d for d in policy.get("foundational_implied_by", []) if d in CORE and d != "foundational"]
    if not implying or found["level"] in {"demonstrated", "at_risk"}:
        return
    sure = policy["demonstrated_requires_confidence"]
    shown = [d for d in implying if out[d]["level"] == "demonstrated"]
    if shown:
        latest = max(e["time"] for d in shown for e in dims.get(d, []) if e["correct"] and e["confidence"] == sure)
        missed_since = any(not e["correct"] and e["time"] > latest for e in dims.get("foundational", []))
        found.update(level="at_risk" if missed_since else "demonstrated", basis="implied", implied_by=shown)
        return
    risky = [d for d in implying if out[d]["level"] == "at_risk"]
    if risky:
        found.update(level="at_risk", basis="implied", implied_by=risky)


UNREACHABLE_REASON = "insufficient_reviewed_items"
INTENDED_ALWAYS = ("foundational", "understanding", "application")


def load_pbq_catalog() -> list:
    """Bundled PBQs (empty on any load error, as unreviewed_pbq_ids)."""
    try:
        from security_plus_engine import pbq as pbq_engine
        return pbq_engine.load_pbqs()
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _pbq_reviewed(item) -> bool:
    return (item.get("content_review") or {}).get("status", "agent_draft") in VALIDATED


def pbq_task_dimensions(item, task_ids, policy) -> dict:
    """Policy v5 PBQ rule: which core dimensions the PBQ tasks `task_ids` (those mapped to one concept in
    pbq_subskills.json) can evidence, and which of those tasks carry each. {dimension: [task_id, ...]}.

    application: every mapped task. advanced: every mapped task when the PBQ's difficulty is in
    pbq_advanced_difficulties ("hard"); otherwise only mapped tasks whose kind is in pbq_advanced_task_kinds
    (rule_table, order) with >= pbq_advanced_min_task_points (6) points. Empty when PBQ core evidence is off."""
    if not policy.get("pbq_core_evidence") or not task_ids:
        return {}
    tasks = {t.get("task_id"): t for t in item.get("tasks") or [] if isinstance(t, dict)}
    mapped = [t for t in task_ids if t in tasks]
    if not mapped:
        return {}
    out = {}
    if "application" in policy.get("pbq_core_dimensions", ()):
        out["application"] = mapped
    if "advanced" in policy.get("pbq_core_dimensions", ()):
        if item.get("difficulty") in policy.get("pbq_advanced_difficulties", ()):
            out["advanced"] = mapped
        else:
            big = [t for t in mapped if tasks[t].get("kind") in policy.get("pbq_advanced_task_kinds", ())
                   and isinstance(tasks[t].get("points"), int)
                   and tasks[t]["points"] >= policy.get("pbq_advanced_min_task_points", float("inf"))]
            if big:
                out["advanced"] = big
    return out


def _concept_tasks(pbq_id, subskills) -> dict:
    """{concept_id: [task_id, ...]} from the subskill map for one PBQ."""
    out = defaultdict(list)
    for task_id, concepts in (subskills.get(pbq_id) or {}).items():
        for cid in concepts or ():
            out[cid].append(task_id)
    return out


def _concept_subitem_levels(item, subitems, policy=None) -> dict:
    """{concept_id: {level, ...}} from the reviewed subitem map for one PBQ (only tasks the PBQ really has). Policy v7
    (FA-02): subitems that are right only by omission (pbq.omission_subitems) can never be positive evidence, so they
    never make a concept reachable."""
    tasks = {t.get("task_id") for t in item.get("tasks") or [] if isinstance(t, dict)}
    omitted = _omission_map(item) if (policy or {}).get("pbq_subitem_omission_never_positive") else {}
    out = defaultdict(set)
    for task_id, subs in (subitems.get(item.get("pbq_id")) or {}).items():
        if task_id not in tasks:
            continue
        for sub_id, row in subs.items():
            if sub_id in omitted.get(task_id, ()):
                continue
            for cid in row["concepts"]:
                out[cid].add(row["level"])
    return out


def reachability(questions, policy=None, evidence_levels=None, pbqs=None, subskills=None, subitems=None,
                 families=None) -> dict:
    """{concept_id: {dimension: {...}, "intended_dimensions", "complete", ...}} for every concept that has an
    assessment item in `questions` (AC-02, 2026-11-08; policy v5 intended levels). Static content only, never learner
    data. Defaults: the bundled evidence-level file, PBQs and subskill map.

    A core dimension is reachable when the concept has >= demonstrated_min_distinct_questions[dim] distinct items that
    mastery itself would accept as evidence for it: independently reviewed (or human-verified), non-retired,
    non-provisional assessment items whose dimension (reviewed evidence level, else label fallback) is `dim`, plus
    (policy v5) one item per reviewed PBQ whose mapped tasks can evidence `dim` (pbq_task_dimensions). Otherwise the
    reason is "insufficient_reviewed_items". Policy v6 (CX-1): a PBQ counts for a concept only through reviewed
    SUBITEM mappings (pbq_subskills.json "items") at their reviewed level; task-level mappings no longer count.
    Foundational is also reachable (basis "implied") when an implying
    dimension (policy v3 foundational_implied_by) is reachable on its own items.

    Intended levels (v5): foundational, understanding, application for every concept; advanced only when
    evidence_levels.json marks the concept advanced_applicable true. "complete" = every intended dimension reachable.
    Each dimension row also gives mcq_items, pbq_items, fallback_items (reviewed items without a reviewed level,
    counted by the label mapping) and intended."""
    policy = policy or load_policy()
    levels = load_evidence_levels() if evidence_levels is None else evidence_levels
    # CYC7-06: reachable means enough distinct INDEPENDENCE UNITS (scenario family, else content), as mastery counts
    unit = evidence.unit_map(questions, evidence.load_families() if families is None else families)
    counts = defaultdict(lambda: defaultdict(set))
    fallback = defaultdict(lambda: defaultdict(set))
    pbq_counts = defaultdict(lambda: defaultdict(set))
    for q in questions:
        if q.purpose != "assessment":
            continue
        counts[q.concept_id]  # every concept with an assessment item gets a row
        if is_retired(q) or getattr(q, "provisional", False) or \
                (getattr(q, "content_review", None) or {}).get("status", "agent_draft") not in VALIDATED:
            continue
        try:
            dim = dimension_for(q, policy, levels)
        except ValueError:
            continue  # no dimension for this difficulty/type: never evidence, so never reachability
        counts[q.concept_id][dim].add(unit.get(q.question_id, q.question_id))
        if dimension_basis(q, policy, levels) == "label_fallback":
            fallback[q.concept_id][dim].add(unit.get(q.question_id, q.question_id))
    if policy.get("pbq_core_evidence") and policy.get("pbq_evidence_basis") == "subitem_mapping":
        subitems = load_subitem_map() if subitems is None else subitems
        for item in (load_pbq_catalog() if pbqs is None else pbqs):
            if not isinstance(item, dict) or not _pbq_reviewed(item) or item.get("retired"):
                continue
            for cid, dims in _concept_subitem_levels(item, subitems, policy).items():
                if cid not in counts:
                    continue  # PBQ evidence supplements, never creates, a concept row
                for dim in dims & set(policy.get("pbq_core_dimensions", ())):
                    pbq_counts[cid][dim].add(item["pbq_id"])
    elif policy.get("pbq_core_evidence"):  # policy v5 reproduction: task-level mapping
        subskills = load_subskills() if subskills is None else subskills
        for item in (load_pbq_catalog() if pbqs is None else pbqs):
            if not isinstance(item, dict) or not _pbq_reviewed(item) or item.get("retired"):
                continue
            for cid, task_ids in _concept_tasks(item.get("pbq_id"), subskills).items():
                if cid not in counts:
                    continue  # PBQ evidence supplements, never creates, a concept row
                for dim in pbq_task_dimensions(item, task_ids, policy):
                    pbq_counts[cid][dim].add(item["pbq_id"])
    implying = [d for d in policy.get("foundational_implied_by", []) if d in CORE and d != "foundational"]
    concept_flags = levels.get("concepts", {})
    out = {}
    for cid, dims in counts.items():
        flag = concept_flags.get(cid)
        advanced_applicable = flag["advanced_applicable"] if flag else None
        intended = list(INTENDED_ALWAYS) + (["advanced"] if advanced_applicable else [])
        row = {}
        for dim in CORE:
            needed = policy["demonstrated_min_distinct_questions"][dim]
            mcq, pbq_n = len(dims.get(dim, ())), len(pbq_counts[cid].get(dim, ()))
            n = mcq + pbq_n
            row[dim] = {"reachable": n >= needed, "basis": "own" if n >= needed else None,
                        "reviewed_items": n, "mcq_items": mcq, "pbq_items": pbq_n,
                        "fallback_items": len(fallback[cid].get(dim, ())), "needed": needed,
                        "intended": dim in intended,
                        # reviewed as not applicable (advanced_applicable false): never shown or counted as a gap
                        "not_applicable": dim == "advanced" and advanced_applicable is False,
                        "reason": None if n >= needed else UNREACHABLE_REASON}
        if not row["foundational"]["reachable"]:
            via = [d for d in implying if row[d]["reachable"]]
            if via:
                row["foundational"].update(reachable=True, basis="implied", implied_by=via, reason=None)
        reach = [d for d in CORE if row[d]["reachable"]]
        missing = [d for d in intended if not row[d]["reachable"]]
        row.update(reachable_dimensions=reach, reachable=bool(reach), reason=None if reach else UNREACHABLE_REASON,
                   intended_dimensions=intended, advanced_applicable=advanced_applicable,
                   complete=not missing, incomplete_dimensions=missing)
        out[cid] = row
    return out


def reachability_summary(reach: dict) -> dict:
    """Counts for reports: concepts with no reachable core dimension, and per-dimension unreachable counts."""
    return {"concepts": len(reach),
            "unreachable_concepts": sorted(c for c, r in reach.items() if not r["reachable"]),
            "unreachable_by_dimension": {d: sum(not r[d]["reachable"] for r in reach.values()) for d in CORE},
            "reason": UNREACHABLE_REASON}


def intended_summary(reach: dict) -> dict:
    """Policy v5 intended-level reachability for reports: per dimension, concepts that intend it and can reach it;
    complete concepts (every intended dimension reachable); advanced_applicable review status; fallback items."""
    by_dim = {d: {"intended": sum(r[d]["intended"] for r in reach.values()),
                  "reachable": sum(r[d]["intended"] and r[d]["reachable"] for r in reach.values()),
                  "via_pbq": sum(r[d]["intended"] and r[d]["pbq_items"] > 0 for r in reach.values()),
                  "fallback_items": sum(r[d]["fallback_items"] for r in reach.values())} for d in CORE}
    return {"concepts": len(reach),
            "complete_concepts": sum(r["complete"] for r in reach.values()),
            "incomplete_concepts": sorted(c for c, r in reach.items() if not r["complete"]),
            "by_dimension": by_dim,
            "advanced_applicable": {"true": sum(r["advanced_applicable"] is True for r in reach.values()),
                                    "false": sum(r["advanced_applicable"] is False for r in reach.values()),
                                    "not_reviewed": sum(r["advanced_applicable"] is None for r in reach.values())},
            "fallback_items": sum(v["fallback_items"] for v in by_dim.values())}


def _canonical_concept(cid, rules):
    cid = rules.get("equivalent_concept_ids", {}).get(cid, cid)
    return None if cid in rules.get("semantic_revisions", {}) else cid  # PBQ records carry no concept_revision


def unreviewed_pbq_ids() -> set:
    """IDs of bundled PBQs whose content review is not independent_agent_reviewed or human_verified (2026-11-08).
    PBQ IDs that are not in the bundle (removed items, test doubles) carry no review information and are not listed,
    the same convention as learning.unreviewed_question_ids."""
    try:
        from security_plus_engine import pbq as pbq_engine
        return {p["pbq_id"] for p in pbq_engine.load_pbqs()
                if (p.get("content_review") or {}).get("status", "agent_draft") not in VALIDATED}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def concept_mastery(questions, history, pbq_history=(), now=None, policy=None, compatibility=None, subskills=None,
                    unreviewed_pbqs=None, evidence_levels=None, pbqs=None, subitems=None, exposures=None,
                    revisions=None, families=None) -> dict:
    """{concept_id: {dimension: {...}, "stage", "misconception_signals", "explanation", "policy_version"}}.
    `unreviewed_pbqs`: PBQ IDs whose attempts never count (default: the unreviewed PBQs of `pbqs`).
    `evidence_levels`: policy v5 reviewed levels (default: evidence_levels.json). `pbqs`: the PBQ catalog used for
    v5 PBQ core evidence and reachability (default: the bundled PBQs). `subitems`: the v6 subitem map (default:
    pbq_subskills.json "items"). `exposures`: extra {item_id: [times]} shown outside study history (mock exams, the
    exposure ledger), used with every study attempt as exposure for the v6 spacing rule. `revisions`: the content
    revision ledger (default: data/content_revisions.json).

    Policy v6: an attempt on a retired item, or on a version older than an evidence-invalidating revision, is
    EXPOSURE only (never positive or negative evidence); likewise provisional and unreviewed attempts."""
    policy = policy or load_policy()
    levels = load_evidence_levels() if evidence_levels is None else evidence_levels
    catalog = load_pbq_catalog() if pbqs is None else list(pbqs)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    rules = load_history_compatibility() if compatibility is None else compatibility
    subskills = load_subskills() if subskills is None else subskills
    subitem_basis = policy.get("pbq_evidence_basis") == "subitem_mapping"
    subitems = (load_subitem_map() if subitems is None else subitems) if subitem_basis else {}
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    by_id = {q.question_id: q for q in questions}
    # round 12a (K4): ONE shared context for this consumer's inputs (evidence.consumer_context): CDX1-09
    # de-duplication, the exposure map (CX-4: every attempt, provisional or not, plus mock/ledger exposures) and the
    # independence units
    families_arg = families
    families = evidence.load_families() if families is None else families
    ctx = evidence.consumer_context(questions, history, pbq_history, extra=exposures, now=now, families=families,
                                    revisions=revisions, policy=policy, dedupe=True, pbqs=catalog,
                                    compatibility=rules)
    history, pbq_history = ctx.study_rows, ctx.pbq_rows  # round 14 (B1/B3): ACCEPTED, de-duplicated records
    # CX-4: exposure is tracked from EVERY attempt (provisional, unreviewed, retired, superseded) plus mock/ledger
    # exposures, independently of whether the attempt is evidence.
    # CDX0-02: PBQ attempts are exposures of their PBQ too, so a PBQ answered just after it was shown is a repeat.
    seen = ctx.exposures
    # CYC7-06: distinctness counts independence units (scenario family, else content), never IDs. unit_seen is the
    # exposure of each unit (any member shown = the unit shown), used for the same-unit spacing/repeat rules.
    units = ctx.units
    unit_index = ctx.unit_index  # MV-01: the revealed-repeat rule per independence unit
    unit_seen = defaultdict(list)
    for ident, times in seen.items():
        unit_seen[units.get(ident, ident)].extend(times)
    unit_seen = {k: sorted(v) for k, v in unit_seen.items()}
    ordered = []
    for _, cid, attempt in canonical_attempts(history, {q.concept_id for q in questions}, rules):
        stamp = utc_time(attempt.get("timestamp"))
        qid = attempt.get("question_id")
        q = by_id.get(qid) if isinstance(qid, str) else None  # final-run CS-08: unhashable IDs are skipped
        if stamp is None or stamp > now or q is None or q.purpose != "assessment":
            continue
        verdict = ctx.judge(q, attempt, kind="mcq", use="evidence", exposures=seen, now=now, compatibility=rules,
                            units=unit_index)
        if verdict.blocker in evidence.STATUS_BLOCKERS:
            continue  # provisional/unreviewed practice, retired items, superseded versions, knowledge checks,
            # concept mismatches and inconsistent records: exposure only
        ordered.append((stamp, verdict.concept_id, q, attempt, verdict))  # CYC7-02: the BANK's concept
    rows = defaultdict(lambda: defaultdict(list))
    first_strong = {}
    wrong = defaultdict(lambda: defaultdict(list))  # concept -> question -> chosen wrong options
    latest = defaultdict(dict)  # concept -> question -> latest correctness
    for stamp, cid, q, attempt, verdict in sorted(ordered, key=lambda r: r[0]):
        conf = attempt.get("confidence") if attempt.get("confidence") in {"sure", "unsure", "guess"} else None
        # CYC7-02: correctness re-derived by the shared verdict; CYC7-06: the independence unit drives distinctness
        ev = {"time": stamp, "question_id": q.question_id, "correct": verdict.correct is True,
              "confidence": conf, "difficulty": q.difficulty, "unit": units.get(q.question_id, q.question_id)}
        # round 11 (C3, CYC11-01): the same "previous non-own exposure" the verdict uses (own showing, own reveal and
        # own mock sitting excluded), over the whole unit, for the delayed-retrieval spacing mark
        ev["prev_exposure"] = ctx.unit_previous_exposure(q.question_id, stamp, attempt)
        if not verdict.eligible:  # evidence.attempt_verdict: "revealed_repeat"
            # FA-03 (policy v7): re-answering an item within retention_gap_days of a previous exposure of it (its key
            # was revealed) is exposure only: no evidence in any dimension, and the item's earlier evidence stands.
            # Misconception signals still see the answer (they are not mastery evidence).
            latest[cid][q.question_id] = ev["correct"]
            continue
        rows[cid][dimension_for(q, policy, levels)].append(ev)
        earlier = first_strong.get(cid)
        if earlier is not None and stamp - earlier >= timedelta(days=policy["retention_gap_days"]):
            rows[cid]["retention"].append(ev)
        if ev["correct"] and conf == "sure" and earlier is None:
            first_strong[cid] = stamp
        rows[cid]["_all"].append(ev)
        latest[cid][q.question_id] = ev["correct"]
        if not ev["correct"]:
            wrong[cid][q.question_id].append(attempt.get("answer"))
    skip_pbqs = {p["pbq_id"] for p in catalog if isinstance(p, dict) and isinstance(p.get("pbq_id"), str)
                 and not _pbq_reviewed(p)} if unreviewed_pbqs is None else set(unreviewed_pbqs)
    first_pbq = {}  # pbq_id -> (stamp, record): the FIRST valid attempt on each reviewed PBQ
    pbq_by_id = {p.get("pbq_id"): p for p in catalog if isinstance(p, dict)}
    for record in pbq_history:
        record = clean_attempt(record)  # FV-02: a list/dict pbq_id, mode or confidence is treated as missing
        if not isinstance(record, dict) or record.get("record_type") != "pbq_attempt" \
                or not isinstance(record.get("pbq_id"), str) or record["pbq_id"] in skip_pbqs:
            continue  # unreviewed PBQs are never mastery evidence (same rule as MCQs and readiness)
        stamp, frac = utc_time(record.get("timestamp")), record.get("fraction")
        if stamp is None or stamp > now or isinstance(frac, bool) or not isinstance(frac, (int, float)) or not 0 <= frac <= 1:
            continue
        item = pbq_by_id.get(record["pbq_id"])
        if ctx.judge(item, record, kind="pbq", use="status", now=now, unknown="no_review_info").blocker:
            continue  # CDX0-08: unreviewed, retired or superseded PBQs give no evidence in ANY dimension
        if record["pbq_id"] not in first_pbq or stamp < first_pbq[record["pbq_id"]][0]:
            first_pbq[record["pbq_id"]] = (stamp, record)
        if subitem_basis:  # v6 (CX-1): only correctly answered, mapped subitems; no aggregate task scores
            cfracs = {c: sum(sum(v) for v in lv.values()) / sum(len(v) for v in lv.values())
                      for c, lv in pbq_subitem_results(record, subitems, pbq_by_id.get(record["pbq_id"]),
                                                       policy).items()}
        else:
            cfracs = pbq_concept_fractions(record, subskills)
        for raw, cfrac in cfracs.items():
            cid = _canonical_concept(raw, rules)
            if cid and isinstance(cfrac, (int, float)) and not isinstance(cfrac, bool) and 0 <= cfrac <= 1:
                # CDX0-02: a positive PBQ result just after a previous showing of the PBQ is exposure only. The row is
                # kept (flagged) so the PBQ's FIRST attempt stays first; it never counts as strong or best.
                v = ctx.judge(item, record, kind="pbq", use="evidence", exposures=seen, now=now,
                              unknown="no_review_info", positive=cfrac >= policy["pbq_emerging_fraction"])
                rows[cid]["pbq"].append({"time": stamp, "question_id": record.get("pbq_id"), "fraction": float(cfrac),
                                         "confidence": record.get("confidence"), "mode": record.get("mode"),
                                         **({"blocked": v.blocker} if v.blocker else {})})
    if subitem_basis:
        _add_pbq_subitem_evidence(rows, first_pbq, catalog, subitems, policy, rules, seen, revisions, now, ctx=ctx)
    else:
        _add_pbq_core_evidence(rows, first_pbq, catalog, subskills, policy, rules, seen, revisions, now, ctx=ctx)
    result = {}
    # families only when given explicitly (reachability then loads the same bundled file itself)
    reach = reachability(questions, policy, levels, catalog, subskills, subitems,
                         **({"families": families_arg} if families_arg is not None else {}))
    for cid, dims in rows.items():
        out = {"policy_version": policy["policy_version"]}
        creach = reach.get(cid)
        for dim in CORE:
            ev = dims.get(dim, [])
            by_unit = [{**e, "question_id": e.get("unit", e["question_id"])} for e in ev]  # CYC7-06
            out[dim] = {"level": _level(by_unit, dim, policy, now, unit_seen), "evidence": [_public(e) for e in ev],
                        "reachable": bool(creach and creach[dim]["reachable"]),
                        "unreachable_reason": None if creach and creach[dim]["reachable"] else UNREACHABLE_REASON}
        # AC-02: a concept whose reviewed bank cannot demonstrate any core dimension says so (machine-readable).
        out["reachable_dimensions"] = list(creach["reachable_dimensions"]) if creach else []
        out["unreachable_reason"] = None if out["reachable_dimensions"] else UNREACHABLE_REASON
        # Policy v5: intended levels. advanced is intended only where a reviewer marked advanced_applicable true, so
        # a concept is never "incomplete" (or penalised) for an advanced level it does not intend.
        out["intended_dimensions"] = list(creach["intended_dimensions"]) if creach else list(INTENDED_ALWAYS)
        out["advanced_applicable"] = creach["advanced_applicable"] if creach else None
        out["intended_complete"] = bool(creach and creach["complete"])
        for dim in CORE:
            out[dim]["intended"] = dim in out["intended_dimensions"]
        ret = dims.get("retention", [])
        ret_strong = [e for e in ret if e["correct"] and e["confidence"] == "sure"]
        if not ret:
            ret_level = "none"
        elif ret_strong:
            last = max(r["time"] for r in ret_strong)
            missed = any(not e["correct"] and e["time"] > last for e in ret)
            ret_level = "at_risk" if missed or now - last > timedelta(days=policy["at_risk_after_days"]) else "demonstrated"
        else:
            ret_level = "emerging" if any(e["correct"] for e in ret) else "none"
        _apply_foundational_implication(out, dims, policy)
        out["intended_demonstrated"] = all(out[d]["level"] == "demonstrated" for d in out["intended_dimensions"])
        out["retention"] = {"level": ret_level, "evidence": [_public(e) for e in ret]}
        out["pbq"] = _pbq_level(dims.get("pbq", []), policy, now)
        out["calibration"] = _calibration(dims.get("_all", []), policy)
        signals = []
        for qid, opts in wrong[cid].items():
            if latest[cid].get(qid):
                continue  # answered correctly since; the signal is cleared
            try:
                chosen = sorted({o for o in opts if o is not None})
            except TypeError as exc:
                # round 12a (spec 11.4): recorded answers of incomparable types (a hand-edited miss whose answer is a
                # numeric string next to integer answers) are a malformed history file: a handled error, never a crash
                # (whether such a record conforms at all is owner question Q5)
                raise HistoryFormatError(f"The study history has answers of mixed types for {qid} "
                                         f"({sorted({type(o).__name__ for o in opts if o is not None})}); evidence "
                                         "is withheld until the file is repaired.") from exc
            for a in chosen:
                if opts.count(a) >= 2:
                    signals.append({"type": "repeated_option", "question_id": qid, "option": a, "times": opts.count(a)})
        sure_wrong = [e for e in dims.get("_all", []) if e["confidence"] == "sure" and not e["correct"]]
        if len(sure_wrong) >= 2:
            signals.append({"type": "confident_errors", "times": len(sure_wrong)})
        out["misconception_signals"] = signals
        out["stage"] = next((d for d in reversed(CORE) if out[d]["level"] == "demonstrated"), None)
        out["gaps_below_stage"] = [d for d in CORE[:CORE.index(out["stage"])] if out[d]["level"] == "at_risk"] \
            if out["stage"] else []
        out["explanation"] = explain(cid, out)
        result[cid] = out
    return result


def _judge(ctx, revisions, policy):
    """The shared verdict through an evidence context (round 14, B4: no consumer calls attempt_verdict itself); a
    direct caller of the PBQ helpers without one gets a context over no history with the same revisions / policy."""
    if ctx is None:
        ctx = evidence.consumer_context((), revisions=revisions, policy=policy)
    return lambda item, record, **kw: ctx.judge(item, record, **{"revisions": revisions, "policy": policy, **kw})


def _add_pbq_subitem_evidence(rows, first_pbq, catalog, subitems, policy, rules, seen=None, revisions=None, now=None,
                              ctx=None):
    """Policy v6 (CX-1): a reviewed PBQ's FIRST attempt supplies at most ONE item (its pbq_id) per concept and level,
    and only through subitems mapped to that concept in the reviewed subitem map, at the subitem's reviewed level
    (application by default; advanced only where the mapping documents level_basis). Every mapped subitem correct
    with confidence "sure" = one sure-correct item; every mapped subitem correct, not "sure" = a correct, unconfident
    item (never demonstrates); any mapped subitem wrong (or missing from the attempt's item_results) = one miss.
    Attempts without item_results and PBQs without subitem mappings give NO concept evidence. Aggregate task scores
    and the whole-PBQ fraction are never concept evidence."""
    if not policy.get("pbq_core_evidence"):
        return
    allowed = set(policy.get("pbq_core_dimensions", ()))
    by_id = {p.get("pbq_id"): p for p in catalog if isinstance(p, dict)}
    for pbq_id, (stamp, record) in first_pbq.items():
        item = by_id.get(pbq_id)
        if _judge(ctx, revisions, policy)(item, record, kind="pbq", use="status", now=now).blocker:
            continue
        tasks = {t.get("task_id") for t in item.get("tasks") or [] if isinstance(t, dict)}
        mapping = {t: subs for t, subs in (subitems.get(pbq_id) or {}).items() if t in tasks}
        conf = record.get("confidence") if record.get("confidence") in {"sure", "unsure", "guess"} else None
        for raw, levels in pbq_subitem_results(record, {pbq_id: mapping}, item, policy).items():
            cid = _canonical_concept(raw, rules)
            if not cid:
                continue
            for dim, oks in levels.items():
                if dim not in allowed or not oks:
                    continue
                # CDX0-02: the same revealed-repeat rule as MCQs (evidence.attempt_verdict); misses always count
                if not _judge(ctx, revisions, policy)(
                        item, record, kind="pbq", use="evidence", exposures=seen, now=now,
                        positive=all(oks) and conf == policy["demonstrated_requires_confidence"]).eligible:
                    continue
                rows[cid][dim].append({"time": stamp, "question_id": pbq_id, "correct": all(oks), "confidence": conf,
                                       "difficulty": item.get("difficulty"), "source": "pbq",
                                       "subitems": len(oks), "fraction": round(sum(oks) / len(oks), 4)})


def _add_pbq_core_evidence(rows, first_pbq, catalog, subskills, policy, rules, seen=None, revisions=None, now=None,
                           ctx=None):
    """Policy v5 (pbq_core_evidence): a reviewed PBQ's FIRST attempt may supply ONE distinct item (its pbq_id) for
    application, and for advanced when pbq_task_dimensions allows it, per concept mapped by pbq_subskills.json.

    Score = points earned / points available over the concept's mapped tasks that can evidence the dimension (for
    advanced on a non-hard PBQ: only its rule_table/order tasks with >= 6 points), from the attempt's task_scores
    (no task scores = no core evidence; the whole-PBQ fraction is never used here). Score >= pbq_demonstrated_fraction
    with confidence "sure" = one sure-correct item; score < pbq_emerging_fraction (any confidence) = one miss; in
    between, or >= the fraction but not "sure", = nothing. Later attempts on the same PBQ never count (they can be
    memorised), so one PBQ never supplies two items, and never its own spacing or at_risk clearing."""
    if not policy.get("pbq_core_evidence"):
        return
    by_id = {p.get("pbq_id"): p for p in catalog if isinstance(p, dict)}
    for pbq_id, (stamp, record) in first_pbq.items():
        item = by_id.get(pbq_id)
        scores = record.get("task_scores")
        if _judge(ctx, revisions, policy)(item, record, kind="pbq", use="status", now=now).blocker \
                or not isinstance(scores, dict):
            continue
        for raw, task_ids in _concept_tasks(pbq_id, subskills).items():
            cid = _canonical_concept(raw, rules)
            if not cid:
                continue
            for dim, dim_tasks in pbq_task_dimensions(item, task_ids, policy).items():
                got = total = 0.0
                for t in dim_tasks:
                    row = scores.get(t)
                    if isinstance(row, (list, tuple)) and len(row) >= 2 and all(
                            isinstance(x, (int, float)) and not isinstance(x, bool) for x in row[:2]) and row[1] > 0:
                        got, total = got + row[0], total + row[1]
                if not total:
                    continue
                frac = got / total
                conf = record.get("confidence") if record.get("confidence") in {"sure", "unsure", "guess"} else None
                if frac >= policy["pbq_demonstrated_fraction"] and conf == policy["demonstrated_requires_confidence"]:
                    correct = True
                elif frac < policy["pbq_emerging_fraction"]:
                    correct = False
                else:
                    continue
                if not _judge(ctx, revisions, policy)(item, record, kind="pbq", use="evidence", exposures=seen,
                                                      now=now, positive=correct).eligible:
                    continue  # CDX0-02
                rows[cid][dim].append({"time": stamp, "question_id": pbq_id, "correct": correct, "confidence": conf,
                                       "difficulty": item.get("difficulty"), "source": "pbq",
                                       "fraction": round(frac, 4)})


def _pbq_level(ev, policy, now):
    """First attempt per PBQ counts (repeats can be memorised). Demonstrated needs a sure first attempt at or above
    the demonstrated fraction; a later attempt below the emerging fraction, or age beyond at_risk_after_days, marks
    at_risk, cleared only by a NEWER sure first attempt on a PBQ at or above the demonstrated fraction."""
    if not ev:
        return {"level": "none", "evidence": []}
    ev = sorted(ev, key=lambda e: e["time"])
    first = {}
    for e in ev:
        first.setdefault(e["question_id"], e)
    # CDX0-02: a first attempt blocked by evidence.attempt_verdict (a revealed repeat) is exposure only: never
    # strong, never the best score; later attempts never take its place as "first".
    counted = [e for e in first.values() if not e.get("blocked")]
    strong = [e for e in counted if e["confidence"] == "sure" and e["fraction"] >= policy["pbq_demonstrated_fraction"]]
    best = max(counted, key=lambda e: e["fraction"]) if counted else {"fraction": 0.0}
    ev_counted = [e for e in ev if not e.get("blocked")]
    if strong:
        latest_strong = max(e["time"] for e in strong)
        regressed = any(e["time"] > latest_strong and e["fraction"] < policy["pbq_emerging_fraction"] for e in ev_counted)
        stale = now - latest_strong > timedelta(days=policy["at_risk_after_days"])
        level = "at_risk" if regressed or stale else "demonstrated"
    elif counted and best["fraction"] >= policy["pbq_emerging_fraction"]:
        level = "emerging"
    else:
        level = "attempted"
    modes = sorted({e.get("mode") or "unknown" for e in ev})
    return {"level": level, "first_attempt_best": best["fraction"], "modes": modes, "evidence": [_public(e) for e in ev]}


def _calibration(allv, policy):
    sure = [e for e in allv if e["confidence"] == "sure"]
    unsure = [e for e in allv if e["confidence"] in {"unsure", "guess"}]
    sure_wrong = sum(not e["correct"] for e in sure)
    lucky = sum(e["correct"] for e in unsure)
    level = "insufficient"
    if len(sure) >= policy["calibration_min_sure_answers"]:
        level = "overconfident" if sure_wrong / len(sure) >= policy["overconfident_sure_wrong_rate"] else "calibrated"
    if level != "overconfident" and len(unsure) >= policy["underconfident_min_unsure_answers"] \
            and lucky / len(unsure) >= policy["underconfident_unsure_accuracy"]:
        level = "underconfident"
    return {"level": level, "sure_answers": len(sure), "sure_wrong": sure_wrong,
            "unsure_or_guess_answers": len(unsure), "correct_but_unsure_or_guess": lucky}


def _public(e):
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in e.items()
            if k not in ("unit", "prev_exposure")}


def explain(cid, out) -> str:
    parts = [f"{d}: {out[d]['level']} ({len(out[d]['evidence'])} attempts"
             + (f"; implied by {', '.join(out[d]['implied_by'])}" if out[d].get("basis") == "implied" else "") + ")"
             for d in CORE + ("retention", "pbq") if out[d]["level"] != "none"]
    cal = out["calibration"]
    if cal["level"] in {"overconfident", "underconfident"}:
        parts.append(f"calibration: {cal['level']} ({cal['sure_wrong']} of {cal['sure_answers']} 'sure' wrong; "
                     f"{cal['correct_but_unsure_or_guess']} of {cal['unsure_or_guess_answers']} unsure/guess correct)")
    if out.get("misconception_signals"):
        parts.append(f"{len(out['misconception_signals'])} repeated-error signal(s)")
    if out.get("gaps_below_stage"):
        parts.append(f"at risk below stage: {', '.join(out['gaps_below_stage'])}")
    if out.get("unreachable_reason"):
        parts.append("no core dimension can be demonstrated with the current reviewed bank "
                     f"({out['unreachable_reason']})")
    return f"{cid} (mastery policy v{out['policy_version']}) — " + ("; ".join(parts) if parts else "no evidence yet")


def spacing_holds(questions, history, now, policy=None, evidence_levels=None, revisions=None, exposures=None):
    """held(question) -> bool, shared by EVERY selection path (CX-2: adaptive start, after_answer, PBQ remediation,
    quizzes, the web queues). Mastery needs two DIFFERENT questions of a dimension whose sure-correct evidence is
    >= demonstrated_min_spacing_hours apart. Serving a concept's next NEVER-SHOWN item of a dimension minutes after
    another item's first sure-correct answer would spend its first answer without spaced evidence, so it is held:
    True when `question` has never been shown (no attempt of any kind, no mock/ledger exposure), and every OTHER
    item of its concept and dimension that has eligible sure-correct evidence got its first one less than the spacing
    ago (at least one such item exists). Seen items are never held (a repeat spends nothing), so due reviews are
    unaffected. Never holds when demonstrated_spacing_distinct_questions_only is off."""
    policy = policy or load_policy()
    if not policy.get("demonstrated_spacing_distinct_questions_only"):
        return lambda q: False
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    spacing = timedelta(hours=policy["demonstrated_min_spacing_hours"])
    sure = policy["demonstrated_requires_confidence"]
    by_id = {q.question_id: q for q in questions}
    # one exposure map (tags kept: the owner exemption of open-session showings applies in the verdict below)
    ctx = evidence.consumer_context(questions, history, extra=exposures, now=None, revisions=revisions,
                                    policy=policy)  # round 12a (K4)
    times = ctx.exposures
    shown = evidence.seen_ids(times)  # an item only ON SCREEN in an open session is not yet spent
    shown |= {a.get("question_id") for a in history if isinstance(a, dict) and isinstance(a.get("question_id"), str)}
    first = {}  # (concept, dimension) -> {independence unit: first eligible sure-correct time} (CYC7-06)
    unit = ctx.units
    unit_index = ctx.unit_index  # MV-01
    for a in ctx.accepted_study:  # round 14 (B3): accepted records only
        if not isinstance(a, dict) or not isinstance(a.get("question_id"), str):
            continue
        t, q = utc_time(a.get("timestamp")), by_id.get(a["question_id"])
        if t is None or t > now or q is None or getattr(q, "purpose", "assessment") != "assessment" \
                or not (a.get("correct") is True and a.get("confidence") == sure) \
                or not ctx.judge(q, a, kind="mcq", use="evidence", exposures=times, now=now,
                                 units=unit_index).eligible:
            continue  # shared rule: status blockers and FA-03 revealed repeats hold nothing
        try:
            key = (q.concept_id, dimension_for(q, policy, evidence_levels))
        except ValueError:
            continue
        slot = first.setdefault(key, {})
        u = unit.get(q.question_id, q.question_id)
        slot[u] = min(slot.get(u, t), t)

    def held(q):
        if q.question_id in shown or (getattr(q, "content_review", None) or {}).get("status", "agent_draft") \
                not in VALIDATED or getattr(q, "purpose", "assessment") != "assessment":
            return False  # seen items spend nothing; unreviewed items are never evidence
        try:
            others = {k: t for k, t in first.get((q.concept_id, dimension_for(q, policy, evidence_levels)), {}).items()
                      if k != unit.get(q.question_id, q.question_id)}
        except ValueError:
            return False
        return bool(others) and all(now - t < spacing for t in others.values())

    def release_at(q):
        """When held(q) stops holding (FA-05): the earliest other item's first sure-correct time + the spacing."""
        try:
            others = [t for k, t in first.get((q.concept_id, dimension_for(q, policy, evidence_levels)), {}).items()
                      if k != unit.get(q.question_id, q.question_id)]
        except ValueError:
            return None
        return min(others) + spacing if others else None
    held.release_at = release_at
    return held


def filter_spacing_holds(ordered, questions, history, now=None, policy=None, evidence_levels=None, exposures=None):
    """An ordered list of questions for a quiz/queue with held items removed (CX-2). Because a quiz is fixed when it
    starts, an unseen item is also removed when an EARLIER unseen item of the same concept and dimension is already in
    the list (both could be answered sure-correct minutes apart in one sitting). Returns (kept, held_ids)."""
    now = now or datetime.now(timezone.utc)
    policy = policy or load_policy()
    held = spacing_holds(questions, history, now, policy, evidence_levels, exposures=exposures)
    if not policy.get("demonstrated_spacing_distinct_questions_only"):
        return list(ordered), []
    shown = {a.get("question_id") for a in history if isinstance(a, dict)} | evidence.seen_ids(exposures or {})
    kept, dropped, pending = [], [], set()
    for q in ordered:
        reviewed = (getattr(q, "content_review", None) or {}).get("status", "agent_draft") in VALIDATED
        if q.question_id in shown or not reviewed or getattr(q, "purpose", "assessment") != "assessment":
            kept.append(q)
            continue
        try:
            key = (q.concept_id, dimension_for(q, policy, evidence_levels))
        except ValueError:
            kept.append(q)
            continue
        if held(q) or key in pending:
            dropped.append(q.question_id)
            continue
        pending.add(key)
        kept.append(q)
    return kept, dropped
