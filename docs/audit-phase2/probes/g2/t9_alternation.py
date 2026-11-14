from common import *
V = lambda q: sourcing._status(q) in sourcing.VALIDATED
qs = [q for q in QUESTIONS if q.objective_id == "4.5" and q.purpose == "assessment" and V(q)]
a, b, c = qs[0], qs[5], qs[10]
T = START
h = [rec(a, False, "unsure", T, source="adaptive"), rec(b, False, "unsure", T + timedelta(minutes=1), source="adaptive")]
now = T + timedelta(hours=1)
s1 = S.start(QUESTIONS, h, (), now, "4.5"); print("1 two due, last not review ->", s1.kind, s1.question_id)
h2 = h + [rec(a, False, "unsure", now, source="review")]
s2 = S.start(QUESTIONS, h2, (), now + timedelta(minutes=1), "4.5"); print("2 last was review ->", s2.kind, s2.question_id, s2.concept_id)
# file order vs timestamp: review record stored first but newest timestamp
h3 = [rec(a, False, "unsure", now + timedelta(minutes=5), source="review")] + h + [rec(c, True, "sure", now, source="adaptive")]
s3 = S.start(QUESTIONS, h3, (), now + timedelta(minutes=6), "4.5"); print("3 newest-by-time is review (stored first) ->", s3.kind)
# future-stamped review ignored
h4 = h + [rec(a, False, "unsure", now + timedelta(days=3), source="review")]
s4 = S.start(QUESTIONS, h4, (), now, "4.5"); print("4 future review ignored ->", s4.kind)
# legacy record without source treated as non-review
h5 = h + [{k: v for k, v in rec(c, True, "sure", now).items() if k != "source"}]
s5 = S.start(QUESTIONS, h5, (), now + timedelta(minutes=1), "4.5"); print("5 legacy record no source ->", s5.kind, s5.question_id)
# Which due item is chosen: bank order, not most-overdue
old = [rec(qs[-1], False, "unsure", T - timedelta(days=30), source="adaptive")]
s6 = S.start(QUESTIONS, old + h, (), now, "4.5")
print("6 item overdue 30 days (bank-last) vs items overdue 1h (bank-first) ->", s6.question_id, "(30-day item is", qs[-1].question_id, ")")
