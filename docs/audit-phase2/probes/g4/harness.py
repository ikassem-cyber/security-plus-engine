"""Shared harness: every path redirected to a fresh temp dir; cwd moved there too so any relative data/user path lands in temp."""
import os, sys, json, tempfile, re
from pathlib import Path
from unittest.mock import patch
REPO = Path("/home/kassemi/projects/security-plus-engine")
sys.path.insert(0, str(REPO / "src"))
SCR = Path(__file__).parent
RUNS = SCR / "runs"

def tempdir(name):
    d = Path(tempfile.mkdtemp(prefix=name + "-", dir=RUNS))
    (d / "data" / "user").mkdir(parents=True)
    os.chdir(d)
    return d

def web_env(d):
    from security_plus_engine import web_service as ws, history, pbq, mock_exam, workflow
    u = d / "data" / "user"
    paths = {"HISTORY_PATH": u / "study_history.json", "PBQ_HISTORY_PATH": u / "pbq_history.json",
             "MOCK_HISTORY_PATH": u / "mock_exam_history.json", "MOCK_PROGRESS_PATH": u / "mock_exam_in_progress.json"}
    ps = [patch.object(ws, k, v) for k, v in paths.items()]
    for p in ps: p.start()
    assert Path.cwd() == d
    return paths

APP = str(REPO / "src/security_plus_engine/web_app.py")

def app(page=None, timeout=120):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=timeout).run()
    assert not at.exception, at.exception
    if page:
        at.sidebar.radio(key="page").set_value(page).run()
    return at

KINDS = ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader", "code", "title", "text",
         "exception", "metric", "table", "dataframe", "expander", "json", "latex")

def all_text(at):
    """Everything rendered: element values, widget labels/options/help, table cells."""
    out = []
    for node in walk(at._tree):
        for attr in ("value", "label", "help", "body", "options", "placeholder", "caption"):
            try:
                v = getattr(node, attr, None)
            except Exception:
                v = None
            if v is None: continue
            out.append(str(v))
        proto = getattr(node, "proto", None)
        if proto is not None:
            try: out.append(str(proto))
            except Exception: pass
    return "\n".join(out)

def walk(node):
    yield node
    children = getattr(node, "children", None)
    if isinstance(children, dict):
        for c in children.values():
            yield from walk(c)

def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None
