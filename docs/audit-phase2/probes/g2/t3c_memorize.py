from common import *
V = lambda q: (q.content_review or {}).get("status") == "independent_agent_reviewed"
assess = [q for q in QUESTIONS if q.purpose == "assessment" and V(q)]
from collections import defaultdict
byc = defaultdict(list)
for q in assess: byc[q.concept_id].append(q)
# concept with >=2 medium scenario and >=1 hard
cid = next(c for c, qs in sorted(byc.items()) if sum(q.difficulty=="medium" and q.question_type=="scenario" for q in qs) >= 2
           and any(q.difficulty=="hard" for q in qs))
med = [q for q in byc[cid] if q.difficulty=="medium" and q.question_type=="scenario"][:2]
hard = [q for q in byc[cid] if q.difficulty=="hard"][0]
print("concept", cid, "pool size", len(byc[cid]), [q.question_id for q in med], hard.question_id)
D = lambda d, h=9: START + timedelta(days=d, hours=h-9)
h = [rec(med[0], False, "sure", D(0)), rec(med[1], False, "sure", D(0, 10)), rec(hard, False, "unsure", D(0, 11)),
     rec(med[0], True, "sure", D(1)), rec(med[1], True, "sure", D(1, 10)), rec(hard, True, "sure", D(1, 11)),
     rec(med[0], True, "sure", D(8)), rec(hard, True, "sure", D(8, 10))]
m = mastery.concept_mastery(QUESTIONS, h, (), D(9))[cid]
print("C1 memorizer (first attempts all wrong; same 3 items repeated):")
for d in mastery.DIMENSIONS: print("  ", d, m[d]["level"])
print("   stage", m["stage"], "signals", m["misconception_signals"])
ls = learning.learning_state(h, {cid}, D(9))[cid]
print("   learning_state status", ls["status"], ls["distinct_sure_correct"])
# C2: one hard question only, repeated: wrong guess day0, sure-correct day1, sure-correct day8
h2 = [rec(hard, False, "guess", D(0)), rec(hard, True, "sure", D(0, 9.5)), rec(hard, True, "sure", D(8))]
m2 = mastery.concept_mastery(QUESTIONS, h2, (), D(9))[cid]
print("C2 single hard item x3:", {d: m2[d]["level"] for d in mastery.DIMENSIONS}, "stage", m2["stage"])
# C3: readiness: 200 distinct validated items, first attempt WRONG (unsure), each repeated sure-correct twice, 8 and 16 days later
import random
rng = random.Random(1)
pick = []
for dom, n in [("1.0", 30), ("2.0", 50), ("3.0", 40), ("4.0", 50), ("5.0", 40)]:
    pick += rng.sample([q for q in assess if q.domain == dom], n)
h3 = []
for k, q in enumerate(pick):
    h3.append(rec(q, False, "unsure", D(0) + timedelta(minutes=k)))
    h3.append(rec(q, True, "sure", D(8) + timedelta(minutes=k)))
    h3.append(rec(q, True, "sure", D(16) + timedelta(minutes=k)))
r = readiness.readiness(QUESTIONS, h3, [], [], WEIGHTS, D(17))
print("C3 readiness memorizer verdict", r["verdict"])
for g in r["gates"]: print("   ", g["gate"], g["met"], g["detail"])
print("   unseen", r["mcq"]["unseen"], "repeated", r["mcq"]["repeated"], "retained", r["mcq"]["retained"], "concepts_supported", r["concepts_supported"])
ms = mastery.concept_mastery(QUESTIONS, h3, (), D(17))
print("   mastery stages", Counter(v["stage"] for v in ms.values()), "retention levels", Counter(v["retention"]["level"] for v in ms.values()))
