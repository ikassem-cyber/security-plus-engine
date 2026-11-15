#!/usr/bin/env python3
"""FL-14 (owner-approved 2026-11-14): apply staged lesson-depth revisions to the Domain 3 and Domain 5 lesson modules.

  python3 tools/apply_lesson_depth.py STAGED.json [STAGED.json ...] [--curriculum DIR] [--record FILE]

Each staged file (docs/completion/fl14/staged/objective_X_Y.json) holds, for ONE objective:
  "objective_id"          one of FL14_OBJECTIVES
  "explanations"          {concept_id: new explanation} for EVERY taught concept (a full deepening, none skipped)
  "examples_add"          optional {concept_id: [extra examples]} (existing examples are kept)
  "comparisons_add"       optional [comparison]            (existing comparisons are kept)
  "worked_examples_add"   [{"scenario", "analysis"}]       (existing worked examples are kept)
  "exercises_add"         optional [exercise]               (existing exercises are kept)
  "estimated_minutes"     the new study-time estimate (int, not lower than before)

What is never changed: concept IDs and names, definitions and their basis, misconceptions, exam cues, source
references, knowledge checks, check questions, sections, sources. Lessons carry no answer evidence, so no history
or mastery figure changes ("lessons_only", content_versions.CONTENT_TOOLS).

Honesty rule (owner decision P-14): the new text is AI-written and NOT yet independently reviewed, so the module is
set to module_status "agent_draft" with an agent_self_review record and a caveat saying so. Only a later recorded
independent review may restore "independent_agent_reviewed". Each module is validated with curriculum.validate_module
BEFORE anything is written; any error writes nothing. Every write is recorded with before/after SHA-256."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from security_plus_engine import curriculum  # noqa: E402

FL14_OBJECTIVES = ("3.1", "3.2", "3.3", "3.4", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6")
RECORD = ROOT / "docs" / "completion" / "fl14" / "applied.json"
CAVEAT = ("FL-14 (2026-11-14): the concept explanations, the added examples, worked examples and exercises of this "
          "lesson were expanded by an AI agent (Claude Code) to teach beginners. They are AI-written, NOT yet "
          "independently reviewed and NOT human-verified; they follow the official objective and the sources listed "
          "here, and anything a source does not support should be treated as explanatory, not authoritative.")
ALLOWED = {"objective_id", "explanations", "examples_add", "comparisons_add", "worked_examples_add", "exercises_add",
           "estimated_minutes", "notes", "revision_note", "worked_examples_replace", "exercise_items_replace",
           "key_changes", "concept_items_replace", "comparison_points_replace", "summary_replace",
           "definition_changes"}
CONCEPT_LISTS = ("examples", "misconceptions", "exam_cues")
# Definitions are locked. Owner authorisation (FL-14 r4, 2026-11-15) allows a definition change ONLY where an ADVFL14R
# finding of advisory-fl14r3-20261115 names that concept's definition, with a full machine-readable record:
DEFINITION_EDITS_APPROVED = {("3.1-C01", "ADVFL14R-01"), ("5.3-C09", "ADVFL14R-08")}
DEFINITION_CHANGE_FIELDS = ("objective_id", "concept_id", "finding_id", "original", "replacement", "reason", "source",
                            "verification_status")
ROW_FIELDS = ("objective_id", "file", "staged", "sha256_before", "sha256_after", "staged_sha256", "applied_on")
JOURNAL_NAME = "apply_lesson_depth.journal.json"  # ADVFL14-21: present only while a batch is being committed


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build(module: dict, staged: dict) -> dict:
    """The revised module (a new dict); raises ValueError on any staged-file problem."""
    unknown = set(staged) - ALLOWED
    if unknown:
        raise ValueError(f"unknown staged fields {sorted(unknown)}")
    oid = staged.get("objective_id")
    if oid not in FL14_OBJECTIVES or oid != module.get("objective_id"):
        raise ValueError(f"staged objective {oid!r} is not an FL-14 objective / does not match the module")
    out = copy.deepcopy(module)
    concepts = {c["concept_id"]: c for c in out["concepts"]}
    explanations = staged.get("explanations")
    if not isinstance(explanations, dict) or set(explanations) != set(concepts):
        missing = sorted(set(concepts) - set(explanations or {}))
        extra = sorted(set(explanations or {}) - set(concepts))
        raise ValueError(f"{oid}: explanations must cover exactly the taught concepts; missing {missing}, extra {extra}")
    for cid, text in explanations.items():
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{oid}: {cid} explanation must be nonempty text")
        concepts[cid]["explanation"] = text.strip()
    for cid, extra in (staged.get("examples_add") or {}).items():
        if cid not in concepts or not isinstance(extra, list) or not all(isinstance(e, str) and e.strip() for e in extra):
            raise ValueError(f"{oid}: examples_add for {cid!r} must be a list of text for a taught concept")
        concepts[cid]["examples"] = concepts[cid]["examples"] + [e.strip() for e in extra]
    out["comparisons"] = out["comparisons"] + list(staged.get("comparisons_add") or [])
    worked = staged.get("worked_examples_add") or []
    if not isinstance(worked, list):
        raise ValueError(f"{oid}: worked_examples_add must be a list")
    out["worked_examples"] = out["worked_examples"] + worked
    for index, example in (staged.get("worked_examples_replace") or {}).items():
        i = int(index)
        if not 0 <= i < len(out["worked_examples"]) or set(example) != {"scenario", "analysis"}:
            raise ValueError(f"{oid}: worked_examples_replace[{index}] must name an existing example and give "
                             "scenario and analysis")
        out["worked_examples"][i] = dict(example)
    for cid, lists in (staged.get("concept_items_replace") or {}).items():
        if cid not in concepts or not lists or set(lists) - set(CONCEPT_LISTS):
            raise ValueError(f"{oid}: concept_items_replace[{cid!r}] may only edit {CONCEPT_LISTS} of a taught concept")
        for field, edits in lists.items():
            for index, text in edits.items():
                i = int(index)
                if not 0 <= i < len(concepts[cid][field]) or not (isinstance(text, str) and text.strip()):
                    raise ValueError(f"{oid}: concept_items_replace[{cid}][{field}][{index}] is not a valid edit")
                concepts[cid][field][i] = text.strip()
    for cindex, points in (staged.get("comparison_points_replace") or {}).items():
        c = int(cindex)
        if not 0 <= c < len(out["comparisons"]):
            raise ValueError(f"{oid}: comparison_points_replace[{cindex}] names no comparison")
        for pindex, text in points.items():
            i = int(pindex)
            if not 0 <= i < len(out["comparisons"][c]["points"]) or not (isinstance(text, str) and text.strip()):
                raise ValueError(f"{oid}: comparison_points_replace[{cindex}][{pindex}] is not a valid edit")
            out["comparisons"][c]["points"][i] = text.strip()
    for index, text in (staged.get("summary_replace") or {}).items():
        i = int(index)
        if not 0 <= i < len(out["summary"]) or not (isinstance(text, str) and text.strip()):
            raise ValueError(f"{oid}: summary_replace[{index}] is not a valid edit")
        out["summary"][i] = text.strip()
    out["exercises"] = out["exercises"] + list(staged.get("exercises_add") or [])
    key_changes = staged.get("key_changes") or {}
    by_id = {e["id"]: e for e in out["exercises"]}
    for eid, items in (staged.get("exercise_items_replace") or {}).items():
        if eid not in by_id:
            raise ValueError(f"{oid}: exercise_items_replace names unknown exercise {eid!r}")
        for index, fields in items.items():
            i = int(index)
            if not 0 <= i < len(by_id[eid]["items"]) or not fields or set(fields) - {"prompt", "explanation", "accepted"}:
                raise ValueError(f"{oid}: exercise_items_replace[{eid}][{index}] is not a valid item edit")
            item = by_id[eid]["items"][i]
            if "accepted" in fields and fields["accepted"] != item["accepted"] \
                    and not str(key_changes.get(f"{eid}#{i}", "")).strip():
                raise ValueError(f"{oid}: {eid} item {i}: an accepted-answer change needs a key_changes reason")
            item.update(copy.deepcopy(fields))
    definition_changes = staged.get("definition_changes") or []
    if not isinstance(definition_changes, list):
        raise ValueError(f"{oid}: definition_changes must be a list")
    for change in definition_changes:
        if not isinstance(change, dict) or set(change) != set(DEFINITION_CHANGE_FIELDS) or not all(
                isinstance(change[f], str) and change[f].strip() for f in DEFINITION_CHANGE_FIELDS):
            raise ValueError(f"{oid}: a definition change needs exactly the nonempty fields {DEFINITION_CHANGE_FIELDS}")
        cid = change["concept_id"]
        if change["objective_id"] != oid or (cid, change["finding_id"]) not in DEFINITION_EDITS_APPROVED:
            raise ValueError(f"{oid}: definition change for {cid} under {change['finding_id']} is not authorised "
                             "(only finding-named definitions may change)")
        if cid not in concepts or concepts[cid]["definition"] != change["original"]:
            raise ValueError(f"{oid}: definition change for {cid}: 'original' does not match the current definition")
        concepts[cid]["definition"] = change["replacement"].strip()
    minutes = staged.get("estimated_minutes")
    if type(minutes) is not int or minutes < module["estimated_minutes"]:
        raise ValueError(f"{oid}: estimated_minutes must be an int not lower than {module['estimated_minutes']}")
    out["estimated_minutes"] = minutes
    out["module_status"] = "agent_draft"
    if CAVEAT not in out["caveats"]:
        out["caveats"] = out["caveats"] + [CAVEAT]
    out["review"]["reviews"] = out["review"]["reviews"] + [{
        "type": "agent_self_review", "reviewer": "Claude Code author agent (FL-14)", "date": date.today().isoformat(),
        "outcome": (f"{staged['revision_note']} " if staged.get("revision_note") else "") + _operations_note(
            oid, module, out, staged),
        "findings": [{"summary": "New explanatory text is AI-written and not yet independently reviewed.",
                      "resolution": "retained_as_caveat"}]}]
    return out


def _operations_note(oid, before, after, staged):
    """ADVFL14R-17: the self-review note states exactly which operations this revision performed."""
    ops = []
    changed = sum(a["explanation"] != b["explanation"] for a, b in zip(before["concepts"], after["concepts"]))
    if changed:
        ops.append(f"{changed} concept explanation(s) rewritten")
    count = lambda key: len(staged.get(key) or [])  # noqa: E731
    adds = [("examples_add", "example(s) added", sum(len(v) for v in (staged.get("examples_add") or {}).values())),
            ("worked_examples_add", "worked example(s) added", count("worked_examples_add")),
            ("exercises_add", "exercise(s) added", count("exercises_add")),
            ("comparisons_add", "comparison(s) added", count("comparisons_add")),
            ("worked_examples_replace", "worked example(s) replaced", count("worked_examples_replace")),
            ("summary_replace", "summary item(s) edited", count("summary_replace")),
            ("comparison_points_replace", "comparison point(s) edited",
             sum(len(v) for v in (staged.get("comparison_points_replace") or {}).values())),
            ("exercise_items_replace", "exercise item(s) edited",
             sum(len(v) for v in (staged.get("exercise_items_replace") or {}).values()))]
    ops += [f"{n} {label}" for _, label, n in adds if n]
    per_field = {}
    for lists in (staged.get("concept_items_replace") or {}).values():
        for field, edits in lists.items():
            per_field[field] = per_field.get(field, 0) + len(edits)
    ops += [f"{n} {field} item(s) edited" for field, n in sorted(per_field.items())]
    if staged.get("key_changes"):
        ops.append(f"{len(staged['key_changes'])} exercise answer-key change(s), each with a recorded reason "
                   f"({', '.join(sorted(staged['key_changes']))})")
    defs = staged.get("definition_changes") or []
    for d in defs:
        ops.append(f"1 definition ({d['concept_id']}, {d['finding_id']}) changed under owner authorisation")
    preserved = ("Definitions and source references were preserved" if not defs else
                 "Other definitions and all source references were preserved")
    return (f"FL-14 revision of objective {oid}: " + ("; ".join(ops) or "no content change") + ". " + preserved +
            "; graded question-bank items are not affected. Checked by the author only against the official "
            "objective and the module's listed sources; awaiting independent review (module set to agent_draft).")


def _load_record(record):
    """The existing record, validated BEFORE anything is written (ADVFL14-21); absent -> an empty record."""
    record = Path(record)
    if not record.exists():
        return {"applied": []}
    try:
        data = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError(f"existing record {record} is unreadable ({type(exc).__name__}); nothing was written") from exc
    if not isinstance(data, dict) or not isinstance(data.get("applied"), list):
        raise ValueError(f"existing record {record} is malformed; nothing was written")
    for n, row in enumerate(data["applied"]):  # ADVFL14R-12: every existing row, not only the envelope
        problem = _row_problem(row)
        if problem:
            raise ValueError(f"existing record {record} row {n} is malformed ({problem}); nothing was written")
    return data


def _row_problem(row):
    if not isinstance(row, dict):
        return "not an object"
    missing = [f for f in ROW_FIELDS if f not in row]
    if missing:
        return f"missing {missing}"
    if not all(isinstance(row[f], str) and row[f] for f in ("objective_id", "file", "staged")):
        return "objective_id, file and staged must be nonempty text"
    for f in ("sha256_before", "sha256_after", "staged_sha256"):
        v = row[f]
        if not (isinstance(v, str) and len(v) == 64 and all(ch in "0123456789abcdef" for ch in v)):
            return f"{f} is not a sha256 hex digest"
    try:
        date.fromisoformat(row["applied_on"])
    except (TypeError, ValueError):
        return "applied_on is not an ISO date"
    if "definition_changes" in row and not isinstance(row["definition_changes"], list):
        return "definition_changes must be a list"
    return None


def _write_journal(journal, journal_path):
    """Persist the journal atomically (write a temporary file, then replace)."""
    tmp = Path(str(journal_path) + ".tmp")
    tmp.write_text(json.dumps(journal, indent=1), encoding="utf-8")
    os.replace(tmp, journal_path)


def _rollback(journal):
    """Restore every target (and the record) from the journal's backups, byte for byte. ADVFL14R-11: every backup a
    rollback needs is verified FIRST; a missing one raises and nothing is restored (recovery material is kept)."""
    missing = [e["backup"] for e in journal["entries"] if not Path(e["backup"]).exists()]
    rec = journal["record"]
    if rec["backup"] is not None and not Path(rec["backup"]).exists():
        missing.append(rec["backup"])
    if missing:
        raise RuntimeError(f"cannot roll back: backup file(s) missing {missing}; recovery material kept, nothing "
                           "restored")
    for entry in journal["entries"]:
        Path(entry["target"]).write_bytes(Path(entry["backup"]).read_bytes())
    if rec["backup"] is not None:
        Path(rec["path"]).write_bytes(Path(rec["backup"]).read_bytes())
    elif Path(rec["path"]).exists() and rec.get("written"):
        Path(rec["path"]).unlink()


def _cleanup(journal, journal_path):
    """Remove temporaries and backups, the journal LAST (so a crash here leaves a journal recover() can finish)."""
    for entry in journal["entries"]:
        for key in ("tmp", "backup"):
            Path(entry[key]).unlink(missing_ok=True)
    for key in ("tmp", "backup"):
        if journal["record"].get(key):
            Path(journal["record"][key]).unlink(missing_ok=True)
    Path(str(journal_path) + ".tmp").unlink(missing_ok=True)
    Path(journal_path).unlink(missing_ok=True)


def recover(curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD):
    """Finish an interrupted batch according to the journal's state (ADVFL14R-11):
      committed    every lesson and the record were replaced: keep them, finish the cleanup;
      rolled_back  the rollback completed: finish the cleanup;
      prepared     the crash came before the commit completed: verify every backup, restore every lesson and the
                   record byte for byte, then clean up (a missing backup raises and keeps all recovery material).
    Returns True if a journal was found."""
    journal_path = Path(record).parent / JOURNAL_NAME
    if not journal_path.exists():
        return False
    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    state = journal.get("state")
    if state == "prepared":
        journal["record"]["written"] = True  # the crash may have happened after the record replacement
        _rollback(journal)
        journal["state"] = "rolled_back"
        _write_journal(journal, journal_path)
    elif state not in ("committed", "rolled_back"):
        raise RuntimeError(f"journal {journal_path} has unknown state {state!r}; recovery material kept")
    _cleanup(journal, journal_path)
    return True


def _check_continuity(rows, oid, before):
    """ADVFL14R-12: the target's latest recorded write must end at its current bytes (no unrecorded edit)."""
    mine = [r for r in rows if r["objective_id"] == oid]
    if mine and mine[-1]["sha256_after"] != hashlib.sha256(before).hexdigest():
        raise ValueError(f"record continuity broken for {oid}: its latest recorded write does not match the current "
                         "file; nothing was written")


def apply(paths, curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD, questions=None):
    """All-or-nothing batch (ADVFL14-21/-22). Plan: refuse while an interrupted batch's journal exists; validate the
    existing record; read each staged file ONCE (its bytes and hash are frozen); refuse a batch naming an objective
    or target twice; build and validate every module. Commit: write every output and the new record to temporary
    files, back up the original bytes, write a journal, replace the lessons, then the record; on any failure restore
    every file from the backups. Returns the new record rows."""
    if record is None:
        raise ValueError("a record path is required")
    record = Path(record)
    journal_path = record.parent / JOURNAL_NAME
    if journal_path.exists():
        raise RuntimeError(f"an earlier apply was interrupted ({journal_path}); run recover() first")
    existing = _load_record(record)
    if questions is None:
        from security_plus_engine.main import QUESTIONS as questions  # noqa: N811
    blueprint = curriculum.load_blueprint()
    index = curriculum.load_index(curriculum_dir)["modules"]
    plans, seen_objectives, seen_targets = [], set(), set()
    for p in paths:
        raw = Path(p).read_bytes()
        staged = json.loads(raw.decode("utf-8"))
        oid = staged.get("objective_id")
        if oid in seen_objectives:
            raise ValueError(f"objective {oid!r} appears more than once in one batch; nothing was written")
        seen_objectives.add(oid)
        entry = next((m for m in index if m["objective_id"] == oid), None)
        if entry is None:
            raise ValueError(f"no lesson module for objective {oid!r}")
        target = (Path(curriculum_dir) / entry["file"]).resolve()
        if target in seen_targets:
            raise ValueError(f"target {target} appears more than once in one batch; nothing was written")
        seen_targets.add(target)
        module = curriculum.load_module(oid, curriculum_dir)
        revised = build(module, staged)
        errors = curriculum.validate_module(revised, blueprint, questions)
        if errors:
            raise ValueError(f"{oid}: revised module does not validate: {errors[:5]}")
        before = target.read_bytes()
        _check_continuity(existing["applied"], oid, before)
        after = (json.dumps(revised, indent=2, ensure_ascii=True) + "\n").encode("utf-8")  # the modules' format
        plans.append((target, before, after, oid, str(p), hashlib.sha256(raw).hexdigest(),
                      staged.get("definition_changes") or []))
    rows = []
    for t, b, a, oid, sp, sh, defs in plans:
        row = {"objective_id": oid, "file": str(t.relative_to(ROOT)) if t.is_relative_to(ROOT) else str(t),
               "staged": sp, "sha256_before": hashlib.sha256(b).hexdigest(),
               "sha256_after": hashlib.sha256(a).hexdigest(), "staged_sha256": sh,
               "applied_on": date.today().isoformat()}
        if defs:
            row["definition_changes"] = defs
        rows.append(row)
    new_record = dict(existing, applied=existing["applied"] + rows)
    journal = {"state": "prepared", "entries": [],
               "record": {"path": str(record), "tmp": str(record.with_name(record.name + ".tmp")), "backup": None,
                          "written": False}}
    try:
        for target, before, after, *_rest in plans:
            tmp, backup = target.with_name(target.name + ".tmp"), target.with_name(target.name + ".fl14bak")
            tmp.write_bytes(after)
            backup.write_bytes(before)
            journal["entries"].append({"target": str(target), "tmp": str(tmp), "backup": str(backup)})
        record.parent.mkdir(parents=True, exist_ok=True)
        if record.exists():
            rb = record.with_name(record.name + ".fl14bak")
            rb.write_bytes(record.read_bytes())
            journal["record"]["backup"] = str(rb)
        Path(journal["record"]["tmp"]).write_text(json.dumps(new_record, indent=1) + "\n", encoding="utf-8")
        _write_journal(journal, journal_path)
    except BaseException:
        _cleanup(journal, journal_path)
        raise
    try:
        for entry in journal["entries"]:
            os.replace(entry["tmp"], entry["target"])
        os.replace(journal["record"]["tmp"], record)
        journal["record"]["written"] = True
        journal["state"] = "committed"
        _write_journal(journal, journal_path)
    except BaseException:
        _abort(journal, journal_path)
        raise
    _cleanup(journal, journal_path)
    return rows


def _abort(journal, journal_path):
    """In-process failure during the commit: restore every file, then remove temporaries, backups and the journal.
    (A real crash never reaches this; the journal then stays and recover() finishes the job.)"""
    _rollback(journal)
    journal["state"] = "rolled_back"
    _write_journal(journal, journal_path)
    _cleanup(journal, journal_path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("staged", nargs="+")
    ap.add_argument("--curriculum", default=str(curriculum.CURRICULUM_DIRECTORY))
    ap.add_argument("--record", default=str(RECORD))
    a = ap.parse_args(argv)
    for row in apply(a.staged, Path(a.curriculum), Path(a.record)):
        print(f"{row['objective_id']}: {row['sha256_before'][:12]} -> {row['sha256_after'][:12]} ({row['file']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
