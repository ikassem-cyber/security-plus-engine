"""Quality gate and installer for NEW PBQ batches (completion plan, PBQ expansion).

  PYTHONPATH=src python3 tools/new_pbqs.py check   STAGED.json              # gate report; writes nothing
  PYTHONPATH=src python3 tools/new_pbqs.py install STAGED.json REVIEW.json  # after an independent review

STAGED.json: {"batch": "...", "target": "pbq_<tag>.json", "pbqs": [PBQ records], "subskills": {pbq_id: {task_id:
[concept_ids]}}}. Each PBQ also carries "competency" (one of COMPETENCIES) so the bank is distributed by skill.
Gate (every PBQ): new PBQ-#### id; validate_pbq() clean (mapping, explanations, least-privilege rule tables); the
reference submission scores full marks with and without partial credit; empty submissions score 0; selecting every
multi-select choice scores 0; reversed order scores 0 (order tasks with >= 3 steps); no single extra allow rule on
top of a rule-table reference keeps full marks (pbq.undetected_extra_allows); public_view() leaks no secret
key; at least 2 tasks and at least 6 points; every task mapped in subskills to concepts of the PBQ; scenario differs
from every existing PBQ title/scenario (word Jaccard < 0.5).
install: keeps only PBQs whose review verdict is approve / approve_with_minor_edits (exact {path, from, to} string
edits, path like "tasks[1].explanations.R3" or "scenario"), marks them independent_agent_reviewed, re-runs the gate,
writes a NEW data/pbqs/<target> (never overwrites), merges subskills, records docs/completion/installed-pbqs.json.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
DATA = ROOT / "src" / "security_plus_engine" / "data"
PBQ_DIR = DATA / "pbqs"
SUBSKILLS = DATA / "pbq_subskills.json"
MANIFEST = ROOT / "docs" / "completion" / "installed-pbqs.json"
COMPETENCIES = ("firewall_acl", "segmentation_architecture", "log_analysis", "incident_response",
                "vulnerability_management", "iam_authn_authz", "cloud_security", "crypto_pki", "secure_protocols",
                "malware_attack_analysis", "risk_grc", "bcdr_resilience", "data_protection", "secure_operations")


def concept_objectives():
    out = {}
    for p in (DATA / "curriculum").glob("objective_*.json"):
        m = json.loads(p.read_text(encoding="utf-8"))
        out.update({c["concept_id"]: m["objective_id"] for c in m["concepts"]})
    return out


def acronym_ids():
    return {e["entry_id"] for e in json.loads((DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))["entries"]}


def reference_response(item):
    response = {}
    for task in item["tasks"]:
        kind = task["kind"]
        if kind == "match":
            response[task["task_id"]] = {k: (v[0] if isinstance(v, list) else v) for k, v in task["solution"].items()}
        elif kind in {"multi_select", "order"}:
            response[task["task_id"]] = list(task["solution"])
        elif kind == "numeric":
            response[task["task_id"]] = {f["id"]: f["answer"] for f in task["fields"]}
        else:
            response[task["task_id"]] = copy.deepcopy(task["reference_solution"])
    return response


def _words(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if len(w) > 3}


def _jaccard(a, b):
    a, b = _words(a), _words(b)
    return len(a & b) / max(1, len(a | b))


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


def check(pbqs, subskills, existing=None):
    from security_plus_engine import pbq as engine
    existing = engine.load_pbqs(PBQ_DIR) if existing is None else existing
    concepts, acronyms = concept_objectives(), acronym_ids()
    ids = {p["pbq_id"] for p in existing}
    problems = {}
    for item in pbqs:
        pid = item.get("pbq_id")
        p = []
        if not (isinstance(pid, str) and re.fullmatch(r"PBQ-\d{4}", pid)) or pid in ids:
            p.append("pbq_id must be new and PBQ-####")
        ids.add(pid)
        if not item.get("acronym_ids"):  # tests/test_pbq.py requires every PBQ to map an official acronym
            p.append("acronym_ids must list at least one official acronym inventory ID")
        if item.get("competency") not in COMPETENCIES:
            p.append(f"competency must be one of {COMPETENCIES}")
        errors = engine.validate_pbq(item, concepts, acronyms)
        p += errors
        if not errors:
            if len(item["tasks"]) < 2 or sum(t["points"] for t in item["tasks"]) < 6:
                p.append("needs >= 2 tasks and >= 6 points (substantive, not a one-step item)")
            for partial in (True, False):
                r = engine.grade(item, reference_response(item), partial_credit=partial)
                if r["score"] != r["max"] or not r["complete"]:
                    p.append("reference submission does not score full marks")
            if engine.grade(item, {})["score"] != 0:
                p.append("empty submission scores above 0")
            for t in item["tasks"]:
                if t["kind"] == "multi_select":
                    every = [c["id"] for c in t["choices"]]
                    if engine.grade(item, {t["task_id"]: every})["tasks"][t["task_id"]]["score"] != 0:
                        p.append(f"{t['task_id']}: selecting everything scores above 0")
                if t["kind"] == "order" and len(t["solution"]) >= 3:
                    if engine.grade(item, {t["task_id"]: list(reversed(t["solution"]))})["tasks"][t["task_id"]]["score"] != 0:
                        p.append(f"{t['task_id']}: reversed order scores above 0")
            for t in item["tasks"]:
                if t["kind"] == "rule_table":
                    if t.get("permitted_extra_allows") and not t.get("permitted_extra_allows_rationale"):
                        p.append(f"{t['task_id']}: permitted_extra_allows needs a rationale")
                    status = engine.extra_allow_probe_status(t)  # final-run F-D01: fail closed
                    if status != "probed":
                        p.append(f"{t['task_id']}: rule table could not be probed for extra allow rules ({status}); "
                                 "use action/source/destination/service columns with a gradable reference_solution")
                    try:  # final-run CS-01: any probe exception fails the gate (never fail open)
                        extra = engine.undetected_extra_allows(t, strict=True)
                    except Exception as exc:  # noqa: BLE001 - deliberately broad: fail closed
                        p.append(f"{t['task_id']}: extra allow probe failed ({type(exc).__name__}: {exc})")
                        extra = []
                    if extra:
                        p.append(f"{t['task_id']}: {len(extra)} extra allow rules keep full marks, e.g. {extra[:5]} "
                                 "(add deny test_flows / critical_pairs, or declare permitted_extra_allows)")
            for a in item["tasks"]:  # PBQ-c8g review: another task's item list must not BE this task's answer key
                if a["kind"] != "multi_select":
                    continue
                sol, every = set(a["solution"]), {c["id"] for c in a["choices"]}
                for other in item["tasks"]:
                    if other is a:
                        continue
                    refs = set()
                    for it in other.get("items", []):
                        refs |= {it["id"]} | set(re.findall(r"\b[A-Z]{1,3}\d{1,3}\b", it.get("label", "")))
                    for ch in other.get("choices", []):  # final-run F-D04: row IDs named in another task's choices
                        refs |= set(re.findall(r"\b[A-Z]{1,3}\d{1,3}\b", ch.get("label", "")))
                    named = sorted(refs & every)
                    if named and len(named) < len(every):  # rev3 review: grade "select every row the other task names"
                        got = engine.grade(item, {a["task_id"]: named})["tasks"][a["task_id"]]["score"]
                        if got > 0.25 * a["points"] + 1e-9:
                            p.append(f"{other['task_id']} names rows that answer {a['task_id']} (selecting them scores "
                                     f"{got:.2f}/{a['points']}); list compliant rows too, with a 'no change' choice")
            leaked = set(_keys(engine.public_view(item))) & engine.SECRET_KEYS
            if leaked:
                p.append(f"public view leaks {sorted(leaked)}")
            mapped = subskills.get(pid, {})
            for t in item["tasks"]:
                cids = mapped.get(t["task_id"])
                if not cids or not set(cids) <= set(item["concept_ids"]):
                    p.append(f"{t['task_id']}: subskills must map to the PBQ's own concept_ids")
            for other in existing + [x for x in pbqs if x is not item]:
                if _jaccard(item["scenario"], other.get("scenario")) >= 0.5:
                    p.append(f"scenario too similar to {other.get('pbq_id')}")
        if p:
            problems[pid] = p
    return {"pbqs": len(pbqs), "problems": problems, "passed": not problems}


def _apply_edit(item, path, old, new):
    parts = re.findall(r"[^.\[\]]+|\[\d+\]", path)
    obj = item
    for part in parts[:-1]:
        obj = obj[int(part[1:-1])] if part.startswith("[") else obj[part]
    last = parts[-1]
    key = int(last[1:-1]) if last.startswith("[") else last
    if key == "acronym_ids" and isinstance(obj[key], list):  # list field: exact JSON replacement only (review c5b)
        if json.loads(old) != obj[key] or not all(isinstance(x, str) for x in json.loads(new)):
            raise ValueError("acronym_ids edit 'from' must equal the current list exactly")
        obj[key] = json.loads(new)
        return
    if not isinstance(obj[key], str) or obj[key].count(old) != 1:
        raise ValueError(f"edit 'from' text must occur exactly once at {path}")
    obj[key] = obj[key].replace(old, new)


def _safe_target(name):
    """Final-run CS-05: the staged target must be a plain pbq_<tag>.json file directly inside PBQ_DIR."""
    if not isinstance(name, str) or not re.fullmatch(r"pbq_[a-z0-9_]+\.json", name):
        raise ValueError(f"staged target {name!r} must match pbq_<lowercase tag>.json")
    target = PBQ_DIR / name
    if target.resolve().parent != PBQ_DIR.resolve():
        raise ValueError(f"staged target {name!r} must resolve inside {PBQ_DIR}")
    return target


def install(staged_path, review_path, baseline_path=None):
    """VER-09 (2026-11-12): bank file, subskills, ROOT versions in the content baseline and the manifest are written in
    ONE content_versions.commit (baseline first; every file restored on failure). A temporary install must name a
    temporary baseline_path."""
    staged = json.loads(Path(staged_path).read_text(encoding="utf-8"))
    review = {i["pbq_id"]: i for i in json.loads(Path(review_path).read_text(encoding="utf-8"))["items"]}
    target = _safe_target(staged.get("target"))
    if target.exists():
        raise FileExistsError(f"{target} exists; new PBQ batches always go to a new file")
    accepted, left_out = [], []
    for item in staged["pbqs"]:
        v = review.get(item["pbq_id"])
        if not v or v.get("verdict") not in {"approve", "approve_with_minor_edits"}:
            left_out.append((item["pbq_id"], (v or {}).get("verdict", "no verdict")))
            continue
        item = copy.deepcopy(item)
        for e in v.get("edits") or []:
            _apply_edit(item, e["path"], e["from"], e["to"])
        item["content_review"] = {"batch": staged["batch"], "status": "independent_agent_reviewed",
                                  "independently_verified": False}
        accepted.append(item)
    subskills = {p["pbq_id"]: staged["subskills"][p["pbq_id"]] for p in accepted}
    result = check(accepted, subskills)
    if not result["passed"]:
        raise ValueError(f"accepted PBQs fail the gate after review edits: {result}")
    sub = json.loads(SUBSKILLS.read_text(encoding="utf-8"))
    if set(subskills) & set(sub["tasks"]):
        raise ValueError("subskills already mapped for these PBQ IDs")
    from security_plus_engine import content_versions
    base = content_versions.baseline_for([target], baseline_path)
    content_versions.require_distinct(base, target, SUBSKILLS, MANIFEST)  # ADV4-03
    base_text = content_versions.add_roots(base, pbqs=accepted)
    sub["tasks"].update(subskills)
    log = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"batches": []}
    log["batches"].append({"batch": staged["batch"], "file": staged["target"],
                           "installed": [p["pbq_id"] for p in accepted], "left_out": left_out,
                           "competencies": {p["pbq_id"]: p["competency"] for p in accepted}, "review": str(review_path)})
    content_versions.commit(None, None, {base: base_text,
                                         target: json.dumps(accepted, indent=1),
                                         SUBSKILLS: json.dumps(sub, indent=2) + "\n",  # the file's existing format
                                         MANIFEST: json.dumps(log, indent=1)})
    return accepted, left_out


if __name__ == "__main__":
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == "check":
        s = json.loads(Path(path).read_text(encoding="utf-8"))
        print(json.dumps(check(s["pbqs"], s.get("subskills", {})), indent=1))
    elif cmd == "install":
        acc, out = install(path, sys.argv[3])
        print(f"installed {len(acc)}; left out {out}")
