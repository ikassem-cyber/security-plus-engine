"""Lesson modules: loading, validation, text rendering and practice exercises.

Validation is structural and traceability-based. It cannot prove that lesson
prose is technically correct; review status records what review happened.
"""
from functools import lru_cache
import json
from pathlib import Path
import textwrap

DATA_DIRECTORY = Path(__file__).resolve().parent / "data"
CURRICULUM_DIRECTORY = DATA_DIRECTORY / "curriculum"
OBJECTIVES_PATH = DATA_DIRECTORY / "sy0_701_objectives.json"

SCHEMA_VERSION = 1
MODULE_STATUSES = ("agent_draft", "independent_agent_reviewed", "human_verified")
REVIEW_TYPES = ("agent_self_review", "independent_agent_review", "human_sme_review")
STATUS_REQUIRES_REVIEW = {
    "independent_agent_reviewed": "independent_agent_review",
    "human_verified": "human_sme_review",
}
SOURCE_AUTHORITIES = ("official_objective", "primary_technical_reference", "supplemental_reference")
CONCEPT_TEXT_FIELDS = ("definition", "explanation")
CONCEPT_LIST_FIELDS = ("examples", "misconceptions", "exam_cues", "source_refs")
MINIMUM_EXAMPLES = 2
MINIMUM_QUESTIONS_PER_CONCEPT = 2
# How a concept definition is supported. "official_term_only" means the official
# objectives name the term but no fetched primary source defines it.
DEFINITION_BASES = ("primary_source", "official_term_only")
OFFICIAL_TERM_NOTE = ("this definition is written from common usage; the official objectives "
                      "name the term but do not define it.")
SUPPLEMENTAL_NOTE = ("this definition is written from common usage; this is a supplemental topic "
                     "that the official objectives do not name.")


@lru_cache(maxsize=1)
def _official_concept_ids():
    """Concept IDs mapped to at least one official objective item (data/sy0_701_official_items.json)."""
    matrix = json.loads((DATA_DIRECTORY / "sy0_701_official_items.json").read_text(encoding="utf-8"))
    return frozenset(cid for item in matrix["items"] for cid in item.get("concept_ids", []))


def definition_note(concept):
    """The learner-facing caveat for an agent-written definition, or None for a sourced one.

    Supplemental concepts (not mapped to any official item) must not be described as official terms.
    """
    if concept.get("definition_basis") != "official_term_only":
        return None
    official = concept.get("concept_id") in _official_concept_ids()
    return OFFICIAL_TERM_NOTE if official else SUPPLEMENTAL_NOTE
MODULE_FIELDS = {
    "schema_version", "objective_id", "title", "module_status", "independently_verified",
    "estimated_minutes", "learning_outcomes", "prerequisites", "overview", "overview_source_refs",
    "diagrams", "concepts", "comparisons", "worked_examples", "exercises", "check_questions",
    "summary", "caveats", "sources", "review", "scope", "sections",
}
MIN_CHECKS_PER_SECTION, MAX_CHECKS_PER_SECTION = 2, 5
SCOPE_STATUSES = ("complete", "partial")
EXERCISE_TYPES = {"two_axis_classification": (2,), "classification": (1, 2)}
CONCEPT_FIELDS = {"concept_id", "name", "definition", "definition_basis", "explanation", "examples",
                  "misconceptions", "exam_cues", "source_refs"}


class LessonNotFound(KeyError):
    """No lesson module is listed for the requested objective."""


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _text_list(value, minimum=1):
    return isinstance(value, list) and len(value) >= minimum and all(_text(v) for v in value)


def load_blueprint(path=OBJECTIVES_PATH):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    objectives = {}
    for domain in data["domains"]:
        for objective in domain["objectives"]:
            objectives[objective["id"]] = {
                "domain": domain["id"],
                "title": objective["title"],
                "concepts": {c["concept_id"]: c["name"] for c in objective["concepts"]},
                # Retired legacy concepts (replaced_by set) keep their IDs and history but are not taught.
                "retired": {c["concept_id"]: c["replaced_by"] for c in objective["concepts"] if c.get("replaced_by")},
            }
    return objectives


def load_index(directory=CURRICULUM_DIRECTORY):
    return json.loads((Path(directory) / "index.json").read_text(encoding="utf-8"))


def _module_path(directory, file_name):
    """Resolve an index entry, refusing paths outside the curriculum directory."""
    base = Path(directory).resolve()
    path = (base / str(file_name)).resolve()
    if path.parent != base or path.suffix != ".json":
        raise ValueError(f"module file must be a .json file directly inside {base}: {file_name!r}")
    return path


def load_module(objective_id, directory=CURRICULUM_DIRECTORY):
    index = load_index(directory)
    entry = next((m for m in index["modules"] if m["objective_id"] == objective_id), None)
    if entry is None:
        raise LessonNotFound(f"No lesson module exists yet for objective {objective_id}.")
    return json.loads(_module_path(directory, entry["file"]).read_text(encoding="utf-8"))


def validate_module(module, blueprint, questions):
    """Return actionable errors for one module. `questions` is the loaded bank."""
    errors = []
    if not isinstance(module, dict):
        return ["Module must be a JSON object."]
    oid = module.get("objective_id")
    where = f"module {oid}"
    if module.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"{where}: schema_version must be {SCHEMA_VERSION}")
    objective = blueprint.get(oid)
    if objective is None:
        return errors + [f"{where}: unknown objective"]
    unknown = sorted(set(module) - MODULE_FIELDS)
    if unknown:
        errors.append(f"{where}: unknown module fields {unknown}")
    if module.get("title") != objective["title"]:
        errors.append(f"{where}: title must match the blueprint objective title")
    for field in ("overview", "estimated_minutes"):
        if field not in module:
            errors.append(f"{where}: missing {field}")
    if type(module.get("estimated_minutes")) is not int or module.get("estimated_minutes", 0) <= 0:
        errors.append(f"{where}: estimated_minutes must be a positive integer")
    for field in ("overview",):
        if not _text(module.get(field)):
            errors.append(f"{where}: {field} must be nonempty text")
    for field in ("learning_outcomes", "summary", "caveats"):
        if not _text_list(module.get(field)):
            errors.append(f"{where}: {field} must be a nonempty list of text")

    prerequisites = module.get("prerequisites")
    if not isinstance(prerequisites, dict) or not isinstance(prerequisites.get("objectives"), list) \
            or not _text_list(prerequisites.get("knowledge", []), minimum=0):
        errors.append(f"{where}: prerequisites must have objectives and knowledge lists")
    else:
        for required in prerequisites["objectives"]:
            if required not in blueprint or required == oid:
                errors.append(f"{where}: invalid prerequisite objective {required!r}")

    sources = module.get("sources")
    source_ids = set()
    if not isinstance(sources, list) or not sources:
        errors.append(f"{where}: sources must be a nonempty list")
        sources = []
    for source in sources:
        if not isinstance(source, dict) or not _text(source.get("id")):
            errors.append(f"{where}: each source needs an id")
            continue
        if source["id"] in source_ids:
            errors.append(f"{where}: duplicate source {source['id']}")
        source_ids.add(source["id"])
        for field in ("title", "url", "used_for", "retrieved_on"):
            if not _text(source.get(field)):
                errors.append(f"{where}: source {source['id']} missing {field}")
        if source.get("authority") not in SOURCE_AUTHORITIES:
            errors.append(f"{where}: source {source['id']} has invalid authority")
        if _text(source.get("url")) and not source["url"].startswith("https://"):
            errors.append(f"{where}: source {source['id']} url must use https")
    if not any(isinstance(s, dict) and s.get("authority") == "official_objective" for s in sources):
        errors.append(f"{where}: at least one official_objective source is required")

    def check_refs(refs, context):
        for ref in refs if isinstance(refs, list) else []:
            if ref not in source_ids:
                errors.append(f"{where}: {context} cites unknown source {ref!r}")

    if not _text_list(module.get("overview_source_refs")):
        errors.append(f"{where}: overview_source_refs must cite at least one source")
    check_refs(module.get("overview_source_refs"), "overview")

    all_concepts = {cid for o in blueprint.values() for cid in o["concepts"]}
    covered = []
    sections = module.get("concepts")
    if not isinstance(sections, list):
        errors.append(f"{where}: concepts must be a list")
        sections = []
    for section in sections:
        cid = section.get("concept_id") if isinstance(section, dict) else None
        if cid not in objective["concepts"]:
            errors.append(f"{where}: concept section {cid!r} is not a concept of objective {oid}")
            continue
        covered.append(cid)
        unknown = sorted(set(section) - CONCEPT_FIELDS)
        if unknown:
            errors.append(f"{where}: {cid} has unknown fields {unknown}")
        if section.get("definition_basis") not in DEFINITION_BASES:
            errors.append(f"{where}: {cid} definition_basis must be one of {DEFINITION_BASES}")
        elif section["definition_basis"] == "primary_source" and not any(
                s.get("authority") == "primary_technical_reference" and s.get("id") in section.get("source_refs", [])
                for s in sources if isinstance(s, dict)):
            errors.append(f"{where}: {cid} claims a primary_source definition but cites no primary technical reference")
        if section.get("name") != objective["concepts"][cid]:
            errors.append(f"{where}: {cid} name must match the blueprint name")
        for field in CONCEPT_TEXT_FIELDS:
            if not _text(section.get(field)):
                errors.append(f"{where}: {cid} {field} must be nonempty text")
        for field in CONCEPT_LIST_FIELDS:
            minimum = MINIMUM_EXAMPLES if field == "examples" else 1
            if not _text_list(section.get(field), minimum):
                errors.append(f"{where}: {cid} {field} needs at least {minimum} nonempty item(s)")
        check_refs(section.get("source_refs"), cid)
    scope = module.get("scope")
    retired = set(objective.get("retired", {}))
    in_scope = set(objective["concepts"]) - retired
    if retired & set(covered):
        errors.append(f"{where}: retired concepts cannot be taught (use their replacement): {sorted(retired & set(covered))}")
    if not isinstance(scope, dict) or scope.get("status") not in SCOPE_STATUSES:
        errors.append(f"{where}: scope.status must be one of {SCOPE_STATUSES}")
    elif scope["status"] == "partial":
        # A partial module must say exactly which concepts are deferred and to which batch.
        planned = scope.get("planned_batches")
        well_formed = isinstance(planned, list) and planned and all(
            isinstance(b, dict) and _text(b.get("name")) and _text_list(b.get("concept_ids")) for b in planned)
        deferred = [cid for batch in planned for cid in batch["concept_ids"]] if well_formed else None
        if not deferred:
            errors.append(f"{where}: a partial scope needs planned_batches with names and concept_ids")
        else:
            in_scope = set(objective["concepts"]) - retired - set(deferred)
            if not set(deferred) <= set(objective["concepts"]) or len(deferred) != len(set(deferred)):
                errors.append(f"{where}: planned concepts must be distinct concepts of objective {oid}")
            if set(deferred) & set(covered):
                errors.append(f"{where}: concepts cannot be both taught and planned: {sorted(set(deferred) & set(covered))}")
    elif "planned_batches" in scope:
        errors.append(f"{where}: a complete scope cannot list planned_batches")
    missing = sorted(in_scope - set(covered))
    if missing:
        errors.append(f"{where}: concepts without lesson sections: {missing}")
    duplicates = sorted({cid for cid in covered if covered.count(cid) > 1})
    if duplicates:
        errors.append(f"{where}: concepts covered more than once: {duplicates}")

    comparisons = module.get("comparisons")
    if not isinstance(comparisons, list) or not comparisons:
        errors.append(f"{where}: at least one comparison is required")
        comparisons = []
    for comparison in comparisons:
        if not isinstance(comparison, dict) or not _text(comparison.get("title")) \
                or not _text_list(comparison.get("points")):
            errors.append(f"{where}: comparisons need a title and points")
            continue
        concept_ids = comparison.get("concept_ids", [])
        if not isinstance(concept_ids, list) or not all(isinstance(c, str) for c in concept_ids):
            errors.append(f"{where}: comparison {comparison['title']!r} concept_ids must be a list of IDs")
            continue
        for cid in concept_ids:
            if cid not in all_concepts:
                errors.append(f"{where}: comparison {comparison['title']!r} has unknown concept {cid}")

    diagrams = module.get("diagrams")
    if not isinstance(diagrams, list) or not diagrams:
        errors.append(f"{where}: at least one diagram is required")
        diagrams = []
    for diagram in diagrams:
        if not isinstance(diagram, dict) or not all(_text(diagram.get(f)) for f in ("title", "text", "text_alternative")):
            errors.append(f"{where}: diagrams need title, text and text_alternative")

    worked = module.get("worked_examples")
    if not isinstance(worked, list) or not worked or not all(
            isinstance(w, dict) and _text(w.get("scenario")) and _text(w.get("analysis")) for w in worked):
        errors.append(f"{where}: worked_examples need scenario and analysis")

    exercises = module.get("exercises")
    if not isinstance(exercises, list) or not exercises:
        errors.append(f"{where}: at least one exercise is required")
        exercises = []
    taught_names = {cid: objective["concepts"][cid] for cid in covered}
    exercise_ids = [e.get("id") for e in exercises if isinstance(e, dict)]
    if len(exercise_ids) != len(set(exercise_ids)):
        errors.append(f"{where}: exercise IDs must be unique")
    for exercise in exercises:
        errors.extend(f"{where}: {e}" for e in validate_exercise(exercise, taught_names))
    if isinstance(scope, dict) and isinstance(scope.get("planned_batches"), list):
        for batch in scope["planned_batches"]:
            names = batch.get("concept_names") if isinstance(batch, dict) else None
            if names is not None and names != [objective["concepts"].get(c) for c in batch.get("concept_ids", [])]:
                errors.append(f"{where}: planned batch {batch.get('name')!r} concept_names must match blueprint names in order")

    by_id = {q.question_id: q for q in questions}
    errors.extend(f"{where}: {e}" for e in validate_sections(
        module.get("sections"), covered, oid, by_id, module.get("check_questions"),
        {d.get("title") for d in module.get("diagrams", []) if isinstance(d, dict)}))
    check_ids = module.get("check_questions")
    if not isinstance(check_ids, list) or not check_ids:
        errors.append(f"{where}: check_questions must list question IDs")
        check_ids = []
    per_concept = {cid: 0 for cid in objective["concepts"] if cid in covered}
    for qid in check_ids:
        question = by_id.get(qid)
        if question is None:
            errors.append(f"{where}: unknown check question {qid}")
        elif question.objective_id != oid:
            errors.append(f"{where}: check question {qid} belongs to objective {question.objective_id}")
        elif getattr(question, "purpose", "assessment") != "assessment":
            errors.append(f"{where}: check question {qid} is a knowledge check; assessments must use unseen assessment questions")
        elif getattr(question, "retired", False) is True:  # O-3 support: retired items are never served
            errors.append(f"{where}: check question {qid} is retired; list its replacement instead")
        elif question.concept_id not in per_concept:
            errors.append(f"{where}: check question {qid} targets {question.concept_id}, which this module does not teach yet")
        else:
            per_concept[question.concept_id] += 1
    if len(check_ids) != len(set(check_ids)):
        errors.append(f"{where}: duplicate check questions")
    thin = sorted(cid for cid, count in per_concept.items() if count < MINIMUM_QUESTIONS_PER_CONCEPT)
    if thin:
        errors.append(f"{where}: concepts with fewer than {MINIMUM_QUESTIONS_PER_CONCEPT} check questions: {thin}")

    errors.extend(f"{where}: {e}" for e in validate_review(module))
    sourcing_caveats = " ".join(c.lower() for c in module.get("caveats", [])
                                if isinstance(c, str) and "primary definitional source" in c)
    for section in sections:
        if isinstance(section, dict) and section.get("definition_basis") == "official_term_only":
            term = str(section.get("name", "")).lower().removesuffix(" controls")
            if term not in sourcing_caveats:
                errors.append(f"{where}: {section.get('concept_id')} has an official_term_only definition; "
                              f"a caveat mentioning 'primary definitional source' must name {term!r}")
    return errors


def validate_sections(sections, taught, objective_id, by_id, check_questions, diagram_titles=()):
    """Short lesson sections, each followed by 2-5 immediate knowledge checks.

    Every taught concept is in exactly one section and gets at least one immediate check.
    Knowledge checks are never reused across sections or as assessment questions.
    """
    errors = []
    if not isinstance(sections, list) or not sections:
        return ["sections must be a nonempty list"]
    seen_ids, seen_concepts, seen_checks = set(), [], []
    assessment = {q for q in check_questions if isinstance(q, str)} if isinstance(check_questions, list) else set()
    for section in sections:
        if not isinstance(section, dict) or not _text(section.get("id")) or not _text(section.get("title")):
            errors.append("each section needs an id and a title")
            continue
        sid = section["id"]
        if sid in seen_ids:
            errors.append(f"duplicate section id {sid}")
        seen_ids.add(sid)
        concepts, checks = section.get("concept_ids"), section.get("knowledge_checks")
        if not _text_list(concepts) or not isinstance(checks, list) or not all(isinstance(c, str) for c in checks):
            errors.append(f"section {sid}: needs concept_ids and knowledge_checks lists")
            continue
        seen_concepts += concepts
        if not MIN_CHECKS_PER_SECTION <= len(checks) <= MAX_CHECKS_PER_SECTION:
            errors.append(f"section {sid}: needs {MIN_CHECKS_PER_SECTION}-{MAX_CHECKS_PER_SECTION} knowledge checks, has {len(checks)}")
        checked = set()
        for qid in checks:
            seen_checks.append(qid)
            question = by_id.get(qid)
            if question is None:
                errors.append(f"section {sid}: unknown knowledge check {qid}")
            elif getattr(question, "purpose", "assessment") != "knowledge_check":
                errors.append(f"section {sid}: {qid} is not a knowledge_check question")
            elif getattr(question, "retired", False) is True:  # O-3 support: retired items are never served
                errors.append(f"section {sid}: knowledge check {qid} is retired; list its replacement instead")
            elif question.objective_id != objective_id or question.concept_id not in concepts:
                errors.append(f"section {sid}: {qid} targets {question.concept_id}, outside this section")
            else:
                checked.add(question.concept_id)
            if qid in assessment:
                errors.append(f"section {sid}: {qid} is also an assessment question")
        shown = section.get("diagram_titles", [])
        if not isinstance(shown, list) or any(t not in diagram_titles for t in shown):
            errors.append(f"section {sid}: diagram_titles must name diagrams in this module")
        unchecked = [c for c in concepts if c not in checked]
        if unchecked:
            errors.append(f"section {sid}: concepts without an immediate knowledge check: {unchecked}")
    duplicates = sorted({c for c in seen_concepts if seen_concepts.count(c) > 1})
    if duplicates:
        errors.append(f"concepts in more than one section: {duplicates}")
    if set(seen_concepts) != set(taught):
        errors.append(f"sections must cover exactly the taught concepts; missing {sorted(set(taught) - set(seen_concepts))}, "
                      f"extra {sorted(set(seen_concepts) - set(taught))}")
    reused = sorted({q for q in seen_checks if seen_checks.count(q) > 1})
    if reused:
        errors.append(f"knowledge checks used in more than one section: {reused}")
    return errors


def validate_review(module):
    errors = []
    status = module.get("module_status")
    if status not in MODULE_STATUSES:
        return [f"module_status must be one of {MODULE_STATUSES}"]
    review = module.get("review")
    if not isinstance(review, dict) or not _text(review.get("content_origin")) or not isinstance(review.get("reviews"), list):
        return ["review must record content_origin and a reviews list"]
    kinds = []
    for record in review["reviews"]:
        if not isinstance(record, dict) or record.get("type") not in REVIEW_TYPES \
                or not all(_text(record.get(f)) for f in ("reviewer", "date", "outcome")) \
                or not isinstance(record.get("findings"), list):
            errors.append("each review needs type, reviewer, date, outcome and findings")
            continue
        kinds.append(record["type"])
        for finding in record["findings"]:
            if not isinstance(finding, dict) or not _text(finding.get("summary")) \
                    or finding.get("resolution") not in ("fixed", "retained_as_caveat", "rejected_with_reason", "open"):
                errors.append("each finding needs a summary and a resolution")
            elif finding["resolution"] == "open" and status != "agent_draft":
                errors.append(f"open finding blocks status {status}: {finding['summary']}")
    required = STATUS_REQUIRES_REVIEW.get(status)
    if required and required not in kinds:
        errors.append(f"status {status} requires a {required} record")
    verified = module.get("independently_verified")
    if verified is not (status == "human_verified"):
        errors.append("independently_verified must be true exactly when module_status is human_verified")
    author = review.get("author")
    for record in review["reviews"]:
        if isinstance(record, dict) and record.get("type") == "independent_agent_review" \
                and (not _text(author) or record.get("reviewer") == author):
            errors.append("an independent_agent_review must name a reviewer different from review.author")
    return errors


def validate_exercise(exercise, objective_concepts):
    if not isinstance(exercise, dict) or exercise.get("type") not in EXERCISE_TYPES:
        return [f"exercise type must be one of {sorted(EXERCISE_TYPES)}"]
    name = exercise.get("id", "?")
    errors = []
    if not _text(exercise.get("id")) or not _text(exercise.get("title")) or not _text(exercise.get("instructions")):
        errors.append(f"exercise {name}: needs id, title and instructions")
    axes = exercise.get("axes")
    allowed = EXERCISE_TYPES[exercise["type"]]
    if not isinstance(axes, list) or len(axes) not in allowed:
        return errors + [f"exercise {name}: needs {' or '.join(map(str, allowed))} axes"]
    axis_options = []
    for axis in axes:
        options = axis.get("options") if isinstance(axis, dict) else None
        if not _text(axis.get("name") if isinstance(axis, dict) else None) or not isinstance(options, list) or len(options) < 2:
            errors.append(f"exercise {name}: each axis needs a name and at least two options")
            axis_options.append(set())
            continue
        if not all(isinstance(o, str) for o in options):
            errors.append(f"exercise {name}: axis options must be concept ID strings")
            axis_options.append(set())
            continue
        if len(options) != len(set(options)):
            errors.append(f"exercise {name}: axis options must be distinct")
        unknown = [o for o in options if o not in objective_concepts]
        if unknown:
            errors.append(f"exercise {name}: axis options must be concepts this module teaches: {unknown}")
        axis_options.append(set(options))
    if len(axis_options) == 2 and axis_options[0] & axis_options[1]:
        errors.append(f"exercise {name}: axes must not share options")
    items = exercise.get("items")
    if not isinstance(items, list) or not items:
        return errors + [f"exercise {name}: needs items"]
    for number, item in enumerate(items, start=1):
        if not isinstance(item, dict) or not _text(item.get("prompt")) or not _text(item.get("explanation")):
            errors.append(f"exercise {name} item {number}: needs prompt and explanation")
            continue
        accepted = item.get("accepted")
        if not isinstance(accepted, list) or len(accepted) != len(axes):
            errors.append(f"exercise {name} item {number}: accepted must give one list per axis")
            continue
        for axis_number, (answers, options) in enumerate(zip(accepted, axis_options), start=1):
            if not isinstance(answers, list) or not answers or not set(answers) <= options:
                errors.append(f"exercise {name} item {number}: accepted answers for axis {axis_number} must be a nonempty subset of its options")
            elif len(answers) != len(set(answers)) or set(answers) == options:
                errors.append(f"exercise {name} item {number}: accepted answers for axis {axis_number} must be distinct and must not accept every option")
    return errors


def validate_curriculum(questions, directory=CURRICULUM_DIRECTORY, blueprint=None):
    blueprint = blueprint or load_blueprint()
    index = load_index(directory)
    errors = []
    if index.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"index: schema_version must be {SCHEMA_VERSION}")
    seen = set()
    for entry in index.get("modules", []):
        oid = entry.get("objective_id")
        if oid in seen:
            errors.append(f"index: duplicate module {oid}")
        seen.add(oid)
        try:
            path = _module_path(directory, entry.get("file"))
        except ValueError as exc:
            errors.append(f"index: {oid}: {exc}")
            continue
        if not path.is_file():
            errors.append(f"index: module file missing for {oid}: {entry.get('file')}")
            continue
        try:
            module = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"index: {entry.get('file')} is not valid JSON: {exc}")
            continue
        if module.get("objective_id") != oid:
            errors.append(f"index: {entry.get('file')} declares objective {module.get('objective_id')}, expected {oid}")
        errors.extend(validate_module(module, blueprint, questions))
    return errors


def curriculum_status(directory=CURRICULUM_DIRECTORY, blueprint=None):
    """Return (objective_id, title, status) for all blueprint objectives."""
    blueprint = blueprint or load_blueprint()
    statuses = {}
    for entry in load_index(directory)["modules"]:
        module = json.loads(_module_path(directory, entry["file"]).read_text(encoding="utf-8"))
        statuses[entry["objective_id"]] = module["module_status"]
        if module.get("scope", {}).get("status") == "partial":
            statuses[entry["objective_id"]] += f"|partial {len(module['concepts'])}/{len(blueprint[entry['objective_id']]['concepts'])}"
    return [(oid, o["title"], statuses.get(oid, "not_started")) for oid, o in blueprint.items()]


STATUS_LABELS = {
    "not_started": "not started",
    "agent_draft": "draft (agent-written, not independently reviewed)",
    "independent_agent_reviewed": "reviewed by an independent AI agent (not human/SME verified)",
    "human_verified": "human/SME verified",
}


WRAP_WIDTH = 88


def _wrap(lines, preformatted):
    out = []
    for line in lines:
        if line in preformatted or len(line) <= WRAP_WIDTH:
            out.append(line)
            continue
        stripped = line.lstrip()
        indent = line[:len(line) - len(stripped)]
        hanging = indent + ("  " if stripped.startswith("- ") else "")
        out.append(textwrap.fill(line, WRAP_WIDTH, initial_indent="", subsequent_indent=hanging))
    return "\n".join(out)


def render_lesson(module):
    """Plain text suitable for screen readers and narrow terminals (prose wrapped, diagrams kept)."""
    names = {s["concept_id"]: s["name"] for s in module["concepts"]}
    sources = {s["id"]: s for s in module["sources"]}
    scope_line = []
    if module.get("scope", {}).get("status") == "partial":
        later = "; ".join(f"{b['name']}: " + ", ".join(b.get("concept_names", b["concept_ids"])) for b in module["scope"]["planned_batches"])
        scope_line = [f"Scope: PARTIAL - this module teaches {len(module['concepts'])} concepts. Not yet covered: {later}"]
    lines = [f"=== Objective {module['objective_id']}: {module['title']} ===",
             f"Status: {STATUS_LABELS[module['module_status']]}"] + scope_line + [
             f"Estimated time: {module['estimated_minutes']} minutes", "",
             "Learning outcomes:"]
    lines += [f"  - {o}" for o in module["learning_outcomes"]]
    knowledge = module["prerequisites"].get("knowledge", [])
    objectives = module["prerequisites"].get("objectives", [])
    lines += ["", "Before you start:"]
    lines += [f"  - Complete objective {o} first." for o in objectives]
    lines += [f"  - {k}" for k in knowledge] or ["  - No prerequisites."]
    lines += ["", "--- Overview ---", module["overview"]]
    for diagram in module["diagrams"]:
        lines += ["", f"--- Diagram: {diagram['title']} ---", diagram["text"],
                  f"Text description: {diagram['text_alternative']}"]
    for number, section in enumerate(module["concepts"], start=1):
        lines += ["", f"--- {number}. {section['name']} ({section['concept_id']}) ---",
                  f"Definition: {section['definition']}", "", section["explanation"], "", "Examples:"]
        lines += [f"  - {e}" for e in section["examples"]]
        lines += ["Common mistakes:"] + [f"  - {m}" for m in section["misconceptions"]]
        lines += ["Exam cues:"] + [f"  - {c}" for c in section["exam_cues"]]
        lines.append("Sources: " + "; ".join(sources[r]["title"] for r in section["source_refs"]))
        note = definition_note(section)
        if note:
            lines.append("Note: " + note)
    for comparison in module["comparisons"]:
        related = ", ".join(names.get(c, c) for c in comparison.get("concept_ids", []))
        lines += ["", f"--- Compare: {comparison['title']} ---"]
        if related:
            lines.append(f"Concepts: {related}")
        lines += [f"  - {p}" for p in comparison["points"]]
    lines += ["", "--- Worked examples ---"]
    for number, example in enumerate(module["worked_examples"], start=1):
        lines += [f"{number}. Scenario: {example['scenario']}", f"   Analysis: {example['analysis']}"]
    lines += ["", "--- Summary ---"] + [f"  - {s}" for s in module["summary"]]
    lines += ["", "--- Caveats and limits of this lesson ---"] + [f"  - {c}" for c in module["caveats"]]
    lines += ["", "--- Sources ---"]
    lines += [f"  [{s['id']}] {s['title']} ({s['authority'].replace('_', ' ')}). {s['url']}" for s in module["sources"]]
    lines += ["", "--- Next steps ---",
              f"  Practice: python -m security_plus_engine.main --exercise {module['objective_id']}",
              f"  Check questions ({len(module['check_questions'])}): "
              f"python -m security_plus_engine.main --objective {module['objective_id']} --adaptive"]
    return _wrap(lines, {d["text"] for d in module["diagrams"]})


def run_exercise(module, exercise_id=None, input_func=None, print_func=None):
    """Interactive two-axis classification. Results are shown, not saved."""
    # Resolve at call time so tests (and callers) can patch builtins.
    input_func = input_func or input
    print_func = print_func or print
    exercise = module["exercises"][0] if exercise_id is None else next(
        e for e in module["exercises"] if e["id"] == exercise_id)
    names = {s["concept_id"]: s["name"] for s in module["concepts"]}
    print_func(f"=== Exercise: {exercise['title']} ===")
    print_func(exercise["instructions"])
    print_func("Answers in this exercise are not saved to your study history.\n")
    full = 0
    for number, item in enumerate(exercise["items"], start=1):
        print_func(f"Item {number}/{len(exercise['items'])}: {item['prompt']}")
        results = []
        for axis, accepted in zip(exercise["axes"], item["accepted"]):
            options = axis["options"]
            print_func(f"  {axis['name']}:")
            for index, cid in enumerate(options, start=1):
                print_func(f"    {index}. {names[cid]}")
            while True:
                raw = input_func(f"  Choose {axis['name'].lower()} (1-{len(options)}): ").strip()
                if raw.isascii() and raw.isdigit() and 1 <= int(raw) <= len(options):  # final-run CS-04
                    break
                print_func(f"  Please enter a number from 1 to {len(options)}.")
            chosen = options[int(raw) - 1]
            ok = chosen in accepted
            results.append(ok)
            verdict = "Correct" if ok else "Not the best fit"
            print_func(f"  {verdict}. Accepted: {', '.join(names[c] for c in accepted)}")
        full += all(results)
        print_func(f"  Why: {item['explanation']}\n")
    print_func(f"Fully correct items: {full}/{len(exercise['items'])}")
    return full
