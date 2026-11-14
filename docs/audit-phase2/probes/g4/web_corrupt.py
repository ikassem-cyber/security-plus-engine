import sys, os, hashlib, stat, shutil; sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from harness import *
d = tempdir("web_corrupt"); P = web_env(d)
from security_plus_engine import web_service as ws
valid_rec = {"question_id": "Q0034", "objective_id": "1.1", "concept_id": "1.1-C01", "answer": 1, "correct": True,
             "confidence": "sure", "timestamp": "2026-11-01T00:00:00+00:00"}
VARIANTS = {
    "invalid_json": "{not json", "empty": "", "partial_write": '[{"question_id": "Q0034", "answ', "dict": '{"a": 1}',
    "list_of_str": '["x", 1]', "null": "null",
    "wrong_types": json.dumps([{"question_id": 5, "answer": "x", "correct": "yes", "confidence": 7, "timestamp": 12345,
                                "concept_id": None, "objective_id": []}]),
    "unknown_qid": json.dumps([{**valid_rec, "question_id": "Q9999999", "concept_id": "9.9-C99"}]),
    "bad_timestamp": json.dumps([{**valid_rec, "timestamp": "not-a-date"}]),
    "missing_fields": json.dumps([{}]),
    "nan": '[{"question_id": "Q0034", "answer": NaN, "timestamp": "2026-11-01T00:00:00+00:00"}]',
    "permission_denied": "PERM", "directory": "DIR",
}
PAGES = ("Dashboard", "Study", "Adaptive Session", "Adaptive Quiz", "Spaced Review", "PBQ Practice", "Mock Exam", "Readiness", "Progress Analytics")
results = []
def fingerprint(p):
    p = Path(p)
    if p.is_dir(): return "DIR"
    if not p.exists(): return None
    try: return hashlib.sha256(p.read_bytes()).hexdigest()
    except PermissionError: return "PERM:" + oct(p.stat().st_mode)

def setup(target, variant):
    for p in P.values():
        p = Path(p)
        if p.is_dir(): shutil.rmtree(p)
        elif p.exists(): os.chmod(p, 0o600); p.unlink()
    for f in d.joinpath("data/user").glob("*corrupt*"): f.unlink()
    p = Path(P[target]); v = VARIANTS[variant]
    if v == "DIR": p.mkdir()
    elif v == "PERM": p.write_text("[]"); os.chmod(p, 0)
    else: p.write_text(v)

def interact(at, page):
    """Push the page's main action so writes are attempted."""
    try:
        if page == "Adaptive Quiz": at.button(key="quiz-start").click().run()
        elif page == "Spaced Review": at.button(key="review-start").click().run()
        elif page == "Adaptive Session": at.button(key="adaptive-start").click().run()
        elif page == "Mock Exam":
            b = [x for x in at.button if x.key == "mock-start"]
            if b: b[0].click().run()
        elif page == "PBQ Practice":
            st = at.session_state["pbq"]; a = st["attempt_id"]
            at.multiselect(key=f"pbq-{a}-T1").set_value([at.multiselect(key=f"pbq-{a}-T1").options[0]])
            at.radio(key=f"pbq-conf-{a}").set_value("sure"); at.button(key=f"pbq-submit-{a}").click().run()
        if page in ("Adaptive Quiz", "Spaced Review") and any((r.key or "").startswith("answer-") for r in at.radio):
            next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(1)
            next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value("sure")
            next(b for b in at.button if b.label == "Submit answer").click().run()
        if page == "Adaptive Session" and any((r.key or "").startswith("answer-") for r in at.radio):
            next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(1)
            next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value("sure")
            next(b for b in at.button if b.label == "Submit answer").click().run()
    except Exception as e:
        return f"harness:{type(e).__name__}:{e}"[:120]
    return None

for target in ("HISTORY_PATH", "PBQ_HISTORY_PATH", "MOCK_HISTORY_PATH", "MOCK_PROGRESS_PATH"):
    for variant in VARIANTS:
        for page in PAGES:
            setup(target, variant)
            before = fingerprint(P[target])
            try:
                at = app(None); at.sidebar.radio(key="page").set_value(page).run()
                exc = [str(e.value)[:160] for e in at.exception]
                h = interact(at, page) if not exc else None
                exc += [str(e.value)[:160] for e in at.exception if str(e.value)[:160] not in exc]
                errs = [str(e.value)[:100] for e in at.error] + [str(w.value)[:100] for w in at.warning if "could not" in str(w.value).lower() or "corrupt" in str(w.value).lower() or "resumed" in str(w.value).lower()]
            except Exception as e:
                exc, h, errs = [f"RUNNER {type(e).__name__}: {e}"[:160]], None, []
            after = fingerprint(P[target])
            kept = list(d.joinpath("data/user").glob("*corrupt*"))
            changed = before != after
            results.append({"target": target, "variant": variant, "page": page, "exception": exc, "harness": h,
                            "errors": errs[:2], "file_changed": changed, "kept_aside": [k.name for k in kept]})
            if exc or (changed and not kept):
                print("ISSUE", target, variant, page, "EXC=", exc[:1], "changed=", changed, "kept=", [k.name for k in kept][:1])
for p in P.values():
    p = Path(p)
    if p.exists() and not p.is_dir(): os.chmod(p, 0o600)
Path(SCR / "web_corrupt_results.json").write_text(json.dumps(results, indent=1))
print("cases", len(results), "with exception", sum(bool(r["exception"]) for r in results),
      "changed w/o keep", sum(r["file_changed"] and not r["kept_aside"] for r in results))
