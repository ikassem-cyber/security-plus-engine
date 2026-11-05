
import json
from pathlib import Path

path = Path("src/security_plus_engine/data/sy0_701_objectives.json")

topics = {
    "Threat actors": [
        ("Nation-state", ["state-sponsored", "APT", "espionage", "geopolitical"]),
        ("Unskilled attacker", ["script kiddie", "commodity tools", "low sophistication"]),
        ("Hacktivist", ["activism", "ideology", "political cause", "defacement"]),
        ("Insider threat", ["authorized access", "malicious insider", "negligent insider"]),
        ("Organized crime", ["criminal enterprise", "ransomware", "financial gain"]),
        ("Shadow IT", ["unsanctioned technology", "unapproved applications", "IT visibility"]),
    ],
    "Attributes of actors": [
        ("Internal/external", ["insider", "outsider", "authorized access", "threat origin"]),
        ("Resources/funding", ["financial backing", "infrastructure", "personnel", "budget"]),
        ("Level of sophistication/capability", ["technical skill", "custom tools", "commodity exploits", "advanced capability"]),
    ],
    "Motivations": [
        ("Data exfiltration", ["data theft", "unauthorized transfer", "sensitive information"]),
        ("Espionage", ["intelligence gathering", "trade secrets", "state secrets"]),
        ("Service disruption", ["availability", "outage", "denial of service"]),
        ("Blackmail", ["extortion", "coercion", "threatened disclosure"]),
        ("Financial gain", ["profit", "fraud", "ransom", "monetization"]),
        ("Philosophical/political beliefs", ["ideology", "political agenda", "activism"]),
        ("Ethical", ["authorized testing", "responsible disclosure", "security research"]),
        ("Revenge", ["retaliation", "grievance", "disgruntled employee"]),
        ("Disruption/chaos", ["destruction", "instability", "sabotage"]),
        ("War", ["cyberwarfare", "military objectives", "strategic conflict"]),
    ],
}

with path.open(encoding="utf-8") as file:
    data = json.load(file)

objective = next(
    objective
    for domain in data["domains"]
    for objective in domain["objectives"]
    if objective["id"] == "2.1"
)

if objective["concepts"]:
    raise SystemExit("Objective 2.1 already contains concepts; no changes made.")

concepts = []

for category, entries in topics.items():
    for name, keywords in entries:
        concept_id = f"2.1-C{len(concepts) + 1:02d}"
        concepts.append({
            "concept_id": concept_id,
            "name": name,
            "category": category,
            "keywords": keywords,
            "related_concepts": [],
            "question_types": ["MCQ", "scenario", "PBQ"],
        })

assert len(concepts) == 19

objective["concepts"] = concepts

with path.open("w", encoding="utf-8") as file:
    json.dump(data, file, indent=2, ensure_ascii=False)
    file.write("\n")

print(f"Objective 2.1 mapped: {len(concepts)} concepts.")
