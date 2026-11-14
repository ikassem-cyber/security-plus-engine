"""Old-format history records through every Phase 1 consumer."""
import json
from datetime import datetime, timezone, timedelta
from security_plus_engine import mastery, readiness, learning, progress, adaptive_session, curriculum, sourcing, coverage
from security_plus_engine.main import QUESTIONS, get_adaptive_question_order
from security_plus_engine.mock_exam import load_profile
now = datetime(2026, 11, 7, tzinfo=timezone.utc)
q1 = next(q for q in QUESTIONS if q.question_id == "Q0001")
print("Q0001 concept now:", q1.concept_id, q1.content_review.get("status"))
def rec(ts, cid="4.1-C01", conf=None, qid="Q0001", correct=True):
    r = {"question_id": qid, "concept_id": cid, "objective_id": cid.split("-")[0], "answer": q1.correct_answer, "correct": correct,
         "timestamp": ts}
    if conf: r["confidence"] = conf
    return r
variants = {
  "plus00 legacy no-conf": [rec((now - timedelta(days=d)).isoformat()) for d in (20, 10)],
  "Z legacy no-conf": [rec((now - timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")) for d in (20, 10)],
  "plus00 legacy sure": [rec((now - timedelta(days=d)).isoformat(), conf="sure") for d in (20, 10)],
  "Z legacy sure": [rec((now - timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ"), conf="sure") for d in (20, 10)],
  "plus00 current sure": [rec((now - timedelta(days=d)).isoformat(), cid="4.5-C01", conf="sure") for d in (20, 10)],
}
w = load_profile()["published_facts"]["domain_weights"]
for name, h in variants.items():
    m = mastery.concept_mastery(QUESTIONS, h, [], now)
    ls = learning.learning_state(h, {"4.5-C01"}, now)
    r = readiness.readiness(QUESTIONS, h, [], [], w, now)
    ev = readiness.mcq_evidence(QUESTIONS, h, now)
    p = progress.build_report(QUESTIONS, h, curriculum.load_blueprint(), now=now)
    o45 = next(o for o in p["objectives"] if o["objective_id"] == "4.5")
    st = adaptive_session.start(QUESTIONS, h, [], now, "4.5")
    order = get_adaptive_question_order([q for q in QUESTIONS if q.purpose != "knowledge_check"], h)
    mc = m.get("4.5-C01")
    print(f"{name:22} mastery keys={list(m)} stage={mc and mc.get('stage')} understanding={mc and mc['understanding']['level']} "
          f"| learning={ls.get('4.5-C01', {}).get('status')} | readiness mcq total={ev.get('first_attempts', ev.get('unseen', {}).get('total'))} "
          f"| progress4.5 attempts={o45['attempts']} | start={st.kind}:{st.question_id}")
