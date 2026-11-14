"""AppTest probes of the Mock Exam page with validator-accepted but unusual in-progress files (temp paths only)."""
import json, tempfile, copy
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from security_plus_engine import web_service as ws

APP = str(Path(ws.__file__).with_name("web_app.py"))
base = {"form": {"items": [{"kind": "mcq", "id": "Q0001", "unseen": True}, {"kind": "pbq", "id": "PBQ-0003", "unseen": True},
                           {"kind": "pbq", "id": "PBQ-0001", "unseen": True}],
                 "duration_minutes": 90, "seed": 1, "exam_code": "SY0-701"},
        "started_at": datetime.now(timezone.utc).isoformat(), "responses": {}, "confidence": {}, "flagged": [], "position": 0}

def run(name, mutate, setup=None):
    d = Path(tempfile.mkdtemp())
    paths = {"HISTORY_PATH": d / "h.json", "PBQ_HISTORY_PATH": d / "p.json", "MOCK_HISTORY_PATH": d / "m.json",
             "MOCK_PROGRESS_PATH": d / "prog.json"}
    s = copy.deepcopy(base); mutate(s)
    paths["MOCK_PROGRESS_PATH"].write_text(json.dumps(s))
    if setup: setup(paths)
    with patch.multiple(ws, **paths):
        at = AppTest.from_file(APP, default_timeout=120).run()
        at.sidebar.radio(key="page").set_value("Mock Exam").run()
        exc = at.exception
        msg = f"EXCEPTION {exc[0].message[:150]}" if exc else "ok"
        warn = [w.value[:100] for w in at.warning] + [e.value[:100] for e in at.error]
        print(f"{name:26} {msg} | warnings={warn}")
        return at, paths

run("tz+14 near max", lambda s: s.update(started_at="9999-12-31T23:00:00+14:00"))
run("pbq dup multi restore", lambda s: s.update(position=1, responses={"1": {"T2": ["c1", "c1"]}}, confidence={"1": "sure"}))
run("arabic digit key", lambda s: s.update(responses={"٠": 2}, confidence={"٠": "sure"}))
run("rules restore odd", lambda s: s.update(position=2, responses={"2": {"T2": [{"action": "allow", "zzz": "q"}]}}))
at, paths = run("future 2030", lambda s: s.update(started_at="2030-01-01T00:00:00+00:00"))
def mkdir(p):
    p["MOCK_PROGRESS_PATH"].unlink(); p["MOCK_PROGRESS_PATH"].mkdir()
run("progress path is dir", lambda s: None, mkdir)
def pbqdir(p):
    p["PBQ_HISTORY_PATH"].mkdir()
run("pbq history is dir", lambda s: None, pbqdir)
