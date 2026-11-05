
import json
from pathlib import Path

OBJECTIVES_FILE = Path(
    "src/security_plus_engine/data/sy0_701_objectives.json"
)




concepts = [
    {
        "concept_id": f"1.2-C{i:02d}",
        "name": name,
        "category": category,
        "keywords": keywords,
        "related_concepts": related,
        "question_types": ["MCQ", "scenario", "PBQ"]
    }
    for i, name, category, keywords, related in [
        (21, "Bollards", "Physical security",
         ["vehicle barriers", "ramming prevention", "perimeter protection"],
         ["Fencing", "Security guards"]),
        (22, "Access control vestibule", "Physical security",
         ["mantrap", "tailgating prevention", "controlled entry", "interlocking doors"],
         ["Access badges", "Security guards"]),
        (23, "Fencing", "Physical security",
         ["perimeter barrier", "deterrence", "restricted access"],
         ["Bollards", "Video surveillance"]),
        (24, "Video surveillance", "Physical security",
         ["CCTV", "monitoring", "recording", "incident evidence"],
         ["Security guards", "Lighting"]),
        (25, "Security guards", "Physical security",
         ["patrols", "access verification", "incident response"],
         ["Video surveillance", "Access badges"]),
        (26, "Access badges", "Physical security",
         ["physical access credentials", "badge readers", "entry authorization"],
         ["Access control vestibule", "Authentication"]),
        (27, "Lighting", "Physical security",
         ["visibility", "deterrence", "surveillance support"],
         ["Video surveillance", "Fencing"]),
        (28, "Physical security sensors", "Physical security",
         ["intrusion detection", "motion detection", "environment monitoring"],
         ["Infrared sensors", "Pressure sensors",
          "Microwave sensors", "Ultrasonic sensors"]),
        (29, "Infrared sensors", "Physical security sensors",
         ["infrared radiation", "passive infrared", "PIR", "motion detection"],
         ["Physical security sensors", "Microwave sensors"]),
        (30, "Pressure sensors", "Physical security sensors",
         ["pressure mats", "weight detection", "contact detection"],
         ["Physical security sensors", "Infrared sensors"]),
        (31, "Microwave sensors", "Physical security sensors",
         ["microwave motion detection", "Doppler effect", "active sensing"],
         ["Physical security sensors", "Ultrasonic sensors"]),
        (32, "Ultrasonic sensors", "Physical security sensors",
         ["high-frequency sound", "echo detection", "active sensing"],
         ["Physical security sensors", "Microwave sensors"]),
        (33, "Honeypot", "Deception and disruption",
         ["decoy system", "attacker attraction", "threat intelligence"],
         ["Honeynet", "Honeytoken"]),
        (34, "Honeynet", "Deception and disruption",
         ["decoy network", "multiple honeypots", "attacker observation"],
         ["Honeypot", "Honeyfile"]),
        (35, "Honeyfile", "Deception and disruption",
         ["decoy document", "unauthorized file access", "alert trigger"],
         ["Honeytoken", "Honeypot"]),
        (36, "Honeytoken", "Deception and disruption",
         ["decoy credential", "planted identifier", "canary token", "misuse alert"],
         ["Honeyfile", "Honeypot"])
    ]
]


data = json.loads(OBJECTIVES_FILE.read_text())

for domain in data["domains"]:
    for objective in domain["objectives"]:
        if objective["id"] == "1.2":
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
                raise SystemExit(
                    "No new concepts to add. Existing data unchanged."
                )

            objective["concepts"].extend(new_concepts)

            OBJECTIVES_FILE.write_text(
                json.dumps(data, indent=2) + "\n"
            )

            print(
                f"Added {len(new_concepts)} concepts to Objective 1.2."
            )
            raise SystemExit(0)

raise SystemExit("Objective 1.2 not found. No changes made.")
