from types import SimpleNamespace as NS
from datetime import datetime, timedelta, timezone
from security_plus_engine import sourcing as so
T0 = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)
OK = {"status": "independent_agent_reviewed"}; DR = {"status": "agent_draft"}
def Q(qid, cid="X-C1", d="medium", st=OK, prompt=None):
    return NS(question_id=qid, concept_id=cid, difficulty=d, purpose="assessment", content_review=st,
              prompt=prompt or f"unique words {qid} alpha{qid} beta{qid} gamma{qid} delta{qid}")
dec = lambda cid="X-C1", d="medium", ns=True: NS(concept_id=cid, difficulty=d, new_scenario=ns, action="confirm", misconception_check=False)
H = lambda qid, hrs_ago: {"question_id": qid, "timestamp": (T0 - timedelta(hours=hrs_ago)).isoformat()}
def run(label, bank, hist, d=None, cache=(), related=(), just=None, settings=None):
    c = so.choose(d or dec(), bank, hist, T0, settings, cache, related, just)
    print(f"{label:58s} -> {c.source:9s} {c.question_id} {c.concept_id} {c.difficulty} prov={c.provisional}")
b = [Q("A"), Q("B")]
run("1 unseen preferred over seen-cooled", b, [H("A", 48)])
run("2 all seen; cooled (48h) chosen, warm (1h) not", b, [H("A", 48), H("B", 1)])
run("2b all seen within cooldown -> next tier fallback", b + [Q("E1", d="easy")], [H("A", 2), H("B", 1)])
run("2c least-recently-seen among cooled", b, [H("A", 30), H("B", 72)])
sim = [Q("A", prompt="firewall rule blocks inbound traffic port administrators network"), Q("B", prompt="firewall rule blocks inbound traffic port administrators segment")]
run("3 similar to just-answered excluded under strict; relaxed", sim + [Q("Z", prompt="firewall rule blocks inbound traffic port administrators zone")], [H("A", 0.1)], just="A")
run("3b unseen dissimilar wins", sim + [Q("C", prompt="password hashing salting rainbow tables credential storage")], [H("A", 0.1)], just="A")
cache = [NS(question_id="G-1", concept_id="X-C1", difficulty="medium", purpose="assessment", content_review={"status": "generated_reviewed"}, prompt="cached gen question words here now")]
run("4 bank warm -> cache reviewed G- item", b, [H("A", 1), H("B", 1)], cache=cache)
ucache = [NS(question_id="G-2", concept_id="X-C1", difficulty="medium", purpose="assessment", content_review={"status": "generated_unreviewed"}, prompt="x y z w v")]
run("4b unreviewed cache item never used", b, [H("A", 1), H("B", 1)], cache=ucache)
run("5 generation enabled preempts fallback tier", b + [Q("E1", d="easy")], [H("A", 1), H("B", 1)], settings=so.SourcingSettings(generation_enabled=True))
run("6 fallback nearest tier (hard->medium before easy)", [Q("E1", d="easy"), Q("M1")], [], d=dec(d="hard"))
run("7 related concept at target tier", [Q("R1", cid="X-C2")], [], related=["X-C2"])
run("8 drafts last: draft vs related", [Q("D1", st=DR), Q("R1", cid="X-C2")], [], related=["X-C2"])
run("8b draft only", [Q("D1", st=DR)], [])
run("8c draft disallowed", [Q("D1", st=DR)], [], settings=so.SourcingSettings(allow_unreviewed_practice=False))
run("9 untimed seen record never cooled/unseen", [Q("A")], [{"question_id": "A"}])
run("10 future-stamped record (seen in future?)", [Q("A")], [{"question_id": "A", "timestamp": (T0+timedelta(days=1)).isoformat()}])
run("11 seen draft skipped even if no alternative", [Q("D1", st=DR)], [H("D1", 100)])
run("12 knowledge_check never served", [NS(**{**vars(Q("K")), "purpose": "knowledge_check"})], [])
print("unseen_inventory counts G-/untimed:", so.unseen_inventory("X-C1", b, [{"question_id": "A"}]))
