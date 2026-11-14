import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("web_pbq"); P = web_env(d)
from security_plus_engine import web_service as ws, pbq as pe
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, info)

def pbq_secrets(p):
    s = [p["debrief"]]
    for t in p["tasks"]:
        for k in ("explanation",):
            if isinstance(t.get(k), str): s.append(t[k])
        for v in (t.get("explanations") or {}).values(): s.append(v)
        for f in t.get("fields", []):
            if f.get("explanation"): s.append(f["explanation"])
        for fl in t.get("test_flows", []): s.append(fl["explanation"])
        if t.get("permitted_generalizations_rationale"): s.append(t["permitted_generalizations_rationale"])
    return [x for x in s if len(x) > 20]

def fill(at, p, attempt, correct=True):
    view = pe.public_view(p)
    for task, vt in zip(p["tasks"], view["tasks"]):
        k = f"pbq-{attempt}-{task['task_id']}"
        if task["kind"] == "match":
            lab = {c["id"]: c["label"] for c in task["choices"]}
            for it in task["items"]:
                sol = task["solution"][it["id"]]; sol = sol[0] if isinstance(sol, list) else sol
                if not correct: sol = next(c["id"] for c in task["choices"] if c["id"] != sol)
                at.selectbox(key=f"{k}-{it['id']}").set_value(lab[sol])
        elif task["kind"] == "multi_select":
            lab = {c["id"]: c["label"] for c in task["choices"]}
            ids = task["solution"] if correct else [c["id"] for c in task["choices"] if c["id"] not in task["solution"]][:1]
            at.multiselect(key=k).set_value([lab[i] for i in ids])
        elif task["kind"] == "order":
            lab = {c["id"]: c["label"] for c in task["items"]}
            ids = task["solution"] if correct else list(reversed(task["solution"]))
            at.multiselect(key=k).set_value([lab[i] for i in ids])
        elif task["kind"] == "numeric":
            for f in task["fields"]:
                at.text_input(key=f"{k}-{f['id']}").set_value(str(f["answer"] if correct else f["answer"] + 10 * f["tolerance"] + 999))
        else:
            fields = ["action"] + vt["match_fields"]
            rules = task["reference_solution"] if correct else [{"action": "allow", **{f: "any" for f in vt["match_fields"]}}]
            at.text_area(key=k).set_value("\n".join(" ".join(r[f] for f in fields) for r in rules))

items = pe.load_pbqs()
kinds_seen = set()
at = app("PBQ Practice")
for n, p in enumerate(items):
    at.selectbox(key="pbq-choice").set_value(p["pbq_id"]).run()
    st = at.session_state["pbq"]; attempt = st["attempt_id"]
    t = all_text(at)
    hits = [x[:40] for x in pbq_secrets(p) if x in t]
    check(f"{p['pbq_id']} no secrets rendered before submit", not hits, hits)
    view = pe.public_view(p)
    vkeys = json.dumps(view)
    leaked = [k for k in pe.SECRET_KEYS if f'"{k}"' in vkeys]
    check(f"{p['pbq_id']} public_view has no SECRET_KEYS", not leaked, leaked)
    rat = [t2.get("permitted_generalizations_rationale") for t2 in view["tasks"] if t2.get("permitted_generalizations_rationale")]
    check(f"{p['pbq_id']} public_view free of permitted_generalizations(+rationale)", not rat, rat[:1])
    # submit blank with confidence -> not saved
    at.radio(key=f"pbq-conf-{attempt}").set_value("unsure")
    at.button(key=f"pbq-submit-{attempt}").click().run()
    check(f"{p['pbq_id']} blank not saved", len(load(P["PBQ_HISTORY_PATH"]) or []) == 2 * n, [w.value for w in at.warning])
    # fill wrong first (n odd) then correct
    for correct in (False, True):
        st = at.session_state["pbq"]; attempt = st["attempt_id"]
        fill(at, p, attempt, correct)
        if correct:
            at.button(key=f"pbq-submit-{attempt}").click().run()  # no confidence
            check(f"{p['pbq_id']} no-confidence not graded", st["result"] is None and len(load(P["PBQ_HISTORY_PATH"]) or []) == 2*n + 1)
            t = all_text(at); hits = [x[:40] for x in pbq_secrets(p) if x in t]
            check(f"{p['pbq_id']} no leak after no-conf submit", not hits, hits)
        at.radio(key=f"pbq-conf-{attempt}").set_value("sure")
        at.button(key=f"pbq-submit-{attempt}").click().run()
        check(f"{p['pbq_id']} {'correct' if correct else 'wrong'} submit no exception", not at.exception, at.exception)
        res = at.session_state["pbq"]["result"]
        if correct:
            check(f"{p['pbq_id']} full marks for reference answer", res and res["score"] == res["max"], res and (res["score"], res["max"], {k:v['status'] for k,v in res['tasks'].items()}))
        else:
            check(f"{p['pbq_id']} wrong answer < max", res and res["score"] < res["max"], res and res["score"])
        t = all_text(at)
        check(f"{p['pbq_id']} debrief shown after submit", p["debrief"] in t)
        at.run()
        hist = load(P["PBQ_HISTORY_PATH"])
        check(f"{p['pbq_id']} saved once ({'c' if correct else 'w'})", len(hist) == 2 * n + (2 if correct else 1), len(hist))
        if not correct:
            at.button(key="pbq-again").click().run()
    kinds_seen |= {t["kind"] for t in p["tasks"]}
check("all 5 task kinds exercised", kinds_seen == pe.TASK_KINDS, kinds_seen)
# page switch persistence
at.sidebar.radio(key="page").set_value("Dashboard").run(); at.sidebar.radio(key="page").set_value("PBQ Practice").run()
check("PBQ result survives page switch", at.session_state["pbq"]["result"] is not None)
hist = load(P["PBQ_HISTORY_PATH"])
check("records have confidence/mode/attempt_id", all(r["confidence"] in ("sure",) and r["mode"] == "practice" and r.get("attempt_id") for r in hist))
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
