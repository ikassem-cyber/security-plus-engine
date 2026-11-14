from common import *
V = lambda q: (q.content_review or {}).get("status") in sourcing.VALIDATED
hard = next(q for q in QUESTIONS if q.purpose=="assessment" and V(q) and q.difficulty=="hard")
print("hard item", hard.question_id, hard.concept_id)
step = {"source": {"source": "bank", "provisional": False}}
r, nxt = S.after_answer(hard, hard.correct_answer, "sure", [], (), START, step)
print("FIRST-EVER attempt on concept, hard sure-correct -> decision", r["adaptive_decision"])
print("  explanation:", nxt.decision["explanation"][:260])
# policy says review in 'extended' (14 d); learning policy due:
st = learning.learning_state([r], {hard.concept_id}, START + timedelta(minutes=1))
print("  policy review_in_minutes", nxt.decision["review_in_minutes"], "-> actual learning.py due", st[hard.concept_id]["questions"][hard.question_id]["due"] - START)
# medium sure-correct: policy says long (7 d)
med = next(q for q in QUESTIONS if q.purpose=="assessment" and V(q) and q.difficulty=="medium" and q.concept_id != hard.concept_id)
r2, n2 = S.after_answer(med, med.correct_answer, "sure", [], (), START, step)
st2 = learning.learning_state([r2], {med.concept_id}, START + timedelta(minutes=1))
print("medium sure-correct: decision says review in", n2.decision["review_in_minutes"], "min; learning due in", st2[med.concept_id]["questions"][med.question_id]["due"] - START)
r3, n3 = S.after_answer(med, med.correct_answer, "unsure", [], (), START, step)
st3 = learning.learning_state([r3], {med.concept_id}, START + timedelta(minutes=1))
print("medium unsure-correct: decision says", n3.decision["review_in_minutes"], "min; learning due in", st3[med.concept_id]["questions"][med.question_id]["due"] - START)
r4, n4 = S.after_answer(med, med.correct_answer, "guess", [], (), START, step)
st4 = learning.learning_state([r4], {med.concept_id}, START + timedelta(minutes=1))
print("medium guess-correct: decision says", n4.decision["review_in_minutes"], "min; learning due in", st4[med.concept_id]["questions"][med.question_id]["due"] - START)
