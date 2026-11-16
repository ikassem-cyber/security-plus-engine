"""Evidence refactor stage S4 (SHADOW ONLY, 2026-11-13): ledger queries and the exemption policy as one pure function.

Design §4.2 S4 / §2.3 (O-rule); contract docs/completion/evidence-refactor/contract.md §1.7. No consumer reads this yet:
the engine still asks evidence.attempt_verdict over an `Exposures` map, and tests/test_refactor_s4_queries.py checks
that both decide every accepted answer the same way, under every exemption rule.

Plain English. An answer is not evidence of understanding when the learner had recently been SHOWN the item, or a
sibling in its family (one independence unit), because the key may have been on screen. Some showings are excused:
the answer's own showing, its own answer row, and the immediate feedback that answer caused in the same sitting
(`own_showing_exempt`). Whether such an excused showing of a sibling may also stop counting against the OTHER members
of the family depends on the owner's pending decision B-27/B-28 (tracker P-4). The rule is a named input:

    A  "status_valid"  the owning answer is valid, sure and correct (installed, interim: today's behaviour)
    B  "evidence"      ... and is itself counted evidence
    C  "key_honest"    ... and every showing of its family in the gap before it belongs to an earlier key-honest answer
    E  "none"          no exemption

`exempt(showing, answer, queries, rule)` is that decision, written once. The default is rule A until the owner rules.

Everything here reads TYPED events (evidence_ingest.EvidenceLedger): showings with their kind and the owner resolved
once in ingest (O-rule), answers with their key and times. No code here compares tags to decide ownership. Two
facts are still taken from production derivations (one derivation, not a copy, as S2 reuses evidence.conforming):
an answer's content status and derived correctness (EvidenceContext.judge, use "status", on the accepted row:
status_from) and the policy values (evidence._default_policy)."""
from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from datetime import timedelta
from typing import Optional

from security_plus_engine import evidence
from security_plus_engine.evidence_ingest import EvidenceLedger, own_links
from security_plus_engine.evidence_schema import (
    INTERIM_POLICY, Answer, KeyProvenance, ShowingKind, canonical_sha256)

RULE_NAMES = {"A": "status_valid", "B": "evidence", "C": "key_honest", "E": "none"}
RULES = tuple(RULE_NAMES.values())
DEFAULT_RULE = INTERIM_POLICY.exemption_rule  # "status_valid" (rule A) until the owner rules (tracker P-4)
FIRST_ATTEMPT, EVIDENCE = "first_attempt", "evidence"


def resolve_rule(rule=None) -> str:
    """A rule letter or name -> its name; None -> DEFAULT_RULE. Anything else raises ValueError (fail closed)."""
    if rule is None:
        return DEFAULT_RULE
    name = RULE_NAMES.get(rule, rule)
    if name not in RULES:
        raise ValueError(f"unknown exemption rule {rule!r}; expected one of {sorted(RULE_NAMES)} / {list(RULES)}")
    return name


def status_from(context, unknown="block"):
    """The status derivation from an evidence.EvidenceContext: its `judge` (use "status") at the context's time.
    Consumers never call attempt_verdict themselves (round 14 B4 source guard); the context is the sanctioned API."""
    return lambda item, row, kind: context.judge(item, row, kind=kind, use="status", now=context.now, unknown=unknown)


class LedgerQueries:
    """Read-only queries over one EvidenceLedger. `rows`: the ACCEPTED raw study / PBQ rows the ledger was built from
    (used only for the status derivation); `units`: evidence.UnitIndex of the bank; `status(item, row, kind)`: the
    content-status Verdict (status_from(context)); `now`: the context time (answers and showings after it are ignored,
    as production builds its exposure map with `now`)."""

    def __init__(self, ledger: EvidenceLedger, rows=(), *, units, status, policy=None, now=None, pbqs=None):
        self.ledger, self.units, self.now, self._judge = ledger, units, now, status
        self.pbqs = pbqs if isinstance(pbqs, dict) else {p["pbq_id"]: p for p in pbqs or ()}
        self.policy = policy if policy is not None else evidence._default_policy()
        self.gap = timedelta(days=self.policy["retention_gap_days"])
        self._rows = {canonical_sha256(evidence._canon(r)): r for r in rows if isinstance(r, dict)}
        # the owner index: one event per key; a key on an MCQ and a PBQ event, or on two different events of one
        # type, owns nothing (evidence.conflicting_ids); MCQ events are indexed first, as production adds them
        self.records, self.duplicates, self.shared = {}, set(), set()
        for kind, events in (("mcq", ledger.answers), ("pbq", ledger.pbq_responses)):
            for e in events:
                if now is not None and e.timestamp > now:
                    continue
                old = self.records.get(e.key)
                if old is None:
                    self.records[e.key] = (e, kind)
                elif old[1] != kind:
                    self.shared.add(e.key)
                elif old[0] != e:
                    self.duplicates.add(e.key)
        self.conflicting = self.duplicates | self.shared
        self._showings = defaultdict(list)
        for s in ledger.showings:
            if s.at is not None and (now is None or s.at <= now):
                self._showings[s.item_id].append(s)
        for v in self._showings.values():
            v.sort(key=lambda s: s.at)
        self.tainted = ledger.tainted
        self._sittings = None
        self._qual = {}
        self._status_cache = {}

    # ---------------------------------------------------------------------------------------------- basic queries
    def showings_of(self, item_id) -> tuple:
        return tuple(self._showings.get(item_id, ()))

    def is_own(self, showing, own) -> bool:
        """The showing is one of the answer's OWN (`own` = own_links): its link is in `own` and, for an owner link,
        ingest resolved its owner (the CYC14-02 rule; a failed link leaves it unowned, counting for everyone)."""
        if showing.link not in own:
            return False
        return showing.link[0] not in evidence.OWNER_TAGS or showing.owner is not None or not self.records

    def previous_showing(self, item_id, before, own=frozenset()):
        """The latest showing of `item_id` strictly before `before` that is not one of `own`, or None."""
        best = None
        for s in self._showings.get(item_id, ()):
            if s.at >= before:
                break
            if not self.is_own(s, own):
                best = s.at
        return best

    def unit_previous_showing(self, item_id, before, own=frozenset()):
        """The latest non-own showing of ANY member of the item's unit before `before` (a mate's own mock sitting is
        excluded; its other own links name its own item only)."""
        out = self.previous_showing(item_id, before, own)
        sittings = frozenset(x for x in own if x[0] == "sitting")
        for m in self.units.mates(item_id):
            p = self.previous_showing(m, before, sittings)
            if p is not None and (out is None or p > out):
                out = p
        return out

    def shown_between(self, item_id, start, end, own=frozenset()) -> bool:
        """A non-own showing of `item_id` in [start, end) (the item revealed while it was open)."""
        return any(start <= s.at < end and not self.is_own(s, own) for s in self._showings.get(item_id, ()))

    def sitting_answers(self) -> dict:
        """{sitting id: sorted answer times}: the session id and the recorded attempt id of every accepted answer."""
        if self._sittings is None:
            out = defaultdict(list)
            for key, (e, _) in self.records.items():
                vals = {v for v in (getattr(e, "session_id", None),
                                    e.key if e.key_provenance == KeyProvenance.RECORDED else None)
                        if isinstance(v, str) and v}
                for v in vals:
                    out[v].append(e.timestamp)
            self._sittings = {k: sorted(v) for k, v in out.items()}
        return self._sittings

    # ---------------------------------------------------------------------------------------------- status
    def status(self, event):
        """Production's content-status verdict for an accepted event (the caller's `status`, see status_from)."""
        kind = "mcq" if isinstance(event, Answer) else "pbq"
        slot = (kind, event.source.sha256)  # ADVS4-01: one payload may be accepted as an MCQ AND as a PBQ
        if slot not in self._status_cache:
            row = self._rows.get(event.source.sha256)
            item = self.units.items.get(event.item_id) if kind == "mcq" else (self.pbqs or {}).get(event.item_id)
            v = evidence.Verdict(False, "unknown_row", True) if row is None else self._judge(item, row, kind)
            self._status_cache[slot] = v
        return self._status_cache[slot]

    def stored_confidence(self, event):
        """ADVS4-03: the confidence exactly as stored on the accepted row (None when absent or null), the value
        production compares with the policy; the typed event's Confidence.UNKNOWN is not that value."""
        row = self._rows.get(event.source.sha256)
        return row.get("confidence") if isinstance(row, dict) else None

    # ---------------------------------------------------------------------------------------------- ownership
    def own_showing_exempt(self, showing, owner_key) -> bool:
        """Whether `showing`, OWNED by answer `owner_key`, is one of the showings that answer may excuse (evidence-
        spec 5.4, owner Q4): its own showing at or before it, its own answer row, or an immediate-feedback reveal it
        caused in the same sitting (at or after it, within OPEN_LEDGER_ROW_TTL, before any other event of the unit and
        before the sitting's next answer)."""
        rec = self.records.get(owner_key)
        if rec is None or rec[0].item_id != showing.item_id or showing.owner != owner_key:
            return False
        e, x, link = rec[0], showing.at, showing.link
        t_ans = e.timestamp
        if link[0] == "open":
            return x <= t_ans
        if link[0] == "attempt":
            return x == t_ans
        if link[0] != "reveal" or showing.kind != ShowingKind.REVEAL_IMMEDIATE:
            return False
        if x < t_ans or x - t_ans > evidence.OPEN_LEDGER_ROW_TTL:
            return False
        sittings = {v for v in (getattr(e, "session_id", None),
                                e.key if e.key_provenance == KeyProvenance.RECORDED else None, owner_key)
                    if isinstance(v, str) and v}
        if showing.sitting not in sittings:
            return False
        for m in [showing.item_id] + self.units.mates(showing.item_id):
            for other in self._showings.get(m, ()):
                if t_ans < other.at < x and other.owner != owner_key:
                    return False
        times = self.sitting_answers().get(showing.sitting, ())
        i = bisect_right(times, t_ans)
        return not (i < len(times) and times[i] < x)

    def qualifies(self, key, rule=None) -> bool:
        """Whether answer `key` may excuse its own showings for its unit mates under `rule` (well-founded: B and C
        depend only on EARLIER answers of the unit, computed in time order)."""
        rule = resolve_rule(rule)
        if not self._base_qualifies(key) or rule == "none":
            return False
        if rule == "status_valid":
            return True
        slot = self._qual.setdefault(rule, {})
        if key in slot:
            return slot[key]
        unit = self.units.units.get(self.records[key][0].item_id)
        if ("busy", unit) in slot:
            return False
        slot[("busy", unit)] = True
        try:
            for k2, e2 in self._unit_answers(unit):
                if k2 not in slot:
                    slot[k2] = self._qualifies_now(k2, e2, rule)
        finally:
            slot.pop(("busy", unit), None)
        return slot.get(key, False)

    def _base_qualifies(self, key) -> bool:
        rec = self.records.get(key)
        if rec is None or rec[1] != "mcq" or key in self.conflicting:
            return False
        e = rec[0]
        if self.units.items.get(e.item_id) is None or self.stored_confidence(e) != "sure":
            return False
        v = self.status(e)
        return bool(v.eligible and v.correct is True)

    def _unit_answers(self, unit):
        members = set(self.units._members.get(unit, ()))
        rows = [(e.timestamp, k, e) for k, (e, kind) in self.records.items() if kind == "mcq" and e.item_id in members]
        return [(k, e) for _, k, e in sorted(rows, key=lambda r: (r[0], r[1]))]

    def _qualifies_now(self, key, e, rule) -> bool:
        if not self._base_qualifies(key):
            return False
        if rule == "evidence":
            return self.verdict(e, EVIDENCE, rule) is None
        stamp, shown = e.timestamp, e.shown_at or e.timestamp
        cutoff = _cutoff(e, shown)
        own = own_links(e)
        for m in [e.item_id] + self.units.mates(e.item_id):
            if m in self.tainted:
                return False
            for s in self._showings.get(m, ()):
                # ADVS4-04: only an OWNED own showing (is_own, the CYC14-02 rule) is skipped; an unowned one counts
                if not (shown - self.gap < s.at < cutoff) or (m == e.item_id and self.is_own(s, own)):
                    continue
                owner = self.records.get(s.owner, (None,))[0] if s.owner is not None else None
                # every other showing must be excused by an EARLIER key-honest answer, through the one policy
                if s.owner == key or not exempt(s, owner, self, rule, before=stamp):
                    return False
        return True

    def mate_revealed(self, item_id, shown, cutoff, own, rule=None, before=None) -> bool:
        """Another member of the item's unit was shown in (shown - gap, cutoff) by a showing that is not exempt
        (exempt()); a mate with a showing at an unknown time counts as revealed (fail closed)."""
        rule = resolve_rule(rule)
        sittings = frozenset(x for x in own if x[0] == "sitting")
        for m in self.units.mates(item_id):
            if m in self.tainted:
                return True
            for s in self._showings.get(m, ()):
                if s.link in sittings or not (shown - self.gap < s.at < cutoff):
                    continue
                owner = self.records.get(s.owner, (None,))[0] if s.owner is not None else None
                if exempt(s, owner, self, rule, before=before):
                    continue
                return True
        return False

    # ---------------------------------------------------------------------------------------------- verdicts
    def verdict(self, event, use=EVIDENCE, rule=None, *, positive=None, window_start=None) -> Optional[str]:
        """The blocker production's attempt_verdict gives an accepted event under `rule` (None = eligible), for use
        "first_attempt" or "evidence". Status first (production's), then the exposure rules over the typed ledger,
        then `window_start` ("stale"). ADVS4-02: the per-call inputs production consumers pass: `positive` (evidence
        only; default derived-correct and the STORED confidence equal to the policy's, ADVS4-03; PBQ mastery passes
        its own) and `window_start`."""
        rule = resolve_rule(rule)
        mcq = isinstance(event, Answer)
        v = self.status(event)
        if not v.eligible:
            return v.blocker
        if event.key in self.duplicates:
            return "inconsistent_record"
        ident, stamp = event.item_id, event.timestamp
        shown = event.shown_at or stamp
        own = own_links(event)
        before = None if rule == "status_valid" else stamp
        cutoff = _cutoff(event, shown)
        during = cutoff > shown and self.shown_between(ident, shown, cutoff, own)
        if use == FIRST_ATTEMPT:
            if ident in self.tainted:
                return "exposure_unknown_time"
            if self.previous_showing(ident, shown, own) is not None or during:
                return "prior_exposure"
            if mcq and self.mate_revealed(ident, shown, cutoff, own, rule, before):
                return "prior_exposure"
            return _stale(stamp, window_start)
        if use != EVIDENCE:
            raise ValueError(f"unknown use {use!r}")
        if positive is None:
            positive = v.correct is True and self.stored_confidence(event) == self.policy.get(
                "demonstrated_requires_confidence", "sure")
        if positive and ident in self.tainted:
            return "exposure_unknown_time"
        excludes = self.policy.get("evidence_excludes_revealed_repeats")
        prev = self.previous_showing(ident, shown, own)
        if positive and excludes and (during or (prev is not None and shown - prev < self.gap)):
            return "revealed_repeat"
        if positive and mcq and excludes and self.mate_revealed(ident, shown, cutoff, own, rule, before):
            return "revealed_repeat"
        return _stale(stamp, window_start)

    def first_attempt(self, event, rule=None, *, window_start=None) -> Optional[str]:
        """None when the event is an unseen first attempt; else why not ("prior_exposure", ...)."""
        return self.verdict(event, FIRST_ATTEMPT, rule, window_start=window_start)


def _stale(stamp, window_start):
    """attempt_verdict's last rule: evidence older than the caller's window is "stale"."""
    return "stale" if window_start is not None and stamp < window_start else None


def _cutoff(event, shown):
    """evidence.answer_cutoff over the typed event: its answered_at inside [shown, timestamp], else the timestamp."""
    t = event.answered_at
    return t if t is not None and shown <= t <= event.timestamp else event.timestamp


def exempt(showing, answer, queries: LedgerQueries, rule=None, *, before=None) -> bool:
    """THE exemption policy (design §2.3 / S4), one pure function: whether `showing` of a unit mate stops counting as
    a reveal of the unit because it belongs to `answer` and `answer` qualifies under `rule` (A/B/C/E or its name;
    default A, the interim rule). `before`: under B and C only an answer EARLIER than the one being judged may excuse
    (well-founded); rule A ignores it. An unowned showing, or one owned by another answer, is never exempt."""
    rule = resolve_rule(rule)
    if answer is None or showing.owner is None or showing.owner != answer.key:
        return False
    if rule != "status_valid" and before is not None and not answer.timestamp < before:
        return False
    return queries.own_showing_exempt(showing, answer.key) and queries.qualifies(answer.key, rule)
