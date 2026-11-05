import json
from pathlib import Path

path = Path("src/security_plus_engine/data/sy0_701_objectives.json")

relationships = {
    "1.4-C01": ["1.4-C02", "1.4-C12", "1.4-C25"],
    "1.4-C02": ["1.4-C01", "1.4-C03", "1.4-C25"],
    "1.4-C04": ["1.4-C06", "1.4-C16"],
    "1.4-C06": ["1.4-C04", "1.4-C09"],
    "1.4-C11": ["1.4-C12", "1.4-C13"],
    "1.4-C12": ["1.4-C11", "1.4-C13"],
    "1.4-C16": ["1.4-C17", "1.4-C18"],
    "1.4-C17": ["1.4-C16", "1.4-C18"],
    "1.4-C23": ["1.4-C24", "1.4-C25"],
    "1.4-C24": ["1.4-C23", "1.4-C26"],
    "1.4-C25": ["1.4-C01", "1.4-C02", "1.4-C23"],
    "1.4-C29": ["1.4-C30", "1.4-C31", "1.4-C34"],
    "1.4-C30": ["1.4-C31", "1.4-C29"],
    "1.4-C31": ["1.4-C30", "1.4-C29"],
    "1.4-C34": ["1.4-C29", "1.4-C37"],
    "1.4-C37": ["1.4-C34", "1.4-C29"],
}

with path.open(encoding="utf-8") as file:
    data = json.load(file)


def update(node):
    if isinstance(node, dict):
        if node.get("id") == "1.4":
            for concept in node["concepts"]:
                concept_id = concept["concept_id"]

                if concept_id in relationships:
                    concept["related_concepts"] = relationships[concept_id]

            return True

        for value in node.values():
            if update(value):
                return True

    elif isinstance(node, list):
        for item in node:
            if update(item):
                return True

    return False


if not update(data):
    raise SystemExit("Objective 1.4 not found")

def make_relationships_reciprocal(node):
    if isinstance(node, dict):
        if node.get("id") == "1.4":
            concepts = {
                concept["concept_id"]: concept
                for concept in node["concepts"]
            }

            for concept in concepts.values():
                concept_id = concept["concept_id"]

                for related_id in concept["related_concepts"]:
                    if related_id not in concepts:
                        raise ValueError(
                            f"Unknown related concept: {related_id}"
                        )

                    related = concepts[related_id]

                    if concept_id not in related["related_concepts"]:
                        related["related_concepts"].append(concept_id)

            return True

        for value in node.values():
            if make_relationships_reciprocal(value):
                return True

    elif isinstance(node, list):
        for item in node:
            if make_relationships_reciprocal(item):
                return True

    return False


make_relationships_reciprocal(data)

with path.open("w", encoding="utf-8") as file:
    json.dump(data, file, indent=2, ensure_ascii=False)
    file.write("\n")

print("Objective 1.4 relationships updated.")