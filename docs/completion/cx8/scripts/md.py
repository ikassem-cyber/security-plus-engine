import json, collections, sys
repo, dom = sys.argv[1], sys.argv[2]
base = f"{repo}/docs/completion/cx8/"
d = json.load(open(base + f"d{dom}-verification.json"))
inv = {r['concept_id']: r for r in json.load(open(base + "inventory.json"))['definitions']}
s = d['summary']; K = ["VERIFIED", "PARTIALLY VERIFIED", "CONTRADICTED", "UNVERIFIED"]
tot_dom = sum(1 for r in inv.values() if r['domain'] == dom)
L = [f"# CX-8 Domain {dom} definition verification (2026-11-09, W-CX8)\n",
     f"AI-agent source check against fetched, inspected public primary sources; not SME/human verification. Processed **{s['total']} of {tot_dom}** Domain {dom} definitions (objectives: {', '.join(s['by_objective'])}). Full records: `d{dom}-verification.json`. No curriculum or question file was edited.\n",
     "## Summary\n", f"| Status | Processed ({s['total']}) | Of these, previously lacking an inspected source ({s['of_which_previously_lacking_inspected_source']['total']}) |", "|---|---|---|"]
L += [f"| {k} | {s[k]} | {s['of_which_previously_lacking_inspected_source'][k]} |" for k in K]
L += ["", f"- Quote-match failures: {s['quote_match_failures']}.", f"- Proposed corrections: {s['with_proposed_correction']}.", "",
      "## By objective\n", "| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |", "|---|---|---|---|---|"]
L += [f"| {o} | " + " | ".join(str(v.get(k, 0)) for k in K) + " |" for o, v in s['by_objective'].items()]
L += ["", "## Per-definition status\n", "| Concept | Name | Status | Prior (C1) category | Main source(s) | Items mapped |", "|---|---|---|---|---|---|"]
for r in d['definitions']:
    src = "; ".join(sorted({x['source_title'].replace('NIST CSRC Glossary: ', 'NIST gl: ')[:48] for x in r['sources']})) or "none located"
    L.append(f"| {r['concept_id']} | {r['name']} | {r['status']} | {r['prior_category']} | {src} | {len(r['items_mapped_to_concept'])} |")
rank = {"verified": "VERIFIED", "partially_verified": "PARTIALLY VERIFIED", "unverifiable": "UNVERIFIED"}
L += ["", "## Differences from earlier AI records (docs/phase3/c1)\n"]
for r in d['definitions']:
    pr = inv[r['concept_id']]['prior_records']
    if pr and rank.get(pr[-1]['verdict']) != r['status']:
        L.append(f"- {r['concept_id']}: prior {pr[-1]['verdict']} ({pr[-1]['file'].split('/')[-1]}) -> now {r['status']}")
L += ["", "## Contradictions and proposed corrections (not applied; route through the existing pipeline)\n"]
for r in d['definitions']:
    if r['proposed_correction'] or r['status'] == "CONTRADICTED":
        L += [f"- **{r['concept_id']} {r['name']}** ({r['status']}): {r['notes']}", f"  - Proposed: {r['proposed_correction']}", f"  - Affected: {r['affected_items_note']}"]
L += ["", "## UNVERIFIED\n", ", ".join(f"{r['concept_id']} ({r['name']})" for r in d['definitions'] if r['status'] == "UNVERIFIED") or "none", "",
      "## Method and limits\n", d['method'], ""] + [f"- {x}" for x in d['limitations']]
seen = collections.OrderedDict()
for r in d['definitions']:
    for x in r['sources']: seen.setdefault(x['url'], (x['source_title'], x['version_date']))
L += ["", "## Sources inspected\n"] + [f"- {t} ({v}) <{u}>" for u, (t, v) in seen.items()]
open(base + f"d{dom}-verification.md", "w").write("\n".join(L) + "\n")
