"""Build the official-item coverage matrix from the v5.0 outline transcription.

Input:  docs/sources/sy0-701-v5-objectives.tsv (from tools/official_objectives.py)
        src/security_plus_engine/data/sy0_701_coverage.json (earlier topic crosswalk)
Output: src/security_plus_engine/data/sy0_701_official_items.json

Each official item gets a stable ID (e.g. 1.2-T08) and concept IDs, with how the
link was made:
  crosswalk      - normalized official text equals an earlier crosswalk topic
                   (or the topic plus its parent, or a concept name in the objective)
  manual         - an explicit decision listed in MANUAL below, with a reason
  children       - a grouping heading (an organizing label such as "Tools") whose
                   meaning is carried entirely by its child items
  missing_concept - a substantive heading (a testable topic in its own right, such
                   as "Risk register") that has no concept of its own yet: a gap
Mapping is an identity link only; it does not mean the item is taught or verified.
Heading roles are an agent judgment listed in SUBSTANTIVE_HEADINGS below.

Run: python -I tools/build_coverage_matrix.py   (rewrites the output file)
"""
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TSV = ROOT / "docs/sources/sy0-701-v5-objectives.tsv"
DATA = ROOT / "src/security_plus_engine/data"
OUTPUT = DATA / "sy0_701_official_items.json"

# (objective, official path) -> (concept IDs, reason). Reviewed one by one against the
# official wording and the concept's name/keywords. Paths are exact official text.
MANUAL = {
    ("1.3", "Technical implications / Allow lists/deny lists"): (["1.3-C09"], "Crosswalk topic 'Allow lists and deny lists' is the same item."),
    ("1.3", "Documentation / Updating policies/procedures"): (["1.3-C17"], "Crosswalk topic 'Updating policies and procedures'."),
    ("1.4", "Encryption / Level / Full-disk"): (["1.4-C04"], "Encryption level 'Full-disk' = concept Full-disk encryption."),
    ("1.4", "Encryption / Level / Partition"): (["1.4-C05"], "Encryption level 'Partition'."),
    ("1.4", "Encryption / Level / File"): (["1.4-C06"], "Encryption level 'File'."),
    ("1.4", "Encryption / Level / Volume"): (["1.4-C07"], "Encryption level 'Volume'."),
    ("1.4", "Encryption / Level / Database"): (["1.4-C08"], "Encryption level 'Database'."),
    ("1.4", "Encryption / Level / Record"): (["1.4-C09"], "Encryption level 'Record'."),
    ("1.4", "Encryption / Transport/communication"): (["1.4-C10"], "Crosswalk topic 'Transport encryption'."),
    ("1.4", "Certificates / Certificate signing request (CSR) generation"): (["1.4-C35"], "Crosswalk topic 'Certificate signing request'."),
    ("2.3", "Web-based / Structured Query Language injection (SQLi)"): (["2.3-C09"], "Crosswalk topic 'SQL injection'."),
    ("2.4", "Network attacks / Wireless"): (["2.4-C17"], "Crosswalk topic 'Wireless attacks'."),
    ("2.5", "Hardening techniques / Encryption"): (["2.5-C13"], "Under Hardening techniques: 'Hardening encryption'; the top-level 2.5 'Encryption' item maps to 2.5-C06."),
    ("2.5", "Hardening techniques / Installation of endpoint protection"): (["2.5-C14"], "Crosswalk topic 'Endpoint protection'."),
    ("2.5", "Hardening techniques / Disabling ports/protocols"): (["2.5-C17"], "Crosswalk topic 'Disable ports/protocols'."),
    ("2.5", "Hardening techniques / Default password changes"): (["2.5-C18"], "Crosswalk topic 'Change default passwords'."),
    ("2.5", "Hardening techniques / Removal of unnecessary software"): (["2.5-C19"], "Crosswalk topic 'Remove unnecessary software'."),
    ("3.1", "Architecture and infrastructure concepts / Industrial control systems (ICS)/supervisory control and data acquisition (SCADA)"): (["3.1-C10"], "Crosswalk topic 'ICS/SCADA'."),
    ("3.2", "Infrastructure considerations / Network appliances / Intrusion prevention system (IPS)/intrusion detection system (IDS)"): (["3.2-C13"], "Crosswalk topic 'IPS/IDS'."),
    ("3.4", "Testing / Fail over"): (["3.4-C13"], "Crosswalk topic 'Failover testing'."),
    ("4.1", "Secure baselines / Establish"): (["4.1-C02"], "Crosswalk topic 'Establish baseline'."),
    ("4.1", "Secure baselines / Deploy"): (["4.1-C03"], "Crosswalk topic 'Deploy baseline'."),
    ("4.1", "Secure baselines / Maintain"): (["4.1-C04"], "Crosswalk topic 'Maintain baseline'."),
    ("4.1", "Wireless security settings / AAA/Remote Authentication Dial-In User Service (RADIUS)"): (["4.1-C25"], "Crosswalk topic 'AAA/RADIUS'."),
    ("4.2", "Acquisition/procurement process"): (["4.2-C01"], "Crosswalk topic 'Acquisition/procurement'."),
    ("4.3", "Identification methods / Threat feed / Open-source intelligence (OSINT)"): (["4.3-C05"], "Crosswalk topic 'OSINT threat feeds'."),
    ("4.3", "Identification methods / Threat feed / Proprietary/third-party"): (["4.3-C06"], "Crosswalk topic 'Proprietary/third-party feeds'."),
    ("4.3", "Identification methods / Threat feed / Dark web"): (["4.3-C08"], "Crosswalk topic 'Dark web sources'."),
    ("4.3", "Identification methods / Responsible disclosure program / Bug bounty program"): (["4.3-C11"], "Crosswalk topic 'Bug bounty'."),
    ("4.3", "Analysis / Prioritize"): (["4.3-C16"], "Crosswalk topic 'Prioritization'."),
    ("4.3", "Identification methods / Responsible disclosure program"): (["4.3-C10"], "Heading with its own concept 'Responsible disclosure'; child Bug bounty program maps to 4.3-C11."),
    ("4.4", "Activities / Alert response and remediation/validation"): (["4.4-C09"], "Heading with its own concept 'Alert response and validation'. Audit finding: the concept name omits 'remediation'; ID preserved, recorded in docs/coverage-audit.md."),
    ("4.5", "Web filter / Agent-based"): (["4.5-C08"], "Crosswalk topic 'Agent-based filtering'."),
    ("4.5", "Endpoint detection and response (EDR)/extended detection and response (XDR)"): (["4.5-C27"], "Crosswalk topic 'EDR/XDR'."),
    ("4.6", "Provisioning/de-provisioning user accounts"): (["4.6-C01"], "Crosswalk topic 'Provisioning/de-provisioning'."),
    ("4.6", "Permission assignments and implications"): (["4.6-C02"], "Crosswalk topic 'Permission assignments'."),
    ("4.6", "Multifactor authentication / Implementations / Hard/soft authentication tokens"): (["4.6-C19"], "Crosswalk topic 'Hard/soft tokens'."),
    ("4.7", "Use cases of automation and scripting / Enabling/disabling services and access"): (["4.7-C07"], "Crosswalk topic 'Enable/disable services and access'."),
    ("4.7", "Use cases of automation and scripting / Integrations and Application programming interfaces (APIs)"): (["4.7-C09"], "Crosswalk topic 'Integrations and APIs'."),
    ("4.7", "Benefits / Scaling in a secure manner"): (["4.7-C13"], "Crosswalk topic 'Secure scaling'."),
    ("5.1", "Policies / Business continuity"): (["5.1-C05"], "Crosswalk topic 'Business continuity policy'."),
    ("5.1", "Policies / Disaster recovery"): (["5.1-C06"], "Crosswalk topic 'Disaster recovery policy'."),
    ("5.1", "Policies / Incident response"): (["5.1-C07"], "Crosswalk topic 'Incident response policy'."),
    ("5.1", "Policies / Software development lifecycle (SDLC)"): (["5.1-C08"], "Crosswalk topic 'SDLC policy'."),
    ("5.1", "Policies / Change management"): (["5.1-C09"], "Under Policies: 'Change management policy' (the Procedures item maps separately)."),
    ("5.1", "Standards / Password"): (["5.1-C10"], "Crosswalk topic 'Password standard'."),
    ("5.1", "Standards / Access control"): (["5.1-C11"], "Crosswalk topic 'Access control standard'."),
    ("5.1", "Standards / Physical security"): (["5.1-C12"], "Under Standards: 'Physical security standard', not the 5.1 information security policy."),
    ("5.1", "Standards / Encryption"): (["5.1-C13"], "Crosswalk topic 'Encryption standard'."),
    ("5.1", "Procedures / Change management"): (["5.1-C14"], "Under Procedures: 'Change management procedure'."),
    ("5.3", "Agreement types / Work order (WO)/statement of work (SOW)"): (["5.3-C12"], "Crosswalk topic 'WO/SOW'."),
    ("5.4", "Compliance reporting / Internal"): (["5.4-C01"], "Under Compliance reporting: 'Internal reporting'."),
    ("5.4", "Compliance reporting / External"): (["5.4-C02"], "Under Compliance reporting: 'External reporting'."),
    ("5.4", "Compliance monitoring / Internal and external"): (["5.4-C10"], "Under Compliance monitoring: 'Internal/external monitoring'."),
    ("5.4", "Privacy / Legal implications / Local/regional"): (["5.4-C12"], "Crosswalk topic 'Local/regional law'."),
    ("5.4", "Privacy / Legal implications / National"): (["5.4-C13"], "Crosswalk topic 'National law'."),
    ("5.4", "Privacy / Legal implications / Global"): (["5.4-C14"], "Crosswalk topic 'Global law'."),
    ("5.5", "Internal / Compliance"): (["5.5-C02"], "Under Internal audits: 'Compliance audit'."),
    ("5.6", "Phishing / Recognizing a phishing attempt"): (["5.6-C02"], "Crosswalk topic 'Recognize phishing'."),
    ("5.6", "Phishing / Responding to reported suspicious messages"): (["5.6-C03"], "Crosswalk topic 'Respond to suspicious messages'."),
    ("5.6", "User guidance and training / Hybrid/remote work environments"): (["5.6-C14"], "Crosswalk topic 'Hybrid/remote work'."),
}


# Headings that name a technology, process, document or activity testable in its own
# right, beyond their children. All other headings are treated as grouping labels.
# Reviewed one by one (2026-11-05). Batch 3 added a concept for each, except the
# documented exceptions below.
SUBSTANTIVE_HEADINGS = {
    ("1.2", "Physical security"), ("1.2", "Deception and disruption technology"),
    ("1.4", "Public key infrastructure (PKI)"), ("1.4", "Encryption"), ("1.4", "Obfuscation"), ("1.4", "Certificates"),
    ("2.2", "Supply chain"), ("2.2", "Human vectors/social engineering"),
    ("2.5", "Hardening techniques"),
    ("3.2", "Infrastructure considerations / Port security"),
    ("3.4", "High availability"), ("3.4", "Capacity planning"), ("3.4", "Backups"),
    ("4.1", "Secure baselines"),
    ("4.2", "Disposal/decommissioning"),
    ("4.3", "Identification methods / Threat feed"),
    ("4.5", "Firewall"), ("4.5", "IDS/IPS"), ("4.5", "Web filter"), ("4.5", "Email security"),
    ("4.6", "Multifactor authentication"), ("4.6", "Privileged access management tools"),
    ("4.8", "Process"), ("4.8", "Digital forensics"),
    ("5.1", "Policies"), ("5.1", "Standards"), ("5.1", "Procedures"),
    ("5.2", "Risk assessment"), ("5.2", "Risk analysis"), ("5.2", "Risk register"),
    ("5.2", "Risk management strategies"), ("5.2", "Business impact analysis"),
    ("5.3", "Vendor assessment"),
    ("5.4", "Compliance monitoring"), ("5.4", "Privacy"),
    ("5.5", "Penetration testing"),
    ("5.6", "Phishing"),
}

# Headings first judged substantive, then reviewed (batch 3) as fully carried by their
# children: no exam question targets the heading term in a way a child concept does not
# answer. They are treated as grouping headings and keep this reason in the matrix.
HEADING_EXCEPTIONS = {
    ("2.3", "Supply chain"): "Children (service, hardware and software provider) carry the vulnerability meaning; supply chain as an attack vector is concept 2.2-C29.",
    ("5.3", "Vendor selection"): "Children (due diligence, conflict of interest) are the testable content; the heading names the activity they belong to.",
    ("5.5", "Penetration testing / Reconnaissance"): "Children (passive, active) define the testable distinction; penetration testing itself is concept 5.5-C18.",
    ("5.6", "Anomalous behavior recognition"): "Children (risky, unexpected, unintentional) are the behaviors users are trained to recognize; the heading names the training topic.",
    # Borderline grouping headings recorded explicitly after the batch 3 review.
    ("5.4", "Compliance reporting"): "Children (internal, external) are the testable distinction; reporting itself has no content beyond them, unlike compliance monitoring (5.4-C20).",
    ("3.3", "Data classifications"): "The six classification labels are the testable content; why organizations classify data is taught with them.",
    ("4.6", "Access controls"): "Each access control model and restriction is its own concept; the heading groups them, and 1.2-C08 covers authorization models as a whole.",
}
assert not set(HEADING_EXCEPTIONS) & SUBSTANTIVE_HEADINGS, "a heading cannot be both substantive and an exception"


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def variants(text):
    found = {norm(text), norm(re.sub(r"\([^)]*\)", "", text))}
    match = re.match(r"(.*?)\s*\(([^)]*)\)\s*(.*)$", text)
    if match:
        found.add(norm(match.group(1) + " " + match.group(3)))
        found.add(norm(match.group(2) + " " + match.group(3)))
    return {v for v in found if v}


def crosswalk_match(row, topics, concepts):
    """Match by full path first so repeated leaf names under different parents stay distinct."""
    parts = row["path"].split(" / ")
    parent = parts[-2] if len(parts) > 1 else ""
    by_leaf, by_path = {}, {}
    for topic, ids in topics.items():
        pieces = topic.split(" / ")
        by_leaf.setdefault(norm(pieces[-1]), []).append((pieces, ids))
        by_path[norm(topic)] = ids
    if norm(row["path"]) in by_path:
        return sorted(by_path[norm(row["path"])])
    candidates = []
    for value in variants(row["text"]):
        candidates += by_leaf.get(value, [])
        for parent_value in variants(parent) if parent else []:
            first = parent_value.split()[0]
            for key in (f"{value} {parent_value}", f"{parent_value} {value}", f"{value} {first}", f"{first} {value}"):
                candidates += by_leaf.get(key, [])
    if candidates:
        # Several crosswalk topics with this leaf: keep those whose own parent matches ours.
        if len({tuple(ids) for _, ids in candidates}) > 1 and parent:
            narrowed = [c for c in candidates if len(c[0]) > 1 and norm(c[0][-2]) in variants(parent)]
            candidates = narrowed or candidates
            if len({tuple(ids) for _, ids in candidates}) > 1:
                return None  # ambiguous: must be decided manually
        return sorted({cid for _, ids in candidates for cid in ids})
    for value in variants(row["text"]):
        named = [cid for cid, c in concepts.items()
                 if cid.startswith(row["objective_id"] + "-") and norm(c["name"]) in (value, value + "s", value.rstrip("s"))]
        if named:
            return sorted(named)
    return []


def acronym_links(items, inventory):
    """Classify each appendix row by whether the objectives body uses it.

    acronym   - the abbreviation (or its plural) appears in an official item's text
    expansion - only the printed expansion appears (normalized) in an item's text
    appendix_only - neither; the row is reference vocabulary, not an objective item
    """
    links = []
    for entry in inventory["entries"]:
        term = entry["term"]
        # Spaces/hyphens inside an abbreviation are optional ("SE Linux" vs "SELinux").
        body = r"[\s-]?".join(re.escape(part) for part in re.split(r"[\s-]+", term))
        pattern = re.compile(r"(?<![A-Za-z0-9])" + body + r"s?(?![A-Za-z0-9])")
        hits = [i["item_id"] for i in items if pattern.search(i["text"])]
        match = "acronym" if hits else None
        if not hits:
            expansion = norm(entry["expansion"])
            # Allow simple plurals, including -y -> -ies ("Certificate Authority" -> "authorities").
            stem = re.escape(expansion[:-1]) + r"(?:y|ies)" if expansion.endswith("y") else re.escape(expansion) + r"s?"
            hits = [i["item_id"] for i in items if expansion and re.search(r"\b" + stem + r"\b", norm(i["text"]))]
            match = "expansion" if hits else "appendix_only"
        links.append({"entry_id": entry["entry_id"], "term": term, "disposition": entry["disposition"],
                      "objective_text_match": match, "item_ids": hits})
    return links


def build():
    with TSV.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    coverage = json.loads((DATA / "sy0_701_coverage.json").read_text(encoding="utf-8"))
    blueprint = json.loads((DATA / "sy0_701_objectives.json").read_text(encoding="utf-8"))
    concepts = {c["concept_id"]: c for d in blueprint["domains"] for o in d["objectives"] for c in o["concepts"]}
    items, used_manual, used_substantive = [], set(), set()
    for index, row in enumerate(rows):
        oid = row["objective_id"]
        has_children = index + 1 < len(rows) and rows[index + 1]["objective_id"] == oid \
            and int(rows[index + 1]["level"]) > int(row["level"])
        key = (oid, row["path"])
        if key in MANUAL:
            ids, reason = MANUAL[key]
            basis, note = "manual", reason
            used_manual.add(key)
        else:
            ids = crosswalk_match(row, coverage["objectives"][oid]["topics"], concepts)
            if ids is None:
                raise SystemExit(f"Ambiguous crosswalk match needs a MANUAL entry: {key}")
            basis, note = ("crosswalk", "") if ids else ("children", "") if has_children else ("unmapped", "")
            if key in HEADING_EXCEPTIONS:
                if basis != "children":
                    raise SystemExit(f"Exception {key} must be a heading carried by its children, got basis {basis}")
                note = "Reviewed exception: " + HEADING_EXCEPTIONS[key]
        role = None
        if has_children:
            role = "substantive" if key in SUBSTANTIVE_HEADINGS else "grouping"
            used_substantive.add(key) if key in SUBSTANTIVE_HEADINGS else None
            if role == "substantive" and not ids:
                basis, note = "missing_concept", "Testable topic in its own right with no dedicated concept yet; children are mapped."
        items.append({
            "item_id": f"{oid}-T{int(row['item_no']):02d}",
            "objective_id": oid,
            "level": int(row["level"]),
            "page": int(row["page"]),
            "path": row["path"],
            "text": row["text"],
            "kind": "heading" if has_children else "leaf",
            **({"heading_role": role} if role else {}),
            "concept_ids": ids,
            "mapping_basis": basis,
            **({"mapping_note": note} if note else {}),
        })
    inventory = json.loads((DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
    unused = (set(MANUAL) - used_manual) | (SUBSTANTIVE_HEADINGS - used_substantive) \
        | {k for k in HEADING_EXCEPTIONS if not any((i["objective_id"], i["path"]) == k and i["kind"] == "heading" for i in items)}
    if unused:
        raise SystemExit(f"MANUAL/SUBSTANTIVE entries that match no official heading or item: {sorted(unused)}")
    return {
        "schema_version": 1,
        "source": {
            "id": coverage["source"]["id"],
            "document_version": coverage["source"]["document_version"],
            "pdf_sha256": coverage["source"]["sha256"],
            "transcription": "docs/sources/sy0-701-v5-objectives.tsv",
            "transcription_sha256": hashlib.sha256(TSV.read_bytes()).hexdigest(),
            "method": "Standard-library PDF text extraction (tools/pdf_text.py) and layout parsing "
                      "(tools/official_objectives.py) of PDF pages 4-16; every body word accounted for. "
                      "Agent-produced; not independently human-verified.",
        },
        "status_definitions": {
            "mapped": "The item is linked to at least one blueprint concept directly, or is a grouping heading whose children are linked. Substantive headings without a concept of their own (mapping_basis missing_concept) are not mapped. Identity only.",
            "taught": "Every linked concept has a section in a lesson module.",
            "assessed": "Every linked concept has at least one question; counts are reported.",
            "reviewed": "The lowest review status among the teaching and assessing content (agent_draft, independent_agent_reviewed, human_verified).",
            "evidence": "Computed only at run time from the learner's local history and never stored here: 'supported' is the strongest evidence label (policy v1); it is not proof of mastery.",
        },
        "items": items,
        "acronyms": acronym_links(items, inventory),
    }


if __name__ == "__main__":
    matrix = build()
    OUTPUT.write_text(json.dumps(matrix, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {}
    for item in matrix["items"]:
        counts[item["mapping_basis"]] = counts.get(item["mapping_basis"], 0) + 1
    print(f"{len(matrix['items'])} official items: {counts}")
    usage = {}
    for row in matrix["acronyms"]:
        usage[row["objective_text_match"]] = usage.get(row["objective_text_match"], 0) + 1
    print(f"{len(matrix['acronyms'])} appendix rows by objective-text use: {usage}")
