"""AppTest: every page with malformed-but-list history files (temp paths only)."""
import json, tempfile
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from security_plus_engine import web_service as ws
APP = str(Path(ws.__file__).with_name("web_app.py"))
PAGES = ["Dashboard", "Adaptive Quiz", "Spaced Review", "Progress Analytics", "Adaptive Session", "PBQ Practice",
         "Mock Exam", "Readiness"]
for fname, content in [("HISTORY_PATH", [1, "x"]), ("HISTORY_PATH", [{"question_id": 5}]),
                       ("HISTORY_PATH", [{"question_id": "Q0001", "concept_id": "4.1-C01", "answer": 2, "correct": True,
                                          "timestamp": "2025-01-01T00:00:00Z"}]),
                       ("MOCK_HISTORY_PATH", [{"items": 5}]), ("MOCK_HISTORY_PATH", [{"record_type": "mock_exam"}]),
                       ("PBQ_HISTORY_PATH", [{"pbq_id": "PBQ-0001"}]), ("PBQ_HISTORY_PATH", [{"pbq_id": 7, "fraction": "x"}])]:
    d = Path(tempfile.mkdtemp())
    paths = {"HISTORY_PATH": d / "h.json", "PBQ_HISTORY_PATH": d / "p.json", "MOCK_HISTORY_PATH": d / "m.json",
             "MOCK_PROGRESS_PATH": d / "prog.json"}
    paths[fname].write_text(json.dumps(content))
    with patch.multiple(ws, **paths):
        at = AppTest.from_file(APP, default_timeout=120).run()
        res = []
        for page in PAGES:
            at.sidebar.radio(key="page").set_value(page).run()
            if page == "Adaptive Session" and not at.exception:
                at.button(key="adaptive-start").click().run()
            if page == "Mock Exam" and not at.exception and any(b.key == "mock-start" for b in at.button):
                at.selectbox(key="mock-size").set_value(10).run()
                at.button(key="mock-start").click().run()
            if at.exception:
                res.append(f"{page}: EXC {at.exception[0].message[:70]}")
            elif at.error:
                res.append(f"{page}: error-shown")
        print(fname, json.dumps(content)[:60], "->", res or "all ok")
