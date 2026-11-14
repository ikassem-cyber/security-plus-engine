import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("web_adapt"); P = web_env(d)
from security_plus_engine import web_service as ws, pbq as pe
by_id = ws.questions_by_id()
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, info)
def secrets(q):
    return [q.explanation] + [e for e in q.option_explanations if len(e) > 25] + ([q.selection_explanation] if q.selection_explanation else [])

def answer_adaptive(at, right=True, conf="sure"):
    s = at.session_state["adaptive"]; q = by_id[s["step"]["question_id"]]
    t = all_text(at)
    leak = [x[:40] for x in secrets(q) if x in t] + [m for m in ("✅","❌","Correct!","best answer") if m in t]
    a = next(r for r in at.radio if (r.key or "").startswith("answer-adaptive"))
    a.set_value(q.correct_answer if right else q.correct_answer % 4 + 1)
    next(r for r in at.radio if (r.key or "").startswith("confidence-adaptive")).set_value(conf)
    next(b for b in at.button if b.label == "Submit answer").click().run()
    return q, s["step"], leak

# Adaptive session journey: 6 answers, wrong+sure to trigger teach
tabA = app("Adaptive Session"); tabA.selectbox(key="adaptive-objective").set_value("1.1"); tabA.button(key="adaptive-start").click().run()
leaks, kinds = [], []
for i in range(6):
    q, step, leak = answer_adaptive(tabA, right=(i % 3 == 2), conf="sure")
    leaks += leak; kinds.append(step["kind"])
    check(f"adaptive answer {i} saved", len(load(P["HISTORY_PATH"])) == i + 1, tabA.exception)
    rec = load(P["HISTORY_PATH"])[-1]
    check(f"adaptive {i} record has decision+session", "adaptive_decision" in rec and rec.get("session_id"), list(rec))
    t = all_text(tabA)
    check(f"adaptive {i} feedback w/ rationales + next step", all(e in t for e in q.option_explanations) and "Next step" in t)
    if not tabA.session_state["adaptive"]["next"]["question_id"]: break
    tabA.button(key="adaptive-next").click().run()
check("adaptive: no leak before submit", not leaks, leaks)
print("step kinds", kinds)
# teach step answer leakage: does the 'Learn first' lesson reveal the exact answer? report the lesson vs correct option overlap
s = tabA.session_state["adaptive"]
# --- multi-tab: tab B adaptive session simultaneously
tabB = app("Adaptive Session"); tabB.selectbox(key="adaptive-objective").set_value("1.1"); tabB.button(key="adaptive-start").click().run()
n0 = len(load(P["HISTORY_PATH"]))
qA, _, _ = answer_adaptive(tabA); qB, _, _ = answer_adaptive(tabB, right=False, conf="guess")
h = load(P["HISTORY_PATH"])
check("two tabs adaptive: both answers kept (no lost update)", len(h) == n0 + 2, (n0, len(h)))
check("two tabs: distinct session ids", h[-1]["session_id"] != h[-2]["session_id"])
print("tabA q", qA.question_id, "tabB q", qB.question_id)
# double submit same form via rerun of the click
tabA.button(key="adaptive-next").click().run()
qa, _, _ = answer_adaptive(tabA)
n1 = len(load(P["HISTORY_PATH"]))
tabA.run(); tabA.run()
check("adaptive rerun after submit no duplicate", len(load(P["HISTORY_PATH"])) == n1)
# --- quiz in two tabs on the same queue
qa_ = app("Adaptive Quiz"); qb_ = app("Adaptive Quiz")
for t_ in (qa_, qb_):
    t_.selectbox(key="quiz-objective").set_value("2.1"); t_.number_input(key="quiz-limit").set_value(2); t_.button(key="quiz-start").click().run()
n2 = len(load(P["HISTORY_PATH"]))
for t_ in (qa_, qb_):
    s_ = t_.session_state["session-quiz"]; q_ = by_id[s_["queue"][0]]
    next(r for r in t_.radio if (r.key or "").startswith("answer-")).set_value(q_.correct_answer)
    next(r for r in t_.radio if (r.key or "").startswith("confidence-")).set_value("sure")
    next(b for b in t_.button if b.label == "Submit answer").click().run()
check("two quiz tabs both saved", len(load(P["HISTORY_PATH"])) == n2 + 2)
print("quiz tabs same first question:", qa_.session_state["session-quiz"]["queue"][0] == qb_.session_state["session-quiz"]["queue"][0])
# --- two tabs PBQ same attempt? separate attempt ids
pa = app("PBQ Practice"); pb = app("PBQ Practice")
check("PBQ tabs separate attempt ids", pa.session_state["pbq"]["attempt_id"] != pb.session_state["pbq"]["attempt_id"])
# --- two mock tabs: both start
ma = app("Mock Exam"); mb = app("Mock Exam")
ma.selectbox(key="mock-size").set_value(10); ma.button(key="mock-start").click().run()
st1 = load(P["MOCK_PROGRESS_PATH"])
mb.selectbox(key="mock-size").set_value(10); mb.button(key="mock-start").click().run()  # stale Start click in tab B
st2 = load(P["MOCK_PROGRESS_PATH"])
check("tab B stale Start does not replace tab A's exam", st1["started_at"] == st2["started_at"], (st1["started_at"], st2["started_at"]))
# both tabs answer item 0 differently; last writer wins?
def k(st): return f"mock-{st['started_at']}-{st['position']}"
ma.run(); mb.run()
it = st2["form"]["items"][0]
if it["kind"] == "mcq":
    ma.radio(key=f"{k(st2)}-a").set_value(1); ma.radio(key=f"{k(st2)}-c").set_value("sure"); ma.button(key=f"{k(st2)}-next").click().run()
    # tab B is still showing item 0 (its own view); answers item 0 then Next
    mb.radio(key=f"{k(st2)}-a").set_value(2); mb.radio(key=f"{k(st2)}-c").set_value("guess"); mb.button(key=f"{k(st2)}-next").click().run()
    st3 = load(P["MOCK_PROGRESS_PATH"])
    print("after both tabs: responses", st3["responses"], "position", st3["position"])
    check("tab B click on stale item: B's answer not silently written to a different item", all(v in (1, 2) for v in st3["responses"].values()) and st3["responses"].get("1") is None,
          st3["responses"])
# both tabs submit
for t_ in (ma, mb):
    t_.run()
    st = load(P["MOCK_PROGRESS_PATH"])
    if st is None: continue
    t_.checkbox(key=f"{k(st)}-confirm").check(); t_.button(key=f"{k(st)}-submit").click().run()
check("two tabs submitting: single mock record", len(load(P["MOCK_HISTORY_PATH"]) or []) == 1, len(load(P["MOCK_HISTORY_PATH"]) or []))
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
