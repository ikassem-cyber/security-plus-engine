
from pathlib import Path
import json

OBJECTIVES_FILE = Path(
    "src/security_plus_engine/data/sy0_701_objectives.json"
)

concept_data = [
    ("Approval process", "Business processes",
     ["change authorization", "change advisory board", "CAB",
      "formal approval", "emergency approval"]),

    ("Ownership", "Business processes",
     ["change owner", "accountability", "responsibility",
      "implementation owner"]),

    ("Stakeholders", "Business processes",
     ["affected parties", "stakeholder notification",
      "communication", "business units"]),

    ("Impact analysis", "Business processes",
     ["risk assessment", "business impact", "security impact",
      "operational impact"]),

    ("Test results", "Business processes",
     ["predeployment testing", "validation", "test evidence",
      "security regression testing"]),

    ("Backout plan", "Business processes",
     ["rollback", "recovery", "reversal procedure",
      "failed change"]),

    ("Maintenance window", "Business processes",
     ["scheduled downtime", "change scheduling",
      "business disruption"]),

    ("Standard operating procedure", "Business processes",
     ["SOP", "repeatable process", "documented steps",
      "operational consistency"]),

    ("Allow lists and deny lists", "Technical implications",
     ["allowlist", "denylist", "access restrictions",
      "permitted applications", "blocked applications"]),

    ("Restricted activities", "Technical implications",
     ["change restrictions", "prohibited operations",
      "operational limitations"]),

    ("Downtime", "Technical implications",
     ["service outage", "availability impact",
      "business continuity"]),

    ("Service restart", "Technical implications",
     ["restart requirement", "service interruption",
      "configuration activation"]),

    ("Application restart", "Technical implications",
     ["application availability", "restart requirement",
      "user disruption"]),

    ("Legacy applications", "Technical implications",
     ["compatibility", "unsupported software",
      "legacy dependencies", "technical debt"]),

    ("Dependencies", "Technical implications",
     ["upstream dependencies", "downstream dependencies",
      "interconnected systems", "dependency mapping"]),

    ("Updating diagrams", "Documentation",
     ["network diagrams", "architecture diagrams",
      "topology changes", "documentation accuracy"]),

    ("Updating policies and procedures", "Documentation",
     ["policy revision", "procedure updates",
      "operational documentation", "change records"]),

    ("Version control", "Version control",
     ["revision history", "configuration versions",
      "change tracking", "rollback reference"]),
]

concepts = [
    {
        "concept_id": f"1.3-C{i:02d}",
        "name": name,
        "category": category,
        "keywords": keywords,
        "related_concepts": [],
        "question_types": ["MCQ", "scenario", "PBQ"],
    }
    for i, (name, category, keywords) in enumerate(
        concept_data,
        start=1,
    )
]


def add_objective_concepts():
    """Add Objective 1.3 concepts without creating duplicates."""

    data = json.loads(
        OBJECTIVES_FILE.read_text(encoding="utf-8")
    )

    for domain in data["domains"]:
        for objective in domain["objectives"]:
            if objective["id"] != "1.3":
                continue

            existing_ids = {
                concept["concept_id"]
                for concept in objective["concepts"]
            }

            new_concepts = [
                concept
                for concept in concepts
                if concept["concept_id"] not in existing_ids
            ]

            if not new_concepts:
                print("Objective 1.3 already contains all 18 concepts.")
                return

            objective["concepts"].extend(new_concepts)

            OBJECTIVES_FILE.write_text(
                json.dumps(data, indent=2) + "\n",
                encoding="utf-8",
            )

            print(
                f"Added {len(new_concepts)} concepts to Objective 1.3."
            )
            return

    raise ValueError("Objective 1.3 was not found.")


if __name__ == "__main__":
    add_objective_concepts()

