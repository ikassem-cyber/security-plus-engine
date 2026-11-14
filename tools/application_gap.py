"""Per-concept application gap (read-only): concepts with < 2 assessment items of measured demand application/advanced.

  PYTHONPATH=src python3 tools/application_gap.py 5.2 [OUT.json]   # briefing for a drafting batch (no bank writes)
Lists, per short concept: name, definition, how many more items are needed, and the existing same-concept stems
(assessments AND knowledge checks) so drafts can avoid duplicating them. The gate in tools/new_items.py re-checks.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def gap(objective):
    from security_plus_engine import adaptive_session, assessment_demand
    from security_plus_engine.main import QUESTIONS
    concepts = adaptive_session.blueprint_concepts()
    defs = {}
    for f in (ROOT / "src/security_plus_engine/data/curriculum").glob("objective_*.json"):
        for k in json.loads(f.read_text(encoding="utf-8"))["concepts"]:
            defs[k["concept_id"]] = k.get("definition", "")
    out = []
    for cid, c in sorted(concepts.items()):
        if c["objective_id"] != objective or c.get("legacy_reference"):  # retired IDs (e.g. 4.1-C01 → 4.5-C01) are not taught
            continue
        same = [q for q in QUESTIONS if q.concept_id == cid]
        applied = [q for q in same if q.purpose == "assessment"
                   and assessment_demand.classify(q)[0] in ("application", "advanced")]
        if len(applied) >= 2:
            continue
        out.append({"concept_id": cid, "name": c.get("name"), "definition": defs.get(cid, ""),
                    "needed": 2 - len(applied),
                    "existing_stems": [f"{q.question_id} [{q.purpose}]: {q.prompt}" for q in same]})
    return out


if __name__ == "__main__":
    rows = gap(sys.argv[1])
    text = json.dumps(rows, indent=1)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text, encoding="utf-8")
    print(f"{len(rows)} concepts, {sum(r['needed'] for r in rows)} items needed")
