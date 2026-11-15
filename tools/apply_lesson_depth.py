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
           "estimated_minutes", "notes"}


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
    out["exercises"] = out["exercises"] + list(staged.get("exercises_add") or [])
    minutes = staged.get("estimated_minutes")
    if type(minutes) is not int or minutes < module["estimated_minutes"]:
        raise ValueError(f"{oid}: estimated_minutes must be an int not lower than {module['estimated_minutes']}")
    out["estimated_minutes"] = minutes
    out["module_status"] = "agent_draft"
    if CAVEAT not in out["caveats"]:
        out["caveats"] = out["caveats"] + [CAVEAT]
    out["review"]["reviews"] = out["review"]["reviews"] + [{
        "type": "agent_self_review", "reviewer": "Claude Code author agent (FL-14)", "date": date.today().isoformat(),
        "outcome": (f"FL-14 lesson deepening of objective {oid}: every concept explanation rewritten to teach a "
                    f"beginner (what it is, how it works, why it matters, how it relates to neighbouring concepts), "
                    f"{len(worked)} worked example(s) and {len(staged.get('exercises_add') or [])} exercise(s) added. "
                    "Definitions, misconceptions, exam cues, source references and all questions unchanged. "
                    "Checked by the author only against the official objective and the module's listed sources; "
                    "awaiting independent review (module set to agent_draft)."),
        "findings": [{"summary": "New explanatory text is AI-written and not yet independently reviewed.",
                      "resolution": "retained_as_caveat"}]}]
    return out


def apply(paths, curriculum_dir=curriculum.CURRICULUM_DIRECTORY, record=RECORD, questions=None):
    """Validate every staged file first; write modules (atomically, each) only if all validate. Returns the record."""
    if questions is None:
        from security_plus_engine.main import QUESTIONS as questions  # noqa: N811
    blueprint = curriculum.load_blueprint()
    plans = []
    for p in paths:
        staged = json.loads(Path(p).read_text(encoding="utf-8"))
        module = curriculum.load_module(staged.get("objective_id"), curriculum_dir)
        revised = build(module, staged)
        errors = curriculum.validate_module(revised, blueprint, questions)
        if errors:
            raise ValueError(f"{staged['objective_id']}: revised module does not validate: {errors[:5]}")
        entry = next(m for m in curriculum.load_index(curriculum_dir)["modules"]
                     if m["objective_id"] == staged["objective_id"])
        target = Path(curriculum_dir) / entry["file"]
        before = target.read_text(encoding="utf-8")
        after = json.dumps(revised, indent=2, ensure_ascii=True) + "\n"  # the modules' existing format
        plans.append((target, before, after, staged["objective_id"], p))
    rows = []
    for target, before, after, oid, p in plans:
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(after, encoding="utf-8")
        os.replace(tmp, target)
        rows.append({"objective_id": oid, "file": str(target.relative_to(ROOT)) if target.is_relative_to(ROOT)
                     else str(target), "staged": str(p), "sha256_before": _sha(before), "sha256_after": _sha(after),
                     "staged_sha256": _sha(Path(p).read_text(encoding="utf-8")), "applied_on": date.today().isoformat()})
    if record is not None:
        old = json.loads(Path(record).read_text(encoding="utf-8")) if Path(record).exists() else {"applied": []}
        old["applied"] += rows
        Path(record).parent.mkdir(parents=True, exist_ok=True)
        Path(record).write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8")
    return rows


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
