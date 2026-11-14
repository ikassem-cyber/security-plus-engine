"""Auditable acceptance coverage matrix (final run, acceptance extension A1). Static content only; no learner data.

  PYTHONPATH=src python3 tools/acceptance_matrix.py      # writes docs/completion/acceptance-coverage.{json,md}

Per taught concept: taught (coverage_matrix lesson flag + knowledge checks), assessment MCQs by difficulty tier (reviewed
and total), PBQs, and whether adaptive sessions / spaced review can serve it (>= 1 independently reviewed,
non-provisional assessment item: the only items adaptive_session and mastery evidence use). Per official acronym:
the status from acronym_coverage. Per objective: roll-ups. Mastery reachability (AC-02): per concept, the core
dimensions the reviewed bank can demonstrate (mastery.reachability(); reason insufficient_reviewed_items otherwise), and
(policy v5) the intended levels per concept and whether each is reachable (summary key mastery_intended). Structural evidence only — it shows what content exists
and where it is wired, not that the content is correct (all review is AI-agent review; none is human-verified).
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "completion"
TIER = {"foundational": "easy", "easy": "easy", "medium": "medium", "hard": "hard"}


def build():
    from security_plus_engine import acronym_coverage, adaptive_session, coverage_matrix, mastery, pbq
    taught_flag = {c: bool(v.get("taught")) for c, v in coverage_matrix.build()["concepts"].items()}
    from security_plus_engine.main import QUESTIONS
    concepts = {c: v for c, v in adaptive_session.blueprint_concepts().items() if not v.get("legacy_reference")}
    reviewed = lambda q: (q.content_review or {}).get("status") in {"independent_agent_reviewed", "human_verified"}
    tiers, tiers_rev, kcs = defaultdict(Counter), defaultdict(Counter), Counter()
    levels_rev, level_basis = defaultdict(Counter), Counter()  # CX-6: shared cognitive-level accessor
    for q in QUESTIONS:
        if q.purpose == "assessment":
            tiers[q.concept_id][TIER.get(q.difficulty, q.difficulty)] += 1
            if reviewed(q):
                tiers_rev[q.concept_id][TIER.get(q.difficulty, q.difficulty)] += 1
                if not getattr(q, "retired", False):
                    level, basis = coverage_matrix.item_level(q)
                    levels_rev[q.concept_id][level] += 1
                    level_basis[basis] += 1
        else:
            kcs[q.concept_id] += 1
    reach = mastery.reachability(QUESTIONS)
    pbqs = defaultdict(list)
    for p in pbq.load_pbqs():
        for cid in p["concept_ids"]:
            pbqs[cid].append(p["pbq_id"])
    rows = []
    for cid, v in sorted(concepts.items()):
        rev = tiers_rev[cid]
        rows.append({
            "concept_id": cid, "objective_id": cid.split("-")[0], "name": v.get("name"),
            "taught": taught_flag.get(cid, False) and kcs[cid] > 0,
            "knowledge_checks": kcs[cid],
            "mcq_total": sum(tiers[cid].values()), "mcq_reviewed": sum(rev.values()),
            "reviewed_by_tier": {t: rev[t] for t in ("easy", "medium", "hard")},
            "reviewed_by_level": {lv: levels_rev[cid][lv] for lv in mastery.CORE},
            "pbqs": sorted(set(pbqs[cid])),
            "adaptive_review_eligible": sum(rev.values()) > 0,
            "all_three_tiers": all(rev[t] for t in ("easy", "medium", "hard")),
            "mastery_reachable_dimensions": list(reach.get(cid, {}).get("reachable_dimensions", [])),
            "mastery_unreachable_dimensions": [d for d in mastery.CORE
                                               if not reach.get(cid, {}).get(d, {}).get("reachable")],
            "mastery_reachable": bool(reach.get(cid, {}).get("reachable")),
            "mastery_unreachable_reason": None if reach.get(cid, {}).get("reachable")
            else mastery.UNREACHABLE_REASON,
            # mastery policy v5: intended levels (advanced only where reviewed advanced_applicable true)
            "mastery_intended_dimensions": list(reach.get(cid, {}).get("intended_dimensions", mastery.INTENDED_ALWAYS)),
            "mastery_intended_complete": bool(reach.get(cid, {}).get("complete")),
            "mastery_intended_missing": list(reach.get(cid, {}).get("incomplete_dimensions",
                                                                    mastery.INTENDED_ALWAYS)),
            "advanced_applicable": reach.get(cid, {}).get("advanced_applicable"),
        })
    acr = acronym_coverage.build_report()
    acronyms = [{"entry_id": e["entry_id"], "term": e["term"], "disposition": e["disposition"],
                 "status": e["status"], "concepts": e["concept_ids"], "applied_mcqs": len(e["applied_assessments"]),
                 "pbqs": e["pbqs"], "needs_verification": e["needs_verification"]} for e in acr["entries"]]
    by_obj = defaultdict(Counter)
    for r in rows:
        o = by_obj[r["objective_id"]]
        o["concepts"] += 1
        o["taught"] += r["taught"]
        o["eligible"] += r["adaptive_review_eligible"]
        o["with_pbq"] += bool(r["pbqs"])
        o["mastery_unreachable"] += not r["mastery_reachable"]
        for t in ("easy", "medium", "hard"):
            o[f"with_{t}"] += r["reviewed_by_tier"][t] > 0
    n = len(rows)
    summary = {
        "concepts": n, "taught": sum(r["taught"] for r in rows),
        "adaptive_review_eligible": sum(r["adaptive_review_eligible"] for r in rows),
        "with_reviewed_easy": sum(r["reviewed_by_tier"]["easy"] > 0 for r in rows),
        "with_reviewed_medium": sum(r["reviewed_by_tier"]["medium"] > 0 for r in rows),
        "with_reviewed_hard": sum(r["reviewed_by_tier"]["hard"] > 0 for r in rows),
        "all_three_tiers": sum(r["all_three_tiers"] for r in rows),
        "with_pbq": sum(bool(r["pbqs"]) for r in rows),
        "mastery_unreachable": sum(not r["mastery_reachable"] for r in rows),
        "mastery_unreachable_by_dimension": {d: sum(d in r["mastery_unreachable_dimensions"] for r in rows)
                                             for d in mastery.CORE},
        "mastery_intended": intended_summary(rows, reach),
        "reviewed_item_level_basis": dict(level_basis),
        "objectives": len(by_obj),
        "acronyms": len(acronyms), "acronym_status": dict(Counter(a["status"] for a in acronyms)),
        "acronyms_needing_verification": sum(a["needs_verification"] for a in acronyms),
    }
    return {"summary": summary, "objectives": {k: dict(v) for k, v in sorted(by_obj.items())},
            "concepts": rows, "acronyms": acronyms}


def intended_summary(rows, reach):
    """Policy v5 intended-level reachability over the matrix rows: per dimension, concepts intending it and how many
    can reach it (and with PBQ help); concepts whose every intended level is reachable; label-fallback item count."""
    from security_plus_engine import mastery
    by_dim = {}
    for d in mastery.CORE:
        intending = [r for r in rows if d in r["mastery_intended_dimensions"]]
        by_dim[d] = {"intended": len(intending),
                     "reachable": sum(bool(reach.get(r["concept_id"], {}).get(d, {}).get("reachable")) for r in intending),
                     "with_pbq_evidence": sum(reach.get(r["concept_id"], {}).get(d, {}).get("pbq_items", 0) > 0
                                              for r in intending)}
    flags = [r["advanced_applicable"] for r in rows]
    return {"complete_concepts": sum(r["mastery_intended_complete"] for r in rows), "concepts": len(rows),
            "by_dimension": by_dim,
            "advanced_applicable": {"true": flags.count(True), "false": flags.count(False),
                                    "not_reviewed": flags.count(None)},
            "label_fallback_items": sum(reach.get(r["concept_id"], {}).get(d, {}).get("fallback_items", 0)
                                        for r in rows for d in mastery.CORE)}


def markdown(m):
    s = m["summary"]
    lines = [
        "# Acceptance coverage matrix (generated)", "",
        "Generated by `PYTHONPATH=src python3 tools/acceptance_matrix.py` from repository content (no learner data). "
        "Counts use independently AI-reviewed assessment items only, because only those are served by adaptive "
        "sessions and count as mastery/review evidence. Structural evidence: it shows what exists and where it is wired, "
        "not that it is correct. No item is human/SME-verified.", "",
        f"- Taught concepts: {s['taught']}/{s['concepts']} (lesson definition + >= 1 knowledge check)",
        f"- Adaptive-review eligible (>= 1 reviewed assessment item): {s['adaptive_review_eligible']}/{s['concepts']}",
        f"- With reviewed easy / medium / hard items: {s['with_reviewed_easy']} / {s['with_reviewed_medium']} / "
        f"{s['with_reviewed_hard']} (all three tiers: {s['all_three_tiers']})",
        f"- With a PBQ: {s['with_pbq']}/{s['concepts']} (PBQs are not forced where MCQs assess a concept better)",
        f"- Mastery cannot be demonstrated on any core dimension (fewer than 2 reviewed items in each; reason "
        f"`insufficient_reviewed_items`): {s['mastery_unreachable']}/{s['concepts']}; per dimension: "
        + ", ".join(f"{d} {n}" for d, n in s["mastery_unreachable_by_dimension"].items()),
        f"- Intended mastery levels (policy v6; advanced intended only where reviewed `advanced_applicable` true): "
        f"{s['mastery_intended']['complete_concepts']}/{s['concepts']} concepts can reach every intended level; per "
        "dimension (reachable/intending): " + ", ".join(f"{d} {v['reachable']}/{v['intended']}"
                                                        for d, v in s["mastery_intended"]["by_dimension"].items())
        + f"; advanced_applicable {s['mastery_intended']['advanced_applicable']}; reviewed items still counted by the "
        f"label fallback (no reviewed evidence level): {s['mastery_intended']['label_fallback_items']}; cognitive-level "
        f"basis of reviewed items (shared accessor, CX-6): {s['reviewed_item_level_basis']}",
        f"- Official acronyms: {s['acronyms']} — status {s['acronym_status']}; needing sense verification "
        f"{s['acronyms_needing_verification']}",
        "- Hard items are not required for every concept: simple terminology is better assessed through related "
        "scenarios, so a missing hard tier is a candidate gap, not automatically a defect.", "",
        "## By objective", "",
        "| Objective | Concepts | Taught | Adaptive-eligible | Easy | Medium | Hard | With PBQ | Mastery unreachable |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k, o in m["objectives"].items():
        lines.append(f"| {k} | {o['concepts']} | {o['taught']} | {o['eligible']} | {o.get('with_easy', 0)} | "
                     f"{o.get('with_medium', 0)} | {o.get('with_hard', 0)} | {o.get('with_pbq', 0)} | {o.get('mastery_unreachable', 0)} |")
    lines += ["", "## Concepts missing a reviewed easy or medium item", ""]
    miss = [r for r in m["concepts"] if not (r["reviewed_by_tier"]["easy"] and r["reviewed_by_tier"]["medium"])]
    lines += [f"- {r['concept_id']} {r['name']}: {r['reviewed_by_tier']}" for r in miss] or ["- none"]
    lines += ["", "## Concepts whose mastery cannot be demonstrated with the current reviewed bank", ""]
    lines += [f"- {r['concept_id']} {r['name']}: {r['reviewed_by_tier']}" for r in m["concepts"]
              if not r["mastery_reachable"]] or ["- none"]
    lines += ["", "## Concepts that cannot reach every intended mastery level (policy v6)", ""]
    lines += [f"- {r['concept_id']} {r['name']}: missing {', '.join(r['mastery_intended_missing'])}"
              for r in m["concepts"] if not r["mastery_intended_complete"]] or ["- none"]
    lines += ["", "## Acronyms not at status 'meets'", ""]
    lines += [f"- {a['entry_id']} {a['term']}: {a['status']}" for a in m["acronyms"] if a["status"] != "meets"] or ["- none"]
    lines += ["", "Full per-concept and per-acronym rows: `docs/completion/acceptance-coverage.json`.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    m = build()
    (OUT / "acceptance-coverage.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    (OUT / "acceptance-coverage.md").write_text(markdown(m), encoding="utf-8")
    print(json.dumps(m["summary"]))
