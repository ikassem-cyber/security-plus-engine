import os, json
from pathlib import Path
from types import SimpleNamespace as NS
HERE = Path(__file__).resolve().parent
from common import *
from security_plus_engine import generation as G
V = lambda q: sourcing._status(q) in sourcing.VALIDATED
from collections import defaultdict
byc = defaultdict(list)
for q in QUESTIONS:
    if q.purpose=="assessment" and V(q): byc[q.concept_id].append(q)
cid = next(c for c, qs in sorted(byc.items()) if {"easy","medium","hard"} <= {sourcing._tier(q) for q in qs} and sum(sourcing._tier(q)=="medium" for q in qs)==1)
qs = byc[cid]; print(cid, [(q.question_id, q.difficulty) for q in qs])
q0 = next(q for q in qs if sourcing._tier(q)=="medium")
hist = [rec(q, True, "sure", START - timedelta(hours=1)) for q in qs if sourcing._tier(q)=="hard"]
for gen in (False, True):
    r, nxt = S.after_answer(q0, q0.correct_answer, "sure", hist, (), START, {"source": {"source": "bank"}},
                            settings=sourcing.SourcingSettings(generation_enabled=gen), objective=q0.objective_id)
    print("generation_enabled", gen, "->", nxt.kind, nxt.question_id, nxt.concept_id, nxt.difficulty, (nxt.source or {}).get("source"), "| request surfaced:", (nxt.source or {}).get("generation_request"))
# stored generated item path with fake provider (scratch usage/cache paths)
cfg = G.GenerationConfig(enabled=True, max_per_session=3, concept_cooldown_minutes=0, model="fake-model", provider="fake")
item = {"prompt": "A regional clinic's administrators must make sure patient portal sessions between browsers and the public web server cannot be read or modified by another customer sitting on the same coffee-shop Wi-Fi. The developers want a standard, widely supported approach that requires no client software beyond a browser. Which approach should the security lead require for the portal?",
        "options": ["Serve the portal only over HTTPS using TLS", "Allow Telnet for portal administration", "Move the portal to HTTP on port 8080", "Publish portal files through anonymous FTP"], "correct_answer": 1,
        "explanation": "HTTPS wraps HTTP in TLS, giving confidentiality and integrity for browser-to-server traffic without extra client software, which is exactly what the constraint asks for.",
        "option_explanations": ["Correct: TLS encrypts and integrity-protects the session in any browser.", "Wrong: Telnet sends everything in cleartext and is not a web protocol.", "Wrong: changing the port does not add encryption; HTTP stays cleartext.", "Wrong: anonymous FTP is cleartext and unauthenticated."], "selection_explanation": "Only HTTPS meets the confidentiality and integrity requirement."}
svc = G.GenerationService(cfg, provider=G.FakeProvider([json.dumps(item)]), usage_path=HERE/"usage2.json", cache_path=HERE/"cache2.json")
res = svc.request({"concept_id": "4.5-C01", "objective_id": "4.5", "difficulty": "medium"}, S.blueprint_concepts(), QUESTIONS, START)
print("generation:", res["status"], res["reason"][:200], (res.get("item") or {}).get("question_id"), (res.get("item") or {}).get("content_review"))
if res["status"] == "stored":
    gi = res["item"]; gq = NS(**{k: gi[k] for k in ("question_id","concept_id","difficulty","purpose","content_review","prompt","correct_answer","objective_id","question_type","domain","options")})
    c = sourcing.choose(NS(concept_id="4.5-C01", difficulty="medium", new_scenario=True, action="confirm"), [], [], START, None, [gq])
    print("unreviewed cache used by sourcing?", c.source, c.question_id)
    svc.mark_reviewed(gi["question_id"], "independent reviewer", True)
    gq.content_review = {"status": "generated_reviewed"}
    c = sourcing.choose(NS(concept_id="4.5-C01", difficulty="medium", new_scenario=True, action="confirm"), [], [], START, None, [gq])
    print("reviewed cache used:", c.source, c.question_id, c.provisional)
    r, nxt = S.after_answer(gq, gq.correct_answer, "sure", [], (), START, {"source": c.to_dict()}, cache=[gq], questions=QUESTIONS)
    print("record provisional:", r.get("provisional"), "mastery entry:", mastery.concept_mastery(QUESTIONS, [r], (), START + timedelta(minutes=1)).get("4.5-C01"),
          "learning_state:", learning.learning_state([r], {"4.5-C01"}, START + timedelta(minutes=1)))
