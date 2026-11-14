"""Adversarial probes of web_service mock-progress validator/loader, pbq.is_blank_response, score_session."""
import json, os, tempfile, copy
from pathlib import Path
from datetime import datetime, timezone
from security_plus_engine import web_service as ws, pbq, mock_exam

d = Path(tempfile.mkdtemp())
base = {"form": {"items": [{"kind": "mcq", "id": "Q0001", "unseen": True}, {"kind": "pbq", "id": "PBQ-0003", "unseen": True}],
                 "duration_minutes": 90, "seed": 1, "exam_code": "SY0-701"},
        "started_at": datetime.now(timezone.utc).isoformat(), "responses": {}, "confidence": {}, "flagged": [], "position": 0}

def trial(name, mutate, ids=..., pids=...):
    s = copy.deepcopy(base); mutate(s)
    p = d / f"{name}.json"; p.write_text(json.dumps(s) if not isinstance(s, str) else s)
    try:
        r = ws.load_mock_progress(p, ids, pids)
        out = "ACCEPTED" if r is not None else "None"
    except ws.HistoryError as e:
        out = "HistoryError: " + str(e)[:90]
    except Exception as e:
        out = f"RAW {type(e).__name__}: {e}"
    print(f"{name:28} {out}")

def setk(path, val):
    def f(s):
        cur = s
        for k in path[:-1]: cur = cur[k]
        cur[path[-1]] = val
    return f

trial("valid", lambda s: None)
trial("tz+14 near max", setk(["started_at"], "9999-12-31T23:00:00+14:00"))
trial("tz-10 overflow", setk(["started_at"], "9999-12-31T20:00:00-10:00"))
trial("future 2030", setk(["started_at"], "2030-01-01T00:00:00+00:00"))
trial("naive started", setk(["started_at"], "2026-11-07T00:00:00"))
trial("Z started", setk(["started_at"], "2026-11-07T00:00:00Z"))
trial("arabic digit key", setk(["responses"], {"٠": 2}))
trial("leading zero key", setk(["responses"], {"00": 2, "0": 3}))
trial("pbq dup multi", setk(["responses"], {"1": {"T2": ["c1", "c1"]}}))
trial("pbq wrong shape", setk(["responses"], {"1": {"T1": ["x"], "T2": {"a": "b"}}}))
trial("pbq null task", setk(["responses"], {"1": {"T1": None}}))
trial("pbq empty dict", setk(["responses"], {"1": {}}))
trial("mcq resp on pbq dict", setk(["responses"], {"0": {"T1": {}}}))
trial("mcq 5", setk(["responses"], {"0": 5}))
trial("bool dur", setk(["form", "duration_minutes"], True))
trial("float pos", setk(["position"], 0.0))
trial("seed list", setk(["form", "seed"], [1]))
trial("unknown pbq id", setk(["form", "items"], [{"kind": "pbq", "id": "PBQ-9999", "unseen": True}]), {"Q0001"}, {"PBQ-0003"})
trial("kc id as mcq", setk(["form", "items"], [{"kind": "mcq", "id": "NOPE", "unseen": True}]))  # no id check by default
trial("not json", lambda s: None)
(d / "dirprog").mkdir()
try:
    ws.load_mock_progress(d / "dirprog"); print("dir: none")
except ws.HistoryError as e: print("dir: HistoryError")
except Exception as e: print(f"dir progress path: RAW {type(e).__name__}")
(d / "dirhist").mkdir()
try:
    ws.read_pbq_history(d / "dirhist")
except ws.HistoryError: print("dir pbq hist: HistoryError")
except Exception as e: print(f"dir pbq hist: RAW {type(e).__name__}")
# Non-UTF8 bytes
(d / "bin.json").write_bytes(b"\xff\xfe[")
try: ws.read_pbq_history(d / "bin.json")
except ws.HistoryError: print("binary pbq hist: HistoryError")
except Exception as e: print(f"binary pbq hist: RAW {type(e).__name__}")

print("--- is_blank_response")
for v in [{}, {"T1": {}}, {"T1": []}, {"T1": {"a": " "}}, {"T1": [{"action": "", "src": " "}]}, {"T1": [{}]},
          {"T1": 0}, {"T1": False}, {"T1": {"a": "x"}}, None, "", [], {"T1": [{"action": "allow"}]}]:
    print(repr(v), pbq.is_blank_response(v))

print("--- score_session blank PBQ / weird responses")
qs = {q.question_id: q for q in __import__("security_plus_engine.main", fromlist=["QUESTIONS"]).QUESTIONS}
pbqs = {p["pbq_id"]: p for p in pbq.load_pbqs()}
prof = mock_exam.load_profile()
for resp in [{}, {"T1": {}, "T2": []}, {"T1": {"x": " "}}, {"T1": {"I1": "c1"}}]:
    s = mock_exam.MockExamSession(base["form"], datetime.now(timezone.utc), {1: resp}, {1: "sure"})
    s.submit(datetime.now(timezone.utc))
    r = mock_exam.score_session(s, qs, pbqs, prof)
    row = r["items"][1]
    print(resp, "answered=", row["answered"], "points=", row["points"], "unanswered=", r["unanswered"])
