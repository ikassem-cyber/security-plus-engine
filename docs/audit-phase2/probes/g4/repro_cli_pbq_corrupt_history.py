"""Repro: --pbq with an unreadable study_history.json grades and shows full feedback, then crashes with a traceback
before saving the PBQ attempt (the attempt is lost; first-attempt evidence cannot be recreated)."""
import sys; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from cli import *
d = tmp("pbqcorrupt"); (d / "data/user/study_history.json").write_text("{not json")
rc, out, err = run(d, ["--pbq", "PBQ-0003"], "1\n2\n4\n5\n6\n7\n1 2 3 5 6\ns\n")
print("rc", rc, "| feedback shown:", "Debrief:" in out, "| traceback:", err.strip().splitlines()[-1] if err else None)
print("pbq_history.json exists:", (d / "data/user/pbq_history.json").exists())
