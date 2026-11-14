import os, json, stat
from pathlib import Path
HERE = Path(__file__).resolve().parent
cfgp = HERE / "gen_cfg.json"
from common import *
from security_plus_engine import generation as G
# disabled default (no config at scratch path)
os.environ["SPE_GENERATION_CONFIG"] = str(HERE / "nonexistent.json")
cfg = G.GenerationConfig.load(); print("no-config enabled:", cfg.enabled)
svc = G.GenerationService(cfg, provider=G.FakeProvider([]), usage_path=HERE/"usage.json", cache_path=HERE/"cache.json")
print("disabled request:", svc.request({"concept_id": "4.5-C01", "objective_id": "4.5", "difficulty": "hard"}, {}, []))
cfgp.write_text(json.dumps({"enabled": "true"})); os.chmod(cfgp, 0o600)
os.environ["SPE_GENERATION_CONFIG"] = str(cfgp)
try: print("string 'true':", G.GenerationConfig.load().enabled)
except Exception as e: print("string 'true' rejected:", e)
cfgp.write_text(json.dumps({"enabled": True, "max_per_session": 2, "concept_cooldown_minutes": 0})); os.chmod(cfgp, 0o600)
cfg = G.GenerationConfig.load(); print("enabled:", cfg.enabled)
item = {"prompt": "A security analyst at a mid-sized hospital must ensure that patient portal traffic between browsers and the web server cannot be read or altered by an attacker on the same public Wi-Fi network. The team wants a widely supported protocol for the web application. Which protocol should the analyst require for the portal?",
        "options": ["HTTPS with TLS", "Telnet", "Plain HTTP over port 8080", "FTP in active mode"], "correct_answer": 1,
        "explanation": "HTTPS encrypts web traffic with TLS.", "option_explanations": ["Correct: TLS protects confidentiality and integrity.", "Telnet is cleartext remote shell.", "HTTP is unencrypted.", "FTP is cleartext file transfer."], "selection_explanation": ""}
fake = G.FakeProvider([json.dumps(item), json.dumps(item), json.dumps(item)])
svc = G.GenerationService(cfg, provider=fake, usage_path=HERE/"usage.json", cache_path=HERE/"cache.json")
concepts = S.blueprint_concepts()
for i in range(3):
    r = svc.request({"concept_id": "4.5-C01", "objective_id": "4.5", "difficulty": "medium"}, concepts, QUESTIONS, START + timedelta(minutes=i))
    print("request", i, r["status"], r["reason"][:120], r.get("item", {}).get("question_id"))
print("fake calls", fake.calls)
# session with generation_enabled: bank exhausted at tier
settings = sourcing.SourcingSettings(generation_enabled=True)
cid = "4.5-C01"
pool = [q for q in QUESTIONS if q.concept_id == cid and q.purpose == "assessment"]
print("4.5-C01 tiers:", Counter(sourcing._tier(q) for q in pool))
q0 = next(q for q in pool if sourcing._tier(q) == "medium")
hist = [rec(q, True, "sure", START - timedelta(hours=1)) for q in pool if sourcing._tier(q) == "hard"]
for st_ in (None, settings):
    r, nxt = S.after_answer(q0, q0.correct_answer, "sure", hist, (), START, {"source": {"source": "bank"}}, settings=st_, objective="4.5")
    print("gen_enabled" if st_ else "gen_disabled", "decision", r["adaptive_decision"]["action"], r["adaptive_decision"]["difficulty"], "-> next", nxt.kind, nxt.concept_id, nxt.difficulty, (nxt.source or {}).get("source"), "| gen request surfaced?", bool((nxt.source or {}).get("generation_request")))
