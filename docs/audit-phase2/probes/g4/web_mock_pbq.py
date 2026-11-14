import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("web_mock_pbq"); P = web_env(d)
from security_plus_engine import web_service as ws, pbq as pe
pbqs = {p["pbq_id"]: p for p in pe.load_pbqs()}
at = app("Mock Exam"); at.selectbox(key="mock-size").set_value(10); at.button(key="mock-start").click().run()
st = load(P["MOCK_PROGRESS_PATH"]); pos = next(i for i, it in enumerate(st["form"]["items"]) if it["kind"] == "pbq")
pid = st["form"]["items"][pos]["id"]; p = pbqs[pid]
for _ in range(pos):
    s = load(P["MOCK_PROGRESS_PATH"]); at.button(key=f"mock-{s['started_at']}-{s['position']}-next").click().run()
s = load(P["MOCK_PROGRESS_PATH"]); k = f"mock-{s['started_at']}-{s['position']}"
t = p["tasks"][0]
if t["kind"] == "multi_select":
    lab = {c["id"]: c["label"] for c in t["choices"]}; at.multiselect(key=f"{k}-{t['task_id']}").set_value([lab[x] for x in t["solution"]])
elif t["kind"] == "match":
    lab = {c["id"]: c["label"] for c in t["choices"]}
    for it in t["items"]:
        sol = t["solution"][it["id"]]; at.selectbox(key=f"{k}-{t['task_id']}-{it['id']}").set_value(lab[sol[0] if isinstance(sol, list) else sol])
elif t["kind"] == "numeric":
    for f in t["fields"]: at.text_input(key=f"{k}-{t['task_id']}-{f['id']}").set_value(str(f["answer"]))
at.radio(key=f"{k}-c").set_value("unsure"); at.button(key=f"{k}-save").click().run()
s = load(P["MOCK_PROGRESS_PATH"]); print(pid, "saved response tasks:", list(s["responses"].get(str(pos), {}).keys()))
# restart & check restore
at2 = app("Mock Exam"); print("restored after restart:", not at2.exception)
at2.checkbox(key=f"{k}-confirm").check(); at2.button(key=f"{k}-submit").click().run()
ph = load(P["PBQ_HISTORY_PATH"]); print("pbq history from mock:", [(r["pbq_id"], r["mode"], r["confidence"]) for r in ph or []])
r = at2.session_state["mock_result"]; print("unanswered", r["unanswered"], "pbq part", r["pbq"])
at2.run(); print("rerun no dup pbq:", len(load(P["PBQ_HISTORY_PATH"])) == len(ph or []), "mock records", len(load(P["MOCK_HISTORY_PATH"])))
