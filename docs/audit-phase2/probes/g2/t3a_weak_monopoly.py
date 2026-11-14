import time, sys
from common import *
# learner: weak (wrong, unsure) on Domain 3, strong (correct sure) elsewhere
def behave(q, i):
    return (False, "unsure") if q.domain == "3.0" else (True, "sure")
t0 = time.time()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 150
h, out, end = drive(behave, N, START, objective=None, minutes=20)
print("secs", round(time.time()-t0,1), "steps", len(out))
served = [o for o in out if "q" in o]
print("objectives served:", Counter(o["obj"] for o in served).most_common(12))
print("domains served:", Counter(o["q"] and BY[o["q"]].domain for o in served))
print("distinct concepts:", len({o["cid"] for o in served}))
print("top concepts:", Counter(o["cid"] for o in served).most_common(8))
print("step kinds:", Counter(o["kind"] for o in out))
print("actions:", Counter(o["action"] for o in served))
print("sources:", Counter(o["src"] for o in served))
# longest run on one concept
best, cur, prev = 0, 0, None
for o in served:
    cur = cur + 1 if o["cid"] == prev else 1; prev = o["cid"]; best = max(best, cur)
print("longest consecutive same-concept run:", best)
print("first 40 concepts:", [o["cid"] for o in served[:40]])
