"""Candidate scenario-family detector (read-only over the question bank).

CYC7-06: mastery needs >= 2 distinct reviewed items per concept dimension, but distinctness is by question_id, so
near-duplicate or same-scenario items count twice. This tool finds CANDIDATE pairs for a human/AI judge; it does not
decide families and writes nothing under src/.

For every pair of assessment items that share a concept_id it scores:
  stem_jaccard   token Jaccard of the normalised stem (stopwords removed)
  stem_ratio     difflib SequenceMatcher ratio of the normalised stem
  option_jaccard token Jaccard of the normalised options (all options pooled)
  entity_jaccard Jaccard of scenario entities: capitalised names, numbers/durations, organisation nouns
  score          0.35*stem_jaccard + 0.25*stem_ratio + 0.15*option_jaccard + 0.25*entity_jaccard
and emits the pair when score >= --threshold (default 0.22, deliberately low to favour recall) OR when
entity_jaccard >= --entity-threshold (default 0.50) with at least two shared entities.
It also reports exact duplicates bank-wide (identical normalised stem, any concept) and cross-concept near-duplicate
stems (stem token Jaccard >= 0.6 with >= 70% of the shorter stem's tokens shared).

Usage (from any cwd):  PYTHONPATH=src python3 tools/scenario_families.py [--threshold 0.22] [--out PATH]
"""
from __future__ import annotations

import argparse
import difflib
import itertools
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO / "docs" / "completion" / "independence" / "candidates.json"

STOP = set("""a an the of to and or in on for with by is are was were be been being as at from that this these those
which what who whom whose when where why how it its their they them there than then so such into onto over under
not no can could should would will shall may might must do does did has have had most best first next least
following option options question scenario company organization organisation team user users""".split())

ORG_NOUNS = set("""retailer hospital clinic bank university college school manufacturer distributor startup insurer
utility agency government ministry city county firm vendor contractor supplier provider msp lab laboratory pharmacy
airline logistics retail ecommerce e-commerce law accounting nonprofit charity factory plant warehouse store shop
casino hotel restaurant broker exchange credit union telecom isp""".split())

WORD = re.compile(r"[a-z0-9][a-z0-9\-\.']*")
NUM = re.compile(r"\b\d+(?:[\.,]\d+)?(?:\s*-?\s*(?:hours?|hrs?|minutes?|days?|weeks?|months?|years?|%|percent|gb|tb|mb))?",
                 re.I)
NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "twelve": 12, "thirty": 30, "ninety": 90}
NUMWORD = re.compile(r"\b(" + "|".join(NUMWORDS) + r")[\s-]+(hours?|minutes?|days?|weeks?|months?|years?)\b", re.I)
CAP = re.compile(r"(?<![\.\?!]\s)(?<!^)\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b")


CROSS_CONCEPT_JACCARD = 0.6


def norm(text: str) -> str:
    return " ".join(WORD.findall((text or "").lower().replace("’", "'")))


def tokens(text: str) -> set:
    return {t.strip(".'") for t in WORD.findall((text or "").lower()) if t.strip(".'") not in STOP and len(t) > 1}


def entities(text: str) -> set:
    text = text or ""
    ents = set()
    for m in CAP.finditer(text):
        name = m.group(1)
        if name.lower() not in STOP:
            ents.add("name:" + name.lower())
    for m in NUM.finditer(text):
        ents.add("num:" + re.sub(r"s$", "", re.sub(r"\s+|-", "", m.group(0).lower())))
    for m in NUMWORD.finditer(text):
        ents.add("num:" + str(NUMWORDS[m.group(1).lower()]) + re.sub(r"s$", "", m.group(2).lower()))
    for t in tokens(text):
        if t in ORG_NOUNS:
            ents.add("org:" + t)
    return ents


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 0.0


def assessment_items():
    os.chdir(REPO)  # the bank loader resolves data paths relative to the repo
    sys.path.insert(0, str(REPO / "src"))
    from security_plus_engine import main as engine
    out = []
    for q in engine.QUESTIONS:
        if getattr(q, "purpose", "assessment") == "knowledge_check":
            continue
        out.append(q)
    return out


def features(q) -> dict:
    stem = q.prompt or ""
    opts = list(q.options or [])
    return {"id": q.question_id, "concept_id": q.concept_id, "objective_id": q.objective_id,
            "retired": bool(getattr(q, "retired", False)),
            "status": (getattr(q, "content_review", None) or {}).get("status"),
            "norm_stem": norm(stem), "stem_tokens": tokens(stem),
            "option_tokens": set().union(*[tokens(o) for o in opts]) if opts else set(),
            "entities": entities(stem)}


def score_pair(a: dict, b: dict) -> dict:
    sj = jaccard(a["stem_tokens"], b["stem_tokens"])
    sr = difflib.SequenceMatcher(None, a["norm_stem"], b["norm_stem"], autojunk=False).ratio()
    oj = jaccard(a["option_tokens"], b["option_tokens"])
    ej = jaccard(a["entities"], b["entities"])
    shared = sorted(a["entities"] & b["entities"])
    return {"stem_jaccard": round(sj, 3), "stem_ratio": round(sr, 3), "option_jaccard": round(oj, 3),
            "entity_jaccard": round(ej, 3), "shared_entities": shared,
            "score": round(0.35 * sj + 0.25 * sr + 0.15 * oj + 0.25 * ej, 3)}


def run(threshold: float, entity_threshold: float) -> dict:
    items = [features(q) for q in assessment_items()]
    by_concept = defaultdict(list)
    for f in items:
        by_concept[f["concept_id"]].append(f)
    candidates, pairs_scored = [], 0
    for cid, group in sorted(by_concept.items()):
        group.sort(key=lambda f: f["id"])
        for a, b in itertools.combinations(group, 2):
            pairs_scored += 1
            s = score_pair(a, b)
            if s["score"] >= threshold or (s["entity_jaccard"] >= entity_threshold and len(s["shared_entities"]) >= 2):
                candidates.append({"pair": [a["id"], b["id"]], "concept_id": cid, **s,
                                   "retired": [a["retired"], b["retired"]]})
    candidates.sort(key=lambda c: (-c["score"], c["pair"]))
    stems = defaultdict(list)
    for f in items:
        stems[f["norm_stem"]].append(f["id"])
    exact = [{"items": sorted(ids), "concept_ids": sorted({next(f["concept_id"] for f in items if f["id"] == i)
                                                            for i in ids})}
             for s, ids in stems.items() if len(ids) > 1]
    cross = []  # bank-wide near-duplicate stems on DIFFERENT concepts (cheap token test, no difflib)
    for a, b in itertools.combinations(items, 2):
        if a["concept_id"] == b["concept_id"] or not a["stem_tokens"] or not b["stem_tokens"]:
            continue
        inter = len(a["stem_tokens"] & b["stem_tokens"])
        if inter < 0.7 * min(len(a["stem_tokens"]), len(b["stem_tokens"])):
            continue
        j = inter / len(a["stem_tokens"] | b["stem_tokens"])
        if j >= CROSS_CONCEPT_JACCARD:
            cross.append({"pair": [a["id"], b["id"]], "concept_ids": [a["concept_id"], b["concept_id"]],
                          "stem_jaccard": round(j, 3)})
    cross.sort(key=lambda c: (-c["stem_jaccard"], c["pair"]))
    return {"tool": "tools/scenario_families.py", "note": "Candidate pairs only; verdicts are in the families drafts.",
            "threshold": threshold, "entity_threshold": entity_threshold,
            "weights": {"stem_jaccard": 0.35, "stem_ratio": 0.25, "option_jaccard": 0.15, "entity_jaccard": 0.25},
            "assessment_items": len(items), "retired_items": sum(f["retired"] for f in items),
            "same_concept_pairs_scored": pairs_scored, "candidate_pairs": len(candidates),
            "exact_duplicate_stems": sorted(exact, key=lambda e: e["items"]),
            "cross_concept_jaccard_threshold": CROSS_CONCEPT_JACCARD, "cross_concept_near_duplicates": cross,
            "candidates": candidates}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--threshold", type=float, default=0.22)
    ap.add_argument("--entity-threshold", type=float, default=0.50)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    result = run(args.threshold, args.entity_threshold)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    print(f"{result['same_concept_pairs_scored']} same-concept pairs scored; {result['candidate_pairs']} candidates "
          f"(threshold {args.threshold}); {len(result['exact_duplicate_stems'])} exact-duplicate stem groups; "
          f"{len(result['cross_concept_near_duplicates'])} cross-concept near-duplicates -> {args.out}")


if __name__ == "__main__":
    main()
