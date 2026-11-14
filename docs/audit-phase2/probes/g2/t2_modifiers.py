from types import SimpleNamespace as NS
from security_plus_engine import adaptive_policy as ap
Q = lambda d="medium", t="scenario": NS(question_id="X", concept_id="1.1-C01", difficulty=d, question_type=t)
def show(lbl, d): print(f"{lbl:55s} cat={d.category} act={d.action} tier={d.difficulty} teach={d.teach} mc={d.misconception_check} gen={d.generation_candidate} cid={d.concept_id} mods={d.modifiers} rev={d.review_in_minutes}")
miss = lambda diff, conf="unsure": {"correct": False, "confidence": conf, "difficulty": diff}
show("repeated_failure medium (1 prior miss)", ap.decide(Q(), False, "unsure", {}, {"recent_attempts":[miss("medium")]}))
show("repeated_failure medium prior miss at hard (no)", ap.decide(Q(), False, "unsure", {}, {"recent_attempts":[miss("hard")]}))
show("repeated_failure easy, related", ap.decide(Q("easy"), False, "unsure", {}, {"recent_attempts":[miss("foundational")], "related_concepts":["1.1-C02"], "unseen_available":{"easy":0,"medium":0,"hard":0}}))
show("repeated_failure easy, none related", ap.decide(Q("easy"), False, "guess", {}, {"recent_attempts":[miss("easy")]}))
show("repeated_failure hard -> medium", ap.decide(Q("hard"), False, "sure", {}, {"recent_attempts":[miss("hard","sure")]}))
sig = {"misconception_signals":[{"type":"confident_errors","times":2}]}
show("confident_errors unsure miss medium", ap.decide(Q(), False, "unsure", sig, {}))
show("confident_errors guess miss (no)", ap.decide(Q(), False, "guess", sig, {}))
show("relearn application demonstrated", ap.decide(Q(), False, "unsure", {"application":{"level":"demonstrated"}}, {}))
show("relearn+misconception sure miss", ap.decide(Q(), False, "sure", {"application":{"level":"at_risk"}}, {}))
show("relearn suppressed by repeated_failure", ap.decide(Q(), False, "sure", {"application":{"level":"at_risk"}}, {"recent_attempts":[miss("medium")]}))
show("relearn on hard (advanced at_risk) ", ap.decide(Q("hard"), False, "guess", {"advanced":{"level":"at_risk"}}, {}))
show("guess_streak 2 prior guesses + guess correct", ap.decide(Q(), True, "guess", {}, {"recent_attempts":[{"correct":True,"confidence":"guess","difficulty":"medium"}]*2}))
show("guess_streak 2 prior guesses + unknown conf", ap.decide(Q(), True, None, {}, {"recent_attempts":[{"correct":True,"confidence":"guess","difficulty":"medium"}]*2}))
show("move_on", ap.decide(Q("hard"), True, "sure", {"advanced":{"level":"demonstrated"}}, {"unseen_available":{"easy":0,"medium":0,"hard":0}}))
show("hard-sure, advanced at_risk (no move_on)", ap.decide(Q("hard"), True, "sure", {"advanced":{"level":"at_risk"}}, {}))
show("inventory flagged", ap.decide(Q(), True, "sure", {}, {"unseen_available":{"easy":1,"medium":3,"hard":0}}))
show("inventory empty dict (no flag)", ap.decide(Q(), True, "sure", {}, {"unseen_available":{}}))
show("medium-incorrect-sure relearn keeps tier", ap.decide(Q(), False, "sure", {"application":{"level":"demonstrated"}}, {}))
