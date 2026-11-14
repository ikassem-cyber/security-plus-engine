import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from cli import *
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, str(info)[:400])
def interrupt(args, feed, wait_for, sig=signal.SIGINT):
    d = tmp("int")
    p = subprocess.Popen([sys.executable, "-m", "security_plus_engine.main", *args], cwd=d, env=ENV, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p.stdin.write(feed); p.stdin.flush()
    time.sleep(wait_for)
    p.send_signal(sig)
    try: out, err = p.communicate(timeout=60)
    except subprocess.TimeoutExpired: p.kill(); out, err = p.communicate()
    return d, p.returncode, out, err
for args, feed, label in ((["--limit", "3"], "1\nsure\n", "quiz"), (["--review"], "", "review-empty"),
                          (["--adaptive-session"], "1\ns\n", "adaptive-session"), (["--mock"], "a\n1\ns\n", "mock"),
                          (["--pbq", "PBQ-0003"], "1\n", "pbq"), (["--study", "1.2"], "\n", "study"), (["--exercise", "1.1"], "", "exercise")):
    d, rc, out, err = interrupt(args, feed, 6)
    files = {f.name: (len(json.loads(f.read_text())) if f.suffix == ".json" and f.read_text().strip().startswith("[") else "obj") for f in (d / "data/user").iterdir() if f.is_file()}
    tb = "Traceback" in err
    check(f"SIGINT {label}: no traceback", not tb, err.strip().splitlines()[-1:] if err else "")
    print("    rc", rc, "files", files, "| tail:", out.strip().splitlines()[-1:] if out.strip() else "")
# SIGKILL mid quiz after 1 answer: history must be valid JSON
d, rc, out, err = interrupt(["--limit", "3"], "1\nsure\n", 6, signal.SIGKILL)
h = load(d, "study_history.json"); check("SIGKILL quiz: history valid with 1 attempt", h is not None and len(h) == 1, h and len(h))
d, rc, out, err = interrupt(["--mock"], "a\n1\ns\na\n2\ng\n", 8, signal.SIGKILL)
check("SIGKILL mock: any resumable progress?", (d / "data/user/mock_exam_in_progress.json").exists(), list((d / "data/user").iterdir()))
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
