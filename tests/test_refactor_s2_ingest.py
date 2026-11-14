"""Evidence refactor stage S2 (SHADOW ONLY, 2026-11-12): tests of evidence_ingest.ingest beside evidence.accept_rows.

  DifferentialTests      the round-14 production corpus (tools/round14_corpus.tar.gz, written by the production writers
                         under the round-11 harness) plus seeded single-field mutants: the shadow ingest accepts and
                         rejects exactly the rows accept_rows does, with the same reasons. A difference fails unless it
                         is listed in REGISTERED_DIFFERENCES with a reason.
  TotalityPropertyTests  I1: type-space fuzz of every field (top level and nested) of MCQ and PBQ rows; no exception;
                         every row is exactly one rejection or one copy of an event; same decisions as accept_rows.
  OrderPropertyTests     I3: permutations of every file give identical ledgers.
  NeutralityPropertyTests I2 (decode / identity / time rules): the REFERENCE is computed by the test generator from
                         labelled mutations (each operator states from the spec whether the row is valid and which rule
                         refuses it), never by the production accept decision.
  RoundTripTests         I5-style: rows written by the production writers (round-11 harness Workflow) decode with zero
                         rejections.
  RuleRegistryTests      every rule id ingest can produce has a rejection case and an honest-acceptance case.
Synthetic data only. Learner data (data/user) is never read or written. Seeds are recorded in the class attributes."""
import copy
import dataclasses
import json
import math
import random
import tarfile
import tempfile
import unittest
from collections import Counter
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, evidence_ingest as I, history
from security_plus_engine.evidence_schema import (
    INTERIM_POLICY, Answer, LegacyPBQResult, PBQResponse, Placement, Policy, RecordType, canonical_sha256)
from tests import round14_support as S
from tests.round11_harness import Clock, Workflow

REPO = Path(__file__).resolve().parents[1]
CORPUS = REPO / "tools" / "round14_corpus.tar.gz"
REV = evidence.load_content_revisions()
B, PBQS, T = S.B, S.PBQS, S.T

# Differences between the shadow ingest and evidence.accept_rows that are INTENDED, each with its reason. A
# difference not matched here fails DifferentialTests. Empty: the difference the design expected (CYC14-04, an
# item-less row skipping identity grouping) was already closed in accept_rows itself (evidence.py:443-448, the S4
# slice), so the two now agree on every corpus and mutant row.
REGISTERED_DIFFERENCES = {}


def sha(row):
    return canonical_sha256(evidence._canon(row))


def shadow(study=(), pbq=(), now=T, questions=None, pbqs=None):
    return I.ingest(study, pbq, questions=B if questions is None else questions, pbqs=PBQS if pbqs is None else pbqs,
                    revisions=REV, now=now)


def production(study=(), pbq=(), now=T, questions=None, pbqs=None):
    return evidence.accept_rows(study, pbq, questions=B if questions is None else questions,
                                pbqs=PBQS if pbqs is None else pbqs, revisions=REV, now=now)


def decisions_old(acc):
    rej = Counter((b["kind"], sha(b["record"]), b["reason"]) for b in acc.rejected)
    ok = Counter(("mcq", sha(r)) for r in acc.study) + Counter(("pbq", sha(r)) for r in acc.pbq)
    return ok, rej


def decisions_new(led):
    rej = Counter((r.record_type.value, r.source.sha256, r.reason) for r in led.rejections)
    ok = Counter(("mcq", e.source.sha256) for e in led.answers) + \
        Counter(("pbq", e.source.sha256) for e in led.pbq_responses)
    return ok, rej


def differences(study, pbq, now, questions=None, label=""):
    """[(label, side, entry)] where the shadow and accept_rows decide a row differently, plus structural problems."""
    out = []
    try:
        acc = production(study, pbq, now, questions)
    except Exception as exc:  # noqa: BLE001 - recorded: accept_rows must not raise on a row either
        return [(label, "accept_rows_raised", f"{type(exc).__name__}: {exc}")]
    led = shadow(study, pbq, now, questions)
    (ok_o, rej_o), (ok_n, rej_n) = decisions_old(acc), decisions_new(led)
    for side, a, b in (("accepted", ok_o, ok_n), ("rejected", rej_o, rej_n)):
        for k in set(a) | set(b):
            if a[k] != b[k]:
                out.append((label, side, (k, a[k], b[k])))
    if led.row_count() != len(study) + len(pbq):
        out.append((label, "row_count", (led.row_count(), len(study) + len(pbq))))
    for r in led.rejections:
        if r.rule_id not in I.RULES:
            out.append((label, "unregistered_rule", r.rule_id))
        elif I.RULES[r.rule_id] is not None and I.RULES[r.rule_id] != r.reason:
            out.append((label, "rule_reason_mismatch", (r.rule_id, r.reason)))
    return [d for d in out if not any(m["matches"](d) for m in REGISTERED_DIFFERENCES.values())]


# ------------------------------------------------------------------------------------------------ honest base rows
# Every base row is written by a PRODUCTION writer function (history.create_attempt_record via S.prod,
# pbq.create_pbq_attempt via S.prod_pbq), with distinct items, ids and times, so the base has no identity collision.

def mcq_base():
    rows = []
    for k, (qid, right, conf) in enumerate((("Q3283", True, "sure"), ("Q6506", False, "unsure"),
                                           ("Q3830", True, "guess"), ("Q0090", True, "sure"),
                                           ("Q6502", False, "sure"))):
        q = B[qid]
        rows.append(S.prod(q, T - timedelta(days=4, hours=k), f"M{k}",
                           answer=q.correct_answer if right else q.correct_answer % len(q.options) + 1,
                           confidence=conf, session_id=f"S{k}"))
    return rows


def pbq_base():
    p2, p9, p11 = PBQS["PBQ-0002"], PBQS["PBQ-0009"], PBQS["PBQ-0011"]
    full = S.prod_pbq(p2, T - timedelta(days=3), "P0")
    partial = S.prod_pbq(p9, T - timedelta(days=3, hours=1), "P1", responses=S.solution_responses(p9, partial=True),
                         confidence="unsure")
    legacy = S.prod_pbq(p11, T - timedelta(days=3, hours=2), "P2")
    legacy.pop("responses")  # written before round 11 (no responses) and before MODES7-02 (no fingerprint)
    legacy.pop("content_fingerprint")
    legacy.pop("attempt_id")  # and before attempt ids: identified by item + time (row_key)
    start = T - timedelta(days=2, minutes=40)
    mock = S.prod_pbq(p2, T - timedelta(days=2), f"mock-{start.isoformat()}-PBQ-0002", mode="mock_exam",
                      shown_at=start.isoformat())
    return [full, partial, legacy, mock]


MCQ_BASE, PBQ_BASE = mcq_base(), pbq_base()
FIELD = {"mcq": "question_id", "pbq": "pbq_id"}


# ================================================================================================ differential

class DeepNestingTests(unittest.TestCase):
    """Advisory ADV4-02 (2026-11-12): JSON nested beyond Python's recursion limit in an unused field of a duplicated
    honest PBQ row. Production accepts the row once; the shadow must agree and account for both input rows."""

    def test_deeply_nested_duplicate_rows_agree_and_are_accounted(self):
        def make():  # built twice (deepcopy itself would exceed the recursion limit)
            row = copy.deepcopy(PBQ_BASE[0])
            nested = "leaf"
            for _ in range(400):  # Codex's depth: enough to exhaust the old recursive freeze
                nested = {"nested": nested}
            row.setdefault("responses", {})["unused"] = nested
            return row
        diffs = differences([], [make(), make()], T, label="deep")
        self.assertEqual(diffs, [])
        led = shadow(pbq=[make(), make()])
        accounted = sum(e.copies for e in led.pbq_responses) + len(led.rejections)
        self.assertEqual(accounted, 2)


class DifferentialTests(unittest.TestCase):
    SEED, MUTANTS_PER_HISTORY = 20261112, 8

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.histories = []
        if not CORPUS.exists():
            return
        with tarfile.open(CORPUS) as tar:
            members = [m for m in tar.getmembers() if m.isfile() and m.name.startswith("corpus/")
                       and ".." not in m.name.split("/") and m.name.endswith(".json")]
            for m in members:
                data = tar.extractfile(m).read()
                target = Path(cls.tmp.name) / m.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        for d in sorted((Path(cls.tmp.name) / "corpus").iterdir()):
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            if "error" in meta:
                continue
            rows = {f: json.loads((d / f).read_text(encoding="utf-8")) if (d / f).exists() else []
                    for f in ("study_history.json", "pbq_history.json")}
            questions = None
            if meta.get("bank_edit"):
                questions = {qid: q for qid, q in B.items()}
                for qid, suffix in meta["bank_edit"].items():
                    questions[qid] = dataclasses.replace(B[qid], prompt=B[qid].prompt + suffix)
            cls.histories.append((d.name, rows["study_history.json"], rows["pbq_history.json"],
                                  evidence.utc_time(meta["now"]), questions))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_corpus_exists_and_is_large(self):
        self.assertTrue(CORPUS.exists(), "tools/round14_corpus.tar.gz is the differential corpus")
        self.assertGreaterEqual(len(self.histories), 170)

    def test_corpus_decisions_identical(self):
        diffs, rows = [], 0
        for name, study, pbq, now, questions in self.histories:
            rows += len(study) + len(pbq)
            diffs += differences(study, pbq, now, questions, name)
        self.assertGreater(rows, 500)
        self.assertEqual(diffs, [])

    def test_corpus_mutants_decisions_identical(self):
        rng = random.Random(self.SEED)
        diffs, cases = [], 0
        honest = [h for h in self.histories if not h[0].startswith("fuzz_")]
        for name, study, pbq, now, questions in honest:
            for n in range(self.MUTANTS_PER_HISTORY):
                s, p = list(study), list(pbq)
                target = s if (rng.random() < 0.5 and s) or not p else p
                if not target:
                    continue
                i = rng.randrange(len(target))
                target.append(fuzz_row(rng, target[i]))
                if rng.random() < 0.3:
                    target.append(fuzz_row(rng, target[rng.randrange(len(target))]))
                cases += 1
                diffs += differences(s, p, now, questions, f"{name}#mut{n}")
        self.assertGreaterEqual(cases, 400)
        self.assertEqual(diffs, [])

    def test_honest_production_histories_have_no_rejections(self):
        """I5/I6 on the production-written corpus groups (every web / CLI mode, mocks, provenance-stripped ledgers)."""
        bad = {}
        for name, study, pbq, now, questions in self.histories:
            if name.startswith(("web_", "cli_")):
                led = shadow(study, pbq, now, questions)
                if led.rejections:
                    bad[name] = sorted(led.rule_counts().items())
                self.assertEqual(led.row_count(), len(study) + len(pbq), name)
        self.assertEqual(bad, {})


# ================================================================================================ fuzz values

TYPE_VALUES = [None, True, False, 0, 1, -1, 2, 2.5, -0.0, float("nan"), float("inf"), 10 ** 20, "", "x", "sure",
               "guess", "2026-11-10T00:00:00", "2026-11-10T00:00:00+00:00", "2026-11-10T00:00:00Z",
               "2099-01-01T00:00:00+00:00", "garbage", "Q6502", "PBQ-0002", "mock_exam", [], ["x"], [1, 2], [[]],
               {}, {"a": 1}, {"a": [{"b": None}]}, {"__task__": True}]
EXTRA_FIELDS = ("shown_at", "answered_at", "sitting", "owner_attempt_id", "mode", "attempt_id", "record_type",
                "concept_revision", "provisional", "session_id", "interface", "source", "responses", "correct",
                "answer", "confidence", "content_fingerprint", evidence.hist.MALFORMED_MARK)


def _paths(v, prefix=(), depth=3):
    out = []
    if depth == 0:
        return out
    if isinstance(v, dict):
        for k, x in v.items():
            out.append(prefix + (k,))
            out += _paths(x, prefix + (k,), depth - 1)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            out.append(prefix + (i,))
            out += _paths(x, prefix + (i,), depth - 1)
    return out


def fuzz_row(rng, row):
    """A single-field mutation of `row` (any field, top level or nested to depth 3, or a missing typed field): set to
    a value from TYPE_VALUES, or delete; 4 % of the time the whole row becomes a non-object."""
    if rng.random() < 0.04 or not isinstance(row, dict):
        return copy.deepcopy(rng.choice(TYPE_VALUES))
    row = copy.deepcopy(row)
    paths = _paths(row) + [(f,) for f in EXTRA_FIELDS]
    path = rng.choice(paths)
    parent = row
    for p in path[:-1]:
        parent = parent[p]
    last = path[-1]
    if rng.random() < 0.15 and isinstance(parent, dict):
        parent.pop(last, None)
    else:
        try:
            parent[last] = copy.deepcopy(rng.choice(TYPE_VALUES))
        except (IndexError, TypeError):
            pass
    return row


def fuzz_history(rng):
    study = [copy.deepcopy(r) for r in MCQ_BASE]
    pbq = [copy.deepcopy(r) for r in PBQ_BASE]
    for _ in range(rng.randint(1, 3)):
        target = study if rng.random() < 0.5 else pbq
        target.append(fuzz_row(rng, rng.choice(target)))
    return study, pbq


# ================================================================================================ I1 totality

class TotalityPropertyTests(unittest.TestCase):
    SEED, CASES = 20261112, 1200

    def test_type_space_fuzz_never_raises_and_accounts_for_every_row(self):
        rng = random.Random(self.SEED)
        diffs, crashes, rules = [], [], Counter()
        for n in range(self.CASES):
            study, pbq = fuzz_history(rng)
            try:
                led = shadow(study, pbq)
            except Exception as exc:  # noqa: BLE001 - I1: a malformed row never raises
                crashes.append((n, f"{type(exc).__name__}: {exc}"))
                continue
            rules.update(led.rule_counts())
            self.assertEqual(led.row_count(), len(study) + len(pbq), n)
            diffs += differences(study, pbq, T, label=f"case{n}")
        self.assertEqual(crashes, [])
        self.assertEqual(diffs, [])
        self.assertTrue(set(rules) <= set(I.RULES), set(rules) - set(I.RULES))
        self.assertGreaterEqual(len(rules), 12, rules)  # the fuzz reaches many distinct rules (not a vacuous pass)

    def test_non_object_rows_of_every_type(self):
        rows = [copy.deepcopy(v) for v in TYPE_VALUES if not isinstance(v, dict)]
        led = shadow(rows, rows)
        self.assertEqual(led.row_count(), 2 * len(rows))
        self.assertEqual({r.rule_id for r in led.rejections}, {"decode.not_object"})
        self.assertEqual(differences(rows, rows, T, label="non_objects"), [])

    def test_file_level_non_list_raises_history_format_error(self):
        for bad in ({"a": 1}, "x", 5):
            with self.subTest(bad=bad):
                with self.assertRaises(history.HistoryFormatError):
                    I.ingest(bad, (), questions=B, pbqs=PBQS, revisions=REV, now=T)
        self.assertEqual(I.ingest(None, None, questions=B, pbqs=PBQS, revisions=REV, now=T).row_count(), 0)


# ================================================================================================ I3 order

class OrderPropertyTests(unittest.TestCase):
    SEED, CASES = 20261113, 1000

    def test_permutations_give_identical_ledgers(self):
        rng = random.Random(self.SEED)
        pool = []
        for _ in range(40):
            study, pbq = fuzz_history(rng)
            # identity interplay: an exact copy and a same-id variant of a random base row
            study.append(copy.deepcopy(rng.choice(MCQ_BASE)))
            pbq.append(dict(copy.deepcopy(rng.choice(PBQ_BASE)), interface="other-device"))
            pool.append((study, pbq, shadow(study, pbq)))
        bad = []
        for n in range(self.CASES):
            study, pbq, ref = pool[n % len(pool)]
            s, p = list(study), list(pbq)
            rng.shuffle(s)
            rng.shuffle(p)
            got = shadow(s, p)
            if (got.answers, got.pbq_responses, got.rejections) != (ref.answers, ref.pbq_responses, ref.rejections):
                bad.append(n)
        self.assertEqual(bad, [])


# ================================================================================================ I2 neutrality

class _Gen:
    """Labelled mutation generator. Each operator states FROM THE SPEC (evidence-spec 2.0, design §2.3 D/I/T rules)
    whether its row is valid on its own and which rule refuses it; identity groups are resolved here from the
    generator's own bookkeeping (which base row a copy is attached to), never by calling production accept."""

    STANDALONE_INVALID = {  # op -> rule id template ({k} = mcq / pbq)
        "no_item": "decode.item_id", "list_item": "decode.item_id", "empty_item": "decode.item_id",
        "not_object": "decode.not_object", "naive_time": "time.no_timestamp", "no_time": "time.no_timestamp",
        "garbage_time": "time.no_timestamp", "shown_after": "time.invalid_shown_time",
        "shown_garbage": "time.invalid_shown_time", "bad_confidence": "{k}_schema.confidence",
        "empty_attempt_id": "{k}_schema.attempt_id", "fp_type": "{k}_schema.fingerprint_type",
        "field_type": "{k}_schema.field_types"}
    STANDALONE_VALID = ("fresh", "unknown_item")
    GROUP_OPS = ("exact_dup", "id_conflict", "instant_conflict", "itemless_sibling", "naive_sibling")

    def __init__(self, rng):
        self.rng, self.tick = rng, 0

    def fresh_time(self):
        self.tick += 1
        return (T - timedelta(days=30) + timedelta(minutes=7 * self.tick))

    def standalone(self, kind, base, op):
        r = copy.deepcopy(base)
        t = self.fresh_time()
        r["timestamp"] = t.isoformat()
        r["attempt_id"] = f"G{self.tick}"
        if "shown_at" in r:
            r["shown_at"] = (t - timedelta(minutes=10)).isoformat()
        f = FIELD[kind]
        if op == "no_item":
            r.pop(f)
        elif op == "list_item":
            r[f] = [r[f]]
        elif op == "empty_item":
            r[f] = ""
        elif op == "not_object":
            return copy.deepcopy(self.rng.choice([[], ["a"], "x", 5, None, 2.5]))
        elif op == "naive_time":
            r["timestamp"] = t.replace(tzinfo=None).isoformat()
        elif op == "no_time":
            r.pop("timestamp")
        elif op == "garbage_time":
            r["timestamp"] = "garbage"
        elif op == "shown_after":
            r["shown_at"] = (t + timedelta(minutes=1)).isoformat()
        elif op == "shown_garbage":
            r["shown_at"] = "garbage"
        elif op == "bad_confidence":
            r["confidence"] = "maybe"
        elif op == "empty_attempt_id":
            r["attempt_id"] = ""
        elif op == "fp_type":
            r["content_fingerprint"] = 5
        elif op == "field_type":
            r["session_id" if kind == "mcq" else "sitting"] = 7
        elif op == "unknown_item":
            r[f] = "Q-NOT-IN-BANK" if kind == "mcq" else "PBQ-NOT-IN-CATALOG"
        return r

    def attached(self, kind, base, op):
        """(row, valid_alone, own rule) for a row attached to `base`'s identity group."""
        r = copy.deepcopy(base)
        if op == "exact_dup":
            return r, True, None
        if op == "id_conflict":  # same attempt id, another payload (a second device)
            r["interface"] = "other-device"
            return r, True, None
        if op == "instant_conflict":  # same item and instant, another attempt id and payload
            r["attempt_id"] = f"G-instant-{self.fresh_time().minute}-{self.tick}"
            r["interface"] = "other-device"
            return r, True, None
        if op == "itemless_sibling":  # CYC14-04
            r.pop(FIELD[kind])
            return r, False, "decode.item_id"
        if op == "naive_sibling":
            r["timestamp"] = evidence.utc_time(r["timestamp"]).replace(tzinfo=None).isoformat()
            return r, False, "time.no_timestamp"
        raise ValueError(op)

    def case(self):
        """(study, pbq, expected rejections Counter[(kind, sha, rule)], valid study, valid pbq)."""
        rows = {"mcq": [copy.deepcopy(r) for r in MCQ_BASE], "pbq": [copy.deepcopy(r) for r in PBQ_BASE]}
        groups = {k: {i: [(r, True, None)] for i, r in enumerate(rows[k])} for k in rows}
        loose = {"mcq": [], "pbq": []}  # (row, valid, rule)
        for _ in range(self.rng.randint(1, 5)):
            kind = self.rng.choice(("mcq", "pbq"))
            i = self.rng.randrange(len(rows[kind]))
            base = rows[kind][i]
            kindop = self.rng.random()
            if kindop < 0.45:
                op = self.rng.choice(sorted(self.STANDALONE_INVALID))
                loose[kind].append((self.standalone(kind, base, op), False,
                                    self.STANDALONE_INVALID[op].format(k=kind)))
            elif kindop < 0.6:
                op = self.rng.choice(self.STANDALONE_VALID)
                loose[kind].append((self.standalone(kind, base, op), True, None))
            else:
                if kind == "pbq" and "attempt_id" not in base:
                    op = self.rng.choice(("exact_dup", "instant_conflict", "itemless_sibling"))
                    if op == "itemless_sibling":  # an item-less legacy row has no identity key at all
                        r = copy.deepcopy(base)
                        r.pop("pbq_id")
                        loose[kind].append((r, False, "decode.item_id"))
                        continue
                else:
                    op = self.rng.choice(self.GROUP_OPS)
                groups[kind][i].append(self.attached(kind, base, op))
        expected, valid = Counter(), {"mcq": [], "pbq": []}
        study, pbq = [], []
        for kind, out in (("mcq", study), ("pbq", pbq)):
            for members in groups[kind].values():
                payloads = {json.dumps(r, sort_keys=True, default=str) for r, _, _ in members}
                for r, ok, rule in members:
                    out.append(r)
                    if ok and len(payloads) > 1:
                        ok, rule = False, "identity.conflict"
                    if ok:
                        valid[kind].append(r)
                    else:
                        expected[(kind, sha(r), rule)] += 1
            for r, ok, rule in loose[kind]:
                out.append(r)
                if ok:
                    valid[kind].append(r)
                else:
                    expected[(kind, sha(r), rule)] += 1
        return study, pbq, expected, valid["mcq"], valid["pbq"]


class NeutralityPropertyTests(unittest.TestCase):
    SEED, CASES = 20261114, 1000

    def test_base_rows_are_honest(self):
        led = shadow(MCQ_BASE, PBQ_BASE)
        self.assertEqual(led.rejections, ())
        self.assertEqual(len(led.answers), len(MCQ_BASE))
        self.assertEqual([type(p).__name__ for p in led.pbq_responses].count("LegacyPBQResult"), 1)

    def test_rejected_rows_are_neutral_against_generator_labels(self):
        rng = random.Random(self.SEED)
        gen = _Gen(rng)
        bad, seen_rules = [], Counter()
        for n in range(self.CASES):
            study, pbq, expected, vs, vp = gen.case()
            led = shadow(study, pbq)
            got = Counter((r.record_type.value, r.source.sha256, r.rule_id) for r in led.rejections)
            ref = shadow(vs, vp)
            seen_rules.update(rule for _, _, rule in expected.elements())
            if got != expected:
                bad.append((n, "rejections", sorted((got - expected).items(), key=str),
                            sorted((expected - got).items(), key=str)))
            if ref.rejections:
                bad.append((n, "reference_not_clean", [r.rule_id for r in ref.rejections]))
            if (led.answers, led.pbq_responses) != (ref.answers, ref.pbq_responses):
                bad.append((n, "events_differ_from_reference"))
        self.assertEqual(bad[:5], [])
        for rule in ("decode.item_id", "decode.not_object", "time.no_timestamp", "time.invalid_shown_time",
                     "identity.conflict", "mcq_schema.confidence", "pbq_schema.attempt_id"):
            self.assertGreater(seen_rules[rule], 10, rule)  # every labelled operator family is exercised


# ================================================================================================ I5 round trip

class RoundTripTests(Workflow):
    """Rows written by the production writers (the round-11 harness drives the page writers under a controlled clock)
    decode with zero rejections, and the shadow agrees with accept_rows."""
    pbq_writer_takes_responses = True
    page_passes_judged_time = True

    def test_production_writers_decode_with_zero_rejections(self):
        from security_plus_engine import test_sessions as ts, reveal_gate as gate
        a, b, c = B["Q0082"], B["Q4017"], B["Q3283"]
        self.adaptive(a, a.correct_answer, "sure")
        Clock.advance(minutes=3)
        self.adaptive(c, c.correct_answer % len(c.options) + 1, "guess")
        Clock.advance(minutes=3)
        self.quiz(b, b.correct_answer, "unsure")
        Clock.advance(days=8)
        self.quiz(a, a.correct_answer, "sure", where="spaced_review")
        self.pbq(PBQS["PBQ-0002"], S.solution_responses(PBQS["PBQ-0002"], partial=True), "unsure")
        Clock.advance(minutes=5)
        self.pbq(PBQS["PBQ-0002"], S.solution_responses(PBQS["PBQ-0002"]), "sure")
        plan = ts.build_session({"objectives": ["2.1"]}, 6, mode="custom_quiz", seed=3, feedback="immediate",
                                include_pbqs=True)
        state = ts.start_session(plan, accept_shortfall=True)
        for i, it in enumerate(state["items"]):
            Clock.advance(seconds=40)
            if it["kind"] == "mcq":
                q = B[it["id"]]
                state = ts.answer_mcq(state, i, q.correct_answer if i % 2 else q.correct_answer % 4 + 1, "sure")[0]
            else:
                state = ts.answer_pbq(state, i, S.solution_responses(PBQS[it["id"]]), "sure")[0]
            gate.session_item_feedback("custom_quiz", state["session_id"], i)
        Clock.advance(minutes=1)
        study, pbq = self.hist(), __import__("security_plus_engine.web_service", fromlist=["x"]).read_pbq_history()
        self.assertGreaterEqual(len(study), 6)
        self.assertGreaterEqual(len(pbq), 2)
        led = shadow(study, pbq, Clock.current)
        self.assertEqual(led.rejections, ())
        self.assertEqual(len(led.answers), len(study))
        self.assertEqual(len(led.pbq_responses), len(pbq))
        self.assertTrue(all(isinstance(p, PBQResponse) for p in led.pbq_responses))
        self.assertTrue(all(e.version.placement == Placement.RECORDED for e in led.answers + led.pbq_responses))
        self.assertEqual(differences(study, pbq, Clock.current, label="round_trip"), [])
        # the stored outcome is the derived one for every production answer (single derivation)
        self.assertTrue(all(a.stored_correct == a.derived_correct for a in led.answers))


# ================================================================================================ rule registry

def _one(kind, row):
    return ([row], []) if kind == "mcq" else ([], [row])


def _mcq(**kw):
    r = copy.deepcopy(MCQ_BASE[0])
    r.update(kw)
    return r


def _pbq(i=0, **kw):
    r = copy.deepcopy(PBQ_BASE[i])
    r.update(kw)
    return r


def _drop(r, *keys):
    for k in keys:
        r.pop(k, None)
    return r


def _flip_sure(r):
    r = copy.deepcopy(r)
    r["mastery_evidence"]["sure_correct"] = not r["mastery_evidence"]["sure_correct"]
    return r


def _bad_responses():
    r = _pbq(0)
    r["responses"] = S.solution_responses(PBQS["PBQ-0002"], partial=True)  # stored scores stay full marks
    return r


def _raising_rule(item, a, ctx):
    raise RuntimeError("a rule that cannot read this row")


# rule id -> (rows builder -> (study, pbq), the index of the row that must carry the rule within its file)
REJECTION_CASES = {
    "decode.not_object": lambda: _one("mcq", ["not", "an", "object"]),
    "decode.item_id": lambda: _one("mcq", _drop(_mcq(attempt_id="X1"), "question_id")),
    "decode.unreadable": lambda: _one("mcq", _mcq()),  # with a schema row that raises (patched in the test)
    "mcq_schema.cleaned": lambda: _one("mcq", _mcq(concept_id=["list"])),
    "mcq_schema.field_types": lambda: _one("mcq", _mcq(session_id=5)),
    "mcq_schema.confidence": lambda: _one("mcq", _mcq(confidence="maybe")),
    "mcq_schema.attempt_id": lambda: _one("mcq", _mcq(attempt_id=7)),
    "mcq_schema.fingerprint_type": lambda: _one("mcq", _mcq(content_fingerprint=7)),
    "mcq_schema.version": lambda: _one("mcq", _mcq(content_fingerprint="sha256:00000000deadbeef")),
    "mcq_schema.concept": lambda: _one("mcq", _mcq(concept_id="9.9-C99")),
    "mcq_schema.answer": lambda: _one("mcq", _mcq(answer=99)),
    "mcq_schema.outcome": lambda: _one("mcq", _mcq(correct=not MCQ_BASE[0]["correct"])),
    "mcq_schema.derived_sure_correct": lambda: _one("mcq", _flip_sure(MCQ_BASE[0])),
    "pbq_schema.cleaned": lambda: _one("pbq", _pbq(mode=["practice"])),
    "pbq_schema.field_types": lambda: _one("pbq", _pbq(score="full")),
    "pbq_schema.confidence": lambda: _one("pbq", _pbq(confidence="maybe")),
    "pbq_schema.attempt_id": lambda: _one("pbq", _pbq(attempt_id=7)),
    "pbq_schema.fingerprint_type": lambda: _one("pbq", _pbq(content_fingerprint=7)),
    "pbq_schema.version": lambda: _one("pbq", _pbq(content_fingerprint="sha256:00000000deadbeef")),
    "pbq_schema.scores": lambda: _one("pbq", _pbq(fraction=2.0)),
    "pbq_schema.regrade": lambda: _one("pbq", _bad_responses()),
    "time.no_timestamp": lambda: _one("mcq", _mcq(timestamp="2026-11-10T09:00:00")),
    "time.invalid_shown_time": lambda: _one("pbq", _pbq(3, shown_at=(T - timedelta(days=1)).isoformat())),
    "identity.conflict": lambda: ([MCQ_BASE[0], _mcq(interface="other-device")], []),
}

# rule id -> (honest production rows (study, pbq), the field the rule inspects, which must be PRESENT in an honest
# row so the acceptance is not vacuous; None = the rule inspects the row as a whole)
ACCEPTANCE_CASES = {
    "decode.not_object": ((MCQ_BASE, PBQ_BASE), None),
    "decode.item_id": ((MCQ_BASE, PBQ_BASE), "question_id"),
    "decode.unreadable": ((MCQ_BASE, PBQ_BASE), None),
    "mcq_schema.cleaned": ((MCQ_BASE, ()), "concept_id"),
    "mcq_schema.field_types": ((MCQ_BASE, ()), "session_id"),
    "mcq_schema.confidence": ((MCQ_BASE, ()), "confidence"),
    "mcq_schema.attempt_id": ((MCQ_BASE, ()), "attempt_id"),
    "mcq_schema.fingerprint_type": ((MCQ_BASE, ()), "content_fingerprint"),
    "mcq_schema.version": ((MCQ_BASE, ()), "content_fingerprint"),
    "mcq_schema.concept": ((MCQ_BASE, ()), "concept_id"),
    "mcq_schema.answer": ((MCQ_BASE, ()), "answer"),
    "mcq_schema.outcome": ((MCQ_BASE, ()), "correct"),
    "mcq_schema.derived_sure_correct": ((MCQ_BASE, ()), "mastery_evidence"),
    "pbq_schema.cleaned": (((), PBQ_BASE), "mode"),
    "pbq_schema.field_types": (((), PBQ_BASE), "score"),
    "pbq_schema.confidence": (((), PBQ_BASE), "confidence"),
    "pbq_schema.attempt_id": (((), PBQ_BASE), "attempt_id"),
    "pbq_schema.fingerprint_type": (((), PBQ_BASE), "content_fingerprint"),
    "pbq_schema.version": (((), PBQ_BASE), "content_fingerprint"),
    "pbq_schema.scores": (((), PBQ_BASE), "task_scores"),
    "pbq_schema.regrade": (((), PBQ_BASE), "responses"),
    "time.no_timestamp": ((MCQ_BASE, PBQ_BASE), "timestamp"),
    "time.invalid_shown_time": (((), PBQ_BASE), "shown_at"),
    "identity.conflict": (([*MCQ_BASE, MCQ_BASE[0]], [*PBQ_BASE, PBQ_BASE[2]]), "attempt_id"),  # exact copies merge
}


class RuleRegistryTests(unittest.TestCase):
    def test_every_rule_has_a_rejection_and_an_acceptance_case(self):
        self.assertEqual(sorted(set(I.RULES) - set(REJECTION_CASES)), [])
        self.assertEqual(sorted(set(I.RULES) - set(ACCEPTANCE_CASES)), [])
        self.assertEqual(sorted(set(REJECTION_CASES) - set(I.RULES)), [])  # no stale case
        self.assertNotIn(I.UNATTRIBUTED, I.RULES)

    def test_every_rule_rejects_its_case_with_its_own_id(self):
        for rule, build in REJECTION_CASES.items():
            with self.subTest(rule=rule):
                study, pbq = build()
                if rule == "decode.unreadable":
                    with patch.object(evidence, "MCQ_SCHEMA", evidence.MCQ_SCHEMA + (("boom", _raising_rule),)):
                        led = shadow(study, pbq)
                        acc = production(study, pbq)
                else:
                    led, acc = shadow(study, pbq), production(study, pbq)
                self.assertTrue(led.rejections, rule)
                self.assertEqual({r.rule_id for r in led.rejections}, {rule})
                self.assertEqual(sorted(r.reason for r in led.rejections), sorted(b["reason"] for b in acc.rejected))
                if I.RULES[rule] is not None:
                    self.assertEqual({r.reason for r in led.rejections}, {I.RULES[rule]})

    def test_every_rule_passes_honest_production_rows(self):
        for rule, ((study, pbq), field) in ACCEPTANCE_CASES.items():
            with self.subTest(rule=rule):
                rows = [r for r in list(study) + list(pbq)]
                if field is not None:
                    self.assertTrue(any(isinstance(r, dict) and field in r for r in rows), f"{rule}: {field}")
                led = shadow(study, pbq)
                self.assertEqual(led.rejections, ())
                self.assertEqual(led.row_count(), len(rows))
                if rule == "identity.conflict":
                    self.assertEqual(sorted(e.copies for e in led.answers + led.pbq_responses if e.copies > 1),
                                     [2, 2])

    def test_rule_ids_cover_the_engine_schema_tables(self):
        self.assertTrue({f"mcq_schema.{n}" for n, _ in evidence.MCQ_SCHEMA} <= set(I.RULES))
        self.assertTrue({f"pbq_schema.{n}" for n, _ in evidence.PBQ_SCHEMA} <= set(I.RULES))
        reasons = {v for v in I.RULES.values() if v is not None}
        self.assertTrue(reasons <= set(evidence.REJECTION_BLOCKERS), reasons - set(evidence.REJECTION_BLOCKERS))


# ================================================================================================ ledger shape

class LedgerShapeTests(unittest.TestCase):
    def test_ledger_and_events_are_immutable(self):
        led = shadow(MCQ_BASE, PBQ_BASE)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            led.answers = ()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            led.answers[0].answer = 1
        self.assertIsInstance(led.answers, tuple)
        hash(led.answers[0])  # events are hashable (frozen, deep-frozen values)
        hash(led.pbq_responses[0])

    def test_typed_queries(self):
        led = shadow(MCQ_BASE + [{"bad": 1}], PBQ_BASE)
        self.assertEqual([a.key for a in led.answers_for("Q3283")], ["M0"])
        self.assertIsInstance(led.answer("M0"), Answer)
        self.assertEqual(len(led.legacy_pbq()), 1)
        self.assertIsInstance(led.legacy_pbq()[0], LegacyPBQResult)
        self.assertEqual(led.legacy_pbq()[0].role, INTERIM_POLICY.legacy_pbq_role)
        self.assertEqual(len(led.native_pbq()), 3)
        self.assertEqual(led.rule_counts(), {"decode.item_id": 1})
        self.assertEqual(len(led.rejected("mcq", "decode.item_id")), 1)
        self.assertEqual(led.rejected("pbq"), ())
        self.assertEqual(led.accepted_shas("mcq"), frozenset(sha(r) for r in MCQ_BASE))

    def test_policy_parameters_default_to_interim_and_refuse_undecided_values(self):
        self.assertEqual(INTERIM_POLICY.exemption_rule, evidence.EXEMPTION_RULE)
        for change in ({"exemption_rule": "key_honest"}, {"legacy_rule": "L-b"}, {"c2_accuracy_ratio": 0.7},
                       {"legacy_pbq_role": "exposure_only"}, {"c9_same_item_delayed": "E"},
                       {"option_b_domains": ("2.0",)}):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    I.ingest((), (), questions=B, pbqs=PBQS, revisions=REV, now=T,
                             policy=dataclasses.replace(INTERIM_POLICY, **change))

    def test_legacy_placement_labels(self):
        led = shadow(MCQ_BASE, PBQ_BASE)
        legacy = led.legacy_pbq()[0]
        self.assertEqual(legacy.version.placement, Placement.LEGACY_UNPLACED)  # interim rule L-a
        self.assertEqual(legacy.key, f"row:pbq:PBQ-0011:{evidence.utc_time(PBQ_BASE[2]['timestamp']).isoformat()}")
        self.assertTrue(all(a.version.placement == Placement.RECORDED for a in led.answers))

    def test_rejection_keeps_the_raw_row_and_a_reproducible_hash(self):
        row = _mcq(confidence="maybe")
        led = shadow([row])
        (r,) = led.rejections
        self.assertIs(r.raw, row)
        self.assertEqual(r.source.sha256, sha(row))
        self.assertEqual((r.item_id, r.record_type), ("Q3283", RecordType.MCQ))
        self.assertEqual(r.timestamp, evidence.utc_time(row["timestamp"]))

    def test_nan_and_inf_never_crash_hashing(self):
        rows = [_mcq(answer=float("nan")), _mcq(answer=float("inf"), attempt_id="Z"), _pbq(score=math.inf)]
        led = shadow(rows[:2], rows[2:])
        self.assertEqual(led.row_count(), 3)


if __name__ == "__main__":
    unittest.main()
