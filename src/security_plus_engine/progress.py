"""Learner progress report: covered, weak and untested objectives.

Read-only: history is replayed in memory and never written. Statuses are a policy-v1
study heuristic built on the same evidence rules as spaced review (`learning.py`); they
are not an exam-readiness estimate or a pass prediction.

Objective status (first matching rule wins):
  weak          - some concept's latest answer (per question) was wrong, or correct but guessed
  no_questions  - the bank has no assessment questions for the objective (content gap)
  not_started   - questions exist but none has been answered
  supported     - every concept that has questions shows policy-v1 "supported" evidence
  learning      - otherwise (answered, no current weakness, evidence still building)

"Latest" follows the time order of the ACCEPTED records (round 14: rejected records are reported apart). Knowledge
checks are lesson material and are excluded, exactly as in quizzes and review.
"""
from datetime import datetime, timezone

from security_plus_engine.history import clean_history
from security_plus_engine.learning import canonical_attempts, learning_state, schedulable_questions, \
    unreviewed_question_ids, utc_time

STATUS_TEXT = {
    "weak": "weak",
    "learning": "learning",
    "supported": "supported",
    "not_started": "not started",
    "no_questions": "untested (no questions yet)",
}
CONFIDENCES = ("sure", "unsure", "guess")


def _concept_stats(history, valid, now, compatibility):
    stats = {}
    for _, cid, attempt in canonical_attempts(history, valid, compatibility):
        stamp = utc_time(attempt.get("timestamp"))
        if stamp is not None and stamp > now:
            continue  # clock skew: a future record is not yet evidence
        correct = attempt.get("correct") is True
        confidence = attempt.get("confidence") if attempt.get("confidence") in CONFIDENCES else None
        s = stats.setdefault(cid, {"attempts": 0, "correct": 0, "sure_wrong": 0, "latest": {},
                                   "confidence": {c: [0, 0] for c in CONFIDENCES}})
        s["attempts"] += 1
        s["correct"] += correct
        if confidence:
            s["confidence"][confidence][0] += correct
            s["confidence"][confidence][1] += 1
        if confidence == "sure" and not correct:
            s["sure_wrong"] += 1
        if isinstance(attempt.get("question_id"), str):
            s["latest"][attempt["question_id"]] = (correct, confidence)
    for s in stats.values():
        weak = [qid for qid, (ok, conf) in s["latest"].items() if not ok or conf == "guess"]
        s["weak_questions"] = sorted(weak)
        # A sure answer that is currently wrong is the strongest misconception signal.
        s["misconception"] = any(not ok and conf == "sure" for ok, conf in s["latest"].values())
    return stats


def build_report(questions, history, blueprint, now=None, compatibility=None, lesson_ids=(), *, context):
    """Return a dict describing every blueprint objective plus overall totals. `context` (CDX3, REQUIRED): an
    evidence.EvidenceContext with study, PBQ, mock and exposure-ledger history; "supported" counts only answers the
    shared rule accepts."""
    from security_plus_engine import evidence as shared
    context = shared.require_context(context, "progress.build_report")
    now = now or context.now
    if now.tzinfo is None:
        raise ValueError("Report time must be timezone-aware.")
    pool = [q for q in questions if getattr(q, "purpose", "assessment") != "knowledge_check"]
    # final-run LT-02: knowledge checks are lesson material and are excluded, as in quizzes (legacy or hand-edited
    # rows on a knowledge-check ID never count as attempts, weakness or evidence).
    checks = {q.question_id for q in questions if getattr(q, "purpose", "assessment") == "knowledge_check"}
    history = clean_history(a for a in history if not (isinstance(a, dict) and isinstance(a.get("question_id"), str)
                                                       and a["question_id"] in checks))  # FV-02
    # round 14 (B3, N1; owner OQ-2 applied by the coordinator, reversible): the practice figures count only the
    # records the shared ingest step ACCEPTS; rejected records are reported separately ("rejected_rows")
    for a in history:  # a non-object row is a malformed FILE (callers report it; nothing is changed)
        if not isinstance(a, dict):
            raise AttributeError(f"history row is not an object: {type(a).__name__}")
    rejected_rows = context.rejected_count(history, compatibility=compatibility)
    history = context.accept(history, compatibility=compatibility)
    owner = {cid: oid for oid, objective in blueprint.items() for cid in objective["concepts"]}
    valid = set(owner)
    bank = {}
    for q in pool:
        if q.concept_id in owner:
            bank.setdefault(owner[q.concept_id], {}).setdefault(q.concept_id, []).append(q.question_id)
    stats = _concept_stats(history, valid, now, compatibility)
    # CDX1/CDX3: "supported" counts only answers the shared evidence.attempt_verdict accepts, judged against the
    # context's full exposure (study, PBQ, mock, ledger); every attempt still shapes the review schedule.
    evidence = learning_state(history, valid, now, compatibility, unreviewed_ids=unreviewed_question_ids(questions),
                              context=context)
    # FV-01 / O-3: only reviewed, non-retired items are ever listed as due (learning.schedulable_questions).
    in_bank = {q.question_id for q in schedulable_questions(pool)}

    objectives, weak_concepts = [], []
    for oid, objective in blueprint.items():
        with_questions = bank.get(oid, {})
        concepts = [cid for cid in objective["concepts"] if cid in stats]
        attempts = sum(stats[c]["attempts"] for c in concepts)
        correct = sum(stats[c]["correct"] for c in concepts)
        weak = [c for c in concepts if stats[c]["weak_questions"]]
        supported = [c for c in with_questions if evidence.get(c, {}).get("status") == "supported"]
        due = sorted(qid for c in objective["concepts"] for qid, q in evidence.get(c, {}).get("questions", {}).items()
                     if q["due"] <= now and qid in in_bank)
        if weak:
            status = "weak"
        elif not with_questions:
            status = "no_questions"
        elif not attempts:
            status = "not_started"
        elif len(supported) == len(with_questions):
            status = "supported"
        else:
            status = "learning"
        objectives.append({
            "objective_id": oid,
            "domain": objective["domain"],
            "title": objective["title"],
            "status": status,
            "concepts": len(objective["concepts"]),
            "concepts_with_questions": len(with_questions),
            "questions": sum(len(ids) for ids in with_questions.values()),
            "concepts_attempted": len(concepts),
            "concepts_unanswered": len([c for c in with_questions if c not in stats]),
            "attempts": attempts,
            "correct": correct,
            "accuracy": correct / attempts * 100 if attempts else None,
            "weak_concepts": weak,
            "supported_concepts": len(supported),
            "due": due,
            "sure_wrong": sum(stats[c]["sure_wrong"] for c in concepts),
            "has_lesson": oid in lesson_ids,
        })
        for cid in weak:
            s = stats[cid]
            weak_concepts.append({
                "concept_id": cid, "objective_id": oid, "name": objective["concepts"][cid],
                "attempts": s["attempts"], "correct": s["correct"],
                "weak_questions": s["weak_questions"], "misconception": s["misconception"],
            })
    weak_concepts.sort(key=lambda c: (not c["misconception"], c["correct"] / c["attempts"], -c["attempts"], c["concept_id"]))
    calibration = {c: [sum(s["confidence"][c][i] for s in stats.values()) for i in (0, 1)] for c in CONFIDENCES}
    return {"now": now, "objectives": objectives, "weak_concepts": weak_concepts, "calibration": calibration,
            "attempts": sum(s["attempts"] for s in stats.values()),
            "rejected_rows": rejected_rows}  # round 14 (OQ-2): reported apart, never counted as practice


def next_steps(report, limit=5):
    """Ordered, concrete CLI suggestions derived only from the report."""
    steps = []
    due = sum(len(o["due"]) for o in report["objectives"])
    if due:
        steps.append(f"Review {due} due item(s), weakest first: --review")
    weak = sorted((o for o in report["objectives"] if o["status"] == "weak"),
                  key=lambda o: (-len(o["weak_concepts"]), o["accuracy"] if o["accuracy"] is not None else 0))
    for o in weak:
        lesson = f"reread --lesson {o['objective_id']}, then " if o["has_lesson"] else ""
        steps.append(f"Objective {o['objective_id']} is weak ({len(o['weak_concepts'])} concept(s)): "
                     f"{lesson}--objective {o['objective_id']} --adaptive")
    for o in report["objectives"]:
        if o["status"] == "learning" and o["concepts_unanswered"]:
            steps.append(f"Objective {o['objective_id']}: {o['concepts_unanswered']} concept(s) with questions "
                         f"not yet answered: --objective {o['objective_id']} --adaptive")
    for o in report["objectives"]:
        if o["status"] == "not_started":
            how = f"--study {o['objective_id']}" if o["has_lesson"] else f"--objective {o['objective_id']} --adaptive"
            steps.append(f"Start objective {o['objective_id']} ({o['questions']} question(s)): {how}")
    return steps[:limit]


def _pct(correct, total):
    return f"{correct}/{total} ({correct / total * 100:.0f}%)" if total else "none"


def render_report(report):
    objectives = report["objectives"]
    counts = {key: sum(o["status"] == key for o in objectives) for key in STATUS_TEXT}
    lines = [
        "=== Study progress (policy v1 heuristic; not an exam-readiness estimate) ===",
        f"Answered: {report['attempts']} assessment attempt(s). Objectives: "
        + ", ".join(f"{counts[k]} {STATUS_TEXT[k]}" for k in STATUS_TEXT) + ".",
    ]
    cal = report["calibration"]
    lines.append(f"Confidence check - correct when sure: {_pct(*cal['sure'])}; unsure: {_pct(*cal['unsure'])}; "
                 f"guess: {_pct(*cal['guess'])}.")
    if report.get("rejected_rows"):
        lines.append(f"Rejected records (not counted: malformed, contradictory or unidentified): "
                     f"{report['rejected_rows']}.")
    sure_wrong = sum(o["sure_wrong"] for o in objectives)
    if sure_wrong:
        lines.append(f"Sure-but-wrong answers: {sure_wrong}. These suggest misconceptions; reread before retrying.")
    lines += ["", "Obj  Status                       Qs  Answered        Weak  Supported  Due  Lesson"]
    for o in objectives:
        answered = _pct(o["correct"], o["attempts"]) if o["attempts"] else "-"
        supported = f"{o['supported_concepts']}/{o['concepts_with_questions']}" if o["concepts_with_questions"] else "-"
        lines.append(f"{o['objective_id']:<4} {STATUS_TEXT[o['status']]:<28} {o['questions']:>3}  {answered:<15} "
                     f"{len(o['weak_concepts']):>4}  {supported:>9}  {len(o['due']):>3}  {'yes' if o['has_lesson'] else 'no'}")
    lines += ["", "Supported = sure and correct on two different questions at least a day apart (within 30 days).",
              "Concepts without questions cannot be measured here; question coverage is shown by Qs."]
    if report["weak_concepts"]:
        lines += ["", "Weakest concepts (latest answer wrong or guessed):"]
        for c in report["weak_concepts"][:10]:
            flag = "  [sure but wrong: likely misconception]" if c["misconception"] else ""
            lines.append(f"  {c['concept_id']} {c['name']}: {c['correct']}/{c['attempts']} correct; "
                         f"revisit {', '.join(c['weak_questions'])}{flag}")
        if len(report["weak_concepts"]) > 10:
            lines.append(f"  ... and {len(report['weak_concepts']) - 10} more.")
    gaps = [o["objective_id"] for o in objectives if o["status"] == "no_questions"]
    if gaps:
        lines += ["", f"Not yet practicable here ({len(gaps)} objectives, no assessment questions authored): "
                  + ", ".join(gaps) + ". Study these from other sources for now."]
    steps = next_steps(report)
    lines += ["", "Next steps:"] + ([f"  {n}. {s}" for n, s in enumerate(steps, 1)] or
                                    ["  Nothing due or weak. Continue with --study on an objective that has a lesson."])
    return "\n".join(lines)
