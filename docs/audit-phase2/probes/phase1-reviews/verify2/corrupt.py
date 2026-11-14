import os, tempfile, uuid
from pathlib import Path
from unittest.mock import patch
from security_plus_engine import web_service as ws, exam_cli
d = Path(tempfile.mkdtemp()); p = d/"mp.json"
names = []
for i in range(5):
    p.write_text("{bad%d" % i)
    try: ws.load_mock_progress(p)
    except ws.HistoryError as e: pass
print("distinct kept copies:", len(list(d.glob("mp.json.corrupt-*"))), "contents preserved:", sorted(x.read_text() for x in d.glob("mp.json.corrupt-*")))
p.write_text("{bad")
with patch.object(os, "link", side_effect=FileNotFoundError):
    print("race FileNotFoundError ->", ws.load_mock_progress(p))
# forced name collision
class U: hex = "deadbeefdeadbeef"
with patch.object(uuid, "uuid4", return_value=U()):
    from datetime import datetime
    p.write_text("{new")
    existing = None
    # pre-create a target with any stamp: patch datetime via strftime is hard; instead patch Path.exists for the kept check
    with patch.object(os, "link", side_effect=FileExistsError):
        try: ws.load_mock_progress(p); print("no error")
        except ws.HistoryError as e: print("collision HistoryError", e)
        except FileExistsError: print("collision -> uncaught FileExistsError (but original left in place:", p.exists(), ")")
with patch.object(os, "link", side_effect=PermissionError(1, "Operation not permitted")):
    try: ws.load_mock_progress(p)
    except ws.HistoryError as e: print("no-hardlink FS -> HistoryError")
    except PermissionError as e: print("no-hardlink FS -> uncaught PermissionError; file left:", p.exists())
# run_adaptive_session HistoryError on save
d2 = Path(tempfile.mkdtemp())
answers = iter(["1", "s"] * 5 + ["q"])
with patch.object(ws, "record_attempt", side_effect=ws.HistoryError("boom")):
    o = []
    rc = exam_cli.run_adaptive_session(ws.assessment_pool(), ask=lambda _: next(answers), out=o.append, history_path=d2/"h.json", pbq_history_path=d2/"p.json", limit=2)
    print("adaptive rc", rc, o[-1][:80])
