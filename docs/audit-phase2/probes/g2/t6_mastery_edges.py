from common import *
from collections import defaultdict
V = lambda q: (q.content_review or {}).get("status") in sourcing.VALIDATED
byc = defaultdict(list)
for q in QUESTIONS:
    if q.purpose == "assessment" and V(q): byc[q.concept_id].append(q)
cid = next(c for c, qs in sorted(byc.items()) if sum(q.difficulty=="medium" and q.question_type=="scenario" for q in qs) >= 3)
m = [q for q in byc[cid] if q.difficulty=="medium" and q.question_type=="scenario"]
D = lambda d, h=0: START + timedelta(days=d, hours=h)
lvl = lambda h, now, dim="application": mastery.concept_mastery(QUESTIONS, h, (), now)[cid][dim]["level"]
h = [rec(m[0], True, "sure", D(0)), rec(m[1], True, "sure", D(0, 11.9))]
print("spacing 11.9h ->", lvl(h, D(1)))
h = [rec(m[0], True, "sure", D(0)), rec(m[1], True, "sure", D(0, 12))]
print("spacing 12h ->", lvl(h, D(1)), "| day 45.4 ->", lvl(h, D(45, 12)), "| day 45.6 ->", lvl(h, D(45, 14)))
print("unsure-correct after at_risk (day 50) ->", lvl(h + [rec(m[2], True, "unsure", D(50))], D(50, 1)))
print("new sure-correct after at_risk (day 50) ->", lvl(h + [rec(m[2], True, "sure", D(50))], D(50, 1)))
print("miss after demonstrated ->", lvl(h + [rec(m[2], False, "sure", D(1))], D(1, 1)))
print("same-question repeat supplies spread (m0 at 0h and 12h, m1 at 1h) ->",
      lvl([rec(m[0], True, "sure", D(0)), rec(m[1], True, "sure", D(0, 1)), rec(m[0], True, "sure", D(0, 12))], D(1)))
print("same timestamp miss as latest strong ->", lvl(h + [rec(m[2], False, "sure", D(0, 12))], D(1)))
# retention gap
ret = lambda h, now: mastery.concept_mastery(QUESTIONS, h, (), now)[cid]["retention"]["level"]
base = [rec(m[0], True, "sure", D(0))]
print("retention: sure-correct at 6.99d ->", ret(base + [rec(m[0], True, "sure", D(6, 23.9))], D(8)),
      "| at 7d ->", ret(base + [rec(m[0], True, "sure", D(7))], D(8)), "| guess-correct at 8d ->", ret(base + [rec(m[1], True, "guess", D(8))], D(9)))
print("retention: miss at day 8 after retention demonstrated ->", ret(base + [rec(m[0], True, "sure", D(7)), rec(m[1], False, "sure", D(8))], D(9)))
print("retention: miss at day 3 (before gap) after demonstrated retention? ->", ret(base + [rec(m[0], True, "sure", D(7)), rec(m[1], False, "unsure", D(3))], D(9)))
# calibration
cal = lambda h: mastery.concept_mastery(QUESTIONS, h, (), D(30))[cid]["calibration"]
print("calibration 2 right 1 wrong sure ->", cal([rec(m[0], True, "sure", D(0)), rec(m[1], True, "sure", D(1)), rec(m[2], False, "sure", D(2))])["level"])
print("calibration 3 sure right + 3 unsure right ->", cal([rec(m[i%3], True, "sure", D(i)) for i in range(3)] + [rec(m[i%3], True, "unsure", D(i+5)) for i in range(3)])["level"])
print("calibration 0 sure, 3 guess right ->", cal([rec(m[i%3], True, "guess", D(i)) for i in range(3)])["level"])
print("calibration 3 sure right + 2 sure wrong (40%) ->", cal([rec(m[i%3], True, "sure", D(i)) for i in range(3)] + [rec(m[0], False, "sure", D(9)), rec(m[1], False, "sure", D(10))])["level"])
# misconception signals
sig = lambda h: mastery.concept_mastery(QUESTIONS, h, (), D(30))[cid]["misconception_signals"]
print("same wrong option twice ->", sig([rec(m[0], False, "unsure", D(0)), rec(m[0], False, "unsure", D(1))]))
print("...then correct ->", sig([rec(m[0], False, "unsure", D(0)), rec(m[0], False, "unsure", D(1)), rec(m[0], True, "unsure", D(2))]))
print("single wrong ->", sig([rec(m[0], False, "sure", D(0))]))
print("2 sure-wrong then both corrected later (signal persists?) ->", sig([rec(m[0], False, "sure", D(0)), rec(m[1], False, "sure", D(1)), rec(m[0], True, "sure", D(2)), rec(m[1], True, "sure", D(3))]))
