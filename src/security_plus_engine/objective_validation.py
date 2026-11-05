"""Structural and traceability checks, not natural-language content verification."""
import re


def validate_objectives(data: dict, coverage: dict) -> list[str]:
    """Return actionable errors without mutating input, including malformed fields."""
    errors = []
    concepts = {}
    objectives = {}
    lists = {}
    provenance = {}
    if not isinstance(data, dict) or not isinstance(coverage, dict):
        return ["Blueprint and coverage must be JSON objects."]
    reviewed = coverage.get("objectives", {})
    if not isinstance(reviewed, dict):
        return ["Coverage objectives must be a JSON object keyed by objective ID."]
    domains = data.get("domains")
    if not isinstance(domains, list):
        return ["Blueprint domains must be a JSON array."]
    source = coverage.get("source", {})
    if not isinstance(source, dict):
        errors.append("Coverage source must be a JSON object.")
        source = {}
    for domain in domains:
        if not isinstance(domain, dict) or not isinstance(domain.get("objectives"), list):
            errors.append("Each domain must contain an objectives array.")
            continue
        for objective in domain["objectives"]:
            if not isinstance(objective, dict) or not isinstance(objective.get("id"), str):
                errors.append("Each objective must be an object with a string ID.")
                continue
            oid = objective["id"]
            if oid in objectives:
                errors.append(f"{oid}: duplicate objective")
            objectives[oid] = objective
            rows = objective.get("concepts")
            if not isinstance(rows, list):
                errors.append(f"{oid}: concepts must be a JSON array")
                continue
            for concept in rows:
                if not isinstance(concept, dict) or not isinstance(concept.get("concept_id"), str):
                    errors.append(f"{oid}: each concept must have a string concept_id")
                    continue
                cid = concept["concept_id"]
                if cid in concepts:
                    errors.append(f"{cid}: duplicate concept")
                concepts[cid] = concept
                if not re.fullmatch(re.escape(oid) + r"-C\d{2,}", cid):
                    errors.append(f"{cid}: concept ID must belong to {oid}")
                for field in ("name", "category"):
                    if not isinstance(concept.get(field), str) or not concept[field].strip():
                        errors.append(f"{cid}: {field} must be a nonempty string")
                lists[cid] = {}
                for field in ("keywords", "question_types", "related_concepts"):
                    values = concept.get(field)
                    valid = isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)
                    if not valid:
                        errors.append(f"{cid}: {field} must be a JSON array of nonempty strings")
                        values = []
                    elif len(values) != len(set(values)):
                        errors.append(f"{cid}: duplicate {field}")
                    if field != "related_concepts" and valid and not values:
                        errors.append(f"{cid}: {field} must not be empty")
                    lists[cid][field] = values
                if set(lists[cid]["question_types"]) - {"MCQ", "scenario", "PBQ", "short_answer"}:
                    errors.append(f"{cid}: unsupported question type")
                p = concept.get("provenance")
                if not isinstance(p, dict):
                    if oid in reviewed:
                        errors.append(f"{cid}: provenance must be a JSON object with source and content-origin fields")
                    p = {}
                provenance[cid] = p
                if oid in reviewed:
                    if p.get("content_origin") not in ("generated", "existing_generated_audited"):
                        errors.append(f"{cid}: missing generated-content provenance")
                    if p.get("source_id") != source.get("id"):
                        errors.append(f"{cid}: unknown coverage source")
                    if p.get("independently_verified") is not False:
                        errors.append(f"{cid}: independent verification must not be implied")
                    if p.get("alignment") not in ("source_checked", "supplemental"):
                        errors.append(f"{cid}: missing source alignment status")
                    uncertainties = concept.get("uncertainties")
                    if not isinstance(uncertainties, list) or any(not isinstance(v, str) or not v.strip() for v in uncertainties):
                        errors.append(f"{cid}: uncertainties must be an array of nonempty strings (empty array allowed)")
    for cid, concept in concepts.items():
        if cid.split("-C")[0] not in reviewed:
            continue
        notes = concept.get("relationship_notes", {})
        related_ids = lists[cid]["related_concepts"]
        if not isinstance(notes, dict) or any(
            target not in related_ids or not isinstance(note, str) or not note.strip()
            for target, note in notes.items()
        ):
            errors.append(f"{cid}: relationship_notes must explain existing related IDs")
        for related in related_ids:
            if related == cid or related not in concepts:
                errors.append(f"{cid}: invalid related concept {related}")
    for oid, expected in reviewed.items():
        if not isinstance(expected, dict) or not isinstance(expected.get("topics"), dict):
            errors.append(f"{oid}: coverage must contain a topics object")
            continue
        if expected.get("review_status") != "agent_source_checked" or expected.get("independently_verified") is not False:
            errors.append(f"{oid}: review status must distinguish agent review from independent verification")
        if type(expected.get("pdf_page")) is not int or not 4 <= expected["pdf_page"] <= 16:
            errors.append(f"{oid}: invalid source page")
        if oid not in objectives:
            errors.append(f"{oid}: missing objective")
            continue
        if not objectives[oid].get("concepts"):
            errors.append(f"{oid}: empty concept map")
        for topic, ids in expected["topics"].items():
            if not isinstance(ids, list) or not ids or any(not isinstance(cid, str) for cid in ids):
                errors.append(f"{oid}: uncovered or malformed source topic {topic}")
                continue
            for cid in ids:
                if cid not in concepts or not cid.startswith(oid + "-"):
                    errors.append(f"{oid}: {topic}: invalid coverage target {cid}")
                elif not isinstance(provenance[cid].get("source_topics"), list) or topic not in provenance[cid]["source_topics"]:
                    errors.append(f"{cid}: missing source trace for {topic}")
        for cid, p in provenance.items():
            if not cid.startswith(oid + "-") or p.get("alignment") != "source_checked":
                continue
            refs = p.get("source_topics")
            if not isinstance(refs, list) or not refs or any(
                not isinstance(ref, str) or cid not in expected["topics"].get(ref, []) for ref in refs
            ):
                errors.append(f"{cid}: source-checked claim has no coverage evidence")
    return errors
