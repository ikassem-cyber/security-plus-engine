"""Stale-source check (roadmap M9): list lesson sources that cite a document recorded as superseded.

  PYTHONPATH=src python3 tools/source_staleness.py
Read-only. The supersession list (data/superseded_sources.json) contains only evidence-backed rows. A citation of a
superseded document is not automatically wrong (the content may be stable or the module may disclose it), so this
is a review queue, not a verdict.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "security_plus_engine" / "data"


def stale_citations():
    entries = json.loads((DATA / "superseded_sources.json").read_text(encoding="utf-8"))["entries"]
    hits = []
    for path in sorted((DATA / "curriculum").glob("objective_*.json")):
        module = json.loads(path.read_text(encoding="utf-8"))
        caveats = " ".join(module.get("caveats", [])).lower()
        for s in module["sources"]:
            hay = (s["url"] + " " + s["title"] + " " + s["id"]).lower().replace(" ", "").replace(".", "")
            for e in entries:
                if e["match"].replace(".", "") in hay:
                    number = re.findall(r"\d[\d-]*", e["superseded_by"].split(" (")[0])  # e.g. "9989", "26-04"
                    disclosed = bool(number) and number[0] in caveats
                    hits.append({"objective": module["objective_id"], "source_id": s["id"], "cites": e["match"],
                                 "superseded_by": e["superseded_by"], "disclosed_in_caveats": disclosed})
    return hits


if __name__ == "__main__":
    rows = stale_citations()
    for r in rows:
        print(f"{r['objective']} {r['source_id']}: cites {r['cites']} -> {r['superseded_by']}"
              f" ({'disclosed' if r['disclosed_in_caveats'] else 'NOT disclosed'})")
    print(f"{len(rows)} citation(s) of superseded documents; "
          f"{sum(not r['disclosed_in_caveats'] for r in rows)} not disclosed in module caveats")
