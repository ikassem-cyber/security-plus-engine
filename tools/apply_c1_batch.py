"""Apply a C1 primary-source verification batch to the lesson modules (definitions only).

  PYTHONPATH=src python3 tools/apply_c1_batch.py docs/phase3/c1/verification-bN.json BATCH_TAG [corrections.json]

Rules: only definitions with verdict "verified" are upgraded (core claims supported by fetched quotes; the
verifier's notes may list unquoted elaborations, which reviewers should spot-check — R4 withheld three where the
core was not covered) to definition_basis "primary_source", citing EVERY fetched
quote (CIS pages are supplemental and never count as primary); "partially_verified", "unverifiable" and
"contradicted" stay official_term_only. Corrections (optional JSON {concept_id: [old_text, new_text]}) are exact
substring replacements. Writes docs/phase3/c1/applied-<tag>.json. AI review, not human/SME.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CURRICULUM = ROOT / "src" / "security_plus_engine" / "data" / "curriculum"
NONPRIMARY = ("cisecurity.org",)


def apply(verification_path, tag, corrections=None, withhold=None):
    """withhold: {concept_id: reason} for 'verified' items whose notes show an imprecision; they stay unverified."""
    withhold = withhold or {}
    v = json.loads(Path(verification_path).read_text(encoding="utf-8"))
    corrections = corrections or {}
    verified = {d["concept_id"]: d for d in v["definitions"] if d["verdict"] == "verified"}
    date = v["reviewed_at"][:10]
    changed = {"fixed": [], "upgraded": [], "withheld": {}}
    pending = {}
    for f in sorted(glob.glob(str(CURRICULUM / "objective_*.json"))):
        raw = Path(f).read_text(encoding="utf-8")
        m = json.loads(raw)
        indent = next((i for i in (1, 2, 4) if json.dumps(m, indent=i, ensure_ascii=False) == raw.rstrip("\n")
                      or json.dumps(m, indent=i) == raw.rstrip("\n")), 1)
        ascii_ = json.dumps(m, indent=indent) == raw.rstrip("\n")
        touched = False
        by_url = {}
        for s in m["sources"]:
            by_url.setdefault(s["url"], s)
        for k in m["concepts"]:
            cid = k["concept_id"]
            if cid in corrections:
                old, new = corrections[cid]
                if old not in k["definition"]:
                    raise ValueError(f"{cid}: correction text not found")
                k["definition"] = k["definition"].replace(old, new)
                changed["fixed"].append(cid)
                touched = True
            if cid not in verified or k.get("definition_basis") != "official_term_only":
                continue
            if cid in withhold:
                changed["withheld"][cid] = withhold[cid]
                continue
            srcs = [s for s in verified[cid]["sources"] if s.get("fetched") and s.get("quote")
                    and not any(n in s["url"] for n in NONPRIMARY)]
            if not srcs:
                changed["withheld"][cid] = "no fetched primary quote"
                continue
            ids = []
            for n, src in enumerate(srcs):
                note = f"{cid}: {src['quote']}"
                existing = by_url.get(src["url"])
                if existing:
                    if src["quote"] not in existing["used_for"]:
                        existing["used_for"] += f" | {note}"
                    ids.append(existing["id"])
                    continue
                sid = re.sub(r"[^a-z0-9]+", "-", f"c1{tag}-{cid}-{n}".lower())
                s = {"id": sid, "title": src["title"], "url": src["url"], "authority": "primary_technical_reference",
                     "used_for": f"{k['name']} ({note}) — checked by an independent AI research agent {date}; "
                                 f"{Path(verification_path).as_posix().split('docs/')[-1] and 'docs/' + Path(verification_path).as_posix().split('docs/')[-1]}",
                     "retrieved_on": date}
                m["sources"].append(s)
                by_url[src["url"]] = s
                ids.append(sid)
            k["source_refs"] = list(dict.fromkeys(k.get("source_refs", []) + ids))
            k["definition_basis"] = "primary_source"
            changed["upgraded"].append(cid)
            touched = True
        if touched:  # collected and written only after every module was processed without error (atomic batch)
            pending[f] = json.dumps(m, indent=indent, ensure_ascii=ascii_) + ("\n" if raw.endswith("\n") else "")
    known = {k["concept_id"] for f in glob.glob(str(CURRICULUM / "objective_*.json"))
             for k in json.loads(Path(f).read_text(encoding="utf-8"))["concepts"]}
    if set(withhold) - known:  # a misspelled withhold would silently let the concept be upgraded (R5)
        raise ValueError(f"withhold names unknown concepts: {sorted(set(withhold) - known)}; nothing was written")
    missing = set(corrections) - set(changed["fixed"])
    if missing:
        raise ValueError(f"corrections for unknown concepts: {sorted(missing)}; nothing was written")
    for f, text in pending.items():
        Path(f).write_text(text, encoding="utf-8")
    out = Path(verification_path).with_name(f"applied-{tag}.json")
    out.write_text(json.dumps({"date": date, "applied": changed,
                               "note": "Upgrades only for 'verified' definitions with fetched primary quotes (all kept); "
                                       "AI review, not human/SME."}, indent=1), encoding="utf-8")
    return changed


if __name__ == "__main__":
    corr = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    held = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else None
    result = apply(sys.argv[1], sys.argv[2], corr, held)
    print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in result.items()})
