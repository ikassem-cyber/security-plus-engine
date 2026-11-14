"""Write reviewed hard-question batches (tools/hard_batches/*.json) into the question bank.

Usage: python tools/hard_bank_source.py [--assign-ids]

--assign-ids gives every accepted item without a question_id the next free ID after the current bank (and any IDs
already assigned in batch files), in batch-name order then draft order, and saves the IDs back into the batch file
so they stay stable. Rejected items never receive IDs. Without --assign-ids, items lacking IDs are skipped.
Bank files: src/security_plus_engine/data/questions/domain_<d>_hard_<batch>.json (regenerated each run).
content_review.status is independent_agent_reviewed only when both reviews (A and B) are recorded.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
QDIR = ROOT / "src" / "security_plus_engine" / "data" / "questions"
BATCH_DIR = ROOT / "tools" / "hard_batches"
SRC = "Original Security+ SY0-701 practice question"
FIELDS = ("question_id", "domain", "objective_id", "concept_id", "difficulty", "question_type", "prompt", "options",
          "correct_answer", "explanation", "source", "option_explanations", "selection_explanation", "purpose",
          "content_review")


def main(argv):
    assign = "--assign-ids" in argv
    for old in QDIR.glob("domain_*_hard_*.json"):
        old.unlink()
    batches = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(BATCH_DIR.glob("*.json"))]
    used = {q["question_id"] for p in QDIR.glob("domain_*.json") for q in json.loads(p.read_text(encoding="utf-8"))}
    used |= {i["question_id"] for _, b in batches for i in b["items"] if i.get("question_id")}
    next_id = max(int(q[1:]) for q in used) + 1
    written = 0
    for path, batch in batches:
        by_domain = {}
        for item in batch["items"]:
            if item["status"] != "accepted":
                continue
            if not item.get("question_id"):
                if not assign:
                    continue
                item["question_id"] = f"Q{next_id:04d}"
                next_id += 1
            both = item.get("review_a") is not None and item.get("review_b") is not None
            record = {**item, "domain": item["objective_id"].split(".")[0] + ".0", "question_type": "scenario",
                      "source": SRC, "purpose": "assessment",
                      "content_review": {"batch": f"hard-bank-{batch['batch']}",
                                         "status": "independent_agent_reviewed" if both else "agent_draft",
                                         "independently_verified": False}}
            by_domain.setdefault(record["domain"][0], []).append({k: record[k] for k in FIELDS})
        for domain, records in by_domain.items():
            (QDIR / f"domain_{domain}_hard_{batch['batch']}.json").write_text(
                json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            written += len(records)
        if assign:
            path.write_text(json.dumps(batch, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", written, "questions")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    from security_plus_engine.content_versions import DATA_ROOT, retired_tool_guard  # refactor V1 (MODES13-01)
    retired_tool_guard(Path(__file__).stem, [DATA_ROOT])
    main(sys.argv[1:])
