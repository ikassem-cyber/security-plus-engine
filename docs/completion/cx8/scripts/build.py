import collections, hashlib, json, os, re, sys, unicodedata
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
from sources import SRC
import importlib
REPO = sys.argv[1]; OUT = sys.argv[2]
DOM = sys.argv[3] if len(sys.argv) > 3 else '1'
R = importlib.import_module(sys.argv[4] if len(sys.argv) > 4 else 'records_d1').R
F = os.path.join(S, "fetched")

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-").replace("‐", "-").replace("­", "")
    s = s.replace(chr(0x92), "'")
    return re.sub(r"\s+", "", s).lower()

cache = {}
def text(key):
    f = SRC[key]["file"]
    if f not in cache:
        t = open(os.path.join(F, f + ".txt"), encoding="utf-8", errors="replace").read()
        pages = None
        lp = os.path.join(F, f + ".txt.lines")
        if os.path.exists(lp):
            pages = collections.OrderedDict()
            for line in open(lp, encoding="utf-8", errors="replace"):
                parts = line.rstrip("\n").split("\t", 3)
                if len(parts) == 4:
                    pages.setdefault(int(parts[0]), []).append(parts[3])
            pages = [(p, norm(" ".join(v))) for p, v in pages.items()]
        raw = open(os.path.join(F, f + ".raw"), "rb").read()
        cache[f] = (norm(t), pages, hashlib.sha256(raw).hexdigest())
    return cache[f]

inv = {r["concept_id"]: r for r in json.load(open(os.path.join(REPO, "docs/completion/cx8/inventory.json")))["definitions"]}
cur = {}
import glob as _g
for _f in sorted(_g.glob(os.path.join(REPO, f"src/security_plus_engine/data/curriculum/objective_{DOM}_*.json"))):
    o = _f.split("objective_")[1][:-5]
    d = json.load(open(os.path.join(REPO, f"src/security_plus_engine/data/curriculum/objective_{o}.json")))
    for c in d["concepts"]:
        cur[c["concept_id"]] = (d["objective_id"], c)

out = []; problems = []
for cid, (obj, c) in cur.items():
    rec = R.get(cid)
    if rec is None:
        continue
    ev_out = []
    for key, section, quote in rec.get("ev", []):
        nt, pages, sha = text(key)
        q = norm(quote)
        ok = q in nt
        page = None
        if ok and pages:
            for p, pt in pages:
                if q[:60] in pt:
                    page = p; break
        s = SRC[key]
        ev_out.append({"source_org": s["org"], "source_title": s["title"], "version_date": s["version"], "url": s["url"],
                       "section": section + (f"; PDF page {page}" if page else ""), "quote": quote,
                       "quote_matched_in_fetched_text": ok, "fetched_sha256": sha})
        if not ok:
            problems.append(f"{cid}: quote not matched in {key}: {quote[:60]}")
    status = rec["status"]
    if any(not e["quote_matched_in_fetched_text"] for e in ev_out):
        status = "UNVERIFIED"  # never infer
    i = inv[cid]
    out.append({
        "definition_id": f"DEF-{cid}",
        "concept_id": cid, "name": c["name"], "domain": DOM, "objective": obj,
        "current_text_ref": f"src/security_plus_engine/data/curriculum/objective_{obj.replace('.', '_')}.json :: concepts[concept_id={cid}].definition",
        "current_text_sha16": hashlib.sha256(c["definition"].encode()).hexdigest()[:16],
        "definition_basis_in_repo": c.get("definition_basis"),
        "prior_category": i["prior_category"],
        "sources": ev_out,
        "lookups_without_usable_entry": rec.get("tried", []),
        "date_verified": "2026-11-09",
        "accessed_and_inspected": bool(ev_out) and all(e["quote_matched_in_fetched_text"] for e in ev_out),
        "status": status,
        "notes": rec.get("notes", ""),
        "proposed_correction": rec.get("correction"),
        "affected_items_note": rec.get("affected_note"),
        "items_mapped_to_concept": i["question_ids"], "pbqs_mapped_to_concept": i["pbq_ids"],
    })

counts = collections.Counter(r["status"] for r in out)
by_obj = collections.defaultdict(collections.Counter)
for r in out:
    by_obj[r["objective"]][r["status"]] += 1
lacking = [r for r in out if inv[r["concept_id"]]["lacks_inspected_primary_source"]]
cl = collections.Counter(r["status"] for r in lacking)
doc = {
    "generated": "2026-11-09", "worker": "W-CX8 (AI agent; not SME/human verification)",
    "scope": f"Domain {DOM} lesson definitions processed in this file: {len(out)} of {len(cur)} (records present for objectives listed in by_objective)",
    "method": ("Public primary sources fetched with curl (raw HTML/text/PDF bytes) into a session scratchpad; PDFs text-extracted with the "
               "repo's stdlib tools/pdf_text.py; each recorded quote is checked programmatically as a substring of the fetched text after "
               "whitespace/quote normalisation (PDF extraction splits words). Status is VERIFIED only when every substantive factual claim "
               "of the definition matched an inspected quote (illustrative examples excepted); PARTIALLY VERIFIED when the core matched "
               "but at least one claim did not; UNVERIFIED when no usable primary source was inspected; CONTRADICTED when an inspected "
               "source states otherwise. Only the term being looked up was sent in requests. No curriculum or question files were edited."),
    "status_values": ["VERIFIED", "PARTIALLY VERIFIED", "CONTRADICTED", "UNVERIFIED"],
    "summary": {"total": len(out), **{k: counts.get(k, 0) for k in ["VERIFIED", "PARTIALLY VERIFIED", "CONTRADICTED", "UNVERIFIED"]},
                "with_proposed_correction": sum(1 for r in out if r["proposed_correction"]),
                "quote_match_failures": len([p for p in problems if "quote" in p]),
                "of_which_previously_lacking_inspected_source": {"total": len(lacking), **{k: cl.get(k, 0) for k in ["VERIFIED", "PARTIALLY VERIFIED", "CONTRADICTED", "UNVERIFIED"]}},
                "by_objective": {k: dict(v) for k, v in sorted(by_obj.items())}},
    "limitations": [
        "AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not treated as verification.",
        "PDF quotes come from a stdlib text extraction; typeset text differs trivially (split words, dropped apostrophes).",
        "Vendor documentation (Microsoft, Apple) verifies product-specific behavior only.",
        "Glossary pages and live vendor/OWASP pages may change; fetched_sha256 identifies the inspected bytes (not stored in the repo).",
        "Impact analysis is limited to items mapped to the concept by concept_id; distractors referencing a concept from other items are not traced.",
        "The CompTIA objectives PDF is a scope source only and was not used to verify any definition.",
    ],
    "problems": problems,
    "definitions": out,
}
json.dump(doc, open(os.path.join(OUT, f"d{DOM}-verification.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(doc["summary"], indent=1)); print("\n".join(problems))
