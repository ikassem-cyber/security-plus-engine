"""Shared evidence rules (Codex audit CX-3, CX-4, CX-6, CX-7; 2026-11-08). Pure helpers plus one locked ledger writer.

  content_fingerprint(q)        a short hash of an assessment item's stem, options and keyed option text; recorded on
                                new attempts (history.create_attempt_record) so a later edit can be told apart
  load_content_revisions()      data/content_revisions.json: revisions that changed what an item tests or keys
  evidence_blocker(q, attempt)  why an attempt is NOT mastery/readiness evidence (provisional, unreviewed, retired,
                                superseded_version), or None. Blocked attempts still count as EXPOSURE (the item was
                                shown and its answer revealed), never as positive or negative evidence
  exposure_times(...)           {item_id: [times]} from ANY attempt (provisional, unreviewed, retired or superseded
                                included), mock items and the exposure ledger: "seen" never depends on eligibility
  record_exposures(...)         locked, idempotent append to the exposure ledger (data dir, exposure_ledger.json),
                                written when mock items are shown or an unfinished mock is archived
  cognitive_level(q)            one accessor for an item's cognitive level: the reviewed evidence level when present,
                                else an explicit, flagged label fallback (mastery, readiness and coverage all use it)
History files are never modified by this module; the ledger is a separate append-only file.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from security_plus_engine import history as hist
from security_plus_engine.learning import is_retired, utc_time

VALIDATED = {"independent_agent_reviewed", "human_verified"}
REVISIONS_PATH = Path(__file__).resolve().parent / "data" / "content_revisions.json"
LEDGER_NAME = "exposure_ledger.json"
_REVISIONS_CACHE = {}


# --------------------------------------------------------------------------- content versions (CX-3)

def _field(q, name, default=None):
    return q.get(name, default) if isinstance(q, dict) else getattr(q, name, default)


def content_fingerprint(q) -> str | None:
    """'sha256:<16 hex>' over the stem, the options and the keyed option text, or None for objects without them
    (lightweight test doubles). Whitespace-normalised so reformatting a file does not change it."""
    prompt, options, key = _field(q, "prompt"), _field(q, "options"), _field(q, "correct_answer")
    if not isinstance(prompt, str) or not isinstance(options, (list, tuple)) or not isinstance(key, int) \
            or isinstance(key, bool) or not 1 <= key <= len(options):
        return None
    norm = lambda s: " ".join(str(s).split())  # noqa: E731
    payload = json.dumps({"prompt": norm(prompt), "options": [norm(o) for o in options],
                          "key": norm(options[key - 1]), "key_index": key}, sort_keys=True, ensure_ascii=False)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


BASELINE_PATH = Path(__file__).resolve().parent / "data" / "content_baseline.json"
MCQ_DISPLAY_FIELDS = ("prompt", "options", "correct_answer", "explanation", "option_explanations",
                      "selection_explanation")


def display_fingerprint(q) -> str:
    """Round 13 (owner Q9): 'sha256:<16 hex>' over every learner-visible MCQ field (the graded fields plus the
    explanations). A change here without a revision row is detected by revision_integrity; only a GRADED change
    (content_fingerprint) voids evidence."""
    payload = json.dumps({k: _field(q, k) for k in MCQ_DISPLAY_FIELDS}, sort_keys=True, ensure_ascii=False,
                         default=str)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def content_baseline(questions, pbqs) -> dict:
    """The fingerprint baseline of a bank: {"mcq": {qid: {"graded", "display"}}, "pbq": {pid: {"graded"}}}."""
    return {"schema": 1,
            "mcq": {_field(q, "question_id"): {"graded": content_fingerprint(q), "display": display_fingerprint(q)}
                    for q in questions},
            "pbq": {p["pbq_id"]: {"graded": pbq_fingerprint(p)} for p in pbqs if isinstance(p, dict)}}


def load_content_baseline(path: Path = BASELINE_PATH) -> dict:
    """The committed baseline (data/content_baseline.json; regenerate with tools/content_baseline.py after recording a
    revision). A missing file is an empty baseline."""
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"mcq": {}, "pbq": {}}


# --------------------------------------------------------------------------- round 14 (A2): the version graph
# Investigation #3 §6.3 (R3-7). Per item, the nodes are graded fingerprints and every revision row is an EDGE
# previous_fingerprint -> fingerprint_after. An edge is GRADABLE (an answer on its source version may be graded with
# the key of its target) only when it does not invalidate evidence AND it kept the key (`key_preserved` true, recorded
# by tools/revision_key_preserved.py from the revision's own before/after content; unknown means "not preserved").
# Display-only rows are edges previous_display_fingerprint -> display_fingerprint_after of the display graph.
# "Named in some row" never means "documented transition" or "gradable" any more.

def _edges(revisions, ident, display=False):
    """{source: [(target, gradable)]} for the item's graded (or display) version graph."""
    out = defaultdict(list)
    src_key, dst_key = ("previous_display_fingerprint", "display_fingerprint_after") if display else \
        ("previous_fingerprint", "fingerprint_after")
    for row in (revisions or {}).get(ident, ()):
        if not isinstance(row, dict):
            continue
        a, b = row.get(src_key), row.get(dst_key)
        if isinstance(a, str) and isinstance(b, str) and a != b:
            out[a].append((b, row.get("invalidates_prior_evidence") is False and row.get("key_preserved") is True))
    return out


def version_path(revisions, ident, src, targets, display=False):
    """None when no chain of revision rows leads from version `src` to one of `targets`; else "gradable" (some path
    whose every edge is gradable) or "not_gradable" (every path crosses an invalidating or key-moving edge)."""
    if src in targets:
        return "gradable"
    edges = _edges(revisions, ident, display)
    seen, frontier, found = set(), [(src, True)], None
    while frontier:
        node, clean = frontier.pop()
        if (node, clean) in seen:
            continue
        seen.add((node, clean))
        if node in targets:
            if clean:
                return "gradable"
            found = "not_gradable"
            continue
        for nxt, ok in edges.get(node, ()):
            frontier.append((nxt, clean and ok))
    return found


def version_class(revisions, ident, fp, current, stamp=None) -> str | None:
    """How the version `fp` an answer recorded relates to the item's current version(s) `current` (a set):
      "current"     fp is the current version;
      "gradable"    a documented path of gradable edges leads to the current version (grade with the current key);
      "superseded"  fp is invalidated by a revision row, or every documented path to the current version crosses an
                    invalidating or key-moving edge: a STATUS (historical practice: it shapes the schedule, never
                    mastery; never graded with the current key; its outcome is checked against fp's OWN key when the
                    ledger recovers it, version_key);
      "unknown"     no documented path and no invalidation: an unidentified version (non-conforming:
                    unverified_version). An old revision row never waives a LATER unrecorded edit (CYC13-05).
    None when there is no fingerprint or no current version to compare (a legacy row / a test double)."""
    if not isinstance(fp, str) or not fp or not current:
        return None
    rows = [r for r in (revisions or {}).get(ident, ()) if isinstance(r, dict)]
    if any(r.get("invalidates_prior_evidence") and fp in (r.get("invalidated_fingerprints") or ()) for r in rows):
        return "superseded"  # an explicit invalidation wins, even of the current content (a grading-rule revision)
    if fp in current:
        return "current"
    path = version_path(revisions, ident, fp, current)
    if path == "gradable":
        return "gradable"
    if path == "not_gradable":
        return "superseded"
    return "unknown"  # OQ-1 (owner 2026-11-11): a version outside the graph is never assumed; it is rejected


def version_key(revisions, ident, fp):
    """The keyed option index of version `fp`, when the ledger recovers it (previous_key_index of a row leaving fp,
    key_index_after of a row entering it; recorded from each revision's batch content), else None."""
    for row in (revisions or {}).get(ident, ()):
        if not isinstance(row, dict):
            continue
        for fkey, kkey in (("previous_fingerprint", "previous_key_index"), ("fingerprint_after", "key_index_after")):
            k = row.get(kkey)
            if row.get(fkey) == fp and isinstance(k, int) and not isinstance(k, bool):
                return k
    return None


def _time_only(row):
    """A revision row that names no version at all (a grading-rule or legacy time-only row)."""
    return not any(row.get(k) for k in ("previous_fingerprint", "fingerprint_after", "invalidated_fingerprints"))


def record_version(revisions, ident, attempt, current):
    """(answered fingerprint or None, version class) of a record (OQ-1 owner decision 2026-11-11):
      * a recorded fingerprint is classified by version_class (outside the graph: "unknown", rejected);
      * a legacy record WITHOUT a fingerprint answered the version current at its time: the previous_fingerprint of the
        earliest revision after it (classified like a recorded one); a later TIME-ONLY invalidating row (it names no
        version: a grading-rule change), or a first later row naming no version that invalidates or moved the key,
        supersedes it; no later row: the current version (None)."""
    rows = [r for r in (revisions or {}).get(ident, ()) if isinstance(r, dict)]
    stamp = utc_time(attempt.get("shown_at")) or utc_time(attempt.get("timestamp"))
    later = sorted((r for r in rows if isinstance(r.get("revised_at"), datetime) and stamp is not None
                    and stamp < r["revised_at"]), key=lambda r: r["revised_at"])
    fp = attempt.get("content_fingerprint") if isinstance(attempt.get("content_fingerprint"), str) else None
    if fp:
        return fp, version_class(revisions, ident, fp, current, stamp)
    if not later:
        return None, None
    if any(r.get("invalidates_prior_evidence") and _time_only(r) for r in later):
        return None, "superseded"
    first = later[0].get("previous_fingerprint")
    if isinstance(first, str) and first:
        return first, version_class(revisions, ident, first, current, stamp)
    return None, "superseded" if any(r.get("invalidates_prior_evidence") or r.get("key_preserved") is not True
                                     for r in later) else "gradable"


def revision_integrity(baseline, questions, pbqs, revisions) -> list[str]:
    """Round 13 (owner Q9), round 14 (A2, CYC13-05): every item whose graded or learner-visible content differs from
    the baseline WITHOUT a documented TRANSITION: a chain of revision rows of that item from the baseline version to
    the current one (graded: previous_fingerprint -> fingerprint_after; display-only:
    previous_display_fingerprint -> display_fingerprint_after; a graded transition whose last row records a
    display_fingerprint_after must end at the current display version). A row merely NAMING the baseline version
    waives nothing. [] when the bank and the ledger agree. Items new since the baseline are not changes."""
    problems = []

    def display_ok(qid, old_display, graded, display):
        if version_path(revisions, qid, old_display, {display}, display=True):
            return True
        ends = [r for r in (revisions or {}).get(qid, ()) if isinstance(r, dict) and r.get("fingerprint_after") == graded]
        return any(r.get("display_fingerprint_after") in (None, display)
                   or version_path(revisions, qid, r["display_fingerprint_after"], {display}, display=True)
                   for r in ends) and graded != (baseline.get("mcq") or {}).get(qid, {}).get("graded")
    for q in questions:
        qid = _field(q, "question_id")
        old = (baseline.get("mcq") or {}).get(qid)
        if not old:
            continue
        graded, display = content_fingerprint(q), display_fingerprint(q)
        if old.get("graded") != graded and not version_path(revisions, qid, old.get("graded"), {graded}):
            problems.append(f"{qid}: graded content changed from {old.get('graded')} to {graded} without a revision "
                            "row chain documenting the transition")
        elif old.get("display") != display and not display_ok(qid, old.get("display"), graded, display):
            problems.append(f"{qid}: learner-visible content changed from {old.get('display')} to {display} without "
                            "a revision row documenting the transition")
    # Advisory ADV-01 (2026-11-12): an ORPHAN row (its write interrupted before the content changed) must not hide.
    # The LATEST row of an item that names a target version must end at the item's current version.
    def orphan(ident, current, field):
        rows = [r for r in (revisions or {}).get(ident, ()) if isinstance(r, dict) and isinstance(r.get(field), str)
                and isinstance(r.get("revised_at"), datetime)]
        if rows:
            # ADV2-02: equal timestamps are ordered by position in the ledger (rows are only ever appended)
            last = max(enumerate(rows), key=lambda nr: (nr[1]["revised_at"], nr[0]))[1]
            if last[field] not in current:
                problems.append(f"{ident}: its latest revision row ends at {last[field]} but the current version is "
                                f"{sorted(current)} (an interrupted or unapplied revision?)")
    for q in questions:
        qid = _field(q, "question_id")
        orphan(qid, {content_fingerprint(q)}, "fingerprint_after")
        orphan(qid, {display_fingerprint(q)}, "display_fingerprint_after")
    for p in pbqs or ():
        if isinstance(p, dict):
            orphan(p.get("pbq_id"), pbq_fingerprints(p), "fingerprint_after")
    for p in pbqs or ():
        if not isinstance(p, dict):
            continue
        old = (baseline.get("pbq") or {}).get(p.get("pbq_id"))
        if old and old.get("graded") != pbq_fingerprint(p) and not version_path(
                revisions, p["pbq_id"], old.get("graded"), pbq_fingerprints(p)):
            problems.append(f"{p['pbq_id']}: content changed from {old.get('graded')} without a revision row chain "
                            "documenting the transition")
    return problems


def load_content_revisions(path: Path = REVISIONS_PATH) -> dict:
    """{question_id: [{"revised_at": datetime, "invalidates_prior_evidence": bool, "reason": str,
    "invalidated_fingerprints": [...]}, ...]}. A missing file = no revisions. Malformed rows raise ValueError: a
    revision ledger must never be silently ignored."""
    path = Path(path)
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return {}
    key = (str(path), stamp)
    if key not in _REVISIONS_CACHE:
        data = json.loads(path.read_text(encoding="utf-8"))
        problems = validate_content_revisions(data)
        if problems:
            raise ValueError(f"Invalid content revision ledger {path}: " + "; ".join(problems[:5]))
        out = defaultdict(list)
        for row in data["revisions"]:
            out[row["question_id"]].append({**row, "revised_at": utc_time(row["revised_at"])})
        _REVISIONS_CACHE.clear()
        _REVISIONS_CACHE[key] = dict(out)
    return _REVISIONS_CACHE[key]


def validate_content_revisions(data) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("revisions"), list):
        return ["the file must be an object with a 'revisions' list"]
    problems = []
    for n, row in enumerate(data["revisions"]):
        if not isinstance(row, dict):
            problems.append(f"row {n} is not an object")
            continue
        if not isinstance(row.get("question_id"), str) or not row["question_id"]:
            problems.append(f"row {n} needs a question_id")
        if utc_time(row.get("revised_at")) is None:
            problems.append(f"row {n} needs an aware ISO-8601 revised_at")
        if type(row.get("invalidates_prior_evidence")) is not bool:
            problems.append(f"row {n} invalidates_prior_evidence must be true or false")
        if not isinstance(row.get("reason"), str) or not row["reason"].strip():
            problems.append(f"row {n} needs a reason")
        fps = row.get("invalidated_fingerprints", [])
        if not isinstance(fps, list) or not all(isinstance(f, str) for f in fps):
            problems.append(f"row {n} invalidated_fingerprints must be a list of strings")
        # round 14 (A2): the version-graph fields, when present
        if "key_preserved" in row and type(row["key_preserved"]) is not bool:
            problems.append(f"row {n} key_preserved must be true or false")
        for k in ("previous_key_index", "key_index_after"):
            if k in row and not (isinstance(row[k], int) and not isinstance(row[k], bool) and row[k] >= 1):
                problems.append(f"row {n} {k} must be an option number")
        for k in ("previous_fingerprint", "fingerprint_after", "previous_display_fingerprint",
                  "display_fingerprint_after"):
            if row.get(k) is not None and not isinstance(row[k], str):
                problems.append(f"row {n} {k} must be a string")
    return problems


def superseded(q, attempt, revisions=None, current=None) -> bool:
    """True when the attempt answered a version of `q` whose key is unknown now (round 14, A2: version_class
    "superseded"): an invalidated version, a version whose every documented path to the current one crosses an
    invalidating or key-moving revision, or (outside the graph) one answered before an evidence-invalidating
    revision. `current`: the set of current fingerprints (default {content_fingerprint(q)}; PBQs pass
    pbq_fingerprints). A legacy record without a fingerprint keeps the time model: superseded when dated before a
    revision that invalidates evidence or moved the key."""
    revisions = load_content_revisions() if revisions is None else revisions
    ident = _field(q, "question_id")
    rows = [r for r in revisions.get(ident, ()) if isinstance(r, dict)]
    if not rows:
        return False
    if current is None:
        current = {content_fingerprint(q)} - {None}
    fp = attempt.get("content_fingerprint") if isinstance(attempt.get("content_fingerprint"), str) else None
    stamp = utc_time(attempt.get("timestamp"))
    if current:
        return record_version(revisions, ident, attempt, current)[1] == "superseded"
    breaking = [r for r in rows if r.get("invalidates_prior_evidence") or r.get("key_preserved") is not True]
    if fp and any(fp in r.get("invalidated_fingerprints", ()) for r in breaking if r.get("invalidates_prior_evidence")):
        return True
    if not breaking:
        return False
    return stamp is None or any(isinstance(r.get("revised_at"), datetime) and stamp < r["revised_at"]
                                for r in breaking)


def evidence_blocker(q, attempt, revisions=None, policy=None) -> str | None:
    """Why `attempt` on `q` is NOT mastery/readiness evidence, or None when it is. Order: provisional, unreviewed,
    retired, superseded_version. Policy v6 flags (mastery_policy_v1.json): retired_items_exposure_only and
    content_revisions_invalidate (both true; false reproduces v5, where retired history and old versions counted)."""
    policy = policy or {}
    if attempt.get("provisional"):
        return "provisional"
    if (_field(q, "content_review") or {}).get("status", "agent_draft") not in VALIDATED:
        return "unreviewed"
    if policy.get("retired_items_exposure_only", True) and is_retired(q):
        return "retired"
    if policy.get("content_revisions_invalidate", True) and superseded(q, attempt, revisions):
        return "superseded_version"
    return None


# --------------------------------------------------------------------------- one eligibility verdict (CDX0-02..08)

STATUS_BLOCKERS = ("no_timestamp", "future", "unknown_item", "provisional", "unreviewed", "retired",
                   "superseded_version", "not_assessment", "concept_mismatch", "inconsistent_record",
                   "unverified_version", "exposure_unknown_time", "invalid_shown_time", "malformed_field")
# Round 13 (owner Q1/Q2/Q5, K2/K3): the blockers that mean the RECORD does not conform to its schema (evidence-spec
# 2.0). Such a record is quarantined: at most a bare exposure, never evidence, never schedule- or support-affecting.
NONCONFORMING_BLOCKERS = frozenset({"inconsistent_record", "unverified_version", "concept_mismatch",
                                    "invalid_shown_time", "malformed_field"})
USES = ("status", "evidence", "first_attempt")
# Round 14 (B1): the reasons accept_rows rejects a record for (quarantine: at most a bare exposure, never evidence,
# schedule, support, ownership or a link target; the raw record is kept in EvidenceContext.rejected). A record
# without an aware timestamp cannot be placed in time at all, so it is rejected too.
REJECTION_BLOCKERS = NONCONFORMING_BLOCKERS | {"no_timestamp"}
# OQ-1 OWNER DECISION 2026-11-11 (evidence-spec §16): a VALID answer on a superseded version shapes the review schedule
# as historical practice (its stored version, answer and outcome exactly as stored), never gives mastery credit for the
# current version and is never regraded against the current key; a historical record that cannot be validated (unknown
# version, an outcome contradicting that version's own recoverable key, any other failed layer) is rejected: neither
# schedule nor mastery.


def time_problem(attempt, now=None, shown_at=None) -> str | None:
    """The time layer (L2) of the record predicate: "no_timestamp" (no aware timestamp), "invalid_shown_time" (a
    shown_at that is unparseable, after the answer or after `now`), else None. A record after `now` is not a problem
    (it is not yet visible; consumers filter it)."""
    stamp = utc_time(attempt.get("timestamp")) if isinstance(attempt, dict) else None
    if stamp is None:
        return "no_timestamp"
    raw = attempt.get("shown_at")
    shown = shown_at or utc_time(raw) or stamp
    if (raw is not None and shown_at is None and utc_time(raw) is None) or shown > stamp \
            or (now is not None and stamp <= now and shown > now):
        return "invalid_shown_time"
    return None


def _identity_keys(attempt, kind):
    """The identity keys of a record (one attempt identity per record type, evidence-spec 2.0): its attempt id (a
    legacy row: row_key) and its (item, instant)."""
    keys = []
    rk = row_key(attempt, kind)
    if rk:
        keys.append(("id", kind, rk))
    ident = attempt.get("pbq_id" if kind == "pbq" else "question_id")
    stamp = utc_time(attempt.get("timestamp"))
    if isinstance(ident, str) and stamp is not None:
        keys.append(("instant", kind, ident, stamp))
    return keys


class Acceptance:
    """The result of accept_rows: `study` / `pbq` (accepted records, exact copies collapsed, in canonical time order:
    every consumer is order independent), `rejected` [{"record", "kind", "reason"}] (diagnostics only) and
    `reasons` {(kind, canonical payload): reason} for the rejected payloads."""
    __slots__ = ("study", "pbq", "rejected", "reasons", "accepted_keys")

    def __init__(self, study, pbq, rejected):
        self.study, self.pbq, self.rejected = study, pbq, rejected
        self.reasons = {(r["kind"], _canon(r["record"])): r["reason"] for r in rejected}
        self.accepted_keys = {("mcq", _canon(r)) for r in study} | {("pbq", _canon(r)) for r in pbq}


_EARLIEST = datetime(1, 1, 1, tzinfo=timezone.utc)


def _sort_key(r):
    """Canonical order: time, then the canonical payload (never the input position: B2)."""
    t = utc_time(r.get("timestamp"))
    return (t or _EARLIEST, _canon(r))


def accept_rows(study=(), pbq=(), *, questions=None, pbqs=None, revisions=None, compatibility=None,
                now=None) -> Acceptance:
    """Round 14 (B1, investigation #3 K3 done properly): THE ingest step. Every validity layer, once, group-wise:
      L1 the closed record schema (conforming; without the item, its item-free rows);
      L2 the time layer (time_problem);
      L3 identity: records of one kind are GROUPED by attempt id OR by (item, instant), transitively, in any order;
         a group holding two different payloads rejects EVERY member ("inconsistent_record"); exact copies collapse
         to one record.
    Links (L4) and mock checks (L5) are decided over the accepted records (collect_exposures meta groups,
    mock_pbq_problems). `questions` / `pbqs`: the bank and the PBQ catalog (dicts or lists); None = item-free checks
    only. Non-object rows are rejected ("malformed_field")."""
    revisions = load_content_revisions() if revisions is None else revisions
    qmap = questions if isinstance(questions, dict) else {_field(q, "question_id"): q for q in questions or ()}
    pmap = pbqs if isinstance(pbqs, dict) else {p.get("pbq_id"): p for p in pbqs or () if isinstance(p, dict)}
    rejected, out = [], {}
    for kind, rows, key, items in (("mcq", study, "question_id", qmap), ("pbq", pbq, "pbq_id", pmap)):
        cands = []
        for r in rows or ():
            if not isinstance(r, dict):
                rejected.append({"record": r, "kind": kind, "reason": "malformed_field"})
                continue
            ident = r.get(key)
            if not (isinstance(ident, str) and ident):
                # names no item: rejected, but it still JOINS identity grouping by its attempt id (refactor S4 slice,
                # CYC14-04), so a valid row sharing that id is part of a contradictory group and is rejected too
                cands.append([r, "malformed_field"])
                continue
            item = items.get(ident)
            try:
                reason = conforming(item, r, kind, revisions, compatibility) or time_problem(r, now)
            except Exception:  # noqa: BLE001 - a record no rule can read is malformed, never a crash (Q8)
                reason = "malformed_field"
            cands.append([r, reason])
        parent = list(range(len(cands)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        first = {}
        for n, (r, _) in enumerate(cands):
            for k in _identity_keys(r, kind):
                if k in first:
                    a, b = find(n), find(first[k])
                    if a != b:
                        parent[max(a, b)] = min(a, b)
                else:
                    first[k] = n
        groups = defaultdict(set)
        for n, (r, _) in enumerate(cands):
            groups[find(n)].add(_canon(r))
        accepted, seen = [], set()
        for n, (r, reason) in enumerate(cands):
            if reason is None and len(groups[find(n)]) > 1:
                reason = "inconsistent_record"  # CYC12-03 / CYC13-03: a contradiction inside the group
            if reason:
                rejected.append({"record": r, "kind": kind, "reason": reason})
                continue
            c = _canon(r)
            if c not in seen:
                seen.add(c)
                accepted.append(r)
        out[kind] = sorted(accepted, key=_sort_key)
    return Acceptance(out["mcq"], out["pbq"], rejected)


class Verdict(tuple):
    """(eligible_as_evidence, blocker_reason, counts_as_exposure, correct, concept_id). A blocked attempt is never
    positive or negative evidence; counts_as_exposure says whether it still marks the item as seen (it does whenever
    it has a valid, non-future timestamp: "seen" never depends on eligibility, CX-4).

    CYC7-02: `correct` is RE-DERIVED (the recorded answer against the key of the version shown; never the stored
    "correct" alone) and `concept_id` is the BANK's concept for the item (never the stored one). Consumers use these
    two fields, not the record's. Both are None when the verdict could not derive them (blocked before)."""
    __slots__ = ()

    def __new__(cls, eligible, blocker, counts_as_exposure, correct=None, concept_id=None):
        return super().__new__(cls, (bool(eligible), blocker, bool(counts_as_exposure), correct, concept_id))

    eligible = property(lambda self: self[0])
    blocker = property(lambda self: self[1])
    counts_as_exposure = property(lambda self: self[2])
    correct = property(lambda self: self[3])
    concept_id = property(lambda self: self[4])


def item_id(item, kind="mcq"):
    return _field(item, "pbq_id") if kind == "pbq" else _field(item, "question_id")


PBQ_CONTENT_KEYS = ("pbq_id", "title", "scenario", "constraints", "exhibits", "tasks", "debrief")


def pbq_fingerprint(p) -> str:
    """'sha256:<16 hex>' of the PBQ version SHOWN and GRADED (MODES1-02; MODES7-02; MODES8-01): only the content the
    learner sees or is graded on (PBQ_CONTENT_KEYS: title, scenario, constraints, exhibits, tasks with their solutions
    and explanations, debrief). Review metadata (content_review), difficulty, timing, source and the objective /
    concept / competency mappings are NOT part of the version, so a review upgrade (e.g. human_verified) never voids
    evidence or a mock, while any change to what the learner saw or was graded on still does."""
    content = {k: p.get(k) for k in PBQ_CONTENT_KEYS} if isinstance(p, dict) else p
    if isinstance(p, dict):
        # CYC10-06: key ORDER that defines the learner's input grammar is content too (a rule table's columns give
        # the order of the fields typed on each rule line: pbq.public_view match_fields, web_service.parse_rule_lines);
        # sort_keys below would otherwise hide it
        content["_input_order"] = _input_order(p)
    payload = json.dumps(content, sort_keys=True, ensure_ascii=False, default=str)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _input_order(p):
    """Every dict-key order inside the PBQ's tasks (rule-table columns and any other mapping), so a reorder that
    changes how input is read or shown changes the fingerprint."""
    out = []

    def walk(v, path):
        if isinstance(v, dict):
            out.append([path, list(v)])
            for k, x in v.items():
                walk(x, f"{path}.{k}")
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
    walk(p.get("tasks"), "tasks")
    return out


def _sorted_content_fingerprint(p) -> str:
    """The round-9 content fingerprint (no key order), accepted only for PBQs without an order-sensitive input."""
    content = {k: p.get(k) for k in PBQ_CONTENT_KEYS}
    payload = json.dumps(content, sort_keys=True, ensure_ascii=False, default=str)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _legacy_pbq_fingerprint(p) -> str:
    """The whole-record fingerprint written by the MODES7-02 writers (2026-11-09/10) before MODES8-01."""
    payload = json.dumps(p, sort_keys=True, ensure_ascii=False, default=str)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def pbq_fingerprints(p) -> set:
    """Fingerprints that identify the CURRENT version of `p`: the content fingerprint, plus the legacy whole-record
    one (a record written before MODES8-01 on an unchanged record stays verifiable; after any edit, metadata included,
    the legacy form no longer matches and the record fails closed as before)."""
    out = {pbq_fingerprint(p)}
    # CYC10-06: an older fingerprint (round-9 content form or the MODES7-02 whole-record form) cannot see key order,
    # so it identifies the current version only for a PBQ whose input grammar does not depend on it (no rule table)
    if not any(isinstance(t, dict) and t.get("kind") == "rule_table" for t in p.get("tasks") or ()):
        out |= {_sorted_content_fingerprint(p), _legacy_pbq_fingerprint(p)}
    return out


def _num(x):
    """A finite real number (CYC10-04: inf / nan are never scores). Codex ADVS3F-01 (2026-11-13): an integer too
    large for a float (e.g. a mock PBQ's points = 10**400 in an imported file) is not a number either; before,
    math.isfinite raised OverflowError and the readiness page crashed."""
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return False
    try:
        return math.isfinite(x)
    except OverflowError:
        return False


def pbq_score_problem(record, item=None) -> str | None:
    """CYC9-03: why a PBQ attempt's stored scores contradict each other, or None. Checked over the fields the record
    carries (a minimal record with only a fraction is checked for range alone): 0 <= fraction <= 1; 0 <= score <= max,
    max > 0, fraction = score / max; every task_scores row 0 <= score <= max, the task rows summing to score and max;
    a task whose "__task__" subitem says fully correct must have its full task score. Tolerance 1e-3 (the grader
    rounds to 4 places). A contradictory record is never evidence ("inconsistent_record")."""
    tol = 1e-3
    frac, score, maximum = record.get("fraction"), record.get("score"), record.get("max")
    if "fraction" in record and not (_num(frac) and 0 <= frac <= 1):
        return "fraction out of range"
    if "score" in record or "max" in record:
        if not (_num(score) and _num(maximum) and maximum > 0 and -tol <= score <= maximum + tol):
            return "score/max invalid"
        if _num(frac) and abs(frac - score / maximum) > tol:
            return "fraction != score/max"
    tasks = record.get("task_scores")
    if tasks is not None:
        if not isinstance(tasks, dict):
            return "task_scores not an object"
        got = total = 0.0
        for tid, row in tasks.items():
            if not (isinstance(row, (list, tuple)) and len(row) >= 2 and _num(row[0]) and _num(row[1])
                    and row[1] >= 0 and -tol <= row[0] <= row[1] + tol):
                return f"task {tid} score invalid"
            got, total = got + row[0], total + row[1]
        if _num(score) and _num(maximum) and (abs(got - score) > tol or abs(total - maximum) > tol):
            return "task scores do not sum to score/max"
        if not _num(score) and _num(frac) and total > 0 and abs(frac - got / total) > tol:
            return "fraction != task scores"
        for tid, subs in (record.get("item_results") or {}).items() if isinstance(record.get("item_results"),
                                                                                dict) else ():
            row = tasks.get(tid)
            if isinstance(subs, dict) and subs.get("__task__") is True and row is not None and row[0] < row[1] - tol:
                return f"task {tid} marked fully correct without its full score"
            # CYC10-04: the grader's invariants (verified over 2,310 graded attempts on every PBQ): every scored
            # subitem correct <=> the task's full score <=> "__task__" true; a task status "correct" has full score
            parts = {k: v for k, v in subs.items() if k != "__task__"} if isinstance(subs, dict) else {}
            if row is not None and parts:
                full = row[0] >= row[1] - tol
                if all(v is True for v in parts.values()) != full:
                    return f"task {tid} subitem results contradict its score"
                if "__task__" in subs and (subs["__task__"] is True) != full:
                    return f"task {tid} __task__ contradicts its score"
            if row is not None and len(row) > 2 and row[2] == "correct" and row[0] < row[1] - tol:
                return f"task {tid} status correct without its full score"
    if isinstance(item, dict) and isinstance(item.get("tasks"), list):
        points = {t.get("task_id"): t.get("points") for t in item["tasks"] if isinstance(t, dict)}
        if isinstance(tasks, dict):
            if set(tasks) != set(points):
                return "task_scores do not name exactly the PBQ's tasks"
            for tid, row in tasks.items():
                if _num(points.get(tid)) and abs(row[1] - points[tid]) > tol:
                    return f"task {tid} max differs from the PBQ's points"
        if _num(maximum) and all(_num(v) for v in points.values()) and abs(maximum - sum(points.values())) > tol:
            return "max differs from the PBQ's total points"
        results = record.get("item_results")
        if isinstance(results, dict) and not set(results) <= set(points):
            return "item_results name a task the PBQ does not have"
    return None


def pbq_provenance(record) -> str:
    """"recorded" when a PBQ record stores the learner's responses (it can be regraded), else "legacy_derived"."""
    return "recorded" if isinstance(record, dict) and isinstance(record.get("responses"), dict) else "legacy_derived"


def pbq_regrade_problem(record, item=None) -> str | None:
    """Round 11 (C2, CYC11-04): why a PBQ record's scores contradict its OWN inputs, or None.
      * with "responses" and the current PBQ definition `item`: score, max, fraction, task_scores and item_results must
        equal pbq.grade(item, responses) (with the record's partial_credit setting);
      * without responses (legacy_derived), or on a version that cannot be regraded (`item` None), only the task
        scores that item_results fully determine are recomputed: match and numeric tasks (points x correct / items,
        full points when all are correct) must be equal; a multi-select task cannot score above its chance-corrected
        credit (hits / should-select - false alarms / should-not-select). Order and rule-table scores are not
        determined by item_results, so they keep only the invariant checks (pbq_score_problem)."""
    if not isinstance(record, dict) or not isinstance(item, dict) or not isinstance(item.get("tasks"), list):
        return None
    tol = 1e-3
    responses = record.get("responses")
    tasks = {t.get("task_id"): t for t in item["tasks"] if isinstance(t, dict)}
    scores = record.get("task_scores") if isinstance(record.get("task_scores"), dict) else {}
    results = record.get("item_results") if isinstance(record.get("item_results"), dict) else {}
    if responses is not None:
        if not isinstance(responses, dict):
            return "responses not an object"
        from security_plus_engine import pbq as pbq_engine
        try:
            graded = pbq_engine.grade(item, responses, record.get("partial_credit", True) is not False)
        except Exception:  # noqa: BLE001 - a response the grader cannot read is not a gradable record
            return "responses cannot be graded"
        for k in ("score", "max", "fraction"):
            if k in record and not (_num(record[k]) and abs(record[k] - graded[k]) <= tol):
                return f"{k} differs from the regrade of the stored responses"
        for tid, res in graded["tasks"].items():
            row = scores.get(tid)
            if "task_scores" in record and not (isinstance(row, (list, tuple)) and len(row) >= 2 and _num(row[0])
                                                 and abs(row[0] - res["score"]) <= tol):
                return f"task {tid} score differs from the regrade of the stored responses"
        if "item_results" in record and results != pbq_engine.subitem_results(item, graded):
            return "item_results differ from the regrade of the stored responses"
        return None
    partial = record.get("partial_credit", True) is not False
    for tid, row in scores.items():
        task, subs = tasks.get(tid), results.get(tid)
        if not (isinstance(task, dict) and isinstance(subs, dict) and isinstance(row, (list, tuple)) and len(row) >= 2
                and _num(row[0]) and _num(task.get("points"))):
            continue
        parts = {k: v for k, v in subs.items() if k != "__task__"}
        if not parts or not all(isinstance(v, bool) for v in parts.values()):
            continue
        points, right, n = task["points"], sum(parts.values()), len(parts)
        if task.get("kind") in ("match", "numeric"):
            expected = points if right == n else (round(points * right / n, 4) if partial else 0)
            if abs(row[0] - expected) > tol:
                return f"task {tid} score contradicts its item_results"
        elif task.get("kind") == "multi_select":
            solution = set(task.get("solution") or ())
            hits = sum(v for k, v in parts.items() if k in solution)
            false_alarms = sum(not v for k, v in parts.items() if k not in solution)
            wrong_total = max(sum(k not in solution for k in parts), 1)
            credit = max(0.0, hits / max(len(solution), 1) - false_alarms / wrong_total)
            ceiling = points if right == n else (round(points * credit, 4) if partial else 0)
            if row[0] > ceiling + tol:
                return f"task {tid} score exceeds what its item_results allow"
    return None


def pbq_reviewed(item) -> bool:
    return isinstance(item, dict) and (item.get("content_review") or {}).get("status", "agent_draft") in VALIDATED


def _has_review_info(item) -> bool:
    return ("content_review" in item) if isinstance(item, dict) else hasattr(item, "content_review")


# --------------------------------------------------------------------------- round 13 (K2): the closed record schema
# One function per schema row (evidence-spec 2.0 / 2.1). Each returns a blocker (a NONCONFORMING_BLOCKERS member) or
# None. `conforming` runs the rows in order; property test P1's sensitivity check deletes rows one at a time.
CONFIDENCES = (None, "sure", "unsure", "guess")


def _row_confidence(item, a, ctx):
    return "malformed_field" if "confidence" in a and a["confidence"] not in CONFIDENCES else None


def _row_attempt_id(item, a, ctx):
    v = a.get("attempt_id", "")
    return "malformed_field" if "attempt_id" in a and v is not None and not (isinstance(v, str) and v) else None


def _row_fingerprint_type(item, a, ctx):
    return "malformed_field" if "content_fingerprint" in a and a["content_fingerprint"] is not None \
        and not isinstance(a["content_fingerprint"], str) else None


def _answered_version(item, a, ctx, kind="mcq"):
    """version_class of the version the record says it answered (round 14, A2), cached on the schema ctx."""
    key = ("version", kind)
    if key not in ctx:
        if kind == "pbq":
            ident, current = _field(item, "pbq_id"), pbq_fingerprints(item) if isinstance(item, dict) else set()
        else:
            ident, current = _field(item, "question_id"), {content_fingerprint(item)} - {None}
        if current:
            fp, cls = record_version(ctx["revisions"], ident, a, current)
        else:  # a test double without content: only a recorded fingerprint can be classified
            fp = a.get("content_fingerprint") if isinstance(a.get("content_fingerprint"), str) else None
            cls = None
        ctx[key] = cls
        ctx[("fp", kind)] = fp
    return ctx[key]


def _key_known(item, a, ctx):
    """False when the version answered is superseded: the CURRENT key never grades it (OQ-1 owner decision)."""
    return _answered_version(item, a, ctx) != "superseded"


def _old_key(item, a, ctx):
    """The answered superseded version's OWN key when the ledger recovers it (version_key), else None."""
    _answered_version(item, a, ctx)
    return version_key(ctx["revisions"], _field(item, "question_id"), ctx.get(("fp", "mcq")))


def _row_mcq_version(item, a, ctx):
    # CYC9-04 / CYC11-05 / round 14 (A2): an unidentified version (no documented path to the current one, no
    # invalidation) is never graded; a superseded one is a status, not a defect
    return "unverified_version" if _answered_version(item, a, ctx) == "unknown" else None


def _row_mcq_concept(item, a, ctx):
    return _concept_blocker(item, a, ctx.get("compatibility"))  # CYC7-02


def _has_key(item):
    return not ((not isinstance(item, dict) and not hasattr(item, "correct_answer"))
                or (isinstance(item, dict) and "correct_answer" not in item))


def _usable_answer(item, a):
    answer, options = a.get("answer"), _field(item, "options")
    return isinstance(answer, int) and not isinstance(answer, bool) and (
        not isinstance(options, (list, tuple)) or 1 <= answer <= len(options))


def _row_mcq_answer(item, a, ctx):
    """Q5 / CYC12-04: a record that claims an outcome must carry a usable answer (the canonical fact). On a
    superseded version (its options unknown) the answer must still be an option number."""
    if ("answer" in a or "correct" in a) and _has_key(item) and _key_index(item) is not None:
        if not _key_known(item, a, ctx):  # a superseded version: an option number, never graded with today's key
            answer = a.get("answer")
            n = len(_field(item, "options") or ()) or 10
            return None if isinstance(answer, int) and not isinstance(answer, bool) and 1 <= answer <= n \
                else "inconsistent_record"
        if not _usable_answer(item, a):
            return "inconsistent_record"
    return None


def _row_mcq_outcome(item, a, ctx):
    """Q5 + the owner's stored-wrong-answer rule: a stored outcome must equal the outcome derived from the answer, in
    EITHER direction (a stored miss whose answer is the key is rejected, not a miss)."""
    if "correct" not in a or not _has_key(item):
        return None
    if not isinstance(a["correct"], bool):
        return "inconsistent_record"
    if not _key_known(item, a, ctx):
        # OQ-1 (owner 2026-11-11): checked against the answered version's OWN key when the ledger recovers it (a
        # contradiction rejects the record); never against today's key; kept as stored when its key is unknown
        old = _old_key(item, a, ctx)
        return None if old is None or a["correct"] == (a.get("answer") == old) else "inconsistent_record"
    key = _key_index(item)
    if key is None:
        return "inconsistent_record" if a["correct"] else None
    return "inconsistent_record" if a["correct"] != (_usable_answer(item, a) and a.get("answer") == key) else None


def _row_mcq_derived(item, a, ctx):
    """A redundant field must equal its derivation: mastery_evidence.sure_correct = correct and confidence sure."""
    me = a.get("mastery_evidence")
    if not isinstance(me, dict) or "sure_correct" not in me or not _has_key(item):
        return None
    if not _key_known(item, a, ctx):  # superseded version: its own key when recoverable, else the stored outcome
        old = _old_key(item, a, ctx)
        right = (a.get("answer") == old) if old is not None else a.get("correct") is True
        derived = right and a.get("confidence") == "sure"
    else:
        derived = _usable_answer(item, a) and a.get("answer") == _key_index(item) and a.get("confidence") == "sure"
    return "inconsistent_record" if me["sure_correct"] is not derived else None


def _pbq_other_version(item, a):
    fp = a.get("content_fingerprint")
    return isinstance(fp, str) and fp not in pbq_fingerprints(item)


def _row_pbq_version(item, a, ctx):
    # MODES7-02 / round 14 (A2): a PBQ attempt that records the version SHOWN must be on the current version or on
    # one with a documented path to it; otherwise it graded / recorded a PBQ the learner never saw
    if _pbq_other_version(item, a) and _answered_version(item, a, ctx, "pbq") == "unknown":
        return "unverified_version"
    return None


def _row_pbq_scores(item, a, ctx):
    # CYC9-03 / CYC10-04: internally consistent and (current version) consistent with the PBQ definition
    return "inconsistent_record" if pbq_score_problem(a, None if _pbq_other_version(item, a) else item) else None


def _row_pbq_regrade(item, a, ctx):
    # round 11 (CYC11-04): stored responses regrade to the stored scores; legacy rows: item_results-determined scores
    return "inconsistent_record" if pbq_regrade_problem(a, None if _pbq_other_version(item, a) else item) else None


def _row_cleaned(item, a, ctx):
    """A row whose non-scalar fields history.clean_attempt blanked in memory is malformed, not 'unknown'."""
    if a.get(hist.MALFORMED_MARK) or any(k in a and not isinstance(a[k], hist._SCALARS)
                                         for k in hist.SCALAR_ATTEMPT_FIELDS):
        return "malformed_field"  # (the raw row and its clean_attempt copy are judged alike)
    return None


_S = lambda v: isinstance(v, str)  # noqa: E731
_I = lambda v: isinstance(v, int) and not isinstance(v, bool)  # noqa: E731
_N = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
_B = lambda v: isinstance(v, bool)  # noqa: E731
_D = lambda v: isinstance(v, dict)  # noqa: E731
_L = lambda v: isinstance(v, list)  # noqa: E731
# Round 14 (B4 field coverage): every record field a writer writes, with its type (None / absent always allowed here;
# the other schema rows add their own rules: confidence values, answer range, outcome derivation, scores ...).
RECORD_FIELD_TYPES = {
    "mcq": {"question_id": _S, "objective_id": _S, "difficulty": _S, "timestamp": _S,
            "concept_revision": _I, "session_id": _S, "mastery_evidence": _D, "provisional": _B, "source": _S,
            "adaptive_decision": _D, "interface": _S, "shown_at": _S, "answered_at": _S, "sitting": _S, "mode": _S,
            "owner_attempt_id": _S, "record_type": _S},
    "pbq": {"pbq_id": _S, "record_type": _S, "schema_version": _I, "objective_ids": _L, "concept_ids": _L,
            "acronym_ids": _L, "mode": _S, "score": _N, "max": _N, "fraction": _N, "complete": _B,
            "partial_credit": _B, "task_scores": _D, "item_results": _D, "responses": _D, "interface": _S,
            "shown_at": _S, "answered_at": _S, "sitting": _S, "provisional": _B, "owner_attempt_id": _S,
            "timestamp": _S, "session_id": _S},
}
# The fields the schema types (B4: consumers may read only these record fields): the typed fields plus the fields
# other schema rows decide (confidence, answer, correct, concept_id, attempt_id, content_fingerprint).
RECORD_FIELDS = frozenset(RECORD_FIELD_TYPES["mcq"]) | frozenset(RECORD_FIELD_TYPES["pbq"]) | \
    {"confidence", "answer", "correct", "concept_id", "attempt_id", "content_fingerprint"}


def _row_field_types(item, a, ctx):
    """Round 14 (B1/B4): every typed field present has its type (a record is total over its typed fields)."""
    for k, ok in RECORD_FIELD_TYPES["pbq" if ctx.get("kind") == "pbq" else "mcq"].items():
        if a.get(k) is not None and not ok(a[k]):
            return "malformed_field"
    return None


MCQ_SCHEMA = (("cleaned", _row_cleaned), ("field_types", _row_field_types), ("confidence", _row_confidence),
              ("attempt_id", _row_attempt_id), ("fingerprint_type", _row_fingerprint_type),
              ("version", _row_mcq_version), ("concept", _row_mcq_concept), ("answer", _row_mcq_answer),
              ("outcome", _row_mcq_outcome), ("derived_sure_correct", _row_mcq_derived))
PBQ_SCHEMA = (("cleaned", _row_cleaned), ("field_types", _row_field_types), ("confidence", _row_confidence),
              ("attempt_id", _row_attempt_id), ("fingerprint_type", _row_fingerprint_type),
              ("version", _row_pbq_version), ("scores", _row_pbq_scores), ("regrade", _row_pbq_regrade))
# Rows that need no item (round 14, B1): they run even for a record on an unknown item, so a malformed record is
# rejected whatever it names.
ITEM_FREE_ROWS = frozenset({"cleaned", "field_types", "confidence", "attempt_id", "fingerprint_type"})


def conforming(item, attempt, kind="mcq", revisions=None, compatibility=None) -> str | None:
    """Round 13 (K2): THE record predicate. None when `attempt` conforms to its record type's closed schema
    (MCQ_SCHEMA / PBQ_SCHEMA), else the first failing row's blocker (a NONCONFORMING_BLOCKERS member). Needs the item
    (the bank / catalog entry) for derivations; an item without key information (a test double) skips the
    derivation rows; without an item (round 14) only ITEM_FREE_ROWS run. Time checks (timestamp, shown_at) are
    time_problem's (accept_rows / attempt_verdict), which need `now`."""
    if not isinstance(attempt, dict):
        return None
    ctx = {"revisions": load_content_revisions() if revisions is None else revisions, "compatibility": compatibility,
           "kind": kind}
    for name, row in (PBQ_SCHEMA if kind == "pbq" else MCQ_SCHEMA):
        if item is None and name not in ITEM_FREE_ROWS:
            continue
        blocker = row(item, attempt, ctx)
        if blocker:
            return blocker
    return None


def _status_blocker(item, attempt, kind, revisions, policy, review_known=True):
    if kind == "pbq":
        if attempt.get("provisional"):
            return "provisional"
        if not pbq_reviewed(item):
            return "unreviewed"
        if policy.get("retired_items_exposure_only", True) and (item.get("retired") or is_retired(item)):
            return "retired"
        if policy.get("content_revisions_invalidate", True) and superseded(
                {"question_id": item.get("pbq_id")}, attempt, revisions, current=pbq_fingerprints(item)):
            return "superseded_version"
        return None
    if not review_known:  # no review information at all (see attempt_verdict `unknown`): the other rules still apply
        if attempt.get("provisional"):
            return "provisional"
        if policy.get("retired_items_exposure_only", True) and is_retired(item):
            return "retired"
        if policy.get("content_revisions_invalidate", True) and superseded(item, attempt, revisions):
            return "superseded_version"
        return None
    return evidence_blocker(item, attempt, revisions, policy)


def previous_exposure(exposures, ident, t, exclude=()):
    """Latest time `ident` was shown strictly before `t`, or None. With an `Exposures` map (collect_exposures), showings
    tagged with one of `exclude` (the attempt's OWN showing / its own mock sitting) are ignored; a plain
    {id: sorted times} map has no tags."""
    from bisect import bisect_left
    tagged = getattr(exposures, "tagged", None)
    if tagged is not None and exclude:
        earlier = [x for x, tag in tagged.get(ident, ()) if x < t and not _excluded_own(exposures, ident, x, tag, exclude)]
        return max(earlier) if earlier else None
    times = (exposures or {}).get(ident) or ()
    i = bisect_left(times, t)
    return times[i - 1] if i else None


def _excluded_own(exposures, ident, x, tag, exclude) -> bool:
    """Refactor S4 slice (CYC14-02): a showing is excluded as the attempt's OWN only when its tag is in `exclude` AND,
    for an owner tag (open / attempt / reveal), owner_of confirms the link. A link owner_of rejects (contradictory
    fingerprint or session, conflicting identity, wrong item) leaves the showing UNOWNED: it counts for every attempt,
    as evidence-spec 7.2/7.3 says. Sitting tags (a mock sitting) are not ownership links and are excluded as before.
    An exposure map without answer records (a plain test double) keeps the tag-only behaviour."""
    if tag not in exclude:
        return False
    if isinstance(tag, tuple) and tag and tag[0] in OWNER_TAGS and getattr(exposures, "records", None):
        return owner_of(exposures, ident, tag, x) is not None
    return True


def row_key(attempt, kind="mcq"):
    """Round 11 (C2): the owner key of an answer record: its attempt_id, else (a legacy row written without one) a
    key derived from its item and timestamp ("legacy_inferred": the row is its own answer and nothing else)."""
    if not isinstance(attempt, dict):
        return None
    aid = attempt.get("attempt_id")
    if isinstance(aid, str) and aid:
        return aid
    ident = attempt.get("pbq_id" if kind == "pbq" else "question_id")
    t = utc_time(attempt.get("timestamp"))
    return f"row:{kind}:{ident}:{t.isoformat()}" if isinstance(ident, str) and t is not None else None


def own_tags(attempt, kind="mcq") -> set:
    """Exposure tags that ARE this attempt's own showing: its attempt_id (its answer row, its open-session / Adaptive
    showing, round 11: the reveal rows that name it) and, for a mock-served record, its sitting."""
    tags = set()
    if isinstance(attempt, dict):
        key = row_key(attempt, "pbq" if kind == "pbq" or "pbq_id" in attempt else "mcq")
        if key and not (isinstance(attempt.get("attempt_id"), str) and attempt["attempt_id"]):
            tags.add(("attempt", key))  # a legacy row without attempt_id: its own answer row
        if isinstance(attempt.get("attempt_id"), str) and attempt["attempt_id"]:
            tags.add(("attempt", attempt["attempt_id"]))
            tags.add(("open", attempt["attempt_id"]))  # the open-session showing this attempt answers
            tags.add(("reveal", attempt["attempt_id"]))  # round 11 (C1/C2): its own feedback rows
        sitting = attempt.get("sitting")
        if sitting is None and attempt.get("mode") in {"mock", "mock_exam"}:
            sitting = attempt.get("shown_at")
        t = utc_time(sitting) if isinstance(sitting, str) else None
        if t is not None:
            tags.add(("sitting", t))
        elif isinstance(sitting, str) and sitting:
            tags.add(("sitting", sitting))
    return tags


def known_version(revisions, ident, fp) -> bool:
    """CYC9-04 (kept for callers): True when a revision-ledger row OF THIS ITEM names this exact fingerprint. Round 14
    (A2): naming is NOT grading: whether a named version can be graded is version_class's (a documented path of
    gradable edges to the current version)."""
    for row in (revisions or {}).get(ident, ()):
        if fp in (row.get("previous_fingerprint"), row.get("fingerprint_after")) \
                or fp in (row.get("invalidated_fingerprints") or ()):
            return True
    return False


def _key_index(item):
    key = _field(item, "correct_answer")
    return key if isinstance(key, int) and not isinstance(key, bool) else None


def derived_correctness(item, attempt, revisions, unknown="block"):
    """(correct, blocker) for an MCQ attempt that CONFORMS (round 13: every validity check is a row of MCQ_SCHEMA, run
    by `conforming` before this; this only DERIVES the outcome, CYC7-02): the recorded answer against the key of
    the version answered. A bare showing (neither "answer" nor "correct") -> (None, None). An object with no
    correct_answer field (a lightweight test double; every bank item has one) carries no key: the stored value
    stands."""
    if "answer" not in attempt and "correct" not in attempt:
        return None, None
    if not _has_key(item):
        return attempt.get("correct") is True, None
    key = _key_index(item)
    return (key is not None and _usable_answer(item, attempt) and attempt.get("answer") == key), None


_COMPAT_CACHE = {}


def _compatibility_rules():
    """history.load_history_compatibility(), cached by the objectives file's modification time (read only here)."""
    path = Path(hist.__file__).resolve().parent / "data/sy0_701_objectives.json"
    try:
        key = path.stat().st_mtime_ns
    except OSError:
        return hist.load_history_compatibility()
    if key not in _COMPAT_CACHE:
        _COMPAT_CACHE.clear()
        _COMPAT_CACHE[key] = hist.load_history_compatibility()
    return _COMPAT_CACHE[key]


def _concept_blocker(item, attempt, compatibility):
    """CYC7-02: the stored concept (folded by the explicit compatibility rules) must be the bank item's concept; a
    record without one takes the bank's. Returns a blocker or None."""
    raw = attempt.get("concept_id")
    if raw is None:
        return None
    if not isinstance(raw, str):
        return "concept_mismatch"
    rules = compatibility if compatibility is not None else _compatibility_rules()
    canonical = rules.get("equivalent_concept_ids", {}).get(raw, raw)
    return None if canonical == _field(item, "concept_id") else "concept_mismatch"


def attempt_verdict(item, attempt, *, kind="mcq", use="evidence", revisions=None, policy=None, exposures=None,
                    now=None, window_start=None, positive=None, shown_at=None, unknown="block", answered_at=None,
                    compatibility=None, units=None, exemption=None) -> Verdict:
    """THE evidence-eligibility rule (Codex cycle 0, CDX0-02..CDX0-08): every consumer (MCQ mastery dimensions and
    spacing holds, PBQ core subitem evidence, the PBQ dimension, acronym readiness, readiness MCQ/PBQ first attempts,
    mock qualification) asks this one function instead of deciding eligibility itself.

    item: the MCQ (Question/dict) or PBQ (dict), None when unknown. attempt: the record (study attempt, PBQ attempt,
    or a mock item given as {"timestamp": <sitting start>, "content_fingerprint": ...}). kind "mcq" | "pbq".
    use:
      "status"        content status only: provisional, unreviewed, retired, superseded_version (+ unknown/future)
      "evidence"      status, then the revealed-repeat rule (FA-03, policy evidence_excludes_revealed_repeats): a
                      POSITIVE result less than retention_gap_days after a previous exposure of the same item is
                      exposure only; negative results always count. `positive` defaults to correct-and-"sure"
                      (attempt fields); PBQ consumers pass it. Then `window_start` (stale evidence, if given).
      "first_attempt" status, then ANY earlier exposure in any mode (study, PBQ, mock, ledger) blocks
                      ("prior_exposure": not a first attempt), then `window_start` ("stale").
    exposures: {item_id: sorted aware datetimes} of every showing. shown_at: when the item was shown for this attempt
    (default: the attempt timestamp; a mock-served item uses its sitting's start so the sitting's own showings are
    not "prior"). unknown: "block" (default) or "no_review_info": the latter only lets a KNOWN item object that
    carries no content_review field at all (a lightweight test double; learning.unreviewed_question_ids convention)
    skip the review check. An ID absent from the catalog (item None) is ALWAYS "unknown_item": exposure only, never
    evidence (CDX4-01, fail closed).

    Cycle 7 (CYC7-01..05), all fail closed:
      * purpose: an MCQ that is not an assessment (a knowledge check) is "not_assessment": never evidence, support or
        mock qualification;
      * the stored concept must be the bank's ("concept_mismatch"); the verdict carries the BANK concept;
      * correctness is re-derived (derived_correctness): "inconsistent_record" / "unverified_version" block;
      * an item with a showing at an UNKNOWN time (a malformed exposure row; collect_exposures taints it) is
        "exposure_unknown_time" for every positive or first-attempt use;
      * prior exposure ignores only the attempt's OWN showings (own_tags: attempt_id, own mock sitting); every other
        showing counts. `answered_at` (a mock item's answer time, default its submission) is the cutoff for
        "first_attempt": a reveal in another mode DURING an open sitting contaminates the response.
    Cycle 8 (CYC8-02): the cutoff (answer_cutoff: an answered_at inside [shown, timestamp], else the record's
    timestamp, never the showing time) applies to EVERY use and kind: under "evidence" a positive result is a
    "revealed_repeat" when another showing falls between the item's showing and its answer, so a PBQ (practice or
    mock-served, native or reconstructed record) revealed elsewhere while it was open never promotes mastery."""
    policy = policy if policy is not None else _default_policy()
    stamp = utc_time(attempt.get("timestamp")) if isinstance(attempt, dict) else None
    if stamp is None:
        return Verdict(False, "no_timestamp", False)
    if now is not None and stamp > now:
        return Verdict(False, "future", False)
    if item is None:  # CDX4-01: fail closed: an ID absent from the catalog is exposure only, never evidence
        return Verdict(False, "unknown_item", True)
    # CDX1-08: the moment the item was SHOWN (a mock sitting's start; `shown_at` argument or the attempt's own
    # "shown_at" field) is used for the content-version check as well as for exposure, so a revision made during a
    # sitting cannot make the version shown before it look current.
    shown = shown_at or utc_time(attempt.get("shown_at")) or stamp
    # CYC9-02: a showing time must be a real moment no later than the answer (and not in the future); an impossible
    # or unparseable one could make a recent reveal look old, so the attempt is never evidence (exposure only)
    raw_shown = attempt.get("shown_at")
    if (raw_shown is not None and shown_at is None and utc_time(raw_shown) is None) or shown > stamp \
            or (now is not None and shown > now):
        return Verdict(False, "invalid_shown_time", True, None, _field(item, "concept_id"))
    judged = attempt if shown == stamp else {**attempt, "timestamp": shown.isoformat()}
    revisions = load_content_revisions() if revisions is None else revisions
    # round 13 (K2/K3): the record must CONFORM to its schema first (owner Q1/Q5); then the item / policy status
    blocker = conforming(item, attempt, kind, revisions, compatibility)
    if blocker is None:
        blocker = _status_blocker(item, judged, kind, revisions,
                                  policy, review_known=unknown != "no_review_info" or _has_review_info(item))
    correct, concept = None, _field(item, "concept_id")
    if blocker is None and kind == "mcq":
        if _field(item, "purpose", "assessment") != "assessment":
            blocker = "not_assessment"  # CYC7-03
        if blocker is None:
            correct, blocker = derived_correctness(item, attempt, revisions, unknown)
    elif blocker is None:
        correct = attempt.get("correct") is True if "correct" in attempt else None
    if blocker is None and exposures is not None \
            and row_key(attempt, kind) in set(getattr(exposures, "duplicate_ids", ())):
        blocker = "inconsistent_record"  # round 11 (CYC11-02): a duplicated attempt id (merged sources; B1 backstop)
    if blocker or use == "status":
        return Verdict(blocker is None, blocker, True, correct if blocker is None else None, concept)
    ident = item_id(item, kind)
    tainted = getattr(exposures, "tainted", ())
    exclude = own_tags(attempt, kind)
    rule = exemption or EXEMPTION_RULE
    before = None if rule == "status_valid" else stamp  # B/C: only EARLIER mate answers can exempt (well-founded)
    # CYC8-02: ONE answer-time cutoff for every use and kind: the item was shown at `shown` and answered by `cutoff`
    # (answer_cutoff: an explicit answered_at inside [shown, timestamp], else the record's timestamp, never the
    # showing time). Any other showing in [shown, cutoff) revealed the item WHILE it was open.
    cutoff = answer_cutoff(attempt, shown, stamp, answered_at)
    during = cutoff > shown and _other_between(exposures, ident, shown, cutoff, exclude)
    if use == "first_attempt":
        if ident in tainted:
            return Verdict(False, "exposure_unknown_time", True, correct, concept)
        if previous_exposure(exposures, ident, shown, exclude) is not None or during:
            return Verdict(False, "prior_exposure", True, correct, concept)
        # CYC10-01: the unit-wide rule mastery uses: a family member revealed less than retention_gap_days before
        # leaves this item no unseen first attempt (readiness, the tracker and mock freshness see the same rule)
        if kind == "mcq" and units is not None and unit_mate_revealed(
                exposures, units, ident, shown, cutoff, exclude, timedelta(days=policy["retention_gap_days"]),
                revisions=revisions, policy=policy, now=now, exemption=rule, before=before):
            return Verdict(False, "prior_exposure", True, correct, concept)
    else:
        if positive is None:
            positive = (correct if kind == "mcq" else attempt.get("correct") is True) is True and \
                attempt.get("confidence") == policy.get("demonstrated_requires_confidence", "sure")
        if positive and ident in tainted:
            return Verdict(False, "exposure_unknown_time", True, correct, concept)
        prev = previous_exposure(exposures, ident, shown, exclude)
        if positive and policy.get("evidence_excludes_revealed_repeats") and (during or (
                prev is not None and shown - prev < timedelta(days=policy["retention_gap_days"]))):
            return Verdict(False, "revealed_repeat", True, correct, concept)
        # MV-01: the same rule per independence UNIT (scenario family / identical content, evidence.unit_map): a
        # showing of ANOTHER member of the item's unit (a guess, a miss, a mock or ledger showing) less than
        # retention_gap_days before the answer revealed that unit's scenario and key, so a confident answer to this
        # member is exposure only. Round 11 (C2/C3): only the showings a mate answer OWNS (a validated owner link:
        # its showing, its answer row, the reveal rows that name it) can be exempt, and only when that answer
        # qualifies under EXEMPTION_RULE (B-27, pending the owner's decision; unit_mate_revealed)
        if positive and kind == "mcq" and units is not None and policy.get("evidence_excludes_revealed_repeats") \
                and unit_mate_revealed(exposures, units, ident, shown, cutoff, exclude,
                                       timedelta(days=policy["retention_gap_days"]), revisions=revisions,
                                       policy=policy, now=now, exemption=rule, before=before):
            return Verdict(False, "revealed_repeat", True, correct, concept)
    if window_start is not None and stamp < window_start:
        return Verdict(False, "stale", True, correct, concept)
    return Verdict(True, None, True, correct, concept)


class UnitIndex:
    """MV-01: the independence units of a bank (evidence.unit_map) with each unit's members and the bank items, so a
    verdict can apply the revealed-repeat rule to the whole unit. Built once per bank (EvidenceContext, mastery)."""
    __slots__ = ("units", "items", "_members")

    def __init__(self, questions, units=None, families=None):
        questions = list(questions)
        self.items = {_field(q, "question_id"): q for q in questions}
        self.units = units if units is not None else unit_map(questions, families)
        self._members = defaultdict(list)
        for qid, u in self.units.items():
            self._members[u].append(qid)

    def mates(self, qid):
        u = self.units.get(qid)
        return [m for m in self._members.get(u, ()) if m != qid] if u is not None else []


# --------------------------------------------------------------------------- round 11 (C3): ownership and the unit pass

OWNER_TAGS = ("open", "attempt", "reveal")  # tags that name the answer a showing belongs to

# B-27 / MODES10-01 (evidence-spec section 12, PENDING OWNER DECISION): which unit-mate answers exempt their OWN
# showings from revealing the unit to its siblings. "status_valid" is the current authorised rule (A); the others are
# implemented for the owner's measurement only (round11-b27-measurements.md):
#   "status_valid" (A)  the mate answer is status-valid, "sure" and re-derived correct
#   "evidence"     (B)  ... and is itself evidence (use "evidence")
#   "key_honest"   (C)  ... and every non-own exposure of its unit in the gap before it belongs to an EARLIER
#                       key-honest answer (recursive over time, so well-founded)
#   "none"         (E)  no exemption: any showing of another member within the gap blocks
EXEMPTION_RULES = ("status_valid", "evidence", "key_honest", "none")
EXEMPTION_RULE = "status_valid"


def owner_of(exposures, ident, tag, t=None):
    """The answer (attempt key) that owns the showing (`ident`, `tag`, at time `t`), or None (evidence-spec 7.2/7.3).
    A link is valid only when the named answer exists, is on the same item and its identity is not contradictory
    (conflicting_ids), and (round 13, CYC12-02) when the row's recorded fingerprint and session, if any, equal the
    answer's. A legacy reveal names its owner only through the exact answer reference in its exposure_id (owner Q6).
    A failed link leaves the row UNOWNED (a showing for every attempt); it never changes the named answer's verdict."""
    if not (isinstance(tag, tuple) and len(tag) == 2 and tag[0] in OWNER_TAGS and isinstance(tag[1], str)):
        return None
    key = tag[1]
    rec = getattr(exposures, "records", {}).get(key)
    if rec is None or rec[0] != ident or key in conflicting_ids(exposures):
        return None
    meta = getattr(exposures, "meta", {}).get((ident, t, tag)) if t is not None else None
    if meta is not None and meta.get("conflict"):
        return None  # round 14 (B2, CYC13-04): contradictory facts for ONE showing: unowned, in any order
    if meta:
        fp, rfp = meta.get("fp"), rec[2].get("content_fingerprint")
        if fp and isinstance(rfp, str) and fp != rfp:
            return None
        sess, rsess = meta.get("session"), rec[2].get("session_id")
        if sess and isinstance(rsess, str) and rsess and sess != rsess:
            return None
    return key


def conflicting_ids(exposures) -> set:
    """Attempt keys whose IDENTITY is contradictory (round 13, X1): one key on two different records (another item,
    time or payload), in any order, and (round 14) one key shared by an MCQ and a PBQ record (each is accepted under
    its own record type's identity, but such a key owns nothing). Within one context accept_rows already rejected
    every same-type contradiction; this backstop covers exposure maps merged from several sources."""
    return set(getattr(exposures, "duplicate_ids", ())) | set(getattr(exposures, "shared_ids", ()))


def _unit_answers(exposures, units, unit):
    """[(time, key, item, record)] of the MCQ answers on the members of `unit`, in time order."""
    members = set(units._members.get(unit, ()))
    rows = [(t, key, ident, rec) for key, (ident, t, rec, kind) in getattr(exposures, "records", {}).items()
            if kind == "mcq" and ident in members]
    return sorted(rows, key=lambda r: (r[0], r[1]))


def _qualifies(exposures, units, key, rule, revisions, policy, now):
    """Whether answer `key` exempts its own showings from revealing its unit (EXEMPTION_RULE). Computed per unit in
    time order and cached on the exposure object; each answer depends only on EARLIER answers."""
    if rule == "none":
        return False
    rec = getattr(exposures, "records", {}).get(key)
    if rec is None or rec[3] != "mcq" or key in conflicting_ids(exposures):
        return False
    ident, t, attempt, _ = rec
    item = units.items.get(ident)
    if item is None or attempt.get("confidence") != "sure":
        return False
    v = attempt_verdict(item, attempt, kind="mcq", use="status", revisions=revisions, policy=policy, now=now)
    if not (v.eligible and v.correct is True):
        return False
    if rule == "status_valid":
        return True
    cache = exposures.__dict__.setdefault("_qual", {}) if hasattr(exposures, "__dict__") else {}
    slot = cache.setdefault((rule, id(units), id(revisions), id(policy), now), {})
    unit = units.units.get(ident)
    if key in slot:
        return slot[key]
    if ("busy", unit) in slot:
        return False  # only reached for an answer not earlier than the one being computed
    slot[("busy", unit)] = True
    try:
        for t2, k2, i2, a2 in _unit_answers(exposures, units, unit):
            if k2 in slot:
                continue
            slot[k2] = _qualifies_now(exposures, units, k2, i2, t2, a2, rule, revisions, policy, now)
    finally:
        slot.pop(("busy", unit), None)
    return slot.get(key, False)


def _qualifies_now(exposures, units, key, ident, t, attempt, rule, revisions, policy, now):
    item = units.items.get(ident)
    if item is None or attempt.get("confidence") != "sure" or key in conflicting_ids(exposures):
        return False
    v = attempt_verdict(item, attempt, kind="mcq", use="status", revisions=revisions, policy=policy, now=now)
    if not (v.eligible and v.correct is True):
        return False
    if rule == "evidence":
        return attempt_verdict(item, attempt, kind="mcq", use="evidence", revisions=revisions, policy=policy,
                               exposures=exposures, now=now, units=units, exemption=rule).eligible
    # key_honest: no showing of the unit (this item included) in the gap before it, or while it was open, that is
    # neither its own nor owned by an EARLIER key-honest answer
    stamp = utc_time(attempt.get("timestamp"))
    shown = utc_time(attempt.get("shown_at")) or stamp
    cutoff = answer_cutoff(attempt, shown, stamp)
    gap = timedelta(days=policy["retention_gap_days"])
    own = own_tags(attempt)
    tainted = getattr(exposures, "tainted", ())
    for m in [ident] + units.mates(ident):
        if m in tainted:
            return False
        for x, tag in exposures.tagged.get(m, ()):
            if not (shown - gap < x < cutoff) or (m == ident and tag in own):
                continue
            owner = owner_of(exposures, m, tag, x)
            if owner is None or owner == key or not own_answer_exempt(exposures, m, x, tag, owner, units):
                return False
            o = exposures.records[owner]
            if not (o[1] < stamp and _qualifies(exposures, units, owner, rule, revisions, policy, now)):
                return False
    return True


# Round 14 (A3, MODES12-02 / R3-8): the KIND of a ledger row is declared by its writer ("reveal_kind") and never read
# from a prefix or suffix of the context name. Legacy rows (written before round 14) are classified through this
# CLOSED table of every context name a production writer has written; an unknown name has no kind (fail closed: a
# plain, unowned showing, never an exemption). tests/test_round14.RevealKindTableTests checks the table against every
# writer in src.
REVEAL_KINDS = ("immediate", "results", "mock_review")  # answer feedback / a results or review page / a mock review
SESSION_MODES = ("objective_test", "domain_test", "mixed_practice", "custom_quiz")  # test_sessions.MODES
SEQUENTIAL_REASONS = ("restart", "withdrawn", "revised", "held", "unreadable", "open_elsewhere")  # test_sessions
LEDGER_CONTEXTS = {
    "reveal_knowledge_check": "immediate", "reveal_spaced_review": "immediate", "reveal_adaptive_quiz": "immediate",
    "reveal_adaptive_session": "immediate", "reveal_pbq_practice": "immediate", "reveal_sequential": "immediate",
    "reveal_cli_quiz": "immediate", "reveal_cli_pbq_practice": "immediate", "reveal_cli_adaptive_session": "immediate",
    "reveal_mock_review": "mock_review",
    **{f"reveal_{m}_immediate": "immediate" for m in SESSION_MODES},
    **{f"reveal_{m}_review": "results" for m in SESSION_MODES},
    # plain showings (not reveals)
    "adaptive_open": "showing", "adaptive_unanswered": "showing", "mock_exam": "showing",
    "mock_exam_archived": "showing", "mock_exam_set_aside": "showing", "sequential_open": "showing",
    **{f"sequential_{r}": "showing" for r in SEQUENTIAL_REASONS},
    **{f"{m}_{why}": "showing" for m in SESSION_MODES for why in ("review", "abandoned", "replaced", "open")},
}
# The writer side: `where` (reveal_gate / test_sessions.reveal_exposure) -> the kind it declares by default.
WRITER_REVEAL_KINDS = {
    "knowledge_check": "immediate", "spaced_review": "immediate", "adaptive_quiz": "immediate",
    "adaptive_session": "immediate", "pbq_practice": "immediate", "sequential": "immediate", "cli_quiz": "immediate",
    "cli_pbq_practice": "immediate", "cli_adaptive_session": "immediate", "mock_review": "mock_review",
    **{f"{m}_immediate": "immediate" for m in SESSION_MODES}, **{f"{m}_review": "results" for m in SESSION_MODES},
}


def reveal_kind(row) -> str | None:
    """The kind of a ledger row: its writer-declared "reveal_kind" (one of REVEAL_KINDS), else (legacy) the closed
    table's entry for its context ("showing" for a plain showing). None (fail closed) for an unknown context, an
    unknown declared kind, or a declared kind that contradicts the closed table."""
    if not isinstance(row, dict):
        return None
    context = row.get("context")
    table = LEDGER_CONTEXTS.get(context) if isinstance(context, str) else None
    if "reveal_kind" in row:
        declared = row["reveal_kind"]
        if declared not in REVEAL_KINDS or (table is not None and table != declared):
            return None
        return declared
    return table


def _answer_reveal(kind):
    """A reveal of one answer's key that may name its owner: immediate feedback or a results / review page (a mock
    review never names a study answer)."""
    return kind in ("immediate", "results")


def _immediate_reveal(meta):
    """A reveal written by an answer's own immediate feedback (the row's kind, never its context name)."""
    return isinstance(meta, dict) and meta.get("kind") == "immediate"


def own_answer_exempt(exposures, member, x, tag, owner, units=None) -> bool:
    """Round 13 (K6, owner Q4; evidence-spec 5.4): whether the showing (`member`, time `x`, `tag`) OWNED by answer
    `owner` (owner_of) is exempt from revealing the unit to its siblings. Exempt are only:
      * the answer's own showing (its open-session / Adaptive row) at or before the answer;
      * the answer row itself;
      * a reveal CAUSED BY THAT ANSWER IN THE SAME SITTING: an immediate-feedback reveal (never a results / review page
        or a mock review) whose `sitting` is the answer's session or attempt id, at or after the answer, within
        OPEN_LEDGER_ROW_TTL of it, before any other event of the unit and before the sitting's next answer.
    Reopening an old results page, a later review, a re-display in another sitting or after the sitting never renews
    the exemption. `units` (UnitIndex) gives the unit; without it the unit is the item alone."""
    rec = getattr(exposures, "records", {}).get(owner)
    if rec is None or rec[0] != member or not isinstance(tag, tuple) or not tag:
        return False
    t_ans, answer = rec[1], rec[2]
    if tag[0] == "open":
        return x <= t_ans
    if tag[0] == "attempt":
        return x == t_ans
    if tag[0] != "reveal":
        return False
    meta = getattr(exposures, "meta", {}).get((member, x, tag)) or {}
    if not _immediate_reveal(meta) or x < t_ans or x - t_ans > OPEN_LEDGER_ROW_TTL:
        return False
    sittings = {v for v in (answer.get("session_id"), answer.get("attempt_id"), owner) if isinstance(v, str) and v}
    if meta.get("sitting") not in sittings:
        return False
    members = [member] + (units.mates(member) if units is not None else [])
    for m in members:  # no other event of the unit between the answer and this reveal
        for y, other in exposures.tagged.get(m, ()):
            if t_ans < y < x and owner_of(exposures, m, other, y) != owner:
                return False
    from bisect import bisect_right
    times = _sitting_answers(exposures).get(meta.get("sitting"), ())  # nor the sitting's next answer
    i = bisect_right(times, t_ans)
    return not (i < len(times) and times[i] < x)


def _sitting_answers(exposures):
    """{sitting id: sorted answer times} (session_id and attempt id of every ACCEPTED record: the records map holds
    accepted records only, round 14 B1/N2), cached per exposure object. Non-string values are never hashed."""
    cached = getattr(exposures, "_sittings", None)
    if cached is None:
        cached = defaultdict(list)
        for key, (ident, t, r, kind) in getattr(exposures, "records", {}).items():
            vals = [v for v in (r.get("session_id"), r.get("attempt_id")) if isinstance(v, str) and v]
            for v in set(vals):
                cached[v].append(t)
        cached = {k: sorted(v) for k, v in cached.items()}
        try:
            exposures._sittings = cached
        except AttributeError:
            pass
    return cached


def unit_mate_revealed(exposures, units, ident, shown, cutoff, exclude, gap, *, revisions=None, policy=None,
                       now=None, exemption=None, before=None):
    """True when another member of `ident`'s unit was shown in (shown - gap, cutoff) by a showing that does not
    belong to a qualifying mate answer (EXEMPTION_RULE / `exemption`; for the stricter rules the owner must have
    answered before `before`). A member with a showing at an unknown time counts as revealed (fail closed); a plain
    {id: times} map carries no tags, so every showing counts. Only an own MOCK SITTING tag in `exclude` is ignored on
    another member (the attempt's own owner tags name its own item only: CYC11-02)."""
    tagged = getattr(exposures, "tagged", None)
    tainted = getattr(exposures, "tainted", ())
    revisions = load_content_revisions() if revisions is None else revisions
    policy = policy if policy is not None else _default_policy()
    rule = exemption or EXEMPTION_RULE
    sittings = {t for t in exclude if isinstance(t, tuple) and t and t[0] == "sitting"}
    for m in units.mates(ident):
        if m in tainted:
            return True
        if tagged is None:
            if any(shown - gap < x < cutoff for x in (exposures or {}).get(m, ())):
                return True
            continue
        for x, tag in tagged.get(m, ()):
            if tag in sittings or not (shown - gap < x < cutoff):
                continue
            owner = owner_of(exposures, m, tag, x)
            if owner is not None and (rule == "status_valid" or before is None
                                      or exposures.records[owner][1] < before) \
                    and own_answer_exempt(exposures, m, x, tag, owner, units) \
                    and _qualifies(exposures, units, owner, rule, revisions, policy, now):
                continue
            return True
    return False


_unit_mate_revealed = unit_mate_revealed  # the round-10 name (readiness used it privately)


def unit_previous_exposure(exposures, units, ident, t, exclude=()):
    """Round 11 (C3, CYC11-01): the latest showing of ANY member of `ident`'s unit strictly before `t` that is not the
    attempt's own (its own owner tags on its own item; its own mock sitting anywhere). This is the "previous non-own
    exposure" mastery's delayed-retrieval mark uses (evidence-spec 4.4, 8.2); excused mate showings still count here
    (a sibling re-answered days after its mate's reveal is not delayed retrieval of the unit)."""
    sittings = {x for x in exclude if isinstance(x, tuple) and x and x[0] == "sitting"}
    out = previous_exposure(exposures, ident, t, exclude)
    if units is None:
        return out
    for m in units.mates(ident):
        p = previous_exposure(exposures, m, t, sittings) if sittings else previous_exposure(exposures, m, t)
        if p is not None and (out is None or p > out):
            out = p
    return out


def answer_cutoff(attempt, shown, stamp, answered_at=None):
    """CYC8-02: when the response to an item shown at `shown` was given. An explicit answer time (the argument, else
    the record's "answered_at") counts only inside [shown, stamp] (an answer cannot precede its showing or follow its
    own record); anything else falls back to the record's timestamp, the LATEST possible answer moment, so a missing
    or impossible answer time can only widen the window in which another showing contaminates the response."""
    t = answered_at or (utc_time(attempt.get("answered_at")) if isinstance(attempt, dict) else None)
    if t is not None and shown <= t <= stamp:
        return t
    return stamp


def _other_between(exposures, ident, start, end, exclude):
    """True when `ident` has a showing in [start, end) that is not one of the attempt's own (CYC7-01). A plain
    {id: times} map carries no tags, so the attempt's own showing at `start` cannot be told apart: there only showings
    strictly after `start` count."""
    tagged = getattr(exposures, "tagged", None)
    if tagged is None:
        return any(start < x < end for x in (exposures or {}).get(ident, ()))
    return any(start <= x < end and not _excluded_own(exposures, ident, x, tag, exclude)
               for x, tag in tagged.get(ident, ()))


def _canon(record):
    try:
        return json.dumps(record, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return repr(record)


def canonical_row_sha(record) -> str:
    """sha256 of the canonical JSON form of a stored row (_canon): the content identity used to order rows that tie
    on time (readiness.mock_evidence, ADVS3-03) and the RowRef hash of the shadow ingest (evidence_schema)."""
    try:
        canon = _canon(record)
    except Exception:  # noqa: BLE001 - a value even repr cannot render (e.g. too deeply nested)
        canon = f"<unrenderable {type(record).__name__}>"
    return hashlib.sha256(canon.encode("utf-8", "surrogatepass")).hexdigest()


def unique_attempts(records, kind="mcq"):
    """CDX1-09: `records` without exact duplicates of an earlier record's (item id, timestamp): an imported or
    copied history row is one attempt, not many (the normal writer already de-duplicates by attempt_id). Records
    without a usable id or timestamp are passed through for the caller's own checks. Order is preserved."""
    key_name = "pbq_id" if kind == "pbq" else "question_id"
    seen, out = set(), []
    for r in records:
        ident = r.get(key_name) if isinstance(r, dict) else None
        stamp = utc_time(r.get("timestamp")) if isinstance(r, dict) else None
        if isinstance(ident, str) and stamp is not None:
            mode = r.get("mode") if kind == "pbq" and isinstance(r.get("mode"), str) else None
            # round 13 (CYC12-03): only an EXACT copy collapses; a different payload at the same item and time is kept
            # (the context then rejects every such row, in any order)
            key = (ident, stamp, mode, _canon(r))
            if key in seen:
                continue
            seen.add(key)
        out.append(r)
    return out


def all_exposures(study_history=(), pbq_history=(), mock_history=(), ledger=(), extra=None, now=None) -> Exposures:
    """collect_exposures plus an extra map (callers' mock/ledger exposures; an Exposures keeps its tags and taint),
    merged and sorted."""
    return collect_exposures(study_history, pbq_history, mock_history, ledger, (), now).merged(extra, now)


# --------------------------------------------------------------------------- independence units (CYC7-06)

FAMILIES_PATH = Path(__file__).resolve().parent / "data" / "scenario_families.json"
_FAMILIES_CACHE = {}


def validate_families(data) -> list[str]:
    """Problems in a scenario-family file: {"families": {"FAM-id": [question ids, ...]}}; an ID in two families is an
    error (an item belongs to at most one scenario family)."""
    if not isinstance(data, dict) or not isinstance(data.get("families"), dict):
        return ["the file must be an object with a 'families' object"]
    problems, owner = [], {}
    for fam, ids in data["families"].items():
        if not isinstance(fam, str) or not fam:
            problems.append("a family ID must be a non-empty string")
            continue
        if not isinstance(ids, list) or not all(isinstance(i, str) and i for i in ids):
            problems.append(f"{fam}: members must be a list of question IDs")
            continue
        for qid in ids:
            if qid in owner and owner[qid] != fam:
                problems.append(f"{qid} is in two families ({owner[qid]}, {fam})")
            owner[qid] = fam
    return problems


BINDING_CLASSES = {"SAME_FAMILY", "GROUPED", "GROUPED_AMBIGUOUS"}
NON_BINDING_CLASSES = {"INDEPENDENT"}


def families_from_edges(pairs, prefix="FAM") -> dict:
    """docs/completion/independence/standard.md "Family construction rule": families are the connected components over
    BINDING edges. `pairs`: iterable of (question_a, question_b, final_class). SAME_FAMILY, GROUPED and
    GROUPED_AMBIGUOUS are binding; only INDEPENDENT is not; any other / unknown class is treated as binding (fail
    closed: an unresolved dependency stays grouped). An indirect chain A-B-C keeps A and C together even when A-C is
    INDEPENDENT; removing an edge (re-adjudicated INDEPENDENT) splits a family only when no other binding path
    remains (components are recomputed, never cut). Items with no binding edge are left out (their own family).
    Returns {"families": {"<prefix>-<first member>": [sorted members]}} in the scenario_families.json format."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, cls in pairs:
        if not (isinstance(a, str) and isinstance(b, str) and a and b) or a == b:
            continue
        find(a), find(b)
        if cls in NON_BINDING_CLASSES:
            continue
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    groups = defaultdict(list)
    for x in parent:
        groups[find(x)].append(x)
    fams = {f"{prefix}-{min(m)}": sorted(m) for m in groups.values() if len(m) > 1}
    return {"families": dict(sorted(fams.items()))}


def validate_family_links(data) -> list[str]:
    """Problems in the optional "links" list of a family file ([{pair, concept_id, class, meaning, decided_by,
    family}]): every link must join two members of the family it names, and its class must be a BINDING class
    (SAME_FAMILY = confirmed dependency; GROUPED / GROUPED_AMBIGUOUS = precautionary, NOT a confirmed duplicate)."""
    links = data.get("links", []) if isinstance(data, dict) else []
    if not isinstance(links, list):
        return ["'links' must be a list"]
    fams = data.get("families") if isinstance(data, dict) else None
    owner = {q: f for f, ids in (fams if isinstance(fams, dict) else {}).items() if isinstance(ids, list) for q in ids}
    problems = []
    for n, link in enumerate(links):
        pair = link.get("pair") if isinstance(link, dict) else None
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) for x in pair)):
            problems.append(f"link {n}: pair must be two question IDs")
            continue
        if link.get("class") not in BINDING_CLASSES:
            problems.append(f"link {n}: class {link.get('class')!r} is not a binding class")
        fam = link.get("family")
        if owner.get(pair[0]) is None or owner.get(pair[0]) != owner.get(pair[1]) or (fam and owner[pair[0]] != fam):
            problems.append(f"link {n}: {pair} is not inside one family ({fam})")
    return problems


def _installable_block(data):
    """CYC8-06: a review artefact carries its installable block under "install_format" (its top-level "families" may
    be a summary COUNT, e.g. families-final-v5.json "families": 211). Whenever "install_format" is an object, that block
    is the family data; otherwise the file itself is. Anything malformed is then rejected by _family_problems."""
    if isinstance(data, dict) and isinstance(data.get("install_format"), dict):
        return data["install_format"]
    return data


def _family_problems(data) -> list[str]:
    """validate_families, then (only for a structurally valid file) validate_family_links: a malformed file is a
    controlled ValueError, never an AttributeError."""
    return validate_families(data) or validate_family_links(data)


def family_metadata(path=None) -> dict:
    """{family_id: {"members", "link_classes", "basis"}} from the family file, preserving the link classes: "basis" is
    "confirmed_dependency" only when every link of the family is SAME_FAMILY; a family with any GROUPED /
    GROUPED_AMBIGUOUS link is "precautionary_grouping" (NOT evidence that its questions test identical reasoning);
    "no_links_recorded" when the file has no links for it. Eligibility treats every family the same (one unit)."""
    path = Path(path or FAMILIES_PATH)
    if not path.exists():
        return {}
    data = _installable_block(json.loads(path.read_text(encoding="utf-8")))
    problems = _family_problems(data)
    if problems:
        raise ValueError(f"Invalid scenario-family file {path}: " + "; ".join(problems[:5]))
    classes = defaultdict(set)
    for link in data.get("links", []):
        classes[link.get("family") or next(f for f, ids in data["families"].items() if link["pair"][0] in ids)] \
            .add(link["class"])
    out = {}
    for fam, ids in data["families"].items():
        cls = sorted(classes.get(fam, ()))
        basis = "no_links_recorded" if not cls else \
            "confirmed_dependency" if set(cls) == {"SAME_FAMILY"} else "precautionary_grouping"
        out[fam] = {"members": list(ids), "link_classes": cls, "basis": basis}
    return out


def load_families(path=None) -> dict:
    """{question_id: family_id} from scenario_families.json (absent file = no families; every item is its own family).
    A malformed file raises ValueError: reviewed independence data is never silently ignored."""
    path = Path(path or FAMILIES_PATH)
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return {}
    key = (str(path), stamp)
    if key not in _FAMILIES_CACHE:
        data = _installable_block(json.loads(path.read_text(encoding="utf-8")))
        # extra keys ("links", "link_class_note") are accepted; links are validated (binding classes, inside one family)
        problems = _family_problems(data)
        if problems:
            raise ValueError(f"Invalid scenario-family file {path}: " + "; ".join(problems[:5]))
        _FAMILIES_CACHE.clear()
        _FAMILIES_CACHE[key] = {qid: fam for fam, ids in data["families"].items() for qid in ids}
    return _FAMILIES_CACHE[key]


def independence_unit(item, families=None) -> str:
    """The independence unit of ONE item considered alone: unit_map([item], families). Counting over a bank must use
    unit_map (units are connected components over the whole bank, CYC8-05)."""
    qid = _field(item, "question_id") if not isinstance(item, str) else item
    return unit_map([item if not isinstance(item, str) else {"question_id": item}], families).get(qid, f"item:{qid}")


_FP_CACHE = {}


def _cached_fingerprint(item):
    prompt, options, key = _field(item, "prompt"), _field(item, "options"), _field(item, "correct_answer")
    try:
        k = (prompt, tuple(options) if isinstance(options, (list, tuple)) else options, key)
        hash(k)
    except TypeError:
        return content_fingerprint(item)
    if k not in _FP_CACHE:
        if len(_FP_CACHE) > 50000:
            _FP_CACHE.clear()
        _FP_CACHE[k] = content_fingerprint(item)
    return _FP_CACHE[k]


def unit_map(questions, families=None) -> dict:
    """THE distinct-unit computation (CYC7-06, CYC8-04/05): {question_id: independence unit} for a bank. Units are the
    CONNECTED COMPONENTS of a graph over the bank's questions whose edges are the union of
      * content identity: two IDs with the same content fingerprint (same stem, options and key) are one question;
      * family membership: members of one scenario family (families: {question_id: family_id}) are one opportunity.
    Union, never precedence: a family can never split an identical-content pair, and identical content joins families
    transitively. Monotone: adding edges (a family, a member, an identical clone) can only MERGE components, so the
    number of units never rises and no question ever moves to a finer unit. Labels: "family:<smallest family id>" for
    a component containing a family member, else "content:<fingerprint>", else "item:<question id>" (no content)."""
    families = load_families() if families is None else families
    ids, parent = [], {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    fps = {}
    for q in questions:
        qid = _field(q, "question_id") if not isinstance(q, str) else q
        node = ("q", qid)
        find(node)
        ids.append(qid)
        fp = None if isinstance(q, str) else _cached_fingerprint(q)
        if fp:
            union(node, ("content", fp))
            fps[qid] = fp
        if qid in families:
            union(node, ("family", str(families[qid])))
    labels = defaultdict(lambda: [None, None])  # root -> [smallest family id, smallest fingerprint]
    for node in list(parent):
        kind, value = node
        if kind == "q":
            continue
        slot = labels[find(node)]
        i = 0 if kind == "family" else 1
        if slot[i] is None or value < slot[i]:
            slot[i] = value
    out = {}
    for qid in ids:
        fam, fp = labels.get(find(("q", qid)), (None, None))
        out[qid] = f"family:{fam}" if fam is not None else f"content:{fp}" if fp is not None else f"item:{qid}"
    return out


# --------------------------------------------------------------------------- the evidence context (CDX3)

class EvidenceContext:
    """Everything needed to judge an attempt the way the engine does (CDX3-01/02): the bank, every showing (study,
    PBQ and mock history plus the exposure ledger), the content revisions, the policy and `now`. Built ONLY by
    build_context (or load_context, which reads the data dir and calls it). Display and report APIs
    (learning.learning_state, progress.build_report, coverage.item_status with history, web feedback) REQUIRE one, so
    no caller can judge evidence with partial exposure or without the shared rule."""
    __slots__ = ("now", "questions", "exposures", "revisions", "policy", "pbqs", "_units", "_unit_index",
                 "_families", "acceptance", "compatibility", "mock_problems")

    def __init__(self, _token, now, questions, exposures, revisions, policy, pbqs, units=None, families=None,
                 acceptance=None, compatibility=None, mock_problems=None):
        if _token is not _BUILD_TOKEN:
            raise TypeError("EvidenceContext is built only by evidence.build_context / load_context / "
                            "consumer_context")
        self.now, self.questions, self.exposures = now, questions, exposures
        self.revisions, self.policy, self.pbqs = revisions, policy, pbqs
        self._units, self._unit_index, self._families = units, None, families
        self.acceptance = acceptance if acceptance is not None else Acceptance([], [], [])
        self.compatibility = compatibility
        self.mock_problems = mock_problems or {}

    # round 14 (B1): consumers receive ACCEPTED records only (accept_rows, decided once when the context is built)
    @property
    def accepted_study(self):
        return self.acceptance.study

    @property
    def accepted_pbq(self):
        return self.acceptance.pbq

    study_rows = accepted_study  # the round-12a names (mastery): accepted, de-duplicated records
    pbq_rows = accepted_pbq

    def accept(self, rows, kind="mcq", compatibility=None):
        """The ACCEPTED records among `rows` under this context's decision (same bank, revisions, time and identity
        groups), in canonical order. Rows this context was not built from are judged together with the context's own
        records of that kind (so an identity contradiction with a context record still rejects them).
        `compatibility`: a caller's own concept-compatibility rules (a report judged under other rules)."""
        rows = list(rows or ())
        mine = self.acceptance.study if kind == "mcq" else self.acceptance.pbq
        known = self.acceptance.accepted_keys | set(self.acceptance.reasons)
        canon = {_canon(r) for r in rows if isinstance(r, dict)}
        own_rules = compatibility is None or compatibility is self.compatibility
        if own_rules and all(isinstance(r, dict) and (kind, _canon(r)) in known for r in rows):
            return [r for r in mine if _canon(r) in canon]
        own = [b["record"] for b in self.acceptance.rejected if b["kind"] == kind] + list(mine)
        extra = [r for r in rows if not (isinstance(r, dict) and (kind, _canon(r)) in known)]
        if not own_rules:
            extra = rows
        acc = accept_rows(own + extra if kind == "mcq" else (), own + extra if kind == "pbq" else (),
                          questions=self.questions, pbqs=self.pbqs, revisions=self.revisions,
                          compatibility=self.compatibility if own_rules else compatibility, now=self.now)
        return [r for r in (acc.study if kind == "mcq" else acc.pbq) if _canon(r) in canon]

    def rejected_count(self, rows, kind="mcq", compatibility=None):
        """How many of `rows` this context rejects (diagnostics; owner OQ-2: reported separately)."""
        keep = {_canon(r) for r in self.accept(rows, kind, compatibility)}
        return sum(1 for r in rows or () if not (isinstance(r, dict) and _canon(r) in keep))

    def judge(self, item, attempt, kind="mcq", use="status", **kw):
        """attempt_verdict for an explicit `item` (a catalog entry, a mock pseudo-record's item) with this context's
        revisions and policy; exposures / now / units only when the caller passes them (round 14, B4: consumers never
        call attempt_verdict themselves). A record this context rejected is judged by its rejection."""
        reason = self.acceptance.reasons.get((kind, _canon(attempt))) if isinstance(attempt, dict) else None
        if reason is not None:
            return Verdict(False, reason, utc_time(attempt.get("timestamp")) is not None, None,
                           _field(item, "concept_id") if item is not None else None)
        kw.setdefault("revisions", self.revisions)
        kw.setdefault("policy", self.policy)
        return attempt_verdict(item, attempt, kind=kind, use=use, **kw)

    @property
    def units(self):
        """{question_id: independence unit} over this context's bank (computed once, on first use)."""
        if self._units is None:
            self._units = unit_map(self.questions.values(), self._families)
        return self._units

    @property
    def unit_index(self):
        if self._unit_index is None:
            self._unit_index = UnitIndex(self.questions.values(), self.units)  # MV-01
        return self._unit_index

    # round 12a (K4): the context's own accessors, so no consumer rebuilds exposures, units or de-duplication
    @staticmethod
    def unique(records, kind="mcq"):
        """CDX1-09 de-duplication (unique_attempts): an exact duplicate (item, time) row is one attempt."""
        return unique_attempts(records, kind)

    def previous_exposure(self, ident, t, attempt=None, exclude=None):
        """The latest showing of `ident` before `t` that is not the attempt's own (own_tags) / not in `exclude`."""
        return previous_exposure(self.exposures, ident, t, own_tags(attempt) if exclude is None else exclude)

    def unit_previous_exposure(self, ident, t, attempt=None):
        """The latest non-own showing of ANY member of `ident`'s unit before `t` (round 11 C3; CYC12-06)."""
        return unit_previous_exposure(self.exposures, self.unit_index, ident, t, own_tags(attempt))

    def mate_revealed(self, ident, shown, cutoff, exclude, gap, now=None):
        """unit_mate_revealed over this context (mock freshness)."""
        return unit_mate_revealed(self.exposures, self.unit_index, ident, shown, cutoff, exclude, gap,
                                  revisions=self.revisions, policy=self.policy, now=self.now if now is None else now)

    @property
    def rejected(self):
        """Round 13 (owner rule: raw record kept for diagnostics), round 14 (B1: decided ONCE, eagerly, by
        accept_rows when the context is built): every study / PBQ row of this context that was rejected
        ([{"record", "kind", "reason"}]); such rows give no credit and no penalty and are bare showings only."""
        return [b for b in self.acceptance.rejected if isinstance(b["record"], dict)]

    def unit(self, question_id):
        """The independence unit of a question ID (CYC7-06); unknown IDs are their own unit."""
        return self.units.get(question_id, f"item:{question_id}")

    def verdict(self, attempt, use="evidence", kind="mcq", **kw) -> Verdict:
        """attempt_verdict for `attempt` against this context. An ID absent from the context's bank is
        "unknown_item" (exposure only, CDX4-01); a known object without a content_review field follows the
        documented "no review information" convention (unreviewed_question_ids)."""
        ident = attempt.get("pbq_id" if kind == "pbq" else "question_id") if isinstance(attempt, dict) else None
        item = (self.pbqs if kind == "pbq" else self.questions).get(ident) if isinstance(ident, str) else None
        reason = self.acceptance.reasons.get((kind, _canon(attempt))) if isinstance(attempt, dict) else None
        if reason is not None:  # round 14 (B1): a rejected record is judged by its rejection, in every use
            return Verdict(False, reason, utc_time(attempt.get("timestamp")) is not None, None,
                           _field(item, "concept_id") if item is not None else None)
        kw.setdefault("unknown", "no_review_info")
        kw.setdefault("units", self.unit_index)
        return attempt_verdict(item, attempt, kind=kind, use=use, revisions=self.revisions, policy=self.policy,
                               exposures=self.exposures, now=self.now, **kw)

    def ok(self, attempt) -> bool:
        """True when `attempt` is evidence under the engine's rule (use "evidence")."""
        return self.verdict(attempt).eligible


_BUILD_TOKEN = object()


def _installed_bank():
    from security_plus_engine.main import QUESTIONS
    return QUESTIONS


def _installed_pbqs():
    try:
        from security_plus_engine import pbq as pbq_engine
        return pbq_engine.load_pbqs()
    except (OSError, ValueError, KeyError, TypeError):
        return []


def consumer_context(questions=(), study=(), pbq=(), mock=(), ledger=(), session_showings=(), *, extra=None, now=None,
                     families=None, revisions=None, policy=None, pbqs=None, dedupe=False,
                     passthrough=False, compatibility=None) -> EvidenceContext:
    """Round 12a (K4): THE constructor every evidence consumer uses for its inputs, instead of assembling them itself:
    the exposures (collect_exposures over the given histories, merged with `extra`, the caller's extra exposure map,
    keeping its tags, taint and records; or `extra` itself when no history is given), the independence units over
    `questions` (lazily, once). Round 14 (B1): the study / PBQ records are ACCEPTED here, once (accept_rows: schema,
    time, identity groups; `accepted_study` / `accepted_pbq`, de-duplicated; `rejected` for diagnostics; `dedupe` is
    kept for callers and always holds), and the mock checks (mock_pbq_problems) are decided over the accepted PBQ
    records. A context that judges study records needs the bank: with records and no `questions` the installed bank
    is used; PBQ records are judged against `pbqs` (default: the installed catalog). `now` may be None (no future
    filter: the mock-freshness convention). `passthrough`: with no history given, use `extra` itself as the exposure
    map (a caller handing on an existing context's exposures). Unlike build_context it reads no learner file."""
    study = list(study or ())
    pbq = list(pbq or ())
    qs = list(questions or ())
    if study and not qs:
        qs = list(_installed_bank())
    catalog = list(pbqs) if pbqs is not None else (_installed_pbqs() if pbq else [])
    revisions = load_content_revisions() if revisions is None else revisions
    by_q = {_field(q, "question_id"): q for q in qs}
    by_p = {p.get("pbq_id"): p for p in catalog if isinstance(p, dict)}
    acceptance = accept_rows(study, pbq, questions=by_q, pbqs=by_p, revisions=revisions,
                             compatibility=compatibility, now=now)
    sources = study or pbq or mock or ledger or session_showings
    if sources or extra is None or not passthrough:
        exposures = collect_exposures((), (), mock or (), ledger or (), session_showings or (), now,
                                      acceptance=acceptance)
        if extra is not None:
            exposures = exposures.merged(extra, now)
    else:
        exposures = extra
    return EvidenceContext(_BUILD_TOKEN, now, by_q, exposures, revisions,
                           _default_policy() if policy is None else policy, by_p, None, families, acceptance,
                           compatibility, mock_pbq_problems(mock or (), acceptance.pbq, by_p))


EVIDENCE_KIND_TEXT = {
    "new_independent_evidence": "new independent evidence: an accepted answer to an item not shown before",
    "delayed_retrieval_of_known_item": "delayed retrieval of a known item: accepted under the seven-day rule (counted "
                                       "as evidence; whether it should be is owner question C9)",
    "spaced_review_practice": "spaced-review practice: a repeat of a known item inside the seven-day gap (never "
                              "mastery evidence)",
    "spaced_review_practice_miss": "spaced-review practice answered wrongly (a miss always counts)",
    "not_evidence": "not evidence (rejected or ineligible record)",
}


def evidence_kind(context, attempt, kind="mcq") -> str:
    """Round 13 (C9 labels; owner 2026-11-11, no policy change): what an answer is, for reports. A label only: it is
    read from the verdict and the item's previous non-own showing and never changes any outcome."""
    v = context.verdict(attempt, kind=kind)
    if v.blocker == "revealed_repeat":
        return "spaced_review_practice"
    if not v.eligible:
        return "not_evidence"
    ident = attempt.get("pbq_id" if kind == "pbq" else "question_id")
    t = utc_time(attempt.get("timestamp"))
    shown = utc_time(attempt.get("shown_at")) or t
    prev = context.previous_exposure(ident, shown, attempt)
    if prev is None:
        return "new_independent_evidence"
    if shown - prev >= timedelta(days=context.policy["retention_gap_days"]):
        return "delayed_retrieval_of_known_item"
    return "spaced_review_practice_miss"


def require_context(context, where):
    """Raise unless `context` is an EvidenceContext (no permissive default for evidence displays, CDX3)."""
    if not isinstance(context, EvidenceContext):
        raise ValueError(f"{where} needs an evidence context (evidence.build_context / load_context): evidence is "
                         "never judged without study, PBQ, mock and exposure-ledger history")
    return context


def build_context(questions, study_history=(), pbq_history=(), mock_history=(), ledger=(), *, now, revisions=None,
                  policy=None, pbqs=None, session_showings=(), families=None, compatibility=None) -> EvidenceContext:
    """THE one constructor of an EvidenceContext. `now` (aware) is required; every history is an exposure source.
    Round 14 (B1): every study / PBQ record is accepted or rejected HERE, once, with every validity layer
    (accept_rows: schema, time, identity groups in any order; the link facts are grouped in collect_exposures; the
    mock checks in mock_pbq_problems); consumers read `accepted_study` / `accepted_pbq` and the exposures built from
    them (a rejected record is a bare showing only; the raw record stays in `rejected` for diagnostics)."""
    if now is None or getattr(now, "tzinfo", None) is None:
        raise ValueError("build_context needs a timezone-aware now")
    if pbqs is None:
        pbqs = _installed_pbqs()
    mocks = [r for r in mock_history or () if isinstance(r, dict)]
    questions = list(questions)
    revisions = load_content_revisions() if revisions is None else revisions
    by_q = {q.question_id: q for q in questions}
    by_p = {p.get("pbq_id"): p for p in pbqs if isinstance(p, dict)}
    # cycle 7: every row reaches the strict parser (non-objects are counted, never silently dropped)
    acceptance = accept_rows(study_history or (), pbq_history or (), questions=by_q, pbqs=by_p, revisions=revisions,
                             compatibility=compatibility, now=now)
    return EvidenceContext(_BUILD_TOKEN, now, by_q,
                           collect_exposures((), (), mocks, ledger or (), session_showings or (), now,
                                             acceptance=acceptance),
                           revisions, _default_policy() if policy is None else policy, by_p,
                           unit_map(questions, families), families, acceptance, compatibility,
                           mock_pbq_problems(mocks, acceptance.pbq, by_p))


def mock_pbq_problems(mocks, accepted_pbq, pbqs) -> dict:
    """Round 13 (owner Q7) / round 14 (A1, MODES12-01; L5 decided once per context): {(sitting started_at, PBQ id):
    problem} for every PBQ item of every mock. A mock PBQ item's points are DERIVED from its original response record
    (the ACCEPTED native PBQ row of that sitting) by THE derivation the scorer uses (mock_exam.pbq_points); they must
    equal it, its max must be the mock's PBQ weight and the native row's max the PBQ's points. An answered PBQ
    without an accepted native row is unverifiable; two different accepted native rows for one sitting's PBQ are a
    contradiction."""
    if not any(isinstance(r, dict) and r.get("items") for r in mocks or ()):
        return {}
    from security_plus_engine import mock_exam
    try:
        weight = mock_exam.load_profile()["practice_policy"]["pbq_point_weight"]
    except (OSError, ValueError, KeyError, TypeError):
        weight = None
    natives = [x for x in accepted_pbq if x.get("mode") == "mock_exam"]
    out = {}
    for r in mocks or ():
        if not isinstance(r, dict) or not isinstance(r.get("items"), list):
            continue
        started = r.get("started_at") if isinstance(r.get("started_at"), str) else None
        start = utc_time(started)
        for it in r["items"]:
            if not (isinstance(it, dict) and it.get("kind") == "pbq" and isinstance(it.get("id"), str)):
                continue
            ident = it["id"]
            native = [x for x in natives if x.get("pbq_id") == ident and start is not None
                      and (utc_time(x.get("shown_at")) == start or x.get("attempt_id") == f"mock-{started}-{ident}")]
            points, maximum = it.get("points"), it.get("max")
            if not native:
                # overnight 2026-11-12 (CYC14-05): an item marked ANSWERED needs its response record whatever it
                # scored (a zero score is still a claim about responses); only an unanswered item may lack one
                problem = "pbq_unverifiable" if it.get("answered") is True or (_num(points) and points > 0) else None
            elif len(native) > 1:
                problem = "inconsistent_record"
            else:
                n, item = native[0], (pbqs or {}).get(ident)
                total = sum(t.get("points", 0) for t in item.get("tasks") or () if isinstance(t, dict)
                            and _num(t.get("points"))) if isinstance(item, dict) else None
                ok = _num(points) and _num(maximum) and maximum > 0 and _num(n.get("fraction")) \
                    and (weight is None or abs(maximum - weight) <= 1e-9) \
                    and abs(points - mock_exam.pbq_points(maximum, n["fraction"])) <= 1e-9 \
                    and (not total or (_num(n.get("max")) and abs(n["max"] - total) <= 1e-3))
                problem = None if ok else "inconsistent_record"
            if problem:
                out[(started, ident)] = problem
    return out


def open_session_showings(directory=None) -> list:
    """MODES6-02: test_sessions.open_showing_exposures() for the data dir (`directory`, default the learner data dir):
    every item on screen in an open session, each with its owner_attempt_id. Malformed session documents raise
    MalformedExposure (fail closed: no evidence context is built)."""
    from security_plus_engine import test_sessions as ts
    try:
        if directory is None:
            return ts.open_showing_exposures()
        base = Path(directory)
        return ts.open_showing_exposures(ts._read_doc(base / ts.SESSIONS_NAME, "sessions"),
                                         ts.load_sequential(base / ts.SEQUENTIAL_NAME))
    except ts.SessionError as exc:
        raise MalformedExposure(f"Open test sessions cannot be read ({exc}); evidence is withheld.") from exc


def load_context(questions, study_history, *, now, directory=None, session_showings=None) -> EvidenceContext:
    """build_context with the PBQ history, mock history, exposure ledger AND open test-session showings
    (open_session_showings) read from the data dir (`directory`, default history.data_dir()). A malformed file raises
    history.HistoryFormatError (MalformedExposure for session documents): exposure is never silently dropped."""
    base = Path(directory) if directory is not None else hist.data_dir()
    return build_context(questions, study_history, hist.load_history(base / "pbq_history.json"),
                         hist.load_history(base / "mock_exam_history.json"), hist.load_history(base / LEDGER_NAME),
                         now=now, session_showings=open_session_showings(directory) if session_showings is None
                         else session_showings)


# --------------------------------------------------------------------------- exposure (CX-4, CX-7)

class MalformedExposure(hist.HistoryFormatError):
    """An exposure row that names no item (CYC7-04): the evidence context cannot be built (fail closed)."""


_META_CONFLICT = {"conflict": True}


class Exposures(dict):
    """{item_id: sorted aware datetimes} of every showing, plus (cycle 7):
      tagged   {item_id: sorted [(time, tag)]}: tag ("attempt", attempt_id) / ("sitting", start) / ("study",) ... so a
               verdict can ignore an attempt's OWN showing and nothing else;
      tainted  item IDs with a showing at an UNKNOWN time (a malformed row that names the item): never positive or
               first-attempt evidence (exposure_unknown_time);
      malformed  how many rows could not be parsed at all (non-objects; they name no item)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.tagged, self.tainted, self.malformed = {}, set(), 0
        # MV-01 / CYC10-03/05: study answers per item (validated by the verdict when an exemption is considered),
        # reveal-gate feedback rows (not mock reviews), and orphaned open showings past their TTL (MODES9-01)
        self.answers, self.reveals, self.expired_open = {}, set(), set()
        # round 11 (C2): the one normaliser's ownership facts. records {attempt key: (item, time, record, kind)} (the
        # answer rows; a legacy row without attempt_id gets row_key's derived key, provenance "legacy_inferred");
        # duplicate_ids: keys on two different answers; links: RECORDED owner links (item, key, session, version)
        # from ledger / session rows, validated by conflicting_ids
        self.records, self.duplicate_ids, self.links = {}, set(), []
        # round 13/14: per showing event the row facts a link check / the own-answer exemption reads (kind, context,
        # sitting, session, fingerprint); two different fact sets for ONE showing are a conflict (B2: group, then
        # decide; never the first row's facts). shared_ids: keys used by an MCQ AND a PBQ record (own nothing).
        self.meta, self.shared_ids = {}, set()

    def add_record(self, key, ident, t, rec, kind):
        """Round 13 (X1, CYC12-03): one attempt identity per record type (its attempt_id; a legacy row without one is
        identified by its item and time, row_key). A byte-identical copy collapses; any other record of the same type
        under the same identity (another item, time OR payload) makes it contradictory, whatever the order. Within one
        context accept_rows has rejected such records already (round 14); this decides merged maps."""
        old = self.records.get(key)
        if old is not None and old[3] != kind:
            self.shared_ids.add(key)
        elif old is not None and ((old[0], old[1]) != (ident, t) or _canon(old[2]) != _canon(rec)):
            self.duplicate_ids.add(key)
        elif old is None:
            self.records[key] = (ident, t, rec, kind)

    def add_meta(self, key, facts):
        """Round 14 (B2, CYC13-04): record the facts of one showing; two different fact sets make it a conflict (owned
        by nobody), whatever the order rows or merged maps arrive in."""
        old = self.meta.get(key)
        if old is None:
            self.meta[key] = facts
        elif old != facts:
            self.meta[key] = _META_CONFLICT

    def add(self, ident, t, tag):
        self.setdefault(ident, []).append(t)
        self.tagged.setdefault(ident, []).append((t, tag))

    def finish(self):
        for k in list(self):
            self[k] = sorted(self[k])
            self.tagged[k] = sorted(self.tagged.get(k, ()), key=lambda x: (x[0], str(x[1])))
        return self

    def merged(self, other, now=None):
        out = Exposures()
        for src in (self, {} if other is None else other):  # CYC8-01: an empty map can still carry taint
            for k, times in src.items():
                if isinstance(times, datetime):
                    times = [times]
                tags = getattr(src, "tagged", {}).get(k)
                pairs = tags if tags is not None else [(t, ("extra",)) for t in times or () if t is not None]
                for t, tag in pairs:
                    if now is None or t <= now:
                        out.add(k, t, tag)
            out.tainted |= set(getattr(src, "tainted", ()))
            out.malformed += getattr(src, "malformed", 0)
            for k, rows in getattr(src, "answers", {}).items():
                out.answers.setdefault(k, []).extend(rows)
            for key, (ident, t, rec, kind) in getattr(src, "records", {}).items():
                if now is None or t <= now:
                    out.add_record(key, ident, t, rec, kind)
            out.duplicate_ids |= set(getattr(src, "duplicate_ids", ()))
            out.shared_ids |= set(getattr(src, "shared_ids", ()))
            for k, v in getattr(src, "meta", {}).items():
                out.add_meta(k, v)
            out.links.extend(getattr(src, "links", ()))
            out.reveals |= set(getattr(src, "reveals", ()))
            out.expired_open |= set(getattr(src, "expired_open", ()))
        return out.finish()


def _ids_named(value):
    if isinstance(value, str) and value:
        return [value]
    if isinstance(value, (list, tuple)):
        return [v for v in value if isinstance(v, str) and v]
    return []


def _row_tag(r, default):
    # MODES7-03: a ledger row for an item ON SCREEN awaiting its owner's answer (Adaptive Session) carries
    # "owner_attempt_id": tagged ("open", owner) exactly like an open test-session showing (the owner's own answer is
    # exempt; every other attempt sees it; selection/spacing treat it as not yet spent)
    if isinstance(r.get("owner_attempt_id"), str) and r["owner_attempt_id"]:
        return ("open", r["owner_attempt_id"])
    if isinstance(r.get("attempt_id"), str) and r["attempt_id"]:
        return ("attempt", r["attempt_id"])
    sitting = r.get("sitting")
    if isinstance(sitting, str) and sitting:
        return ("sitting", utc_time(sitting) or sitting)
    return default


def _legacy_reveal_ref(r):
    """The attempt reference inside a legacy reveal row's exposure_id ("<context>:<sitting>:<ref>[:<minute>]:<item>",
    test_sessions._ledger_row), or None. Accepted as an owner only when it names an answer on the same item
    (owner_of); any other ref leaves the row unowned (a showing for every attempt)."""
    import re
    eid, context, sitting, item = r.get("exposure_id"), r.get("context"), r.get("sitting"), r.get("item_id")
    if not all(isinstance(x, str) for x in (eid, context, item)):
        return None
    prefix, suffix = f"{context}:{sitting}:" if isinstance(sitting, str) else f"{context}:", f":{item}"
    if not (eid.startswith(prefix) and eid.endswith(suffix)) or len(eid) <= len(prefix) + len(suffix):
        return None
    mid = eid[len(prefix):-len(suffix)]
    m = re.fullmatch(r"(.+):\d{8}T\d{4}", mid)
    ref = m.group(1) if m else mid
    return ref or None


def _row_session(r):
    """The Adaptive session an adaptive_open row was written in: its session_id field (round 11), else the one inside
    its exposure_id ("adaptive_shown:<session>:<attempt>:<item>")."""
    if isinstance(r.get("session_id"), str) and r["session_id"]:
        return r["session_id"]
    eid = r.get("exposure_id")
    if r.get("context") == "adaptive_open" and isinstance(eid, str):  # round 14 (A3): the closed format of ONE writer
        parts = eid.split(":")
        if len(parts) == 4 and parts[0] == "adaptive_shown" and parts[2] == r.get("owner_attempt_id"):
            return parts[1] or None
    return None


OPEN_LEDGER_ROW_TTL = timedelta(hours=12)  # MODES8-04: how long an unanswered Adaptive showing stays "on screen"


def collect_exposures(study_history=(), pbq_history=(), mock_history=(), ledger=(), session_showings=(),
                      now=None, *, acceptance=None) -> Exposures:
    """THE one source of exposure (cycle 7): every time an item was SHOWN, from every mode, strictly parsed.
      study attempts / PBQ attempts   at their timestamp (provisional, unreviewed, retired, superseded included)
      mock records                    every item at the sitting start (else submission), tag ("sitting", start)
      ledger rows                     reveal-gate, abandoned / unfinished mock and test-session rows
      session_showings                open test-session showings not yet in the ledger (same row shape as the ledger)
    Round 14 (B1): only ACCEPTED study / PBQ records (accept_rows; `acceptance` from the evidence context, else an
    item-free acceptance of the given rows) are answer records (`records`, `answers`, owner tags); a REJECTED record is
    a bare showing of its item at its time (tag ("rejected",): it owns nothing and is nobody's own showing), and a
    rejected record that names an item without a valid time taints it.
    Ledger / session rows must be {"record_type": "exposure", "item_id": str, "timestamp": aware ISO}; optional
    "attempt_id" (the answer this showing led to) or "sitting" mark it as that attempt's / sitting's OWN showing, which
    is the only exposure a verdict ignores. Fail closed: a row that names an item but has no valid time TAINTS the item
    (exposure at an unknown time: never positive or first-attempt evidence); a ledger/session/mock-item row that
    names no item raises MalformedExposure. Times after `now` are ignored."""
    out = Exposures()
    if acceptance is None:
        acceptance = accept_rows(study_history, pbq_history, now=now)

    def add(ident, t, tag):
        if t is None:
            out.tainted.add(ident)
        elif now is None or t <= now:
            out.add(ident, t, tag)

    for kind, rows, key in (("study", acceptance.study, "question_id"), ("pbq", acceptance.pbq, "pbq_id")):
        for r in rows:
            ident = r[key]
            t = utc_time(r.get("timestamp"))
            rk = row_key(r, "pbq" if kind == "pbq" else "mcq")
            tag = ("attempt", rk) if rk and not r.get("owner_attempt_id") else _row_tag(r, (kind,))
            add(ident, t, tag)
            if t is not None and (now is None or t <= now):
                if kind == "study":
                    out.answers.setdefault(ident, []).append((t, r))
                if rk:
                    out.add_record(rk, ident, t, r, "pbq" if kind == "pbq" else "mcq")
    for bad in acceptance.rejected:  # quarantined records: bare showings only
        r, key = bad["record"], "pbq_id" if bad["kind"] == "pbq" else "question_id"
        ids = _ids_named(r.get(key)) if isinstance(r, dict) else []
        if not ids:
            out.malformed += 1
            continue
        t = utc_time(r.get("timestamp")) if isinstance(r.get(key), str) else None
        for ident in ids:
            add(ident, t, ("rejected",))
    for r in mock_history or ():
        if not isinstance(r, dict) or "items" not in r:
            continue  # not a mock with items (readiness reports malformed mock summaries itself)
        if not isinstance(r["items"], list):
            raise MalformedExposure("A mock exam record has an 'items' value that is not a list.")
        start = utc_time(r.get("started_at")) or utc_time(r.get("submitted_at"))
        tag = ("sitting", start) if start is not None else ("sitting", r.get("started_at"))
        if not isinstance(tag[1], (str, datetime)):
            tag = ("sitting", None)  # never a list / dict in a tag (round 14 totality)
        for it in r["items"]:
            ids = _ids_named(it.get("id")) if isinstance(it, dict) else []
            if not ids:
                raise MalformedExposure("A mock exam item names no item ID; exposure cannot be established.")
            for ident in ids:
                add(ident, start if isinstance(it.get("id"), str) else None, tag)
    for r in ledger or ():
        if not isinstance(r, dict) or r.get("record_type") != "exposure":
            raise MalformedExposure("An exposure row is not an exposure record; exposure cannot be established.")
        ids = _ids_named(r.get("item_id"))
        if not ids:
            raise MalformedExposure("An exposure row names no item ID; exposure cannot be established.")
        t = utc_time(r.get("timestamp")) if isinstance(r.get("item_id"), str) else None
        tag = _row_tag(r, ("ledger",))
        kind = reveal_kind(r)  # round 14 (A3): the declared kind, else the closed legacy table (never a name pattern)
        session = None
        if _answer_reveal(kind) and isinstance(r.get("item_id"), str):
            # round 11 (C1/C2, CYC11-03): a reveal row belongs to the answer it NAMES: its recorded attempt_id, else
            # (legacy rows; owner Q6) the EXACT answer reference inside its exposure_id, resolved by owner_of against
            # the answer records (which may come from another source merged later); never a context prefix, a
            # timestamp adjacency or (round 13) the sitting
            aid = r.get("attempt_id") if isinstance(r.get("attempt_id"), str) and r["attempt_id"] else None
            ref = aid or _legacy_reveal_ref(r)
            tag = ("reveal", ref) if isinstance(ref, str) and ref else tag
            session = r.get("session_id") if isinstance(r.get("session_id"), str) else None
        elif isinstance(r.get("owner_attempt_id"), str) and r["owner_attempt_id"] and isinstance(r.get("item_id"), str):
            session = _row_session(r)
        if t is not None and isinstance(r.get("item_id"), str):
            # round 13: the row facts owner_of (CYC12-02) and own_answer_exempt (owner Q4) read; round 14 (B2): two
            # different fact sets for one showing are a conflict
            out.add_meta((r["item_id"], t, tag), {
                "kind": kind, "context": r.get("context") if isinstance(r.get("context"), str) else "",
                "sitting": r.get("sitting") if isinstance(r.get("sitting"), str) else None,
                "session": session,
                "fp": r.get("content_fingerprint") if isinstance(r.get("content_fingerprint"), str) else None})
        for ident in ids:
            add(ident, t, tag)  # MODES9-01: the owner tag is NEVER rewritten (a completed answer keeps its exemption)
            if t is not None and _answer_reveal(kind):
                out.reveals.add((ident, t))
            if tag[0] == "open" and t is not None and now is not None and now - t > OPEN_LEDGER_ROW_TTL:
                out.expired_open.add((ident, tag[1]))  # MODES8-04: spent for SELECTION only (seen_ids)
    # MODES6-02: items ON SCREEN in open test sessions (test_sessions.open_showing_exposures rows: item_id, shown_at,
    # owner_attempt_id, sitting) or ledger-shaped rows. The owner attempt's own answer is exempt (tag ("attempt",
    # owner)); every other attempt sees the showing.
    for r in session_showings or ():
        if not isinstance(r, dict):
            raise MalformedExposure("An open-session showing is not an object; exposure cannot be established.")
        ids = _ids_named(r.get("item_id"))
        if not ids:
            raise MalformedExposure("An open-session showing names no item ID; exposure cannot be established.")
        when = r.get("shown_at") if "shown_at" in r else r.get("timestamp")
        t = utc_time(when) if isinstance(r.get("item_id"), str) else None
        owner = r.get("owner_attempt_id") or r.get("attempt_id")  # W-O rows / ledger-shaped rows
        sitting = r.get("sitting") if isinstance(r.get("sitting"), str) else None
        tag = ("open", owner) if isinstance(owner, str) and owner else ("open", sitting)
        if isinstance(owner, str) and owner and isinstance(r.get("item_id"), str):
            out.links.append((r["item_id"], owner, None, None))  # round 11: the owner must answer THIS item
        for ident in ids:
            add(ident, t, tag)
    return out.finish()


def seen_ids(exposures) -> set:
    """Item IDs SEEN for selection and spacing holds: any exposure except an open-session showing that is still on
    screen and unanswered (tag ("open", owner)): that item is not yet spent, so holds and drops still apply to it.
    Plain {id: times} maps have no tags: every key is seen."""
    tagged = getattr(exposures, "tagged", None)
    if tagged is None:
        return set(exposures or ())
    expired = getattr(exposures, "expired_open", set())
    return {k for k in exposures if any(tag[0] != "open" or (k, tag[1]) in expired for _, tag in tagged.get(k, ()))} \
        | set(getattr(exposures, "tainted", ()))


def exposure_times(study_history=(), pbq_history=(), mock_history=(), ledger=(), now=None) -> Exposures:
    """collect_exposures without open-session showings (kept for existing callers)."""
    return collect_exposures(study_history, pbq_history, mock_history, ledger, (), now)


def ledger_path_near(path) -> Path:
    """The exposure ledger in the same data directory as `path` (a history or progress file)."""
    return Path(path).with_name(LEDGER_NAME)


def default_ledger_path() -> Path:
    return hist.data_dir() / LEDGER_NAME


def load_exposure_ledger(path=None) -> list:
    """Ledger rows ([] when absent). A malformed file raises history.HistoryFormatError and is never modified."""
    return hist.load_history(Path(path or default_ledger_path()))


def mock_state_exposures(state, timestamp, context="mock_exam") -> list[dict]:
    """Exposure rows for an in-progress mock state: the item at `position` (being shown) and every answered item.
    exposure_id is stable per sitting and item, so re-saving never duplicates a row."""
    try:
        items = state["form"]["items"]
        started, seed = state.get("started_at"), state["form"].get("seed")
    except (KeyError, TypeError):
        return []
    shown = set()
    pos = state.get("position")
    if isinstance(pos, int) and not isinstance(pos, bool) and 0 <= pos < len(items):
        shown.add(pos)
    for k in (state.get("responses") or {}):
        if isinstance(k, str) and k.isdigit() and int(k) < len(items):
            shown.add(int(k))
    rows = []
    for i in sorted(shown):
        it = items[i]
        if isinstance(it, dict) and isinstance(it.get("id"), str):
            rows.append({"record_type": "exposure", "exposure_id": f"{context}:{started}:{seed}:{i}:{it['id']}",
                         "item_id": it["id"], "kind": it.get("kind"), "context": context, "sitting": started,
                         "timestamp": timestamp})
    return rows


def record_exposures(rows, path=None) -> int:
    """Append exposure rows under the shared history lock, re-reading the ledger first; rows whose exposure_id is
    already stored are skipped (idempotent). Never gives performance credit. Returns the number written."""
    rows = [r for r in rows if isinstance(r, dict) and isinstance(r.get("exposure_id"), str) and r["exposure_id"]]
    if not rows:
        return 0
    path = Path(path or default_ledger_path())
    with hist.locked(path):
        current = hist.load_history(path)
        known = {r.get("exposure_id") for r in current}
        new = []
        for r in rows:
            if r["exposure_id"] not in known:
                known.add(r["exposure_id"])
                new.append(r)
        if new:
            hist.atomic_write_text(path, json.dumps(current + new, indent=2), prefix=".exposure_ledger_")
    return len(new)


# --------------------------------------------------------------------------- cognitive level (CX-6)

_POLICY_CACHE = {}


def _default_policy():
    """The bundled mastery policy, cached by file modification time (cognitive_level runs once per item)."""
    from security_plus_engine import mastery
    try:
        key = mastery.POLICY_PATH.stat().st_mtime_ns
    except OSError:
        return mastery.load_policy()
    if key not in _POLICY_CACHE:
        _POLICY_CACHE.clear()
        _POLICY_CACHE[key] = mastery.load_policy()
    return _POLICY_CACHE[key]


def applied_claim_level(q, policy=None, evidence_levels=None) -> tuple[str, str]:
    """The level used where a report CLAIMS applied coverage or readiness (readiness application share, coverage
    matrix levels). Same accessor; a reviewed level is used as is. For a label-fallback item the level is capped by
    the text heuristic (assessment_demand; recall = foundational), basis "label_fallback_capped" when the cap
    lowered it: unreviewed labels must never satisfy an application claim on their own (Phase 3 B6 / review A1).
    Mastery dimensions keep the plain fallback (cognitive_level)."""
    level, basis = cognitive_level(q, policy, evidence_levels)
    if basis != "label_fallback" or not isinstance(_field(q, "prompt"), str):
        return level, basis
    from security_plus_engine import assessment_demand, mastery
    demand = assessment_demand.classify(q if isinstance(q, dict) else {"prompt": q.prompt,
                                                                       "difficulty": _field(q, "difficulty")})[0]
    demand = {"recall": "foundational"}.get(demand, demand)
    if mastery.CORE.index(demand) < mastery.CORE.index(level):
        return demand, "label_fallback_capped"
    return level, basis


def cognitive_level(q, policy=None, evidence_levels=None) -> tuple[str, str]:
    """(level, basis) with level in foundational/understanding/application/advanced. basis "evidence_level" when the
    item has a reviewed level in evidence_levels.json, else "label_fallback" (the mastery label mapping
    difficulty x question_type). Mastery (dimension_for), readiness (application share) and the coverage /
    acceptance matrices all call this, so they agree; callers report how many items used the fallback."""
    from security_plus_engine import mastery
    policy = policy or _default_policy()
    qid = _field(q, "question_id")
    row = None
    if policy.get("use_evidence_levels"):
        levels = mastery.load_evidence_levels() if evidence_levels is None else evidence_levels
        row = (levels.get("items") or {}).get(qid)
    if row and row.get("level") in mastery.CORE:
        return row["level"], "evidence_level"
    shape = "scenario" if _field(q, "question_type") == "scenario" else "MCQ"
    key = f"{_field(q, 'difficulty')}-{shape}"
    for dim, kinds in policy["dimension_of"].items():
        if key in kinds:
            return dim, "label_fallback"
    raise ValueError(f"No cognitive level for {qid}: difficulty/type {key}")
