import sys, time
from common import *
days, per_day = int(sys.argv[1]), int(sys.argv[2])
obj = None if sys.argv[3] == "all" else sys.argv[3]
t0 = time.time()
h, out, end = drive(lambda q, i: (True, "sure"), days * per_day, START, objective=obj, minutes=20, day_hours=per_day)
served = [o for o in out if "q" in o]
print("secs", round(time.time()-t0), "steps", len(out), "kinds", Counter(o["kind"] for o in out))
byday = Counter((o["t"].date(), o["kind"]) for o in served)
print("reviews per day:", [byday[(d, "review")] for d in sorted({o["t"].date() for o in served})])
rev = [o for o in served if o["kind"] == "review"]
print("distinct reviewed qids", len({o["q"] for o in rev}), "distinct reviewed concepts", len({o["cid"] for o in rev}))
pool = [q for q in QUESTIONS if q.purpose=="assessment" and (q.content_review or {}).get("status") in sourcing.VALIDATED and (obj is None or q.objective_id==obj)]
due = learning.due_question_ids(pool, h, end)
st = learning.learning_state(h, {q.concept_id for q in pool}, end)
overdue = sorted(((end - st[BY[d].concept_id]["questions"][d]["due"]).days for d in due), reverse=True)
print("due backlog at end", len(due), "max overdue days", overdue[:1], "median", overdue[len(overdue)//2] if overdue else None)
m = mastery.concept_mastery(QUESTIONS, h, (), end)
print("concepts with evidence", len(m), "stages", Counter(v["stage"] for v in m.values()))
print("retention levels", Counter(v["retention"]["level"] for v in m.values()))
demo = [c for c, v in m.items() if v["stage"]]
never_rev = [c for c in demo if c not in {o["cid"] for o in rev}]
print("demonstrated concepts never reviewed:", len(never_rev), "/", len(demo))
first = {}
for o in served: first.setdefault(o["cid"], o["t"])
print("concepts first seen per day:", Counter(t.date().isoformat() for t in first.values()).most_common()[:days])
rr = readiness.readiness(QUESTIONS, h, [], [], WEIGHTS, end)
print("readiness", rr["verdict"], [(g["gate"], g["met"]) for g in rr["gates"]], "retained", rr["mcq"].get("retained"))
print("domains touched", Counter(BY[o["q"]].domain for o in served))
