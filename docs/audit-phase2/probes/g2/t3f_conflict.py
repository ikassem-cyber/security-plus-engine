from common import *
from security_plus_engine import pbq as P
V = lambda q: sourcing._status(q) in sourcing.VALIDATED
pb = {p["pbq_id"]: p for p in P.load_pbqs()}
subs = mastery.load_subskills()
cid = "4.5-C02"
qs = [q for q in QUESTIONS if q.concept_id == cid and q.purpose == "assessment" and V(q)]
print(cid, [(q.question_id, q.difficulty, q.question_type) for q in qs], "PBQ-0001 map", subs["PBQ-0001"])
D = lambda d, h=0: START + timedelta(days=d, hours=h)
med = [q for q in qs if q.difficulty == "medium"]; hard = [q for q in qs if q.difficulty == "hard"]
strong_mcq = [rec(med[0], True, "sure", D(0)), rec(med[1], True, "sure", D(0, 13))] + ([rec(hard[0], True, "sure", D(1))] if hard else [])
def prec(frac, conf, t, ts=None):
    return {"record_type": "pbq_attempt", "pbq_id": "PBQ-0001", "concept_ids": pb["PBQ-0001"]["concept_ids"], "fraction": frac,
            "confidence": conf, "mode": "practice", "timestamp": t.isoformat(), "task_scores": ts or {}}
weak_pbq = [prec(0.1, "sure", D(2), {"T1": [0, 4, "x"], "T2": [1, 6, "x"]})]
m = mastery.concept_mastery(QUESTIONS, strong_mcq, weak_pbq, D(3))[cid]
print("A strong MCQ + failed PBQ:", {d: m[d]["level"] for d in mastery.DIMENSIONS}, "stage", m["stage"], "gaps", m["gaps_below_stage"])
print("   explanation:", m["explanation"])
step = S.start(QUESTIONS, strong_mcq, weak_pbq, D(3), objective="4.5")
print("   start(objective=4.5) picks:", step.concept_id, "|", step.explanation[:120])
ap_ = S.after_pbq(pb["PBQ-0001"], {"fraction": 0.1, "tasks": {"T1": {"score": 0, "max": 4}, "T2": {"score": 1, "max": 6}}}, QUESTIONS, strong_mcq, weak_pbq, D(3))
print("   after_pbq:", ap_.kind, ap_.concept_id, ap_.difficulty, ap_.decision)
weak_mcq = [rec(med[0], False, "sure", D(0)), rec(med[1], False, "unsure", D(0, 13))]
strong_pbq = [prec(1.0, "sure", D(1), {"T1": [4, 4, "x"], "T2": [6, 6, "x"]})]
m = mastery.concept_mastery(QUESTIONS, weak_mcq, strong_pbq, D(3))[cid]
print("B failed MCQ + strong PBQ:", {d: m[d]["level"] for d in mastery.DIMENSIONS}, "stage", m["stage"])
print("   explanation:", m["explanation"])
r = readiness.readiness(QUESTIONS, strong_mcq, weak_pbq, [], WEIGHTS, D(3))
print("   readiness pbq gate:", [g for g in r["gates"] if g["gate"] == "pbq"][0]["detail"])
# PBQ repeats: first 0.2 then 1.0x3; mastery pbq level
rep = [prec(0.2, "sure", D(1)), prec(1.0, "sure", D(2)), prec(1.0, "sure", D(3))]
print("C PBQ repeat after failing first:", mastery.concept_mastery(QUESTIONS, [], rep, D(4))[cid]["pbq"]["level"])
# PBQ guessed 1.0 first attempt
print("D PBQ guess 1.0 first:", mastery.concept_mastery(QUESTIONS, [], [prec(1.0, "guess", D(1))], D(2))[cid]["pbq"]["level"],
      "| readiness counts it:", readiness.pbq_evidence([prec(1.0, "guess", D(1))], D(2))["first_attempt_mean"])
