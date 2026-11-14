"""CX-8 inventory: read-only scan of lesson definitions and prior verification records."""
import collections, glob, hashlib, json, os, sys

REPO = sys.argv[1]
OUT = sys.argv[2]
P = lambda *a: os.path.join(REPO, *a)

def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:16]

# prior C1 verification records
prior = collections.defaultdict(list)
sampled_text = {}
for f in sorted(glob.glob(P("docs/phase3/c1/verification*.json"))):
    d = json.load(open(f))
    for r in d.get("definitions", []):
        fetched_quotes = [s for s in r.get("sources", []) if s.get("fetched") and s.get("quote")]
        prior[r["concept_id"]].append({
            "file": os.path.relpath(f, REPO),
            "reviewed_at": d.get("reviewed_at"),
            "verdict": r.get("verdict"),
            "fetched_quoted_sources": len(fetched_quotes),
            "suggested_correction": bool(r.get("suggested_correction")),
        })
for f in sorted(glob.glob(P("docs/phase3/c1/definition-sample*.json"))):
    for r in json.load(open(f))["sample"]:
        sampled_text.setdefault(r["concept_id"], []).append(r["definition"])
applied = {"fixed": set(), "upgraded": set()}
for f in sorted(glob.glob(P("docs/phase3/c1/applied*.json"))):
    a = json.load(open(f)).get("applied", {})
    for k in applied:
        applied[k].update(a.get(k, []))

# question references
q_assess = collections.defaultdict(list)
q_kc = collections.defaultdict(list)
for f in sorted(glob.glob(P("src/security_plus_engine/data/questions/domain_*.json"))):
    d = json.load(open(f))
    for q in (d if isinstance(d, list) else d.get("questions", [])):
        if q.get("retired"):
            continue
        (q_kc if q.get("purpose") == "knowledge_check" else q_assess)[q["concept_id"]].append(q["question_id"])
pbq = collections.defaultdict(list)
for f in sorted(glob.glob(P("src/security_plus_engine/data/pbqs/*.json"))):
    for p in json.load(open(f)):
        for c in p.get("concept_ids", []):
            pbq[c].append(p["pbq_id"])

rows = []
for f in sorted(glob.glob(P("src/security_plus_engine/data/curriculum/objective_*.json"))):
    d = json.load(open(f))
    for c in d["concepts"]:
        cid = c["concept_id"]
        recs = sorted(prior.get(cid, []), key=lambda r: r["reviewed_at"] or "")
        last = recs[-1] if recs else None
        basis = c.get("definition_basis")
        changed_since_sample = None
        if cid in sampled_text:
            changed_since_sample = c["definition"] not in sampled_text[cid]
        if last and last["verdict"] == "verified" and last["fetched_quoted_sources"] > 0 and changed_since_sample:
            cat = "prior_verified_but_text_changed_since"
        elif last and last["verdict"] == "verified" and last["fetched_quoted_sources"] > 0:
            cat = "prior_ai_inspected_verified"
        elif last and last["verdict"] == "partially_verified":
            cat = "prior_ai_inspected_partial"
        elif last and last["verdict"] == "unverifiable":
            cat = "prior_checked_no_primary_found"
        elif basis == "primary_source":
            cat = "cited_at_authoring_no_inspection_record"
        else:
            cat = "never_checked"
        rows.append({
            "concept_id": cid,
            "objective": d["objective_id"],
            "domain": d["objective_id"].split(".")[0],
            "name": c["name"],
            "definition_basis": basis,
            "definition_sha16": sha(c["definition"]),
            "source_refs": c.get("source_refs", []),
            "prior_records": recs,
            "prior_category": cat,
            "definition_changed_since_prior_sample": changed_since_sample,
            "c1_applied": [k for k in applied if cid in applied[k]],
            "assessment_questions": len(q_assess.get(cid, [])),
            "knowledge_checks": len(q_kc.get(cid, [])),
            "pbqs": len(pbq.get(cid, [])),
            "question_ids": sorted(q_assess.get(cid, []) + q_kc.get(cid, [])),
            "pbq_ids": sorted(pbq.get(cid, [])),
        })

# "lacks an inspected primary source" = no prior record with verdict 'verified' backed by fetched quotes.
for r in rows:
    r["lacks_inspected_primary_source"] = r["prior_category"] != "prior_ai_inspected_verified"
    r["referenced_by_items"] = (r["assessment_questions"] + r["knowledge_checks"] + r["pbqs"]) > 0
    r["cx8_status"] = "UNVERIFIED (pending CX-8 inspection)"

def tally(key):
    t = collections.OrderedDict()
    for r in rows:
        k = r[key]
        e = t.setdefault(k, collections.Counter())
        e["concepts"] += 1
        e["official_term_only"] += r["definition_basis"] == "official_term_only"
        e["primary_source_basis"] += r["definition_basis"] == "primary_source"
        e["lacks_inspected_primary_source"] += r["lacks_inspected_primary_source"]
        e["lacks_and_referenced_by_items"] += r["lacks_inspected_primary_source"] and r["referenced_by_items"]
        e["official_term_only_and_referenced"] += r["definition_basis"] == "official_term_only" and r["referenced_by_items"]
        e[r["prior_category"]] += 1
    return {k: dict(v) for k, v in t.items()}

totals = collections.Counter()
for r in rows:
    totals["concepts"] += 1
    totals["basis:" + r["definition_basis"]] += 1
    totals["category:" + r["prior_category"]] += 1
    totals["lacks_inspected_primary_source"] += r["lacks_inspected_primary_source"]
    totals["lacks_and_referenced_by_items"] += r["lacks_inspected_primary_source"] and r["referenced_by_items"]
    totals["official_term_only_and_referenced"] += r["definition_basis"] == "official_term_only" and r["referenced_by_items"]
    totals["official_term_only_with_prior_verified_record"] += (r["definition_basis"] == "official_term_only" and r["prior_category"] == "prior_ai_inspected_verified")
    totals["primary_source_basis_without_verified_record"] += (r["definition_basis"] == "primary_source" and r["lacks_inspected_primary_source"])
    totals["definition_changed_since_prior_sample"] += bool(r["definition_changed_since_prior_sample"])

out = {
    "generated": "2026-11-09",
    "generator": "W-CX8 read-only inventory script (scratchpad); no curriculum/question edits",
    "definitions_of_terms": {
        "lacks_inspected_primary_source": "No prior C1 record (docs/phase3/c1/verification*.json) with verdict 'verified' backed by >=1 fetched source with a recorded quote. Authoring-time source_refs/URLs alone do not count (QUEUED #6: a URL alone is not verification). Prior C1 records are AI-agent reviews, not SME verification.",
        "referenced_by_items": "Concept is the concept_id of >=1 non-retired assessment question or knowledge check, or listed in a PBQ's concept_ids.",
    },
    "notes": [
        "Lesson concepts: 718. The blueprint lists 719; 4.1-C01 is the reserved historical HTTPS concept with no lesson definition.",
        "Every definition is treated as UNVERIFIED for CX-8 until inspected in this run; prior categories are context for prioritisation only.",
    ],
    "totals": dict(totals),
    "by_domain": tally("domain"),
    "by_objective": tally("objective"),
    "definitions": rows,
}
json.dump(out, open(os.path.join(OUT, "inventory.json"), "w"), indent=1)
print(json.dumps(out["totals"], indent=1))
print(json.dumps(out["by_domain"], indent=1))
