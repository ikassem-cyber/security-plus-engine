from common import *
behave = lambda q, i: (False, "unsure") if q.objective_id == "1.1" else (True, "sure")
h, out, end = drive(behave, 200, START, objective=None, minutes=20)
rev = [o for o in out if o.get("kind") == "review"]
print("reviews", len(rev), "distinct review qids", len({o["q"] for o in rev}), Counter(o["q"] for o in rev).most_common(5))
c01 = [o for o in out if o.get("cid") == "1.1-C01"]
print("1.1-C01 serves", len(c01), "distinct qids", len({o["q"] for o in c01}), Counter(o["q"] for o in c01))
pool = [q for q in QUESTIONS if q.purpose=="assessment"]
due = learning.due_question_ids(pool, h, end)
print("due at end:", len(due), "distinct concepts", len({BY[d].concept_id for d in due}))
missed = {r["question_id"] for r in h if not r["correct"]}
print("distinct missed qids", len(missed))
# when was each missed q first missed vs ever reviewed
reviewed = {o["q"] for o in rev}
print("missed items never reviewed:", len(missed - reviewed))
