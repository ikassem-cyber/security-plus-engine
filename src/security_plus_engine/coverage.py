"""Official-item coverage: mapped, taught, assessed, reviewed and evidence.

These are separate dimensions and are never collapsed into one score:
- mapped:   identity link from an official item to blueprint concepts. A grouping
            heading is mapped through its children; a substantive heading with
            no concept of its own is NOT mapped (mapping_basis missing_concept)
- taught:   every linked concept has a lesson section
- assessed: every linked concept has at least one assessment question (immediate
            knowledge checks are counted separately and never count as assessment)
- reviewed: lowest review status of the lesson module and questions involved
- evidence: computed only from local history at run time; never written anywhere

Passing these checks does not prove technical correctness or exam readiness.
"""
import csv
import hashlib
import json
from pathlib import Path

from security_plus_engine import curriculum

DATA = Path(__file__).resolve().parent / "data"
MATRIX_PATH = DATA / "sy0_701_official_items.json"
ROOT = Path(__file__).resolve().parents[2]
REVIEW_ORDER = ("agent_draft", "independent_agent_reviewed", "human_verified")
MAPPING_BASES = {"crosswalk", "manual", "children", "missing_concept"}
HEADING_ROLES = {"grouping", "substantive"}
MATCH_TYPES = {"acronym", "expansion", "appendix_only"}


def load_matrix(path=MATRIX_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def effective_concepts(items):
    """Concepts per item, where headings without direct links inherit their descendants'."""
    result = {}
    for index, item in enumerate(items):
        ids = set(_ids(item))
        if item.get("kind") == "heading" and not ids:
            for child in items[index + 1:]:
                if child.get("objective_id") != item.get("objective_id") or child.get("level", 0) <= item.get("level", 0):
                    break
                ids |= set(_ids(child))
        result[item.get("item_id")] = ids
    return result


def _ids(item):
    """concept_ids if well formed; malformed values are reported by validate_matrix, not raised."""
    ids = item.get("concept_ids")
    return ids if isinstance(ids, list) and all(isinstance(c, str) for c in ids) else []


def _has_children(items, index):
    return index + 1 < len(items) and items[index + 1].get("objective_id") == items[index].get("objective_id") \
        and items[index + 1].get("level", 0) > items[index].get("level", 0)


def validate_matrix(matrix, blueprint, inventory=None, transcription_path=None):
    """Structural and traceability errors. Does not judge meaning."""
    errors = []
    items = matrix.get("items", [])
    seen = set()
    concepts_by_objective = {oid: set(o["concepts"]) for oid, o in blueprint.items()}
    numbering = {}
    for index, item in enumerate(items):
        iid, oid = item.get("item_id"), item.get("objective_id")
        if iid in seen:
            errors.append(f"{iid}: duplicate item ID")
        seen.add(iid)
        if oid not in blueprint:
            errors.append(f"{iid}: unknown objective {oid}")
            continue
        numbering[oid] = numbering.get(oid, 0) + 1
        if iid != f"{oid}-T{numbering[oid]:02d}":
            errors.append(f"{iid}: IDs must be sequential within the objective")
        expected_kind = "heading" if _has_children(items, index) else "leaf"
        if item.get("kind") != expected_kind:
            errors.append(f"{iid}: kind must be {expected_kind} (derived from whether the next item is a child)")
        role = item.get("heading_role")
        if expected_kind == "heading" and role not in HEADING_ROLES:
            errors.append(f"{iid}: heading_role must be one of {sorted(HEADING_ROLES)}")
        if expected_kind == "leaf" and "heading_role" in item:
            errors.append(f"{iid}: leaves have no heading_role")
        ids = item.get("concept_ids")
        if not isinstance(ids, list) or not all(isinstance(c, str) for c in ids):
            errors.append(f"{iid}: concept_ids must be a list of IDs")
            continue
        if len(ids) != len(set(ids)):
            errors.append(f"{iid}: duplicate concept_ids")
        basis = item.get("mapping_basis")
        if basis not in MAPPING_BASES:
            errors.append(f"{iid}: mapping_basis must be one of {sorted(MAPPING_BASES)} (unmapped items are not allowed)")
        if basis == "children" and (expected_kind != "heading" or role != "grouping" or ids):
            errors.append(f"{iid}: only grouping headings without direct links may rely on children")
        if basis == "missing_concept" and (role != "substantive" or ids):
            errors.append(f"{iid}: missing_concept is only for substantive headings with no concept_ids")
        if role == "substantive" and not ids and basis != "missing_concept":
            errors.append(f"{iid}: a substantive heading without its own concept must be recorded as missing_concept")
        if basis in ("crosswalk", "manual") and not item.get("concept_ids"):
            errors.append(f"{iid}: {basis} mapping must list concept IDs")
        if basis == "manual" and not str(item.get("mapping_note", "")).strip():
            errors.append(f"{iid}: manual mapping needs a mapping_note")
        for cid in item.get("concept_ids", []):
            if cid not in concepts_by_objective[oid]:
                errors.append(f"{iid}: concept {cid} does not belong to objective {oid}")
    missing_objectives = sorted(set(blueprint) - set(numbering))
    if missing_objectives:
        errors.append(f"objectives with no official items: {missing_objectives}")
    for iid, ids in effective_concepts(items).items():
        if not ids:
            errors.append(f"{iid}: not mapped directly or through children")
    if transcription_path is not None:
        path = Path(transcription_path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != matrix["source"]["transcription_sha256"]:
            errors.append("transcription checksum differs from the matrix; rebuild with tools/build_coverage_matrix.py")
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        if len(rows) != len(items):
            errors.append(f"matrix has {len(items)} items but transcription has {len(rows)}")
        for row, item in zip(rows, items):
            if (row["objective_id"], int(row["level"]), int(row["page"]), row["path"], row["text"]) != \
                    (item.get("objective_id"), item.get("level"), item.get("page"), item.get("path"), item.get("text")):
                errors.append(f"{item['item_id']}: differs from transcription row {row['objective_id']} {row['item_no']}")
    if inventory is not None:
        entries = {e["entry_id"]: e for e in inventory["entries"]}
        rows = matrix.get("acronyms", [])
        if sorted(r["entry_id"] for r in rows) != sorted(entries):
            errors.append("acronym links must account for every appendix row exactly once")
        for row in rows:
            entry = entries.get(row["entry_id"])
            if entry is None:
                continue
            if row["term"] != entry["term"] or row["disposition"] != entry["disposition"]:
                errors.append(f"{row['entry_id']}: term/disposition out of date with the acronym inventory")
            if row["objective_text_match"] not in MATCH_TYPES:
                errors.append(f"{row['entry_id']}: invalid objective_text_match")
            if (row["objective_text_match"] == "appendix_only") != (not row["item_ids"]):
                errors.append(f"{row['entry_id']}: item_ids must be listed exactly when the term is used in objective text")
            for iid in row["item_ids"]:
                if iid not in seen:
                    errors.append(f"{row['entry_id']}: unknown item {iid}")
    return errors


def _teaching_index(questions, directory=curriculum.CURRICULUM_DIRECTORY):
    """Only modules that pass validation can count as teaching anything."""
    taught, module_status = {}, {}
    blueprint = curriculum.load_blueprint()
    for entry in curriculum.load_index(directory)["modules"]:
        module = curriculum.load_module(entry["objective_id"], directory)
        problems = curriculum.validate_module(module, blueprint, questions)
        if problems:
            raise ValueError(f"lesson module {entry['objective_id']} failed validation, so coverage cannot be reported: "
                             + "; ".join(problems[:5]))
        for section in module["concepts"]:
            taught[section["concept_id"]] = module["objective_id"]
        module_status[module["objective_id"]] = module["module_status"]
    assessed, checks = {}, {}
    for question in questions:
        status = getattr(question, "content_review", {}).get("status")
        target = checks if getattr(question, "purpose", "assessment") == "knowledge_check" else assessed
        target.setdefault(question.concept_id, []).append(status)
    return taught, module_status, assessed, checks


def item_status(matrix, questions, history=None, now=None, directory=curriculum.CURRICULUM_DIRECTORY, *,
                context=None):
    """Per-item report rows. `history` is read only; evidence is never stored. With `history`, an
    evidence.EvidenceContext is REQUIRED (CDX3-01): "evidence_supported" uses the shared rule and full exposure."""
    taught, module_status, assessed, checks = _teaching_index(questions, directory)
    evidence = {}
    if history is not None:
        from security_plus_engine import evidence as shared
        from security_plus_engine.learning import learning_state, unreviewed_question_ids
        context = shared.require_context(context, "coverage.item_status with history")
        all_ids = {cid for i in matrix["items"] for cid in i["concept_ids"]} | set(assessed)
        evidence = learning_state(history, all_ids, now=now or context.now,
                                  unreviewed_ids=unreviewed_question_ids(questions), context=context)
    rows = []
    effective = effective_concepts(matrix["items"])
    for item in matrix["items"]:
        missing_own = item["mapping_basis"] == "missing_concept"
        # A substantive heading has nothing of its own to teach or assess until it gets a concept.
        ids = set() if missing_own else effective[item["item_id"]]
        is_taught = bool(ids) and all(cid in taught for cid in ids)
        counts = {cid: len(assessed.get(cid, [])) for cid in ids}
        is_assessed = bool(ids) and all(counts.values())
        statuses = [module_status[taught[cid]] for cid in ids if cid in taught]
        # Questions predating review tracking count as unreviewed drafts for this purpose.
        statuses += [s or "agent_draft" for cid in ids for s in assessed.get(cid, [])]
        reviewed = None
        if is_taught and is_assessed:
            reviewed = min(statuses, key=REVIEW_ORDER.index)
        supported = [cid for cid in ids if evidence.get(cid, {}).get("status") == "supported"]
        rows.append({
            "item_id": item["item_id"],
            "objective_id": item["objective_id"],
            "text": item["text"],
            "mapped": bool(ids),
            "missing_concept": missing_own,
            "taught": is_taught,
            "assessed": is_assessed,
            "question_count": sum(counts.values()),
            "knowledge_check_count": sum(len(checks.get(cid, [])) for cid in ids),
            "reviewed": reviewed,
            "evidence_supported": None if history is None else (bool(ids) and len(supported) == len(ids)),
        })
    return rows


def summarize(rows):
    """Counts per objective; each dimension counted separately."""
    summary = {}
    for row in rows:
        s = summary.setdefault(row["objective_id"], {"items": 0, "mapped": 0, "missing_concept": 0, "taught": 0, "assessed": 0,
                                                     "reviewed_L3_or_better": 0, "evidence_supported": 0})
        s["items"] += 1
        s["missing_concept"] += row["missing_concept"]
        s["mapped"] += row["mapped"]
        s["taught"] += row["taught"]
        s["assessed"] += row["assessed"]
        s["reviewed_L3_or_better"] += row["reviewed"] in ("independent_agent_reviewed", "human_verified")
        s["evidence_supported"] += bool(row["evidence_supported"])
    return summary


def render_report(rows, objective=None, include_evidence=False):
    summary = summarize(rows)
    columns = ["items", "mapped", "missing_concept", "taught", "assessed", "reviewed_L3_or_better"] + (["evidence_supported"] if include_evidence else [])
    header = "Objective | " + " | ".join(columns)
    lines = ["Official SY0-701 v5.0 items (agent transcription; not human-verified).",
             "Dimensions are independent: mapped is not taught, taught is not assessed, reviewed is not verified,",
             "and 'supported' evidence is a study heuristic, not proof of mastery.",
             "missing_concept = a testable heading with no concept of its own yet (not mapped, not taught).",
             "taught/assessed/question counts are per linked concept: items sharing a concept share its questions.",
             "assessed counts assessment questions only; immediate knowledge checks are listed separately.",
             "reviewed_L3_or_better = taught and assessed, and every lesson/question involved was reviewed by an",
             "independent AI agent (L3) or a human expert (L4). L3 is not human verification.", "", header]
    totals = {c: 0 for c in columns}
    for oid, s in summary.items():
        if objective and oid != objective:
            continue
        lines.append(f"{oid} | " + " | ".join(str(s[c]) for c in columns))
        for c in columns:
            totals[c] += s[c]
    lines.append("Total | " + " | ".join(str(totals[c]) for c in columns))
    if objective:
        lines += ["", f"Items in {objective}:"]
        for row in rows:
            if row["objective_id"] != objective:
                continue
            flags = ["NO CONCEPT YET"] if row["missing_concept"] else [name for name in ("taught", "assessed") if row[name]]
            review = row["reviewed"] or "-"
            extra = f", evidence {'supported' if row['evidence_supported'] else 'learning/none'}" if include_evidence else ""
            lines.append(f"  {row['item_id']} {row['text']}: {', '.join(flags) or 'mapped only'}; "
                         f"{row['question_count']} assessment question(s), {row['knowledge_check_count']} knowledge check(s); "
                         f"review {review}{extra}")
    return "\n".join(lines)
