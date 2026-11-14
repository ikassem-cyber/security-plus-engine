import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from cli import *
sys.path.insert(0, str(REPO / "src"))
R = []
def check(name, cond, info=""):
    R.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name, str(info)[:300])
d = tmp("journeys")
for args in (["--progress"], ["--coverage"], ["--coverage", "1.2"], ["--readiness"], ["--lessons"], ["--lesson", "1.1"],
             ["--acronyms"], ["--acronyms", "HTTPS"], ["--pbq"], ["--review"]):
    rc, out, err = run(d, args)
    check(f"{' '.join(args)} rc0 no traceback", rc == 0 and "Traceback" not in err, (rc, err[-300:]))
check("read-only modes wrote nothing", list((d / "data/user").iterdir()) == [], list((d / "data/user").iterdir()))
rc, out, err = run(d, ["--exercise", "1.1"], stdin="1\n" * 50)
check("--exercise runs, saves nothing", "Traceback" not in err and list((d / "data/user").iterdir()) == [], err[-300:])
# quiz --adaptive --limit 2 : confidence asked before reveal
from security_plus_engine import main as m
rc, out, err = run(d, ["--adaptive", "--limit", "2", "--objective", "1.1"], stdin="1\n1\n2\nsure\n")
i_conf = out.find("Confidence"); i_rev = min([x for x in (out.find("Correct!"), out.find("Incorrect.")) if x >= 0] or [10**9])
check("quiz: confidence prompt precedes reveal", 0 <= i_conf < i_rev, (i_conf, i_rev))
check("quiz: 2 attempts saved with confidence", [a["confidence"] for a in load(d, "study_history.json")] == ["sure", "sure"])
check("quiz: shows explanation per option", out.count("Explanation:") == 2)
# adaptive session: 3 answers then q
rc, out, err = run(d, ["--adaptive-session", "1.1"], stdin="1\ns\n2\nu\n3\ng\nq\n")
check("--adaptive-session rc0", rc == 0 and "Traceback" not in err, err[-300:])
h = load(d, "study_history.json"); check("adaptive-session saved 3 more w/ interface cli", len(h) == 5 and all(r.get("interface") == "cli" for r in h[2:]), len(h))
seg = out.split("answer 1-4")[1] if "answer 1-4" in out else ""
check("adaptive-session: no 'Correct.'/'Incorrect.' before first answer prompt", "Correct." not in out.split("answer 1-4")[0] and "Incorrect." not in out.split("answer 1-4")[0])
# --review with due items (age history)
from datetime import datetime, timedelta, timezone
for r in h: r["timestamp"] = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
(d / "data/user/study_history.json").write_text(json.dumps(h))
rc, out, err = run(d, ["--review", "--limit", "1"], stdin="1\n1\n")
check("--review asks due item, saves", rc == 0 and len(load(d, "study_history.json")) == 6, (rc, out[:200], err[-200:]))
# --pbq each with blank first -> not saved; then reference-correct answers
from security_plus_engine import pbq as pe
def script(p, correct=True):
    v = pe.public_view(p); lines = []
    for t, vt in zip(p["tasks"], v["tasks"]):
        if t["kind"] == "match":
            for it in vt["items"]:
                s = t["solution"][it["id"]]; s = s[0] if isinstance(s, list) else s
                lines.append(str([c["id"] for c in vt["choices"]].index(s) + 1))
        elif t["kind"] == "multi_select":
            lines.append(" ".join(str([c["id"] for c in vt["choices"]].index(s) + 1) for s in t["solution"]))
        elif t["kind"] == "order":
            lines.append(" ".join(str([c["id"] for c in vt["items"]].index(s) + 1) for s in t["solution"]))
        elif t["kind"] == "numeric":
            lines += [str(f["answer"]) for f in t["fields"]]
        else:
            fields = ["action"] + vt["match_fields"]
            lines += [" ".join(r[f] for f in fields) for r in t["reference_solution"]]
            if len(t["reference_solution"]) < t["max_rules"]: lines.append("")
    return "\n".join(lines) + "\ns\n"
def blank(p):
    lines = []
    for t in p["tasks"]:
        if t["kind"] == "match": lines += [""] * len(t["items"])
        elif t["kind"] in ("multi_select", "order"): lines.append("")
        elif t["kind"] == "numeric": lines += [""] * len(t["fields"])
        else: lines.append("")
    return "\n".join(lines) + "\n"
n = 0
for p in pe.load_pbqs():
    rc, out, err = run(d, ["--pbq", p["pbq_id"]], stdin=blank(p))
    check(f"cli {p['pbq_id']} blank not saved", "not graded or saved" in out and len(load(d, "pbq_history.json") or []) == n, (rc, err[-200:]))
    pre = out
    rc, out, err = run(d, ["--pbq", p["pbq_id"]], stdin=script(p))
    n += 1
    before_conf = out.split("Confidence before")[0]
    leaks = [x[:30] for x in [p["debrief"]] + [v for t in p["tasks"] for v in (t.get("explanations") or {}).values()] if x in before_conf]
    check(f"cli {p['pbq_id']} no leak before confidence", not leaks, leaks)
    check(f"cli {p['pbq_id']} reference answer full marks + saved", f"Score: {sum(t['points'] for t in p['tasks'])}/" in out and len(load(d, "pbq_history.json")) == n, (out[out.find('Score'):][:80], err[-300:]))
# --mock: 90 items; answer first 2, flag, review, navigate, submit
rc, out, err = run(d, ["--mock"], stdin="a\n1\ns\nf\nr\np\np\ng 5\na\n2\ng\nn\ns\ny\n", timeout=600)
check("--mock rc0", rc == 0 and "Traceback" not in err, err[-400:])
pre = out.split("=== Mock exam result")[0]
from security_plus_engine.main import QUESTIONS
byid = {q.question_id: q for q in QUESTIONS}
leaks = [q.question_id for q in QUESTIONS if q.purpose == "assessment" and q.explanation in pre]
check("--mock no explanations before result", not leaks, leaks[:5])
check("--mock flag reported in review", "flagged: [" in out, out[out.find("Unanswered:"):][:120])
mh = load(d, "mock_exam_history.json"); check("--mock record saved", mh and len(mh) == 1 and mh[0]["unanswered"] == 88, mh and mh[0]["unanswered"])
# --study 1.1: read section 1, answer first KC, then EOF (interrupt), resume
rc, out, err = run(d, ["--study", "1.1"], stdin="\n1\n1\n")
check("--study interrupted by EOF exits cleanly", "Traceback" not in err and "Stopped" in out, (rc, out[-200:], err[-200:]))
lp = load(d, "learning_progress.json"); check("--study progress saved", lp and "1.1" in lp["objectives"], lp and lp["objectives"].get("1.1", {}).get("phase"))
rc, out2, err = run(d, ["--study", "1.1"], stdin="")
check("--study resumes where left off", "Resuming objective 1.1" in out2, out2[:300])
check("--study KC answers not in quiz history", len(load(d, "study_history.json")) == 6)
print("SUMMARY", sum(ok for _, ok in R), "/", len(R)); print("FAILS", [n for n, ok in R if not ok])
