import random, json
from common import *
from security_plus_engine import pbq as P, mock_exam as M
V = lambda q: (q.content_review or {}).get("status") in sourcing.VALIDATED
assess = [q for q in QUESTIONS if q.purpose == "assessment" and V(q)]
rng = random.Random(4)
D = lambda d, m=0: START + timedelta(days=d, minutes=m)
pick = []
for dom, n in [("1.0", 18), ("2.0", 33), ("3.0", 27), ("4.0", 42), ("5.0", 30)]:
    pick += rng.sample([q for q in assess if q.domain == dom and q.question_type == "scenario"], n)
print("unseen items", len(pick))
def base_history(first_conf="guess"):
    h = []
    for k, q in enumerate(pick):
        h.append(rec(q, k % 5 != 0 or k % 50 == 0 and False, first_conf, D(0, k)))   # 80% correct first attempt
    for k, q in enumerate(pick[:30]):   # 30 repeats of the SAME items after 8 days, sure+correct
        h.append(rec(q, True, "sure", D(8, k)))
    return h
pbqs = {p["pbq_id"]: p for p in P.load_pbqs()}
def pbq_rec(pid, frac, conf, t):
    return {"record_type": "pbq_attempt", "pbq_id": pid, "concept_ids": pbqs[pid]["concept_ids"], "fraction": frac,
            "confidence": conf, "mode": "practice", "timestamp": t.isoformat(), "task_scores": {}}
pbqh = [pbq_rec(pid, 0.72, "guess", D(9, i)) for i, pid in enumerate(sorted(pbqs)[:5])]
prof = M.load_profile()
def mock(day, size, seed, frac_correct=1.0):
    validated = assess
    form = M.assemble_form(validated, list(pbqs.values()), [], [], prof, seed, total_items=size, pbq_count=0)
    s = M.MockExamSession(form, D(day))
    for i, it in enumerate(form["items"]):
        s.go(i)
        if it["kind"] == "mcq":
            q = BY[it["id"]]; s.answer(q.correct_answer if rng.random() < frac_correct else q.correct_answer % 4 + 1, D(day, 1), "guess")
        else:
            p = pbqs[it["id"]]
            # answer from key
            s.answer(P_key(p), D(day, 1), "guess")
    s.submit(D(day, 5))
    return M.mock_record(M.score_session(s, BY, pbqs, prof))
def P_key(p):
    resp = {}
    for t in p["tasks"]:
        resp[t["task_id"]] = t.get("answer") if "answer" in t else t.get("key")
    return resp
h = base_history("guess")
m1, m2 = mock(10, 10, 1), mock(11, 10, 2)
print("mock sizes", m1["overall"], m2["overall"], "unseen", m1["unseen"]["percent"], m2["unseen"]["percent"])
r = readiness.readiness(QUESTIONS, h, pbqh, [m1, m2], WEIGHTS, D(12))
print("SCENARIO A (all first attempts 'guess', 30 same-item sure repeats, 5 guessed PBQs @72%, two 10-item mocks all guessed):")
print("  verdict:", r["verdict"])
for g in r["gates"]: print("   ", g["gate"], g["met"], "|", g["detail"])
print("  calibration buckets", r["mcq"]["calibration"], "correct_but_not_sure", r["mcq"]["correct_but_not_sure"], "concepts_supported", r["concepts_supported"])
ms = mastery.concept_mastery(QUESTIONS, h, pbqh, D(12))
print("  mastery stages", Counter(v["stage"] for v in ms.values()), "pbq levels", Counter(v["pbq"]["level"] for v in ms.values()))
# Scenario B: same-day loophole: one old failing mock day 1, two passing mocks same day 11
mfail = mock(3, 10, 3, frac_correct=0.0)
m3, m4 = mock(11, 10, 4), mock(11, 10, 5)
m4["submitted_at"] = (D(11, 30)).isoformat()
rb = readiness.readiness(QUESTIONS, h, pbqh, [mfail, m3, m4], WEIGHTS, D(12))
print("SCENARIO B (old failing mock day 3 + two passing mocks same day 11): mock gate",
      [g for g in rb["gates"] if g["gate"]=="mock_exams"][0], "verdict", rb["verdict"])
# Scenario C: PBQ repeats - first attempt 0.2 then 1.0 repeated
pbqc = [pbq_rec("PBQ-0001", 0.2, "sure", D(1)), pbq_rec("PBQ-0001", 1.0, "sure", D(2)), pbq_rec("PBQ-0001", 1.0, "sure", D(3))]
print("SCENARIO C pbq repeats readiness", readiness.pbq_evidence(pbqc, D(4)))
mc = mastery.concept_mastery(QUESTIONS, [], pbqc, D(4))
print("  mastery pbq levels", {c: v["pbq"]["level"] for c, v in mc.items()})
# Scenario D: provisional + draft + G- ids
draft = next(q for q in QUESTIONS if q.purpose=="assessment" and not V(q))
hard = next(q for q in assess if q.difficulty=="hard")
hd = [rec(draft, True, "sure", D(0)), rec(hard, True, "sure", D(0,1), provisional=True)]
g = {**rec(hard, True, "sure", D(0,2)), "question_id": "G-abcdef123456"}
hd.append(g)
md = mastery.concept_mastery(QUESTIONS, hd, (), D(1))
print("SCENARIO D draft/provisional/G-: mastery entries", {c: v["stage"] for c, v in md.items()},
      "readiness unseen", readiness.mcq_evidence(QUESTIONS, hd, D(1)).get("unseen"),
      "learning_state", list(learning.learning_state(hd, {q.concept_id for q in QUESTIONS}, D(1))))
