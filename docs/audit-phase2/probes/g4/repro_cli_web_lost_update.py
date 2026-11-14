"""Repro: CLI quiz (run_quiz) keeps a stale in-memory history and rewrites the whole file after each answer, so an
attempt saved by the web UI (or --adaptive-session) during the quiz is silently lost."""
import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from cli import *
sys.path.insert(0, str(REPO / "src"))
d = tmp("lostupdate")
p = subprocess.Popen([sys.executable, "-m", "security_plus_engine.main", "--limit", "2", "--objective", "1.1"], cwd=d, env=ENV,
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
p.stdin.write("1\nsure\n"); p.stdin.flush(); time.sleep(6)
from security_plus_engine import web_service as ws
q = ws.questions_by_id()["Q2351"] if "Q2351" in ws.questions_by_id() else ws.assessment_pool("2.1")[0]
ws.record_attempt(q, 1, "sure", "web-attempt-1", path=d / "data/user/study_history.json")
print("after web save:", [r["question_id"] for r in load(d, "study_history.json")])
out, err = p.communicate("1\nsure\n", timeout=120)
h = load(d, "study_history.json")
print("after CLI 2nd answer:", [r["question_id"] for r in h])
print("RESULT:", "LOST web attempt" if not any(r.get("attempt_id") == "web-attempt-1" for r in h) else "kept")
