"""Repair round 11 real-workflow harness (2026-11-10). Drives the PRODUCTION writers and page functions under a
controlled clock over a temporary data directory; histories are never written by hand except in tests whose purpose
is a malformed or imported record (those say so).

  Clock           every engine `datetime.now()` (module-level and function-local imports) returns the clock's time;
                  `step` auto-advances it on each call (pages take a little time between calls)
  Workflow        a TempData-style test case: temp data dir, the clock, and helpers that write exactly what a page
                  writes, in the page's order:
                    adaptive(q, answer, conf)   ws.record_adaptive_showing -> adaptive_session.after_answer ->
                                                ws.record_attempt (the judged timestamp, as page_adaptive) ->
                                                reveal_gate.question_feedback
                    quiz(q, answer, conf)       ws.record_attempt -> reveal_gate.question_feedback (Adaptive Quiz)
                    pbq(p, responses, conf)     pbq.grade -> ws.record_pbq_attempt -> reveal_gate.pbq_feedback
                    context()/mastery()/readiness()/tracker()  the consumers over the files on disk
  load_web_app()  web_app.py executed with a recording Streamlit stand-in (tests.test_modes7_repairs)
Synthetic data only; learner data (data/user) is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import datetime as _dt
import sys
from datetime import timedelta, timezone
from unittest.mock import patch

from security_plus_engine import evidence, mastery, readiness, reveal_gate as gate, web_service as ws
from security_plus_engine import adaptive_session, pbq as pbq_engine, readiness_tracker as rt
from tests.test_test_sessions import TempData

_REAL = _dt.datetime
T0 = _REAL(2026, 11, 12, 9, 0, tzinfo=timezone.utc)


class Clock:
    current = T0
    step = timedelta(0)

    @classmethod
    def now(cls):
        t = cls.current
        cls.current = t + cls.step
        return t

    @classmethod
    def advance(cls, **kw):
        cls.current = cls.current + timedelta(**kw)
        return cls.current


class _Meta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, _REAL)

    def __subclasscheck__(cls, sub):
        return issubclass(sub, _REAL)


class FakeDateTime(_REAL, metaclass=_Meta):
    @classmethod
    def now(cls, tz=None):
        t = Clock.now()
        return t.astimezone(tz) if tz is not None else t.replace(tzinfo=None)

    @classmethod
    def utcnow(cls):
        return Clock.now().replace(tzinfo=None)


def install_clock(test, start=T0, step=timedelta(0)):
    """Patch datetime.datetime and every loaded engine module's `datetime` name for the duration of `test`."""
    Clock.current, Clock.step = start, step
    targets = [(_dt, "datetime")]
    for name, mod in list(sys.modules.items()):
        if (name.startswith("security_plus_engine") or name == "web_app_under_test") and \
                getattr(mod, "datetime", None) is _REAL:
            targets.append((mod, "datetime"))
    for mod, attr in targets:
        p = patch.object(mod, attr, FakeDateTime)
        p.start()
        test.addCleanup(p.stop)


def pool():
    from security_plus_engine import test_sessions as ts
    return [q for q in ws.questions_by_id().values() if ts.eligible_mcq(q)]


def wrong(q):
    return q.correct_answer % len(q.options) + 1


class Workflow(TempData):
    clock_step = timedelta(0)

    def setUp(self):
        super().setUp()
        install_clock(self, T0, self.clock_step)
        self.session_id = ws.new_attempt_id()[:12]
        self.judged = []

    # ------------------------------------------------------------------ writers, in each page's order
    def adaptive(self, q, answer, confidence, *, session_id=None, view_seconds=30, think_seconds=2):
        """page_adaptive: showing row before display, after_answer at _now(), record_attempt, then the gate."""
        from security_plus_engine import test_sessions as ts
        sid = session_id or self.session_id
        aid = ws.new_attempt_id()
        fp = ts.shown_version(q.question_id)
        ws.record_adaptive_showing(sid, aid, q.question_id)
        Clock.advance(seconds=view_seconds)
        now = Clock.now()
        rec, nxt = adaptive_session.after_answer(q, answer, confidence, ws.read_history(), ws.read_pbq_history(), now,
                                                 None, session_id=sid, questions=pool(),
                                                 exposures=ws.exposure_map(), attempt_id=aid)
        self.judged.append(rec)
        Clock.advance(seconds=think_seconds)  # the page's computation time before the write
        extras = {k: rec.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
        kw = {"timestamp": rec["timestamp"]} if getattr(self, "page_passes_judged_time", False) else {}
        saved, _ = ws.record_attempt(q, answer, confidence, aid, extras=extras, **kw)
        Clock.advance(seconds=1)
        gate.question_feedback(q.question_id, saved["answer"], where="adaptive_session", sitting=sid, ref=aid,
                               shown_fingerprint=fp)
        return saved, nxt

    def quiz(self, q, answer, confidence, where="adaptive_quiz"):
        """page_quiz (Adaptive Quiz / Spaced Review): record_attempt, then the gate (sitting = ref = attempt id)."""
        aid = ws.new_attempt_id()
        saved, _ = ws.record_attempt(q, answer, confidence, aid)
        Clock.advance(seconds=1)
        gate.question_feedback(q.question_id, answer, where=where, sitting=aid, ref=aid,
                               shown_fingerprint=evidence.content_fingerprint(q))
        return saved

    def rerender(self, saved, where="adaptive_session", sitting=None):
        """The page re-rendering the same feedback later (MODES5-01: a new reveal row)."""
        q = ws.questions_by_id()[saved["question_id"]]
        return gate.question_feedback(q.question_id, saved["answer"], where=where,
                                      sitting=sitting or saved.get("session_id") or saved["attempt_id"],
                                      ref=saved["attempt_id"], shown_fingerprint=evidence.content_fingerprint(q))

    def pbq(self, item, responses, confidence):
        """page_pbq: grade the version shown, record_pbq_attempt, then the gate."""
        aid = ws.new_attempt_id()
        fp = evidence.pbq_fingerprint(item)
        result = pbq_engine.grade(item, responses)
        kw = {"responses": responses} if getattr(self, "pbq_writer_takes_responses", False) else {}
        rec, _ = ws.record_pbq_attempt(item, result, confidence, aid, content_fingerprint=fp, **kw)
        Clock.advance(seconds=1)
        gate.pbq_feedback(item["pbq_id"], responses, where="pbq_practice", sitting=aid, ref=aid, shown_fingerprint=fp)
        return rec

    # ------------------------------------------------------------------ consumers over the files on disk
    def hist(self):
        return ws.read_history()

    def context(self, now=None):
        return ws.evidence_context(self.hist(), now or Clock.current)

    def verdicts(self, use="evidence", now=None):
        ctx = self.context(now)
        return [ctx.verdict(a, use=use).blocker for a in self.hist()]

    def mastery(self, cid, now=None):
        now = now or Clock.current
        ctx = self.context(now)
        from security_plus_engine.main import QUESTIONS
        return mastery.concept_mastery(QUESTIONS, self.hist(), ws.read_pbq_history(), now,
                                       exposures=ctx.exposures).get(cid, {})

    def readiness(self, now=None):
        from security_plus_engine.main import QUESTIONS
        now = now or Clock.current
        return readiness.readiness(QUESTIONS, self.hist(), ws.read_pbq_history(), ws.read_mock_history(),
                                   {"1.0": 100}, now, exposure_ledger=ws.read_exposure_ledger(), session_showings=[])

    def tracker(self, now=None):
        from security_plus_engine.main import QUESTIONS
        now = now or Clock.current
        return rt.build_tracker(QUESTIONS, self.hist(), ws.read_pbq_history(), ws.read_mock_history(),
                                ws.read_exposure_ledger(), now=now, session_showings=[], matrix={})


def load_web_app():
    """web_app.py under the recording Streamlit stand-in; the clock patches its module-level datetime too."""
    from tests.test_modes7_repairs import load_web_app as _load
    return _load()
