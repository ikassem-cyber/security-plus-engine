import copy, json, sys, tempfile, traceback
from pathlib import Path
from unittest.mock import patch
from security_plus_engine import web_service as ws, pbq as pbq_engine
from streamlit.testing.v1 import AppTest
APP = str(Path(ws.__file__).with_name("web_app.py"))
d = Path(tempfile.mkdtemp())
paths = {"HISTORY_PATH": d/"h.json", "PBQ_HISTORY_PATH": d/"p.json", "MOCK_HISTORY_PATH": d/"m.json", "MOCK_PROGRESS_PATH": d/"mp.json"}
for k, v in paths.items(): patch.object(ws, k, v).start()
qid = sorted(ws.questions_by_id())[0]
pbqs = pbq_engine.load_pbqs(); pid = pbqs[0]["pbq_id"]
tasks = {t["task_id"]: t["kind"] for t in pbqs[0]["tasks"]}
print("pbq", pid, tasks)
base = {"form": {"items": [{"kind": "mcq", "id": qid, "unseen": True}, {"kind": "pbq", "id": pid, "unseen": True}],
                 "duration_minutes": 90, "seed": 1, "exam_code": "SY0-701"},
        "started_at": "2026-11-07T00:00:00+00:00", "responses": {}, "confidence": {}, "flagged": [], "position": 0}
def mut(f):
    s = copy.deepcopy(base); f(s); return s
first_task = next(iter(tasks))
cases = {
 "valid": base,
 "item_not_dict": mut(lambda s: s["form"]["items"].__setitem__(0, 1)),
 "id_int": mut(lambda s: s["form"]["items"][0].__setitem__("id", 5)),
 "resp_key_x": mut(lambda s: s["responses"].__setitem__("x", 1)),
 "resp_key_oob": mut(lambda s: s["responses"].__setitem__("5", 1)),
 "resp_key_super2": mut(lambda s: s["responses"].__setitem__("²", 1)),
 "resp_key_fullwidth1": mut(lambda s: (s["responses"].__setitem__("１", {first_task: None}))),
 "mcq_ans_str": mut(lambda s: s["responses"].__setitem__("0", "1")),
 "mcq_ans_bool": mut(lambda s: s["responses"].__setitem__("0", True)),
 "conf_bad": mut(lambda s: s["confidence"].__setitem__("0", "maybe")),
 "conf_list": mut(lambda s: s["confidence"].__setitem__("0", ["sure"])),
 "flag_str": mut(lambda s: s.__setitem__("flagged", ["0"])),
 "no_duration": mut(lambda s: s["form"].pop("duration_minutes")),
 "no_seed": mut(lambda s: s["form"].pop("seed")),
 "no_exam_code": mut(lambda s: s["form"].pop("exam_code")),
 "huge_duration": mut(lambda s: s["form"].__setitem__("duration_minutes", 10**12)),
 "no_unseen": mut(lambda s: s["form"]["items"][0].pop("unseen")),
 "pbq_resp_unhashable": mut(lambda s: (s.__setitem__("position", 1), s["responses"].__setitem__("1", {first_task: {"a": [1]}}), s["confidence"].__setitem__("1","sure"))),
 "pbq_resp_list_unhashable": mut(lambda s: (s.__setitem__("position", 1), s["responses"].__setitem__("1", {first_task: [[1]]}), s["confidence"].__setitem__("1","sure"))),
 "pbq_resp_int": mut(lambda s: (s.__setitem__("position", 1), s["responses"].__setitem__("1", {first_task: 5}), s["confidence"].__setitem__("1","sure"))),
 "pbq_resp_blank": mut(lambda s: (s["responses"].__setitem__("1", {}), s["confidence"].__setitem__("1","sure"))),
 "started_future": mut(lambda s: s.__setitem__("started_at", "9999-12-31T23:00:00+00:00")),
}
only = sys.argv[1:] or list(cases)
for name in only:
    for f in d.glob("*"): f.unlink()
    paths["MOCK_PROGRESS_PATH"].write_text(json.dumps(cases[name], ensure_ascii=False))
    try:
        at = AppTest.from_file(APP, default_timeout=90).run()
        at.sidebar.radio(key="page").set_value("Mock Exam").run()
        render_exc = [str(e.value)[:150] for e in at.exception]
        warn = [str(w.value)[:80] for w in at.warning]
        submit_exc = None
        if not render_exc and paths["MOCK_PROGRESS_PATH"].exists():
            for c in at.checkbox:
                if (c.key or "").endswith("-confirm"): c.check()
            b = [b for b in at.button if (b.key or "").endswith("-submit")]
            if b:
                b[0].click().run(); at.run()
                submit_exc = [str(e.value)[:150] for e in at.exception]
        kept = len(list(d.glob("mp.json.corrupt-*")))
        print(f"{name:26s} render_exc={render_exc} warn={warn[:1]} kept={kept} submit_exc={submit_exc} pbqhist={json.loads(paths['PBQ_HISTORY_PATH'].read_text()) if paths['PBQ_HISTORY_PATH'].exists() else None and 0}")
    except Exception:
        print(name, "HARNESS", traceback.format_exc()[-300:])
