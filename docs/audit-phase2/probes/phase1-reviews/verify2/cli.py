import json, tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from security_plus_engine import exam_cli, pbq, mock_exam, main
d = Path(tempfile.mkdtemp())
ph = d/"p.json"
out = []
rc = exam_cli.run_pbq("PBQ-0001", ask=lambda p: "", out=out.append, history_path=ph)
print("run_pbq blank rc", rc, "saved", ph.exists(), out[-1])
# mock: answer PBQ blank, then submit
qs = main.QUESTIONS if hasattr(main, "QUESTIONS") else None
from security_plus_engine import web_service as ws
pool = ws.assessment_pool()
calls = {}
orig = mock_exam.assemble_form
def spy(*a, **k):
    calls["n"] = len(a[0]); calls["statuses"] = {(q.content_review or {}).get("status") for q in a[0]}; calls["mh"] = k.get("mock_history")
    return orig(*a, **k)
mh = d/"m.json"; mh.write_text(json.dumps([]))
script = iter(["g 1"])
# find pbq index after assembling: use spy to capture form
forms = {}
def spy2(*a, **k):
    f = spy(*a, **k); forms["f"] = f; return f
seq = []
def ask(prompt):
    f = forms["f"]
    if not seq:
        idx = next(i for i, it in enumerate(f["items"]) if it["kind"] == "pbq")
        seq.extend([f"g {idx+1}", "a"] + [""] * 50)
        seq.append("STOP")
    v = seq.pop(0) if seq else "s"
    if v == "STOP":
        seq.clear(); seq.extend(["s", "y"]); v = seq.pop(0)
    if prompt.startswith("> ") and v == "" : return "s"
    return v
now = lambda: datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
with patch.object(mock_exam, "assemble_form", spy2):
    o = []
    rc = exam_cli.run_mock(pool, ask=ask, out=o.append, now=now, study_history_path=d/"h.json", pbq_history_path=ph,
                           mock_history_path=mh, seed=1, total_items=10, pbq_count=1)
print("mock rc", rc, "validated n", calls["n"], "pool", len(pool), "statuses", calls["statuses"], "mock_history passed", calls["mh"] is not None)
print([l for l in o if "Nothing entered" in l][:1])
print("pbq history after mock", json.loads(ph.read_text()) if ph.exists() else None)
