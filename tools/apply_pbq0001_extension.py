"""Apply the reviewed PBQ-0001 T2 flow extension (completion plan; review docs/completion/reviews/review-pbq0001-fix.json).

  PYTHONPATH=src python3 tools/apply_pbq0001_extension.py            # applies once; refuses if already applied

Source proposal: docs/completion/staged/pbq0001-fix.json (109 deny flows F40-F148, 7 critical pairs, critical_rule,
permitted_extra_allows). Reviewer changes applied here: constraint 8 states the new critical pairs to the learner;
the rule-2 permitted generalisation ("mail_relay smtp from any") is dropped with its 4 smtp permitted extras, and
deny flows F149-F152 are added for those triples. Edits the live JSON directly because tools/pbq_source_*.py no
longer reproduce the live PBQ files (Phase 3 fixes were applied to the JSON). Historical attempts are not regraded.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
LIVE = ROOT / "src" / "security_plus_engine" / "data" / "pbqs" / "pbq_network_and_incident.json"
PROPOSAL = ROOT / "docs" / "completion" / "staged" / "pbq0001-fix.json"
CONSTRAINT_8 = ("No other connection is required: in particular, the internal mail and database servers never initiate "
                "connections to the user or management networks or to each other, and user_lan must never reach mgmt_lan.")
SMTP_EXTRA = [["web_server", "mail_relay", "smtp"], ["user_lan", "mail_relay", "smtp"],
              ["mgmt_lan", "mail_relay", "smtp"], ["db_server", "mail_relay", "smtp"]]


def extended(pbqs, proposal):
    from security_plus_engine import pbq as engine
    item = next(p for p in pbqs if p["pbq_id"] == "PBQ-0001")
    task = next(t for t in item["tasks"] if t["task_id"] == "T2")
    if any(f["id"] == "F40" for f in task["test_flows"]):
        raise ValueError("extension already applied")
    old_constraint = "No other connection is required. Apply least privilege: anything not required must be blocked."
    i = item["constraints"].index(old_constraint)
    item["constraints"][i] = CONSTRAINT_8 + " Apply least privilege: anything not required must be blocked."
    task["test_flows"] += proposal["add_test_flows"]
    for n, (s, d, v) in enumerate(SMTP_EXTRA, 149):
        task["test_flows"].append({"id": f"F{n}", "source": s, "destination": d, "service": v, "expected": "deny",
                                   "explanation": "Only inbound internet mail reaches the relay; outbound mail is sent by "
                                                  "a cloud service, so internal and screened-subnet hosts have no "
                                                  "reason to submit SMTP to mail_relay."})
    task["critical_pairs"] = task.get("critical_pairs", []) + proposal["add_critical_pairs"]
    task["critical_rule"] = proposal["critical_rule"]
    task["permitted_generalizations"] = [g for g in task["permitted_generalizations"] if g["rule"] != 2]
    task["permitted_generalizations_rationale"] = (
        "Allowing any source (including internal users) to reach the public web site over HTTPS exposes nothing "
        "beyond the public service itself, so that generalization is not graded as an error.")
    task["permitted_extra_allows"] = [x for x in proposal["permitted_extra_allows"] if x not in SMTP_EXTRA]
    task["permitted_extra_allows_rationale"] = (
        "Any internal or screened-subnet host reaching the public web site over HTTPS exposes nothing beyond that "
        "public service (consistent with the rule-1 permitted generalization).")
    problems = engine.validate_pbq(item)
    extra = engine.undetected_extra_allows(task)
    ref = engine.grade(item, {t["task_id"]: (t.get("reference_solution") if t["kind"] == "rule_table" else None)
                              for t in item["tasks"]})["tasks"]["T2"]
    if problems or extra or ref["score"] != task["points"]:
        raise ValueError(f"extension fails checks: {problems} {extra[:5]} {ref['score']}")
    return pbqs


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    from security_plus_engine.content_versions import DATA_ROOT, retired_tool_guard  # refactor V1 (MODES13-01)
    retired_tool_guard(Path(__file__).stem, [DATA_ROOT])
    pbqs = json.loads(LIVE.read_text(encoding="utf-8"))
    out = extended(pbqs, json.loads(PROPOSAL.read_text(encoding="utf-8")))
    LIVE.write_text(json.dumps(out, indent=1), encoding="utf-8")  # the file's existing format
    print("PBQ-0001 T2 extended")
