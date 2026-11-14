import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
from datetime import datetime, timedelta, timezone
d = tempdir("web_mock"); P = web_env(d)
from security_plus_engine import web_service as ws, pbq as pe
by_id = ws.questions_by_id(); pbqs = {p["pbq_id"]: p for p in pe.load_pbqs()}
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, info)
def prog(): return load(P["MOCK_PROGRESS_PATH"])
def keyp(state): return f"mock-{state['started_at']}-{state['position']}"

at = app("Mock Exam")
at.selectbox(key="mock-size").set_value(10); at.button(key="mock-start").click().run()
st = prog(); check("mock started and persisted", st and len(st["form"]["items"]) == 10, st and [i["kind"] for i in st["form"]["items"]])
kinds = [i["kind"] for i in st["form"]["items"]]
# leakage scan each item while navigating
leaks = []
for pos in range(10):
    st = prog(); it = st["form"]["items"][st["position"]]
    t = all_text(at)
    if it["kind"] == "mcq":
        q = by_id[it["id"]]
        sec = [q.explanation] + [e for e in q.option_explanations if len(e) > 25] + ([q.selection_explanation] if q.selection_explanation else [])
        leaks += [(it["id"], x[:40]) for x in sec if x in t]
        if q.concept_id in t: leaks.append((it["id"], "concept id shown"))
    else:
        p = pbqs[it["id"]]
        sec = [p["debrief"]] + [v for tk in p["tasks"] for v in (tk.get("explanations") or {}).values()]
        leaks += [(it["id"], x[:40]) for x in sec if x in t]
    for m in ("✅", "❌", "Correct!", "best answer"):
        if m in t: leaks.append((it["id"], m))
    k = keyp(st)
    if it["kind"] == "mcq" and pos < 6:
        q = by_id[it["id"]]
        at.radio(key=f"{k}-a").set_value(q.correct_answer if pos % 2 == 0 else (q.correct_answer % 4) + 1)
        at.radio(key=f"{k}-c").set_value("sure")
        if pos == 0:
            at.button(key=f"{k}-save").click().run()
            check("save answer persists", prog()["responses"].get("0") == q.correct_answer)
    if pos == 2:
        at.button(key=f"{keyp(prog())}-flag").click().run()
        check("flag persisted", 2 in prog()["flagged"], prog()["flagged"])
    if pos < 9:
        at.button(key=f"{keyp(prog())}-next").click().run()
check("no leakage on any mock item before submit", not leaks, leaks)
st = prog()
answered = sorted(st["responses"])
print("answered", answered, "kinds", kinds)
check("Next stashes complete answers", len([i for i in range(6) if kinds[i] == "mcq"]) <= len(answered))
# Previous navigation restores answer
at.button(key=f"{keyp(prog())}-prev").click().run()
check("previous moves back", prog()["position"] == 8)
# refresh/restart: brand-new AppTest instance (new browser session)
at2 = app("Mock Exam")
check("resume after restart at same position", prog()["position"] == 8 and any("Item 9 of 10" in str(c.value) for c in at2.caption),
      [c.value for c in at2.caption][:3])
# go to item 1 in at2 and verify radio restored
for _ in range(8): at2.button(key=f"{keyp(prog())}-prev").click().run()
st = prog(); k = keyp(st)
check("saved MCQ answer restored after restart", at2.radio(key=f"{k}-a").value == st["responses"].get("0"), (at2.radio(key=f"{k}-a").value, st["responses"].get("0")))
# submit without confirm
at2.button(key=f"{k}-submit").click().run()
check("submit with unanswered needs confirmation", any("unanswered" in str(w.value) for w in at2.warning) and prog() is not None)
at2.checkbox(key=f"{k}-confirm").check(); at2.button(key=f"{k}-submit").click().run()
check("submitted: progress removed", prog() is None)
mh = load(P["MOCK_HISTORY_PATH"]); check("one mock record", mh and len(mh) == 1)
check("result displayed", "mock_result" in at2.session_state and any("Result:" in str(s.value) for s in at2.subheader))
r = at2.session_state["mock_result"]
check("flags in result", r["flagged"] == [2], r["flagged"])
t = all_text(at2)
check("review missed shows answers/explanations after submit", any(by_id[row["id"]].explanation in t for row in r["items"] if row["kind"]=="mcq" and not row["correct"]))
# double submit: the original tab (at) still on its page; click its submit
k1 = keyp({"started_at": r["started_at"], "position": 8})
try:
    at.run()
except Exception as e: print("at rerun", e)
check("stale tab after other tab submitted shows start screen, no 2nd record", len(load(P["MOCK_HISTORY_PATH"])) == 1 and at.button(key="mock-start") is not None)
# refresh after result: result lost?
at3 = app("Mock Exam")
check("result page persists after refresh (new session)", any("Result:" in str(s.value) for s in at3.subheader), "only Start screen shown")
# ---- expiry / auto-submit
at = app("Mock Exam"); at.selectbox(key="mock-size").set_value(10); at.button(key="mock-start").click().run()
st = prog(); st["started_at"] = (datetime.now(timezone.utc) - timedelta(minutes=91)).isoformat()
it0 = st["form"]["items"][0]
if it0["kind"] == "mcq": st["responses"]["0"] = 1; st["confidence"]["0"] = "guess"
Path(P["MOCK_PROGRESS_PATH"]).write_text(json.dumps(st))
at = app("Mock Exam")
check("expired exam auto-submits on open", prog() is None and len(load(P["MOCK_HISTORY_PATH"])) == 2, [e.value for e in at.error])
r = at.session_state.get("mock_result")
check("expired minutes_used capped at duration", r and r["minutes_used"] == 90.0, r and r["minutes_used"])
at.button(key="mock-close").click().run()
# ---- stale mock-submit flag: set flag but exam expires in between
at = app("Mock Exam"); at.selectbox(key="mock-size").set_value(10); at.button(key="mock-start").click().run()
st = prog(); st["started_at"] = (datetime.now(timezone.utc) - timedelta(minutes=91)).isoformat(); Path(P["MOCK_PROGRESS_PATH"]).write_text(json.dumps(st))
at.session_state["mock-submit"] = True  # as set by the Submit button handler right before rerun
at.run()  # expired path taken -> pop() short-circuited
check("stale mock-submit flag cleared after expiry submit", "mock-submit" not in at.session_state, dict(at.session_state).get("mock-submit"))
at.button(key="mock-close").click().run()
n_hist = len(load(P["MOCK_HISTORY_PATH"]))
at.selectbox(key="mock-size").set_value(10); at.button(key="mock-start").click().run()
check("new mock after stale flag is NOT auto-submitted instantly", prog() is not None and len(load(P["MOCK_HISTORY_PATH"])) == n_hist,
      f"progress={prog() is not None} history {n_hist}->{len(load(P['MOCK_HISTORY_PATH']))}")
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
