"""Mechanical checks for drafted hard-question batches (read-only over the repository).

Usage: python tools/hard_batch_check.py DRAFT.json [DRAFT.json ...]

Blocking errors: concept/objective mismatch, malformed options or explanations, missing selection explanation,
missing hard_criteria, key not 1-4. Warnings (need a human/agent look, not automatic rejection): stem or option
length outside the rubric, qualifier words in distractors, key uniquely longest, near-duplicate of an existing or
another drafted item (same concept, word-set Jaccard >= 0.5 on stem+key), repeated stem openings (template reuse).
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "security_plus_engine" / "data"
QUALIFIERS = re.compile(r"\b(always|never|all|any|only|every|guarantees?|completely|entirely|mainly|just|usually)\b", re.I)
STOP = set("a an the of to and or in on for with by is are be it its this that as at from which what who how why "
           "can will should must does do not no your their they them has have was were than then into".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def concept_map():
    result = {}
    for path in (DATA / "curriculum").glob("objective_*.json"):
        module = json.loads(path.read_text(encoding="utf-8"))
        result.update({c["concept_id"]: module["objective_id"] for c in module["concepts"]})
    return result


def check(drafts):
    concepts = concept_map()
    bank = [q for p in (DATA / "questions").glob("domain_*.json") for q in json.loads(p.read_text(encoding="utf-8"))]
    bank_words = [(q["concept_id"], q["question_id"], words(q["prompt"] + " " + q["options"][q["correct_answer"] - 1]))
                  for q in bank]
    errors, warnings = [], []
    items = [(batch["batch"], q) for batch in drafts for q in batch["questions"]]
    openings = Counter(" ".join(q["prompt"].lower().split()[:6]) for _, q in items)
    seen = []
    for batch, q in items:
        where = q.get("draft_id", "?")
        if concepts.get(q.get("concept_id")) != q.get("objective_id"):
            errors.append(f"{where}: concept {q.get('concept_id')} not in objective {q.get('objective_id')}")
        options, reasons = q.get("options", []), q.get("option_explanations", [])
        key = q.get("correct_answer")
        if type(key) is not int or not 1 <= key <= 4 or len(options) != 4 or len(set(options)) != 4 or len(reasons) != 4:
            errors.append(f"{where}: malformed options/key/explanations")
            continue
        if not reasons[key - 1].startswith("Correct"):
            errors.append(f"{where}: keyed explanation must start with 'Correct'")
        for field in ("explanation", "selection_explanation", "prompt"):
            if not isinstance(q.get(field), str) or not q[field].strip():
                errors.append(f"{where}: {field} required")
        if len(q.get("hard_criteria", [])) < 2:
            errors.append(f"{where}: fewer than two hard criteria claimed")
        stem_words = len(q["prompt"].split())
        if not 40 <= stem_words <= 110:
            warnings.append(f"{where}: stem {stem_words} words")
        for i, option in enumerate(options):
            n = len(option.split())
            if not 4 <= n <= 24:
                warnings.append(f"{where}: option {i + 1} has {n} words")
            if i != key - 1 and QUALIFIERS.search(option):
                warnings.append(f"{where}: qualifier word in distractor {i + 1}")
        if QUALIFIERS.search(options[key - 1]):
            warnings.append(f"{where}: qualifier word in key")
        if len(options[key - 1]) > max(len(o) for i, o in enumerate(options) if i != key - 1):
            warnings.append(f"{where}: key uniquely longest")
        w = words(q["prompt"] + " " + options[key - 1])
        for cid, qid, other in bank_words + seen:
            if cid == q["concept_id"] and other and len(w & other) / len(w | other) >= 0.5:
                warnings.append(f"{where}: near-duplicate of {qid}")
        seen.append((q["concept_id"], where, w))
        if openings[" ".join(q["prompt"].lower().split()[:6])] > 2:
            warnings.append(f"{where}: stem opening reused across drafts")
    keys = Counter(q["correct_answer"] for _, q in items)
    return errors, warnings, keys, len(items)


if __name__ == "__main__":
    drafts = [json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:]]
    errors, warnings, keys, n = check(drafts)
    print(f"{n} drafts; key positions {dict(sorted(keys.items()))}; {len(errors)} errors; {len(warnings)} warnings")
    for e in errors:
        print("  ERROR", e)
    for w in warnings:
        print("  warn ", w)
    raise SystemExit(1 if errors else 0)
