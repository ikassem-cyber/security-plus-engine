import sys, hashlib, shutil; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from cli import *
VARIANTS = {"invalid_json": "{not json", "empty": "", "partial": '[{"question_id": "Q0034", "an', "dict": '{"a":1}',
            "list_of_str": '["x", 1]', "missing_fields": "[{}]", "permission": "PERM", "directory": "DIR"}
FILES = ["study_history.json", "pbq_history.json", "mock_exam_history.json", "learning_progress.json"]
MODES = {"quiz": (["--limit", "1"], "1\nsure\n"), "adaptive-quiz": (["--adaptive", "--limit", "1"], "1\nsure\n"),
         "review": (["--review"], ""), "progress": (["--progress"], ""), "coverage": (["--coverage"], ""),
         "readiness": (["--readiness"], ""), "adaptive-session": (["--adaptive-session"], "1\ns\nq\n"),
         "pbq": (["--pbq", "PBQ-0003"], "1\n2\n4\n5\n6\n7\n1 2 3 5 6\ns\n"), "mock": (["--mock"], "s\ny\n"),
         "study": (["--study", "1.1"], "\n")}
d = tmp("corrupt"); res = []
def fp(p):
    if p.is_dir(): return "DIR"
    if not p.exists(): return None
    try: return hashlib.sha256(p.read_bytes()).hexdigest()
    except PermissionError: return "PERM"
for f in FILES:
    for v, content in VARIANTS.items():
        if f == "learning_progress.json" and v in ("list_of_str", "missing_fields"): continue
        for mode, (args, stdin) in MODES.items():
            u = d / "data/user"; shutil.rmtree(u, ignore_errors=True)
            if u.exists(): os.system(f"chmod -R u+rwx {u}; rm -rf {u}")
            u.mkdir(parents=True); p = u / f
            if content == "DIR": p.mkdir()
            elif content == "PERM": p.write_text("[]"); os.chmod(p, 0)
            else: p.write_text(content)
            before = fp(p)
            rc, out, err = run(d, args, stdin, timeout=300)
            after = fp(p)
            tb = err.strip().splitlines()[-1] if "Traceback" in err else ""
            res.append(dict(file=f, variant=v, mode=mode, rc=rc, traceback=tb, changed=before != after, tail=out.strip().splitlines()[-1:] if out.strip() else []))
            if tb or before != after: print("ISSUE", f, v, mode, "rc", rc, "TB:", tb[:110], "changed" if before != after else "")
            if content == "PERM": os.chmod(p, 0o600)
Path(SCR / "cli_corrupt_results.json").write_text(json.dumps(res, indent=1))
print("cases", len(res), "tracebacks", sum(bool(r["traceback"]) for r in res), "changed", sum(r["changed"] for r in res))
