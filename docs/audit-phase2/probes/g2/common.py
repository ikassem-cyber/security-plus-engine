from datetime import datetime, timedelta, timezone
from collections import Counter
from security_plus_engine.main import QUESTIONS
from security_plus_engine import adaptive_session as S, mastery, readiness, learning, sourcing, history as hist
START = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)
WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}
BY = {q.question_id: q for q in QUESTIONS}
def rec(q, correct, conf, t, **extra):
    ans = q.correct_answer if correct else q.correct_answer % 4 + 1
    r = hist.create_attempt_record(q, ans, correct, conf, extras=extra or None, timestamp=t.isoformat())
    return r
def drive(behave, steps, now, objective=None, questions=QUESTIONS, minutes=20, history=None, day_hours=None, trace_cb=None):
    """behave(q, i) -> (correct, conf). day_hours: (steps_per_day) to jump to next day."""
    h = list(history or [])
    step = S.start(questions, h, (), now, objective)
    out = []
    for i in range(steps):
        if day_hours and i and i % day_hours == 0:
            now = now.replace(hour=9) + timedelta(days=1)
            step = S.start(questions, h, (), now, objective)
        if not step.question_id:
            out.append({"i": i, "kind": step.kind, "expl": step.explanation}); 
            step = S.start(questions, h, (), now + timedelta(minutes=1), objective); now += timedelta(minutes=minutes)
            if not step.question_id: break
            continue
        q = BY.get(step.question_id) or next(x for x in questions if x.question_id == step.question_id)
        c, conf = behave(q, i)
        r, nxt = S.after_answer(q, q.correct_answer if c else q.correct_answer % 4 + 1, conf, h, (), now, step.to_dict(),
                                objective=objective, questions=questions)
        out.append({"i": i, "t": now, "kind": step.kind, "q": q.question_id, "cid": q.concept_id, "obj": q.objective_id,
                    "diff": q.difficulty, "correct": c, "conf": conf, "src": (step.source or {}).get("source"),
                    "action": r["adaptive_decision"]["action"], "mods": r["adaptive_decision"]["modifiers"],
                    "next_kind": nxt.kind})
        h.append(r); now += timedelta(minutes=minutes); step = nxt
    return h, out, now
