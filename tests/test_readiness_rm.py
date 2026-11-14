"""Readiness-model fixes RM-01..RM-12 (independent review docs/completion/mastery-repair/review-readiness.md).

Each test reproduces one reviewer probe on synthetic data built from the real bank and fails on the pre-fix code
(which had no freshness, domain-floor, recency, variety, difficulty, timing or summary checks, and no scope note).
Readiness stays EXPERIMENTAL; nothing here touches learner data.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest

from security_plus_engine import exam_cli, readiness
from security_plus_engine.main import QUESTIONS
from tests.test_b3_readiness import (BY_ID, MOCK_POOL, NOW, PAIRS, STUDIED, VALID, VARIED_PBQS, WEIGHTS, att, control,
                                     gate, mock, pbq_rec, verdict, weighted_form)

TOP = readiness.TOP_VERDICT


MOCK_IDS = {i["id"] for m in control()[2] for i in m["items"]}


def results(report):
    return report["mock_exams"]["results"]


def shift(record, days):
    """Move every timestamp of a study/PBQ/mock record `days` into the past."""
    out = dict(record)
    for k in ("timestamp", "submitted_at", "started_at"):
        if k in out:
            out[k] = (readiness.utc_time(out[k]) - timedelta(days=days)).isoformat()
    return out


class ControlStillPasses(unittest.TestCase):
    def test_control_reaches_the_hedged_top_verdict(self):
        report = verdict(*control())
        self.assertEqual(report["verdict"], TOP, [g for g in report["gates"] if not g["met"]])
        self.assertEqual(report["counts"]["qualifying_fresh_mocks"], "3/3")


class RM01FreshMocks(unittest.TestCase):
    def test_mock_of_memorised_items_does_not_qualify(self):
        """P1: 89 of 90 mock items studied beforehand."""
        hist, pbqs, _ = control()
        studied = [q.question_id for pair in PAIRS for q in pair]
        drilled = MOCK_POOL[:89 * 3]
        hist = hist + [att(BY_ID[q], NOW - timedelta(days=5)) for q in drilled]
        mocks = [mock(d, ids=drilled[i * 89:(i + 1) * 89] + [MOCK_POOL[-1 - i]]) for i, d in enumerate((3, 2, 1))]
        report = verdict(hist, pbqs, mocks)
        for m in results(report):
            self.assertFalse(m["qualifying"])
            self.assertIn("not_fresh", m["rejected"])
            self.assertEqual(m["fresh_items"], 1)
        self.assertNotEqual(report["verdict"], TOP)
        self.assertTrue(studied)

    def test_items_seen_in_an_earlier_mock_make_a_later_form_stale(self):
        """P1h-like: the same form taken again 1 day later."""
        hist, pbqs, mocks = control()
        again = dict(mock(0, ids=weighted_form(1)), submitted_at=(NOW - timedelta(hours=1)).isoformat(),
                     started_at=(NOW - timedelta(hours=2)).isoformat())
        last = results(verdict(hist, pbqs, mocks + [again]))[-1]
        self.assertFalse(last["qualifying"])
        self.assertEqual(last["recent_seen_share"], 100.0)

    def test_unseen_percent_is_recomputed_not_trusted(self):
        hist, pbqs, mocks = control()
        lying = [dict(m, unseen={"percent": 100}) for m in mocks]
        stored = [m["unseen_percent"] for m in results(verdict(hist, pbqs, lying))]
        self.assertTrue(all(p is not None and p < 100 for p in stored), stored)


class RM02DomainFloor(unittest.TestCase):
    def test_one_weak_domain_on_the_mocks_fails(self):
        """P2: domain 1.0 at 40% on every mock, other domains high."""
        hist, pbqs, mocks = control()
        weak = []
        for m in mocks:
            items, wrong = [], 0
            for it in m["items"]:
                it = dict(it)
                if it["domain"] == "1.0" and wrong < 7:
                    it.update(points=0, correct=False)
                    wrong += 1
                items.append(it)
            pct = round(100 * sum(i["points"] for i in items) / len(items), 1)
            weak.append(dict(m, items=items, overall={"percent": pct, "items": 90}))
        report = verdict(hist, pbqs, weak)
        self.assertFalse(gate(report, "mock_domain_floor")["met"])
        self.assertNotEqual(report["verdict"], TOP)

    def test_small_domains_are_pooled(self):
        rows = [{"by_domain": {"1.0": {"points": 3, "max": 5, "items": 5, "percent": 60.0}}},
                {"by_domain": {"1.0": {"points": 5, "max": 5, "items": 5, "percent": 100.0}}},
                {"by_domain": {"1.0": {"points": 5, "max": 5, "items": 5, "percent": 100.0}}}]
        self.assertTrue(readiness.mock_domain_floor(rows)[0], "pooled 13/15 = 86.7%")
        rows[1]["by_domain"]["1.0"].update(points=2, percent=40.0)
        self.assertFalse(readiness.mock_domain_floor(rows)[0], "pooled 10/15 = 66.7%")


class RM03Recency(unittest.TestCase):
    def test_old_evidence_plus_recent_practice_does_not_pass(self):
        """P3b: everything 300 days old except 60 recent sure-correct attempts."""
        hist, pbqs, mocks = control()
        old = [shift(a, 300) for a in hist]
        recent_items = [q for q in VALID if q.question_id not in STUDIED and q.question_id not in MOCK_IDS][:60]
        recent = [att(q, NOW - timedelta(days=2)) for q in recent_items]
        report = verdict(old + recent, [shift(r, 270) for r in pbqs], [shift(m, 300) for m in mocks])
        self.assertTrue(all("stale" in m["rejected"] for m in results(report)))
        self.assertGreater(report["counts"]["stale_first_attempts"], 0)
        self.assertFalse(gate(report, "pbq")["met"])
        self.assertNotEqual(report["verdict"], TOP)

    def test_newest_mock_must_be_recent(self):
        hist, pbqs, mocks = control()
        report = verdict(hist, pbqs, [shift(m, 20) for m in mocks])  # 21-23 days old: inside 30, newest > 14
        self.assertEqual(report["mock_exams"]["qualifying_count"], 3)
        self.assertFalse(gate(report, "mock_exams")["met"])


class RM04MockThresholds(unittest.TestCase):
    def test_two_mocks_or_a_low_mean_fail(self):
        hist, pbqs, mocks = control()
        self.assertFalse(gate(verdict(hist, pbqs, mocks[:2]), "mock_exams")["met"], "two mocks")
        low = [mock(3, percent=81), mock(2, percent=81), mock(1, percent=82)]
        report = verdict(hist, pbqs, low)
        self.assertEqual(report["mock_exams"]["qualifying_count"], 3)
        self.assertFalse(gate(report, "mock_exams")["met"], "each >= 80 but mean < 85")


class RM05PbqVariety(unittest.TestCase):
    def test_pbq_gate_needs_eight_from_six_competencies_at_85(self):
        hist, _, mocks = control()
        from security_plus_engine import pbq
        comp = {p["pbq_id"]: p.get("competency") for p in pbq.load_pbqs()}
        same = [p for p, c in comp.items() if c == "risk_grc"][:8]
        for name, pbqs in {"five": [pbq_rec(p, 0.9) for p in VARIED_PBQS[:5]],
                           "one competency": [pbq_rec(p, 0.9) for p in same],
                           "mean 80": [pbq_rec(p, 0.8) for p in VARIED_PBQS]}.items():
            with self.subTest(name):
                self.assertFalse(gate(verdict(hist, pbqs, mocks), "pbq")["met"])
        self.assertTrue(gate(verdict(hist, [pbq_rec(p, 0.9) for p in VARIED_PBQS], mocks), "pbq")["met"])


class RM06PbqSeenInMock(unittest.TestCase):
    def test_a_pbq_first_served_in_a_mock_has_its_first_attempt_there(self):
        hist, pbqs, mocks = control()
        m = dict(mocks[0])
        m["items"] = m["items"] + [{"kind": "pbq", "id": p, "domain": "4.0", "points": 0, "max": 3, "confidence": "sure"}
                                   for p in VARIED_PBQS]
        later = [pbq_rec(p, 1.0, day=1) for p in VARIED_PBQS]  # "first attempts" after the mock (day 3)
        # round 13 (owner Q7): the native PBQ rows the mock submit writes are the mock's authoritative first attempts
        later += [{"record_type": "pbq_attempt", "pbq_id": p, "mode": "mock_exam", "fraction": 0.0,
                   "confidence": "sure", "timestamp": m["submitted_at"], "shown_at": m["started_at"]}
                  for p in VARIED_PBQS]
        report = verdict(hist, later, [m] + mocks[1:])
        self.assertEqual(report["pbq"]["first_seen_in_mock"], len(VARIED_PBQS))
        self.assertEqual(set(report["pbq"]["by_pbq"].values()), {0.0})
        self.assertFalse(gate(report, "pbq")["met"])


class RM07Scope(unittest.TestCase):
    def test_report_states_bank_scope_and_unmeasured_criteria(self):
        report = verdict(*control())
        self.assertNotIn("ready", report["verdict"].replace("readiness", ""))
        self.assertEqual(report["verdict"], "bank_targets_met_external_criteria_not_verified")
        self.assertIn("not exam readiness", report["scope"])
        self.assertTrue(report["not_measured"][0].startswith("5:") and report["not_measured"][1].startswith("6:"))
        self.assertIn("exam-readiness-protocol.md", report["scope"])
        self.assertTrue(report["experimental"])

    def test_cli_prints_the_scope_and_unmeasured_criteria(self):
        hist, pbqs, mocks = control()
        lines = []
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for name, rows in (("h", hist), ("p", pbqs), ("m", mocks)):
                path = Path(d) / f"{name}.json"
                path.write_text(json.dumps(rows), encoding="utf-8")
                paths.append(path)
            exam_cli.show_readiness(QUESTIONS, lines.append, paths[0], paths[1], paths[2], NOW)
        text = "\n".join(lines)
        self.assertIn("bank_targets_met_external_criteria_not_verified", text)
        self.assertIn("not exam readiness", text)
        self.assertIn("Not measured here", text)
        self.assertNotIn("exam-ready", text)


class RM08Difficulty(unittest.TestCase):
    def test_easy_only_history_fails_the_difficulty_gate(self):
        """P4b: first attempts only on easy items."""
        _, pbqs, mocks = control()
        from collections import defaultdict
        easy = defaultdict(list)
        for q in VALID:
            if q.difficulty in {"easy", "foundational"} and q.question_id not in MOCK_IDS:
                easy[q.concept_id].append(q)
        hist = []
        for items in list(v for v in easy.values() if len(v) >= 2)[:120]:
            hist += [att(items[0], NOW - timedelta(days=10)), att(items[1], NOW - timedelta(days=1))]
        report = verdict(hist, pbqs, mocks)
        self.assertFalse(gate(report, "difficulty_mix")["met"])
        self.assertNotEqual(report["verdict"], TOP)
        self.assertNotIn("hard", report["mcq"]["by_difficulty"])


class RM09GuessHeavyMock(unittest.TestCase):
    def test_guess_heavy_mock_is_flagged(self):
        hist, pbqs, mocks = control()
        guessed = dict(mocks[0], items=[dict(i, confidence="guess") for i in mocks[0]["items"]])
        report = verdict(hist, pbqs, [guessed] + mocks[1:])
        self.assertTrue(results(report)[0]["guess_heavy"])
        self.assertEqual(report["counts"]["guess_heavy_mocks"], 1)


class RM10Timing(unittest.TestCase):
    def test_over_time_mock_does_not_qualify(self):
        """P11: minutes_used 600 on a 90-minute form."""
        hist, pbqs, mocks = control()
        slow = dict(mocks[0], minutes_used=600,
                    started_at=(readiness.utc_time(mocks[0]["submitted_at"]) - timedelta(minutes=600)).isoformat())
        first = results(verdict(hist, pbqs, [slow] + mocks[1:]))[0]
        self.assertFalse(first["qualifying"])
        self.assertIn("over_time_or_untimed", first["rejected"])


class RM11SummaryRecomputed(unittest.TestCase):
    def test_summary_that_disagrees_with_items_does_not_qualify(self):
        """P16: summary says 95% but every item is wrong."""
        hist, pbqs, mocks = control()
        fake = [dict(m, overall={"percent": 95, "items": 90},
                     items=[dict(i, points=0, correct=False) for i in m["items"]]) for m in mocks]
        report = verdict(hist, pbqs, fake)
        self.assertTrue(all("summary_mismatch" in m["rejected"] for m in results(report)))
        self.assertEqual(report["mock_exams"]["qualifying_count"], 0)


class RM12RetiredItems(unittest.TestCase):
    def test_retired_items_count_the_same_in_cli_and_web_pools(self):
        retired = [q for q in QUESTIONS if getattr(q, "retired", False)]
        self.assertTrue(retired)
        hist, pbqs, mocks = control()
        hist = hist + [att(q, NOW - timedelta(days=2)) for q in retired]
        with_retired = [dict(mocks[0], items=mocks[0]["items"][:-1] + [
            {"kind": "mcq", "id": retired[0].question_id, "domain": retired[0].domain, "points": 1, "max": 1,
             "correct": True, "confidence": "sure"}])] + mocks[1:]
        cli = readiness.readiness(QUESTIONS, hist, pbqs, with_retired, WEIGHTS, NOW)
        web = readiness.readiness([q for q in QUESTIONS if not getattr(q, "retired", False)], hist, pbqs,
                                  with_retired, WEIGHTS, NOW)
        self.assertEqual(cli["mcq"]["unseen"], web["mcq"]["unseen"])
        self.assertEqual(cli["mock_exams"]["qualifying_count"], web["mock_exams"]["qualifying_count"])
        self.assertIn("provenance", results(cli)[0]["rejected"])


if __name__ == "__main__":
    unittest.main()
