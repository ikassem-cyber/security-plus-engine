import sys
from common import *
mode = sys.argv[1]
if mode == "weak11":   # weak on objective 1.1 (first in ID order), strong elsewhere
    behave = lambda q, i: (False, "unsure") if q.objective_id == "1.1" else (True, "sure")
elif mode == "atrisk":  # demonstrates 1.1-C01..C03 day 1, then always wrong (sure) on them, strong elsewhere
    def behave(q, i):
        if q.concept_id in {"1.1-C01","1.1-C02","1.1-C03"}:
            return (i < 40, "sure")
        return (True, "sure")
h, out, end = drive(behave, 200, START, objective=None, minutes=20, day_hours=int(sys.argv[2]) if len(sys.argv)>2 else None)
served = [o for o in out if "q" in o]
print(mode, "steps", len(out), "kinds", Counter(o["kind"] for o in out))
print("objectives:", Counter(o["obj"] for o in served).most_common(8))
c = Counter(o["cid"] for o in served)
print("distinct concepts", len(c), "top:", c.most_common(6))
w = [o for o in served if o["obj"] == "1.1"]
print("share on 1.1:", len(w), "/", len(served))
print("actions on 1.1:", Counter(o["action"] for o in w))
print("sources on 1.1:", Counter(o["src"] for o in w))
print("provisional on 1.1:", sum(1 for r in h if r.get("objective_id")=="1.1" and r.get("provisional")))
best, cur, prev = 0, 0, None
for o in served:
    cur = cur + 1 if o["cid"] == prev else 1; prev = o["cid"]; best = max(best, cur)
print("longest same-concept run:", best)
print("seq:", " ".join(o["cid"].split("-")[1] if o["obj"]=="1.1" else "." for o in served[:120]))
