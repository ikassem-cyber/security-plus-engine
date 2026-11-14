"""Repair round 14 (A2, investigation #3 §6.3): record `key_preserved` on every content-revision row.

A revision row is an edge previous_fingerprint -> fingerprint_after of the item's version graph. An answer recorded on
the previous version may be graded with the CURRENT key only along edges that neither invalidate evidence nor move
the key. Whether an edge kept the key is decided here, once, from the revision's own batch document (its "before" and
"after" content):
  * both fingerprints are recomputed from the batch content and must equal the row's (otherwise the row is left
    without the field: unknown means "not preserved", fail closed);
  * key_preserved = the keyed option INDEX is unchanged (before.correct_answer == after.correct_answer).
Whether the key's MEANING changed is the reviewer's separate judgement, recorded as invalidates_prior_evidence; an
invalidating edge is never gradable whatever key_preserved says.

Content only (no learner data is read). Usage: PYTHONPATH=src python3 tools/revision_key_preserved.py [--check]
--check prints the computed values and changes nothing; without it the ledger is rewritten with the field added."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import evidence  # noqa: E402


def batch_entry(row):
    path = ROOT / row.get("batch", "")
    if not row.get("batch") or not path.exists():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    entries = [e for e in doc.get("revisions", []) if isinstance(e, dict) and e.get("question_id") == row["question_id"]
               and isinstance(e.get("before"), dict) and isinstance(e.get("after"), dict)]
    return entries[-1] if len(entries) == 1 else None


def computed(row):
    """({key_preserved, previous_key_index, key_index_after} or None, note). The two key indexes make each version's
    OWN key recoverable (OQ-1 owner decision 2026-11-11: an old-version record is checked against its own key)."""
    e = batch_entry(row)
    if e is None:
        return None, "no unique before/after entry in the batch document"
    if evidence.content_fingerprint(e["before"]) != row.get("previous_fingerprint") \
            or evidence.content_fingerprint(e["after"]) != row.get("fingerprint_after"):
        return None, "batch content does not reproduce the row's fingerprints"
    b, a = e["before"].get("correct_answer"), e["after"].get("correct_answer")
    return {"key_preserved": b == a, "previous_key_index": b, "key_index_after": a}, "computed from the batch document"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    data = json.loads(evidence.REVISIONS_PATH.read_text(encoding="utf-8"))
    changed = 0
    for row in data["revisions"]:
        if row.get("tool"):  # refactor V1: written by content_versions, which computed the keys from the content itself
            print(f"{row['question_id']}: kept (recorded by {row['tool']} via content_versions)")
            continue
        value, note = computed(row)
        print(f"{row['question_id']}: {value} ({note})")
        if value is None:
            for k in ("key_preserved", "previous_key_index", "key_index_after"):
                row.pop(k, None)
        elif any(row.get(k) != v for k, v in value.items()):
            row.update(value)
            changed += 1
    if not a.check:
        problems = evidence.validate_content_revisions(data)
        if problems:
            print("refusing to write an invalid ledger: " + "; ".join(problems[:5]))
            return 1
        evidence.REVISIONS_PATH.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {evidence.REVISIONS_PATH} ({changed} rows changed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
