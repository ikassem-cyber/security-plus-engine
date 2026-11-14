"""Repro: a CLI quiz (unlocked, stale in-memory history) overwrites an attempt saved concurrently by the locked
web/CLI-adaptive path. Runs in a temp cwd so the relative data/user path never touches the repository."""
import os, json, tempfile, builtins, io, contextlib
from pathlib import Path
tmp = tempfile.mkdtemp(); os.chdir(tmp)
from security_plus_engine import main, web_service as ws
q_other = next(q for q in main.QUESTIONS if q.question_id == "Q0500")
answers = iter(["1", "1", "1", "1"])
calls = {"n": 0}
def fake_input(prompt=""):
    calls["n"] += 1
    if calls["n"] == 3:  # after the first quiz answer was saved: another session appends one attempt (locked path)
        ws.record_attempt(q_other, 1, "sure", "concurrent-1", Path("data/user/study_history.json"))
        print("[concurrent] web saved; file now has", len(json.loads(Path("data/user/study_history.json").read_text())))
    return next(answers)
builtins.input = fake_input
with contextlib.redirect_stdout(io.StringIO()):
    main.run_quiz(limit=2)
final = json.loads(Path("data/user/study_history.json").read_text())
print("final records:", len(final), "concurrent attempt present:", any(r.get("attempt_id") == "concurrent-1" for r in final))
