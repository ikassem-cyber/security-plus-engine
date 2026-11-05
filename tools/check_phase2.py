"""Read-only Phase 2 report. Run with the project's existing virtual environment."""
import csv
from collections import Counter
import json
from pathlib import Path
from types import SimpleNamespace

from security_plus_engine.acronym_validation import validate_acronyms
from security_plus_engine.objective_validation import validate_objectives
from security_plus_engine.question_bank import load_question_bank


def main():
    directory = Path(__file__).resolve().parents[1] / "src/security_plus_engine/data"
    data = json.loads((directory / "sy0_701_objectives.json").read_text())
    coverage = json.loads((directory / "sy0_701_coverage.json").read_text())
    errors = validate_objectives(data, coverage)
    if errors:
        raise SystemExit("\n".join(errors))
    questions = load_question_bank(directory / "questions", SimpleNamespace)
    concepts = []
    print("Objective | Concepts | Questions | Questioned concepts | Uncertainties")
    for domain in data["domains"]:
        for objective in domain["objectives"]:
            mapped = objective["concepts"]
            concepts.extend(mapped)
            qs = [q for q in questions if q.objective_id == objective["id"]]
            print(f"{objective['id']} | {len(mapped)} | {len(qs)} | "
                  f"{len({q.concept_id for q in qs})} | "
                  f"{sum(bool(c['uncertainties']) for c in mapped)}")
    inventory = json.loads((directory / "sy0_701_acronyms.json").read_text())
    transcription = Path(__file__).resolve().parents[1] / "docs/sources/sy0-701-v5-acronyms.tsv"
    with transcription.open() as file:
        source_rows = list(csv.DictReader(file, delimiter="\t"))
    inventory_errors = validate_acronyms(inventory, {c["concept_id"] for c in concepts}, source_rows)
    if inventory_errors:
        raise SystemExit("\n".join(inventory_errors))
    print(f"Appendix inventory: {len(inventory['entries'])} source rows; "
          f"dispositions {dict(Counter(e['disposition'] for e in inventory['entries']))}")
    print("Inventory/crosswalk consistency is not proof of content accuracy. "
          "Selected source-derived semantic requirements are checked by the test suite.")
    supplemental = sum(c["provenance"]["alignment"] == "supplemental" for c in concepts)
    print(f"Total: {len(concepts)} concepts ({supplemental} supplemental), "
          f"{len(questions)} valid questions.")
    print("Source: SY0-701, document v5.0. Agent source comparison completed; "
          "no independent human/SME verification or exhaustive exam coverage claimed.")


if __name__ == "__main__":
    main()
