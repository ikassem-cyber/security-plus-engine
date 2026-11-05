import json
from dataclasses import asdict
from pathlib import Path

from security_plus_engine.main import QUESTIONS

directory = Path(
    "src/security_plus_engine/data/questions"
)
directory.mkdir(parents=True, exist_ok=True)

domains = {}

for question in QUESTIONS:
    domains.setdefault(question.domain, []).append(
        asdict(question)
    )

for domain_id, questions in domains.items():
    domain_number = domain_id.split(".")[0]
    path = directory / f"domain_{domain_number}.json"

    if path.exists():
        raise SystemExit(
            f"Refusing to overwrite existing file: {path}"
        )

    path.write_text(
        json.dumps(questions, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"Created {path} with {len(questions)} questions.")