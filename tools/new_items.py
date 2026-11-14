"""Quality gate and installer for NEW assessment MCQ batches (completion plan pipeline).

  PYTHONPATH=src python3 tools/new_items.py check   STAGED.json            # gate report, writes nothing
  PYTHONPATH=src python3 tools/new_items.py install STAGED.json REVIEW.json # after an independent review

STAGED.json: {"batch": "...", "target": "domain_N_scenario_<tag>.json", "items": [question records]}.
Gate (every item): new unique ID; valid objective/concept; domain matches objective; 4 distinct options with 4
non-empty option explanations; explanation; selection_explanation when the stem uses BEST/MOST/FIRST/NEXT/LEAST;
purpose assessment; measured demand application/advanced (assessment_demand) unless the batch allows otherwise or
the independent reviewer sets demand_override_ok for that item (recorded in the manifest);
no near-duplicate stem (word Jaccard >= 0.5) and no reversed copy (key mostly contained in another item's stem and
vice versa) against the whole bank, knowledge checks included, and within the batch.
Batch cues: key position not > 40% in one slot; key not longest in > 30% / shortest in > 35% of items.
install: applies the review (approve / approve_with_minor_edits; each {field, from, to} edit replaces a substring that
occurs exactly once in the field; anything else is
left out), sets content_review status independent_agent_reviewed for approved items, re-runs the gate, refuses to
overwrite an existing bank file, and records the batch in docs/completion/installed-batches.json.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
QDIR = ROOT / "src" / "security_plus_engine" / "data" / "questions"
MANIFEST = ROOT / "docs" / "completion" / "installed-batches.json"
CUE = re.compile(r"\b(BEST|MOST|FIRST|NEXT|LEAST)\b")
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4}
ORDINAL = re.compile(r"\bonly the (first|second|third|fourth) (option|choice|answer|finding|statement)\b"
                     r"|\bthe (?:correct|right) (?:answer|option) is the (first|second|third|fourth)\b", re.I)
STOP = set("a an the of to and or in on for with by is are be it its this that as at from which what who how why can "
           "will should must does do not no your their they them has have was were than then into".split())


def words(t):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def jaccard(a, b):
    a, b = words(a), words(b)
    return len(a & b) / max(1, len(a | b))


def contained(part, whole):
    p = words(part)
    return len(p & words(whole)) / max(1, len(p))


def _bank():
    from security_plus_engine.main import QUESTIONS
    return QUESTIONS


def check(items, allow_demand=("application", "advanced"), bank=None, demand_ok=()):
    """demand_ok: IDs whose classifier verdict an independent reviewer overrode (demand_override_ok) at install."""
    from security_plus_engine import adaptive_session, assessment_demand
    bank = bank if bank is not None else _bank()
    concepts = adaptive_session.blueprint_concepts()
    ids = {q.question_id for q in bank}
    problems = {}
    seen_ids = set()
    for q in items:
        p = []
        qid = q.get("question_id")
        if not (isinstance(qid, str) and re.fullmatch(r"Q\d{4,5}", qid)) or qid in ids or qid in seen_ids:
            p.append("question_id must be new, unique and Q####")
        seen_ids.add(qid)
        cid = q.get("concept_id")
        if cid not in concepts or concepts[cid]["objective_id"] != q.get("objective_id"):
            p.append("concept_id must exist and belong to objective_id")
        if q.get("domain") != f"{str(q.get('objective_id', '0')).split('.')[0]}.0":
            p.append("domain must match objective_id")
        opts, expl = q.get("options"), q.get("option_explanations")
        if not (isinstance(opts, list) and len(opts) == 4 and len(set(opts)) == 4 and all(isinstance(o, str) and o.strip() for o in opts)):
            p.append("need 4 distinct non-empty options")
        if not (isinstance(expl, list) and len(expl) == 4 and all(isinstance(e, str) and e.strip() for e in expl)):
            p.append("need 4 non-empty option explanations")
        if not (isinstance(q.get("correct_answer"), int) and 1 <= q["correct_answer"] <= 4):
            p.append("correct_answer must be 1-4")
        if not (isinstance(q.get("explanation"), str) and q["explanation"].strip()):
            p.append("explanation required")
        if CUE.search(q.get("prompt", "")) and not (q.get("selection_explanation") or "").strip():
            p.append("BEST/MOST/FIRST/NEXT stem needs selection_explanation")
        if q.get("purpose") != "assessment":
            p.append("purpose must be assessment")
        for field in ("selection_explanation", "explanation"):  # reviewers found "Only the first option" with key 3/4
            for m in ORDINAL.finditer(q.get(field) or ""):
                if ORDINALS[m.group(1).lower()] != q.get("correct_answer"):
                    p.append(f"{field} names the {m.group(1)} {m.group(2)} but the key is option {q.get('correct_answer')}")
        if not p:
            demand = assessment_demand.classify(q)[0]
            if allow_demand and demand not in allow_demand and qid not in demand_ok:
                p.append(f"measured demand is {demand}, not {'/'.join(allow_demand)}")
            key = q["options"][q["correct_answer"] - 1]
            for other in bank:
                if jaccard(q["prompt"], other.prompt) >= 0.5:
                    p.append(f"near-duplicate stem of {other.question_id}")
                    break
                okey = other.options[other.correct_answer - 1]
                if other.concept_id == cid and contained(key, other.prompt) >= 0.6 and contained(okey, q["prompt"]) >= 0.6:
                    p.append(f"reversed copy of {other.question_id}")
                    break
        if p:
            problems[qid] = p
    for a in range(len(items)):  # within-batch duplicates
        for b in range(a + 1, len(items)):
            if jaccard(items[a].get("prompt"), items[b].get("prompt")) >= 0.5:
                problems.setdefault(items[b].get("question_id"), []).append(f"near-duplicate of {items[a].get('question_id')} in batch")
    batch = []
    ok = [q for q in items if q.get("question_id") not in problems]
    if ok:
        pos = Counter(q["correct_answer"] for q in ok)
        if len(ok) >= 8 and max(pos.values()) / len(ok) > 0.4:
            batch.append(f"key position skew {dict(pos)}")
        key = lambda q: len(q["options"][q["correct_answer"] - 1])  # noqa: E731
        longest = sum(key(q) >= max(map(len, q["options"])) for q in ok) / len(ok)
        shortest = sum(key(q) <= min(map(len, q["options"])) for q in ok) / len(ok)
        if longest > 0.3:
            batch.append(f"key is the longest option in {longest:.0%} of items")
        if shortest > 0.35:
            batch.append(f"key is the shortest option in {shortest:.0%} of items")
    batch += qualifier_cues(ok, bank)
    return {"items": len(items), "item_problems": problems, "batch_problems": batch,
            "same_concept_key_warnings": key_warnings(ok, bank), "similar_items": similar_items(ok, bank),
            "passed": not problems and not batch}


def similar_items(items, bank, threshold=0.2):
    """Advisory, any concept: existing items whose stem+key vocabulary overlaps (word Jaccard >= 0.2). Calibrated on the
    3.2 review (2026-11-08): finds about half of the semantic near-copies reviewers flagged; duplicate detection still
    relies on the independent review, this only points the reviewer at candidates."""
    pre = [(o.question_id, words(o.prompt) | words(o.options[o.correct_answer - 1])) for o in bank if o.purpose == "assessment"]
    out = {}
    for q in items:
        w = words(q["prompt"]) | words(q["options"][q["correct_answer"] - 1])
        hits = sorted(((len(w & ow) / max(1, len(w | ow)), qid) for qid, ow in pre), reverse=True)
        hits = [qid for s, qid in hits[:3] if s >= threshold]
        if hits:
            out[q["question_id"]] = hits
    return out


def key_warnings(items, bank, threshold=0.45):
    """Advisory for the reviewer (not blocking): a new key that closely matches the key of an existing same-concept item
    usually means the same decision in a new setting (R-2.4 review: Q2848 vs Q2444 passed the stem check)."""
    out = {}
    for q in items:
        key = q["options"][q["correct_answer"] - 1]
        for other in bank:
            if other.concept_id == q["concept_id"] and jaccard(key, other.options[other.correct_answer - 1]) >= threshold:
                out.setdefault(q["question_id"], []).append(other.question_id)
    return out


def qualifier_cues(items, bank):
    """Bank-wide guard of tests/test_answer_cues.py applied to bank + batch: a qualifier word (all/every/any/...)
    used in >= 20 assessment options must have a key rate between 10% and 45%."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mcq_quality_audit", ROOT / "tools" / "mcq_quality_audit.py")
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    pool = [{"options": q.options, "correct_answer": q.correct_answer} for q in bank if q.purpose == "assessment"]
    pool += [{"options": q["options"], "correct_answer": q["correct_answer"]} for q in items]
    return [f"qualifier '{w}' would cue the key bank-wide ({v['key_rate_pct']}% of {v['options']} options)"
            for w, v in audit.qualifier_key_rates(pool).items() if v["options"] >= 20 and not 10 <= v["key_rate_pct"] <= 45]


def _edit(q, field, old, new):
    """Reviewer edit: `old` must occur exactly once in the field (prompt, explanation, options[i], ...)."""
    m = re.fullmatch(r"(\w+)(?:\[(\d)\])?", field.strip())
    if not m or m.group(1) in {"question_id", "concept_id", "objective_id", "domain", "purpose", "correct_answer"}:
        raise ValueError(f"unsupported edit field {field!r}")
    name, i = m.group(1), m.group(2)
    current = q[name] if i is None else q[name][int(i)]
    if not isinstance(current, str) or current.count(old) != 1:
        raise ValueError(f"edit 'from' must occur exactly once in {field}")
    if i is None:
        q[name] = current.replace(old, new)
    else:
        q[name][int(i)] = current.replace(old, new)


def _safe_target(name):
    """Final-run CS-05: the staged target must be a plain domain_<n>_<tag>.json file directly inside QDIR."""
    if not isinstance(name, str) or not re.fullmatch(r"domain_[a-z0-9]+_[a-z0-9_]+\.json", name):
        raise ValueError(f"staged target {name!r} must match domain_<n>_<lowercase tag>.json")
    target = QDIR / name
    if target.resolve().parent != QDIR.resolve():
        raise ValueError(f"staged target {name!r} must resolve inside {QDIR}")
    return target


def install(staged_path, review_path, baseline_path=None):
    """VER-09 (2026-11-12): the new bank file, a ROOT version per installed item in the content baseline and the
    manifest are written in ONE content_versions.commit (baseline first; every file restored on failure). A temporary
    install must name a temporary baseline_path; the live baseline is used only for live content."""
    staged = json.loads(Path(staged_path).read_text(encoding="utf-8"))
    review = {i["question_id"]: i for i in json.loads(Path(review_path).read_text(encoding="utf-8"))["items"]}
    target = _safe_target(staged.get("target"))
    if target.exists():
        raise FileExistsError(f"{target} exists; new batches always go to a new file")
    accepted, left_out, relabelled = [], [], []
    for q in staged["items"]:
        v = review.get(q["question_id"])
        if not v or v.get("verdict") not in {"approve", "approve_with_minor_edits"}:
            left_out.append((q["question_id"], (v or {}).get("verdict", "no verdict")))
            continue
        q = json.loads(json.dumps(q))
        for e in v.get("edits") or []:
            _edit(q, e["field"], e["from"], e["to"])
        rec = v.get("difficulty_recommendation")  # reviewer relabel {from, to, reason}; recorded in the manifest
        if isinstance(rec, dict) and rec.get("from") == q.get("difficulty") and rec.get("to") in {"easy", "medium", "hard"}:
            q["difficulty"] = rec["to"]
            relabelled.append((q["question_id"], rec["from"], rec["to"]))
        q["content_review"] = {"batch": staged["batch"], "status": "independent_agent_reviewed",
                               "independently_verified": False}
        accepted.append(q)
    overridden = {q["question_id"] for q in accepted if review[q["question_id"]].get("demand_override_ok") is True}
    result = check(accepted, staged.get("allow_demand", ("application", "advanced")), demand_ok=overridden)
    if not result["passed"]:
        raise ValueError(f"accepted items fail the gate after review edits: {result}")
    from security_plus_engine import content_versions
    base = content_versions.baseline_for([target], baseline_path)
    content_versions.require_distinct(base, target, MANIFEST)  # ADV4-03
    base_text = content_versions.add_roots(base, mcqs=accepted)
    log = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"batches": []}
    log["batches"].append({"batch": staged["batch"], "file": staged["target"], "installed": [q["question_id"] for q in accepted],
                           "left_out": left_out, "demand_overrides": sorted(overridden), "relabelled": relabelled, "review": str(review_path)})
    content_versions.commit(None, None, {base: base_text,
                                         target: json.dumps(accepted, indent=1, ensure_ascii=True),
                                         MANIFEST: json.dumps(log, indent=1)})
    return accepted, left_out


if __name__ == "__main__":
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == "check":
        staged = json.loads(Path(path).read_text(encoding="utf-8"))
        print(json.dumps(check(staged["items"], staged.get("allow_demand", ("application", "advanced"))), indent=1))
    elif cmd == "install":
        acc, out = install(path, sys.argv[3])
        print(f"installed {len(acc)}; left out {out}")
