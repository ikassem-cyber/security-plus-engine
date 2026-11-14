"""Acronym -> objectives -> concepts -> lessons -> MCQs -> PBQs coverage evidence.

This is a *lexical and mapping* audit of static content. It never reads learner
history. A mention is not mastery: the gates below distinguish
  * mentioned        - the term/expansion appears somewhere in lesson text,
  * taught           - it appears in a concept's definition or explanation body,
  * applied          - an assessment (not knowledge-check) scenario uses it in the
                       stem or the keyed answer, and the stem is not an expansion-recall
                       question (a mention only in a distractor or explanation does not count),
  * pbq              - an interactive PBQ maps the entry explicitly.
Terms whose letters collide with other meanings (e.g. AV in "AV x EF", the three
MACs) only count when the expansion is used or the material belongs to one of the
entry's mapped concepts ("sense-confirmed"). Aliases for one sense are keyed by entry_id
(ENTRY_ALIASES), and reviewed other-sense evidence is excluded per row (EVIDENCE_EXCLUSIONS).

All results are heuristic evidence for human review, not proof of understanding.
"""
from __future__ import annotations

import functools
import json
import re
from pathlib import Path
from security_plus_engine import evidence

DATA = Path(__file__).resolve().parent / "data"

# Spelling variants used in normal technical writing, and the correct names for
# appendix rows whose official expansion is non-standard. The official expansion
# is never replaced; these are additional match patterns only.
ALIASES = {
    "IPSec": ["IPsec"], "OAUTH": ["OAuth"], "SE Linux": ["SELinux"],
    "ATT&CK": ["MITRE ATT&CK"], "P12": ["PKCS #12", ".p12", "PKCS#12"],
    "CTM": ["counter mode", "CTR mode", "CTR"], "AES-256": ["AES 256", "256-bit AES"],
    "CVE": ["Common Vulnerabilities and Exposures"],
    "DMARC": ["Domain-based Message Authentication, Reporting and Conformance",
              "Domain-based Message Authentication, Reporting, and Conformance"],
    "FIM": ["file integrity monitoring"], "FTPS": ["FTP over TLS", "FTP Secure", "FTP over SSL"],
    "SFTP": ["SSH File Transfer Protocol"], "SHA": ["Secure Hash Algorithm", "SHA-1", "SHA-2", "SHA-256", "SHA-3"],
    "ISO": ["International Organization for Standardization", "ISO 27001", "ISO/IEC 27001", "ISO/IEC"],
    "RFID": ["Radio Frequency Identification"], "URL": ["Uniform Resource Locator"],
    "RAID": ["Redundant Array of Independent Disks"], "MTTR": ["mean time to repair"],
    "XSRF": ["CSRF", "cross-site request forgery"], "TCP/IP": ["TCP and IP"],
    "USB OTG": ["USB On-The-Go"],
    "SOC": ["security operations center"], "PCI DSS": ["PCI-DSS"],
    "WPA": ["WPA2", "WPA3"], "PKCS": ["PKCS #", "PKCS#"],
    "PFS": ["forward secrecy"], "NIDS": ["network-based IDS", "network intrusion detection"],
    "NIPS": ["network-based IPS", "network intrusion prevention"], "HIDS": ["host-based IDS"],
    "HIPS": ["host-based IPS"], "WIDS": ["wireless intrusion detection"],
    "WIPS": ["wireless intrusion prevention"], "DNAT": ["destination NAT"], "VDI": ["virtual desktop infrastructure"],
    "GPO": ["Group Policy Object"], "MSCHAP": ["MS-CHAP", "MS-CHAPv2"], "SED": ["self-encrypting drive"], "FDE": ["full-disk encryption"],
}

# Aliases for ONE sense of an overloaded abbreviation, keyed by entry_id. A term-keyed alias
# applies to every row with that term, so e.g. "subject alternative name" once credited the
# Storage Area Network row (ACR-239) with certificate lessons (final-run acronym semantics review).
ENTRY_ALIASES = {
    "ACR-240": ["subject alternative name"],  # SAN (certificates), not ACR-239 Storage Area Network
}

# Evidence a lexical match finds but which uses ANOTHER sense of the abbreviation (the row's
# expansion appears only as a contrast/clash warning or in a distractor rationale). Excluded per
# row; each exclusion is from docs/completion/final-run/review-acronym-semantics.json (AI review).
EVIDENCE_EXCLUSIONS = {
    "ACR-141": {"1.2-C08": "mandatory access control lesson; media access control named only as a clash",
                "Q2333": "message authentication code item; media access control only in a distractor rationale"},
    "ACR-142": {"1.2-C08": "mandatory access control lesson; message authentication code named only as a clash"},
    "ACR-188": {"Q2255": "Pluggable Authentication Modules item; privileged access management only a distractor",
                "Q2256": "Pluggable Authentication Modules item; privileged access management only a distractor"},
}

# Abbreviations that are common words/other meanings in this bank's text.
COLLISION_TERMS = {"AV", "CP", "WO", "PED", "CAR", "RA", "MAC", "PAM", "RBAC", "SAN", "IM", "ML",
                   "AI", "HA", "IV", "AP", "POP", "SIM", "SMS", "PAC", "PAT", "RAT", "RAD", "TOC",
                   "TOU", "SED", "OT", "IR", "CA", "OS", "IP", "DES", "ISO", "CSP", "CTM", "ESP",
                   "PSK", "SOW", "MSA", "OID", "ERP", "CMS", "WAP", "DPO", "SDK", "MTU", "MMS"}

RECALL_STEM = re.compile(r"\b(stands? for|abbreviation|acronym|expan(?:sion|ds?))\b", re.I)


def _pattern(text: str, case_sensitive: bool) -> re.Pattern:
    flags = 0 if case_sensitive else re.I
    body = re.escape(text)
    if not case_sensitive:  # expansions: tolerate comma, hyphen and plural/spacing variants
        body = body.replace(",", ",?").replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]?")
    body += "s?"  # plurals: "KDCs", "VLANs", "certificate revocation lists"
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])", flags)


def aliases(entry: dict) -> list[str]:
    """Term-wide aliases plus aliases for this row's sense only."""
    return ALIASES.get(entry["term"], []) + ENTRY_ALIASES.get(entry.get("entry_id", ""), [])


def entry_patterns(entry: dict) -> tuple[list[re.Pattern], list[re.Pattern]]:
    """(abbreviation patterns, expansion patterns) for one inventory row."""
    term = entry["term"]
    abbreviations = [_pattern(term, True)]
    expansions = [_pattern(entry["expansion"], False)]
    for alias in aliases(entry):
        # Aliases that are themselves short abbreviations stay case-sensitive.
        if alias.replace(" ", "").replace("-", "").isupper() and len(alias) <= 8:
            abbreviations.append(_pattern(alias, True))
        else:
            expansions.append(_pattern(alias, False))
    return abbreviations, expansions


def _hits(text: str, patterns: list[re.Pattern]) -> bool:
    return any(p.search(text) for p in patterns)


def _needles(entry: dict) -> list[str]:
    """Lower-case substrings at least one of which must occur for any pattern to match."""
    words = [entry["term"]] + aliases(entry) + [entry["expansion"]]
    needles = []
    for w in words:
        first = re.split(r"[\s,/-]+", w.strip())[0] or w
        needles.append(first.lower())
    return needles


def load_static_content(data_dir: Path = DATA) -> dict:
    """Raw curriculum modules, questions and (optional) PBQs, no validation side effects."""
    modules = [json.loads(p.read_text(encoding="utf-8"))
               for p in sorted((data_dir / "curriculum").glob("objective_*.json"))]
    questions = []
    for path in sorted((data_dir / "questions").glob("domain_*.json")):
        questions.extend(json.loads(path.read_text(encoding="utf-8")))
    pbqs = []
    pbq_dir = data_dir / "pbqs"
    if pbq_dir.is_dir():
        for path in sorted(pbq_dir.glob("*.json")):
            pbqs.extend(json.loads(path.read_text(encoding="utf-8")))
    notes_path = data_dir / "acronym_notes.json"
    notes_data = json.loads(notes_path.read_text(encoding="utf-8")) if notes_path.exists() else {}
    return {"modules": modules, "questions": questions, "pbqs": pbqs, "notes": notes_data.get("notes", []),
            "question_targets": notes_data.get("question_targets", {})}


def analyze(inventory: dict, competency: dict, content: dict) -> list[dict]:
    """One evidence record per appendix row, in inventory order."""
    levels = {row["entry_id"]: row for row in competency["entries"]}
    concepts = [(m["objective_id"], c) for m in content["modules"] for c in m["concepts"]]
    lesson_text = {}  # concept_id -> (body text, all text)
    for _, concept in concepts:
        body = " ".join([concept.get("name", ""), concept.get("definition", ""), concept.get("explanation", "")])
        extra = " ".join(str(x) for field in ("examples", "misconceptions", "exam_cues")
                         for x in concept.get(field, []) or [])
        lesson_text[concept["concept_id"]] = (body, body + " " + extra)
    module_text = {m["objective_id"]: json.dumps([m.get("overview"), m.get("comparisons"), m.get("worked_examples"),
                                                  m.get("summary"), m.get("diagrams")]) for m in content["modules"]}
    prepared = []
    for q in content["questions"]:
        if q.get("retired") is True:
            continue  # AC-03 (2026-11-08): a retired item is never served, so it is never acronym evidence
        rest = " ".join(q["options"] + [q["explanation"]] + q.get("option_explanations", []))
        full = q["prompt"] + " " + rest
        prepared.append((q, q["prompt"], q["options"][q["correct_answer"] - 1], rest, full, full.lower()))
    records = []
    for entry in inventory["entries"]:
        abbreviations, expansions = entry_patterns(entry)
        linked = set(entry.get("concept_ids", []))
        collision = entry["term"] in COLLISION_TERMS
        needles = _needles(entry)
        abbr_re = re.compile("|".join(f"(?:{p.pattern})" for p in abbreviations))
        exp_re = re.compile("|".join(f"(?:{p.pattern})" for p in expansions), re.I)
        abbr_needles = [entry["term"]] + [a for a in aliases(entry) if _pattern(a, True) in abbreviations
                                          or a.replace(" ", "").replace("-", "").isupper()]
        exp_needles = [n for n in needles]
        excluded = EVIDENCE_EXCLUSIONS.get(entry["entry_id"], {})

        def found(text: str, concept_id: str | None, low: str | None = None, confirmed: bool = False) -> bool:
            low = text.lower() if low is None else low
            if any(n in low for n in exp_needles) and exp_re.search(text):
                return True
            if not any(n in text for n in abbr_needles) or not abbr_re.search(text):
                return False
            return not collision or confirmed or (concept_id is not None and concept_id in linked)

        mentioned, taught, dedicated = set(), set(), set()
        for objective_id, concept in concepts:
            cid = concept["concept_id"]
            if cid in excluded:
                continue
            body, everything = lesson_text[cid]
            if found(everything, cid):
                mentioned.add(cid)
            if found(body, cid):
                taught.add(cid)
            if found(concept.get("name", ""), cid):
                dedicated.add(cid)
        for note in content.get("notes", []):
            # A note teaches a row only if it maps the row explicitly and its text names it.
            if entry["entry_id"] in note["acronym_ids"]:
                text = " ".join([note["title"], note["explanation"], note["when_to_use"]] + note["distinctions"])
                if _hits(text, abbreviations) or _hits(text, expansions):
                    mentioned.add(note["note_id"])
                    taught.add(note["note_id"])
        for objective_id, text in module_text.items():
            if not collision and found(text, None):
                mentioned.add(objective_id + " (module text)")
        applied, recall, mention_only, checks = [], [], [], []
        for q, stem, key, rest, full, full_low in prepared:
            cid = q["concept_id"]
            if q["question_id"] in excluded:
                continue
            # An explicit reviewed target confirms the intended sense of an overloaded abbreviation.
            ok = entry["entry_id"] in content.get("question_targets", {}).get(q["question_id"], [])
            if not any(n in full_low for n in needles) or not found(full, cid, full_low, ok):
                continue
            in_core = found(stem, cid, confirmed=ok) or found(key, cid, confirmed=ok)
            if not in_core and not found(rest, cid, confirmed=ok):
                continue
            if q.get("purpose") == "knowledge_check":
                checks.append(q["question_id"])
            elif in_core and RECALL_STEM.search(stem):
                recall.append(q["question_id"])
            elif in_core and evidence.applied_claim_level(q)[0] in {"application", "advanced"}:
                # CX-6 residual (review-codex-fixes.md): the "applied" gate feeds readiness, so it uses the shared
                # claim accessor: the item's reviewed evidence level, a label fallback capped by the text heuristic
                # (assessment_demand), never the scenario label alone (Phase 3 B6).
                applied.append(q["question_id"])
            elif in_core:
                recall.append(q["question_id"])  # direct (non-scenario) MCQ on the term
            else:
                mention_only.append(q["question_id"])
        pbqs = [p["pbq_id"] for p in content["pbqs"] if entry["entry_id"] in p.get("acronym_ids", [])]
        level = levels[entry["entry_id"]]
        records.append({
            "entry_id": entry["entry_id"], "term": entry["term"], "expansion": entry["expansion"],
            "disposition": entry["disposition"], "competency": level["competency"],
            "objectives": sorted({cid.split("-")[0] for cid in linked}),
            "concept_ids": sorted(linked),
            "lesson_mentions": sorted(mentioned), "taught_in": sorted(taught), "dedicated_concepts": sorted(dedicated),
            "applied_assessments": applied, "recall_assessments": recall,
            "mention_only_assessments": mention_only, "knowledge_checks": checks,
            "pbqs": pbqs, "pbq_skill_family": level["pbq_skill_family"], "pbq_exception": level["pbq_exception"],
            "sense_confirmation_required": collision,
            "status": gate(level["competency"], mentioned, taught, applied, recall, checks, pbqs),
            "needs_verification": entry["disposition"] in {"ambiguous", "unresolved"},
        })
    return records


def gate(level: str, mentioned, taught, applied, recall, checks, pbqs=()) -> str:
    """Coverage status for the required competency level.

    Apply level needs application evidence: an applied scenario MCQ or an interactive PBQ."""
    if not mentioned:
        return "gap_not_in_lessons"
    if level == "recognize":
        return "meets"
    if not taught:
        return "gap_mentioned_not_taught"
    if level == "explain":
        return "meets" if (applied or recall or checks) else "gap_not_assessed"
    if applied or pbqs:
        return "meets"
    return "gap_recall_only" if (recall or checks) else "gap_not_assessed"


def build_report(data_dir: Path = DATA) -> dict:
    """Report for the content on disk. Cached per process (content is static while running);
    the returned object is a fresh deep copy so callers may modify it."""
    import copy
    return copy.deepcopy(_build_report_cached(Path(data_dir)))


@functools.lru_cache(maxsize=4)
def _build_report_cached(data_dir: Path) -> dict:
    inventory = json.loads((data_dir / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
    competency = json.loads((data_dir / "sy0_701_acronym_competency.json").read_text(encoding="utf-8"))
    records = analyze(inventory, competency, load_static_content(data_dir))
    summary = {
        "inventoried": len(records),
        "mapped_to_objectives": sum(bool(r["objectives"]) for r in records),
        "mentioned_in_lessons": sum(bool(r["lesson_mentions"]) for r in records),
        "taught_conceptually": sum(bool(r["taught_in"]) for r in records),
        "applied_mcq_assessment": sum(bool(r["applied_assessments"]) for r in records),
        "pbq_family_assigned": sum(bool(r["pbq_skill_family"]) for r in records),
        "pbq_assessed": sum(bool(r["pbqs"]) for r in records),
        "needs_verification": sum(r["needs_verification"] for r in records),
        "by_competency": {},
        "by_status": {},
    }
    for r in records:
        summary["by_competency"][r["competency"]] = summary["by_competency"].get(r["competency"], 0) + 1
        summary["by_status"][r["status"]] = summary["by_status"].get(r["status"], 0) + 1
    return {"summary": summary, "entries": records}
