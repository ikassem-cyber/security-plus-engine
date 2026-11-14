"""Generate the machine-readable content-status matrix for all 28 SY0-701 objectives.

Read-only over repository content: the blueprint, the official-item matrix, lesson modules and the
question bank. It never reads learner history (data/user/). Output:
  docs/content-status.json  (machine-readable; checked by tests/test_content_audit.py)
  docs/content-status.md    (human-readable summary)

Usage:  python tools/content_audit.py           # write both files
        python tools/content_audit.py --check   # exit 1 if the committed files are stale

Status meanings (per objective):
  complete_reviewed  complete-scope lesson module at independent AI review (L3) or higher, every official item
                     taught and assessed, every concept with a lesson section, >=1 knowledge check and >=2 assessment
                     questions, and every question for the objective carrying an independent review record
  complete_unreviewed  as above, but the module or some of its questions are only agent_draft or carry no review
                     record at all ("not_recorded" is not reviewed; Phase 3 B6)
  partial            a lesson module or questions exist, but not everything above holds
  missing            no lesson module and no questions
Automated status is structural evidence only. It does not prove factual accuracy, and "reviewed" means
independent AI-agent review, never human/SME verification.
"""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from security_plus_engine import coverage, curriculum  # noqa: E402

JSON_PATH = ROOT / "docs" / "content-status.json"
MD_PATH = ROOT / "docs" / "content-status.md"
WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}
REVIEWED = {"independent_agent_reviewed", "human_verified"}


def build():
    from security_plus_engine.main import QUESTIONS as questions
    blueprint = curriculum.load_blueprint()
    rows = coverage.item_status(coverage.load_matrix(), questions)
    index = {e["objective_id"]: e for e in curriculum.load_index()["modules"]}
    objectives = []
    for oid, info in blueprint.items():
        module = curriculum.load_module(oid) if oid in index else None
        items = [r for r in rows if r["objective_id"] == oid]
        qs = [q for q in questions if q.objective_id == oid]
        assessment = [q for q in qs if getattr(q, "purpose", "assessment") == "assessment"]
        checks = [q for q in qs if getattr(q, "purpose", "assessment") == "knowledge_check"]
        per_concept = Counter(q.concept_id for q in assessment)
        check_concepts = {q.concept_id for q in checks}
        taught = {c["concept_id"] for c in module["concepts"]} if module else set()
        concepts = [c for c in info["concepts"] if c not in info.get("retired", {})]  # retired legacy IDs are not taught
        review_states = Counter((getattr(q, "content_review", None) or {}).get("status", "not_recorded") for q in qs)
        explained = sum(bool(getattr(q, "option_explanations", None)) for q in qs)
        entry = {
            "objective_id": oid,
            "domain": oid.split(".")[0] + ".0",
            "title": info["title"],
            "official_items": len(items),
            "items_taught": sum(r["taught"] for r in items),
            "items_assessed": sum(r["assessed"] for r in items),
            "concepts": len(concepts),
            "concepts_with_lesson": len(taught & set(concepts)),
            "concepts_with_knowledge_check": len(check_concepts & set(concepts)),
            "concepts_with_2plus_assessment": sum(per_concept[c] >= 2 for c in concepts),
            "concepts_with_any_assessment": sum(per_concept[c] >= 1 for c in concepts),
            "assessment_questions": len(assessment),
            "knowledge_checks": len(checks),
            "questions_with_option_explanations": explained,
            "question_review": dict(sorted(review_states.items())),
            "lesson_module": None if module is None else {
                "scope": module["scope"]["status"], "module_status": module["module_status"],
                "independently_verified": module["independently_verified"]},
        }
        entry["status"] = _status(entry)
        objectives.append(entry)
    domains = []
    for d, weight in WEIGHTS.items():
        rows_d = [o for o in objectives if o["domain"] == d]
        domains.append({"domain": d, "exam_weight_percent": weight, "objectives": len(rows_d),
                        "status_counts": dict(sorted(Counter(o["status"] for o in rows_d).items())),
                        "official_items": sum(o["official_items"] for o in rows_d),
                        "items_taught": sum(o["items_taught"] for o in rows_d),
                        "items_assessed": sum(o["items_assessed"] for o in rows_d)})
    return {"schema_version": 1,
            "generated_by": "tools/content_audit.py (read-only; no learner history)",
            "status_definitions": "\n".join(line.strip() for line in __doc__.split("Status meanings (per objective):")[1].split("Automated status")[0].strip().splitlines()),
            "caveat": "Structural evidence only; not proof of factual accuracy. Reviewed means independent AI-agent review, not human/SME verification.",
            "totals": {"objectives": len(objectives),
                       "status_counts": dict(sorted(Counter(o["status"] for o in objectives).items())),
                       "official_items": sum(o["official_items"] for o in objectives),
                       "items_taught": sum(o["items_taught"] for o in objectives),
                       "items_assessed": sum(o["items_assessed"] for o in objectives),
                       "assessment_questions": sum(o["assessment_questions"] for o in objectives),
                       "knowledge_checks": sum(o["knowledge_checks"] for o in objectives)},
            "domains": domains, "objectives": objectives}


def _status(e):
    if e["lesson_module"] is None and e["assessment_questions"] + e["knowledge_checks"] == 0:
        return "missing"
    n = e["concepts"]
    structurally_complete = (
        e["lesson_module"] is not None and e["lesson_module"]["scope"] == "complete"
        and e["items_taught"] == e["official_items"] and e["items_assessed"] == e["official_items"]
        and e["concepts_with_lesson"] == n and e["concepts_with_knowledge_check"] == n
        and e["concepts_with_2plus_assessment"] == n)
    if not structurally_complete:
        return "partial"
    # "not_recorded" is NOT reviewed (Phase 2 audit): items without a content_review record keep an objective at
    # complete_unreviewed until a genuine review record exists.
    reviewed = e["lesson_module"]["module_status"] in REVIEWED and set(e["question_review"]) <= REVIEWED
    return "complete_reviewed" if reviewed else "complete_unreviewed"


def render_md(data):
    t = data["totals"]
    lines = ["# Content status matrix (generated)", "",
             "Generated by `tools/content_audit.py` from repository content only (no learner history). "
             "Do not edit by hand: run `python tools/content_audit.py`. Machine-readable copy: `docs/content-status.json`.", "",
             f"> {data['caveat']}", "",
             f"**Totals:** {t['objectives']} objectives; status {t['status_counts']}; official items taught "
             f"{t['items_taught']}/{t['official_items']}, assessed {t['items_assessed']}/{t['official_items']}; "
             f"{t['assessment_questions']} assessment questions, {t['knowledge_checks']} knowledge checks.", "",
             "Status definitions:", "", "```", data["status_definitions"], "```", "",
             "## By domain", "", "| Domain | Weight | Objectives | Status | Items taught | Items assessed |", "|---|---|---|---|---|---|"]
    for d in data["domains"]:
        lines.append(f"| {d['domain']} | {d['exam_weight_percent']}% | {d['objectives']} | {d['status_counts']} | "
                     f"{d['items_taught']}/{d['official_items']} | {d['items_assessed']}/{d['official_items']} |")
    lines += ["", "## By objective", "",
              "| Obj | Status | Lesson | Items taught/assessed | Concepts: lesson / check / 2+ assessment | Assessment | Checks | Question review |",
              "|---|---|---|---|---|---|---|---|"]
    for o in data["objectives"]:
        lm = o["lesson_module"]
        lesson = "-" if lm is None else f"{lm['scope']}, {lm['module_status']}"
        lines.append(f"| {o['objective_id']} | {o['status']} | {lesson} | {o['items_taught']}/{o['items_assessed']} of {o['official_items']} | "
                     f"{o['concepts_with_lesson']} / {o['concepts_with_knowledge_check']} / {o['concepts_with_2plus_assessment']} of {o['concepts']} | "
                     f"{o['assessment_questions']} | {o['knowledge_checks']} | {o['question_review']} |")
    return "\n".join(lines) + "\n"


def outputs():
    data = build()
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n", render_md(data)


def main(argv):
    js, md = outputs()
    if "--check" in argv:
        stale = [p for p, text in ((JSON_PATH, js), (MD_PATH, md)) if not p.is_file() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"stale: {p.relative_to(ROOT)}")
        return 1 if stale else 0
    JSON_PATH.write_text(js, encoding="utf-8")
    MD_PATH.write_text(md, encoding="utf-8")
    print(f"wrote {JSON_PATH.relative_to(ROOT)} and {MD_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
