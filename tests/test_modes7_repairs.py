"""Independent Claude seven-mode review MODES7-01..06 regression tests (docs/completion/codex/modes7-claude-review.md;
2026-11-09). Each reproduction is the reviewer's own probe driven through the REAL page functions of web_app.py (a
recording Streamlit stand-in, the module executed without its trailing run()) over real temporary files; every test
fails on the pre-repair copy (engine-notes section 20). Learner data is never touched.

  MODES7-01 the mock result page renders answered (and unanswered) PBQ solutions and stays closable;
  MODES7-02 mock and PBQ Practice grade and record only the PBQ version SHOWN (one shown-version fingerprint rule,
            shared with the evidence verdict);
  MODES7-03 an Adaptive Session item displayed but left unanswered is a showing in the shared exposure source;
  MODES7-05 Adaptive Mastery never selects drafts (no refusal loop);
  MODES7-06 mock assembly serves only eligible PBQs.
(MODES7-04, the scanner, is covered in tests/test_reveal_gate.py.)"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import contextlib
import copy
import dataclasses
import json
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, main as engine, mock_exam, pbq as pbq_engine, reveal_gate as gate
from security_plus_engine import test_sessions as ts, web_service as ws
from tests.test_test_sessions import TempData

WEB_APP = Path(ws.__file__).with_name("web_app.py")


class Rerun(Exception):
    pass


class Stop(Exception):
    pass


class FakeSt(types.ModuleType):
    """A recording Streamlit stand-in (the reviewer's harness): display calls are logged, buttons in `buttons`
    return True once, containers are no-ops."""

    def __init__(self):
        super().__init__("streamlit")
        self.session_state, self.log, self.buttons = {}, [], set()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if name in ("markdown", "caption", "info", "success", "warning", "error", "subheader", "header", "write",
                    "table", "code", "json", "text"):
            return lambda *a, **k: self.log.append((name, a[0] if a else None))
        raise AttributeError(name)

    def button(self, label, key=None, **k):
        if key in self.buttons:
            self.buttons.discard(key)
            return True
        return False

    def checkbox(self, *a, **k):
        return False

    def selectbox(self, label, options, index=0, **k):
        return options[index or 0]

    def radio(self, *a, **k):
        return None

    def rerun(self):
        raise Rerun()

    def stop(self):
        raise Stop()

    def expander(self, *a, **k):
        return contextlib.nullcontext()

    container = form = expander

    def columns(self, n):
        return [self for _ in range(n if isinstance(n, int) else len(n))]

    def progress(self, *a, **k):
        pass

    def form_submit_button(self, *a, **k):
        return False


def load_web_app():
    st = FakeSt()
    src = WEB_APP.read_text(encoding="utf-8").rstrip()
    # FL-01 (2026-11-12): web_app.py now ends with `if __name__ == "__main__": run()`, so executing the whole file
    # under another __name__ defines the pages without drawing the app (it previously cut a bare trailing run()).
    assert src.endswith('if __name__ == "__main__":\n    run()')
    ns = {"__name__": "web_app_under_test", "__file__": str(WEB_APP)}
    with patch.dict(sys.modules, {"streamlit": st}):
        exec(compile(src, str(WEB_APP), "exec"), ns)
    return st, ns


def some_answer(task):
    k = task["kind"]
    if k == "match":
        return {it["id"]: task["choices"][0]["id"] for it in task["items"]}
    if k == "multi_select":
        return [task["choices"][0]["id"]]
    if k == "order":
        return [it["id"] for it in task["items"]]
    if k == "numeric":
        return {f["id"]: "1" for f in task["fields"]}
    return [{"action": task["columns"]["action"][0], **{f: task["columns"][f][0] for f in task["match_fields"]}}]


def now():
    return datetime.now(timezone.utc)


def small_form(answer_pbq=True):
    pbqs = ts.load_pbqs()
    form = mock_exam.assemble_form(engine.QUESTIONS, list(pbqs.values()), [], [], mock_exam.load_profile(), seed=7,
                                   total_items=10, pbq_count=1)
    i = next(i for i, it in enumerate(form["items"]) if it["kind"] == "pbq")
    task = pbq_engine.public_view(pbqs[form["items"][i]["id"]])["tasks"][0]
    responses = {str(i): {task["task_id"]: some_answer(task)}} if answer_pbq else {}
    return pbqs, form, i, responses


class MockResultPbqTests(TempData):
    """MODES7-01."""

    def render(self, answer_pbq):
        pbqs, form, i, responses = small_form(answer_pbq)
        sess = mock_exam.MockExamSession(form, now(), {int(k): v for k, v in responses.items()},
                                         {int(k): "sure" for k in responses})
        sess.submit(now())
        result = mock_exam.score_session(sess, ws.questions_by_id(), pbqs, mock_exam.load_profile())
        st, app = load_web_app()
        st.session_state["mock_result"] = ts.mock_display_record_with_inputs(result, form, responses)
        app["page_mock"]()
        return st, app

    def test_answered_pbq_review_renders_its_solutions_and_closes(self):
        st, app = self.render(True)
        texts = [str(t) for _, t in st.log]
        self.assertTrue(any(t.startswith("**Debrief:**") for t in texts), "the PBQ debrief is shown")
        st.buttons.add("mock-close")
        with self.assertRaises(Rerun):
            app["page_mock"]()
        self.assertNotIn("mock_result", st.session_state)

    def test_unanswered_pbq_is_explained(self):
        st, _ = self.render(False)
        texts = [str(t) for _, t in st.log]
        self.assertTrue(any("(PBQ): not answered" in t for t in texts))
        self.assertTrue(any("Not answered, so there is no graded result" in t for t in texts), "an explicit note")


class ShownPbqVersionTests(TempData):
    """MODES7-02: one shown-version fingerprint rule for PBQs (mock, PBQ Practice, fixed-form) and the verdict."""

    def test_score_session_never_grades_an_unshown_version(self):
        pbqs, form, i, responses = small_form(True)
        pid = form["items"][i]["id"]
        sess = mock_exam.MockExamSession(form, now(), {i: responses[str(i)]}, {i: "sure"})
        sess.submit(now())
        same = mock_exam.score_session(sess, ws.questions_by_id(), pbqs, mock_exam.load_profile())
        row = next(r for r in same["items"] if r["kind"] == "pbq")
        self.assertIsNotNone(row["result"], "control: the version shown is graded")
        self.assertEqual(row["content_fingerprint"], form["items"][i]["content_fingerprint"])
        edited = copy.deepcopy(pbqs)
        edited[pid]["title"] += " (edited)"
        row = next(r for r in mock_exam.score_session(sess, ws.questions_by_id(), edited, mock_exam.load_profile())
                   ["items"] if r["kind"] == "pbq")
        self.assertTrue(row["version_changed_since_shown"])
        self.assertIsNone(row["result"])
        self.assertEqual((row["points"], row["correct"]), (0.0, False))

    def test_recorded_version_is_checked_by_the_verdict(self):
        p = ts.load_pbqs()["PBQ-0002"]
        result = pbq_engine.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]})
        shown = evidence.pbq_fingerprint(p)
        rec, _ = ws.record_pbq_attempt(p, result, "sure", "A-1", content_fingerprint=shown)
        self.assertEqual(rec["content_fingerprint"], shown)
        self.assertIsNone(evidence.attempt_verdict(p, rec, kind="pbq", revisions={}, now=now()).blocker, "control")
        edited = dict(copy.deepcopy(p), title=p["title"] + " (edited)")
        self.assertEqual(evidence.attempt_verdict(edited, rec, kind="pbq", revisions={}, now=now()).blocker,
                         "unverified_version")
        self.assertEqual(ts.pbq_fingerprint(p), shown, "one fingerprint definition")

    def test_mock_page_records_no_attempt_from_an_unshown_version(self):
        pbqs, form, i, responses = small_form(True)
        pid = form["items"][i]["id"]
        started = now().isoformat()
        ws.save_mock_progress({"form": form, "started_at": started, "responses": responses,
                               "confidence": {str(i): "sure"}, "flagged": [], "position": 0})
        edited = [dict(copy.deepcopy(p), title=p["title"] + " (edited)") if p["pbq_id"] == pid else p
                  for p in pbq_engine.load_pbqs()]
        st, app = load_web_app()
        st.session_state["mock-submit"] = True
        with patch.object(pbq_engine, "load_pbqs", lambda *a, **k: edited), \
                patch.object(ts, "load_pbqs", lambda: {p["pbq_id"]: p for p in edited}):
            with self.assertRaises(Rerun):
                app["page_mock"]()
        self.assertEqual(ws.read_pbq_history(), [], "no PBQ attempt from a version the learner never saw")
        self.assertEqual(len(ws.read_mock_history()), 1)

    def test_mock_page_records_the_shown_version(self):
        pbqs, form, i, responses = small_form(True)
        ws.save_mock_progress({"form": form, "started_at": now().isoformat(), "responses": responses,
                               "confidence": {str(i): "sure"}, "flagged": [], "position": 0})
        st, app = load_web_app()
        st.session_state["mock-submit"] = True
        with self.assertRaises(Rerun):
            app["page_mock"]()
        rows = ws.read_pbq_history()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["content_fingerprint"], form["items"][i]["content_fingerprint"])

    def test_pbq_practice_refuses_a_version_revised_after_it_was_shown(self):
        st, app = load_web_app()
        p = pbq_engine.load_pbqs()[0]
        state = {"pbq_id": p["pbq_id"], "attempt_id": "PRACTICE-1", "result": None,
                 "shown_fp": "sha256:0000000000000000"}  # the version shown is no longer the current one
        st.session_state["pbq"] = state
        task = pbq_engine.public_view(p, seed="PRACTICE-1")["tasks"][0]
        app["_pbq_widgets"] = lambda view, key, problems=None: {task["task_id"]: some_answer(task)}
        app["ws"] = ws
        st.radio = lambda *a, **k: "sure"
        st.checkbox = lambda *a, **k: True
        st.buttons.add("pbq-submit-PRACTICE-1")
        app["page_pbq"]()
        self.assertEqual(ws.read_pbq_history(), [])
        self.assertTrue(any("revised after it was shown" in str(t) for c, t in st.log if c == "error"))


class AdaptiveShowingTests(TempData):
    """MODES7-03 (the reviewer's r09) and MODES7-05 (r14)."""

    def drive(self, q, button):
        st, app = load_web_app()
        shown = []
        app["question_header"] = lambda qq: shown.append(qq.question_id)
        app["answer_form"] = lambda *a: None
        st.session_state["adaptive"] = {
            "step": {"kind": "question", "question_id": q.question_id, "explanation": "probe",
                     "source": {"source": "bank", "provisional": False}},
            "result": None, "attempt_id": "adaptive-a1", "session_id": "adaptive-s1", "objective": q.objective_id,
            "answered": 0, "next": None}
        app["page_adaptive"]()
        st.buttons.add(button)
        with self.assertRaises(Rerun):
            app["page_adaptive"]()
        return shown

    def test_displayed_unanswered_item_is_exposure(self):
        q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q) and q.difficulty == "medium")
        self.assertEqual(set(self.drive(q, "adaptive-end")), {q.question_id})
        self.assertIn(q.question_id, ws.exposure_map())
        self.assertIn(q.question_id, evidence.seen_ids(ws.exposure_map()), "spent for selection after leaving")
        form = mock_exam.assemble_form([q], [], ws.read_history(), [], mock_exam.load_profile(), seed=1,
                                       total_items=1, pbq_count=0, exposure_ledger=ws.read_exposure_ledger())
        self.assertFalse(form["items"][0]["unseen"])
        rec, _ = ws.record_attempt(q, q.correct_answer, "sure", "later-mixed-1")
        self.assertEqual(ws.evidence_context(ws.read_history()).verdict(rec).blocker, "revealed_repeat")

    def test_owner_answer_stays_eligible_and_open_showing_is_not_spent(self):
        q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q) and q.difficulty == "medium")
        st, app = load_web_app()
        app["question_header"] = lambda qq: None
        app["answer_form"] = lambda *a: None
        st.session_state["adaptive"] = {
            "step": {"kind": "question", "question_id": q.question_id, "explanation": "probe",
                     "source": {"source": "bank", "provisional": False}},
            "result": None, "attempt_id": "adaptive-a1", "session_id": "adaptive-s1", "objective": q.objective_id,
            "answered": 0, "next": None}
        app["page_adaptive"]()  # displayed (refresh / abandoned tab: the state is lost here)
        seen = ws.exposure_map()
        self.assertEqual(seen.tagged[q.question_id][0][1], ("open", "adaptive-a1"))
        self.assertNotIn(q.question_id, evidence.seen_ids(seen), "on screen: not yet spent (holds unchanged)")
        own, _ = ws.record_attempt(q, q.correct_answer, "sure", "adaptive-a1")
        self.assertIsNone(ws.evidence_context(ws.read_history()).verdict(own).blocker, "owner exemption")

    def test_adaptive_mastery_never_selects_a_draft(self):
        q0 = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q) and q.difficulty == "medium")
        draft = dataclasses.replace(q0, question_id="Q-AUDIT-DRAFT", content_review={"status": "agent_draft"})
        self.bank([draft])
        st, app = load_web_app()
        app["question_header"] = lambda qq: None
        app["answer_form"] = lambda *a: None
        st.buttons.add("adaptive-start")
        app["page_adaptive"]()
        self.assertNotIn("adaptive", st.session_state, "no draft served")
        self.assertTrue(any("only independently reviewed" in str(t) for c, t in st.log if c == "info"))


class MockPbqEligibilityTests(TempData):
    """MODES7-06 (the reviewer's r17)."""

    def test_mock_serves_only_eligible_pbqs(self):
        real = pbq_engine.load_pbqs()
        bad = [dict(copy.deepcopy(p), retired=True) if k % 2 == 0 else
               dict(copy.deepcopy(p), content_review={"status": "agent_draft"}) for k, p in enumerate(real)]
        bad[5] = copy.deepcopy(real[5])  # exactly one eligible PBQ
        form = mock_exam.assemble_form(engine.QUESTIONS, bad, [], [], mock_exam.load_profile(), seed=3,
                                       total_items=10, pbq_count=1)
        self.assertEqual([it["id"] for it in form["items"] if it["kind"] == "pbq"], [real[5]["pbq_id"]])
        st, app = load_web_app()
        st.buttons.add("mock-start")
        with patch.object(pbq_engine, "load_pbqs", lambda *a, **k: bad):
            with self.assertRaises(Rerun):
                app["page_mock"]()
        form = json.loads(Path(ws.MOCK_PROGRESS_PATH).read_text())["form"]
        served = [it["id"] for it in form["items"] if it["kind"] == "pbq"]
        self.assertTrue(served)
        self.assertTrue(all(ts.eligible_pbq(next(p for p in bad if p["pbq_id"] == i)) for i in served))
