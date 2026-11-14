"""Concept- and item-level coverage matrix by difficulty tier, MCQ and PBQ (static content only; no learner data).

Coverage levels per concept (a single mention is never "covered"), from each item's COGNITIVE LEVEL (CX-6,
2026-11-08: evidence.applied_claim_level, the accessor readiness also uses: the reviewed evidence level when
present, else the flagged label fallback capped by the text heuristic; basis counts are reported). The text heuristic (assessment_demand) is
still reported per concept as "demand", for information only:
  none     no assessment question
  thin     one assessment question
  basic    >= 2 assessment questions but fewer than 2 distinct application-demand items
  applied  >= 2 distinct application-or-advanced-level items
  deep     an advanced-level item plus >= 2 OTHER distinct application-or-advanced-level items
Difficulty labels are still reported per concept ("tiers") with measured "demand" counts and label mismatches.
An official item's level is the weakest level among its effective concepts. Hard coverage is reported as a
*candidate* gap only: not every concept warrants expert-level questions (simple terminology is better assessed
through related scenarios). PBQ coverage is reported only where a PBQ skill family applies.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import re

from security_plus_engine import assessment_demand, coverage, curriculum, evidence

DATA = Path(__file__).resolve().parent / "data"
LEVELS = ("none", "thin", "basic", "applied", "deep")
TIERS = ("foundational", "easy", "medium", "hard")
CUES = re.compile(r"\b(BEST|MOST|FIRST|NEXT|LEAST|PRIMARY|MAIN)\b")


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 3}


def distinct_scenarios(questions, threshold=0.5):
    """Greedy count of assessment scenarios that are not near-copies of an earlier one (stem word Jaccard)."""
    kept = []
    for q in questions:
        w = _words(q["prompt"])
        if all(len(w & k) / max(len(w | k), 1) < threshold for k in kept):
            kept.append(w)
    return len(kept)


def explanation_defects(q):
    problems = []
    if len(q.get("option_explanations", [])) != 4:
        problems.append("missing per-option explanations")
    if CUES.search(q["prompt"]) and not q.get("selection_explanation"):
        problems.append("BEST/MOST/FIRST without selection explanation")
    return problems


def explanation_advisories(q):
    """Style advisories (not defects): per-option explanations exist, but the summary line is terse."""
    return ["terse summary explanation"] if len(q.get("explanation", "").split()) < 5 else []


def item_level(q):
    """(level, basis) via evidence.applied_claim_level (reviewed level; label fallback capped by the text heuristic);
    ("unclassified", "unclassified") without a mapping."""
    try:
        return evidence.applied_claim_level(q)
    except (ValueError, KeyError):
        return "unclassified", "unclassified"


def concept_level(assessments):
    """Levels use the shared cognitive-level accessor (CX-6; reviewed evidence level, else label fallback), the same
    rule mastery and readiness use. applied needs >= 2 distinct application-or-advanced items; deep additionally
    needs an advanced-level item beyond them."""
    if not assessments:
        return "none"
    if len(assessments) == 1:
        return "thin"
    demand = {id(q): item_level(q)[0] for q in assessments}
    applied_items = [q for q in assessments if demand[id(q)] in {"application", "advanced"}]
    if distinct_scenarios(applied_items) < 2:
        return "basic"
    for hard in (q for q in assessments if demand[id(q)] == "advanced"):
        others = [q for q in applied_items if q is not hard]
        if distinct_scenarios(others) >= 2:
            return "deep"
    return "applied"


def label_demand(assessments):
    """Measured demand counts plus label mismatches (labelled scenario/medium-or-hard but measured recall)."""
    counts = assessment_demand.demand_counts(assessments)
    mismatched = sorted(q["question_id"] for q in assessments if q["question_type"] == "scenario"
                        and q["difficulty"] in {"medium", "hard"} and assessment_demand.classify(q)[0] == "recall")
    return counts, mismatched


def build(data_dir: Path = DATA) -> dict:
    questions = [q for p in sorted((data_dir / "questions").glob("domain_*.json"))
                 for q in json.loads(p.read_text(encoding="utf-8"))]
    pbqs = [p for f in sorted((data_dir / "pbqs").glob("*.json")) for p in json.loads(f.read_text(encoding="utf-8"))]
    blueprint = json.loads((data_dir / "sy0_701_objectives.json").read_text(encoding="utf-8"))
    reserved = set(blueprint.get("history_compatibility", {}).get("equivalent_concept_ids", {}))
    acronyms = json.loads((data_dir / "sy0_701_acronyms.json").read_text(encoding="utf-8"))["entries"]
    competency = {e["entry_id"]: e for e in json.loads(
        (data_dir / "sy0_701_acronym_competency.json").read_text(encoding="utf-8"))["entries"]}
    taught = {}
    for path in (data_dir / "curriculum").glob("objective_*.json"):
        module = json.loads(path.read_text(encoding="utf-8"))
        for c in module["concepts"]:
            taught[c["concept_id"]] = c.get("definition_basis")
    by_concept = defaultdict(list)
    checks = defaultdict(list)
    for q in questions:
        (checks if q.get("purpose") == "knowledge_check" else by_concept)[q["concept_id"]].append(q)
    pbq_by_concept = defaultdict(list)
    for p in pbqs:
        for cid in p["concept_ids"]:
            pbq_by_concept[cid].append(p["pbq_id"])
    acr_by_concept = defaultdict(list)
    for e in acronyms:
        for cid in e["concept_ids"]:
            acr_by_concept[cid].append(e["entry_id"])
    concepts = {}
    for d in blueprint["domains"]:
        for o in d["objectives"]:
            for c in o["concepts"]:
                cid = c["concept_id"]
                if cid in reserved:
                    continue  # reserved historical IDs folded into another concept by history_compatibility
                a = by_concept.get(cid, [])
                tiers = {t: sum(q["difficulty"] == t for q in a) for t in TIERS}
                pbq_family = sorted({competency[x]["pbq_skill_family"] for x in acr_by_concept.get(cid, [])
                                     if competency.get(x, {}).get("pbq_skill_family")})
                defects = sorted({f"{q['question_id']}: {p}" for q in a + checks.get(cid, [])
                                  for p in explanation_defects(q)})
                concepts[cid] = {
                    "concept_id": cid, "objective_id": o["id"], "name": c["name"],
                    "taught": cid in taught, "definition_basis": taught.get(cid),
                    "assessment_count": len(a), "tiers": tiers, "knowledge_checks": len(checks.get(cid, [])),
                    "scenario_count": sum(q["question_type"] == "scenario" for q in a),
                    "distinct_scenarios": distinct_scenarios([q for q in a if q["question_type"] == "scenario"]),
                    "pbqs": sorted(pbq_by_concept.get(cid, [])), "pbq_skill_families": pbq_family,
                    "acronym_ids": sorted(acr_by_concept.get(cid, [])),
                    "level": concept_level(a),
                    "level_basis": {b: sum(item_level(q)[1] == b for q in a)
                                    for b in ("evidence_level", "label_fallback", "label_fallback_capped", "unclassified")},
                    "demand": label_demand(a)[0], "label_mismatches": label_demand(a)[1],
                    "unreviewed_questions": sum(q.get("content_review", {}).get("status", "agent_draft") == "agent_draft" for q in a),
                    "explanation_defects": defects,
                    "terse_summary_explanations": sum(bool(explanation_advisories(q)) for q in a + checks.get(cid, [])),
                }
    matrix = coverage.load_matrix()
    effective = coverage.effective_concepts(matrix["items"])
    items = []
    for item in matrix["items"]:
        ids = sorted(cid for cid in effective[item["item_id"]] if cid in concepts)
        level = min((concepts[c]["level"] for c in ids), key=LEVELS.index) if ids else "none"
        tiers = {t: sum(concepts[c]["tiers"][t] for c in ids) for t in TIERS}
        items.append({"item_id": item["item_id"], "objective_id": item["objective_id"], "text": item["text"],
                      "kind": item.get("kind"), "concept_ids": ids, "level": level, "tiers": tiers,
                      "pbqs": sorted({p for c in ids for p in concepts[c]["pbqs"]})})
    return {"concepts": concepts, "items": items, "summary": summarize(concepts, items)}


def summarize(concepts, items):
    rows = list(concepts.values())
    count = lambda pred: sum(1 for r in rows if pred(r))
    return {
        "concepts": len(rows),
        "concept_levels": {lvl: count(lambda r, lvl=lvl: r["level"] == lvl) for lvl in LEVELS},
        "item_levels": {lvl: sum(i["level"] == lvl for i in items) for lvl in LEVELS},
        "items": len(items),
        "concepts_without_easy_or_foundational": count(lambda r: r["tiers"]["easy"] + r["tiers"]["foundational"] == 0),
        "concepts_without_medium": count(lambda r: r["tiers"]["medium"] == 0),
        "concepts_without_hard_candidates": count(lambda r: r["tiers"]["hard"] == 0),
        "concepts_with_single_scenario": count(lambda r: r["distinct_scenarios"] <= 1),
        "concepts_without_knowledge_check": count(lambda r: r["knowledge_checks"] == 0),
        "pbq_family_concepts_without_pbq": count(lambda r: r["pbq_skill_families"] and not r["pbqs"]),
        "concepts_with_pbq": count(lambda r: r["pbqs"]),
        "concepts_with_explanation_defects": count(lambda r: r["explanation_defects"]),
        "questions_with_terse_summary_explanation": sum(r["terse_summary_explanations"] for r in rows),
        "concepts_untaught": count(lambda r: not r["taught"]),
        "concepts_unverified_definition": count(lambda r: r["definition_basis"] == "official_term_only"),
        "assessment_demand": {lvl: sum(r["demand"][lvl] for r in rows) for lvl in assessment_demand.LEVELS},
        "label_mismatches_scenario_recall": sum(len(r["label_mismatches"]) for r in rows),
        "concepts_without_application_demand": count(lambda r: r["demand"]["application"] + r["demand"]["advanced"] == 0),
        "concepts_without_advanced_demand": count(lambda r: r["demand"]["advanced"] == 0),
        # CX-6: how many assessment items were levelled by a reviewed evidence level vs the label fallback
        "cognitive_level_basis": {b: sum(r["level_basis"][b] for r in rows)
                                  for b in ("evidence_level", "label_fallback", "label_fallback_capped", "unclassified")},
        "separation_note": "Structural coverage only: what content exists and what it measurably asks. It is not learner "
                           "mastery (see the mastery/progress reports) and not content verification (all review is "
                           "AI-agent review; no item is human/SME-verified).",
    }
