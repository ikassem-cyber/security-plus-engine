"""Evidence refactor stage S3 (SHADOW ONLY, 2026-11-12): typed mock sittings, mock items and showings in
evidence_ingest.ingest, compared with the CURRENT production results.

  MockDifferentialTests     the round-14 corpus (tools/round14_corpus.tar.gz, production-written) plus seeded mock-record
                            and ledger-row mutants: per sitting, the shadow's qualification (qualifying, reasons in
                            order, ineligible items, percent, freshness, guess share, by-domain) equals
                            readiness.mock_evidence; the showings equal evidence.collect_exposures (tags, times, taint,
                            reveals), every owner equals evidence.owner_of, and every accepted answer's previous showing
                            equals evidence.previous_exposure(own_tags). Production raising MalformedExposure <=>
                            the shadow ledger is `withheld`. A difference fails unless REGISTERED_DIFFERENCES has it.
  MockWriterTests           design MOCK-01..10 where expressible in shadow, driven by the production writers
                            (mock_exam.MockExamSession / score_session / mock_record, web_service.finish_mock /
                            append_mock_record / record_pbq_attempt, evidence.mock_state_exposures, test_sessions).
  Cyc14Tests                CYC14-01 / -03 / -05 by construction.
  MockRecordMutantTests     INV-09: type-space mutants of mock records and items: no exception, every record accounted.
  LedgerRowMutantTests      INV-10: ledger / open-session row mutants: no exception, every row accounted; unknown
                            context or contradictory kind -> LEGACY_UNKNOWN, never a reveal.
  OrderTests                I3 for mock and ledger rows.
  S3RuleRegistryTests       every S3 rule id has a rejection (firing) case and an honest-acceptance case from the
                            production writers.
  AnsweredAtTests           the S2 backlog item fixed in the shadow only (answered_at validated as a time).
Synthetic data only. Learner data (data/user) is never read or written. Seeds are class attributes."""
import ast
import copy
import dataclasses
import json
import random
import tarfile
import tempfile
import unittest
from collections import Counter
from datetime import timedelta
from pathlib import Path

from security_plus_engine import evidence, evidence_ingest as I, mock_exam, readiness
from security_plus_engine import test_sessions as ts, web_service as ws
from security_plus_engine.evidence_schema import MockMCQ, MockPBQ, MockPBQLink, RecordType, ShowingKind
from tests import round14_support as S
from tests.round11_harness import Clock, Workflow
from tests.test_refactor_s2_ingest import TYPE_VALUES, fuzz_row

REPO = Path(__file__).resolve().parents[1]
CORPUS = REPO / "tools" / "round14_corpus.tar.gz"
REV = evidence.load_content_revisions()
B, PBQS, T = S.B, S.PBQS, S.T
QS = list(B.values())
VALIDATED = frozenset(q.question_id for q in QS if (getattr(q, "content_review", None) or {})
                      .get("status", "agent_draft") in readiness.VALIDATED)
REVIEWED_PBQ = frozenset(readiness._reviewed_pbq_ids())
DURATION = mock_exam.load_profile()["published_facts"]["duration_minutes"]
DOMAIN_OF = tuple(sorted((q.question_id, q.domain) for q in QS))
OPTS = I.MockOptions(VALIDATED, REVIEWED_PBQ, None, DURATION, DOMAIN_OF)
FILES = ("study_history.json", "pbq_history.json", "mock_exam_history.json", "exposure_ledger.json")

# Differences between the shadow and the current production results that are INTENDED, each with its reason. A
# difference not matched here fails. `kind`: "mock" entries are matched against an unmatched production mock result
# (prod-only) and a shadow mock rejection with `rule`; "diagnostic" entries describe shadow-only diagnostics that
# change no decision (asserted by AnsweredAtTests).
REGISTERED_DIFFERENCES = {
    "CYC14-03-typed": {
        "kind": "mock", "rule": "mock.item_id", "production_reason": "malformed_item_id",
        "reason": "design §2.2: a mock item id is typed str at decode; a list id rejects the mock RECORD "
                  "(malformed_field). Production keeps it as a non-qualifying result with 'malformed_item_id'. "
                  "Both: never qualifying, no crash; production also counts it in mock_exams.count."},
    "typed-item-kind": {
        "kind": "mock", "rule": "mock.item_kind", "production_reason": "provenance",
        "reason": "a mock item kind other than 'mcq'/'pbq' is a closed-enum decode failure (malformed_field). "
                  "Production judges it as an MCQ for status, leaves it out of freshness and rejects the mock only "
                  "through 'provenance' (when validated_ids is given, as readiness() always does)."},
    "answered-at-note": {
        "kind": "diagnostic",
        "reason": "S2 backlog (shadow only): an MCQ/PBQ row's answered_at outside [shown_at, timestamp] or "
                  "unparseable is dropped from the event (answered_at None) with answered_at_note set. Production "
                  "accepts the row and falls back to the timestamp in evidence.answer_cutoff; the accept decision "
                  "is identical (no rejection is added), so no decision differs."},
}


REGISTERED_HITS = Counter()  # how often each registered difference was needed (a never-needed entry is stale)


def rows_of(d):
    return [json.loads((d / f).read_text(encoding="utf-8")) if (d / f).exists() else [] for f in FILES]


def shadow(study=(), pbq=(), mock=(), ledger=(), sessions=(), now=T, questions=None, mock_now="same"):
    return I.ingest(study, pbq, mock, ledger, sessions, questions=B if questions is None else questions, pbqs=PBQS,
                    revisions=REV, now=now, mock_options=OPTS, mock_now=now if mock_now == "same" else mock_now)


def production_mocks(study, pbq, mock, ledger, now, questions=None):
    qs = B if questions is None else questions
    return readiness.mock_evidence(mock, now, set(VALIDATED), study_history=study, pbq_history=pbq,
                                   duration_minutes=DURATION, domain_of=dict(DOMAIN_OF), exposure_ledger=ledger,
                                   questions=list(qs.values()), pbq_catalog=PBQS, reviewed_pbq_ids=set(REVIEWED_PBQ),
                                   revisions=REV)


def _prod_key(r):
    # ADVS3-05/-03 (Codex advisory-s3-20261113): the sitting it belongs to (submission time) and EVERY qualification
    # field, mcq_items included; mock_differences also compares the two result lists in order
    return (evidence.utc_time(r["submitted_at"]), r.get("mcq_items"), r["qualifying"], tuple(r["rejected"]), tuple(sorted(r["ineligible_items"].items())), r.get("percent"),
            r.get("fresh_items"), r.get("recent_seen_share"), r.get("fresh_percent"), r.get("guess_share"),
            r.get("guess_heavy"), tuple(sorted((d, v["points"], v["max"], v["items"], v["percent"])
                                               for d, v in (r.get("by_domain") or {}).items())))


def _shadow_key(m):
    q = m.qualification
    return (m.submitted_at, q.mcq_items, q.qualifying, q.reasons, q.ineligible_items, q.percent, q.fresh_items, q.recent_seen_share,
            q.fresh_percent, q.guess_share, q.guess_heavy, q.by_domain)


def mock_differences(study, pbq, mock, ledger, now, questions=None, label=""):
    """[(label, what, detail)] where the shadow's sittings differ from readiness.mock_evidence, minus registered."""
    try:
        prod, perr = production_mocks(study, pbq, mock, ledger, now, questions), None
    except evidence.MalformedExposure as exc:
        prod, perr = None, exc
    except Exception as exc:  # noqa: BLE001 - recorded
        return [(label, "production_raised", f"{type(exc).__name__}: {exc}")]
    try:
        led = shadow(study, pbq, mock, ledger, now=now, questions=questions)
    except Exception as exc:  # noqa: BLE001 - I1: the shadow never raises on a row
        return [(label, "shadow_raised", f"{type(exc).__name__}: {exc}")]
    out = []
    if led.accounted(I.MOCK_FILE) != len(mock):
        out.append((label, "mock_rows_unaccounted", (led.accounted(I.MOCK_FILE), len(mock))))
    if perr is not None or led.withheld:
        if (perr is not None) != bool(led.withheld):
            out.append((label, "withheld_mismatch", (str(perr), led.withheld)))
        return out
    p = Counter(_prod_key(r) for r in prod["results"])
    n = Counter(_shadow_key(m) for m in led.mock_sittings)
    prod_only, shadow_only = p - n, n - p
    pool = Counter(r.rule_id for r in led.rejections if r.record_type == RecordType.MOCK)
    for key in prod_only.elements():
        qualifying, reasons = key[2], key[3]  # key = (_submitted, mcq_items, qualifying, reasons, ...)
        hit = next((name for name, reg in REGISTERED_DIFFERENCES.items() if reg["kind"] == "mock"
                    and not qualifying and reg["production_reason"] in reasons and pool[reg["rule"]] > 0), None)
        if hit:
            pool[REGISTERED_DIFFERENCES[hit]["rule"]] -= 1
            REGISTERED_HITS[hit] += 1
        else:
            out.append((label, "production_only", key))
    for key in shadow_only.elements():
        out.append((label, "shadow_only", key))
    if not prod_only and not shadow_only:  # ADVS3-03: same sittings -> same ORDER (latest-mock suffixes read it)
        if [_prod_key(r) for r in prod["results"]] != [_shadow_key(m) for m in led.mock_sittings]:
            out.append((label, "order", [r["submitted_at"] for r in prod["results"]]))
    # rejections the shadow made that production did NOT list as a result: only the readiness-filter rules (the
    # records production ignores) may remain
    filtered = {"mock.not_object", "mock.record_type", "mock.summary", "mock.submitted_at", "mock.future"}
    for rule, left in pool.items():
        if left > 0 and rule not in filtered:
            out.append((label, "unmatched_shadow_rejection", rule))
    expected_results = len(mock) - sum(1 for r in led.rejections if r.record_type == RecordType.MOCK
                                       and r.rule_id in filtered)
    if prod["count"] != expected_results:
        out.append((label, "count", (prod["count"], expected_results)))
    return out


def showing_differences(study, pbq, mock, ledger, sessions=(), questions=None, label=""):
    """The shadow's showings vs evidence.collect_exposures (now=None): tags, times, taint, reveals, owners
    (owner_of), and every accepted answer's previous showing vs previous_exposure(own_tags)."""
    qs = B if questions is None else questions
    acc = evidence.accept_rows(study, pbq, questions=qs, pbqs=PBQS, revisions=REV, now=None)
    led = shadow(study, pbq, mock, ledger, sessions, now=None, questions=questions, mock_now=None)
    out = []
    for f, rows in ((I.LEDGER_FILE, ledger), (I.SESSION_FILE, sessions), (I.MOCK_FILE, mock)):
        if led.accounted(f) != len(rows):
            out.append((label, "unaccounted", f, led.accounted(f), len(rows)))
    try:
        exp = evidence.collect_exposures((), (), mock, ledger, sessions, None, acceptance=acc)
    except evidence.MalformedExposure:
        if not led.withheld:
            out.append((label, "production_raised_shadow_not_withheld"))
        return out
    if led.withheld:
        return out + [(label, "shadow_withheld_production_ok", led.withheld)]
    prod = Counter((k, t, tag, evidence.owner_of(exp, k, tag, t) if tag[0] in evidence.OWNER_TAGS else None)
                   for k, pairs in exp.tagged.items() for t, tag in pairs)
    mine = Counter((s.item_id, s.at, s.link, s.owner) for s in led.showings if s.at is not None)
    if prod != mine:
        out.append((label, "showings", sorted(map(repr, (prod - mine).elements()))[:3],
                    sorted(map(repr, (mine - prod).elements()))[:3]))
    if set(exp.tainted) != set(led.tainted):
        out.append((label, "tainted", sorted(set(exp.tainted) ^ set(led.tainted))))
    reveals = {(s.item_id, s.at) for s in led.showings if s.at is not None
               and s.kind in (ShowingKind.REVEAL_IMMEDIATE, ShowingKind.REVEAL_RESULTS)}
    if reveals != exp.reveals:
        out.append((label, "reveals", sorted(map(repr, reveals ^ exp.reveals))[:3]))
    events = {e.source.sha256: e for e in led.answers + led.pbq_responses}
    for kind, rows in (("mcq", acc.study), ("pbq", acc.pbq)):
        for r in rows:
            e = events.get(I.canonical_sha256(evidence._canon(r)))
            if e is None:
                out.append((label, "accepted_row_without_event", kind))
                continue
            ident, t = e.item_id, e.timestamp
            want = evidence.previous_exposure(exp, ident, t, evidence.own_tags(r, kind))
            got = led.previous_showing(ident, t, own=I.own_links(e))
            if want != got:
                out.append((label, "previous_showing", ident, want, got))
    return out


class _Corpus:
    tmp = None
    histories = None

    @classmethod
    def load(cls):
        if cls.histories is not None:
            return cls.histories
        cls.tmp = tempfile.TemporaryDirectory()
        cls.histories = []
        if not CORPUS.exists():
            return cls.histories
        with tarfile.open(CORPUS) as tar:
            for m in tar.getmembers():
                if m.isfile() and m.name.startswith("corpus/") and ".." not in m.name.split("/") \
                        and m.name.endswith(".json"):
                    target = Path(cls.tmp.name) / m.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(tar.extractfile(m).read())
        for d in sorted((Path(cls.tmp.name) / "corpus").iterdir()):
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            if "error" in meta:
                continue
            questions = None
            if meta.get("bank_edit"):
                questions = dict(B)
                for qid, suffix in meta["bank_edit"].items():
                    questions[qid] = dataclasses.replace(B[qid], prompt=B[qid].prompt + suffix)
            cls.histories.append((d.name, *rows_of(d), evidence.utc_time(meta["now"]), questions))
        return cls.histories


def honest_histories():
    return [h for h in _Corpus.load() if h[0].startswith(("web_", "cli_"))]


_LIVE = []


def mock_base():
    """An honest web mock (partial PBQs) written NOW by the production writers (MockWriterTests.sit under the round-11
    harness: MockExamSession, score_session, mock_record, record_pbq_attempt, finish_mock, mock_state_exposures), so
    it qualifies against the CURRENT content (the corpus mocks were recorded before later PBQ revisions and are now,
    correctly, item_superseded_version). Built once; callers deep-copy before mutating."""
    if not _LIVE:
        g = MockWriterTests("sit")
        g.setUp()
        try:
            rec, start = g.sit("partial")
            study, pbq, mock, ledger = g.files()
        finally:
            g.doCleanups()
            g.tmp.cleanup()
        _LIVE.append((study, pbq, mock, ledger, start + timedelta(days=1)))
    return copy.deepcopy(_LIVE[0])


# ================================================================================================ differential

class MockDifferentialTests(unittest.TestCase):
    SEED, MOCK_MUTANTS, LEDGER_MUTANTS = 20261115, 240, 400

    @classmethod
    def setUpClass(cls):
        cls.histories = _Corpus.load()

    def test_corpus_exists(self):
        self.assertTrue(CORPUS.exists())
        self.assertGreaterEqual(len(self.histories), 170)
        self.assertGreaterEqual(sum(1 for h in self.histories if h[3]), 12)  # histories with mock records

    def test_corpus_mock_qualification_identical(self):
        diffs, sittings = [], 0
        for name, study, pbq, mock, ledger, now, questions in self.histories:
            diffs += mock_differences(study, pbq, mock, ledger, now, questions, name)
            sittings += len(mock)
        self.assertGreaterEqual(sittings, 20)
        self.assertEqual(diffs, [])

    def test_corpus_showings_owners_and_previous_showing_identical(self):
        diffs, n = [], 0
        for name, study, pbq, mock, ledger, now, questions in self.histories:
            diffs += showing_differences(study, pbq, mock, ledger, (), questions, name)
            n += len(ledger)
        self.assertGreater(n, 300)
        self.assertEqual(diffs, [])

    def test_mock_record_mutants_identical(self):
        rng = random.Random(self.SEED)
        base = [h for h in honest_histories() if h[3]]
        self.assertTrue(base)
        diffs, cases, rules = [], 0, Counter()
        for n in range(self.MOCK_MUTANTS):
            name, study, pbq, mock, ledger, now, questions = base[n % len(base)]
            mk = [mock_mutant(rng, r) for r in mock]
            if rng.random() < 0.2:
                mk.append(copy.deepcopy(rng.choice(mock)))
            cases += 1
            diffs += mock_differences(study, pbq, mk, ledger, now, questions, f"{name}#mock{n}")
            led = shadow(study, pbq, mk, ledger, now=now, questions=questions)
            rules.update(r.rule_id for r in led.rejections if r.record_type == RecordType.MOCK)
            for m in led.mock_sittings:
                rules.update(m.qualification.rule_ids if m.qualification else ())
        self.assertEqual(diffs, [])
        self.assertGreater(REGISTERED_HITS["CYC14-03-typed"], 0)  # the registered differences are exercised
        self.assertGreaterEqual(cases, 200)
        self.assertGreaterEqual(len(rules), 8, rules)  # the mutants reach many rules (not a vacuous pass)

    def test_ledger_and_session_row_mutants_identical(self):
        rng = random.Random(self.SEED + 1)
        base = [h for h in honest_histories() if h[4]]
        diffs, kinds = [], Counter()
        for n in range(self.LEDGER_MUTANTS):
            name, study, pbq, mock, ledger, now, questions = base[n % len(base)]
            led_rows = list(ledger)
            for _ in range(rng.randint(1, 3)):
                led_rows.append(ledger_mutant(rng, rng.choice(ledger)))
            sessions = [session_mutant(rng, r) for r in session_rows_from(ledger, rng)]
            diffs += showing_differences(study, pbq, mock, led_rows, sessions, questions, f"{name}#led{n}")
            kinds.update(s.kind for s in shadow(study, pbq, mock, led_rows, sessions, now=None,
                                                questions=questions).showings)
        self.assertEqual(diffs[:5], [])
        for k in (ShowingKind.LEGACY_UNKNOWN, ShowingKind.REVEAL_IMMEDIATE, ShowingKind.SERVED_OPEN,
                  ShowingKind.ANSWERED):
            self.assertGreater(kinds[k], 0, k)


# ================================================================================================ mutants

MOCK_ITEM_FIELDS = ("id", "kind", "points", "max", "answered", "correct", "chosen", "confidence", "answered_at",
                    "content_fingerprint", "provisional", "domain")
MOCK_FIELDS = ("record_type", "started_at", "submitted_at", "minutes_used", "overall", "unseen", "items", "seed",
               "provisional")


def mock_mutant(rng, record):
    """One or two single-field mutations of a mock record: a top-level field, a summary field, or a field of one
    item (any value of the type space, or deleted); 3 % of the time the whole record is replaced."""
    r = copy.deepcopy(record)
    for _ in range(rng.randint(1, 2)):
        roll = rng.random()
        if roll < 0.03:
            return copy.deepcopy(rng.choice(TYPE_VALUES))
        if roll < 0.25:
            f = rng.choice(MOCK_FIELDS)
            if rng.random() < 0.15:
                r.pop(f, None)
            else:
                r[f] = copy.deepcopy(rng.choice(TYPE_VALUES))
        elif roll < 0.35 and isinstance(r.get("overall"), dict):
            r["overall"]["percent"] = rng.choice([0, 50.0, 100, 101, -1, None, "x", 96.8])
        elif isinstance(r.get("items"), list) and r["items"]:
            it = rng.choice(r["items"])
            if not isinstance(it, dict):
                continue
            f = rng.choice(MOCK_ITEM_FIELDS)
            if rng.random() < 0.1:
                it.pop(f, None)
            elif f == "id" and rng.random() < 0.5:
                it["id"] = [it["id"]] if isinstance(it.get("id"), str) else ["Q0001"]
            elif f in ("answered", "correct", "chosen", "points") and rng.random() < 0.6:
                it.update(answered=False, chosen=None, correct=False, points=0)  # the writer's unanswered shape
            else:
                it[f] = copy.deepcopy(rng.choice(TYPE_VALUES))
    return r


def ledger_mutant(rng, row):
    r = copy.deepcopy(row)
    roll = rng.random()
    if roll < 0.1:
        r["context"] = rng.choice(["unknown_context", "reveal_made_up", 5, None, "adaptive_open", "mock_exam"])
    elif roll < 0.2:
        r["reveal_kind"] = rng.choice(["results", "immediate", "mock_review", "bogus", None, 3])
    elif roll < 0.3:
        r["attempt_id"] = rng.choice([["a"], "", 7, "not-an-answer"])
    elif roll < 0.4:
        r["timestamp"] = rng.choice(["2026-11-12T09:00:00", "garbage", None, 5])
    elif roll < 0.45:
        r["item_id"] = rng.choice([[r.get("item_id")], ["Q0001", "Q0002"], "", None, 5])
    elif roll < 0.5:
        r["record_type"] = rng.choice(["exposure", "mock", None])
    elif roll < 0.6:
        r["owner_attempt_id"] = rng.choice([r.get("attempt_id"), "x", ""])
    elif roll < 0.7:
        r["content_fingerprint"] = rng.choice(["sha256:0000000000000000", 5, None])
    else:
        r = fuzz_row(rng, r)
    return r


def session_rows_from(ledger, rng):
    """Open-session showings in the writer's shape (test_sessions.open_showing_exposures), built from ledger rows."""
    out = []
    for r in rng.sample(ledger, min(len(ledger), rng.randint(0, 2))):
        out.append({"item_id": r.get("item_id"), "kind": r.get("kind", "mcq"), "shown_at": r.get("timestamp"),
                    "sitting": "sess-x", "owner_attempt_id": r.get("attempt_id") or "owner-x",
                    "context": "custom_quiz_open"})
    return out


def session_mutant(rng, row):
    r = copy.deepcopy(row)
    if rng.random() < 0.4:
        f = rng.choice(("item_id", "shown_at", "owner_attempt_id", "sitting"))
        r[f] = copy.deepcopy(rng.choice(TYPE_VALUES))
    elif rng.random() < 0.05:
        return copy.deepcopy(rng.choice(TYPE_VALUES))
    return r


# ================================================================================================ production writers

class MockWriterTests(Workflow):
    """MOCK-01..10 (design §5.6) in shadow, every record written by the production writers."""
    pbq_writer_takes_responses = True

    def sit(self, mode="full", interface="web", skip=(), submit_minutes=80, archive=False):
        """The Mock Exam page / CLI `--mock` in their order (tests.test_round14.HonestMockQualifiesTests.sit), with
        the in-progress exposure trail (evidence.mock_state_exposures through web_service.record_mock_exposures) and
        optional MCQ indexes left unanswered (`skip`, e.g. an auto-submit at the time limit)."""
        from security_plus_engine.main import QUESTIONS
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form(QUESTIONS, [p for p in PBQS.values() if ts.eligible_pbq(p)], [], [], profile,
                                       seed=7)
        start = Clock.current
        s = mock_exam.MockExamSession(form, start)
        responses = {}
        for i, it in enumerate(form["items"]):
            s.go(i)
            t = start + timedelta(seconds=30 * (i + 1))
            if it["kind"] == "mcq" and i not in skip:
                s.answer(B[it["id"]].correct_answer, t, "sure")
                responses[str(i)] = B[it["id"]].correct_answer
            elif it["kind"] == "pbq" and mode != "blank":
                s.answer(S.solution_responses(PBQS[it["id"]], partial=mode == "partial"), t, "sure")
                responses[str(i)] = "pbq"
        state = {"form": form, "started_at": start.isoformat(), "position": len(form["items"]) - 1,
                 "responses": responses}
        context = "mock_exam_archived" if archive else "mock_exam"
        evidence.record_exposures(evidence.mock_state_exposures(state, (start + timedelta(minutes=1)).isoformat(),
                                                                context), ws.exposure_ledger_path())
        if archive:
            return None, start
        s.submit(start + timedelta(minutes=submit_minutes))
        result = mock_exam.score_session(s, B, PBQS, profile)
        rec = mock_exam.mock_record(result)
        if interface == "cli":
            ws.append_mock_record(rec)
        for row in result["items"]:
            if row["kind"] == "pbq" and row["answered"] and row.get("result") is not None:
                ws.record_pbq_attempt(PBQS[row["id"]], row["result"], row["confidence"],
                                      f"mock-{rec['started_at']}-{row['id']}", mode="mock_exam", interface=interface,
                                      shown_at=rec["started_at"], content_fingerprint=row.get("content_fingerprint"),
                                      responses=s.responses.get(row["index"]))
        if interface == "web":
            ws.finish_mock(rec)
        return rec, start

    def files(self):
        return (ws.read_history(), ws.read_pbq_history(), ws.read_mock_history(), ws.read_exposure_ledger())

    def judge(self, now=None):
        now = now or Clock.current + timedelta(days=1)
        study, pbq, mock, ledger = self.files()
        led = shadow(study, pbq, mock, ledger, now=now)
        self.assertEqual(mock_differences(study, pbq, mock, ledger, now), [])
        self.assertEqual(showing_differences(study, pbq, mock, ledger), [])
        return led

    def reset(self):
        for f in FILES:
            (self.dir / f).unlink(missing_ok=True)
        Clock.advance(days=3)

    def test_mock_01_02_03_honest_full_partial_blank_qualify(self):
        for interface in ("web", "cli"):
            for mode in ("full", "partial", "blank"):
                with self.subTest(interface=interface, mode=mode):
                    self.reset()
                    self.sit(mode, interface)
                    led = self.judge()
                    self.assertEqual(led.rejections, ())
                    self.assertEqual(led.withheld, ())
                    (m,) = led.mock_sittings
                    self.assertTrue(m.qualification.qualifying, m.qualification.reasons)
                    pbqs = [it for it in m.items if isinstance(it, MockPBQ)]
                    self.assertTrue(pbqs)
                    if mode == "blank":  # MOCK-03: blank PBQs score 0 and need no native row
                        self.assertTrue(all(p.link == MockPBQLink.NOT_ANSWERED and p.points == 0 and p.native is None
                                            for p in pbqs))
                    else:
                        self.assertTrue(all(p.link == MockPBQLink.VERIFIED and p.native for p in pbqs))

    def test_mock_04_05_unanswered_mcq_scores_zero_and_is_never_judged_as_an_answer(self):
        """MOCK-04 (CYC14-01) and MOCK-05: MCQs left unanswered at an auto-submit at the time limit."""
        rec, start = self.sit("full", skip=(0, 1, 2), submit_minutes=DURATION)
        led = self.judge()
        (m,) = led.mock_sittings
        skipped = [it for it in m.items if isinstance(it, MockMCQ) and not it.answered]
        self.assertEqual(len(skipped), 3)
        self.assertTrue(all(it.points == 0 and it.chosen is None for it in skipped))
        self.assertNotIn("item_inconsistent_record", m.qualification.reasons)
        self.assertTrue(set(m.qualification.reasons) <= set(readiness.MOCK_REJECTION_REASONS))
        self.assertTrue(m.qualification.qualifying, m.qualification.reasons)

    def test_mock_06_answering_one_more_item_never_flips_qualifying_to_false(self):
        """MOCK-06 / I7: random skipped sets; answering one more skipped MCQ honestly never turns a qualifying sitting
        into a non-qualifying one (this qualification has no score threshold)."""
        rng = random.Random(20261116)
        for case in range(6):
            skip = set(rng.sample(range(0, 60), rng.randint(2, 12)))
            got = []
            for s in (skip, skip - {min(skip)}):
                self.reset()
                self.sit("partial", skip=s)
                (m,) = self.judge().mock_sittings
                got.append(m.qualification.qualifying)
            with self.subTest(case=case, skip=sorted(skip)):
                self.assertFalse(got[0] and not got[1], got)

    def test_mock_07_answered_pbq_without_native_is_unverifiable(self):
        """MOCK-07 (CYC14-05): the native PBQ rows removed; points > 0 and points 0 alike."""
        self.sit("partial")
        study, pbq, mock, ledger = self.files()
        now = Clock.current + timedelta(days=1)
        rec = copy.deepcopy(mock[0])
        zero = copy.deepcopy(rec)
        first = next(it for it in zero["items"] if it["kind"] == "pbq")
        zero["overall"]["percent"] = round(100 * (sum(it["points"] for it in zero["items"]) - first["points"])
                                           / sum(it["max"] for it in zero["items"]), 1)
        first["points"] = 0.0
        for record in (rec, zero):
            with self.subTest(points=[it["points"] for it in record["items"] if it["kind"] == "pbq"][0]):
                led = shadow(study, [], [record], ledger, now=now)
                (m,) = led.mock_sittings
                links = {it.link for it in m.items if isinstance(it, MockPBQ)}
                self.assertEqual(links, {MockPBQLink.UNVERIFIABLE})
                self.assertIn("item_pbq_unverifiable", m.qualification.reasons)
                self.assertFalse(m.qualification.qualifying)
                self.assertEqual(mock_differences(study, [], [record], ledger, now), [])

    def test_mock_08_abandoned_mock_is_showings_only(self):
        """MOCK-08: an archived (abandoned) mock leaves showings and no sitting; it never qualifies anything."""
        self.sit("full", archive=True)
        led = self.judge()
        self.assertEqual(led.mock_sittings, ())
        kinds = {s.kind for s in led.showings}
        self.assertEqual(kinds, {ShowingKind.MOCK_SITTING})
        self.assertTrue(all(s.owner is None and s.context == "mock_exam_archived" for s in led.showings))

    def test_mock_10_cli_and_web_mock_events_identical(self):
        events = {}
        for interface in ("web", "cli"):
            self.reset()
            self.sit("partial", interface)
            (m,) = self.judge().mock_sittings
            # the native key names the sitting start ("mock-<started_at>-<id>"); everything else must be equal
            items = tuple(dataclasses.replace(it, native="<native>" if it.native else None)
                          if isinstance(it, MockPBQ) else it for it in m.items)
            events[interface] = (items, m.qualification, m.submitted_at - m.started_at)
        self.assertEqual(events["web"][0], events["cli"][0])
        self.assertEqual(events["web"][1:], events["cli"][1:])

    def test_honest_writers_produce_no_s3_rejection(self):
        """I6 for S3: a mock (web), its review reveal (test_sessions.record_mock_reveal), an Adaptive showing, a quiz
        with feedback, a fixed-form session item on screen (open_showing_exposures) and an archived mock."""
        rec, start = self.sit("partial")
        Clock.advance(minutes=85)  # the review is opened after the submission
        ts.record_mock_reveal(rec, ws.exposure_ledger_path())
        Clock.advance(days=1)
        a = B["Q0082"]
        self.adaptive(a, a.correct_answer, "sure")
        self.quiz(B["Q4017"], B["Q4017"].correct_answer, "unsure")
        plan = ts.build_session({"objectives": ["2.1"]}, 4, mode="custom_quiz", seed=3, feedback="immediate")
        state = ts.start_session(plan, accept_shortfall=True)
        state = ts.mark_shown(state, 0)
        sessions = ts.open_showing_exposures()
        self.assertTrue(sessions)
        study, pbq, mock, ledger = self.files()
        now = Clock.current + timedelta(minutes=5)
        led = shadow(study, pbq, mock, ledger, sessions, now=now)
        self.assertEqual(led.rejections, ())
        self.assertEqual(led.withheld, ())
        kinds = Counter(s.kind for s in led.showings)
        for k in (ShowingKind.ANSWERED, ShowingKind.MOCK_SITTING, ShowingKind.MOCK_REVIEW, ShowingKind.SERVED_OPEN,
                  ShowingKind.REVEAL_IMMEDIATE):
            self.assertGreater(kinds[k], 0, k)
        self.assertEqual(kinds[ShowingKind.LEGACY_UNKNOWN], 0)
        # O-rule: every reveal of an answer and every open showing whose owner answered is owned by that answer
        for s in led.showings:
            if s.kind == ShowingKind.REVEAL_IMMEDIATE:
                self.assertIsNotNone(s.owner, s)
                self.assertEqual(led.answer(s.owner).item_id, s.item_id)
            if s.kind == ShowingKind.MOCK_REVIEW:
                self.assertIsNone(s.owner)  # a mock review never names an owner
        self.assertEqual(showing_differences(study, pbq, mock, ledger, sessions), [])
        (m,) = led.mock_sittings
        self.assertTrue(m.qualification.qualifying)


class MockDerivationTests(unittest.TestCase):
    def test_mock_09_points_single_derivation(self):
        """MOCK-09: the shadow never computes an item's points; the only derivation it calls is mock_exam.pbq_points
        (to compare with the stored PBQ points), and no function of its own derives points."""
        tree = ast.parse(Path(I.__file__).read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "pbq_points"]
        self.assertEqual(len(calls), 1)
        defs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and "points" in n.name]
        self.assertEqual(defs, [])


# ================================================================================================ CYC14

class Cyc14Tests(unittest.TestCase):
    def setUp(self):
        self.study, self.pbq, self.mock, self.ledger, self.now = mock_base()

    def test_cyc14_01_unanswered_mcq_is_typed_and_not_judged(self):
        rec = copy.deepcopy(self.mock[0])
        it = next(x for x in rec["items"] if x["kind"] == "mcq")
        it.update(answered=False, chosen=None, correct=False, points=0)
        rec["overall"]["percent"] = round(100 * sum(x["points"] for x in rec["items"])
                                          / sum(x["max"] for x in rec["items"]), 1)
        led = shadow(self.study, self.pbq, [rec], self.ledger, now=self.now)
        (m,) = led.mock_sittings
        item = next(x for x in m.items if x.item_id == it["id"])
        self.assertIsInstance(item, MockMCQ)
        self.assertFalse(item.answered)
        self.assertNotIn("item_inconsistent_record", m.qualification.reasons)
        self.assertEqual(mock_differences(self.study, self.pbq, [rec], self.ledger, self.now), [])
        # a contradictory "unanswered" item (a choice recorded) stays an answer claim and is rejected as before
        bad = copy.deepcopy(rec)
        next(x for x in bad["items"] if x["id"] == it["id"])["chosen"] = 2
        (m2,) = shadow(self.study, self.pbq, [bad], self.ledger, now=self.now).mock_sittings
        self.assertTrue(next(x for x in m2.items if x.item_id == it["id"]).answered)
        self.assertIn("contradictory_answered", m2.qualification.reasons)

    def test_cyc14_03_list_item_id_rejects_the_record_without_crashing(self):
        rec = copy.deepcopy(self.mock[0])
        rec["items"][0]["id"] = [rec["items"][0]["id"]]
        led = shadow(self.study, self.pbq, [rec], self.ledger, now=self.now)
        self.assertEqual(led.mock_sittings, ())
        (r,) = [x for x in led.rejections if x.record_type == RecordType.MOCK]
        self.assertEqual((r.rule_id, r.reason), ("mock.item_id", "malformed_field"))
        self.assertIn(rec["items"][0]["id"][0], led.tainted)  # the named id is still a showing at an unknown time
        self.assertEqual(mock_differences(self.study, self.pbq, [rec], self.ledger, self.now), [])  # registered

    def test_cyc14_05_zero_point_answered_pbq_without_native(self):
        rec = copy.deepcopy(self.mock[0])
        pbq_ids = {x["id"] for x in rec["items"] if x["kind"] == "pbq"}
        natives = [p for p in self.pbq if p.get("pbq_id") not in pbq_ids]
        led = shadow(self.study, natives, [rec], self.ledger, now=self.now)
        (m,) = led.mock_sittings
        self.assertTrue(all(x.link == MockPBQLink.UNVERIFIABLE and x.native is None
                            for x in m.items if isinstance(x, MockPBQ)))


# ================================================================================================ INV-09 / INV-10

class MockRecordMutantTests(unittest.TestCase):
    SEED, CASES = 20261117, 1000

    def test_inv_09_mock_record_mutants_never_raise_and_are_accounted(self):
        study, pbq, mock, ledger, now = mock_base()
        rng = random.Random(self.SEED)
        crashes, rules = [], Counter()
        for n in range(self.CASES):
            mk = [mock_mutant(rng, mock[0]) for _ in range(rng.randint(1, 2))]
            try:
                led = shadow(study, pbq, mk, ledger, now=now)
            except Exception as exc:  # noqa: BLE001
                crashes.append((n, f"{type(exc).__name__}: {exc}"))
                continue
            self.assertEqual(led.accounted(I.MOCK_FILE), len(mk), n)
            for r in led.rejections:
                if r.record_type == RecordType.MOCK:
                    self.assertIn(r.rule_id, I.MOCK_RULES)
                    self.assertEqual(r.reason, I.MOCK_RULES[r.rule_id][0])
                    rules[r.rule_id] += 1
            for m in led.mock_sittings:
                if m.qualification is not None:
                    self.assertTrue(set(m.qualification.rule_ids) <= set(I.QUALIFY_RULES))
                    self.assertTrue(set(m.qualification.reasons) <= set(readiness.MOCK_REJECTION_REASONS))
                    rules.update(m.qualification.rule_ids)
        self.assertEqual(crashes, [])
        for rule in ("mock.item_id", "mock.item_no_id", "mock.summary", "mock.items_not_list", "mock.q.unscored",
                     "mock.q.summary_mismatch", "mock.q.contradictory_answered", "mock.q.answer_time"):
            self.assertGreater(rules[rule], 0, rule)


class LedgerRowMutantTests(unittest.TestCase):
    SEED, CASES = 20261118, 1000

    def test_inv_10_ledger_row_mutants_never_raise_and_are_accounted(self):
        hs = [h for h in honest_histories() if h[4]]
        rng = random.Random(self.SEED)
        crashes = []
        for n in range(self.CASES):
            name, study, pbq, mock, ledger, now, questions = hs[n % len(hs)]
            rows = [ledger_mutant(rng, rng.choice(ledger)) for _ in range(rng.randint(1, 4))]
            sessions = [session_mutant(rng, r) for r in session_rows_from(ledger, rng)]
            try:
                led = shadow(study, pbq, mock, rows, sessions, now=now, questions=questions)
            except Exception as exc:  # noqa: BLE001
                crashes.append((n, f"{type(exc).__name__}: {exc}"))
                continue
            self.assertEqual(led.accounted(I.LEDGER_FILE), len(rows), n)
            self.assertEqual(led.accounted(I.SESSION_FILE), len(sessions), n)
        self.assertEqual(crashes, [])

    def test_inv_10_unknown_or_contradictory_kind_is_legacy_unknown_and_never_a_reveal(self):
        study, pbq, mock, ledger, now = next((h[1], h[2], h[3], h[4], h[5]) for h in honest_histories()
                                             if h[0] == "web_custom_quiz_immediate")
        row = next(r for r in ledger if r.get("reveal_kind") == "immediate")
        legacy = {k: v for k, v in row.items() if k != "reveal_kind"}
        cases = {"unknown_context": dict(legacy, context="reveal_made_up"),
                 "contradictory_kind": dict(row, reveal_kind="results"),
                 "unknown_declared": dict(row, reveal_kind="bogus"),
                 "non_string_context": dict(legacy, context=5)}
        for name, bad in cases.items():
            with self.subTest(name):
                led = shadow(study, pbq, mock, [bad], now=None, mock_now=None)
                (s,) = [x for x in led.showings if x.source.file == I.LEDGER_FILE]
                self.assertEqual(s.kind, ShowingKind.LEGACY_UNKNOWN)
                # not a reveal: its link is the row tag, never ("reveal", ...)
                self.assertNotEqual(s.link[0], "reveal")
                self.assertEqual(showing_differences(study, pbq, mock, [bad]), [])
        # production rule kept (round 14 A3): a VALID writer-declared kind is trusted even for a context the closed
        # table does not know (only a contradiction with a known entry fails closed)
        led = shadow(study, pbq, mock, [dict(row, context="reveal_made_up")], now=None, mock_now=None)
        self.assertEqual([x.kind for x in led.showings if x.source.file == I.LEDGER_FILE],
                         [ShowingKind.REVEAL_IMMEDIATE])

    def test_inv_10_naive_time_and_list_attempt_id(self):
        study, pbq, mock, ledger, now = next((h[1], h[2], h[3], h[4], h[5]) for h in honest_histories()
                                             if h[0] == "web_custom_quiz_immediate")
        row = next(r for r in ledger if r.get("reveal_kind") == "immediate")
        naive = dict(row, timestamp="2026-11-12T09:00:40")
        led = shadow(study, pbq, mock, [naive], now=None, mock_now=None)
        self.assertIn(row["item_id"], led.tainted)
        listed = dict(row, attempt_id=[row["attempt_id"]])
        led = shadow(study, pbq, mock, [listed], now=None, mock_now=None)
        (s,) = [x for x in led.showings if x.source.file == I.LEDGER_FILE]
        # a list attempt id is never itself a key; the legacy exposure_id reference may still name the answer (Q6)
        self.assertTrue(s.owner is None or s.owner == row["attempt_id"], s.owner)
        self.assertEqual(showing_differences(study, pbq, mock, [listed]), [])

    def test_o_rule_contradictory_fingerprint_leaves_the_showing_unowned(self):
        """INV-08 / CYC14-02 at the event level: a reveal naming answer A with another fingerprint is UNOWNED, so it
        is not A's own showing (previous_showing for A sees it)."""
        study, pbq, mock, ledger, now = next((h[1], h[2], h[3], h[4], h[5]) for h in honest_histories()
                                             if h[0] == "web_custom_quiz_immediate")
        row = next(r for r in ledger if r.get("reveal_kind") == "immediate")
        moved = dict(row, content_fingerprint="sha256:0000000000000000",
                     timestamp=(evidence.utc_time(row["timestamp"]) - timedelta(seconds=5)).isoformat())
        led = shadow(study, pbq, mock, [row, moved], now=None, mock_now=None)
        owned = {s.at: s.owner for s in led.showings if s.source.file == I.LEDGER_FILE}
        self.assertEqual(owned[evidence.utc_time(row["timestamp"])], row["attempt_id"])
        self.assertIsNone(owned[evidence.utc_time(moved["timestamp"])])
        a = led.answer(row["attempt_id"])
        self.assertEqual(led.previous_showing(a.item_id, a.timestamp, own=I.own_links(a)),
                         evidence.utc_time(moved["timestamp"]))
        self.assertEqual(showing_differences(study, pbq, mock, [row, moved]), [])


# ================================================================================================ I3

class OrderTests(unittest.TestCase):
    SEED, CASES = 20261119, 120

    def test_permuting_mock_ledger_and_session_rows_gives_identical_ledgers(self):
        rng = random.Random(self.SEED)
        hs = [h for h in honest_histories() if h[3] or h[4]]
        bad = []
        for n in range(self.CASES):
            name, study, pbq, mock, ledger, now, questions = hs[n % len(hs)]
            mk = list(mock) + [mock_mutant(rng, rng.choice(mock)) for _ in range(rng.randint(0, 2))] if mock else []
            led_rows = list(ledger) + ([ledger_mutant(rng, rng.choice(ledger))] if ledger else [])
            sessions = session_rows_from(ledger, rng) if ledger else []
            ref = shadow(study, pbq, mk, led_rows, sessions, now=now, questions=questions)
            study, pbq = list(study), list(pbq)  # copies: the cached corpus is never reordered
            for f in (mk, led_rows, sessions, study, pbq):
                rng.shuffle(f)
            got = shadow(study, pbq, mk, led_rows, sessions, now=now, questions=questions)
            if (got.mock_sittings, got.showings, got.rejections, got.withheld) != \
                    (ref.mock_sittings, ref.showings, ref.rejections, ref.withheld):
                bad.append((name, n))
        self.assertEqual(bad, [])


# ================================================================================================ rule registry

def _base():
    return mock_base()


def _mock_with(fn):
    def build():
        study, pbq, mock, ledger, now = _base()
        rec = copy.deepcopy(mock[0])
        out = fn(rec)
        return study, pbq, [rec if out is None else out], ledger, (), now
    return build


def _set_item(field, value, kind="mcq"):
    def fn(rec):
        next(x for x in rec["items"] if x["kind"] == kind)[field] = value
    return fn


def _ledger_with(fn):
    def build():
        study, pbq, mock, ledger, now = _base()
        rows = [fn(copy.deepcopy(ledger[0]) if ledger else {"record_type": "exposure", "item_id": "Q0001",
                                                              "timestamp": now.isoformat(), "context": "mock_exam"})]
        return study, pbq, mock, rows, (), now
    return build


def _session_with(row):
    def build():
        study, pbq, mock, ledger, now = _base()
        return study, pbq, mock, ledger, [row], now
    return build


def _unscore(rec):
    rec["items"][0]["points"] = "x"


def _mismatch(rec):
    rec["overall"]["percent"] = 10.0


def _contradict(rec):
    it = next(x for x in rec["items"] if x["kind"] == "mcq")
    it["answered"] = False


def _late(rec):
    rec["items"][0]["answered_at"] = (evidence.utc_time(rec["submitted_at"]) + timedelta(hours=1)).isoformat()


def _overtime(rec):
    rec["submitted_at"] = (evidence.utc_time(rec["started_at"]) + timedelta(hours=9)).isoformat()


def _no_native(rec):
    return rec  # used with an empty PBQ history (below)


def _guess(rec):
    for x in rec["items"]:
        if x["kind"] == "mcq":
            x["confidence"] = "guess"


def _stale_build():
    study, pbq, mock, ledger, now = _base()
    return study, pbq, mock, ledger, (), now + timedelta(days=400)


def _fresh_build():
    study, pbq, mock, ledger, now = _base()
    rec = mock[0]
    start = evidence.utc_time(rec["started_at"])
    seen = [{"record_type": "exposure", "exposure_id": f"x:{i}", "item_id": it["id"], "context": "adaptive_unanswered",
             "sitting": "other", "timestamp": (start - timedelta(days=1)).isoformat()}
            for i, it in enumerate(rec["items"]) if it["kind"] == "mcq"]
    return study, pbq, mock, ledger + seen, (), now


def _status_build():
    study, pbq, mock, ledger, now = _base()
    rec = copy.deepcopy(mock[0])
    rec["provisional"] = True
    return study, pbq, [rec], ledger, (), now


def _short_build():
    study, pbq, mock, ledger, now = _base()
    rec = copy.deepcopy(mock[0])
    rec["items"] = rec["items"][:5]
    rec["overall"]["percent"] = round(100 * sum(x["points"] for x in rec["items"])
                                      / sum(x["max"] for x in rec["items"]), 1)
    return study, pbq, [rec], ledger, (), now


def _provenance_build():
    study, pbq, mock, ledger, now = _base()
    rec = copy.deepcopy(mock[0])
    rec["items"][1]["id"] = rec["items"][0]["id"]  # a repeated item
    return study, pbq, [rec], ledger, (), now


def _pbq_link_build():
    study, pbq, mock, ledger, now = _base()
    return study, [], mock, ledger, (), now


# rule id -> builder of (study, pbq, mock, ledger, sessions, now) whose shadow ledger fires the rule
FIRING_CASES = {
    "mock.not_object": _mock_with(lambda rec: ["not", "a", "mock"]),
    "mock.items_not_list": _mock_with(lambda rec: dict(rec, items={"a": 1})),
    "mock.item_no_id": _mock_with(_set_item("id", None)),
    "mock.record_type": _mock_with(lambda rec: dict(rec, record_type="mock")),
    "mock.summary": _mock_with(lambda rec: dict(rec, overall={"percent": 140})),
    "mock.submitted_at": _mock_with(lambda rec: dict(rec, submitted_at="2026-11-12T10:20:00")),
    "mock.future": _mock_with(lambda rec: dict(rec, submitted_at="2099-01-01T00:00:00+00:00")),
    "mock.item_id": _mock_with(_set_item("id", ["Q0001"])),
    "mock.item_kind": _mock_with(_set_item("kind", "essay")),
    "ledger.not_exposure": _ledger_with(lambda r: dict(r, record_type="mock")),
    "ledger.no_item": _ledger_with(lambda r: dict(r, item_id="")),
    "ledger.no_time": _ledger_with(lambda r: dict(r, timestamp="garbage")),
    "session.not_object": _session_with(["not", "an", "object"]),
    "session.no_item": _session_with({"item_id": None, "shown_at": "2026-11-12T09:00:00+00:00"}),
    "session.no_time": _session_with({"item_id": "Q0001", "shown_at": "garbage", "owner_attempt_id": "x"}),
    "mock.q.short": _short_build,
    "mock.q.provenance": _provenance_build,
    "mock.q.item_status": _status_build,
    "mock.q.pbq_link": _pbq_link_build,
    "mock.q.unscored": _mock_with(_unscore),
    "mock.q.summary_mismatch": _mock_with(_mismatch),
    "mock.q.contradictory_answered": _mock_with(_contradict),
    "mock.q.duration": _mock_with(_overtime),
    "mock.q.answer_time": _mock_with(_late),
    "mock.q.fresh": _fresh_build,
    "mock.q.stale": _stale_build,
    "mock.q.guess_majority": _mock_with(_guess),
}
# rule id -> (file, field): the field the rule inspects, which an honest production-written row of that file must
# carry, so the honest acceptance (MockWriterTests.test_honest_writers_produce_no_s3_rejection and the corpus web /
# cli histories: zero S3 rejections, qualifying sittings) is not vacuous. None = the row as a whole.
ACCEPTANCE_FIELDS = {
    "mock.not_object": ("mock", None), "mock.items_not_list": ("mock", "items"), "mock.item_no_id": ("item", "id"),
    "mock.record_type": ("mock", "record_type"), "mock.summary": ("mock", "overall"),
    "mock.submitted_at": ("mock", "submitted_at"), "mock.future": ("mock", "submitted_at"),
    "mock.item_id": ("item", "id"), "mock.item_kind": ("item", "kind"),
    "ledger.not_exposure": ("ledger", "record_type"), "ledger.no_item": ("ledger", "item_id"),
    "ledger.no_time": ("ledger", "timestamp"), "session.not_object": ("session", None),
    "session.no_item": ("session", "item_id"), "session.no_time": ("session", "shown_at"),
    "mock.q.short": ("mock", "items"), "mock.q.provenance": ("item", "id"),
    "mock.q.item_status": ("item", "content_fingerprint"), "mock.q.pbq_link": ("item", "points"),
    "mock.q.unscored": ("item", "max"), "mock.q.summary_mismatch": ("mock", "overall"),
    "mock.q.contradictory_answered": ("item", "answered"), "mock.q.duration": ("mock", "minutes_used"),
    "mock.q.answer_time": ("mock", "started_at"), "mock.q.fresh": ("item", "id"),
    "mock.q.stale": ("mock", "submitted_at"), "mock.q.guess_majority": ("item", "confidence"),
}


class S3RuleRegistryTests(unittest.TestCase):
    def test_every_s3_rule_has_a_firing_and_an_acceptance_case(self):
        rules = set(I.S3_RECORD_RULES) | set(I.QUALIFY_RULES)
        self.assertEqual(sorted(rules - set(FIRING_CASES)), [])
        self.assertEqual(sorted(rules - set(ACCEPTANCE_FIELDS)), [])
        self.assertEqual(sorted(set(FIRING_CASES) - rules), [])
        self.assertTrue(set(I.RULES).isdisjoint(I.S3_RECORD_RULES))  # S2's 24 rules unchanged
        self.assertEqual(len(I.RULES), 24)
        for rule, (reason, effect) in I.S3_RECORD_RULES.items():
            self.assertIn(effect, ("reject", "withhold", "taint"), rule)
            if effect != "taint":
                self.assertIn(reason, set(evidence.STATUS_BLOCKERS) | evidence.REJECTION_BLOCKERS, rule)

    def test_every_s3_rule_fires_on_its_case_with_its_own_id(self):
        for rule, build in FIRING_CASES.items():
            with self.subTest(rule=rule):
                study, pbq, mock, ledger, sessions, now = build()
                led = shadow(study, pbq, mock, ledger, sessions, now=now)
                fired = {r.rule_id for r in led.rejections if r.record_type in (RecordType.MOCK, RecordType.LEDGER,
                                                                               RecordType.SESSION)}
                fired |= {rid for m in led.mock_sittings if m.qualification for rid in m.qualification.rule_ids}
                effect = I.S3_RECORD_RULES.get(rule, (None, "qualify"))[1]
                if effect == "taint":
                    self.assertTrue(led.tainted, rule)
                    self.assertFalse(fired & set(I.S3_RECORD_RULES), fired)
                    continue
                self.assertIn(rule, fired)
                if effect == "withhold":
                    self.assertIn(rule, led.withheld)
                else:
                    self.assertNotIn(rule, led.withheld)
                if rule in I.QUALIFY_RULES:
                    self.assertFalse(any(m.qualification.qualifying for m in led.mock_sittings))
                if rule.startswith("mock.") and rule not in ("mock.items_not_list", "mock.item_no_id"):
                    self.assertEqual(mock_differences(study, pbq, mock, ledger, now), [], rule)
                if rule.startswith("ledger."):
                    self.assertEqual(showing_differences(study, pbq, mock, ledger, sessions), [], rule)

    def test_every_s3_rule_passes_honest_production_rows(self):
        hs = honest_histories()
        mocks = [r for h in hs for r in h[3]]
        items = [it for r in mocks for it in r.get("items", ())]
        ledger = [r for h in hs for r in h[4]]
        sessions = [{"item_id": "Q0001", "kind": "mcq", "shown_at": "2026-11-12T09:00:00+00:00", "sitting": "s",
                     "owner_attempt_id": "a", "context": "custom_quiz_open"}]  # the writer's shape (also driven live)
        rows = {"mock": mocks, "item": items, "ledger": ledger, "session": sessions}
        for rule, (where, field) in ACCEPTANCE_FIELDS.items():
            with self.subTest(rule=rule):
                self.assertTrue(rows[where], rule)
                if field is not None:
                    self.assertTrue(all(isinstance(r, dict) and field in r for r in rows[where]), (rule, field))
        for name, study, pbq, mock, led_rows, now, questions in hs:
            with self.subTest(history=name):
                led = shadow(study, pbq, mock, led_rows, now=now, questions=questions)
                self.assertEqual([r.rule_id for r in led.rejections], [])
                self.assertEqual(led.withheld, ())
                self.assertEqual(led.tainted, frozenset())
                for m in led.mock_sittings:
                    # recorded before later PBQ revisions: the only reason allowed is the version rule (OQ-1);
                    # the live writer runs (MockWriterTests) assert qualifying against the current content
                    self.assertTrue(set(m.qualification.reasons) <= {"item_superseded_version"},
                                    (name, m.qualification.reasons))
        study, pbq, mock, led_rows, now = mock_base()
        (m,) = shadow(study, pbq, mock, led_rows, now=now).mock_sittings
        self.assertTrue(m.qualification.qualifying, m.qualification.reasons)

    def test_showing_context_table_matches_the_engine_table(self):
        plain = {c for c, k in evidence.LEDGER_CONTEXTS.items() if k == "showing"}
        self.assertEqual(set(I.SHOWING_CONTEXT_KINDS), plain)
        self.assertEqual(set(I.REVEAL_SHOWING_KINDS), set(evidence.REVEAL_KINDS))


# ================================================================================================ S2 backlog

class AnsweredAtTests(unittest.TestCase):
    def test_answered_at_is_validated_as_a_time_without_changing_the_decision(self):
        from tests.test_refactor_s2_ingest import MCQ_BASE, PBQ_BASE, differences
        base = MCQ_BASE[0]
        stamp = evidence.utc_time(base["timestamp"])
        cases = {"inside": ((stamp - timedelta(seconds=5)).isoformat(), None),
                 "after_record": ((stamp + timedelta(seconds=5)).isoformat(), "outside_window"),
                 "garbage": ("garbage", "unparseable"), "naive": ("2026-11-08T00:00:00", "unparseable")}
        for name, (value, note) in cases.items():
            with self.subTest(name):
                row = dict(copy.deepcopy(base), answered_at=value)
                led = shadow([row])
                (a,) = led.answers
                self.assertEqual(a.answered_at_note, note)
                self.assertEqual(a.answered_at is None, note is not None)
                self.assertEqual(differences([row], [], T, label=name), [])  # same decision as accept_rows
        pbq = dict(copy.deepcopy(PBQ_BASE[3]), answered_at="2000-01-01T00:00:00+00:00")  # before shown_at
        (p,) = [e for e in shadow((), [pbq]).pbq_responses]
        self.assertEqual(p.answered_at_note, "outside_window")
        self.assertIn("answered-at-note", REGISTERED_DIFFERENCES)


if __name__ == "__main__":
    unittest.main()


# ================================================================================================ Codex advisory-s3
# advisory-s3-20261113 (Codex, AI review): ADVS3-01..06, written failing-first against the reviewed snapshot.

def _make_wrong(x):
    """A consistent incorrect MCQ answer: a wrong chosen option, correct False, 0 points."""
    q = B[x["id"]]
    x["chosen"] = next(i for i in range(1, len(q.options) + 1) if i != q.correct_answer)
    x["correct"], x["points"] = False, 0
    return x


def _repct(rec):
    rec["overall"]["percent"] = round(100 * sum(x["points"] for x in rec["items"])
                                      / sum(x["max"] for x in rec["items"]), 1)
    return rec


class AdvS3ReviewTests(unittest.TestCase):
    def test_advs3_01_same_start_records_share_pbq_link_problems(self):
        """Production decides a mock PBQ's native link per (sitting started_at, PBQ id) over ALL mock records, so a
        second record with the same start and a contradicting PBQ score fails BOTH records."""
        study, pbq, mock, ledger, now = mock_base()
        dup = copy.deepcopy(mock[0])
        dup["seed"] = f"{dup.get('seed')}-dup"
        next(x for x in dup["items"] if x["kind"] == "pbq" and x["points"] > 0)["points"] = 0
        both = [mock[0], _repct(dup)]
        prod = [(r["qualifying"], r["rejected"]) for r in production_mocks(study, pbq, both, ledger, now)["results"]]
        self.assertEqual(prod, [(False, ["item_inconsistent_record"])] * 2, "production (pinned)")
        self.assertEqual(mock_differences(study, pbq, both, ledger, now, label="same-start"), [])

    def test_advs3_02_future_answers_do_not_own_past_showings(self):
        q, p = B["Q3283"], PBQS["PBQ-0003"]
        t = T - timedelta(days=1)
        study = [S.prod(q, t, "shared")]
        pbq = [S.prod_pbq(p, T + timedelta(days=1), "shared")]  # future-dated, same attempt id
        ledger = [dict(record_type="exposure", item_id=q.question_id, timestamp=(t - timedelta(minutes=5)).isoformat(),
                       context="adaptive_open", owner_attempt_id="shared")]
        exp = evidence.collect_exposures(study, pbq, (), ledger, (), now=T)
        prod = evidence.previous_exposure(exp, q.question_id, t, exclude=evidence.own_tags(study[0]))
        self.assertIsNone(prod, "production (pinned): the showing is the answer's own")
        led = shadow(study, pbq, (), ledger, now=T)
        ans = next(a for a in led.answers if a.item_id == q.question_id)
        self.assertIsNone(led.previous_showing(q.question_id, t, own=I.own_links(ans), now=T))

    def test_advs3_03_tied_submissions_have_one_input_order_free_order(self):
        """Equal submission instants: production and shadow order sittings the same way, and that order does not
        depend on the order of the rows in the file (I3)."""
        study, pbq, mock, ledger, now = mock_base()
        forms = []
        for n, pct in enumerate((100, 0, 50, 80)):
            r = copy.deepcopy(mock[0])
            r["seed"] = f"tie-{n}"
            mcqs = [x for x in r["items"] if x["kind"] == "mcq"]
            for x in mcqs[: int(len(mcqs) * (100 - pct) / 100)]:
                _make_wrong(x)
            forms.append(_repct(r))
        orders = []
        for perm in (forms, forms[::-1], forms[1:] + forms[:1]):
            self.assertEqual(mock_differences(study, pbq, perm, ledger, now, label="ties"), [])
            orders.append([r["percent"] for r in production_mocks(study, pbq, perm, ledger, now)["results"]])
        self.assertEqual(len({tuple(o) for o in orders}), 1, orders)
        # ADVS3G-02: the documented rule itself, computed independently: ascending canonical row hash
        expected = [r["overall"]["percent"] for r in sorted(forms, key=evidence.canonical_row_sha)]
        results = production_mocks(study, pbq, forms[::-1], ledger, now)["results"]
        self.assertTrue(all(r["qualifying"] for r in results), [r["rejected"] for r in results])
        self.assertEqual([r["percent"] for r in results], expected)
        sh = shadow(study, pbq, forms[::-1], ledger, now=now).mock_sittings
        self.assertEqual([m.qualification.percent for m in sh], expected)

    def test_advs3_04_oversized_or_overflowing_scores_are_unscored_not_a_crash(self):
        study, pbq, mock, ledger, now = mock_base()
        huge = copy.deepcopy(mock[0])
        next(x for x in huge["items"] if x["kind"] == "mcq").update(points=1, max=10 ** 400)
        huge["overall"]["percent"] = 0
        wide = copy.deepcopy(mock[0])
        for x in wide["items"]:
            if x["kind"] == "mcq":  # a PBQ's max must equal the mock's PBQ weight (another rule)
                x["max"], x["points"] = 1e308, (1e308 if x["points"] else 0)
        for label, rec in (("huge-int", huge), ("overflowing-sum", wide)):
            with self.subTest(label):
                prod = production_mocks(study, pbq, [rec], ledger, now)["results"]
                self.assertEqual([(r["qualifying"], r["rejected"][-1:]) for r in prod], [(False, ["unscored_items"])])
                led = shadow(study, pbq, [rec], ledger, now=now)
                self.assertEqual(led.accounted(I.MOCK_FILE), 1)
                self.assertEqual(mock_differences(study, pbq, [rec], ledger, now, label=label), [])

    def test_advs3_05_retired_superseded_and_unknown_items_are_pinned(self):
        """Independent expectations (not production-vs-shadow), so a change to the SHARED validator fails here."""
        study, pbq, mock, ledger, now = mock_base()
        q_ret = B["Q2285"]
        old_id, old_fp = "Q3283", REV["Q3283"][0]["previous_fingerprint"]

        def retired(it):
            it.update(id=q_ret.question_id, content_fingerprint=evidence.content_fingerprint(q_ret),
                      chosen=q_ret.correct_answer, correct=True, points=it["max"])
        cases = {"retired": (retired, ["item_retired"]),
                 "superseded": (lambda it: it.update(id=old_id, content_fingerprint=old_fp), ["item_superseded_version"]),
                 "unknown": (lambda it: it.update(id="Q9999"), ["provenance", "item_unknown_item"])}
        for name, (fn, reasons) in cases.items():
            with self.subTest(name):
                rec = copy.deepcopy(mock[0])
                fn(next(x for x in rec["items"] if x["kind"] == "mcq" and x["id"] != old_id))
                _repct(rec)
                prod = production_mocks(study, pbq, [rec], ledger, now)["results"]
                self.assertEqual([(r["qualifying"], r["rejected"]) for r in prod], [(False, reasons)])
                sh = shadow(study, pbq, [rec], ledger, now=now).mock_sittings
                self.assertEqual([(m.qualification.qualifying, list(m.qualification.reasons)) for m in sh],
                                 [(False, reasons)])
                self.assertEqual(sh[0].qualification.mcq_items, prod[0]["mcq_items"])

    def test_advs3_06_ledger_only_history_keeps_tag_only_exclusion(self):
        """No answer records: production excludes an owner tag by its tag alone (evidence._excluded_own)."""
        q = B["Q3283"]
        t = T - timedelta(days=1)
        ledger = [dict(record_type="exposure", item_id=q.question_id, timestamp=t.isoformat(),
                       context="adaptive_open", owner_attempt_id="orphan")]
        exp = evidence.collect_exposures((), (), (), ledger, (), now=T)
        prod = evidence.previous_exposure(exp, q.question_id, T, exclude={("open", "orphan")})
        self.assertIsNone(prod, "production (pinned)")
        led = shadow((), (), (), ledger, now=T)
        self.assertIsNone(led.previous_showing(q.question_id, T, own=frozenset({("open", "orphan")}), now=T))

    # advisory-s3fix-20261113 (Codex re-check): ADVS3F-01..03, independent of the production-vs-shadow oracle

    def test_advs3f_01_oversized_pbq_scores_are_rejected_not_a_crash(self):
        study, pbq, mock, ledger, now = mock_base()
        for field in ("points", "max"):
            with self.subTest(field):
                rec = copy.deepcopy(mock[0])
                next(x for x in rec["items"] if x["kind"] == "pbq" and x["points"] > 0)[field] = 10 ** 400
                prod = production_mocks(study, pbq, [rec], ledger, now)["results"]
                self.assertFalse(prod[0]["qualifying"])
                self.assertIn("unscored_items", prod[0]["rejected"])
                self.assertIn("item_inconsistent_record", prod[0]["rejected"])
                self.assertEqual(shadow(study, pbq, [rec], ledger, now=now).accounted(I.MOCK_FILE), 1)
                self.assertEqual(mock_differences(study, pbq, [rec], ledger, now, label=field), [])
        self.assertFalse(evidence._num(10 ** 400))
        self.assertTrue(evidence._num(10 ** 300))

    def test_advs3f_02_honest_totals_round_exactly_as_before(self):
        """Plain left-to-right sum (the writer's and the historical readiness arithmetic): 42 MCQ points + PBQ
        points 1.2, 0.0, 1.2 of 96 is 46.3%, not math.fsum's 46.2%."""
        values = [1] * 42 + [1.2, 0.0, 1.2]
        self.assertEqual(readiness._finite_total(values), sum(values))
        self.assertEqual(readiness._pct_of(readiness._finite_total(values), 96), 46.3)
        self.assertIsNone(readiness._finite_total([10 ** 400]))
        self.assertIsNone(readiness._finite_total([1e308, 1e308]))
        study, pbq, mock, ledger, now = mock_base()
        prod = production_mocks(study, pbq, mock, ledger, now)["results"]
        self.assertEqual(prod[0]["percent"], mock[0]["overall"]["percent"], "the writer's own percent")

    def test_advs3f_03_boolean_scores_are_unscored(self):
        study, pbq, mock, ledger, now = mock_base()
        for b in (True, False):  # ADVS3G-01: both boolean values, both predicates
            self.assertFalse(readiness._num(b, 0, 1), b)
            self.assertFalse(evidence._num(b), b)
        base = copy.deepcopy(mock[0])
        mcqs = [x for x in base["items"] if x["kind"] == "mcq"]
        wrong, right = _make_wrong(mcqs[0]), mcqs[1]  # an otherwise consistent incorrect answer, and a correct one
        _repct(base)
        mock = [base]
        for field, value, target in (("points", True, right), ("max", True, right), ("points", False, wrong),
                                     ("max", False, wrong)):
            with self.subTest(field=field, value=value):
                rec = copy.deepcopy(mock[0])
                next(x for x in rec["items"] if x["index"] == target["index"])[field] = value
                prod = production_mocks(study, pbq, [rec], ledger, now)["results"]
                self.assertEqual([(r["qualifying"], r["rejected"][-1:]) for r in prod], [(False, ["unscored_items"])])
                sh = shadow(study, pbq, [rec], ledger, now=now).mock_sittings
                self.assertEqual([(m.qualification.qualifying, m.qualification.reasons[-1:]) for m in sh],
                                 [(False, ("unscored_items",))])
