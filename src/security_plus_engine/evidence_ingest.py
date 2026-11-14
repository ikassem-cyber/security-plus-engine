"""Evidence refactor stage S2 (SHADOW ONLY, 2026-11-12): one pure ingest step for study (MCQ) and PBQ rows.

    ingest(study=(), pbq=(), *, questions, pbqs, revisions, compatibility=None, now, policy=INTERIM_POLICY)
        -> EvidenceLedger

Design §2.1/§2.3; contract docs/completion/evidence-refactor/contract.md. No consumer reads this yet: the engine still
uses evidence.accept_rows, and tests/test_refactor_s2_ingest.py checks that both decide every row the same way.

Plain English, for each history file:
  1. decode: a row that is not an object, or names no item, is refused (it is still kept for step 3);
  2. check every field with the engine's own schema rows (evidence.conforming: one derivation, not a copy) and the
     time rule (evidence.time_problem);
  3. put rows that share an attempt id or the same (item, instant) into one group (union-find, so input order never
     matters; refused rows join their groups too, the CYC14-04 rule); a group holding two different payloads refuses
     every member that was otherwise fine ("identity.conflict"); exact copies collapse into one event;
  4. turn every accepted row into a frozen event; every refused row becomes a Rejection naming its rule.
A malformed ROW never raises. Only a file-level value that is not a list raises history.HistoryFormatError."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional

from security_plus_engine import evidence, history as hist
from security_plus_engine.evidence_schema import (
    INTERIM_POLICY, Answer, Confidence, KeyProvenance, LegacyPBQResult, MockMCQ, MockPBQ, MockPBQLink, MockSitting,
    PBQResponse, Placement, Policy, Qualification, RecordType, Rejection, RowRef, Showing, ShowingKind, VersionClass,
    VersionRef, canonical_sha256, freeze)
from security_plus_engine.learning import utc_time

STUDY_FILE, PBQ_FILE = "study_history.json", "pbq_history.json"
MOCK_FILE, LEDGER_FILE, SESSION_FILE = "mock_exam_history.json", "exposure_ledger.json", "open_sessions"

# ------------------------------------------------------------------------------------------------ the rule registry
# Every rule id ingest can produce, with the evidence.accept_rows reason it maps to. Schema rule ids are enumerated
# FROM the engine's schema tables, so a new schema row appears here automatically.
DECODE_RULES = {
    "decode.not_object": "malformed_field",  # the row is not a JSON object
    "decode.item_id": "malformed_field",  # question_id / pbq_id missing, empty or not a string
    "decode.unreadable": "malformed_field",  # a rule raised on the row (accept_rows: "a record no rule can read")
}
TIME_RULES = {"time.no_timestamp": "no_timestamp", "time.invalid_shown_time": "invalid_shown_time"}
IDENTITY_RULES = {"identity.conflict": "inconsistent_record"}


def schema_rules():
    """{rule id: None} for every row of evidence.MCQ_SCHEMA / PBQ_SCHEMA (the reason is the row's own blocker)."""
    return {**{f"mcq_schema.{n}": None for n, _ in evidence.MCQ_SCHEMA},
            **{f"pbq_schema.{n}": None for n, _ in evidence.PBQ_SCHEMA}}


RULES = {**DECODE_RULES, **schema_rules(), **TIME_RULES, **IDENTITY_RULES}
UNATTRIBUTED = "schema.unattributed"  # never expected: conforming refused a row but no single schema row did

# ---- S3 registries (kept apart from RULES, the 24 study/PBQ row rules S2 pins) ----------------------------------
# Record rules for mock records, ledger rows and open-session showings: rule id -> (reason, effect). Effects:
#   "reject"   the row is a Rejection (it is not a sitting / showing); nothing else happens
#   "withhold" the row is a Rejection AND the whole ledger is marked `withheld` (production raises MalformedExposure
#              for the file: fail closed, no evidence context is built)
#   "taint"    not a rejection: the row is a showing at an UNKNOWN time (its items are tainted)
MOCK_RULES = {
    "mock.not_object": ("malformed_field", "reject"),  # collect_exposures skips it; readiness ignores it
    "mock.items_not_list": ("malformed_field", "withhold"),  # evidence.py collect_exposures: items not a list
    "mock.item_no_id": ("malformed_field", "withhold"),  # an item that names no item id (or is not an object)
    "mock.record_type": ("malformed_field", "reject"),  # readiness.mock_evidence filter: record_type != mock_exam
    "mock.summary": ("malformed_field", "reject"),  # readiness filter: overall / unseen percent malformed
    "mock.submitted_at": ("no_timestamp", "reject"),  # readiness filter: no aware submitted_at
    "mock.future": ("future", "reject"),  # readiness filter: submitted after `now`
    "mock.item_id": ("malformed_field", "reject"),  # CYC14-03: a list-typed item id (production: malformed_item_id)
    "mock.item_kind": ("malformed_field", "reject"),  # an item kind other than mcq / pbq (production: provenance)
}
LEDGER_RULES = {
    "ledger.not_exposure": ("malformed_field", "withhold"),  # not {"record_type": "exposure"}
    "ledger.no_item": ("malformed_field", "withhold"),  # names no item id
    "ledger.no_time": (None, "taint"),  # names an item but has no aware timestamp (or a list item id)
}
SESSION_RULES = {
    "session.not_object": ("malformed_field", "withhold"),
    "session.no_item": ("malformed_field", "withhold"),
    "session.no_time": (None, "taint"),
}
# K-rule and O-rule (not rejections: they decide a showing's kind and owner)
SHOWING_RULES = {
    "ledger.reveal_kind": "evidence.reveal_kind: declared kind, else the closed LEDGER_CONTEXTS table; unknown or "
                          "contradictory -> LEGACY_UNKNOWN",
    "link.owner": "evidence.owner_of, once per showing: the named answer is accepted, same item, not conflicting, "
                  "same fingerprint / session",
}
# M-rules (qualification of a valid sitting; reason = the production readiness reason)
QUALIFY_RULES = {
    "mock.q.short": "short", "mock.q.provenance": "provenance", "mock.q.item_status": "item_<blocker>",
    "mock.q.pbq_link": "item_pbq_unverifiable / item_inconsistent_record", "mock.q.unscored": "unscored_items",
    "mock.q.summary_mismatch": "summary_mismatch", "mock.q.contradictory_answered": "contradictory_answered",
    "mock.q.duration": "over_time_or_untimed", "mock.q.answer_time": "invalid_answer_time",
    "mock.q.fresh": "not_fresh", "mock.q.stale": "stale", "mock.q.guess_majority": "guess_majority",
}
S3_RECORD_RULES = {**MOCK_RULES, **LEDGER_RULES, **SESSION_RULES}
ALL_RULES = {**{k: (v, "reject") for k, v in RULES.items()}, **S3_RECORD_RULES}

# ShowingKind of the plain-showing contexts (LEDGER_CONTEXTS value "showing"): a CLOSED table built from the same
# constants as evidence.LEDGER_CONTEXTS (tests check that the two tables cover the same names)
SHOWING_CONTEXT_KINDS = {
    "adaptive_open": ShowingKind.SERVED_OPEN, "adaptive_unanswered": ShowingKind.UNANSWERED,
    "mock_exam": ShowingKind.MOCK_SITTING, "mock_exam_archived": ShowingKind.MOCK_SITTING,
    "mock_exam_set_aside": ShowingKind.MOCK_SITTING, "sequential_open": ShowingKind.SERVED_OPEN,
    **{f"sequential_{r}": ShowingKind.UNANSWERED for r in evidence.SEQUENTIAL_REASONS},
    **{f"{m}_open": ShowingKind.SERVED_OPEN for m in evidence.SESSION_MODES},
    **{f"{m}_{why}": ShowingKind.UNANSWERED for m in evidence.SESSION_MODES
       for why in ("review", "abandoned", "replaced")},
}
REVEAL_SHOWING_KINDS = {"immediate": ShowingKind.REVEAL_IMMEDIATE, "results": ShowingKind.REVEAL_RESULTS,
                        "mock_review": ShowingKind.MOCK_REVIEW}


@dataclass(frozen=True)
class MockOptions:
    """The readiness.mock_evidence parameters the M-rules use (defaults = mock_evidence's defaults)."""
    validated_ids: Optional[frozenset] = None
    reviewed_pbq_ids: Optional[frozenset] = None  # None: readiness._reviewed_pbq_ids()
    min_items: Optional[int] = None  # None: THRESHOLDS["min_mock_items"]
    duration_minutes: Optional[float] = None
    domain_of: tuple = ()  # ((item id, domain), ...)


# ------------------------------------------------------------------------------------------------ the ledger

@dataclass(frozen=True)
class EvidenceLedger:
    """The immutable result of ingest. `answers` / `pbq_responses` in canonical order (time, then canonical payload
    hash); `rejections` sorted by (record type, payload hash, rule id). Order of the input never matters."""
    answers: tuple
    pbq_responses: tuple
    rejections: tuple
    policy: Policy = INTERIM_POLICY
    mock_sittings: tuple = ()  # S3: MockSitting events, canonical order (submitted_at, payload hash)
    showings: tuple = ()  # S3: Showing events, canonical order (item, time, link, payload hash)
    withheld: tuple = ()  # S3: rule ids that make production fail closed for the whole context (MalformedExposure)
    # ADVS3-06: False when the owner index holds no answer record (production's Exposures.records is empty); then an
    # owner link is excluded by its tag alone, as evidence._excluded_own does
    owner_records: bool = True

    # typed queries (consumers will ask these instead of reading rows; none does yet)
    def answers_for(self, item_id: str) -> tuple:
        return tuple(a for a in self.answers if a.item_id == item_id)

    def pbq_for(self, item_id: str) -> tuple:
        return tuple(p for p in self.pbq_responses if p.item_id == item_id)

    def answer(self, key: str) -> Optional[Answer]:
        return next((a for a in self.answers if a.key == key), None)

    def native_pbq(self) -> tuple:
        return tuple(p for p in self.pbq_responses if isinstance(p, PBQResponse))

    def legacy_pbq(self) -> tuple:
        return tuple(p for p in self.pbq_responses if isinstance(p, LegacyPBQResult))

    def rejected(self, record_type=None, rule_id=None) -> tuple:
        rt = RecordType(record_type) if record_type is not None else None
        return tuple(r for r in self.rejections if (rt is None or r.record_type == rt)
                     and (rule_id is None or r.rule_id == rule_id))

    def rule_counts(self) -> dict:
        out = defaultdict(int)
        for r in self.rejections:
            out[r.rule_id] += 1
        return dict(out)

    def accepted_shas(self, record_type) -> frozenset:
        rows = self.answers if RecordType(record_type) == RecordType.MCQ else self.pbq_responses
        return frozenset(e.source.sha256 for e in rows)

    def row_count(self) -> int:
        """Rows accounted for: every input row is exactly one rejection or one copy of an event (totality)."""
        return len(self.rejections) + sum(e.copies for e in self.answers) + sum(e.copies for e in self.pbq_responses)

    # ---- S3 queries
    def accounted(self, file) -> int:
        """Rows of `file` accounted for (S3 totality): a mock record is one sitting or one rejection; a ledger /
        session row is one rejection or yields at least one showing (counted once)."""
        rej = sum(1 for r in self.rejections if r.source.file == file)
        if file == MOCK_FILE:
            return rej + len(self.mock_sittings)
        return rej + len({s.source.index for s in self.showings if s.source.file == file})

    @property
    def tainted(self) -> frozenset:
        """Items with a showing at an unknown time (never fresh, never first-attempt evidence)."""
        return frozenset(s.item_id for s in self.showings if s.at is None)

    def showings_of(self, item_id) -> tuple:
        return tuple(s for s in self.showings if s.item_id == item_id)

    def previous_showing(self, item_id, before, *, own=frozenset(), now=None):
        """The latest showing of `item_id` strictly before `before` that is not one of `own` (own_links of an answer,
        or {("sitting", start)} for a mock sitting), or None. An owner link (attempt / open / reveal) counts as own
        ONLY when ingest resolved the showing's owner (O-rule, evidence._excluded_own); a sitting link is own by
        itself. `now`: ignore showings after it (production drops them when its context is built with `now`)."""
        best = None
        for s in self.showings:
            if s.item_id != item_id or s.at is None or s.at >= before or (now is not None and s.at > now):
                continue
            if s.link in own and (s.link[0] not in evidence.OWNER_TAGS or s.owner is not None
                                  or not self.owner_records):
                continue
            if best is None or s.at > best:
                best = s.at
        return best


def own_links(event) -> frozenset:
    """The links that are an answer event's OWN showings: the shadow form of evidence.own_tags (same rules, read from
    the typed event instead of the row)."""
    out = set()
    if isinstance(event, Answer) or isinstance(event, (PBQResponse, LegacyPBQResult)):
        if event.key_provenance == KeyProvenance.LEGACY_INFERRED:
            out.add(("attempt", event.key))
        else:
            out |= {("attempt", event.key), ("open", event.key), ("reveal", event.key)}
        sitting = event.sitting
        if sitting is None and event.mode in {"mock", "mock_exam"} and event.shown_at is not None:
            out.add(("sitting", event.shown_at))
        elif isinstance(sitting, str) and sitting:
            out.add(("sitting", utc_time(sitting) or sitting))
    return frozenset(out)


# ------------------------------------------------------------------------------------------------ helpers

def _canon_sha(row):
    try:
        canon = evidence._canon(row)
    except Exception:  # noqa: BLE001 - totality: a value even repr cannot render
        canon = f"<unrenderable {type(row).__name__}>"
    return canon, canonical_sha256(canon)


def _item_map(items, key):
    if isinstance(items, dict):
        return items
    out = {}
    for it in items or ():
        ident = evidence._field(it, key)
        out[ident] = it
    return out


def _attribute(item, row, kind, revisions, compatibility, expected):
    """The schema row that refused `row` (diagnostics: the DECISION is evidence.conforming's). Walks the same table
    with the same skip rule; returns UNATTRIBUTED if no single row reproduces `expected`."""
    ctx = {"revisions": revisions, "compatibility": compatibility, "kind": kind}
    table = evidence.PBQ_SCHEMA if kind == "pbq" else evidence.MCQ_SCHEMA
    try:
        for name, rule in table:
            if item is None and name not in evidence.ITEM_FREE_ROWS:
                continue
            blocker = rule(item, row, ctx)
            if blocker:
                return f"{kind}_schema.{name}" if blocker == expected else UNATTRIBUTED
    except Exception:  # noqa: BLE001
        return UNATTRIBUTED
    return UNATTRIBUTED


def _judge(item, row, kind, revisions, compatibility, now):
    """(reason, rule id) for one decodable row, or (None, None): evidence.conforming, then evidence.time_problem, in
    accept_rows' order; an exception in any rule is "decode.unreadable" (never a crash)."""
    try:
        reason = evidence.conforming(item, row, kind, revisions, compatibility)
        if reason:
            return reason, _attribute(item, row, kind, revisions, compatibility, reason)
        reason = evidence.time_problem(row, now)
        if reason:
            return reason, f"time.{reason}"
    except Exception:  # noqa: BLE001 - Q8 totality
        return "malformed_field", "decode.unreadable"
    return None, None


def _confidence(v):
    return Confidence(v) if v in ("sure", "unsure", "guess") else Confidence.UNKNOWN


def _str(v):
    return v if isinstance(v, str) else None


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _version(item, row, kind, revisions):
    if kind == "pbq":
        ident = evidence._field(item, "pbq_id") if isinstance(item, dict) else None
        current = evidence.pbq_fingerprints(item) if isinstance(item, dict) else set()
    else:
        ident = evidence._field(item, "question_id") if item is not None else None
        current = ({evidence.content_fingerprint(item)} - {None}) if item is not None else set()
    recorded = row.get("content_fingerprint") if isinstance(row.get("content_fingerprint"), str) else None
    if not current:
        return VersionRef(recorded, Placement.RECORDED if recorded else Placement.NO_CONTENT, VersionClass.NONE)
    fp, cls = evidence.record_version(revisions, ident, row, current)
    vclass = VersionClass(cls) if cls is not None else VersionClass.NONE
    if recorded:
        placement = Placement.RECORDED
    elif fp is not None or cls is not None:
        placement = Placement.LEGACY_TIMELINE
    else:
        placement = Placement.LEGACY_UNPLACED  # legacy rule L-a (interim): judged as the current version
    return VersionRef(fp, placement, vclass)


def _answered_at(row):
    """(answered_at, note): the stored answered_at when it is an aware time inside [shown_at, timestamp] (the window
    evidence.answer_cutoff honours), else (None, why). S2 backlog, shadow only: production accepts such rows and
    silently falls back to the timestamp; the shadow makes the same decision and records the note."""
    raw = row.get("answered_at")
    if raw is None:
        return None, None
    t, stamp = utc_time(raw), utc_time(row.get("timestamp"))
    if t is None:
        return None, "unparseable"
    shown = utc_time(row.get("shown_at"))
    if stamp is None or t > stamp or (shown is not None and t < shown):
        return None, "outside_window"
    return t, None


def _key(row, kind):
    key = evidence.row_key(row, kind)
    prov = KeyProvenance.RECORDED if isinstance(row.get("attempt_id"), str) and row["attempt_id"] \
        else KeyProvenance.LEGACY_INFERRED
    return key, prov


def _answer_event(item, row, ref, copies, revisions):
    key, prov = _key(row, "mcq")
    version = _version(item, row, "mcq", revisions)
    derived = None
    if item is not None and version.version_class in (VersionClass.CURRENT, VersionClass.GRADABLE,
                                                      VersionClass.NONE):
        derived = evidence.derived_correctness(item, row, revisions)[0]
    ans = row.get("answer")
    return Answer(
        key=key, key_provenance=prov, item_id=row["question_id"], version=version,
        answer=ans if isinstance(ans, int) and not isinstance(ans, bool) else None,
        stored_correct=row.get("correct") if isinstance(row.get("correct"), bool) else None,
        derived_correct=derived, confidence=_confidence(row.get("confidence")),
        timestamp=utc_time(row.get("timestamp")), shown_at=utc_time(row.get("shown_at")),
        answered_at=_answered_at(row)[0], session_id=_str(row.get("session_id")),
        mode=_str(row.get("mode")), source_label=_str(row.get("source")), interface=_str(row.get("interface")),
        provisional=row.get("provisional") is True, concept_id=_str(row.get("concept_id")), source=ref,
        copies=copies, answered_at_note=_answered_at(row)[1], sitting=_str(row.get("sitting")))


def _pbq_event(item, row, ref, copies, revisions, policy):
    key, prov = _key(row, "pbq")
    common = dict(
        key=key, key_provenance=prov, item_id=row["pbq_id"], version=_version(item, row, "pbq", revisions),
        score=_num(row.get("score")), max=_num(row.get("max")), fraction=_num(row.get("fraction")),
        partial_credit=row.get("partial_credit", True) is not False, confidence=_confidence(row.get("confidence")),
        timestamp=utc_time(row.get("timestamp")), shown_at=utc_time(row.get("shown_at")),
        answered_at=_answered_at(row)[0], mode=_str(row.get("mode")), sitting=_str(row.get("sitting")),
        interface=_str(row.get("interface")), provisional=row.get("provisional") is True, source=ref, copies=copies,
        answered_at_note=_answered_at(row)[1], session_id=_str(row.get("session_id")))
    if evidence.pbq_provenance(row) == "recorded":
        return PBQResponse(responses=freeze(row["responses"]), **common)
    return LegacyPBQResult(role=policy.legacy_pbq_role, **common)


# ------------------------------------------------------------------------------------------------ ingest

def _check_file(rows, name):
    if rows is None:
        return ()
    if isinstance(rows, (list, tuple)):
        return rows
    raise hist.HistoryFormatError(f"{name} must contain a JSON list; it was left untouched.")


def ingest(study=(), pbq=(), mock=(), ledger=(), session_showings=(), *, questions, pbqs, revisions,
           compatibility=None, now, policy: Policy = INTERIM_POLICY, mock_options: Optional[MockOptions] = None,
           mock_now=None) -> EvidenceLedger:
    """THE shadow ingest (see the module docstring). `questions` / `pbqs`: the bank and the PBQ catalog (dicts keyed
    by id, or lists); `revisions`: evidence.load_content_revisions() (None loads it, as accept_rows does); `now`: an
    aware datetime or None (no future check on shown_at, as accept_rows).
    S3: `mock` (mock_exam_history rows), `ledger` (exposure_ledger rows), `session_showings`
    (test_sessions.open_showing_exposures rows) become MockSitting / Showing events or rejections; `mock_options` are
    readiness.mock_evidence's parameters; `mock_now` is the time the M-rules judge submission / staleness at
    (default `now`)."""
    policy = (policy or INTERIM_POLICY).check_interim()
    study, pbq = _check_file(study, STUDY_FILE), _check_file(pbq, PBQ_FILE)
    mock, ledger = _check_file(mock, MOCK_FILE), _check_file(ledger, LEDGER_FILE)
    session_showings = _check_file(session_showings, SESSION_FILE)
    accepted_raw, rejected_raw = [], []  # S3: (kind, row, event) / (kind, row, ref) for showings and links
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    qmap, pmap = _item_map(questions, "question_id"), _item_map(pbqs, "pbq_id")
    answers, pbq_events, rejections = [], [], []
    for kind, rows, field, items, fname in (("mcq", study, "question_id", qmap, STUDY_FILE),
                                            ("pbq", pbq, "pbq_id", pmap, PBQ_FILE)):
        rtype = RecordType(kind)
        cands = []  # [row, canon, ref, reason, rule, item]
        for n, r in enumerate(rows):
            canon, sha = _canon_sha(r)
            ref = RowRef(fname, sha, n)
            if not isinstance(r, dict):
                rejections.append(Rejection(ref, rtype, "decode.not_object", "malformed_field", r))
                continue
            ident = r.get(field)
            if not (isinstance(ident, str) and ident):
                cands.append([r, canon, ref, "malformed_field", "decode.item_id", None])
                continue
            try:
                item = items.get(ident)
            except Exception:  # noqa: BLE001
                item = None
            reason, rule = _judge(item, r, kind, revisions, compatibility, now)
            cands.append([r, canon, ref, reason, rule, item])
        # identity: group FIRST (every candidate, refused or not), decide second; union-find is order independent
        parent = list(range(len(cands)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        first = {}
        for n, c in enumerate(cands):
            try:
                keys = evidence._identity_keys(c[0], kind)
            except Exception:  # noqa: BLE001
                keys = []
            for k in keys:
                if k in first:
                    a, b = find(n), find(first[k])
                    if a != b:
                        parent[max(a, b)] = min(a, b)
                else:
                    first[k] = n
        payloads = defaultdict(set)
        for n, c in enumerate(cands):
            payloads[find(n)].add(c[1])
        accepted = {}  # canon -> [row, ref, item, copies]
        for n, (r, canon, ref, reason, rule, item) in enumerate(cands):
            if reason is None and len(payloads[find(n)]) > 1:
                reason, rule = "inconsistent_record", "identity.conflict"
            if reason:
                ident = r.get(field)
                rejections.append(Rejection(ref, rtype, rule, reason, r,
                                            ident if isinstance(ident, str) and ident else None,
                                            utc_time(r.get("timestamp"))))
                rejected_raw.append((kind, r, ref))
                continue
            slot = accepted.get(canon)
            if slot is None:
                accepted[canon] = [r, ref, item, 1]
            else:
                slot[3] += 1
                if ref.index < slot[1].index:  # the reference shown is the earliest copy (diagnostic only)
                    slot[1] = ref
        for canon, (r, ref, item, copies) in accepted.items():
            try:
                ev = _answer_event(item, r, ref, copies, revisions) if kind == "mcq" else \
                    _pbq_event(item, r, ref, copies, revisions, policy)
            except Exception:  # noqa: BLE001 - totality: an accepted row the event builder cannot read
                ident = r.get(field)
                for _ in range(copies):  # ADV4-02: every input row stays accounted for
                    rejections.append(Rejection(ref, rtype, "decode.unreadable", "malformed_field", r, ident,
                                                utc_time(r.get("timestamp"))))
                continue
            (answers if kind == "mcq" else pbq_events).append(ev)
            accepted_raw.append((kind, r, ev))

    showings, withheld, sittings, owner_records = _s3(
        accepted_raw, rejected_raw, mock, ledger, session_showings, rejections, qmap, pmap, revisions,
        now if mock_now is None else mock_now, mock_options or MockOptions(), study, pbq, owner_now=now)

    def order(e):
        return (e.timestamp or evidence._EARLIEST, e.source.sha256)
    return EvidenceLedger(
        answers=tuple(sorted(answers, key=order)),
        pbq_responses=tuple(sorted(pbq_events, key=order)),
        rejections=tuple(sorted(rejections, key=lambda x: (x.record_type.value, x.source.sha256, x.rule_id))),
        policy=policy, mock_sittings=sittings, showings=showings, withheld=withheld, owner_records=owner_records)


# ================================================================================================ S3 (shadow only)
# Mock records, ledger rows and open-session showings (design §2.2/§2.3 O-, K-, M-rules; contract §1.3–§1.5, §2.3,
# §2.4). Every decision reuses the production function that makes it today (evidence._ids_named, _row_tag,
# reveal_kind, _answer_reveal, _legacy_reveal_ref, _row_session, Exposures.add_record / add_meta, owner_of,
# answer_cutoff, mock_exam.pbq_points, readiness._num / _pct_of / THRESHOLDS, the context's status verdict and
# unit-mate check). What is new is the typing: one sitting or one rejection per mock record, one rejection or >= 1
# showing per ledger / session row, an owner resolved once per showing, and typed mock items.

_DEFAULT_TAG = {"mcq": ("study",), "pbq": ("pbq",)}


def _reject(rejections, file, rtype, n, row, rule, item_id=None, timestamp=None):
    _, sha = _canon_sha(row)
    rejections.append(Rejection(RowRef(file, sha, n), rtype, rule, S3_RECORD_RULES[rule][0], row, item_id,
                                timestamp))
    return S3_RECORD_RULES[rule][1] == "withhold"


def _frozen(v):
    try:
        return freeze(v)
    except Exception:  # noqa: BLE001 - totality
        return repr(v)


def _s3(accepted_raw, rejected_raw, mock, ledger, session_rows, rejections, qmap, pmap, revisions, now, opts,
        study, pbq, owner_now=None):
    from datetime import datetime
    pending = []  # (item, at, kind, link, ref, context, sitting, session, fp)
    withheld = set()
    idx = evidence.Exposures()  # the owner index, built by the production methods (one derivation)

    # 1. accepted answer rows: their own showing; their attempt identity (owner_of reads it)
    for kind, r, ev in accepted_raw:
        rk = evidence.row_key(r, kind)
        tag = ("attempt", rk) if rk and not r.get("owner_attempt_id") else evidence._row_tag(r, _DEFAULT_TAG[kind])
        pending.append((ev.item_id, ev.timestamp, ShowingKind.ANSWERED, tag, ev.source, None,
                        _str(r.get("sitting")), _str(r.get("session_id")), _str(r.get("content_fingerprint"))))
        # ADVS3-02: the owner index holds only answers at or before `now`, exactly as evidence.collect_exposures(now)
        # builds Exposures.records: a future-dated answer never changes who owns a past showing
        if rk and (owner_now is None or ev.timestamp <= owner_now):
            idx.add_record(rk, ev.item_id, ev.timestamp, r, kind)
    # 2. rejected study / PBQ rows: bare showings (no owner); a non-string item id taints
    for kind, r, ref in rejected_raw:
        key = "pbq_id" if kind == "pbq" else "question_id"
        ids = evidence._ids_named(r.get(key))
        t = utc_time(r.get("timestamp")) if isinstance(r.get(key), str) else None
        for ident in ids:
            pending.append((ident, t, ShowingKind.REJECTED_RECORD, ("rejected",), ref, None, None, None, None))

    # 3. mock records
    sitting_cands = []  # (n, row, ref, items)
    for n, r in enumerate(mock):
        canon, sha = _canon_sha(r)
        ref = RowRef(MOCK_FILE, sha, n)
        if not isinstance(r, dict):
            _reject(rejections, MOCK_FILE, RecordType.MOCK, n, r, "mock.not_object")
            continue
        rule = None
        if "items" in r:
            if not isinstance(r["items"], list):
                rule = "mock.items_not_list"
            else:
                start = utc_time(r.get("started_at")) or utc_time(r.get("submitted_at"))
                tag = ("sitting", start) if start is not None else ("sitting", r.get("started_at"))
                if not isinstance(tag[1], (str, datetime)):
                    tag = ("sitting", None)
                for it in r["items"]:
                    ids = evidence._ids_named(it.get("id")) if isinstance(it, dict) else []
                    if not ids:
                        rule = rule or "mock.item_no_id"
                        continue
                    for ident in ids:
                        pending.append((ident, start if isinstance(it.get("id"), str) else None,
                                        ShowingKind.MOCK_SITTING, tag, ref, None, _str(r.get("started_at")), None,
                                        _str(it.get("content_fingerprint"))))
        rule = rule or _mock_record_rule(r, now)
        if rule:
            if _reject(rejections, MOCK_FILE, RecordType.MOCK, n, r, rule, timestamp=utc_time(r.get("submitted_at"))):
                withheld.add(rule)
            continue
        sitting_cands.append((n, r, ref))

    # 4. ledger rows (K-rule: kind; meta facts for the O-rule)
    for n, r in enumerate(ledger):
        _ledger_row(n, r, pending, idx, rejections, withheld)
    # 5. open-session showings
    for n, r in enumerate(session_rows):
        _session_row(n, r, pending, rejections, withheld)

    # O-rule: the owner, resolved ONCE per showing
    showings = []
    for ident, t, kind, tag, ref, context, sitting, session, fp in pending:
        owner = None
        if t is not None and isinstance(tag, tuple) and tag and tag[0] in evidence.OWNER_TAGS:
            try:
                owner = evidence.owner_of(idx, ident, tag, t)
            except Exception:  # noqa: BLE001 - totality
                owner = None
        showings.append(Showing(ident, t, kind, _frozen(tag), owner, ref, context, sitting, session, fp))
    showings.sort(key=lambda s: (s.item_id, s.at or evidence._EARLIEST, repr(s.link), s.source.sha256, s.kind.value,
                                 repr((s.context, s.sitting, s.session, s.fingerprint, s.owner))))
    showings = tuple(showings)

    # mock sittings (typed items, native links) and their qualification (M-rules)
    natives = [ev for kind, _, ev in accepted_raw if kind == "pbq" and ev.mode == "mock_exam"]
    sittings = []
    for n, r, ref in sitting_cands:
        decoded = _decode_sitting(r, ref, natives, pmap)
        if isinstance(decoded, str):
            _reject(rejections, MOCK_FILE, RecordType.MOCK, n, r, decoded, timestamp=utc_time(r.get("submitted_at")))
            continue
        sittings.append(decoded)
    if sittings and not withheld:
        sittings = _qualify_all(sittings, showings, study, pbq, mock, ledger, session_rows, qmap, pmap, revisions,
                                now, opts, withheld)
    # ADVS3-03: ties on submitted_at are broken by the canonical payload hash, the SAME rule readiness.mock_evidence
    # uses (evidence.canonical_row_sha), so the order never depends on the file order (I3)
    sittings.sort(key=lambda m: (m.submitted_at, m.source.sha256))
    return showings, tuple(sorted(withheld)), tuple(sittings), bool(idx.records)


def _mock_record_rule(r, now):
    """The readiness.mock_evidence summary filter, as rules (a record failing it is not a sitting)."""
    from security_plus_engine import readiness as rd
    if r.get("record_type") != "mock_exam":
        return "mock.record_type"
    overall, unseen = r.get("overall"), r.get("unseen")
    if not (isinstance(overall, dict) and isinstance(unseen, dict) and rd._num(overall.get("percent"), 0, 100)
            and (unseen.get("percent") is None or rd._num(unseen.get("percent"), 0, 100))):
        return "mock.summary"
    submitted = utc_time(r.get("submitted_at"))
    if submitted is None:
        return "mock.submitted_at"
    if now is not None and submitted > now:
        return "mock.future"
    return None


def _ledger_row(n, r, pending, idx, rejections, withheld):
    canon, sha = _canon_sha(r)
    ref = RowRef(LEDGER_FILE, sha, n)
    if not isinstance(r, dict) or r.get("record_type") != "exposure":
        withheld.add("ledger.not_exposure")
        _reject(rejections, LEDGER_FILE, RecordType.LEDGER, n, r, "ledger.not_exposure")
        return
    ids = evidence._ids_named(r.get("item_id"))
    if not ids:
        withheld.add("ledger.no_item")
        _reject(rejections, LEDGER_FILE, RecordType.LEDGER, n, r, "ledger.no_item")
        return
    item_str = isinstance(r.get("item_id"), str)
    t = utc_time(r.get("timestamp")) if item_str else None  # ledger.no_time: a showing at an unknown time (taint)
    tag = evidence._row_tag(r, ("ledger",))
    rk = evidence.reveal_kind(r)  # K-rule
    session = None
    if evidence._answer_reveal(rk) and item_str:
        aid = r.get("attempt_id") if isinstance(r.get("attempt_id"), str) and r["attempt_id"] else None
        named = aid or evidence._legacy_reveal_ref(r)
        tag = ("reveal", named) if isinstance(named, str) and named else tag
        session = r.get("session_id") if isinstance(r.get("session_id"), str) else None
    elif isinstance(r.get("owner_attempt_id"), str) and r["owner_attempt_id"] and item_str:
        session = evidence._row_session(r)
    context = r.get("context") if isinstance(r.get("context"), str) else None
    fp = r.get("content_fingerprint") if isinstance(r.get("content_fingerprint"), str) else None
    sitting = r.get("sitting") if isinstance(r.get("sitting"), str) else None
    if t is not None and item_str:
        idx.add_meta((r["item_id"], t, tag), {"kind": rk, "context": context or "", "sitting": sitting,
                                               "session": session, "fp": fp})
    if rk in REVEAL_SHOWING_KINDS:
        kind = REVEAL_SHOWING_KINDS[rk]
    elif rk == "showing":
        kind = SHOWING_CONTEXT_KINDS.get(context, ShowingKind.LEGACY_UNKNOWN)
    else:
        kind = ShowingKind.LEGACY_UNKNOWN
    for ident in ids:
        pending.append((ident, t, kind, tag, ref, context, sitting, session, fp))


def _session_row(n, r, pending, rejections, withheld):
    canon, sha = _canon_sha(r)
    ref = RowRef(SESSION_FILE, sha, n)
    if not isinstance(r, dict):
        withheld.add("session.not_object")
        _reject(rejections, SESSION_FILE, RecordType.SESSION, n, r, "session.not_object")
        return
    ids = evidence._ids_named(r.get("item_id"))
    if not ids:
        withheld.add("session.no_item")
        _reject(rejections, SESSION_FILE, RecordType.SESSION, n, r, "session.no_item")
        return
    when = r.get("shown_at") if "shown_at" in r else r.get("timestamp")
    t = utc_time(when) if isinstance(r.get("item_id"), str) else None  # session.no_time
    owner = r.get("owner_attempt_id") or r.get("attempt_id")
    sitting = r.get("sitting") if isinstance(r.get("sitting"), str) else None
    tag = ("open", owner) if isinstance(owner, str) and owner else ("open", sitting)
    context = r.get("context") if isinstance(r.get("context"), str) else None
    for ident in ids:
        pending.append((ident, t, ShowingKind.SERVED_OPEN, tag, ref, context, sitting, None, None))


def _str_or_none(v):
    return v if isinstance(v, str) else None


def _decode_sitting(r, ref, natives, pmap):
    """A MockSitting with typed items, or the rule id that rejects the record (CYC14-03: a non-string item id)."""
    raw_items = r.get("items") if isinstance(r.get("items"), list) else []
    if any(not isinstance(it.get("id"), str) for it in raw_items):
        return "mock.item_id"
    if any(it.get("kind") not in ("mcq", "pbq") for it in raw_items):
        return "mock.item_kind"
    started_raw = r.get("started_at") if isinstance(r.get("started_at"), str) else None
    started, submitted = utc_time(r.get("started_at")), utc_time(r["submitted_at"])
    native_start = utc_time(started_raw)
    sit_prov = bool(r.get("provisional"))
    items = []
    for it in raw_items:
        common = dict(index=_frozen(it.get("index")), item_id=it["id"], fingerprint=_frozen(it.get("content_fingerprint")),
                      answered_flag=_frozen(it.get("answered")), points=_frozen(it.get("points")),
                      max=_frozen(it.get("max")), confidence=_frozen(it.get("confidence")),
                      answered_at=utc_time(it.get("answered_at")), answered_at_given=it.get("answered_at") is not None,
                      domain=_str_or_none(it.get("domain")), provisional=bool(it.get("provisional")))
        if it["kind"] == "mcq":
            from security_plus_engine import readiness as rd
            unanswered = (it.get("answered") is False and it.get("chosen") is None
                          and it.get("correct") in (False, None) and rd._num(it.get("points"), 0, 0))
            items.append(MockMCQ(answered=not unanswered, chosen=_frozen(it.get("chosen")),
                                 chosen_given="chosen" in it, correct=_frozen(it.get("correct")),
                                 correct_given="correct" in it, **common))
        else:
            items.append(_mock_pbq(it, common, started_raw, native_start, natives, pmap))
    return MockSitting(started_at=started, submitted_at=submitted, started_raw=started_raw,
                       stamp=_frozen(r.get("started_at") or r.get("submitted_at")), seed=_frozen(r.get("seed")),
                       minutes_used=_frozen(r.get("minutes_used")), stored_percent=r["overall"]["percent"],
                       provisional=sit_prov, items=tuple(items), source=ref)


def _pbq_weight():
    from security_plus_engine import mock_exam
    try:
        return mock_exam.load_profile()["practice_policy"]["pbq_point_weight"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _mock_pbq(it, common, started_raw, start, natives, pmap):
    """CYC14-05 by construction: the native link (the ACCEPTED native PBQ rows of this sitting: mode mock_exam, same
    PBQ, shown at the sitting start or with the writer's attempt id) and whether the stored points derive from it by
    THE scorer's derivation (mock_exam.pbq_points)."""
    from security_plus_engine import mock_exam
    ident = it["id"]
    found = [e for e in natives if e.item_id == ident and start is not None
             and (e.shown_at == start or (e.key_provenance == KeyProvenance.RECORDED
                                         and e.key == f"mock-{started_raw}-{ident}"))]
    points, maximum = it.get("points"), it.get("max")
    num = evidence._num
    answered = it.get("answered") is True
    if not found:
        link = MockPBQLink.UNVERIFIABLE if answered or (num(points) and points > 0) else MockPBQLink.NOT_ANSWERED
    elif len(found) > 1:
        link = MockPBQLink.CONTRADICTORY
    else:
        n, item = found[0], (pmap or {}).get(ident)
        total = sum(t.get("points", 0) for t in item.get("tasks") or () if isinstance(t, dict)
                    and num(t.get("points"))) if isinstance(item, dict) else None
        weight = _pbq_weight()
        ok = num(points) and num(maximum) and maximum > 0 and num(n.fraction) \
            and (weight is None or abs(maximum - weight) <= 1e-9) \
            and abs(points - mock_exam.pbq_points(maximum, n.fraction)) <= 1e-9 \
            and (not total or (num(n.max) and abs(n.max - total) <= 1e-3))
        link = MockPBQLink.VERIFIED if ok else MockPBQLink.CONTRADICTORY
    return MockPBQ(answered=answered, native=found[0].key if len(found) == 1 else None, natives=len(found),
                   link=link, correct=_frozen(it.get("correct")), chosen=_frozen(it.get("chosen")), **common)


PBQ_LINK_PROBLEM = {MockPBQLink.UNVERIFIABLE: "pbq_unverifiable", MockPBQLink.CONTRADICTORY: "inconsistent_record"}


def _qualify_all(sittings, showings, study, pbq, mock, ledger, session_rows, qmap, pmap, revisions, now, opts,
                 withheld):
    """M-rules for every sitting. The item status verdict and the unit-mate reveal check reuse the production
    context (evidence.consumer_context, as readiness.mock_evidence builds it); previous showings, taint and the
    PBQ native link come from the typed events."""
    from dataclasses import replace
    try:
        ctx = evidence.consumer_context(list(qmap.values()), study, [x for x in pbq if isinstance(x, dict)], mock,
                                        ledger, session_rows, now=None, revisions=revisions,
                                        pbqs=list(pmap.values()))
    except hist.HistoryFormatError:
        withheld.add("context.unbuildable")
        return sittings
    tainted = frozenset(s.item_id for s in showings if s.at is None)
    view = _ShowingView(showings)
    return [replace(m, qualification=_qualify(m, view, tainted, ctx, qmap, pmap, revisions, now, opts))
            for m in sittings]


class _ShowingView:
    """previous_showing over a showing tuple (the same query as EvidenceLedger.previous_showing, before the ledger
    exists)."""
    def __init__(self, showings):
        self.by_item = defaultdict(list)
        for s in showings:
            if s.at is not None:
                self.by_item[s.item_id].append(s)

    def previous(self, item_id, before, own):
        best = None
        for s in self.by_item.get(item_id, ()):
            if s.at >= before or (s.link in own and (s.link[0] not in evidence.OWNER_TAGS or s.owner is not None)):
                continue
            best = s.at if best is None or s.at > best else best
        return best


def _qualify(m, view, tainted, ctx, qmap, pmap, revisions, now, opts):
    from datetime import timedelta
    from security_plus_engine import readiness as rd
    t_ = rd.THRESHOLDS
    num = rd._num
    min_items = t_["min_mock_items"] if opts.min_items is None else opts.min_items
    pbq_ok = rd._reviewed_pbq_ids() if opts.reviewed_pbq_ids is None else set(opts.reviewed_pbq_ids)
    domain_of = dict(opts.domain_of)
    reasons, rules = [], []

    def fail(reason, rule):
        reasons.append(reason)
        rules.append(rule)
    items = m.items
    provenance = opts.validated_ids is None or all(
        (isinstance(it, MockMCQ) and it.item_id in opts.validated_ids)
        or (isinstance(it, MockPBQ) and it.item_id in pbq_ok) for it in items)
    ids = [it.item_id for it in items]
    if len(set(ids)) != len(ids):
        provenance = False  # a form never repeats an item
    if len(items) < min_items or not items:
        fail("short", "mock.q.short")
    if not provenance:
        fail("provenance", "mock.q.provenance")
    # item status (the shared verdict, use "status") and the PBQ native link
    blockers = defaultdict(int)
    link_rule = False
    for it in items:
        kind = "pbq" if isinstance(it, MockPBQ) else "mcq"
        target = (pmap if kind == "pbq" else qmap).get(it.item_id)
        pseudo = {"timestamp": m.stamp, "content_fingerprint": it.fingerprint,
                  "provisional": bool(it.provisional or m.provisional)}
        if kind == "mcq" and it.answered:  # CYC14-01: an unanswered MockMCQ makes no answer claim
            if it.correct_given:
                pseudo["correct"] = it.correct
            elif num(it.points, 0, float("inf")):
                pseudo["correct"] = it.points > 0
            if it.chosen_given:
                pseudo["answer"] = it.chosen
        v = ctx.judge(target, pseudo, kind=kind, use="status", revisions=revisions)
        if v.blocker:
            blockers[v.blocker] += 1
        elif kind == "pbq":
            # ADVS3-01: the native link is decided per (sitting started_at, PBQ id) over EVERY mock record
            # (evidence.mock_pbq_problems, read from the context as readiness.mock_evidence does), so records that
            # share a start share the decision. it.link (this record alone) stays as the typed diagnostic.
            problem = ctx.mock_problems.get((m.started_raw, it.item_id))
            if problem:
                blockers[problem] += 1
                link_rule = True
    for b in sorted(blockers):
        fail(f"item_{b}", "mock.q.pbq_link" if link_rule and b in PBQ_LINK_PROBLEM.values() else "mock.q.item_status")
    ineligible = tuple(sorted(blockers.items()))
    scored = bool(items) and all(num(it.points, 0, float("inf")) and num(it.max, 1e-9, float("inf"))
                                 and it.points <= it.max for it in items)
    if not scored:
        fail("unscored_items", "mock.q.unscored")
        return Qualification(False, tuple(reasons), tuple(rules), ineligible)
    got, maximum = rd._finite_total(it.points for it in items), rd._finite_total(it.max for it in items)
    if got is None or maximum is None:  # ADVS3-04: an overflowing total is not a score
        fail("unscored_items", "mock.q.unscored")
        return Qualification(False, tuple(reasons), tuple(rules), ineligible)
    percent = rd._pct_of(got, maximum)
    mcqs = [it for it in items if isinstance(it, MockMCQ)]
    if abs(percent - m.stored_percent) > t_["mock_summary_tolerance"] or any(
            it.correct_given and (it.points > 0) != (it.correct is True) for it in mcqs):
        fail("summary_mismatch", "mock.q.summary_mismatch")
    if any(it.answered_flag is False and ((num(it.points, 0, float("inf")) and it.points > 0)
                                          or getattr(it, "correct", None) is True
                                          or getattr(it, "chosen", None) is not None) for it in items):
        fail("contradictory_answered", "mock.q.contradictory_answered")
    started, submitted = m.started_at, m.submitted_at
    if opts.duration_minutes is not None:
        limit = opts.duration_minutes + t_["mock_time_tolerance_minutes"]
        used = m.minutes_used
        if started is None or submitted < started or (submitted - started).total_seconds() / 60 > limit \
                or (used is not None and not num(used, 0, limit)):
            fail("over_time_or_untimed", "mock.q.duration")
    start = m.start
    own = frozenset({("sitting", start)})

    def bad_answer_time(it):
        t = it.answered_at if it.answered_at_given else start
        return t is None or not start <= t <= submitted
    if any(bad_answer_time(it) for it in items):
        fail("invalid_answer_time", "mock.q.answer_time")
    gap = timedelta(days=evidence._default_policy()["retention_gap_days"])
    window = timedelta(days=t_["mock_exposure_window_days"])

    def cutoff(it):
        return evidence.answer_cutoff(None, start, submitted, answered_at=it.answered_at)

    latest = {id(it): view.previous(it.item_id, cutoff(it), own) for it in mcqs}
    mate = {id(it): ctx.mate_revealed(it.item_id, start, cutoff(it), {("sitting", start)}, gap, now=now)
            for it in mcqs}
    fresh = [it for it in mcqs if latest[id(it)] is None and it.item_id not in tainted and not mate[id(it)]]
    recent = [it for it in mcqs if (latest[id(it)] is not None and latest[id(it)] >= start - window)
              or it.item_id in tainted or mate[id(it)]]
    recent_share = rd._pct_of(len(recent), len(mcqs)) or 0.0
    fresh_percent = rd._pct_of(sum(it.points for it in fresh), sum(it.max for it in fresh))
    if recent_share > t_["mock_max_recent_seen_share"] or len(fresh) < min(t_["mock_min_fresh_items"], len(mcqs)) \
            or not mcqs:
        fail("not_fresh", "mock.q.fresh")
    if now is not None and now - submitted > timedelta(days=t_["mock_window_days"]):
        fail("stale", "mock.q.stale")
    by_domain = defaultdict(lambda: [0.0, 0.0, 0])
    for it in items:
        d = it.domain if it.domain is not None else domain_of.get(it.item_id)
        row = by_domain[d or "unknown"]
        row[0] += it.points
        row[1] += it.max
        row[2] += 1
    correct = [it for it in mcqs if it.points > 0]
    guessed = sum(it.confidence == "guess" for it in correct)
    guess_heavy = bool(correct) and 100 * guessed / len(correct) > t_["mock_guess_flag_share"]
    answered = [it for it in mcqs if (True if it.answered_flag is None else it.answered_flag) is not False]
    guess_share = rd._pct_of(sum(it.confidence == "guess" for it in answered), len(answered)) or 0.0
    if guess_share > t_["mock_max_guess_share"]:
        fail("guess_majority", "mock.q.guess_majority")
    return Qualification(
        not reasons, tuple(reasons), tuple(rules), ineligible, percent, len(fresh), len(mcqs), recent_share,
        fresh_percent, guess_share, guess_heavy,
        tuple((d, v[0], v[1], v[2], rd._pct_of(v[0], v[1])) for d, v in sorted(by_domain.items())))
