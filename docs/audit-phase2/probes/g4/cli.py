"""CLI journeys as subprocesses: cwd = fresh temp dir so every relative data/user/* path lands there."""
import sys, os, json, subprocess, tempfile, signal, time
from pathlib import Path
REPO = Path("/home/kassemi/projects/security-plus-engine"); SCR = Path(__file__).parent
ENV = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONUNBUFFERED": "1"}
def tmp(name):
    d = Path(tempfile.mkdtemp(prefix="cli-" + name + "-", dir=SCR / "runs")); (d / "data/user").mkdir(parents=True); return d
def run(d, args, stdin="", timeout=300):
    p = subprocess.run([sys.executable, "-m", "security_plus_engine.main", *args], cwd=d, env=ENV, input=stdin,
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr
def load(d, name):
    p = d / "data/user" / name
    return json.loads(p.read_text()) if p.exists() else None
