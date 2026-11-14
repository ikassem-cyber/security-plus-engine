"""Phase 3 B3 — readiness validity (audit M1, M2; G1 D9; G2 D2, D3, DC5; G4 D10).

A control learner with genuine, independent evidence reaches the top verdict (so gates are reachable); each
adversarial variant from the Phase 2 audit is then shown NOT to reach it. Readiness is experimental throughout.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory

from security_plus_engine import mock_exam, pbq, readiness
from security_plus_engine.main import QUESTIONS

NOW = datetime(2027, 3, 1, 12, tzinfo=timezone.utc)
WEIGHTS = mock_exam.load_profile()["published_facts"]["domain_weights"]
VALID = [q for q in QUESTIONS if q.purpose == "assessment"
         and (q.content_review or {}).get("status") == "independent_agent_reviewed"]
PBQ_IDS = [p["pbq_id"] for p in pbq.load_pbqs()]
BY_ID = {q.question_id: q for q in QUESTIONS}
# RM-05: >= 8 reviewed PBQs from >= 6 competencies (one per competency first, then the rest)
_REVIEWED_PBQS = [p for p in pbq.load_pbqs() if (p.get("content_review") or {}).get("status") == "independent_agent_reviewed"]
_BY_COMP = {}
for _p in _REVIEWED_PBQS:
    _BY_COMP.setdefault(_p.get("competency") or _p["pbq_id"], _p["pbq_id"])
VARIED_PBQS = list(_BY_COMP.values())[:8]
TOP = readiness.TOP_VERDICT


def pick_concepts(per_domain=16):
    by_concept = defaultdict(list)
    for q in VALID:
        by_concept[q.concept_id].append(q)
    chosen = defaultdict(list)
    for cid in sorted(by_concept):
        items = by_concept[cid]
        d = items[0].domain
        if len(items) >= 2 and len(chosen[d]) < per_domain:
            # RM-08 (2026-11-08): readiness needs a difficulty mix, so the genuine learner answers the hardest items
            rank = {"hard": 0, "medium": 1, "easy": 2, "foundational": 3}
            chosen[d].append(sorted(items, key=lambda q: (rank[q.difficulty], q.question_id))[:2])
    return [pair for d in sorted(chosen) for pair in chosen[d]]


PAIRS = pick_concepts()


def att(q, when, correct=True, confidence="sure"):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct, "confidence": confidence,
            "answer": q.correct_answer if correct else q.correct_answer % 4 + 1, "timestamp": when.isoformat()}


STUDIED = {q.question_id for pair in PAIRS for q in pair}
MOCK_POOL = [q.question_id for q in VALID if q.question_id not in STUDIED]  # a mock serves items not yet studied


def weighted_form(slot, items=90):
    """RM-01/RM-02 (2026-11-08): a fresh, exam-weighted form; each slot uses a disjoint slice of never-studied items."""
    counts = mock_exam.allocate(items, WEIGHTS)
    by_domain = defaultdict(list)
    for qid in MOCK_POOL:
        by_domain[BY_ID[qid].domain].append(qid)
    return [qid for d, n in counts.items() for qid in by_domain[d][slot * n:(slot + 1) * n]]


def mock(day, percent=88, items=90, ids=None):
    """A timed (85 of 90 minutes), item-scored mock record; within each domain the first ceil(n * percent) items
    are correct, so every domain and the whole form score >= percent (RM-02, RM-11: percentages are recomputed)."""
    ids = ids or weighted_form(day, items)
    rows, seen = [], defaultdict(int)
    per_domain = defaultdict(int)
    for i in ids:
        per_domain[BY_ID[i].domain if i in BY_ID else "?"] += 1
    for i in ids:
        d = BY_ID[i].domain if i in BY_ID else "?"
        ok = seen[d] < -(-per_domain[d] * percent // 100)
        seen[d] += 1
        # cycle 7 (engine-notes section 19): a scored row records the learner's choice, as score_session does; the
        # shared verdict re-checks it against the key of the version shown
        key = BY_ID[i].correct_answer if i in BY_ID else 1
        rows.append({"kind": "mcq", "id": i, "domain": d, "points": 1 if ok else 0, "max": 1, "correct": ok,
                     "chosen": key if ok else key % 4 + 1, "confidence": "sure"})
    got = round(100 * sum(r["points"] for r in rows) / len(rows), 1) if rows else 0
    submitted = NOW - timedelta(days=day)
    return {"record_type": "mock_exam", "submitted_at": submitted.isoformat(),
            "started_at": (submitted - timedelta(minutes=85)).isoformat(), "minutes_used": 85.0, "seed": day,
            "overall": {"percent": got, "items": items}, "unseen": {"percent": 90}, "unanswered": 0, "items": rows}


def pbq_rec(pid, fraction=0.8, confidence="sure", day=1):
    return {"record_type": "pbq_attempt", "pbq_id": pid, "fraction": fraction, "confidence": confidence,
            "timestamp": (NOW - timedelta(days=day)).isoformat()}


def control():
    """Genuine evidence: two different items per concept, 9 days apart, all sure-correct; 8 reviewed PBQs from 8
    competencies at 90%; three fresh, timed, full-length validated mocks on different days (mastery-repair RM fixes:
    the control was two mocks and five PBQs at 80%, which the stricter protocol targets no longer accept)."""
    hist = []
    for a, b in PAIRS:
        hist.append(att(a, NOW - timedelta(days=10)))
        hist.append(att(b, NOW - timedelta(days=1)))
    pbqs = [pbq_rec(pid, 0.9) for pid in VARIED_PBQS]
    return hist, pbqs, [mock(3), mock(2), mock(1)]


def verdict(hist, pbqs, mocks):
    return readiness.readiness(QUESTIONS, hist, pbqs, mocks, WEIGHTS, NOW)


def gate(report, name):
    return next(g for g in report["gates"] if g["gate"] == name)


class ControlTests(unittest.TestCase):
    def test_genuine_evidence_reaches_the_top_verdict_and_is_labelled_experimental(self):
        report = verdict(*control())
        self.assertEqual(report["verdict"], TOP,
                         [g for g in report["gates"] if not g["met"]])
        self.assertTrue(report["experimental"])
        self.assertIn("EXPERIMENTAL", report["note"])


class AdversarialTests(unittest.TestCase):
    def test_guessed_first_attempts_do_not_satisfy_accuracy_gates(self):
        """Audit M2 / G2 D3 scenario A: all first attempts 'guess' (correct)."""
        hist, pbqs, mocks = control()
        hist = [dict(a, confidence="guess") for a in hist]
        report = verdict(hist, pbqs, mocks)
        self.assertNotEqual(report["verdict"], TOP)
        for name in ("unseen_weighted_accuracy", "every_domain_floor", "application", "independent_concepts"):
            self.assertFalse(gate(report, name)["met"], name)

    def test_same_item_repeats_do_not_give_retention_or_calibration(self):
        """Audit G2 D3: the same 30 items repeated sure-correct after 8 days satisfied retention and calibration."""
        hist = []
        for a, _ in PAIRS:
            hist.append(att(a, NOW - timedelta(days=10), confidence="guess"))
            hist.append(att(a, NOW - timedelta(days=1)))  # same item again
        report = verdict(hist, [], [])
        self.assertEqual(report["mcq"]["retained"]["total"] if "retained" in report["mcq"] else 0, 0)
        self.assertFalse(gate(report, "retention")["met"])
        self.assertFalse(gate(report, "calibration")["met"], "repeats are not first-attempt calibration evidence")

    def test_short_mocks_never_qualify(self):
        hist, pbqs, _ = control()
        report = verdict(hist, pbqs, [mock(3, items=10), mock(2, items=10)])
        self.assertFalse(gate(report, "mock_exams")["met"])
        self.assertEqual(report["mock_exams"]["qualifying_count"], 0)
        self.assertEqual(report["verdict"], "insufficient_evidence", "no qualifying mock at all")

    def test_last_two_qualifying_mocks_must_be_on_different_days(self):
        """Audit M1 / G2 D2 scenario B: a failing mock on day 3, then two passing mocks the same day.
        Since the RM fixes the gate counts the last THREE qualifying mocks; three fresh passing forms taken on the same
        day still qualify individually but never meet the gate."""
        hist, pbqs, _ = control()

        def at(slot, hours):
            m = mock(2, ids=weighted_form(slot))
            end = NOW - timedelta(days=2) + timedelta(hours=hours)
            return dict(m, seed=90 + slot, submitted_at=end.isoformat(),
                        started_at=(end - timedelta(minutes=85)).isoformat())
        same_day = [mock(8, percent=40), at(5, 0), at(6, 2), at(7, 4)]
        report = verdict(hist, pbqs, same_day)
        self.assertEqual(report["mock_exams"]["qualifying_count"], 4)
        self.assertFalse(gate(report, "mock_exams")["met"])

    def test_mock_with_unvalidated_items_does_not_qualify(self):
        draft, _ = unreviewed_fixture.install(self)
        hist, pbqs, _ = control()
        tainted = mock(2, ids=[draft.question_id] + MOCK_POOL[:89])
        report = verdict(hist, pbqs, [mock(3), tainted])
        self.assertFalse(gate(report, "mock_exams")["met"])

    def test_guessed_or_malformed_pbqs_do_not_satisfy_the_pbq_gate(self):
        hist, _, mocks = control()
        for name, pbqs in {"guessed": [pbq_rec(p, 1.0, "guess") for p in VARIED_PBQS],
                           "fraction 7": [pbq_rec(p, 7) for p in VARIED_PBQS],
                           "unknown pbq": [pbq_rec(f"PBQ-X{i}") for i in range(8)],
                           "string fraction": [pbq_rec(p, "0.9") for p in VARIED_PBQS]}.items():
            with self.subTest(name):
                report = verdict(hist, pbqs, mocks)
                self.assertFalse(gate(report, "pbq")["met"])
                self.assertNotEqual(report["verdict"], TOP)

    def test_provisional_records_count_for_nothing(self):
        hist, pbqs, mocks = control()
        report = verdict([dict(a, provisional=True) for a in hist], pbqs, mocks)
        self.assertEqual(report["mcq"].get("unseen", {}).get("total", 0), 0)
        self.assertEqual(report["verdict"], "insufficient_evidence")

    def test_items_revealed_in_a_mock_are_not_unseen_later(self):
        """B3 review: a failed mock reveals its keys; answering those items later counted as unseen first attempts."""
        ids = [q.question_id for q in VALID[:90]]
        failed = mock(20, percent=5, ids=ids)
        later = [att(q, NOW - timedelta(days=5)) for q in VALID[:90]]
        report = verdict(later, [], [failed])
        self.assertEqual(report["mcq"].get("unseen", {}).get("total", 0), 0, "every item was revealed by the mock")
        self.assertGreaterEqual(report["mcq"]["repeated"]["total"], 85)

    def test_odd_typed_records_never_crash(self):
        hist, pbqs, mocks = control()
        odd_mocks = mocks + [dict(mock(4), overall={"percent": "85", "items": 90}), dict(mock(5), overall={"percent": 850}),
                             {"record_type": "mock_exam"}, 7]
        odd_pbqs = pbqs + [{"record_type": "pbq_attempt", "pbq_id": None, "fraction": 0.5},
                           {"record_type": "pbq_attempt", "pbq_id": PBQ_IDS[0], "timestamp": None, "fraction": 1}, "x"]
        from security_plus_engine.acronym_coverage import build_report
        acr = build_report()["entries"]  # what the CLI passes
        report = readiness.readiness(QUESTIONS, hist + ["bad"], odd_pbqs, odd_mocks, WEIGHTS, NOW, acronym_entries=acr)
        # cycle 7 (engine-notes section 19, intended change): odd records are never fatal, but a row that NAMES an
        # item without a valid time is an exposure at an unknown time (fail closed), so that PBQ has no first attempt
        # left and is withheld; the rest of the evidence still counts
        self.assertNotIn(PBQ_IDS[0], report["pbq"]["by_pbq"])
        clean = [r for r in odd_pbqs if not (isinstance(r, dict) and r.get("pbq_id") == PBQ_IDS[0]
                                              and r.get("timestamp") is None)]
        report = readiness.readiness(QUESTIONS, hist + ["bad"], clean, odd_mocks, WEIGHTS, NOW, acronym_entries=acr)
        self.assertEqual(report["verdict"], TOP, "odd records that name no item are not fatal")

    def test_claimed_item_count_does_not_qualify_a_short_mock(self):
        hist, pbqs, _ = control()
        short = dict(mock(2, items=10), overall={"percent": 90, "items": 90})
        self.assertFalse(gate(verdict(hist, pbqs, [mock(3), short]), "mock_exams")["met"])

    def test_application_gate_uses_measured_demand_not_labels(self):
        """Combined review A1: the application bucket counted every 'scenario'-labelled first attempt."""
        from security_plus_engine import assessment_demand as ad
        from security_plus_engine import evidence
        # Policy v6 / CX-6 (intended): a REVIEWED evidence level is the measured demand and is used as is; the text
        # heuristic only caps label-fallback items. So the scenario-labelled items here are recall by the heuristic
        # AND reviewed below application: the 'scenario' label alone must still never count as application.
        recall = [q for q in VALID if q.question_type == "scenario" and ad.classify(q)[0] == "recall"
                  and evidence.applied_claim_level(q)[0] not in {"application", "advanced"}][:20]
        self.assertEqual(len(recall), 20)
        report = verdict([att(q, NOW - timedelta(days=2)) for q in recall], [], [])
        self.assertEqual(report["mcq"].get("application", {}).get("total", 0), 0)
        self.assertEqual(report["mcq"]["recognition"]["total"], 20)

    def test_list_typed_ids_never_crash(self):
        """Combined review A2: unhashable ids crashed --readiness."""
        hist, pbqs, mocks = control()
        report = readiness.readiness(QUESTIONS, hist + [{"question_id": ["a"], "timestamp": NOW.isoformat()}],
                                     pbqs + [{"record_type": "pbq_attempt", "pbq_id": ["x"], "fraction": 1}],
                                     mocks + [dict(mock(1), items=[{"kind": "mcq", "id": ["x"]}] * 90)], WEIGHTS, NOW)
        self.assertEqual(report["verdict"], TOP)

    def test_repeated_item_mock_does_not_qualify(self):
        hist, pbqs, _ = control()
        dup = mock(2, ids=[MOCK_POOL[0]] * 90)
        self.assertFalse(gate(verdict(hist, pbqs, [mock(3), dup]), "mock_exams")["met"])

    def test_no_raw_none_percent_in_gate_text(self):
        """Audit G4 D10: 'accuracy None% (need 80.0%)'."""
        report = verdict([], [], [])
        self.assertFalse(any("None%" in g["detail"] for g in report["gates"]))


if __name__ == "__main__":
    unittest.main()
