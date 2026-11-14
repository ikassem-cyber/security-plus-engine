import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("web_mcq"); P = web_env(d)
from security_plus_engine import web_service as ws
by_id = ws.questions_by_id()
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, info)

def secrets(q):
    s = [q.explanation] + [e for e in q.option_explanations if len(e) > 25]
    if q.selection_explanation: s.append(q.selection_explanation)
    return s

def leak_scan(at, q, where):
    t = all_text(at)
    hits = [x[:50] for x in secrets(q) if x and x in t]
    marks = [m for m in ("✅", "❌", "Correct!", "best answer", "Every option", "Why:") if m in t]
    check(f"{where}: no leak before submit ({q.question_id})", not hits and not marks, f"hits={hits} marks={marks}")

# 1. every page renders, nothing written
for page in ("Dashboard", "Study", "Adaptive Session", "Adaptive Quiz", "Spaced Review", "PBQ Practice", "Mock Exam",
             "Readiness", "Progress Analytics"):
    at = app(page)
    check(f"render {page}", not at.exception, at.exception)
check("viewing writes nothing", not any(Path(p).exists() for p in P.values()), list((d/'data/user').iterdir()))

# 2. Adaptive Quiz journey 3 questions
at = app("Adaptive Quiz")
at.selectbox(key="quiz-objective").set_value("1.1"); at.number_input(key="quiz-limit").set_value(3)
at.button(key="quiz-start").click().run()
for i in range(3):
    s = at.session_state["session-quiz"]; q = by_id[s["queue"][s["index"]]]
    leak_scan(at, q, f"quiz q{i}")
    # submit without confidence
    ans = next(r for r in at.radio if (r.key or "").startswith("answer-")); ans.set_value(q.correct_answer if i == 0 else (q.correct_answer % 4) + 1)
    next(b for b in at.button if b.label == "Submit answer").click().run()
    check(f"quiz q{i} no-confidence: nothing saved", (load(P["HISTORY_PATH"]) or []).__len__() == i)
    leak_scan(at, q, f"quiz q{i} after no-conf submit")
    ans = next(r for r in at.radio if (r.key or "").startswith("answer-")); ans.set_value(q.correct_answer if i == 0 else (q.correct_answer % 4) + 1)
    next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value(["sure","unsure","guess"][i])
    next(b for b in at.button if b.label == "Submit answer").click().run()
    t = all_text(at)
    check(f"quiz q{i} saved once", len(load(P["HISTORY_PATH"])) == i + 1)
    check(f"quiz q{i} feedback shows explanation + all option rationales", q.explanation in t and all(e in t for e in q.option_explanations))
    rec = load(P["HISTORY_PATH"])[-1]
    check(f"quiz q{i} record confidence", rec["confidence"] == ["sure","unsure","guess"][i] and rec["question_id"] == q.question_id)
    at.run()  # refresh-rerun
    check(f"quiz q{i} rerun no dup", len(load(P["HISTORY_PATH"])) == i + 1)
    at.button(key="quiz-next").click().run()
check("quiz complete msg", any("Session complete: 1/3" in str(s.value) for s in at.success), [s.value for s in at.success])

# 3. Spaced Review: nothing due right after (missed due in 10 min?) -> check message, then time-travel
at = app("Spaced Review")
at.button(key="review-start").click().run()
print("review info:", [i.value for i in at.info])
# make all records 2 days old so items fall due
h = load(P["HISTORY_PATH"])
from datetime import datetime, timedelta, timezone
for r in h: r["timestamp"] = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
Path(P["HISTORY_PATH"]).write_text(json.dumps(h))
due = ws.review_queue(ws.read_history())
print("due ids", due)
at = app("Spaced Review")
at.button(key="review-start").click().run()
s = at.session_state["session-review"] if "session-review" in at.session_state else None
check("review session started with due items", s is not None and s["queue"] == due[:10], s and s["queue"])
if s:
    q = by_id[s["queue"][0]]; leak_scan(at, q, "review q0")
    next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(q.correct_answer)
    next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value("sure")
    next(b for b in at.button if b.label == "Submit answer").click().run()
    check("review answer saved", len(load(P["HISTORY_PATH"])) == 4)
    check("review removes item from due", q.question_id not in ws.review_queue(ws.read_history()))

# 4. Study knowledge checks not saved
at = app("Study")
at.selectbox(key="study-objective").set_value("1.1").run()
check("study render", not at.exception, at.exception)
kc = [r for r in at.radio if (r.key or "").startswith("answer-kc-")]
print("kc radios", len(kc))
qid = kc[0].key[len("answer-kc-"):]; q = by_id[qid]
before_t = all_text(at)
check("study KC no leak of first KC explanation before submit", q.explanation not in before_t)
kc[0].set_value(q.correct_answer)
next(r for r in at.radio if r.key == f"confidence-kc-{qid}").set_value("sure")
# find the submit button of that form
btns = [b for b in at.button if b.label == "Submit answer"]
btns[0].click().run()
check("KC feedback shown", q.explanation in all_text(at))
check("KC not saved", len(load(P["HISTORY_PATH"])) == 4)

# 5. Dashboard + analytics reflect history
at = app("Dashboard"); t = all_text(at)
check("dashboard answers metric 4", any(m.value == "4" or m.value == 4 for m in at.metric), [m.value for m in at.metric][:4])
at = app("Progress Analytics"); check("analytics render w/ data", not at.exception, at.exception)
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
