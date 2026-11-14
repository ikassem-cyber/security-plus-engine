from datetime import datetime, timezone, timedelta
from security_plus_engine import adaptive_session as a, pbq, web_service as ws, mastery
pool = ws.assessment_pool()
now = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
for p in pbq.load_pbqs():
    blank = pbq.grade(p, {})
    s = a.after_pbq(p, blank, [], [], [], now)
    rec = {"pbq_id": p["pbq_id"], "concept_ids": p["concept_ids"], "fraction": blank["fraction"],
           "task_scores": {k: [v["score"], v["max"]] for k, v in blank["tasks"].items()}}
    fr = mastery.pbq_concept_fractions(rec, mastery.load_subskills())
    weakest = sorted((f, c) for c, f in fr.items() if f is not None)[0][1]
    print(p["pbq_id"], s.kind, s.question_id, s.concept_id, "weakest", weakest, "decision", s.decision, s.concept_id == (s.decision or {}).get("concept_id"))
# alternation: build history where file order last = non-review but latest timestamp = review
qs = [q for q in pool if (q.content_review or {}).get("status") in {"independent_agent_reviewed","human_verified"}][:40]
q = qs[0]
def att(qid, cid, t, src, correct=False):
    return {"question_id": qid, "concept_id": cid, "correct": correct, "answer": 1, "confidence": "sure", "timestamp": t.isoformat(), "source": src}
# a missed question 1 day ago -> due; latest timestamped record is a review
h_review_latest = [att(q.question_id, q.concept_id, now - timedelta(minutes=30), "review"), att(qs[1].question_id, qs[1].concept_id, now - timedelta(days=1), "adaptive")]
h_new_latest = [att(qs[1].question_id, qs[1].concept_id, now - timedelta(minutes=30), "adaptive"), att(q.question_id, q.concept_id, now - timedelta(days=1), "review")]
h_future = h_new_latest + [att(qs[2].question_id, qs[2].concept_id, now + timedelta(days=1), "review")]
for name, h in (("review latest (file order non-review last)", h_review_latest), ("new latest (file order review last)", h_new_latest), ("future-stamped review ignored", h_future)):
    s = a.start(pool, h, [], now)
    print(name, "->", s.kind, s.question_id, s.explanation[:70])
