from common import *
pool = [q for q in QUESTIONS if q.concept_id == "4.5-C01" and q.purpose == "assessment"]
for q in pool: print(q.question_id, q.difficulty, q.question_type, sourcing._status(q))
q0 = next(q for q in pool if sourcing._tier(q) == "medium")
hist = [rec(q, True, "sure", START - timedelta(hours=1)) for q in pool if sourcing._tier(q) == "hard"]
r, nxt = S.after_answer(q0, q0.correct_answer, "sure", hist, (), START, {"source": {"source": "bank"}}, objective="4.5")
print(nxt.explanation[-600:])
