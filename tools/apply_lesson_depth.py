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
import contextlib
import copy
import fcntl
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
           "definition_changes", "review_note_correction", "diagram_replace"}
CONCEPT_LISTS = ("examples", "misconceptions", "exam_cues")
# Definitions are locked. Owner authorisation (FL-14 r4, 2026-11-15) allows a definition change ONLY where an ADVFL14R
# finding of advisory-fl14r3-20261115 names that concept's definition, with a full machine-readable record:
DEFINITION_EDITS_APPROVED = {("3.1-C01", "ADVFL14R-01"), ("5.3-C09", "ADVFL14R-08"),
                             # FL-14 r5 owner authorisation (2026-11-15): advisory-fl14r4-20261115 S-01..S-03
                             ("3.2-C09", "ADVFL14S-01"), ("3.2-C10", "ADVFL14S-01"), ("3.3-C01", "ADVFL14S-02"),
                             ("3.3-C22", "ADVFL14S-03")}
LOCK_NAME = "apply_lesson_depth.lock"  # ADVFL14S-04: exclusive OS lock around every apply and recover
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
    by_id = {e["id"]: e for e in out["exercises"]}
    for eid, items in (staged.get("exercise_items_replace") or {}).items():
        if eid not in by_id:
            raise ValueError(f"{oid}: exercise_items_replace names unknown exercise {eid!r}")
        for index, fields in items.items():
            i = int(index)
            if not 0 <= i < len(by_id[eid]["items"]) or not fields or set(fields) - {"prompt", "explanation", "accepted"}:
                raise ValueError(f"{oid}: exercise_items_replace[{eid}][{index}] is not a valid item edit")
            by_id[eid]["items"][i].update(copy.deepcopy(fields))
    for change in normalised_definition_changes(module, staged):
        concepts[change["concept_id"]]["definition"] = change["replacement"]
    for index, fields in (staged.get("diagram_replace") or {}).items():  # FL-14 r6 (ADVFL14T-01)
        i = int(index)
        if not 0 <= i < len(out["diagrams"]) or not fields or set(fields) - {"text", "text_alternative"} or not all(
                isinstance(v, str) and v.strip() for v in fields.values()):
            raise ValueError(f"{oid}: diagram_replace[{index}] may only replace text / text_alternative of an existing "
                             "diagram (titles are referenced by sections)")
        out["diagrams"][i].update({k: v.rstrip() for k, v in fields.items()})
    actual_keys = _key_changes(module, out)
    declared = staged.get("key_changes") or {}
    if not isinstance(declared, dict) or any(not (isinstance(v, str) and v.strip()) for v in declared.values()):
        raise ValueError(f"{oid}: key_changes reasons must be nonempty text")
    if set(declared) != set(actual_keys):  # ADVFL14S-07: declarations must match the actual accepted-answer changes
        raise ValueError(f"{oid}: key_changes {sorted(declared)} do not match the actual accepted-answer changes "
                         f"{sorted(actual_keys)} (every change needs a reason; no phantom declarations)")
    minutes = staged.get("estimated_minutes")
    if type(minutes) is not int or minutes < module["estimated_minutes"]:
        raise ValueError(f"{oid}: estimated_minutes must be an int not lower than {module['estimated_minutes']}")
    out["estimated_minutes"] = minutes
    out["module_status"] = "agent_draft"
    if CAVEAT not in out["caveats"]:
        out["caveats"] = out["caveats"] + [CAVEAT]
    correction = staged.get("review_note_correction")
    if correction is not None:
        if not (isinstance(correction, str) and correction.strip()):
            raise ValueError(f"{oid}: review_note_correction must be nonempty text")
        out["review"]["reviews"] = out["review"]["reviews"] + [{
            "type": "agent_self_review", "reviewer": "Claude Code author agent (FL-14 correction of earlier notes)",
            "date": date.today().isoformat(), "outcome": correction.strip(),
            "findings": [{"summary": "An earlier generated self-review note misdescribed its revision; the earlier "
                                     "note is preserved and corrected here.", "resolution": "fixed"}]}]
    out["review"]["reviews"] = out["review"]["reviews"] + [{
        "type": "agent_self_review", "reviewer": "Claude Code author agent (FL-14)", "date": date.today().isoformat(),
        "outcome": (f"{staged['revision_note']} " if staged.get("revision_note") else "") + _operations_note(
            oid, module, out, staged),
        "findings": [{"summary": "New explanatory text is AI-written and not yet independently reviewed.",
                      "resolution": "retained_as_caveat"}]}]
    return out


def normalised_definition_changes(module, staged):
    """ADVFL14T-04: validate and normalise definition changes ONCE; the same normalised records are installed and
    written to the ledger. Every field is stripped; a normalised no-op, an unauthorised (concept, finding) pair, an
    identity mismatch or an 'original' that differs from the current definition is refused."""
    oid = staged.get("objective_id")
    changes = staged.get("definition_changes") or []
    if not isinstance(changes, list):
        raise ValueError(f"{oid}: definition_changes must be a list")
    current = {c["concept_id"]: c["definition"] for c in module["concepts"]}
    out, seen = [], set()
    for change in changes:
        if not isinstance(change, dict) or set(change) != set(DEFINITION_CHANGE_FIELDS) or not all(
                isinstance(change[f], str) and change[f].strip() for f in DEFINITION_CHANGE_FIELDS):
            raise ValueError(f"{oid}: a definition change needs exactly the nonempty fields {DEFINITION_CHANGE_FIELDS}")
        norm = {f: change[f].strip() for f in DEFINITION_CHANGE_FIELDS}
        problem = _definition_record_problem(norm, oid)
        if problem:
            raise ValueError(f"{oid}: definition change for {norm['concept_id']}: {problem}")
        if norm["concept_id"] in seen:
            raise ValueError(f"{oid}: more than one definition change for {norm['concept_id']}")
        seen.add(norm["concept_id"])
        if current.get(norm["concept_id"]) != norm["original"]:
            raise ValueError(f"{oid}: definition change for {norm['concept_id']}: 'original' does not match the current "
                             "definition")
        out.append(norm)
    return out


def _key_changes(before, after):
    """{"EXID#index": (old, new)} for every accepted-answer change to an exercise item that existed before."""
    old = {e["id"]: e for e in before["exercises"]}
    out = {}
    for e in after["exercises"]:
        if e["id"] in old:
            for i, (a, b) in enumerate(zip(old[e["id"]]["items"], e["items"])):
                if a["accepted"] != b["accepted"]:
                    out[f"{e['id']}#{i}"] = (a["accepted"], b["accepted"])
    return out


def _operations_note(oid, before, after, staged):
    """ADVFL14R-17 / S-07: the self-review note is derived from the ACTUAL before/after difference, never from what a
    staged file declares."""
    ops = []
    bc = {c["concept_id"]: c for c in before["concepts"]}
    ac = after["concepts"]
    n = sum(bc[c["concept_id"]]["explanation"] != c["explanation"] for c in ac)
    if n:
        ops.append(f"{n} concept explanation(s) rewritten")
    findings = {d["concept_id"]: d["finding_id"] for d in staged.get("definition_changes") or []}
    for c in ac:
        if bc[c["concept_id"]]["definition"] != c["definition"]:
            ops.append(f"1 definition ({c['concept_id']}, {findings.get(c['concept_id'], 'UNLINKED')}) changed under "
                       "owner authorisation")
    for field in ("examples", "misconceptions", "exam_cues"):
        edited = sum(sum(x != y for x, y in zip(bc[c["concept_id"]][field], c[field])) for c in ac)
        added = sum(max(0, len(c[field]) - len(bc[c["concept_id"]][field])) for c in ac)
        if edited:
            ops.append(f"{edited} {field} item(s) edited")
        if added:
            ops.append(f"{added} {field} item(s) added")
    pairs = [("comparison point(s) edited", sum(sum(x != y for x, y in zip(p["points"], q["points"]))
                                                for p, q in zip(before["comparisons"], after["comparisons"]))),
             ("comparison(s) added", len(after["comparisons"]) - len(before["comparisons"])),
             ("summary item(s) edited", sum(x != y for x, y in zip(before["summary"], after["summary"]))),
             ("worked example(s) replaced", sum(x != y for x, y in zip(before["worked_examples"],
                                                                      after["worked_examples"]))),
             ("worked example(s) added", len(after["worked_examples"]) - len(before["worked_examples"])),
             ("exercise(s) added", len(after["exercises"]) - len(before["exercises"])),
             ("diagram(s) edited", sum((x["text"], x["text_alternative"]) != (y["text"], y["text_alternative"])
                                       for x, y in zip(before["diagrams"], after["diagrams"])))]
    old_ex = {e["id"]: e for e in before["exercises"]}
    items_edited = sum(sum((a["prompt"], a["explanation"]) != (b["prompt"], b["explanation"])
                           for a, b in zip(old_ex[e["id"]]["items"], e["items"]))
                       for e in after["exercises"] if e["id"] in old_ex)
    pairs.append(("exercise item(s) edited", items_edited))
    ops += [f"{n} {label}" for label, n in pairs if n]
    keys = _key_changes(before, after)
    if keys:
        ops.append(f"{len(keys)} exercise answer-key change(s) ({', '.join(sorted(keys))}), each with a recorded reason")
    defs_changed = any(bc[c["concept_id"]]["definition"] != c["definition"] for c in ac)
    preserved = ("Definitions and source references were preserved" if not defs_changed else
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
    problem = _chain_problem(data["applied"])
    if problem:
        raise ValueError(f"existing record {record}: hash chain broken: {problem}; nothing was written")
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
    if row["objective_id"] not in FL14_OBJECTIVES:
        return f"objective_id {row['objective_id']!r} is not an FL-14 objective"
    if Path(row["file"]).name != f"objective_{row['objective_id'].replace('.', '_')}.json":
        return "file does not belong to the row's objective"
    if "definition_changes" in row:
        if not isinstance(row["definition_changes"], list):
            return "definition_changes must be a list"
        for d in row["definition_changes"]:
            problem = _definition_record_problem(d, row["objective_id"])
            if problem:
                return f"definition change: {problem}"
    return None


def _definition_record_problem(d, oid):
    if not isinstance(d, dict) or set(d) != set(DEFINITION_CHANGE_FIELDS):
        return f"needs exactly the fields {DEFINITION_CHANGE_FIELDS}"
    if not all(isinstance(d[f], str) and d[f].strip() for f in DEFINITION_CHANGE_FIELDS):
        return "every field must be nonempty text"
    if d["objective_id"] != oid or not d["concept_id"].startswith(oid + "-"):
        return "objective/concept identity does not match the row"
    if (d["concept_id"], d["finding_id"]) not in DEFINITION_EDITS_APPROVED:
        return f"{d['concept_id']} under {d['finding_id']} is not an authorised definition change"
    if d["original"] == d["replacement"]:
        return "original and replacement are identical"
    return None


def _chain_problem(rows):
    """ADVFL14S-06: per objective, every recorded write starts where the previous one ended."""
    last = {}
    for n, r in enumerate(rows):
        prev = last.get(r["objective_id"])
        if prev is not None and r["sha256_before"] != prev:
            return f"row {n} ({r['objective_id']}) does not start at the previous write's sha256_after"
        last[r["objective_id"]] = r["sha256_after"]
    return None


# Owner rule (FL-14 r6 decision, 2026-11-16): the independent re-review advisory-fl14r6-20261116 left ADVFL14U-01/U-02
# (T-03 class: possible inconsistent ledger/recovery state) open, so writes to the PRODUCTION curriculum are disabled
# in code until a corrected tool passes independent review. Only an owner-authorised correction may change this.
PRODUCTION_WRITES_DISABLED = ("tools/apply_lesson_depth.py is disabled for the production curriculum (owner rule after "
                              "advisory-fl14r6-20261116: ADVFL14U-01/U-02 open); nothing was read or written")


def _protected_roots():
    return [Path(ROOT).resolve(), Path(curriculum.CURRICULUM_DIRECTORY).resolve(), Path(RECORD).parent.resolve()]


def _path_problem(path):
    """Why `path` may not be used while production writes are disabled, or None. Refused: any path that lexically or
    after resolving symlinks lies in the repository (curriculum, ledger, journal and all audit files live there), any
    symlink, and any existing file with more than one hard link (writing it could alter another directory entry)."""
    if path is None:
        return None
    p = Path(os.path.abspath(path))
    for candidate in (p, p.resolve()):
        if any(candidate == r or candidate.is_relative_to(r) for r in _protected_roots()):
            return f"{path} is a protected repository path"
    if p.is_symlink():
        return f"{path} is a symlink"
    if p.is_file() and p.stat().st_nlink > 1:
        return f"{path} has another hard link"
    return None


def _refuse_paths(paths):
    problems = [x for x in map(_path_problem, paths) if x]
    if problems:
        raise RuntimeError(f"{PRODUCTION_WRITES_DISABLED}: " + "; ".join(problems))


def _refuse_production(curriculum_dir, record, staged=()):
    """Containment, checked before any lock, ledger, journal, index or module is read: the production curriculum (also
    reached through a relative path, a symlink or another working directory) is refused, and so is every path this
    call could read or write that resolves into the repository, is a symlink or is hard-linked."""
    if curriculum_dir is None or Path(os.path.abspath(curriculum_dir)).resolve() == \
            Path(curriculum.CURRICULUM_DIRECTORY).resolve():
        raise RuntimeError(PRODUCTION_WRITES_DISABLED)
    cur, rec = Path(os.path.abspath(curriculum_dir)), Path(os.path.abspath(record)) if record is not None else None
    paths = [cur, cur / "index.json", *map(Path, staged)]
    if rec is not None:
        state = rec.parent
        paths += [rec, rec.with_name(rec.name + ".tmp"), rec.with_name(rec.name + ".fl14bak"), state,
                  state / JOURNAL_NAME, Path(str(state / JOURNAL_NAME) + ".tmp"), state / LOCK_NAME]
    _refuse_paths(paths)
    index = cur / "index.json"
    if index.is_file():
        for entry in json.loads(index.read_text(encoding="utf-8")).get("modules", []):
            target = cur / str(entry.get("file", ""))
            _refuse_paths([target, target.with_name(target.name + ".tmp"), target.with_name(target.name + ".fl14bak")])


def _journal_paths(journal):
    rec = journal.get("record") or {}
    return [x for e in journal.get("entries", []) for x in (e.get("target"), e.get("tmp"), e.get("backup"))] + \
        [rec.get("path"), rec.get("tmp"), rec.get("backup")]


def canonical_state_dir(curriculum_dir):
    """ADVFL14T-02: the ONE directory holding the ledger, journal and lock for a curriculum. The production curriculum
    uses docs/completion/fl14/; any other curriculum (test fixtures) uses its parent directory."""
    resolved = Path(curriculum_dir).resolve()
    if resolved == Path(curriculum.CURRICULUM_DIRECTORY).resolve():
        return RECORD.parent.resolve()
    return resolved.parent


def _require_canonical(curriculum_dir, record):
    want = canonical_state_dir(curriculum_dir)
    if Path(record).parent.resolve() != want:
        raise ValueError(f"the record for {curriculum_dir} must be in its canonical state directory {want} (one ledger, "
                         "journal and lock per curriculum); nothing was read or written")


def _write_journal(journal, journal_path):
    """Persist the journal atomically (write a temporary file, then replace)."""
    tmp = Path(str(journal_path) + ".tmp")
    tmp.write_text(json.dumps(journal, indent=1), encoding="utf-8")
    os.replace(tmp, journal_path)


def _hash(path):
    p = Path(path)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def _verify(journal, which):
    """Every target (and the record) must now hash to the journal's `which` value; raise otherwise."""
    bad = [e["target"] for e in journal["entries"] if _hash(e["target"]) != e[which]]
    if _hash(journal["record"]["path"]) != journal["record"][which]:
        bad.append(journal["record"]["path"])
    if bad:
        raise RuntimeError(f"state does not match the journal ({which}) for {bad}; recovery material kept")


def _restore(journal):
    """Restore every target and the record to their state before the batch, byte for byte. Every backup is verified
    against the recorded sha256 FIRST and every restored file after; any mismatch raises and keeps all material.
    Idempotent, so an interrupted restore can simply be repeated."""
    problems = [f"backup {e['backup']} missing or hash mismatch" for e in journal["entries"]
                if _hash(e["target"]) != e["sha_before"] and _hash(e["backup"]) != e["sha_before"]]
    rec = journal["record"]
    if rec["sha_before"] is not None and _hash(rec["path"]) != rec["sha_before"] \
            and _hash(rec["backup"]) != rec["sha_before"]:
        problems.append(f"record backup {rec['backup']} missing or hash mismatch")
    if problems:
        raise RuntimeError("cannot roll back: " + "; ".join(problems) + "; recovery material kept, nothing restored")
    for e in journal["entries"]:
        if _hash(e["target"]) != e["sha_before"]:
            Path(e["target"]).write_bytes(Path(e["backup"]).read_bytes())
    if rec["sha_before"] is None:
        Path(rec["path"]).unlink(missing_ok=True)
    elif _hash(rec["path"]) != rec["sha_before"]:
        Path(rec["path"]).write_bytes(Path(rec["backup"]).read_bytes())
    _verify(journal, "sha_before")


def _cleanup(journal, journal_path):
    """Remove temporaries and backups, then the journal LAST (a crash here leaves a journal recovery can finish)."""
    for entry in journal["entries"]:
        for key in ("tmp", "backup"):
            Path(entry[key]).unlink(missing_ok=True)
    for key in ("tmp", "backup"):
        if journal["record"].get(key):
            Path(journal["record"][key]).unlink(missing_ok=True)
    Path(str(journal_path) + ".tmp").unlink(missing_ok=True)
    Path(journal_path).unlink(missing_ok=True)


def _resolve(journal_path):
    """ADVFL14T-03: finish whatever transaction the PERSISTED journal describes. States and outcomes:
      preparing    nothing was replaced yet: verify originals, discard temporaries/backups      -> original
      prepared     replacements may have started: persist rolling_back FIRST, then restore     -> original
      rolling_back an abort or recovery was restoring: repeat the (idempotent) restore           -> original
      rolled_back  restore finished: verify originals, finish cleanup                           -> original
      committed    the commit marker is definitive: verify committed hashes, finish cleanup     -> committed
    Every step is idempotent and the journal is removed last, so an interruption at any point leaves a journal from
    which the same procedure completes. Any hash mismatch or unknown state raises and keeps all material."""
    journal_path = Path(journal_path)
    if not journal_path.exists():
        Path(str(journal_path) + ".tmp").unlink(missing_ok=True)  # an interrupted FIRST journal write: nothing else exists
        return None
    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    _refuse_paths(_journal_paths(journal))  # containment: a crafted journal cannot direct writes into the repository
    state = journal.get("state")
    if state == "preparing":
        _verify(journal, "sha_before")
    elif state in ("prepared", "rolling_back"):
        if state == "prepared":
            journal["state"] = "rolling_back"
            _write_journal(journal, journal_path)
        _restore(journal)
        journal["state"] = "rolled_back"
        _write_journal(journal, journal_path)
    elif state == "rolled_back":
        _verify(journal, "sha_before")
    elif state == "committed":
        _verify(journal, "sha_after")
    else:
        raise RuntimeError(f"journal {journal_path} has unknown state {state!r}; recovery material kept")
    _cleanup(journal, journal_path)
    return state


@contextlib.contextmanager
def _transaction_lock(state_dir):
    """ADVFL14S-04 / T-02: one exclusive OS lock per curriculum (in its canonical state directory), held from before
    the journal check and the ledger read until after cleanup, for every apply and recover."""
    path = Path(state_dir) / LOCK_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+")
    try:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"another apply or recover holds {path}; nothing was read or written") from None
        yield
    finally:
        handle.close()


def recover(curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD):
    """Finish an interrupted batch from its persisted journal state (see _resolve), under the curriculum's lock.
    Returns True if a journal was found."""
    _refuse_production(curriculum_dir, record)
    _require_canonical(curriculum_dir, record)
    with _transaction_lock(Path(record).parent):
        return _resolve(Path(record).parent / JOURNAL_NAME) is not None


def _check_continuity(rows, oid, before):
    """ADVFL14R-12: the target's latest recorded write must end at its current bytes (no unrecorded edit)."""
    mine = [r for r in rows if r["objective_id"] == oid]
    if mine and mine[-1]["sha256_after"] != hashlib.sha256(before).hexdigest():
        raise ValueError(f"record continuity broken for {oid}: its latest recorded write does not match the current "
                         "file; nothing was written")


def apply(paths, curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD, questions=None):
    """All-or-nothing batch. Plan (under the curriculum's lock, before any write): refuse a non-canonical record
    location or a pending journal; validate the existing ledger (rows, identities, nested records, chain); read each
    staged file once; refuse duplicates; build and validate every module; build, normalise and validate every new row
    and the combined chain. Commit through the persisted states preparing -> prepared -> committed (see _resolve);
    any failure or interruption is resolved by the same procedure recover() uses. Returns the new ledger rows."""
    _refuse_production(curriculum_dir, record, paths)
    if record is None:
        raise ValueError("a record path is required")
    record = Path(record)
    _require_canonical(curriculum_dir, record)
    with _transaction_lock(record.parent):
        return _apply_locked(paths, Path(curriculum_dir), record, questions)


def _apply_locked(paths, curriculum_dir, record, questions):
    journal_path = record.parent / JOURNAL_NAME
    if journal_path.exists():
        raise RuntimeError(f"an earlier apply was interrupted ({journal_path}); run recover() first")
    Path(str(journal_path) + ".tmp").unlink(missing_ok=True)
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
                      normalised_definition_changes(module, staged)))
    rows = []
    for t, b, a, oid, sp, sh, defs in plans:
        row = {"objective_id": oid, "file": str(t.relative_to(ROOT)) if t.is_relative_to(ROOT) else str(t),
               "staged": sp, "sha256_before": hashlib.sha256(b).hexdigest(),
               "sha256_after": hashlib.sha256(a).hexdigest(), "staged_sha256": sh,
               "applied_on": date.today().isoformat()}
        if defs:
            row["definition_changes"] = defs
        problem = _row_problem(row)  # ADVFL14T-04: new rows meet the same rules as existing ones, before any write
        if problem:
            raise ValueError(f"new ledger row for {oid} is invalid ({problem}); nothing was written")
        rows.append(row)
    problem = _chain_problem(existing["applied"] + rows)
    if problem:
        raise ValueError(f"the ledger with the new rows would break its hash chain ({problem}); nothing was written")
    new_record = dict(existing, applied=existing["applied"] + rows)
    record_after = json.dumps(new_record, indent=1) + "\n"
    record.parent.mkdir(parents=True, exist_ok=True)
    journal = {"state": "preparing", "entries": [{
        "target": str(t), "tmp": str(t.with_name(t.name + ".tmp")), "backup": str(t.with_name(t.name + ".fl14bak")),
        "sha_before": hashlib.sha256(b).hexdigest(), "sha_after": hashlib.sha256(a).hexdigest()}
        for t, b, a, *_rest in plans],
        "record": {"path": str(record), "tmp": str(record.with_name(record.name + ".tmp")),
                   "backup": str(record.with_name(record.name + ".fl14bak")) if record.exists() else None,
                   "sha_before": _hash(record), "sha_after": hashlib.sha256(record_after.encode("utf-8")).hexdigest()}}
    try:
        _write_journal(journal, journal_path)                      # 1. preparing: nothing replaced yet
        for entry, (t, b, a, *_rest) in zip(journal["entries"], plans):
            Path(entry["tmp"]).write_bytes(a)
            Path(entry["backup"]).write_bytes(b)
        if journal["record"]["backup"] is not None:
            Path(journal["record"]["backup"]).write_bytes(record.read_bytes())
        Path(journal["record"]["tmp"]).write_text(record_after, encoding="utf-8")
        journal["state"] = "prepared"
        _write_journal(journal, journal_path)                      # 2. prepared: backups verified-able on disk
        for entry in journal["entries"]:
            os.replace(entry["tmp"], entry["target"])
        os.replace(journal["record"]["tmp"], record)
        journal["state"] = "committed"
        _write_journal(journal, journal_path)                      # 3. committed: definitive
    except BaseException:
        _abort(journal_path)
        raise
    _resolve(journal_path)                                         # 4. verify and clean up (committed)
    return rows


def _abort(journal_path):
    """In-process failure or interruption: resolve the PERSISTED journal state exactly as recover() would (a committed
    marker is never rolled back; otherwise rolling_back is persisted before any restore). If this is interrupted too,
    the journal remains and recover() completes the same procedure."""
    _resolve(journal_path)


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
