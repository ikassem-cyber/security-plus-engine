"""Refactor stage V1 (design.md §3.2, MODES13-01): the ONE writer of content-version rows.

Every tool that changes an existing question or PBQ must record the change here, in the same operation, BEFORE the
content file is replaced. A row is an edge of the item's version graph (evidence.version_path):

  previous_fingerprint -> fingerprint_after            graded version (stem, options, key; PBQ: graded content)
  previous_display_fingerprint -> display_fingerprint_after   learner-visible MCQ version (adds explanations)

Rules (owner Q9 / OQ-1 / design §3.2; nothing here decides an open policy):
  * only a GRADED change can void evidence. A display-only change (an explanation, a distractor reason) never
    invalidates prior answers: it is forced to invalidates_prior_evidence = False.
  * a graded change invalidates prior evidence unless the caller states otherwise (conservative default, design §3.2):
    old answers then become SUPERSEDED (historical practice: schedule only, no current mastery credit, never regraded
    with the new key; OQ-1).
  * the tool computes every fingerprint and key index itself from the before/after content it holds; callers never
    type fingerprints by hand.
  * the ledger is validated (evidence.validate_content_revisions) and written atomically; a non-live ledger path must
    be given explicitly when the content is not the live bank (tests), so a tool can never record a temp-bank change
    in the live ledger.

Content only: no learner data is read or written here."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from security_plus_engine import evidence

LIVE_LEDGER = evidence.REVISIONS_PATH
DATA_ROOT = LIVE_LEDGER.parent
LIVE_BASELINE = evidence.BASELINE_PATH

# Design VER-02: every tools/*.py that writes item content, and how it records versions. A tool missing here fails
# tests/test_content_versions.ContentToolRegistryTests.
CONTENT_TOOLS = {
    "apply_revisions": "records",            # edits existing MCQs -> record_change per applied item
    "replace_pbq": "records",                # replaces a live PBQ -> record_change
    "new_items": "adds_items",               # new MCQs only; ROOT versions via add_roots + commit (VER-09)
    "new_pbqs": "adds_items",                # new PBQs only; ROOT versions via add_roots + commit (VER-09)
    "relabel_difficulty": "metadata_only",   # difficulty is in neither fingerprint; never voids evidence (design §3.2.4)
    "mr_install": "metadata_only",           # new items via new_items + reviewer evidence levels (not in fingerprints)
    "apply_batch_review": "staging_only",    # writes tools/acronym_supplement_batches/ (not live content)
    "apply_hard_review": "staging_only",     # writes tools/hard_batches/ (not live content)
    "integrate_acronym_batch": "staging_only",  # writes tools/acronym_supplement_batches/
    "apply_c1_batch": "lessons_only",        # lesson definitions; no answer evidence attaches to them
    # (FL-14's "apply_lesson_depth" was REMOVED on 2026-11-16 by owner decision; its entry is gone because the
    #  registry test requires every listed tool file to exist. It is preserved in Git history only.)
    # Historical one-off tools, RETIRED: they rewrite existing live items WITHOUT recording versions (and the two
    # *_source generators would overwrite later revisions). Running one is refused (retired_tool_guard);
    # tests/test_round13.RevisionIntegrityTests stays the backstop.
    "apply_review_changes": "retired",
    "apply_pbq0001_extension": "retired",
    "hard_bank_source": "retired",
    "acronym_supplement_source": "retired",
    "pbq_source_network_and_incident": "retired",      # stale PBQ generators (advisory ADV-04): write to any
    "pbq_source_controls_and_resilience": "retired",   # path given, so they refuse unconditionally
    # Ledger tools. seed_content_revisions rebuilt the ledger from old batch files and would DROP rows recorded here:
    # retired. revision_key_preserved skips rows this module wrote (field "tool").
    "seed_content_revisions": "retired",
    "revision_key_preserved": "ledger_maintenance",
}


class RetiredToolError(SystemExit):
    pass


def retired_tool_guard(name: str, target_paths=()) -> None:
    """Refuse a retired content tool whose targets include the live bank (design §3.2: it writes no version rows).
    Targets outside the live data directory (temp fixtures in tests) are allowed."""
    live = DATA_ROOT.resolve()
    for p in target_paths or ():
        rp = Path(p).resolve()
        if rp == live or live in rp.parents:
            raise RetiredToolError(f"{name} is retired: it changes live content without recording content-version "
                                   "rows (MODES13-01). Use tools/apply_revisions.py (MCQs) or tools/replace_pbq.py "
                                   "(PBQs), which record them.")


def _q(item, name):
    return item.get(name) if isinstance(item, dict) else getattr(item, name, None)


def _key_index(item):
    k = _q(item, "correct_answer")
    return k if isinstance(k, int) and not isinstance(k, bool) else None


def change_row(kind: str, before, after, *, tool: str, reason: str, invalidates: bool | None = None,
               batch: str | None = None, judgement: str = "engine_agent_unreviewed", at: datetime | None = None):
    """The revision row documenting before -> after, or None when nothing learner-visible changed.
    kind: "mcq" or "pbq". Raises ValueError on an identity change or an unusable item."""
    if kind not in ("mcq", "pbq"):
        raise ValueError(f"unknown kind {kind!r}")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("a revision needs a reason")
    if not isinstance(tool, str) or not tool:
        raise ValueError("a revision must name the tool that made it")
    if invalidates is not None and type(invalidates) is not bool:
        raise ValueError("invalidates must be True, False or None")
    id_key = "question_id" if kind == "mcq" else "pbq_id"
    ident = _q(before, id_key)
    if not isinstance(ident, str) or not ident or _q(after, id_key) != ident:
        raise ValueError("before and after must be the same item")
    if kind == "mcq":
        before, after = loaded_view(before), loaded_view(after)
        g0, g1 = evidence.content_fingerprint(before), evidence.content_fingerprint(after)
        if g0 is None or g1 is None:
            raise ValueError(f"{ident}: not a gradable MCQ (prompt/options/key)")
        d0, d1 = evidence.display_fingerprint(before), evidence.display_fingerprint(after)
    else:
        g0, g1 = evidence.pbq_fingerprint(before), evidence.pbq_fingerprint(after)
        d0 = d1 = None
        if invalidates is False:
            # advisory ADV-03: a PBQ has no key index, so the graph can never treat its edge as gradable; a
            # "non-invalidating" PBQ row would silently supersede anyway. Refuse rather than mislead.
            raise ValueError(f"{ident}: a non-invalidating PBQ revision is not supported (PBQ grading equivalence "
                             "is not checked); omit invalidates_prior_evidence")
    if g0 == g1 and d0 == d1:
        return None
    graded = g0 != g1
    if not graded:
        inv = False  # owner Q9: only a graded change voids evidence; an explanation fix never does
    else:
        inv = True if invalidates is None else invalidates
    at = at or datetime.now(timezone.utc)
    if at.tzinfo is None:
        raise ValueError("revised_at must be timezone-aware")
    # ADV2-02: microsecond timestamps make same-second ties rare; the orphan check also orders ties by ledger position
    row = {"question_id": ident, "revised_at": at.isoformat(timespec="microseconds"), "invalidates_prior_evidence": inv,
           "reason": reason.strip(), "tool": tool, "judgement": judgement,
           # advisory ADV-02: a PBQ answer may carry any fingerprint form evidence.pbq_fingerprints accepts (round-9
           # sorted form, legacy whole-record form); every form of the old version is invalidated, else those
           # records would fall out of the graph ("unknown") instead of becoming superseded practice (OQ-1)
           "invalidated_fingerprints": (sorted(evidence.pbq_fingerprints(before) | {g0}) if kind == "pbq" else [g0])
                                       if inv else [],
           "previous_fingerprint": g0, "fingerprint_after": g1}
    if batch:
        row["batch"] = batch
    if kind == "mcq":
        k0, k1 = _key_index(before), _key_index(after)
        row.update(previous_display_fingerprint=d0, display_fingerprint_after=d1, previous_key_index=k0,
                   key_index_after=k1,
                   # same keyed option INDEX (revision_key_preserved.py's definition); meaning is the reviewer's call
                   key_preserved=k0 == k1)
    return row


def loaded_view(q):
    """A bank RECORD (dict from a JSON file) as the engine sees it after loading: main.Question with its defaults
    (option_explanations [], selection_explanation ""), so fingerprints computed here equal the ones the engine and
    the committed baseline compute (a dict with the loader's field defaults filled in). A non-dict is returned
    unchanged. (Found when the first live apply produced display
    fingerprints that disagreed with the baseline for items without a selection_explanation.)"""
    if not isinstance(q, dict):
        return q
    import dataclasses
    from security_plus_engine.main import Question
    out = dict(q)
    for f in dataclasses.fields(Question):  # the loader's defaults for fields the record leaves out
        if f.name not in out:
            if f.default is not dataclasses.MISSING:
                out[f.name] = f.default
            elif f.default_factory is not dataclasses.MISSING:
                out[f.name] = f.default_factory()
    return out


def _is_live(path: Path) -> bool:
    live = DATA_ROOT.resolve()
    rp = Path(path).resolve()
    return rp == live or live in rp.parents


def ledger_for(content_paths, revisions_path=None) -> Path:
    """The ledger a change to `content_paths` is recorded in. Live content -> the live ledger (an explicit path must
    then BE the live ledger); non-live content (tests, fixtures) -> an explicit non-live path is REQUIRED."""
    paths = [Path(p) for p in content_paths]
    live = [p for p in paths if _is_live(p)]
    if live and len(live) != len(paths):
        raise ValueError("a change may not mix live and non-live content files")
    if live:
        if revisions_path is not None and Path(revisions_path).resolve() != LIVE_LEDGER.resolve():
            raise ValueError("live content changes must be recorded in the live revision ledger")
        return LIVE_LEDGER
    if revisions_path is None:
        raise ValueError("non-live content: pass an explicit revisions_path (never the live ledger)")
    if Path(revisions_path).resolve() == LIVE_LEDGER.resolve():
        raise ValueError("refusing to record a non-live content change in the live revision ledger")
    return Path(revisions_path)


def baseline_for(content_paths, baseline_path=None) -> Path:
    """VER-09: the content baseline new items' ROOT versions are recorded in; same rule as ledger_for (live content ->
    the live baseline only; non-live content -> an explicit non-live path is required; never mixed)."""
    paths = [Path(p) for p in content_paths]
    live = [p for p in paths if _is_live(p)]
    if live and len(live) != len(paths):
        raise ValueError("a change may not mix live and non-live content files")
    if live:
        if baseline_path is not None and Path(baseline_path).resolve() != LIVE_BASELINE.resolve():
            raise ValueError("live content roots must be recorded in the live content baseline")
        return LIVE_BASELINE
    if baseline_path is None:
        raise ValueError("non-live content: pass an explicit baseline_path (never the live baseline)")
    if Path(baseline_path).resolve() == LIVE_BASELINE.resolve():
        raise ValueError("refusing to record non-live content in the live content baseline")
    return Path(baseline_path)


def require_distinct(*paths) -> None:
    """Advisory ADV4-03: the files one commit writes must be distinct after resolution. A baseline_path equal to the
    bank file would otherwise collapse into one dict entry and the item would install with no root."""
    resolved = [Path(p).resolve() for p in paths]
    if len(set(resolved)) != len(resolved):
        raise ValueError("a commit's output files must be distinct (baseline, content, subskills and manifest paths "
                         "overlap)")


def add_roots(path, *, mcqs=(), pbqs=()) -> str:
    """VER-09: the baseline text with a ROOT version for each newly installed item: MCQ graded + display fingerprints
    of the item as the loader will see it (loaded_view), PBQ graded fingerprint. An id that already has a root is
    refused (a root never replaces a recorded version; a changed item needs a revision row). Same file format as
    tools/content_baseline.py writes. Raises ValueError; writes nothing."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema": 1, "mcq": {}, "pbq": {}}
    if not (isinstance(data, dict) and isinstance(data.get("mcq"), dict) and isinstance(data.get("pbq"), dict)):
        raise ValueError(f"{path}: not a content baseline")
    for q in mcqs:
        view = loaded_view(q)
        qid = _q(view, "question_id")
        if not isinstance(qid, str) or qid in data["mcq"]:
            raise ValueError(f"{qid!r}: already has a root version (or no id); refusing to replace it")
        data["mcq"][qid] = {"graded": evidence.content_fingerprint(view), "display": evidence.display_fingerprint(view)}
    for p in pbqs:
        pid = p.get("pbq_id") if isinstance(p, dict) else None
        if not isinstance(pid, str) or pid in data["pbq"]:
            raise ValueError(f"{pid!r}: already has a root version (or no id); refusing to replace it")
        data["pbq"][pid] = {"graded": evidence.pbq_fingerprint(p)}
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def unrooted(baseline, questions, pbqs) -> list[str]:
    """VER-09: installed items with no root version in the baseline. evidence.revision_integrity treats an item absent
    from the baseline as new and checks nothing about it, so every installed item must have a root."""
    base = baseline if isinstance(baseline, dict) else {}
    problems = [f"{evidence._field(q, 'question_id')}: installed MCQ has no root version in the content baseline"
                for q in questions if evidence._field(q, "question_id") not in (base.get("mcq") or {})]
    problems += [f"{p.get('pbq_id')}: installed PBQ has no root version in the content baseline"
                 for p in pbqs or () if isinstance(p, dict) and p.get("pbq_id") not in (base.get("pbq") or {})]
    return problems


def prepare_ledger(rows, path: Path) -> str:
    """The new ledger text with `rows` appended, validated; raises ValueError (nothing written) on any problem."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"revisions": []}
    if not isinstance(data, dict) or not isinstance(data.get("revisions"), list):
        raise ValueError(f"{path}: not a revision ledger")
    data["revisions"].extend(rows)
    problems = evidence.validate_content_revisions(data)
    if problems:
        raise ValueError("revision ledger would be invalid: " + "; ".join(problems[:5]))
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def atomic_write(path, text: str) -> None:
    """Temp file in the same directory + fsync + os.replace (a crash never leaves a half-written file)."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, (path.stat().st_mode & 0o777) if path.exists() else 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


class IncompleteRecovery(RuntimeError):
    """A failed commit could not restore every file; the message lists them. Run tools/content_baseline.py --check."""


def commit(ledger: Path | None, ledger_text: str | None, writes: dict) -> None:
    """Advisory ADV-01 / ADV2-01: write the ledger, then every content file. On ANY failure (including Ctrl-C after a
    replace completed) restore EVERY file that was attempted, in reverse order (the ledger last), to its original bytes,
    trying all of them even if one restore fails; then re-raise, or raise IncompleteRecovery naming the files that
    could not be restored. Restoring a file whose replace never happened rewrites the same bytes (harmless). A hard
    crash can still leave an orphan row; evidence.revision_integrity reports that state."""
    plan = ([(Path(ledger), ledger_text)] if ledger_text is not None else []) + \
        [(Path(p), t) for p, t in writes.items()]
    originals = {p: (p.read_bytes() if p.exists() else None) for p, _ in plan}
    attempted = []
    try:
        for path, text in plan:
            attempted.append(path)  # before the write: a replace that completes and then raises is still restored
            atomic_write(path, text)
    except BaseException as exc:
        failed = []
        for path in reversed(attempted):
            try:
                old = originals[path]
                if old is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic_write(path, old.decode("utf-8"))
            except BaseException as rexc:  # keep going: the ledger (restored last) matters most
                failed.append(f"{path}: {type(rexc).__name__}: {rexc}")
        if failed:
            raise IncompleteRecovery("commit failed and these files could not be restored: " + "; ".join(failed)) \
                from exc
        raise
