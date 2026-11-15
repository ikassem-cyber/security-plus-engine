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
           "key_changes", "concept_items_replace", "comparison_points_replace", "summary_replace"}
CONCEPT_LISTS = ("examples", "misconceptions", "exam_cues")  # definitions are never edited here (source-checked)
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
    minutes = staged.get("estimated_minutes")
    if type(minutes) is not int or minutes < module["estimated_minutes"]:
        raise ValueError(f"{oid}: estimated_minutes must be an int not lower than {module['estimated_minutes']}")
    out["estimated_minutes"] = minutes
    out["module_status"] = "agent_draft"
    if CAVEAT not in out["caveats"]:
        out["caveats"] = out["caveats"] + [CAVEAT]
    out["review"]["reviews"] = out["review"]["reviews"] + [{
        "type": "agent_self_review", "reviewer": "Claude Code author agent (FL-14)", "date": date.today().isoformat(),
        "outcome": (f"{staged['revision_note']} " if staged.get("revision_note") else "") + (
                    f"FL-14 lesson deepening of objective {oid}: every concept explanation rewritten to teach a "
                    f"beginner (what it is, how it works, why it matters, how it relates to neighbouring concepts), "
                    f"{len(worked)} worked example(s) and {len(staged.get('exercises_add') or [])} exercise(s) added. "
                    "Definitions, misconceptions, exam cues, source references and all questions unchanged. "
                    "Checked by the author only against the official objective and the module's listed sources; "
                    "awaiting independent review (module set to agent_draft)."),
        "findings": [{"summary": "New explanatory text is AI-written and not yet independently reviewed.",
                      "resolution": "retained_as_caveat"}]}]
    return out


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
    return data


def _rollback(journal):
    """Restore every target (and the record) from the journal's backups, byte for byte."""
    for entry in journal["entries"]:
        backup = Path(entry["backup"])
        if backup.exists():
            Path(entry["target"]).write_bytes(backup.read_bytes())
    rec = journal["record"]
    if rec["backup"] is not None and Path(rec["backup"]).exists():
        Path(rec["path"]).write_bytes(Path(rec["backup"]).read_bytes())
    elif rec["backup"] is None and Path(rec["path"]).exists() and rec.get("written"):
        Path(rec["path"]).unlink()


def _cleanup(journal, journal_path):
    for entry in journal["entries"]:
        for key in ("tmp", "backup"):
            Path(entry[key]).unlink(missing_ok=True)
    for key in ("tmp", "backup"):
        if journal["record"].get(key):
            Path(journal["record"][key]).unlink(missing_ok=True)
    Path(journal_path).unlink(missing_ok=True)


def recover(curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD):
    """Undo an interrupted batch (process crash between the first lesson replacement and the journal's removal):
    restore every lesson and the record from the journal's backups, then remove the journal. Returns True if a
    journal was found."""
    journal_path = Path(record).parent / JOURNAL_NAME
    if not journal_path.exists():
        return False
    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    journal["record"]["written"] = True  # the crash may have happened after the record was committed
    _rollback(journal)
    _cleanup(journal, journal_path)
    return True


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
        after = (json.dumps(revised, indent=2, ensure_ascii=True) + "\n").encode("utf-8")  # the modules' format
        plans.append((target, before, after, oid, str(p), hashlib.sha256(raw).hexdigest()))
    rows = [{"objective_id": oid, "file": str(t.relative_to(ROOT)) if t.is_relative_to(ROOT) else str(t),
             "staged": sp, "sha256_before": hashlib.sha256(b).hexdigest(), "sha256_after": hashlib.sha256(a).hexdigest(),
             "staged_sha256": sh, "applied_on": date.today().isoformat()} for t, b, a, oid, sp, sh in plans]
    new_record = dict(existing, applied=existing["applied"] + rows)
    journal = {"entries": [], "record": {"path": str(record), "tmp": str(record.with_name(record.name + ".tmp")),
                                         "backup": None, "written": False}}
    try:
        for target, before, after, *_ in plans:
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
        journal_path.write_text(json.dumps(journal, indent=1), encoding="utf-8")
    except BaseException:
        _cleanup(journal, journal_path)
        raise
    try:
        for entry in journal["entries"]:
            os.replace(entry["tmp"], entry["target"])
        os.replace(journal["record"]["tmp"], record)
        journal["record"]["written"] = True
    except BaseException:
        _abort(journal, journal_path)
        raise
    _cleanup(journal, journal_path)
    return rows


def _abort(journal, journal_path):
    """In-process failure during the commit: restore every file, then remove temporaries, backups and the journal.
    (A real crash never reaches this; the journal then stays and recover() finishes the job.)"""
    _rollback(journal)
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
