"""Adaptive study session: mastery -> 18-category decision -> question sourcing -> next step (pure; no file I/O).

Callers own persistence (web_service.record_attempt / CLI history saves). Each step explains why it was chosen.

  start(...)         due spaced-review question first; otherwise the least-mastered concept in scope, at a starting
                     tier matched to its evidence
  after_answer(...)  build the attempt record (with source, provisional flag and the decision taken), recompute
                     mastery for the concept, decide with history context (recent attempts, inventory, related
                     concepts) and source the next question; a "teach" step carries the lesson section to show first
  after_pbq(...)     map PBQ task results to concepts (data/pbq_subskills.json) and remediate the weakest concept
Knowledge checks are never served. Provisional items (unreviewed or generated) are flagged on their records and so
never count toward mastery, spaced-review evidence or readiness.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from collections import Counter
from datetime import datetime, timedelta, timezone

from security_plus_engine import adaptive_policy, evidence, history as hist, learning, mastery, sourcing

STAGES = (None, "foundational", "understanding", "application", "advanced")
START_TIER = {None: "medium", "foundational": "medium", "understanding": "medium", "application": "hard", "advanced": "hard"}


@dataclass
class Step:
    kind: str                      # question | teach | review | next_concept | none
    question_id: str | None
    concept_id: str | None
    difficulty: str | None
    source: dict | None
    decision: dict | None
    lesson: dict | None
    explanation: str

    def to_dict(self):
        return asdict(self)


@dataclass
class _Pick:
    concept_id: str
    difficulty: str
    new_scenario: bool = False
    misconception_check: bool = False
    action: str = "start"


def _validated(questions):
    """Servable assessment questions (retired items, O-3, are never served; their history still counts)."""
    return [q for q in questions if q.purpose == "assessment" and not learning.is_retired(q)]


def lesson_for(concept_id, blueprint_concepts):
    """Lesson pointer for teaching steps: objective, concept name, definition and exam cues if a module exists."""
    try:
        from security_plus_engine import curriculum
        module = curriculum.load_module(concept_id.split("-")[0])
    except Exception:
        return {"concept_id": concept_id, "name": blueprint_concepts.get(concept_id, {}).get("name"), "available": False}
    concept = next((c for c in module["concepts"] if c["concept_id"] == concept_id), None)
    section = next((s for s in module.get("sections", []) if concept_id in s.get("concept_ids", [])), None)
    if concept is None:
        return {"concept_id": concept_id, "available": False}
    return {"concept_id": concept_id, "objective_id": module["objective_id"], "name": concept["name"], "available": True,
            "definition": concept.get("definition"), "misconceptions": concept.get("misconceptions", [])[:2],
            "exam_cues": concept.get("exam_cues", [])[:2], "section_id": section and section["id"],
            "section_title": section and section["title"],
            "definition_basis": concept.get("definition_basis")}


def blueprint_concepts():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parent / "data" / "sy0_701_objectives.json").read_text(encoding="utf-8"))
    return {c["concept_id"]: {**c, "objective_id": o["id"]} for d in data["domains"] for o in d["objectives"] for c in o["concepts"]}


def _related(concept_id, concepts, available_ids):
    rel = concepts.get(concept_id, {}).get("related_concepts") or []
    ids = [r if isinstance(r, str) else r.get("concept_id") for r in rel]
    return [r for r in ids if r in available_ids and r != concept_id]


RECENT_REVIEW_BLOCK = 4  # a due item is not re-served while it is among the last N questions attempted ...
RECENT_REVIEW_WINDOW = timedelta(minutes=30)  # ... in the current sitting (older attempts never block a review)
REVIEW_ALTERNATION_WINDOW = timedelta(hours=12)  # final-run F-D06: alternation does not survive a long break
STALLED_ADVANCE_WINDOW = timedelta(days=30)  # final-run F-D05: only recent sure-correct answers end an advance early


def domain_weights():
    """Published SY0-701 domain weights {"1.0": 12, ...} from the exam profile (data, not code)."""
    from security_plus_engine import mock_exam
    return mock_exam.load_profile()["published_facts"]["domain_weights"]


def _usable(history):
    """Final-run CS-08 / LT-01: skip hand-edited rows whose question_id or concept_id is not a string (e.g. a
    list). They would crash set/dict lookups, and learning.canonical_attempts already ignores a non-string
    concept_id, so the session ignores the whole record too. Rows without these keys keep their old handling."""
    # FV-02: other non-scalar field values (e.g. a list-valued confidence) are treated as missing (history.clean_attempt).
    return hist.clean_history(a for a in history if isinstance(a, dict)
                              and isinstance(a.get("question_id"), (str, type(None)))
                              and isinstance(a.get("concept_id"), (str, type(None))))


def _spacing_holds(questions, history, now, exposures=None):
    """Mastery spacing hold (O-1; CX-2 2026-11-08): the shared rule mastery.spacing_holds, so every selection path
    (both passes of start, after_answer, after_pbq, quizzes and the web queues) holds the same items."""
    return mastery.spacing_holds(questions, history, now, exposures=exposures)


def _rescue_guard(questions, history, now, state, exposures=None):
    """guarded(question) -> bool (attainability fix, 2026-11-08; docs/completion/mastery-repair/attainability.md).

    Mastery policy v6 (CX-2) lets a pair of items whose first sure-correct answers came < 12 h apart be re-established
    only by a later sure-correct answer >= retention_gap_days after that item's PREVIOUS exposure. start()'s second
    pass re-served seen items as extra practice every day once an objective's unseen items ran out, so that gap never
    came and the dimension stayed emerging forever (4.7-C10 application, 30 simulated days). A SEEN item is guarded
    (not re-served as extra practice) when it already has eligible sure-correct evidence in its concept/dimension, that
    dimension has never met the threshold (level none/emerging), and it was last shown < retention_gap_days ago. Due
    reviews are unaffected (they come from the review queue, not this pass); no threshold changes.

    Policy v7 (FA-03): any re-answer within retention_gap_days of a previous exposure is exposure only, so a seen item
    of an unmet dimension is guarded whether or not it has evidence yet (a just-missed item's only countable answer is
    its delayed one). `guarded.release_at(q)` gives when the guard lifts (last shown + the gap; FA-05)."""
    policy = mastery.load_policy()
    if not policy.get("demonstrated_spacing_allows_delayed_retrieval"):
        return lambda q: False
    gap = timedelta(days=policy["retention_gap_days"])
    any_repeat = bool(policy.get("evidence_excludes_revealed_repeats"))
    levels = mastery.load_evidence_levels()
    last = {}
    for a in history:
        t = learning.utc_time(a.get("timestamp"))
        if isinstance(a.get("question_id"), str) and t is not None and t <= now:
            last[a["question_id"]] = max(last.get(a["question_id"], t), t)
    for qid, times in (exposures or {}).items():
        for t in times or ():
            if isinstance(qid, str) and t is not None and t <= now:
                last[qid] = max(last.get(qid, t), t)

    def guarded(q):
        seen_at = last.get(q.question_id)
        if seen_at is None or now - seen_at >= gap:
            return False
        try:
            dim = mastery.dimension_for(q, policy, levels)
        except ValueError:
            return False
        row = state.get(q.concept_id, {}).get(dim) or {}
        if any_repeat:
            if row.get("level") == "demonstrated":
                return False  # nothing is pending in this dimension: re-practice postpones nothing
            # FA-03 (policy v7): ANY re-answer of this item within the gap is exposure only, so extra practice on it
            # (whether it was answered right or missed, and also while the dimension is at_risk, whose miss needs
            # fresh evidence) postpones the only answer of it that can still count
            return True
        if row.get("level") not in (None, "none", "emerging"):
            return False  # threshold met at some point: re-practice postpones nothing
        return any(e.get("question_id") == q.question_id and e.get("correct") and e.get("confidence") == "sure"
                   for e in row.get("evidence", ()))
    guarded.release_at = lambda q: (last[q.question_id] + gap) if q.question_id in last else None
    return guarded


def _accepted(questions, history, now):
    """Round 14 (B3): the records the shared ingest step ACCEPTS, for this module's own reads (recent items, practice
    shares, misses). Mastery, spacing holds and the review queue get the raw history and accept it themselves."""
    return evidence.consumer_context(questions, history, now=now).accepted_study


def _timed(history, now):
    rows = [(learning.utc_time(a.get("timestamp")), a) for a in history]
    return sorted(((t, a) for t, a in rows if t is not None and t <= now), key=lambda x: x[0])


def start(questions, history, pbq_history=(), now=None, objective=None, exclude=(), settings=None, cache=(),
          exposures=None) -> Step:
    """`exposures` (CX-4/CX-7): {item_id: [times]} shown outside study history (mock exams, the exposure ledger):
    such items are never "unseen" and never served as fresh material."""
    now = now or datetime.now(timezone.utc)
    raw = [a for a in history if isinstance(a, dict)]  # round 14 (B1): mastery / review queue accept it themselves
    history = _usable(history)
    pool = [q for q in _validated(questions) if objective is None or q.objective_id == objective]
    exclude = set(exclude)
    timed = _timed(_accepted(questions, history, now), now)
    recent_ids = []  # questions attempted in this sitting (last N distinct within RECENT_REVIEW_WINDOW)
    for t, a in reversed(timed):
        if now - t > RECENT_REVIEW_WINDOW:
            break
        if a.get("question_id") not in recent_ids:
            recent_ids.append(a.get("question_id"))
        if len(recent_ids) >= RECENT_REVIEW_BLOCK:
            break
    # Reviews: most overdue first; excluded concepts and the last few questions attempted are skipped, so one missed
    # item that falls due again after 10 minutes cannot monopolise review (audit H2).
    queue = learning.due_review_queue([q for q in pool if sourcing._status(q) in sourcing.VALIDATED
                                       and q.concept_id not in exclude], raw, now)
    by_qid = {q.question_id: q for q in pool}
    due = [(qid, d) for qid, d, _ in queue if qid not in recent_ids]
    blocked = len(queue) - len(due)

    def review_step(qid, overdue_since, note=""):
        q = by_qid[qid]
        scope = f"{len(due)} due item(s) not attempted in this sitting" if qid in dict(due) else \
            f"{len(queue)} due item(s)"
        extra = f"; {blocked} more-recent item(s) held back to avoid repetition" if blocked and qid in dict(due) else ""
        return Step("review", q.question_id, q.concept_id, sourcing._tier(q),
                    {"source": "review", "provisional": False, "question_id": q.question_id}, None, None,
                    f"spaced review: {q.question_id} ({q.concept_id}) is the most overdue of {scope} "
                    f"(due since {overdue_since.isoformat(timespec='minutes')}{extra}) under review policy "
                    f"v{learning.POLICY_VERSION}{note}")

    # Reviews come first but alternate with new material (missed items fall due again in 10 minutes).
    # Final-run F-D06: only within REVIEW_ALTERNATION_WINDOW (12 h, the policy's separate-sitting spacing) — after a long absence the most overdue review comes first
    # even if the learner's last attempt (weeks ago) happened to be a review.
    last_was_review = bool(timed) and timed[-1][1].get("source") == "review" \
        and now - timed[-1][0] <= REVIEW_ALTERNATION_WINDOW
    if due and not last_was_review:
        return review_step(*due[0])
    state = mastery.concept_mastery(questions, raw, pbq_history, now, exposures=exposures)
    concepts = sorted({q.concept_id for q in pool} - exclude)
    if not concepts:
        if due:
            return review_step(*due[0], " (no other concept in scope)")
        return Step("none", None, None, None, None, None, None, "no concepts left in scope")

    # Coverage: practice share per domain and per objective over validated attempts in the last 30 days.
    by_id = {q.question_id: q for q in questions}
    window = [a for t, a in timed if now - t <= timedelta(days=30) and a.get("question_id") in by_id
              and not a.get("provisional")]
    dom_n = Counter(by_id[a["question_id"]].domain for a in window)
    obj_n = Counter(by_id[a["question_id"]].objective_id for a in window)
    weights = domain_weights()
    domain_of = {q.concept_id: q.domain for q in pool}
    objective_of = {q.concept_id: q.objective_id for q in pool}
    in_scope = {domain_of[c] for c in concepts}
    misses = Counter(by_id[a["question_id"]].domain for a in window if a.get("correct") is not True)
    # Target share = exam weight x (1 + recent miss rate): weaker domains get proportionally more practice.
    need = {d: weights.get(d, 0) * (1 + (misses[d] / dom_n[d] if dom_n[d] else 0)) for d in in_scope}
    total_w = sum(need.values()) or 1
    total_n = sum(dom_n[d] for d in in_scope)

    def deficit(d):  # how far the domain's practice share is below its target share (bigger = more needed)
        return need[d] / total_w - (dom_n[d] / total_n if total_n else 0)

    def priority(cid):
        s = state.get(cid, {})
        attempts = sum(len(s.get(d, {}).get("evidence", [])) for d in mastery.CORE)
        at_risk = any(s.get(d, {}).get("level") == "at_risk" for d in mastery.CORE)
        # Domain by exam-weight deficit (audit M11: alphabetical order kept sessions in Domain 1), then retention
        # (at risk first), then the least-practised objective, then the least-mastered, least-attempted concept.
        return (-round(deficit(domain_of[cid]), 6), not at_risk, obj_n[objective_of[cid]],
                STAGES.index(s.get("stage")), attempts, cid)

    seen = {a.get("question_id") for a in history} | set(exposures or ())
    unseen_left = Counter(q.concept_id for q in pool if sourcing._status(q) in sourcing.VALIDATED
                          and q.question_id not in seen)
    ordered = sorted(concepts, key=priority)

    held = _spacing_holds(questions, raw, now, exposures)
    guarded = _rescue_guard(questions, raw, now, state, exposures)
    by_qid_all = {q.question_id: q for q in questions}

    releases = []  # FA-05: when each item skipped for spacing becomes servable again

    def blocked(choice):
        """Release time (or True when unknown) if the chosen item is held/guarded for spacing, else None."""
        q = by_qid_all.get(choice.question_id) if choice.question_id else None
        if q is None:
            return None
        if choice.unseen and held(q):
            # spacing hold, in BOTH passes (CX-2: the second pass used to serve the held item): keep this unseen
            # item for a later sitting (breadth first meanwhile)
            return getattr(held, "release_at", lambda _q: None)(q) or True
        if not choice.unseen and guarded(q):
            # extra practice on this seen item would postpone the delayed retrieval its unmet dimension needs
            # (the review queue still serves it when due)
            return getattr(guarded, "release_at", lambda _q: None)(q) or True
        return None

    def pick(cid, fresh_only):
        stage = state.get(cid, {}).get("stage")
        tier = START_TIER[stage]
        tiers = [tier] + [t for t in ("medium", "easy", "hard") if t != tier] if fresh_only else [tier]
        skipped = set()  # FA-05: a held/guarded item no longer hides the concept's other servable items
        for t in tiers:
            while True:
                bank = questions if not skipped else [q for q in questions if q.question_id not in skipped]
                choice = sourcing.choose(_Pick(cid, t), bank, history, now, settings, cache, exposures=exposures)
                if choice.source == "generate":  # never abandon a concept for a generation request: serve the fallback
                    choice = sourcing.choose(_Pick(cid, t), bank, history, now, _no_generation(settings), cache,
                                             exposures=exposures)
                release = blocked(choice)
                if release is None:
                    break
                releases.append((choice.question_id, release))
                skipped.add(choice.question_id)
            if choice.question_id and (choice.unseen or not fresh_only):
                return stage, t, choice
        return stage, tier, None

    # First pass: concepts that still have never-attempted validated items (breadth before repetition; repeats of
    # seen items come from the review scheduler). Second pass: anything, as before.
    candidates = [(cid, True) for cid in ordered if unseen_left[cid]] + [(cid, False) for cid in ordered]
    for cid, fresh_only in candidates:
        stage, tier, choice = pick(cid, fresh_only)
        if choice and choice.question_id:
            d = domain_of[cid]
            share = f"{100 * dom_n[d] / total_n:.0f}%" if total_n else "no practice yet"
            return Step("question", choice.question_id, choice.concept_id, choice.difficulty, choice.to_dict(), None, None,
                        f"start with {cid}: domain {d} (exam weight {weights.get(d, 0)}%, recent practice {share}, "
                        f"recent misses {misses[d]}) is furthest below its target share (weight x (1 + miss rate)); then at-risk first, least-practised objective "
                        f"{objective_of[cid]} ({obj_n[objective_of[cid]]} recent), mastery stage {stage or 'none'}; "
                        f"at {tier}: {choice.reason}")
    if due:
        return review_step(*due[0], " (no new question available)")
    if queue:  # only recently attempted items are due: still better than ending the session
        qid, d, _ = queue[0]
        return review_step(qid, d, " (recently attempted, but nothing else is available)")
    if releases:
        times = [r for _, r in releases if r is not True]
        until = f"until {min(times).isoformat(timespec='minutes')}" if times else "for a later sitting"
        return Step("none", None, None, None, None, {"reason": "spacing_hold", "held_items": len({q for q, _ in releases}),
                                                      "release_at": min(times).isoformat() if times else None},
                    None, f"all remaining items are held for spacing {until}: answering them now would spend their "
                          "first answer (or postpone their delayed retrieval) without spaced evidence under the "
                          f"mastery spacing rule (policy v{mastery.load_policy()['policy_version']}); study the "
                          "lessons, or come back then")
    return Step("none", None, None, None, None, None, None, "no suitable question for any concept in scope")


def _no_generation(settings):
    import dataclasses
    if settings is None:
        return None
    try:
        return dataclasses.replace(settings, generation_enabled=False)
    except TypeError:
        return settings


def after_answer(question, answer: int, confidence, history, pbq_history=(), now=None, step=None, settings=None,
                 cache=(), session_id=None, objective=None, questions=None, exposures=None, attempt_id=None):
    """Returns (record_to_persist, next Step). `history` is the history BEFORE this attempt.
    `questions` defaults to the loaded bank. `exposures`: as for start(). `attempt_id` (round 10): the id the page will
    store the answer under; the record judged here carries it, so the answer's own owner-tagged showing (the Adaptive
    page's ledger row) is its OWN showing, not a prior reveal, when the next step and the spacing hold are decided."""
    now = now or datetime.now(timezone.utc)
    raw = [a for a in history if isinstance(a, dict)]  # round 14 (B1): mastery / the schedule accept it themselves
    history = _usable(history)
    if questions is None:
        from security_plus_engine.main import QUESTIONS as questions
    if question.purpose != "assessment":
        raise ValueError("Knowledge checks are lesson practice; they are not part of adaptive sessions.")
    source = (step or {}).get("source") or {}
    correct = answer == question.correct_answer
    provisional = bool(source.get("provisional")) or question.question_id.startswith("G-") \
        or sourcing._status(question) not in sourcing.VALIDATED
    # The record is stamped with `now` so the decision below sees the answer just given (not a future record).
    record = hist.create_attempt_record(question, answer, correct, confidence,
                                        extras={"provisional": True if provisional else None,
                                                "source": source.get("source") or "adaptive", "session_id": session_id},
                                        timestamp=now.isoformat())
    if isinstance(attempt_id, str) and attempt_id:
        record["attempt_id"] = attempt_id  # round 10: the page stores the answer under this id (ws.record_attempt)
    after = list(history) + [record]
    raw_after = raw + [record]
    concepts = blueprint_concepts()
    state = dict(mastery.concept_mastery(questions, raw_after, pbq_history, now, exposures=exposures)
                 .get(question.concept_id, {}))
    # Levels BEFORE this answer: "already demonstrated" must not be satisfied by the answer being judged (audit M3).
    before = mastery.concept_mastery(questions, raw, pbq_history, now, exposures=exposures) \
        .get(question.concept_id, {})
    state["prior_levels"] = {d: (before.get(d) or {}).get("level", "none") for d in mastery.CORE}
    by_id = {q.question_id: q for q in questions}
    by_id.update({c.question_id: c for c in cache})
    from security_plus_engine.learning import utc_time
    # CDX1: the recent-performance context uses the shared evidence rule (status: provisional, unreviewed, retired,
    # superseded and future attempts never count)
    ctx = evidence.consumer_context(questions, history, now=now)  # round 14 (B3): accepted records only
    earlier = [a for a in ctx.accepted_study if a.get("question_id") in by_id
               and by_id[a["question_id"]].concept_id == question.concept_id
               and ctx.judge(by_id[a["question_id"]], a, use="status", now=now).eligible]
    recent = [{"correct": a.get("correct") is True, "confidence": a.get("confidence"),
               "difficulty": by_id[a["question_id"]].difficulty} for a in earlier]
    in_scope = {q.concept_id for q in questions if objective is None or q.objective_id == objective}
    context = {"recent_attempts": recent[-10:],
               "unseen_available": sourcing.unseen_inventory(question.concept_id, questions, after),
               "related_concepts": _related(question.concept_id, concepts, in_scope)}
    decision = adaptive_policy.decide(question, correct, confidence, state, context)
    record["adaptive_decision"] = {k: getattr(decision, k) for k in ("policy_version", "category", "action", "difficulty",
                                                                     "concept_id", "modifiers")}
    # The scheduler (review policy v1) decides when this item is reviewed; say that, not the policy's nominal minutes.
    sched = learning.review_schedule(raw_after, {question.concept_id}, now).get(question.concept_id, {}) \
        .get("questions", {}).get(question.question_id)
    nominal = f"review in {timedelta(minutes=decision.review_in_minutes)}"
    actual = f"spaced review of this item due in {sched['due'] - now} (review policy v{learning.POLICY_VERSION})" \
        if sched else \
        "no spaced review for this item (provisional practice)"
    told = decision.explanation.replace(nominal, actual)
    if decision.action == "move_on":
        nxt = start(questions, after, pbq_history, now, objective, exclude={question.concept_id}, settings=settings,
                    cache=cache, exposures=exposures)
        nxt.decision = decision.to_dict()
        nxt.explanation = told + " " + nxt.explanation
        return record, nxt
    choice = sourcing.choose(decision, questions, after, now, settings, cache, context["related_concepts"],
                             just_answered=question.question_id, exposures=exposures)
    generation_request = None
    if choice.source == "generate":  # audit G2 D5: serve the offline fallback instead of abandoning the concept
        generation_request = choice.to_dict()
        choice = sourcing.choose(decision, questions, after, now, _no_generation(settings), cache,
                                 context["related_concepts"], just_answered=question.question_id, exposures=exposures)
    # Completion-plan breadth fix (2026-11-08): "advance" asks for a HARDER tier; when none is left the fallback chain
    # served every remaining same-tier unseen item, so a confident learner dwelt longer on each concept as the bank
    # grew. After this sure-correct answer plus at least one earlier sure-correct answer on the concept, an
    # advance that can only be served at another tier hands over to domain balancing; the concept's other items
    # still come back through spaced review and later sessions. Final-run F-D05: the earlier sure-correct answer
    # must be recent (STALLED_ADVANCE_WINDOW); a returning learner's months-old answers do not cut the concept short.
    stalled_advance = decision.action == "advance" and choice.source == "fallback" \
        and choice.difficulty != decision.difficulty and correct and confidence == "sure" \
        and sum(a.get("correct") is True and a.get("confidence") == "sure"
                and utc_time(a["timestamp"]) >= now - STALLED_ADVANCE_WINDOW for a in earlier) >= 1
    spacing_hold = bool(choice.question_id) and choice.unseen and choice.question_id in by_id \
        and _spacing_holds(questions, after, now, exposures)(by_id[choice.question_id])
    # FA-03 (policy v7): a SEEN item whose re-answer now could not count (shown < retention_gap_days ago, dimension
    # not demonstrated) is not served as the follow-up either: it would only postpone its own countable answer. The
    # next step comes from start(), which applies the same guard (due reviews still come from the review queue).
    if choice.question_id and not choice.unseen and choice.question_id in by_id \
            and mastery.load_policy().get("evidence_excludes_revealed_repeats"):
        after_state = {question.concept_id: state} if choice.concept_id == question.concept_id else \
            mastery.concept_mastery(questions, after, pbq_history, now, exposures=exposures)
        if _rescue_guard(questions, after, now, after_state, exposures)(by_id[choice.question_id]):
            nxt = start(questions, after, pbq_history, now, objective, settings=settings, cache=cache,
                        exposures=exposures)
            return record, Step(nxt.kind, nxt.question_id, nxt.concept_id, nxt.difficulty, nxt.source,
                                decision.to_dict(), lesson_for(decision.concept_id, concepts) if decision.teach
                                else None, told + f" {choice.question_id} was shown less than "
                                f"{mastery.load_policy()['retention_gap_days']} days ago, so answering it again now "
                                "would not count (mastery spacing rule); next item chosen by the session. "
                                + nxt.explanation)
    # CX-2: a held item is never served from after_answer either, whatever the decision (remediation included): the
    # next step comes from start(), which applies the same hold.
    if choice.question_id and (spacing_hold or (not decision.teach
                                                and decision.action in {"advance", "confirm", "confirm_transfer"}
                                                and (choice.concept_id != decision.concept_id or not choice.unseen
                                                     or stalled_advance))):
        # Progress (never remediation, which keeps its teaching) with no unseen item left for this concept: let
        # domain balancing pick the next concept instead of re-serving seen items or drifting through related
        # concepts of the same objective (audit M11; B2 review breadth finding). Seen items return via review.
        nxt = start(questions, after, pbq_history, now, objective, exclude={question.concept_id}, settings=settings,
                    cache=cache, exposures=exposures)
        if nxt.question_id or spacing_hold:
            why = (f" The next unseen item for {decision.concept_id} is kept for a later sitting (mastery policy "
                   f"v{mastery.load_policy()['policy_version']}: "
                   "two different questions must be first answered at least "
                   f"{mastery.load_policy()['demonstrated_min_spacing_hours']} h apart)" if spacing_hold
                   and not (choice.concept_id != decision.concept_id or not choice.unseen or stalled_advance)
                   else f" No unseen {decision.difficulty} item left for {decision.concept_id}")
            return record, Step(nxt.kind, nxt.question_id, nxt.concept_id, nxt.difficulty, nxt.source,
                                decision.to_dict(), None, told + why + "; next concept chosen by domain balance. "
                                + nxt.explanation)
    kind = "teach" if decision.teach and choice.question_id else ("question" if choice.question_id else
                                                                  "next_concept" if choice.source == "next_concept" else "none")
    lesson = lesson_for(decision.concept_id, concepts) if decision.teach else None
    explanation = told + f" Source: {choice.source} — {choice.reason}"
    if generation_request:
        explanation += " (generation was requested; an offline fallback was served meanwhile)"
    if kind == "none":
        nxt = start(questions, after, pbq_history, now, objective, exclude={question.concept_id}, settings=settings,
                    cache=cache, exposures=exposures)
        explanation += " Moving to another concept."
        if lesson and lesson.get("available"):  # the next step is about another concept: point at the lesson instead
            explanation += (f" Revisit the lesson for {decision.concept_id}"
                            + (f" (section: {lesson['section_title']})" if lesson.get("section_title") else "") + ".")
        return record, Step(nxt.kind, nxt.question_id, nxt.concept_id, nxt.difficulty, nxt.source, decision.to_dict(),
                            None, explanation + " " + nxt.explanation)
    source = choice.to_dict()
    if generation_request:
        source["generation_request"] = generation_request
    return record, Step(kind, choice.question_id, choice.concept_id, choice.difficulty, source,
                        decision.to_dict(), lesson, explanation)


def after_pbq(pbq_item, result, questions, history, pbq_history=(), now=None, settings=None, exposures=None) -> Step:
    """Remediate the weakest concept a PBQ exposed (task-level mapping); otherwise continue normally. `exposures`
    (round 11, U8/X8): the page's exposure map, so the spacing hold and sourcing see the same showings (ledger, mocks)
    as every other selection path."""
    now = now or datetime.now(timezone.utc)
    history = _usable(history)
    record = {"pbq_id": pbq_item["pbq_id"], "concept_ids": pbq_item["concept_ids"], "fraction": result["fraction"],
              "task_scores": {k: [v["score"], v["max"]] for k, v in result["tasks"].items()}}
    from security_plus_engine import pbq as pbq_engine
    record["item_results"] = pbq_engine.subitem_results(pbq_item, result)
    fractions = mastery.pbq_concept_fractions(record, mastery.load_subskills(), mastery.load_subitem_map(), pbq_item)
    weak = sorted((f, cid) for cid, f in fractions.items() if f is not None and f < mastery.load_policy()["pbq_demonstrated_fraction"])
    if not weak:
        return Step("next_concept", None, None, None, None, None, None,
                    f"{pbq_item['pbq_id']}: every mapped skill at or above the demonstrated fraction; continue")
    choice = None
    held = _spacing_holds(questions, history, now, exposures)
    by_qid = {q.question_id: q for q in questions}
    for frac, cid in weak:  # weakest first; fall through to the next weak concept if one has no question
        tier = "easy" if frac < 0.5 else "medium"
        choice = sourcing.choose(_Pick(cid, tier, new_scenario=True, action="teach"), questions, history, now, settings,
                                 exposures=exposures)
        if choice.question_id and choice.unseen and choice.question_id in by_qid and held(by_qid[choice.question_id]):
            continue  # CX-2: never serve a held item, remediation included
        if choice.question_id:
            break
    else:
        frac, cid = weak[0]  # nothing available: report the weakest concept, not the last one tried
        tier = "easy" if frac < 0.5 else "medium"
        choice = sourcing.choose(_Pick(cid, tier, new_scenario=True, action="teach"), questions, history, now, settings,
                                 exposures=exposures)
        if choice.question_id and choice.unseen and choice.question_id in by_qid and held(by_qid[choice.question_id]):
            choice = sourcing.SourceChoice("none", None, cid, tier, False, "the only suitable item is held for a "
                                           "later sitting (mastery spacing rule); teach the lesson now")
    lesson = lesson_for(cid, blueprint_concepts())
    tasks = [t for t, cs in mastery.load_subskills().get(pbq_item["pbq_id"], {}).items() if cid in cs]
    return Step("teach" if choice.question_id else "none", choice.question_id, choice.concept_id, choice.difficulty,
                choice.to_dict(), {"action": "pbq_remediation", "concept_id": cid, "fraction": round(frac, 2)}, lesson,
                f"{pbq_item['pbq_id']}: weakest skill {cid} scored {frac:.0%} on tasks {', '.join(tasks)}; teach it, then "
                f"a {tier} question: {choice.reason}")
