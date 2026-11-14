"""Reusable interactive performance-based question (PBQ) framework.

Exam-agnostic: nothing here is specific to Security+. Exam content lives in
data/pbqs/*.json. A PBQ is a scenario with exhibits (tables, logs, diagrams as text)
and one or more interactive tasks:

  match         assign each item to a choice (drag-and-drop / dropdown per row)
  multi_select  select every applicable choice (e.g. log lines that are indicators)
  order         put steps into sequence
  numeric       fill numeric fields (calculations), graded with a tolerance
  rule_table    build an ordered rule table from selectable fields; graded by
                simulating hidden test flows with first-match semantics and an
                implicit default action, so any rule set that behaves correctly
                earns credit (not just one memorized answer)

Grading is deterministic. multi_select, order and rule_table partial credit is
chance-corrected (select-all, allow-all and random orderings earn ~0); match and numeric
give plain per-item credit without chance correction. Partial credit is an internal
practice policy only; it
makes no claim to match any vendor's (including CompTIA's) undisclosed scoring.

`public_view` returns what may be shown before submission (exam mode): solutions,
expected outcomes, accepted answers, tolerances and explanations are removed.
"""
from __future__ import annotations

import copy
import hashlib
from datetime import date
import json
import math
import random
from pathlib import Path
import re

TASK_KINDS = {"match", "multi_select", "order", "numeric", "rule_table"}
PBQ_DIR = Path(__file__).resolve().parent / "data" / "pbqs"
REVIEW_STATUSES = {"agent_draft", "independent_agent_reviewed", "human_verified"}

# Keys that must never appear in an exam-mode view.
SECRET_KEYS = {"solution", "expected", "explanation", "explanations", "tolerance", "answer",
               "reference_solution", "test_flows", "debrief", "accepted",
               # describe the reference rules (Phase 2 audit L2):
               "permitted_generalizations", "permitted_generalizations_rationale",
               "critical_pairs",  # machine-readable grading data; the disclosed critical_rule text explains it
               "must_precede",  # order prerequisites (reveal part of the order); prerequisite_rule explains them
               "permitted_extra_allows", "permitted_extra_allows_rationale"}


# --------------------------------------------------------------------------- loading

def load_pbqs(directory: Path = PBQ_DIR) -> list[dict]:
    pbqs = []
    if not directory.is_dir():
        return pbqs
    for path in sorted(directory.glob("*.json")):
        records = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError(f"{path.name} must contain a JSON array of PBQs.")
        pbqs.extend(records)
    ids = [p.get("pbq_id") for p in pbqs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate PBQ ID.")
    return sorted(pbqs, key=lambda p: p["pbq_id"])


# --------------------------------------------------------------------------- validation

def _ids(entries):
    return [e["id"] for e in entries]


def _validate_pbq_unsafe(pbq: dict, concept_objectives: dict[str, str] | None = None,
                 acronym_ids: set[str] | None = None) -> list[str]:
    """Return a list of problems (empty means valid).

    concept_objectives maps concept_id -> objective_id; acronym_ids are inventory IDs.
    """
    errors = []
    pid = pbq.get("pbq_id", "?")
    for field in ("pbq_id", "title", "scenario", "difficulty", "source"):
        if not isinstance(pbq.get(field), str) or not pbq[field].strip():
            errors.append(f"{pid}: {field} must be nonempty text")
    for field in ("objective_ids", "concept_ids", "tasks"):
        if not isinstance(pbq.get(field), list) or not pbq[field]:
            errors.append(f"{pid}: {field} must be a nonempty list")
    if errors:
        return errors
    if pbq["difficulty"] not in {"medium", "hard"}:
        errors.append(f"{pid}: PBQ difficulty must be medium or hard")
    if not isinstance(pbq.get("debrief"), str) or not pbq["debrief"].strip():
        errors.append(f"{pid}: debrief (post-submission explanation) is required")
    review = pbq.get("content_review", {})
    if review.get("status") not in REVIEW_STATUSES or review.get("independently_verified") is not (
            review.get("status") == "human_verified"):
        errors.append(f"{pid}: content_review must use a known status; independently_verified only for human_verified")
    if concept_objectives is not None:
        for cid in pbq["concept_ids"]:
            if cid not in concept_objectives:
                errors.append(f"{pid}: unknown concept {cid}")
            elif concept_objectives[cid] not in pbq["objective_ids"]:
                errors.append(f"{pid}: concept {cid} belongs to objective {concept_objectives[cid]}, not listed")
    if acronym_ids is not None:
        for aid in pbq.get("acronym_ids", []):
            if aid not in acronym_ids:
                errors.append(f"{pid}: unknown acronym inventory ID {aid}")
    seen = set()
    for task in pbq["tasks"]:
        tid = task.get("task_id")
        if not tid or tid in seen:
            errors.append(f"{pid}: task IDs must be unique and nonempty")
        seen.add(tid)
        kind = task.get("kind")
        where = f"{pid}/{tid}"
        if kind not in TASK_KINDS:
            errors.append(f"{where}: unknown task kind {kind!r}")
            continue
        if not isinstance(task.get("prompt"), str) or not task["prompt"].strip():
            errors.append(f"{where}: prompt required")
        if type(task.get("points")) is not int or task["points"] < 1:
            errors.append(f"{where}: points must be a positive integer")
        errors.extend(f"{where}: {e}" for e in _VALIDATORS[kind](task))
    return errors


def _validate_match(task):
    errors = []
    items, choices = _ids(task.get("items", [])), set(_ids(task.get("choices", [])))
    solution = task.get("solution", {})
    if len(items) < 2 or len(choices) < 2:
        errors.append("match needs at least two items and two choices")
    if set(solution) != set(items):
        errors.append("solution must cover every item exactly")
    for item, accepted in solution.items():
        accepted = accepted if isinstance(accepted, list) else [accepted]
        if not accepted or any(a not in choices for a in accepted):
            errors.append(f"solution for {item} references an unknown choice")
    if set(task.get("explanations", {})) != set(items):
        errors.append("every item needs an explanation")
    return errors


def _validate_multi(task):
    errors = []
    choices = _ids(task.get("choices", []))
    solution = task.get("solution", [])
    if not isinstance(solution, list):
        return ["multi_select solution must be a list of choice ids"]
    if len(choices) < 3:
        errors.append("multi_select needs at least three choices")
    if not solution or any(s not in choices for s in solution) or len(set(solution)) != len(solution):
        errors.append("solution must be a nonempty list of distinct known choices")
    if len(solution) == len(choices):
        errors.append("solution cannot be every choice")
    if set(task.get("explanations", {})) != set(choices):
        errors.append("every choice needs an explanation")
    return errors


def _validate_order(task):
    errors = []
    items = _ids(task.get("items", []))
    if len(items) < 3 or sorted(task.get("solution", [])) != sorted(items):
        errors.append("order solution must be a permutation of at least three items")
    if not isinstance(task.get("explanation"), str) or not task["explanation"].strip():
        errors.append("order task needs an explanation")
    if "must_precede" in task:  # FL-11a (Codex ADVP-06/ADVP1-01/ADVP2-01): mandatory prerequisites
        pairs = task["must_precede"]
        if not isinstance(pairs, list) or not pairs or not all(
                isinstance(p, list) and len(p) == 2 and all(isinstance(x, str) for x in p) and p[0] != p[1]
                and set(p) <= set(items) for p in pairs):
            errors.append("must_precede must be a non-empty list of [earlier, later] pairs of distinct item ids")
        elif sorted(task.get("solution", [])) == sorted(items):
            pos = {item: i for i, item in enumerate(task["solution"])}
            if any(pos[a] > pos[b] for a, b in pairs):
                errors.append("the reference order itself breaks a must_precede pair")
        rule = task.get("prerequisite_rule")
        if not isinstance(rule, str) or not rule.strip():
            errors.append("must_precede needs a learner-visible prerequisite_rule explaining the prerequisites")
    return errors


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_numeric(task):
    errors = []
    fields = task.get("fields", [])
    if not fields:
        errors.append("numeric task needs fields")
    for f in fields:
        if not _finite(f.get("answer")) or not _finite(f.get("tolerance")) \
                or f["tolerance"] < 0 or not f.get("explanation"):  # final-run CS-09: NaN/Infinity rejected
            errors.append(f"field {f.get('id')} needs a numeric answer, nonnegative tolerance and explanation")
    return errors


def _validate_rules_unsafe(task):
    errors = []
    columns = task.get("columns", {})
    if "action" not in columns or not {"allow", "deny"} <= set(columns["action"]):
        errors.append("rule_table needs an action column with allow and deny")
    if task.get("default_action") not in {"allow", "deny"}:
        errors.append("default_action must be allow or deny")
    for flow in task.get("test_flows", []):
        if flow.get("critical") and flow.get("expected") != "deny":
            errors.append(f"critical flow {flow.get('id')} must be expected 'deny' (critical = must never be allowed)")
    pairs = task.get("critical_pairs", [])
    if not isinstance(pairs, list):
        errors.append("critical_pairs must be a list of [source, destination] pairs")
        pairs = []
    if pairs and set(columns) != {"action", "source", "destination", "service"}:
        errors.append("critical_pairs requires exactly the columns action, source, destination and service")
    if any(not isinstance(f, dict) or not {"source", "destination", "service", "expected"} <= set(f)
           for f in task.get("test_flows", [])):
        errors.append("every test flow needs source, destination, service and expected")
    for pair in pairs:
        if not (isinstance(pair, list) and len(pair) == 2 and "any" not in pair and all(
                z in columns.get("source", []) and z in columns.get("destination", []) for z in pair)):
            errors.append(f"critical pair {pair!r} must name two known zones")
    errors.extend(_permitted_extra_allows_problems(task))  # final-run CS-01
    if "required_endpoint" in task:  # FL-11a (Codex ADVP-12): a host firewall's rules must all name its host
        host = task["required_endpoint"]
        if not (isinstance(host, str) and host != "any" and host in columns.get("source", [])
                and host in columns.get("destination", [])):
            errors.append("required_endpoint must be a concrete value of both the source and destination columns")
        elif any(isinstance(r, dict) and host not in (r.get("source"), r.get("destination"))
                 for r in task.get("reference_solution") or []):
            errors.append("every reference rule must name the required_endpoint as its source or destination")
    if errors:  # structural problems: stop before any check that grades or probes with the malformed data
        return errors
    ref = task.get("reference_solution")
    fields = [c for c in columns if c != "action"]
    if not errors and ref and isinstance(ref, list) and all(isinstance(r, dict) and all(c in r for c in ["action"] + fields)
                                                            for r in ref):
        if critical_pair_breaches(task, ref):
            errors.append("the reference solution itself opens a critical pair")
    if type(task.get("max_rules")) is not int or task["max_rules"] < 1:
        errors.append("max_rules must be a positive integer")
    match_fields = [c for c in columns if c != "action"]
    flows = task.get("test_flows", [])
    if len(flows) < 2 or not any(f.get("expected") == "allow" for f in flows) or not any(
            f.get("expected") == "deny" for f in flows):
        errors.append("test_flows must include allowed and denied flows")
    for flow in flows:
        if set(match_fields) - set(flow) or not flow.get("explanation"):
            errors.append(f"flow {flow.get('id')} must give every match field and an explanation")
        for c in match_fields:
            if flow.get(c) not in columns[c] or flow.get(c) == "any":
                errors.append(f"flow {flow.get('id')} uses an invalid concrete value for {c}")
    ref = task.get("reference_solution")
    if not isinstance(ref, list) or not ref:
        errors.append("a reference_solution is required")
    else:
        problems = rule_table_problems(task, ref)
        if problems:
            errors.append("reference_solution is malformed: " + "; ".join(problems))
        elif _grade_rules(task, ref, True)["score"] != task["points"]:
            errors.append("reference_solution does not pass every test flow")
        else:
            errors.extend(undetected_generalizations(task))
    return errors


def undetected_generalizations(task) -> list[str]:
    """Least-privilege check on the hidden flows themselves.

    Widening any single field of any reference rule to 'any' must lose credit, unless
    the task explicitly declares that generalization harmless. Otherwise an over-broad
    learner rule could earn full marks.
    """
    permitted = task.get("permitted_generalizations", [])
    ref = task["reference_solution"]
    fields = [c for c in task["columns"] if c != "action"]
    allowed = set()
    for entry in permitted:
        if not isinstance(entry, dict) or entry.get("field") not in fields or \
                type(entry.get("rule")) is not int or not 1 <= entry["rule"] <= len(ref):
            return [f"invalid permitted_generalizations entry {entry!r}"]
        allowed.add((entry["rule"], entry["field"]))
    if permitted and not task.get("permitted_generalizations_rationale"):
        return ["permitted_generalizations need a rationale"]
    if "any" not in task["columns"].get(fields[0], []):
        return []
    from itertools import combinations
    problems = []
    for n, rule in enumerate(ref, 1):
        open_fields = [f for f in fields if rule[f] != "any" and "any" in task["columns"][f]]
        # Single-field and two-field widenings; a widening is excused only if every
        # widened field is declared harmless for that rule.
        for size in (1, 2):
            for combo in combinations(open_fields, size):
                if all((n, f) in allowed for f in combo):
                    continue
                widened = [dict(r) for r in ref]
                for f in combo:
                    widened[n - 1][f] = "any"
                if _grade_rules(task, widened, True)["score"] == task["points"]:
                    problems.append(f"no test flow detects widening rule {n} {'+'.join(combo)} to 'any'")
    return problems


def validate_pbq(pbq, concept_objectives=None, acronym_ids=None):
    """Return a list of problems (empty means valid). Never raises: malformed hand-edited data is reported."""
    if not isinstance(pbq, dict):
        return ["PBQ must be a JSON object"]
    try:
        return _validate_pbq_unsafe(pbq, concept_objectives, acronym_ids)
    except (TypeError, AttributeError, KeyError, ValueError, IndexError) as exc:
        return [f"{pbq.get('pbq_id', '?')}: malformed PBQ ({type(exc).__name__}: {exc})"]


def _validate_rules(task):
    """Never raises: any structural surprise in a hand-edited rule table is reported as an error (R2 review)."""
    try:
        return _validate_rules_unsafe(task)
    except (TypeError, AttributeError, KeyError, ValueError, IndexError) as exc:
        return [f"rule_table is malformed ({type(exc).__name__}: {exc})"]


_VALIDATORS = {"match": _validate_match, "multi_select": _validate_multi, "order": _validate_order,
               "numeric": _validate_numeric, "rule_table": _validate_rules}


# --------------------------------------------------------------------------- exam view

def _rng(pbq_id: str, task_id: str, part: str, salt) -> random.Random:
    return random.Random(int(hashlib.sha256(f"{pbq_id}/{task_id}/{part}/{salt}".encode()).hexdigest(), 16))


def _shuffled(pbq_id: str, task_id: str, values: list, salt="") -> list:
    """Display order for order tasks: a uniform random permutation other than the solution order. (The Phase 2 audit
    case of 4 of 6 steps pre-placed came from a fixed hash seed; layouts now vary per attempt.)"""
    # Uniform shuffle that only rejects the solution order itself: a "few items pre-placed" rule would create the
    # reverse cue (items shown in place less often than chance; B4 review).
    rng = _rng(pbq_id, task_id, "order", salt)
    for _ in range(100):
        result = list(values)
        rng.shuffle(result)
        if result != values or len(values) < 2:
            return result
    return values[1:] + values[:1]


def _mixed(pbq_id, task_id, part, values, salt):
    result = list(values)
    _rng(pbq_id, task_id, part, salt).shuffle(result)
    return result


def public_view(pbq: dict, seed="") -> dict:
    """Copy safe to show before submission: no solutions, expectations or explanations, and no authored order.

    Choices, match items and order items are shuffled with a seed (pass the attempt id, so one attempt keeps a stable
    layout across reruns and each new attempt differs). Grading uses ids, never positions."""
    view = {k: copy.deepcopy(v) for k, v in pbq.items() if k not in SECRET_KEYS | {"content_review"}}
    tasks = []
    for task in pbq["tasks"]:
        public = {k: copy.deepcopy(v) for k, v in task.items() if k not in SECRET_KEYS}
        pid, tid = pbq["pbq_id"], task["task_id"]
        if task["kind"] in {"match", "multi_select"}:
            public["choices"] = _mixed(pid, tid, "choices", public["choices"], seed)
        if task["kind"] == "match":
            public["items"] = _mixed(pid, tid, "items", public["items"], seed)
        if task["kind"] == "order":
            by_id = {i["id"]: i for i in task["items"]}
            public["items"] = [by_id[i] for i in _shuffled(pid, tid, task["solution"], seed)]
        if task["kind"] == "numeric":
            public["fields"] = [{k: v for k, v in f.items() if k not in SECRET_KEYS} for f in task["fields"]]
        if task["kind"] == "rule_table":
            # The learner sees requirements (in the prompt/scenario), never the graded flows.
            public["match_fields"] = [c for c in task["columns"] if c != "action"]
        tasks.append(public)
    view["tasks"] = tasks
    return view


# --------------------------------------------------------------------------- grading

def _status(score, maximum, complete):
    if not complete:
        return "incomplete"
    if score >= maximum:
        return "correct"
    return "partial" if score > 0 else "incorrect"


def _grade_match(task, response, partial):
    solution = task["solution"]
    response = response if isinstance(response, dict) else {}
    right, feedback = 0, []
    for item in _ids(task["items"]):
        accepted = solution[item] if isinstance(solution[item], list) else [solution[item]]
        given = response.get(item)
        ok = given in accepted
        right += ok
        feedback.append({"item": item, "given": given, "correct": ok, "accepted": accepted,
                         "explanation": task["explanations"][item]})
    complete = all(response.get(i) is not None for i in _ids(task["items"]))
    return _finish(task, right, len(solution), complete, partial, feedback)


def _grade_multi(task, response, partial):
    choices = _ids(task["choices"])
    chosen = response if isinstance(response, list) else []
    # PS-01: non-string entries (None, numbers, lists, dicts) are invalid selections. They never raise; each
    # junk entry costs credit as a wrong selection, exactly like an unknown string ID.
    junk = sum(1 for c in chosen if not isinstance(c, str))
    chosen = list(dict.fromkeys(c for c in chosen if isinstance(c, str)))
    solution = set(task["solution"])
    tp = sum(c in solution for c in chosen)
    fp = sum(c not in solution for c in chosen) + junk  # unknown IDs count as wrong selections
    feedback = [{"item": c, "selected": c in chosen, "should_select": c in solution,
                 "explanation": task["explanations"][c]} for c in choices]
    limit = task.get("select_count")
    if limit is not None and len(chosen) + junk > limit:
        # Over-selection beyond the stated count earns nothing (prevents select-everything).
        return _finish(task, 0, 1, True, partial, feedback, note=f"More than {limit} selections.", exact=False)
    # Chance-corrected: hit rate minus false-alarm rate, so selecting everything scores 0.
    wrong_total = max(len(choices) - len(solution), 1)
    credit = max(0.0, tp / len(solution) - fp / wrong_total)
    return _finish(task, credit, 1, bool(chosen) or bool(junk), partial, feedback,
                   exact=(tp == len(solution) and fp == 0))


def _grade_order(task, response, partial):
    solution = task["solution"]
    given = response if isinstance(response, list) else []
    # PS-02: an order containing a non-string entry (None, number, list, dict) is incomplete and scores 0; it never
    # reaches sorted() or the position dict, which would raise on mixed or unhashable types.
    complete = all(isinstance(i, str) for i in given) and sorted(given) == sorted(solution)
    label = {i["id"]: i["label"] for i in task["items"]}
    feedback = [{"solution": solution, "given": given, "explanation": task["explanation"],
                 "solution_labels": [label.get(i, i) for i in solution],
                 "given_labels": [label.get(i, i) if isinstance(i, str) else repr(i)[:80] for i in given]}]
    if not complete:
        return _finish(task, 0, 1, False, partial, feedback)
    position = {item: i for i, item in enumerate(given)}
    broken = [(a, b) for a, b in task.get("must_precede", []) if position[a] > position[b]]
    if broken:  # FL-11a: a reversed mandatory prerequisite fails the task, whatever else is in order
        note = ("Prerequisite broken: " + "; ".join(f"{label.get(a, a)} must come before {label.get(b, b)}"
                                                   for a, b in broken)
                + ". The task scores 0. " + task.get("prerequisite_rule", ""))
        feedback.insert(0, {"problem": note, "prerequisites_broken": [list(p) for p in broken]})
        return {"score": 0, "max": task["points"], "status": "incorrect", "feedback": feedback, "note": note}
    pairs = [(a, b) for i, a in enumerate(solution) for b in solution[i + 1:]]
    concordant = sum(position[a] < position[b] for a, b in pairs)
    # Kendall-style: (concordant - discordant) / pairs, floored at 0, so a random order earns ~0.
    credit = max(0.0, (2 * concordant - len(pairs)) / len(pairs))
    return _finish(task, credit, 1, True, partial, feedback, exact=(given == solution))


def _number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:  # PS-03: a huge int (10**400, e.g. from json.loads) overflows float(); it is invalid input, not a crash
            number = float(value)
        except OverflowError:
            return None
        return number if math.isfinite(number) else None  # final-run CS-09
    text = str(value).strip()
    iso = re.fullmatch(r"(\d{4})[-/](\d{2})[-/](\d{2})", text)
    if iso:  # a date typed in ISO form for a YYYYMMDD field (PBQ-c8g review): 2027-02-16 -> 20270216
        try:  # final-run F-D02: an impossible calendar date (2027-02-30) is invalid input, not a number
            date(*(int(g) for g in iso.groups()))
        except ValueError:
            return None
        return float("".join(iso.groups()))
    try:
        number = float(text.replace(",", "").replace("$", "").replace("%", "").strip())
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None  # final-run CS-09: "nan", "inf", "1e400" are invalid input


def _grade_numeric(task, response, partial):
    response = response if isinstance(response, dict) else {}
    right, feedback, complete = 0, [], True
    for field in task["fields"]:
        value = _number(response.get(field["id"]))
        complete &= value is not None
        ok = value is not None and abs(value - field["answer"]) <= field["tolerance"]
        right += ok
        feedback.append({"item": field["id"], "given": response.get(field["id"]), "correct": ok,
                         "answer": field["answer"], "explanation": field["explanation"]})
    return _finish(task, right, len(task["fields"]), complete, partial, feedback)


def rule_table_problems(task, rules) -> list[str]:
    """Structural problems in a submitted rule list (unknown values, too many rules, a rule that does not name the
    task's required_endpoint)."""
    problems = []
    if not isinstance(rules, list):
        return ["rules must be a list"]
    if len(rules) > task["max_rules"]:
        problems.append(f"at most {task['max_rules']} rules are allowed")
    for n, rule in enumerate(rules, 1):
        if not isinstance(rule, dict):
            problems.append(f"rule {n} is not a row")
            continue
        for column, values in task["columns"].items():
            if rule.get(column) not in values:
                problems.append(f"rule {n}: {column} must be one of {values}")
        host = task.get("required_endpoint")  # FL-11a: this host's firewall filters only traffic to or from it
        if host and host not in (rule.get("source"), rule.get("destination")):
            problems.append(f"rule {n}: a host firewall on {host} only filters traffic to or from {host}; every rule "
                            f"must name {host} as its source or destination")
    return problems


def evaluate_flow(task, rules, flow) -> tuple[str, int | None]:
    """First matching rule wins; otherwise the default action. Returns (action, rule number)."""
    fields = [c for c in task["columns"] if c != "action"]
    for n, rule in enumerate(rules, 1):
        if all(rule[c] == "any" or rule[c] == flow[c] for c in fields):
            return rule["action"], n
    return task["default_action"], None


def _permitted_extra_allows_problems(task) -> list[str]:
    """Final-run CS-01: `permitted_extra_allows` must be a list of [source, destination, service] lists of known
    concrete (non-'any') values. A malformed entry previously made the extra-allow probe fail open."""
    if "permitted_extra_allows" not in task:
        return []
    entries = task["permitted_extra_allows"]
    columns = task.get("columns", {})
    if not isinstance(columns, dict) or set(columns) != {"action", "source", "destination", "service"}:
        return ["permitted_extra_allows requires exactly the columns action, source, destination and service"]
    if not isinstance(entries, list):
        return ["permitted_extra_allows must be a list of [source, destination, service] lists"]
    problems = []
    for entry in entries:
        if not (isinstance(entry, list) and len(entry) == 3 and all(
                isinstance(v, str) and v != "any" and v in (columns.get(c) or [])
                for v, c in zip(entry, ("source", "destination", "service")))):
            problems.append(f"permitted_extra_allows entry {entry!r} must name a known concrete "
                            "[source, destination, service]")
    return problems


def undetected_extra_allows(task, strict=False) -> list[tuple]:
    """Completion-plan gate (PBQ-c1 review): concrete (source, destination, service) flows that a learner could open
    with ONE extra allow rule placed first, on top of the reference solution, while still scoring full marks.

    Only for source/destination/service rule tables. Flows the reference already allows and flows declared in
    `permitted_extra_allows` (with `permitted_extra_allows_rationale`) are skipped. Pure; never raises unless
    `strict` is true (final-run CS-01: the new-PBQ gate uses strict=True so a probe failure fails closed)."""
    import copy
    import itertools
    if strict and _permitted_extra_allows_problems(task):
        raise ValueError("malformed permitted_extra_allows: " + "; ".join(_permitted_extra_allows_problems(task)))
    try:
        cols = task["columns"]
        if set(cols) != {"action", "source", "destination", "service"}:
            return []
        probe = copy.deepcopy(task)
        probe["max_rules"] = len(task["reference_solution"]) + 1
        ref = task["reference_solution"]
        full = _grade_rules(probe, ref, True)["score"]
        permitted = {tuple(x) for x in task.get("permitted_extra_allows", [])}
        out = []
        for s, d, v in itertools.product(*[[x for x in cols[c] if x != "any"] for c in ("source", "destination", "service")]):
            flow = {"source": s, "destination": d, "service": v}
            if s == d or (s, d, v) in permitted or evaluate_flow(task, ref, flow)[0] == "allow":
                continue
            if _grade_rules(probe, [{"action": "allow", **flow}] + ref, True)["score"] >= full:
                out.append((s, d, v))
        return out
    except (KeyError, TypeError, ValueError):
        if strict:
            raise
        return []


def extra_allow_probe_status(task) -> str:
    """Final-run F-D01: whether undetected_extra_allows() could actually probe this task. "probed" for a well-formed
    source/destination/service rule table; "not_applicable" for other column sets; "malformed" when the task data
    cannot be graded. The new-PBQ gate rejects rule tables that are not "probed" (fail closed), while
    undetected_extra_allows() itself keeps returning [] for them (backward compatible). Pure; never raises."""
    try:
        cols = task["columns"]
        if set(cols) != {"action", "source", "destination", "service"}:
            return "not_applicable"
        probe = dict(task, max_rules=len(task["reference_solution"]) + 1)
        _grade_rules(probe, task["reference_solution"], True)["score"]
        if _permitted_extra_allows_problems(task):  # final-run CS-01
            return "malformed"
        return "probed"
    except (KeyError, TypeError, ValueError, AttributeError):
        return "malformed"


def critical_pair_breaches(task, rules):
    """Probe every concrete service between each critical (source, destination) pair: a single extra rule such as
    'allow internet mgmt_lan any' must never earn credit, whichever services the hidden test flows sample. Flows the
    task explicitly requires (expected allow) are skipped."""
    services = [s for s in task["columns"].get("service", []) if s != "any"]
    required = {(f["source"], f["destination"], f["service"]) for f in task.get("test_flows", [])
                if f["expected"] == "allow"}
    out = []
    for src, dst in task.get("critical_pairs", []):
        opened = [s for s in services if (src, dst, s) not in required
                  and evaluate_flow(task, rules, {"source": src, "destination": dst, "service": s})[0] == "allow"]
        if opened:
            out.append(f"{src}->{dst} ({', '.join(opened)})")
    return out


# PS-04 (2026-11-08): least-privilege cap for rule-table partial credit. If a submission allows ANY hidden test flow
# whose expected result is deny (other than flows the task declares in `permitted_extra_allows`), the task can earn at
# most this fraction of its points. Rationale: credit = allow_pass_rate x deny_pass_rate dilutes one forbidden flow
# among 43-145 deny flows, so a pair-wide "allow X Y any" kept 88-95% -- above the 0.8 PBQ mastery fraction -- while a
# single missing required allow cost 11-25%. Opening a forbidden flow is a security failure; a missing allow is an
# availability error. With the cap, any over-permissive submission stays below the 0.8 mastery fraction. Critical
# flows/pairs still zero the task; missing required allows keep their existing partial credit; strict mode is
# unchanged (any wrong flow already scores 0); a reference solution never opens a deny flow, so it keeps full marks.
# Stored historical PBQ scores are not regraded.
RULE_TABLE_OVERPERMISSIVE_CAP = 0.5


def _overpermissive_flows(task, feedback) -> list[str]:
    """IDs of deny-expected test flows the submission allows, excluding declared permitted_extra_allows."""
    permitted = {tuple(x) for x in task.get("permitted_extra_allows", []) if isinstance(x, list)}
    return [row["item"] for flow, row in zip(task["test_flows"], feedback)
            if flow["expected"] == "deny" and row["result"] == "allow"
            and (flow.get("source"), flow.get("destination"), flow.get("service")) not in permitted]


def _grade_rules(task, rules, partial):
    problems = rule_table_problems(task, rules)
    if problems:
        return {"score": 0, "max": task["points"], "status": "incomplete" if not rules else "incorrect",
                "feedback": [{"problem": p} for p in problems]}
    right, feedback = {"allow": 0, "deny": 0}, []
    totals = {"allow": 0, "deny": 0}
    for flow in task["test_flows"]:
        action, rule_no = evaluate_flow(task, rules, flow)
        ok = action == flow["expected"]
        right[flow["expected"]] += ok
        totals[flow["expected"]] += 1
        feedback.append({"item": flow["id"], "flow": {k: flow[k] for k in task["columns"] if k != "action"},
                         "result": action, "matched_rule": rule_no, "expected": flow["expected"],
                         "correct": ok, "explanation": flow["explanation"]})
    # Product of the two pass rates: allow-everything and deny-everything both score 0.
    credit = (right["allow"] / totals["allow"]) * (right["deny"] / totals["deny"])
    exact = right == totals
    breached = [f["id"] for f, row in zip(task["test_flows"], feedback) if f.get("critical") and row["result"] == "allow"]
    breached += critical_pair_breaches(task, rules)
    if breached:  # a "must never" flow is open: the rule base fails, whatever else it gets right (Phase 2 audit)
        note = (f"Critical security failure: {', '.join(breached)} must never be allowed; the task scores 0. "
                + task.get("critical_rule", ""))
        feedback.insert(0, {"problem": note})
        return {"score": 0, "max": task["points"], "status": "incorrect", "feedback": feedback, "note": note}
    opened = _overpermissive_flows(task, feedback)
    note = None
    if opened and credit > RULE_TABLE_OVERPERMISSIVE_CAP:
        credit = RULE_TABLE_OVERPERMISSIVE_CAP
        note = (f"Least privilege: {len(opened)} flow(s) that must be denied are allowed ({', '.join(opened[:5])}"
                f"{', ...' if len(opened) > 5 else ''}); partial credit for this task is capped at "
                f"{int(RULE_TABLE_OVERPERMISSIVE_CAP * 100)}%.")
        feedback.insert(0, {"problem": note})
    return _finish(task, credit, 1, bool(rules), partial, feedback, note=note, exact=exact)


def _finish(task, right, total, complete, partial, feedback, note=None, exact=None):
    points = task["points"]
    exact = (right == total) if exact is None else exact
    if exact and complete:
        score = points
    elif partial:
        score = round(points * right / total, 4) if total else 0.0
    else:
        score = 0
    result = {"score": score, "max": points, "status": _status(score, points, complete), "feedback": feedback}
    if note:
        result["note"] = note
    return result


_GRADERS = {"match": _grade_match, "multi_select": _grade_multi, "order": _grade_order,
            "numeric": _grade_numeric, "rule_table": _grade_rules}


def grade(pbq: dict, responses: dict, partial_credit: bool = True) -> dict:
    """Grade a submission {task_id: response}. Missing tasks are graded as incomplete."""
    responses = responses if isinstance(responses, dict) else {}
    tasks = {}
    for task in pbq["tasks"]:
        tasks[task["task_id"]] = _GRADERS[task["kind"]](task, responses.get(task["task_id"]), partial_credit)
    score = round(sum(t["score"] for t in tasks.values()), 4)
    maximum = sum(t["max"] for t in tasks.values())
    statuses = {t["status"] for t in tasks.values()}
    return {"pbq_id": pbq["pbq_id"], "score": score, "max": maximum,
            "fraction": round(score / maximum, 4) if maximum else 0.0,
            "complete": "incomplete" not in statuses,
            "partial_credit": partial_credit, "tasks": tasks, "debrief": pbq["debrief"],
            "scoring_note": "Internal practice scoring; not an official CompTIA scoring equivalent. Match tasks give "
                            "credit per item (a guess can earn some points); multi-select and order tasks are "
                            "chance-corrected; a critical security failure in a rule table scores that task 0, and any "
                            "other forbidden flow left open caps that task at 50%."}


TASK_SUBITEM = "__task__"


def subitem_results(pbq: dict, result: dict) -> dict:
    """{task_id: {subitem_id: bool}} from a graded result (CX-1, 2026-11-08): which scored subitems were answered
    correctly, for subitem-level concept evidence (mastery policy v6). Subitem IDs, per task kind:
      match      each item ID (correct when the chosen choice is accepted)
      numeric    each field ID (correct when within tolerance)
      multi_select  each choice ID (correct when selected exactly if it should be); all False when the task is
                 incomplete (nothing chosen) or over-selected
      rule_table each test-flow ID (correct when the flow gets its expected action); all False when no rule was
                 entered or the task scored 0 for a critical or structural failure
      order      each step (item) ID (correct when placed at its reference position; all False when incomplete or
                 when a declared must_precede prerequisite is broken)
      every kind "__task__": the whole task fully correct
    Never raises on an odd result; unknown tasks are skipped."""
    out = {}
    kinds = {t.get("task_id"): t.get("kind") for t in pbq.get("tasks", []) if isinstance(t, dict)}
    for task_id, res in (result.get("tasks") or {}).items():
        if not isinstance(res, dict) or task_id not in kinds:
            continue
        kind, feedback = kinds[task_id], [f for f in res.get("feedback") or [] if isinstance(f, dict)]
        row = {TASK_SUBITEM: res.get("status") == "correct"}
        if kind in {"match", "numeric"}:
            for f in feedback:
                if isinstance(f.get("item"), str):
                    row[f["item"]] = f.get("correct") is True
        elif kind == "multi_select":
            void = res.get("status") == "incomplete" or str(res.get("note") or "").startswith("More than")
            for f in feedback:
                if isinstance(f.get("item"), str):
                    row[f["item"]] = not void and f.get("selected") == f.get("should_select")
        elif kind == "order":
            given = next((f.get("given") for f in feedback if "given" in f), None)
            solution = next((f.get("solution") for f in feedback if "solution" in f), None)
            complete = res.get("status") != "incomplete" and isinstance(given, list) and isinstance(solution, list)
            complete = complete and not any("prerequisites_broken" in f for f in feedback)  # FL-11a: no credit
            for i, step in enumerate(solution or []):
                if isinstance(step, str):
                    row[step] = complete and i < len(given) and given[i] == step
        elif kind == "rule_table":
            zeroed = res.get("status") == "incomplete" or (not res.get("score") and any("problem" in f for f in feedback))
            for f in feedback:
                if isinstance(f.get("item"), str):
                    row[f["item"]] = not zeroed and f.get("correct") is True
        out[task_id] = row
    return out


def omission_subitems(pbq: dict) -> dict:
    """{task_id: {subitem_id, ...}}: the scored subitems a learner gets "right" by LEAVING THEM ALONE (FA-02,
    2026-11-08): multi-select choices that should NOT be selected, and rule-table test flows whose expected action is
    deny. Not selecting a wrong option, or not opening a forbidden flow, is never by itself evidence of knowing
    anything (a blank answer or a single wrong pick leaves them all "correct"), so mastery policy v7 never credits
    them; when one is answered wrongly (the distractor selected, the flow allowed) it is still a miss. Never raises."""
    out = {}
    for task in pbq.get("tasks") or ():
        if not isinstance(task, dict) or not isinstance(task.get("task_id"), str):
            continue
        if task.get("kind") == "multi_select":
            solution = set(task.get("solution") or ())
            out[task["task_id"]] = {c.get("id") for c in task.get("choices") or () if isinstance(c, dict)
                                    and c.get("id") not in solution}
        elif task.get("kind") == "rule_table":
            out[task["task_id"]] = {f.get("id") for f in task.get("test_flows") or () if isinstance(f, dict)
                                    and f.get("expected") == "deny"}
    return out


# --------------------------------------------------------------------------- history

from security_plus_engine.history import data_dir as _data_dir  # noqa: E402
PBQ_HISTORY_PATH = _data_dir() / "pbq_history.json"


def create_pbq_attempt(pbq: dict, result: dict, confidence: str | None, mode: str = "practice",
                       timestamp: str | None = None, responses: dict | None = None) -> dict:
    """An attempt record kept separate from MCQ history so MCQ evidence is never diluted. Round 11 (C1): `responses`
    (the learner's input, when the caller has it) is stored so evidence.pbq_regrade_problem can regrade the record."""
    import copy
    from datetime import datetime, timezone
    if confidence not in {None, "sure", "unsure", "guess"}:
        raise ValueError("Confidence must be sure, unsure, guess, or unknown (None).")
    if mode not in {"practice", "mock_exam"}:
        raise ValueError("mode must be practice or mock_exam")
    return {"record_type": "pbq_attempt", "schema_version": 1, "pbq_id": pbq["pbq_id"],
            "objective_ids": pbq["objective_ids"], "concept_ids": pbq["concept_ids"],
            "acronym_ids": pbq.get("acronym_ids", []), "mode": mode, "confidence": confidence,
            "score": result["score"], "max": result["max"], "fraction": result["fraction"],
            "complete": result["complete"], "partial_credit": result["partial_credit"],
            "task_scores": {k: [v["score"], v["max"], v["status"]] for k, v in result["tasks"].items()},
            # CX-1: per-subitem correctness, the only PBQ data mastery policy v6 accepts as concept evidence
            "item_results": subitem_results(pbq, result),
            **({"responses": copy.deepcopy(responses)} if isinstance(responses, dict) else {}),
            "timestamp": timestamp or datetime.now(timezone.utc).isoformat()}


def is_blank_response(response) -> bool:
    """True when a PBQ response holds no actual input (every task empty). Blank submissions are never graded or saved:
    the first attempt on each PBQ is the evidence that counts, so an accidental blank would fix it at 0%."""
    if isinstance(response, dict):
        return all(is_blank_response(v) for v in response.values())
    if isinstance(response, list):
        return all(is_blank_response(v) for v in response)
    return response is None or (isinstance(response, str) and not response.strip())
