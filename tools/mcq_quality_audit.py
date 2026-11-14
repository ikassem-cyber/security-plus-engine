"""Bank-wide MCQ quality signals (read-only; never reads data/user/).

Usage:  python tools/mcq_quality_audit.py   -> docs/mcq-quality-audit.json and .md

These are screening statistics, not verdicts. A flagged item still needs human judgment, and an
unflagged item is not thereby proven sound. Nothing here rewrites questions.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src" / "security_plus_engine" / "data" / "questions"
JSON_PATH = ROOT / "docs" / "mcq-quality-audit.json"
MD_PATH = ROOT / "docs" / "mcq-quality-audit.md"
CUES = re.compile(r"\b(BEST|MOST|FIRST|NEXT|LEAST|PRIMARY|MAIN)\b")
RECALL = re.compile(r"^(what is|what does|which term|which of the following is|what term|.*\bstands? for\b|.*\bis called\b)", re.I)
ABSOLUTE = re.compile(r"\b(always|never|all|none|only|every|guarantees?|completely)\b", re.I)
STOP = set("a an the of to and or in on for with by is are be it its this that as at from which what who how why "
           "can will should must does do not no your their they them his her has have was were than then into".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def load():
    records = []
    for path in sorted(QDIR.glob("domain_*.json")):
        records.extend(json.loads(path.read_text(encoding="utf-8")))
    return records


def pool_stats(records):
    key_len = lambda r: len(r["options"][r["correct_answer"] - 1])
    n = len(records)
    longest = sum(key_len(r) >= max(map(len, r["options"])) for r in records)
    shortest = sum(key_len(r) <= min(map(len, r["options"])) for r in records)
    overlap_adv = []
    for r in records:
        stem = words(r["prompt"])
        scores = [len(words(o) & stem) for o in r["options"]]
        key = scores[r["correct_answer"] - 1]
        overlap_adv.append(key > max(s for i, s in enumerate(scores) if i != r["correct_answer"] - 1))
    abs_key = sum(bool(ABSOLUTE.search(r["options"][r["correct_answer"] - 1])) for r in records)
    abs_dis = sum(bool(ABSOLUTE.search(o)) for r in records for i, o in enumerate(r["options"]) if i != r["correct_answer"] - 1)
    return {
        "items": n,
        "answer_positions": dict(sorted(Counter(r["correct_answer"] for r in records).items())),
        "key_is_longest_pct": round(100 * longest / n, 1), "key_is_shortest_pct": round(100 * shortest / n, 1),
        "key_has_unique_max_stem_overlap_pct": round(100 * sum(overlap_adv) / n, 1),
        "absolute_words_in_key_pct": round(100 * abs_key / n, 1),
        "absolute_words_in_distractor_pct": round(100 * abs_dis / (3 * n), 1),
        "difficulty": dict(sorted(Counter(r["difficulty"] for r in records).items())),
        "types": dict(sorted(Counter(r["question_type"] for r in records).items())),
        "recall_style_stems": sum(bool(RECALL.search(r["prompt"].strip())) for r in records),
        "cue_items": sum(bool(CUES.search(r["prompt"])) for r in records),
        "cue_items_without_selection_explanation": sorted(
            r["question_id"] for r in records if CUES.search(r["prompt"]) and not r.get("selection_explanation")),
        "missing_option_explanations": sorted(r["question_id"] for r in records if len(r.get("option_explanations", [])) != 4),
    }


QUALIFIERS = re.compile(r"\b(always|never|all|none|only|every|guarantees?|completely|any|entirely|must|cannot|no|"
                        r"merely|just|mainly|usually|often|sometimes)\b", re.I)


def qualifier_key_rates(records):
    """For each qualifier word: how many options contain it, and what share of those are keys (base rate 25%)."""
    seen, keys = Counter(), Counter()
    for r in records:
        for i, option in enumerate(r["options"], 1):
            for word in {m.lower() for m in QUALIFIERS.findall(option)}:
                seen[word] += 1
                keys[word] += i == r["correct_answer"]
    return {w: {"options": seen[w], "key_rate_pct": round(100 * keys[w] / seen[w], 1)}
            for w in sorted(seen, key=lambda w: -seen[w])}


def near_duplicates(a, b, threshold, same_pool):
    pairs = []
    wa = [(r, words(r["prompt"] + " " + r["options"][r["correct_answer"] - 1])) for r in a]
    wb = wa if same_pool else [(r, words(r["prompt"] + " " + r["options"][r["correct_answer"] - 1])) for r in b]
    iterator = combinations(wa, 2) if same_pool else ((x, y) for x in wa for y in wb)
    for (r1, w1), (r2, w2) in iterator:
        if r1["concept_id"] != r2["concept_id"] or not w1 or not w2:
            continue
        j = len(w1 & w2) / len(w1 | w2)
        if j >= threshold:
            pairs.append({"a": r1["question_id"], "b": r2["question_id"], "concept_id": r1["concept_id"], "jaccard": round(j, 2)})
    return sorted(pairs, key=lambda p: -p["jaccard"])


def build():
    records = load()
    assessment = [r for r in records if r.get("purpose", "assessment") == "assessment"]
    checks = [r for r in records if r.get("purpose") == "knowledge_check"]
    per_concept = Counter(r["concept_id"] for r in assessment)
    return {
        "caveat": "Screening statistics only; they do not establish correctness, realism or genuine difficulty.",
        "assessment": pool_stats(assessment), "knowledge_check": pool_stats(checks),
        "near_duplicate_assessment_pairs": near_duplicates(assessment, assessment, 0.6, True),
        "near_duplicate_check_vs_assessment": near_duplicates(checks, assessment, 0.6, False),
        "assessment_items_per_concept": dict(sorted(Counter(per_concept.values()).items())),
        "hard_items": sorted(r["question_id"] for r in assessment if r["difficulty"] == "hard"),
        "qualifier_key_rates": qualifier_key_rates(assessment),
    }


def outputs():
    data = build()
    js = json.dumps(data, indent=1) + "\n"
    lines = ["# MCQ quality audit (screening statistics)", "",
             "Generated by `python tools/mcq_quality_audit.py`. " + data["caveat"], ""]
    for pool in ("assessment", "knowledge_check"):
        s = data[pool]
        lines += [f"## {pool} pool ({s['items']} items)", "",
                  f"- Answer positions: {s['answer_positions']}",
                  f"- Key is the longest option: {s['key_is_longest_pct']}% (25% would be chance for distinct lengths); "
                  f"shortest: {s['key_is_shortest_pct']}%",
                  f"- Key alone has the most words in common with the stem: {s['key_has_unique_max_stem_overlap_pct']}%",
                  f"- Absolute words (always/never/only/all...) in key: {s['absolute_words_in_key_pct']}%; "
                  f"in distractors: {s['absolute_words_in_distractor_pct']}%",
                  f"- Difficulty labels: {s['difficulty']}; types: {s['types']}",
                  f"- Recall-style stems (\"What is...\", \"Which term...\"): {s['recall_style_stems']}",
                  f"- BEST/MOST/FIRST/NEXT cue items: {s['cue_items']}; without a selection explanation: "
                  f"{len(s['cue_items_without_selection_explanation'])}",
                  f"- Items missing per-option explanations: {len(s['missing_option_explanations'])}"
                  + (f" ({', '.join(s['missing_option_explanations'][:20])}{' ...' if len(s['missing_option_explanations']) > 20 else ''})"
                     if s['missing_option_explanations'] else ""), ""]
    lines += ["## Near-duplicates (same concept, word-set Jaccard >= 0.6 on stem + key)", "",
              f"- Assessment vs assessment: {len(data['near_duplicate_assessment_pairs'])} pairs",
              f"- Knowledge check vs assessment: {len(data['near_duplicate_check_vs_assessment'])} pairs", ""]
    for p in data["near_duplicate_assessment_pairs"][:25]:
        lines.append(f"  - {p['a']} / {p['b']} ({p['concept_id']}, {p['jaccard']})")
    lines += ["", "## Qualifier words in assessment options (key rate; 25% = no cue)", ""]
    for w, v in data["qualifier_key_rates"].items():
        if v["options"] >= 10:
            lines.append(f"- {w}: {v['options']} options, {v['key_rate_pct']}% are keys")
    lines += ["", f"Assessment items per concept: {data['assessment_items_per_concept']}", "",
              f"Hard-labelled assessment items: {len(data['hard_items'])}. See docs/qa-audit-2026-11-07.md for the manual "
              "sample review of whether these require genuinely harder reasoning."]
    return js, "\n".join(lines) + "\n"


if __name__ == "__main__":
    js, md = outputs()
    JSON_PATH.write_text(js, encoding="utf-8")
    MD_PATH.write_text(md, encoding="utf-8")
    print(md)
