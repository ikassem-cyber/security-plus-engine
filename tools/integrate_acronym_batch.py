"""Validate and normalize a drafted acronym-remediation batch into tools/acronym_supplement_batches/.

Usage: python tools/integrate_acronym_batch.py DRAFT.json [--write]

Normalization: assigns the next free note IDs (AN-nn) and question IDs (Qnnnn) after everything already in the
bank and in previously integrated batches; deterministically permutes MCQ options so keyed positions are
balanced within the batch (option explanations move with their options). Validation (all must pass to write):
concepts exist and belong to listed objectives; acronym IDs exist; every targeted abbreviation or expansion
appears in the stem or keyed option; scenario shape; four distinct options/explanations; keyed explanation starts
"Correct."; cue words (BEST/MOST/...) have a selection explanation. Warnings (reported, not blocking): absolute
words in distractors, keyed option uniquely longest.
Re-run tools/acronym_supplement_source.py afterwards to regenerate the bank files.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "security_plus_engine" / "data"
BATCH_DIR = ROOT / "tools" / "acronym_supplement_batches"
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine.acronym_coverage import entry_patterns  # noqa: E402

CUES = re.compile(r"\b(BEST|MOST|FIRST|NEXT|LEAST|PRIMARY|MAIN)\b")
ABSOLUTE = re.compile(r"\b(always|never|all|any|only|guarantees?|completely|entirely)\b", re.I)


def existing_ids():
    qids, notes = set(), set()
    for path in (DATA / "questions").glob("domain_*.json"):
        qids |= {r["question_id"] for r in json.loads(path.read_text(encoding="utf-8"))}
    notes |= {n["note_id"] for n in json.loads((DATA / "acronym_notes.json").read_text(encoding="utf-8"))["notes"]}
    for path in BATCH_DIR.glob("*.json"):
        batch = json.loads(path.read_text(encoding="utf-8"))
        qids |= {q["question_id"] for q in batch["questions"]}
        notes |= {n["note_id"] for n in batch["notes"]}
    return qids, notes


def main(argv):
    draft_path = Path(argv[0])
    write = "--write" in argv
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    concepts = {}
    for path in (DATA / "curriculum").glob("objective_*.json"):
        module = json.loads(path.read_text(encoding="utf-8"))
        concepts.update({c["concept_id"]: module["objective_id"] for c in module["concepts"]})
    inventory = {e["entry_id"]: e for e in json.loads((DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))["entries"]}
    out_path = BATCH_DIR / f"{draft['batch']}.json"
    if out_path.exists():
        prior = json.loads(out_path.read_text(encoding="utf-8"))
        prior_q = {q.get("draft_id"): q["question_id"] for q in prior["questions"]}
        prior_n = {n.get("draft_note_id"): n["note_id"] for n in prior["notes"]}
    else:
        prior_q, prior_n = {}, {}
    qids, note_ids = existing_ids()
    qids -= set(prior_q.values())
    note_ids -= set(prior_n.values())
    next_q = max(int(q[1:]) for q in qids) + 1
    next_n = max(int(n[3:]) for n in note_ids if n.startswith("AN-")) + 1
    errors, warnings = [], []
    notes = []
    for note in draft["notes"]:
        nid = prior_n.get(note["note_id"]) or f"AN-{next_n:02d}"
        if nid == f"AN-{next_n:02d}":
            next_n += 1
        for cid in note["concept_ids"]:
            if concepts.get(cid) not in note["objective_ids"]:
                errors.append(f"{note['note_id']}: concept {cid} not in listed objectives")
        for aid in note["acronym_ids"]:
            if aid not in inventory:
                errors.append(f"{note['note_id']}: unknown acronym {aid}")
            else:
                text = " ".join([note["title"], note["explanation"], note.get("when_to_use", "")] + note.get("distinctions", []))
                abbr, exp = entry_patterns(inventory[aid])
                if not any(p.search(text) for p in abbr + exp):
                    errors.append(f"{note['note_id']}: note text does not name {aid} {inventory[aid]['term']}")
        notes.append({**{k: v for k, v in note.items() if k != "note_id"}, "note_id": nid, "draft_note_id": note["note_id"]})
    questions = []
    for n, q in enumerate(draft["questions"]):
        qid = prior_q.get(q["draft_id"]) or f"Q{next_q:04d}"
        if qid == f"Q{next_q:04d}":
            next_q += 1
        where = f"{q['draft_id']}/{qid}"
        if concepts.get(q["concept_id"]) != q["objective_id"]:
            errors.append(f"{where}: concept/objective mismatch")
        options, reasons, key = list(q["options"]), list(q["option_explanations"]), q["correct_answer"] - 1
        if len(options) != 4 or len(set(options)) != 4 or len(reasons) != 4 or not reasons[key].startswith("Correct"):
            errors.append(f"{where}: options/explanations malformed")
            continue
        if CUES.search(q["prompt"]) and not q.get("selection_explanation"):
            errors.append(f"{where}: cue word without selection_explanation")
        for aid in q["targets"]:
            abbr, exp = entry_patterns(inventory[aid])
            core = q["prompt"] + " " + options[key]
            if not any(p.search(core) for p in abbr + exp):
                errors.append(f"{where}: target {aid} {inventory[aid]['term']} not in stem or key")
        # Deterministic rotation to balance keyed positions across the batch.
        target = n % 4
        shift = (target - key) % 4
        options = options[-shift:] + options[:-shift] if shift else options
        reasons = reasons[-shift:] + reasons[:-shift] if shift else reasons
        key = target
        if any(ABSOLUTE.search(o) for i, o in enumerate(options) if i != key):
            warnings.append(f"{where}: absolute word in a distractor")
        if len(options[key]) > max(len(o) for i, o in enumerate(options) if i != key):
            warnings.append(f"{where}: key uniquely longest")
        questions.append({"question_id": qid, "draft_id": q["draft_id"], "domain": q["objective_id"].split(".")[0] + ".0",
                          "objective_id": q["objective_id"], "concept_id": q["concept_id"], "difficulty": q["difficulty"],
                          "targets": q["targets"], "prompt": q["prompt"], "options": options, "correct_answer": key + 1,
                          "explanation": q["explanation"], "option_explanations": reasons,
                          **({"selection_explanation": q["selection_explanation"]} if q.get("selection_explanation") else {})})
    longest = sum(len(q["options"][q["correct_answer"] - 1]) >= max(map(len, q["options"])) for q in questions)
    print(f"{draft['batch']}: {len(notes)} notes, {len(questions)} questions, key longest {longest}/{len(questions)}, "
          f"{len(errors)} errors, {len(warnings)} warnings, skipped rows {len(draft.get('skipped', []))}")
    for e in errors:
        print("  ERROR", e)
    for w in warnings:
        print("  warn ", w)
    if write and not errors:
        BATCH_DIR.mkdir(exist_ok=True)
        out_path.write_text(json.dumps({"batch": draft["batch"], "review_status": "agent_draft", "notes": notes,
                                        "questions": questions, "skipped": draft.get("skipped", [])},
                                       indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", out_path.relative_to(ROOT))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
