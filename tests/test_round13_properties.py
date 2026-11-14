"""Repair round 13 property tests P1-P7 (root-cause investigation #2 section 6.1; evidence-spec 2.0/2.1, 5.4, 10.5,
11.3). Standard library only, seeded (SEED below, recorded); every case is reproducible.

Base histories come from the WRITER CLOSURE W: the production writers (ws.record_attempt, ws.record_adaptive_showing,
reveal_gate.question_feedback, the session review) under the round-11 controlled clock in a temp data dir. Mutations
(MUTATIONS) model imported / hand-edited rows (Q1/Q8 trust boundary).

  P1 neutrality          a mutated (non-conforming) row is rejected, and every consumer output equals the output with
                         that row replaced by a bare exposure of its item at its time; no consumer crashes
  P1s sensitivity        deleting any one MCQ schema row (evidence.MCQ_SCHEMA) makes P1 fail on the recorded seed
  P2 order independence  any permutation of the rows (contradictory duplicates included) gives identical outputs
  P3 single source       mastery's evidence rows and readiness's first-attempt buckets equal the context's verdicts
  P4 writer closure      every row the writers wrote conforms; every reveal of an answered item names its attempt and
                         version
  P5 exemption bound     a sibling is accepted only when every mate showing in the gap is own_answer_exempt for a
                         qualifying owner; a one-member unit follows the same-item rule exactly
  P6 support             support equals support with every non-evidence row replaced by a bare exposure
  P7 time invariance     verdicts of recorded answers do not change as `now` advances
data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import json
import random
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, learning, mastery, readiness, reveal_gate as gate
from security_plus_engine import test_sessions as ts, web_service as ws
from tests import round11_harness as h
from tests.round11_harness import Clock

SEED = 20261111
B = {q.question_id: q for q in QUESTIONS}
BANK = [q for q in QUESTIONS if q.objective_id == "2.1"]  # a small bank keeps 1,000 consumer runs fast
FAMILY = ["Q0009", "Q0023", "Q0031"]  # FAM-D235-0004 (2.1-C06)
CONCEPTS = sorted({q.concept_id for q in BANK})


class _Fixture:
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.patches = [patch.object(ws, n, d / f) for n, f in (
            ("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
            ("MOCK_HISTORY_PATH", "mock_exam_history.json"), ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json"))]
        for p in self.patches:
            p.start()

        class _T:
            def addCleanup(self_, fn):
                self.patches.append(type("P", (), {"stop": staticmethod(fn)})())
        h.install_clock(_T(), h.T0)
        return self

    def __exit__(self, *exc):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()


def quiz(q, answer, confidence, where="adaptive_quiz", sitting=None):
    aid = ws.new_attempt_id()
    rec, _ = ws.record_attempt(q, answer, confidence, aid)
    Clock.advance(seconds=1)
    gate.question_feedback(q.question_id, answer, where=where, sitting=sitting or aid, ref=aid,
                           shown_fingerprint=evidence.content_fingerprint(q))
    return rec


def adaptive(q, answer, confidence, session):
    aid = ws.new_attempt_id()
    ws.record_adaptive_showing(session, aid, q.question_id)
    Clock.advance(seconds=30)
    rec, _ = ws.record_attempt(q, answer, confidence, aid, extras={"session_id": session})
    Clock.advance(seconds=1)
    gate.question_feedback(q.question_id, answer, where="adaptive_session", sitting=session, ref=aid,
                           shown_fingerprint=evidence.content_fingerprint(q))
    return rec


def wrong(q):
    return q.correct_answer % len(q.options) + 1


def base_history(seed=SEED, n=36):
    """A page-written history over BANK: mixed confidence and outcomes, repeats, a family, two sessions."""
    rng = random.Random(seed)
    items = [B[i] for i in FAMILY] + rng.sample([q for q in BANK if ts.eligible_mcq(q)], 10)
    with _Fixture():
        for k in range(n):
            q = rng.choice(items)
            ok = rng.random() < 0.7
            conf = rng.choice(["sure", "sure", "unsure", "guess"])
            (adaptive(q, q.correct_answer if ok else wrong(q), conf, f"S{k // 12}") if k % 3 else
             quiz(q, q.correct_answer if ok else wrong(q), conf))
            Clock.advance(hours=rng.choice([0, 1, 13, 30, 80, 200]), minutes=rng.randint(1, 50))
        return ws.read_history(), ws.read_exposure_ledger(), Clock.current + timedelta(hours=1)


MUTATIONS = {  # operator -> (mutate(row, rng) -> row, the MCQ_SCHEMA row that must reject it, or None for cross-record)
    "answer_bool": (lambda r, g: dict(r, answer=True), "answer"),
    "answer_null": (lambda r, g: dict(r, answer=None), "answer"),
    "answer_out_of_range": (lambda r, g: dict(r, answer=99), "answer"),
    "answer_string": (lambda r, g: dict(r, answer=str(r["answer"])), "answer"),
    "concept_other": (lambda r, g: dict(r, concept_id="1.1-C01"), "concept"),
    "confidence_bad": (lambda r, g: dict(r, confidence="certain"), "confidence"),
    "confidence_list": (lambda r, g: dict(r, confidence=["sure"]), "cleaned"),
    "correct_flag_flip": (lambda r, g: dict(r, correct=not r["correct"]), "outcome"),
    "fingerprint_int": (lambda r, g: dict(r, content_fingerprint=7), "fingerprint_type"),
    "fingerprint_unknown": (lambda r, g: dict(r, content_fingerprint="sha256:00000000deadbeef"), "version"),
    "derived_flip": (lambda r, g: dict(r, mastery_evidence={**r.get("mastery_evidence", {}),
                                                            "sure_correct": not (r.get("mastery_evidence") or {})
                                                            .get("sure_correct", False)}), "derived_sure_correct"),
    "attempt_id_int": (lambda r, g: dict(r, attempt_id=12345), "attempt_id"),
    # round 14 (B4): the field-type row (a typed field of the wrong type that every other row lets through)
    "session_id_int": (lambda r, g: dict(r, session_id=7), "field_types"),
}


def bare(row):
    return {"record_type": "exposure", "item_id": row["question_id"], "timestamp": row["timestamp"],
            "context": "bare_exposure", "exposure_id": f"bare:{row['question_id']}:{row['timestamp']}"}


def outputs(rows, ledger, now):
    ctx = evidence.build_context(BANK, rows, ledger=ledger, now=now, pbqs=[])
    m = mastery.concept_mastery(BANK, rows, now=now, exposures=ctx.exposures, pbqs=[], subitems={})
    ls = learning.learning_state(rows, set(CONCEPTS), now, context=ctx)
    r = readiness.mcq_evidence(BANK, rows, now, exposures=ctx.exposures)
    return json.dumps({
        "mastery": {c: {d: m.get(c, {}).get(d, {}).get("level") for d in mastery.CORE + ("retention",)}
                    for c in CONCEPTS},
        "support": {c: [s["status"], s["distinct_sure_correct"], s["due"].isoformat()] for c, s in sorted(ls.items())},
        "readiness": {k: r.get(k) for k in ("unseen", "unseen_sure", "repeated", "by_domain", "calibration")},
    }, sort_keys=True, default=str)


class _Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.ledger, cls.now = base_history()
        cls.answers = [i for i, r in enumerate(cls.rows) if "answer" in r]


class P1NeutralityTests(_Base):
    N = 1000

    def cases(self, ops, n, seed=SEED):
        rng = random.Random(seed)
        names = sorted(ops)
        return [(rng.choice(self.answers), rng.choice(names)) for _ in range(n)]

    def violations(self, cases):
        bad, cache = [], {}
        for i, op in cases:
            mutate, _ = MUTATIONS[op]
            row = mutate(dict(self.rows[i]), None)
            rows = self.rows[:i] + [row] + self.rows[i + 1:]
            ctx = evidence.build_context(BANK, rows, ledger=self.ledger, now=self.now, pbqs=[])
            blocker = ctx.verdict(dict(history_clean(row))).blocker
            if blocker not in evidence.NONCONFORMING_BLOCKERS:
                bad.append((op, i, f"conforming ({blocker})"))
                continue
            try:
                got = outputs(rows, self.ledger, self.now)
            except Exception as exc:  # noqa: BLE001 - a crash is a violation
                bad.append((op, i, f"crash {exc!r}"))
                continue
            if i not in cache:
                cache[i] = outputs(self.rows[:i] + self.rows[i + 1:], self.ledger + [bare(self.rows[i])], self.now)
            if got != cache[i]:
                bad.append((op, i, "output differs from the bare-exposure counterfactual"))
        return bad

    def test_P1_non_conforming_rows_are_neutral(self):
        self.assertEqual(self.violations(self.cases(MUTATIONS, self.N))[:5], [])

    def test_P1_contradictory_duplicate_identity_is_neutral(self):
        rng = random.Random(SEED)
        for i in rng.sample(self.answers, 8):
            r = self.rows[i]
            other = dict(r, answer=wrong(B[r["question_id"]]) if r["correct"] else B[r["question_id"]].correct_answer,
                         correct=not r["correct"])
            rows = self.rows + [other]
            ctx = evidence.build_context(BANK, rows, ledger=self.ledger, now=self.now, pbqs=[])
            self.assertEqual({ctx.verdict(x).blocker for x in (r, other)}, {"inconsistent_record"})
            cf = outputs(self.rows[:i] + self.rows[i + 1:], self.ledger + [bare(r), bare(other)], self.now)
            self.assertEqual(outputs(rows, self.ledger, self.now), cf)

    def test_P1s_deleting_any_schema_row_is_detected(self):
        for name, _ in evidence.MCQ_SCHEMA:
            ops = {op for op, (_, row) in MUTATIONS.items() if row == name}
            self.assertTrue(ops, f"no mutation operator exercises schema row {name}")
            reduced = tuple(x for x in evidence.MCQ_SCHEMA if x[0] != name)
            with self.subTest(row=name), patch.object(evidence, "MCQ_SCHEMA", reduced):
                self.assertTrue(self.violations(self.cases(ops, 6, SEED + 1)),
                                f"deleting schema row {name} went unnoticed")


def history_clean(row):
    from security_plus_engine.history import clean_attempt
    return clean_attempt(row)


class P2OrderIndependenceTests(_Base):
    def test_P2_any_row_order_gives_identical_outputs(self):
        rng = random.Random(SEED)
        r = self.rows[self.answers[3]]
        dup = dict(r, answer=wrong(B[r["question_id"]]) if r["correct"] else B[r["question_id"]].correct_answer,
                   correct=not r["correct"])  # IMPORTED contradictory duplicate
        rows = self.rows + [dup, dict(self.rows[self.answers[5]])]  # plus an exact copy
        ref = outputs(rows, self.ledger, self.now)
        for _ in range(25):
            a, b = rows[:], self.ledger[:]
            rng.shuffle(a)
            rng.shuffle(b)
            self.assertEqual(outputs(a, b, self.now), ref)


class P3SingleSourceTests(_Base):
    def test_P3_consumers_agree_with_the_context(self):
        rng = random.Random(SEED)
        histories = [self.rows] + [
            self.rows[:i] + [MUTATIONS[op][0](dict(self.rows[i]), None)] + self.rows[i + 1:]
            for i, op in ((rng.choice(self.answers), rng.choice(sorted(MUTATIONS))) for _ in range(20))]
        for rows in histories:
            ctx = evidence.build_context(BANK, rows, ledger=self.ledger, now=self.now, pbqs=[])
            r = readiness.mcq_evidence(BANK, rows, self.now, exposures=ctx.exposures)
            first = [ctx.verdict(a, use="first_attempt").blocker for a in rows if "answer" in a]
            self.assertEqual(r.get("unseen", {}).get("total", 0), sum(b is None for b in first))
            self.assertEqual(r.get("repeated", {}).get("total", 0), sum(b == "prior_exposure" for b in first))
            m = mastery.concept_mastery(BANK, rows, now=self.now, exposures=ctx.exposures, pbqs=[], subitems={})
            used = sum(len(m.get(c, {}).get(d, {}).get("evidence", ())) for c in CONCEPTS for d in mastery.CORE)
            self.assertEqual(used, sum(ctx.verdict(a).eligible for a in rows if "answer" in a))


class P4WriterClosureTests(_Base):
    def test_P4_every_written_row_conforms_and_reveals_name_their_answer(self):
        ctx = evidence.build_context(BANK, self.rows, ledger=self.ledger, now=self.now, pbqs=[])
        self.assertEqual(ctx.rejected, [])
        answered = {(r["question_id"], r["attempt_id"]): r for r in self.rows}
        for row in self.ledger:
            if str(row.get("context", "")).startswith("reveal_"):
                self.assertIn((row["item_id"], row.get("attempt_id")), answered, row)
                self.assertEqual(row.get("content_fingerprint"),
                                 answered[(row["item_id"], row["attempt_id"])]["content_fingerprint"])


class P5ExemptionBoundTests(unittest.TestCase):
    N = 120

    def test_P5_sibling_accepted_only_through_bounded_own_answer_exemptions(self):
        rng = random.Random(SEED)
        ui = evidence.UnitIndex(QUESTIONS)
        gap = timedelta(days=7)
        for case in range(self.N):
            with _Fixture():
                for _ in range(rng.randint(2, 4)):
                    q = B[rng.choice(FAMILY)]
                    rec = quiz(q, q.correct_answer if rng.random() < 0.8 else wrong(q), rng.choice(["sure", "unsure"]))
                    if rng.random() < 0.4:  # a late re-display: the same feedback re-rendered, or a results page
                        Clock.advance(hours=rng.choice([0, 13, 50]), minutes=2)
                        where = rng.choice(["adaptive_quiz", "custom_quiz_review"])
                        gate.question_feedback(q.question_id, rec["answer"], where=where,
                                               sitting=rec["attempt_id"], ref=rec["attempt_id"],
                                               shown_fingerprint=evidence.content_fingerprint(q))
                    Clock.advance(hours=rng.choice([0, 1, 30, 100]), minutes=rng.randint(1, 30))
                sib = B[rng.choice(FAMILY)]
                last = quiz(sib, sib.correct_answer, "sure")
                Clock.advance(minutes=5)
                ctx = ws.evidence_context(ws.read_history(), Clock.current)
                v = ctx.verdict(last).blocker
                t = evidence.utc_time(last["timestamp"])
                ex = ctx.exposures
                mates_ok = all(
                    (o := evidence.owner_of(ex, m, tag, x)) is not None and evidence.own_answer_exempt(ex, m, x, tag, o, ui)
                    and ctx.verdict(ex.records[o][2], use="status").eligible
                    and ex.records[o][2].get("confidence") == "sure" and ctx.verdict(ex.records[o][2], use="status").correct
                    for m in ui.mates(sib.question_id) for x, tag in ex.tagged.get(m, ()) if t - gap < x < t)
                same_ok = evidence.previous_exposure(ex, sib.question_id, t, evidence.own_tags(last)) is None or \
                    t - evidence.previous_exposure(ex, sib.question_id, t, evidence.own_tags(last)) >= gap
                with self.subTest(case=case):
                    self.assertEqual(v is None, mates_ok and same_ok)

    def test_P5_one_member_unit_equals_the_same_item_rule(self):
        ui = evidence.UnitIndex(QUESTIONS)
        singles = [q for q in BANK if not ui.mates(q.question_id) and ts.eligible_mcq(q)][:6]
        rng = random.Random(SEED)
        with _Fixture():
            for _ in range(30):
                q = rng.choice(singles)
                quiz(q, q.correct_answer, "sure")
                Clock.advance(hours=rng.choice([1, 30, 170, 200]))
            ctx = ws.evidence_context(ws.read_history(), Clock.current)
            for a in ws.read_history():
                same = evidence.attempt_verdict(B[a["question_id"]], a, exposures=ctx.exposures, now=ctx.now).blocker
                self.assertEqual(ctx.verdict(a).blocker, same)


class P6SupportTests(_Base):
    def test_P6_support_ignores_every_non_evidence_row(self):
        rng = random.Random(SEED)
        for k in range(15):
            rows = list(self.rows)
            i = rng.choice(self.answers)
            rows[i] = MUTATIONS[rng.choice(sorted(MUTATIONS))][0](dict(rows[i]), None)
            ctx = evidence.build_context(BANK, rows, ledger=self.ledger, now=self.now, pbqs=[])
            keep = [r for r in rows if ctx.verdict(history_clean(r)).eligible]
            drop = [bare(r) for r in rows if not ctx.verdict(history_clean(r)).eligible]
            ctx2 = evidence.build_context(BANK, keep, ledger=self.ledger + drop, now=self.now, pbqs=[])
            a = learning.learning_state(rows, set(CONCEPTS), self.now, context=ctx)
            b = learning.learning_state(keep, set(CONCEPTS), self.now, context=ctx2)
            norm = lambda st: {c: (st[c]["status"], st[c]["distinct_sure_correct"]) if c in st else ("learning", 0)  # noqa
                               for c in set(a) | set(b)}
            with self.subTest(k=k):
                self.assertEqual(norm(a), norm(b))


class P7TimeInvarianceTests(_Base):
    def test_P7_verdicts_do_not_change_as_now_advances(self):
        ref = evidence.build_context(BANK, self.rows, ledger=self.ledger, now=self.now, pbqs=[])
        base = [(ref.verdict(a).blocker, ref.verdict(a, use="first_attempt").blocker) for a in self.rows]
        for later in (timedelta(hours=13), timedelta(days=8), timedelta(days=60)):
            ctx = evidence.build_context(BANK, self.rows, ledger=self.ledger, now=self.now + later, pbqs=[])
            self.assertEqual([(ctx.verdict(a).blocker, ctx.verdict(a, use="first_attempt").blocker)
                              for a in self.rows], base, later)


if __name__ == "__main__":
    unittest.main()
