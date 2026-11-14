"""Measured metrics for the completion handoff report (read-only). Prints JSON.

  PYTHONPATH=src python3 tools/completion_metrics.py
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def metrics():
    from security_plus_engine import adaptive_session, assessment_demand, pbq
    from security_plus_engine.main import QUESTIONS
    concepts = {c: v for c, v in adaptive_session.blueprint_concepts().items() if not v.get("legacy_reference")}
    a = [q for q in QUESTIONS if q.purpose == "assessment"]
    status = Counter((q.content_review or {}).get("status", "not_recorded") for q in a)
    demand = Counter(assessment_demand.classify(q)[0] for q in a)
    by_domain = Counter(q.domain for q in a)
    by_obj = Counter(q.objective_id for q in a)
    deep = Counter()
    for cid in concepts:
        levels = [assessment_demand.classify(q)[0] for q in a if q.concept_id == cid]
        deep[cid] = sum(l in ("application", "advanced") for l in levels)
    manifest = json.loads((ROOT / "docs/completion/installed-batches.json").read_text())
    pman = json.loads((ROOT / "docs/completion/installed-pbqs.json").read_text())
    pbqs = pbq.load_pbqs()
    return {
        "questions_total": len(QUESTIONS), "assessments": len(a),
        "knowledge_checks": sum(q.purpose != "assessment" for q in QUESTIONS),
        "assessment_review_status": dict(status), "assessment_demand": dict(demand),
        "assessments_by_domain": dict(sorted(by_domain.items())), "assessments_by_objective": dict(sorted(by_obj.items())),
        "difficulty": dict(Counter(q.difficulty for q in a)),
        "concepts_taught": len(concepts),
        "concepts_with_ge2_application_items": sum(v >= 2 for v in deep.values()),
        "concepts_below_2_application_items": sorted(c for c, v in deep.items() if v < 2),
        "completion_mcq_installed": sum(len(b["installed"]) for b in manifest["batches"]),
        "completion_mcq_left_out": sum(len(b["left_out"]) for b in manifest["batches"]),
        "completion_mcq_relabelled": sum(len(b.get("relabelled", [])) for b in manifest["batches"]),
        "pbqs": len(pbqs), "pbq_review_status": dict(Counter(p["content_review"]["status"] for p in pbqs)),
        "pbq_by_competency_completion": dict(Counter(v for b in pman["batches"] for v in b["competencies"].values())),
        "pbq_objectives": dict(sorted(Counter(o for p in pbqs for o in p["objective_ids"]).items())),
        "human_verified": status.get("human_verified", 0),
    }


if __name__ == "__main__":
    print(json.dumps(metrics(), indent=1))
