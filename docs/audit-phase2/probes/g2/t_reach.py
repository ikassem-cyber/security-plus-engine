from common import *
from collections import defaultdict
pol = mastery.load_policy()
V = lambda q: (q.content_review or {}).get("status") in sourcing.VALIDATED
cnt = defaultdict(Counter)
allc = {q.concept_id for q in QUESTIONS if q.purpose=="assessment"}
for q in QUESTIONS:
    if q.purpose=="assessment" and V(q): cnt[q.concept_id][mastery.dimension_for(q, pol)] += 1
need = pol["demonstrated_min_distinct_questions"]
reach = {c: [d for d in mastery.CORE if cnt[c][d] >= need[d]] for c in allc}
print("assessment concepts", len(allc), "with validated items", len(cnt))
print("concepts with NO reachable demonstrated dimension:", sum(1 for c in allc if not reach[c]))
print("highest reachable stage:", Counter((r[-1] if r else None) for r in reach.values()))
print("dimension counts of validated items:", sum((cnt[c] for c in cnt), Counter()))
ex = [c for c in sorted(allc) if not reach[c]][:8]; print("examples", [(c, dict(cnt[c])) for c in ex])
