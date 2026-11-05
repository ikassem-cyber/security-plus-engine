"""Check question identity mappings; this does not certify content accuracy."""
import json
from pathlib import Path
import re


def load_objective_mappings(path: Path) -> dict:
    """Build a lookup, rejecting ambiguous or malformed objective identities."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        domains = data["domains"]
        if not isinstance(domains, list) or not domains:
            raise ValueError("domains must be a nonempty list")
        mappings = {}
        seen_concepts = set()
        seen_domains = set()
        for domain in domains:
            domain_id = domain["id"]
            if not isinstance(domain_id, str) or not re.fullmatch(r"[1-5]\.0", domain_id):
                raise ValueError(f"invalid domain ID {domain_id!r}")
            if domain_id in seen_domains:
                raise ValueError(f"duplicate domain {domain_id}")
            seen_domains.add(domain_id)
            for objective in domain["objectives"]:
                oid = objective["id"]
                if not isinstance(oid, str) or not re.fullmatch(r"[1-5]\.[1-9]\d*", oid):
                    raise ValueError(f"invalid objective ID {oid!r}")
                if oid in mappings:
                    raise ValueError(f"duplicate objective {oid}")
                if oid.split(".")[0] != domain_id.split(".")[0]:
                    raise ValueError(f"objective {oid} is under wrong domain {domain_id}")
                ids = set()
                for concept in objective["concepts"]:
                    cid = concept["concept_id"]
                    if not isinstance(cid, str) or not re.fullmatch(re.escape(oid) + r"-C\d{2,}", cid):
                        raise ValueError(f"concept {cid!r} must belong to objective {oid}")
                    if cid in seen_concepts:
                        raise ValueError(f"duplicate concept {cid}")
                    seen_concepts.add(cid)
                    ids.add(cid)
                mappings[oid] = {"domain": domain_id, "concepts": ids}
        return mappings
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid objective blueprint {path}: {exc}") from exc


def validate_question_mapping(question, mappings: dict) -> list[str]:
    """Return question-specific identity errors, allowing multiple fixes at once."""
    errors = []
    objective = mappings.get(question.objective_id)
    if objective is None:
        return [f"{question.question_id}: Unknown objective {question.objective_id}"]
    if question.domain != objective["domain"]:
        errors.append(
            f"{question.question_id}: Domain {question.domain} "
            f"does not match objective {question.objective_id} "
            f"(expected {objective['domain']})"
        )
    if question.concept_id not in objective["concepts"]:
        errors.append(
            f"{question.question_id}: Unmapped concept {question.concept_id} "
            f"for objective {question.objective_id}"
        )
    return errors
