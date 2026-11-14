"""Repro (web): study_history.json that is a JSON list but holds non-objects (["x", 1]) crashes every page with an
uncaught AttributeError; [{}] crashes Adaptive Quiz Start with KeyError 'concept_id'; PermissionError/IsADirectoryError
on pbq/mock history or mock progress crash PBQ, Mock, Readiness and Adaptive Session pages."""
import sys, os; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("repro_web_entries"); P = web_env(d)
def show(label, at): print(label, "->", [str(e.value)[:90] for e in at.exception] or "no exception", [str(e.value)[:60] for e in at.error])
Path(P["HISTORY_PATH"]).write_text('["x", 1]')
from streamlit.testing.v1 import AppTest
at = AppTest.from_file(APP, default_timeout=120).run(); show("study_history ['x',1], Dashboard", at)
Path(P["HISTORY_PATH"]).write_text('[{}]')
at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio(key="page").set_value("Adaptive Quiz").run()
at.button(key="quiz-start").click().run(); show("study_history [{}], Adaptive Quiz Start", at)
Path(P["HISTORY_PATH"]).unlink()
Path(P["PBQ_HISTORY_PATH"]).write_text("[]"); os.chmod(P["PBQ_HISTORY_PATH"], 0)
for page in ("PBQ Practice", "Readiness"):
    at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio(key="page").set_value(page).run()
    if page == "PBQ Practice":
        a = at.session_state["pbq"]["attempt_id"]; ms = at.multiselect(key=f"pbq-{a}-T1"); ms.set_value([ms.options[0]])
        at.radio(key=f"pbq-conf-{a}").set_value("sure"); at.button(key=f"pbq-submit-{a}").click().run()
    show(f"pbq_history chmod 000, {page}", at)
os.chmod(P["PBQ_HISTORY_PATH"], 0o600)
Path(P["MOCK_PROGRESS_PATH"]).mkdir()
at = AppTest.from_file(APP, default_timeout=120).run(); at.sidebar.radio(key="page").set_value("Mock Exam").run(); show("mock progress is a directory, Mock Exam", at)
