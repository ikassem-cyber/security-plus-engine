"""Evidence refactor stage S2 (SHADOW ONLY, 2026-11-12): the typed, immutable evidence events.

Design: docs/completion/evidence-refactor/design.md §2.2; contract: docs/completion/evidence-refactor/contract.md.
Standard library only. Nothing in the engine reads these types yet: evidence_ingest.ingest builds them BESIDE the
existing dict path (evidence.accept_rows) so tests can compare the two. No consumer uses them in this stage.

Plain English: a history row is either turned into one frozen "event" (an Answer, a PBQResponse, a LegacyPBQResult)
or into a Rejection that says which rule refused it. Events cannot be changed after they are made.

Undecided product policies (B-27/B-28, C2, C9, Option B, the legacy rule L-a..L-e, the role of legacy PBQ rows) are
NOT decided here: they are named parameters in `Policy`, set to TODAY's behaviour (the interim values)."""
from __future__ import annotations

import enum
import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional, Union


class RecordType(str, enum.Enum):
    MCQ = "mcq"  # a study-history answer row (study_history.json)
    PBQ = "pbq"  # a PBQ-history row (pbq_history.json)
    MOCK = "mock"  # S3: a mock-exam record (mock_exam_history.json)
    LEDGER = "ledger"  # S3: an exposure-ledger row (exposure_ledger.json)
    SESSION = "session"  # S3: an open test-session showing (test_sessions.open_showing_exposures)


class Confidence(str, enum.Enum):
    SURE = "sure"
    UNSURE = "unsure"
    GUESS = "guess"
    UNKNOWN = "unknown"  # the field absent or null (CLI rows before confidence existed; evidence.CONFIDENCES has None)


class KeyProvenance(str, enum.Enum):
    RECORDED = "recorded"  # the row carries its own attempt_id
    LEGACY_INFERRED = "legacy_inferred"  # no attempt_id: evidence.row_key derives "row:<kind>:<item>:<time>"


class Placement(str, enum.Enum):
    """How the version an answer refers to was found (design §2.2 VersionRef)."""
    RECORDED = "recorded"  # the row carries content_fingerprint
    LEGACY_TIMELINE = "legacy_timeline"  # no fingerprint; placed by the revision ledger (evidence.record_version)
    LEGACY_UNPLACED = "legacy_unplaced"  # no fingerprint and no later revision row: today judged as current (L-a)
    NO_CONTENT = "no_content"  # the item is unknown or has no gradable content: no version can be computed


class VersionClass(str, enum.Enum):
    CURRENT = "current"
    GRADABLE = "gradable"
    SUPERSEDED = "superseded"
    UNKNOWN = "unknown"
    NONE = "none"  # evidence.record_version returned None (legacy row with no later revision / no current version)


@dataclass(frozen=True)
class Policy:
    """Owner-pending policies as named inputs. Every default is TODAY's behaviour (the interim value); the ingest in
    this stage accepts only the interim values (anything else raises ValueError: the owner has not decided)."""
    exemption_rule: str = "status_valid"  # B-27/B-28: evidence.EXEMPTION_RULE (rule A, interim)
    c9_same_item_delayed: str = "A_keep_cx2"  # C9: same-item delayed answer counts after retention_gap_days
    c2_accuracy_ratio: Optional[float] = None  # C2: "A (installed): no ratio"
    option_b_domains: tuple = ()  # Option B: "A (default): no extension"
    legacy_rule: str = "L-a"  # P-1: fingerprint-less records placed by the ledger, else treated as current
    legacy_pbq_role: str = "legacy_derived"  # P-10: PBQ rows without responses keep evidence.pbq_provenance's role

    INTERIM = {"exemption_rule": "status_valid", "c9_same_item_delayed": "A_keep_cx2", "c2_accuracy_ratio": None,
               "option_b_domains": (), "legacy_rule": "L-a", "legacy_pbq_role": "legacy_derived"}

    def check_interim(self):
        for name, value in self.INTERIM.items():
            if getattr(self, name) != value:
                raise ValueError(f"policy {name}={getattr(self, name)!r} is an owner decision that has not been "
                                 f"made; this stage supports only the interim value {value!r}")
        return self


INTERIM_POLICY = Policy()


def canonical_sha256(canon: str) -> str:
    return hashlib.sha256(canon.encode("utf-8", "surrogatepass")).hexdigest()


@dataclass(frozen=True)
class RowRef:
    """Where an event or rejection came from: the file, the sha256 of the canonical row (evidence._canon) and the
    row's position. The position is diagnostic only (compare=False): reordering a file never changes an event."""
    file: str
    sha256: str
    index: int = field(default=-1, compare=False)


@dataclass(frozen=True)
class VersionRef:
    fingerprint: Optional[str]
    placement: Placement
    version_class: VersionClass


@dataclass(frozen=True)
class Answer:
    """An ACCEPTED MCQ answer row. Stored facts are copied as stored (types already checked by the schema rows);
    `derived_correct` is evidence.derived_correctness (the answer against the key) when the answered version's key is
    the current key (CURRENT / GRADABLE / legacy treated as current), else None (OQ-1: never regraded)."""
    key: str
    key_provenance: KeyProvenance
    item_id: str
    version: VersionRef
    answer: Optional[int]
    stored_correct: Optional[bool]
    derived_correct: Optional[bool]
    confidence: Confidence
    timestamp: datetime
    shown_at: Optional[datetime]
    answered_at: Optional[datetime]
    session_id: Optional[str]
    mode: Optional[str]
    source_label: Optional[str]
    interface: Optional[str]
    provisional: bool
    concept_id: Optional[str]
    source: RowRef
    copies: int = 1  # byte-identical rows collapsed into this event (evidence.accept_rows keeps one)
    # S3 (S2 backlog, shadow only): `answered_at` is kept only when it is an aware time inside [shown_at, timestamp]
    # (the window evidence.answer_cutoff honours); otherwise it is None and this note says why ("unparseable" /
    # "outside_window"). Production accepts the row and silently falls back to the timestamp; the decision is the same.
    answered_at_note: Optional[str] = None
    sitting: Optional[str] = None  # the row's "sitting" field (reader-only for MCQ rows; own_tags reads it)


@dataclass(frozen=True)
class PBQResponse:
    """An ACCEPTED PBQ row that stores the learner's responses (evidence.pbq_provenance == "recorded"). Its stored
    score/max/fraction/task_scores/item_results already equal the regrade of `responses` (schema row "regrade")."""
    key: str
    key_provenance: KeyProvenance
    item_id: str
    version: VersionRef
    responses: Any  # deep-frozen mapping: tuple of (key, frozen value) pairs
    score: Optional[float]
    max: Optional[float]
    fraction: Optional[float]
    partial_credit: bool
    confidence: Confidence
    timestamp: datetime
    shown_at: Optional[datetime]
    answered_at: Optional[datetime]
    mode: Optional[str]
    sitting: Optional[str]
    interface: Optional[str]
    provisional: bool
    source: RowRef
    copies: int = 1
    regradable: bool = True
    answered_at_note: Optional[str] = None  # S3, as Answer.answered_at_note
    session_id: Optional[str] = None  # S4: the row's session_id (reader-only; evidence._sitting_answers reads it)


@dataclass(frozen=True)
class LegacyPBQResult:
    """An ACCEPTED PBQ row WITHOUT responses (written before round 11). It cannot be regraded; its role is the
    owner-pending legacy rule (P-10), today "legacy_derived" (Policy.legacy_pbq_role)."""
    key: str
    key_provenance: KeyProvenance
    item_id: str
    version: VersionRef
    score: Optional[float]
    max: Optional[float]
    fraction: Optional[float]
    partial_credit: bool
    confidence: Confidence
    timestamp: datetime
    shown_at: Optional[datetime]
    answered_at: Optional[datetime]
    mode: Optional[str]
    sitting: Optional[str]
    interface: Optional[str]
    provisional: bool
    source: RowRef
    copies: int = 1
    regradable: bool = False
    role: str = "legacy_derived"
    answered_at_note: Optional[str] = None  # S3, as Answer.answered_at_note
    session_id: Optional[str] = None  # S4: the row's session_id (reader-only; evidence._sitting_answers reads it)


PBQEvent = Union[PBQResponse, LegacyPBQResult]


@dataclass(frozen=True)
class Rejection:
    """A row that is not an event. `reason` is the evidence.accept_rows reason (a REJECTION_BLOCKERS member); `rule_id`
    names the one rule that refused it (evidence_ingest.RULES). `raw` is the row exactly as read (diagnostics only;
    never compared: sha256 identifies it)."""
    source: RowRef
    record_type: RecordType
    rule_id: str
    reason: str
    raw: Any = field(default=None, compare=False, hash=False, repr=False)
    item_id: Optional[str] = None  # the item the row names, when it names one as a non-empty string
    timestamp: Optional[datetime] = None  # its aware timestamp, when it has one (a bare showing's time)


def freeze(value):
    """A hashable, immutable copy of a JSON value (dict -> sorted tuple of pairs, list -> tuple).

    Iterative (advisory ADV4-02): JSON nested deeper than Python's recursion limit is still frozen, so a row the
    production path accepts is never turned into a shadow rejection by the copy itself."""
    def composite(v):
        return isinstance(v, (dict, list, tuple))
    done = {}  # id(container) -> frozen value
    stack = [(value, False)]
    while stack:
        node, expanded = stack.pop()
        if not composite(node) or id(node) in done:
            continue
        kids = list(node.values()) if isinstance(node, dict) else list(node)
        if not expanded:
            stack.append((node, True))
            stack.extend((k, False) for k in kids if composite(k) and id(k) not in done)
            continue
        get = lambda v: done[id(v)] if composite(v) else v  # noqa: E731
        if isinstance(node, dict):
            done[id(node)] = tuple(sorted(((str(k), get(v)) for k, v in node.items()), key=lambda kv: kv[0]))
        else:
            done[id(node)] = tuple(get(v) for v in node)
    return done[id(value)] if composite(value) else value


# ==================================================================================================== S3 (shadow)
# Mock sittings and showings (design §2.2 MockSitting / MockItem / Showing; contract §1.3–§1.5). Built only by
# evidence_ingest.ingest. Stored claims that the M-rules compare (points, max, chosen, correct, confidence) are kept as
# stored (frozen) so a disagreement can be reported; they are never trusted as facts.

class ShowingKind(str, enum.Enum):
    """What a showing was (design §2.2). Decided once in ingest from the K-rule (evidence.reveal_kind + the closed
    context table); an unknown or contradictory kind is LEGACY_UNKNOWN (a plain showing, never a reveal). ADVS3-07
    (2026-11-13): design §2.3 says LEGACY_UNKNOWN is also UNOWNED; production (and so this shadow) still lets one
    that names an attempt be that attempt's own showing. Open evidence-policy question (tracker P-13); contract §1.6."""
    ANSWERED = "answered"  # an accepted answer row's own showing (study / PBQ history)
    SERVED_OPEN = "served_open"  # on screen awaiting its owner's answer (adaptive_open, <mode>_open, open sessions)
    UNANSWERED = "unanswered"  # served and left (adaptive_unanswered, <mode>_{review,abandoned,replaced}, sequential_*)
    REVEAL_IMMEDIATE = "reveal_immediate"  # answer feedback
    REVEAL_RESULTS = "reveal_results"  # a results / review page
    MOCK_SITTING = "mock_sitting"  # an item of a mock sitting (mock record, mock_exam* ledger rows)
    MOCK_REVIEW = "mock_review"  # a mock review page (keys shown)
    REJECTED_RECORD = "rejected_record"  # a rejected study / PBQ row: a bare showing only
    LEGACY_UNKNOWN = "legacy_unknown"  # a ledger row whose kind cannot be established (fail closed)


@dataclass(frozen=True)
class Showing:
    """One time an item was shown. `at` None = a showing at an UNKNOWN time (the item is tainted). `link` is the
    production exposure tag (evidence.collect_exposures) kept for the differential; `owner` is the attempt key that
    owns the showing, resolved ONCE in ingest by evidence.owner_of (O-rule, the CYC14-02 rule), or None."""
    item_id: str
    at: Optional[datetime]
    kind: ShowingKind
    link: tuple
    owner: Optional[str]
    source: RowRef
    context: Optional[str] = None
    sitting: Optional[str] = None
    session: Optional[str] = None
    fingerprint: Optional[str] = None


class MockPBQLink(str, enum.Enum):
    """The native-response link of a mock PBQ item (CYC14-05)."""
    VERIFIED = "verified"  # exactly one accepted native PBQ row of this sitting, and the stored points derive from it
    UNVERIFIABLE = "unverifiable"  # claimed answered (or scored) but no accepted native row
    CONTRADICTORY = "contradictory"  # two native rows, or stored points/max that the native row does not derive
    NOT_ANSWERED = "not_answered"  # no answer claimed and no native row: 0 points, nothing to verify


@dataclass(frozen=True)
class MockMCQ:
    """A mock MCQ item. `answered` is False ONLY for the writer's unanswered shape (answered False, chosen None,
    correct False/None, 0 points): such an item makes no answer claim and is never judged by answer rules (CYC14-01,
    by construction). Any other item (including a contradictory "unanswered" one) is an answer claim."""
    index: Any
    item_id: str
    fingerprint: Any  # stored content_fingerprint (None when absent); its type is checked by the verdict
    answered: bool
    answered_flag: Any  # the stored "answered" value (None when absent)
    chosen: Any
    chosen_given: bool
    correct: Any
    correct_given: bool
    points: Any
    max: Any
    confidence: Any
    answered_at: Optional[datetime]
    answered_at_given: bool  # a non-null answered_at was stored (unparseable -> answered_at None)
    domain: Optional[str]
    provisional: bool


@dataclass(frozen=True)
class MockPBQ:
    """A mock PBQ item with its native link: `native` = the attempt key of the ONE accepted native PBQ row of this
    sitting, or None; `link` says whether the item is verifiable (CYC14-05: answered without a native row is
    UNVERIFIABLE whatever points the file claims)."""
    index: Any
    item_id: str
    fingerprint: Any
    answered: bool  # stored answered is True
    answered_flag: Any
    points: Any
    max: Any
    confidence: Any
    answered_at: Optional[datetime]
    answered_at_given: bool
    domain: Optional[str]
    provisional: bool
    native: Optional[str]
    natives: int
    link: MockPBQLink
    correct: Any = None  # stored claims compared by the M-rules (contradictory_answered), never trusted
    chosen: Any = None


MockItem = Union[MockMCQ, MockPBQ]


@dataclass(frozen=True)
class Qualification:
    """The M-rules' result for one sitting (qualification, NOT record validity). `reasons` uses the production
    names (readiness.MOCK_REJECTION_REASONS) in production order; `rule_ids` the shadow rule ids."""
    qualifying: bool
    reasons: tuple
    rule_ids: tuple
    ineligible_items: tuple  # ((blocker, count), ...)
    percent: Optional[float] = None
    fresh_items: Optional[int] = None
    mcq_items: Optional[int] = None
    recent_seen_share: Optional[float] = None
    fresh_percent: Optional[float] = None
    guess_share: Optional[float] = None
    guess_heavy: Optional[bool] = None
    by_domain: tuple = ()


@dataclass(frozen=True)
class MockSitting:
    started_at: Optional[datetime]
    submitted_at: datetime
    started_raw: Optional[str]  # the stored started_at when it is a string (native-link key)
    stamp: Any  # the stored started_at, else submitted_at (the status verdict's timestamp; frozen)
    seed: Any
    minutes_used: Any
    stored_percent: float
    provisional: bool
    items: tuple
    source: RowRef
    qualification: Optional[Qualification] = None  # None when evidence is withheld (production raises)

    @property
    def start(self) -> datetime:
        return self.started_at or self.submitted_at
