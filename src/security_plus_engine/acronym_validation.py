"""Validate inventory transcription/links, separately from technical correctness."""


def validate_acronyms(inventory: dict, valid_concept_ids: set[str], source_rows: list[dict] | None = None) -> list[str]:
    errors = []
    entries = inventory.get("entries", [])
    seen_ids, seen_rows = set(), set()
    source = inventory.get("source", {})
    for entry in entries:
        eid = entry.get("entry_id", "?")
        if eid in seen_ids:
            errors.append(f"{eid}: duplicate inventory ID")
        seen_ids.add(eid)
        for field in ("term", "expansion", "rationale"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                errors.append(f"{eid}: {field} must be a nonempty string")
        disposition = entry.get("disposition")
        if disposition not in {"mapped", "supplemental", "ambiguous", "unresolved"}:
            errors.append(f"{eid}: invalid disposition {disposition!r}")
        ids = entry.get("concept_ids")
        if not isinstance(ids, list) or any(not isinstance(cid, str) or cid not in valid_concept_ids for cid in ids):
            errors.append(f"{eid}: concept_ids must reference existing concepts")
        elif len(ids) != len(set(ids)):
            errors.append(f"{eid}: duplicate concept links")
        elif disposition in {"mapped", "supplemental"} and not ids:
            errors.append(f"{eid}: {disposition} entry needs a defensible concept link")
        if entry.get("independently_verified") is not False:
            errors.append(f"{eid}: generated assignment must not imply independent verification")
        reference = entry.get("source_reference", {})
        row_number = reference.get("transcription_row")
        if reference.get("source_id") != source.get("id") or reference.get("section") != "Acronym List":
            errors.append(f"{eid}: missing appendix source reference")
        if type(row_number) is not int or row_number < 1:
            errors.append(f"{eid}: invalid transcription row")
            continue
        if row_number in seen_rows:
            errors.append(f"{eid}: duplicate transcription row {row_number}")
        seen_rows.add(row_number)
        if source_rows is not None:
            if row_number > len(source_rows):
                errors.append(f"{eid}: row outside source transcription")
                continue
            original = source_rows[row_number - 1]
            if (entry.get("term"), entry.get("expansion"), reference.get("pdf_page")) != (
                original["term"], original["expansion"], int(original["pdf_page"])
            ):
                errors.append(f"{eid}: term/expansion/page differs from source row {row_number}")
    if source_rows is not None and seen_rows != set(range(1, len(source_rows) + 1)):
        errors.append("Appendix inventory does not account for every source transcription row")
    return errors
