"""Codex cycle-8 re-audit CYC8-01..CYC8-06 regression tests (2026-11-09; synthetic data, nothing written to the
learner data dir). Each reproduction is the audit's own probe (docs/completion/codex/cycle8-result.md) with a
passing control; all fail on the pre-cycle-8 copy (engine-notes section 20).

Mechanisms fixed once:
  * readiness judges everything against ONE exposure object, its evidence context's (tags + taint kept, open
    test-session showings included) - no second exposure interpretation (CYC8-01);
  * evidence.attempt_verdict uses one answer-time cutoff (evidence.answer_cutoff) for every use and kind: any other
    showing between an item's showing and its answer contaminates the response (CYC8-02);
  * mock items are re-checked against their stored points as well as their correct flag, and answer times must lie
    inside the sitting (CYC8-03);
  * evidence.unit_map = connected components over content identity UNION family membership: monotone (CYC8-04/05);
  * family files: the installable block under "install_format" is always the data; malformed files are a controlled
    ValueError (CYC8-06). The families file is NOT installed (loaded here from its docs path via a temp dir)."""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import json
import random
import shutil
import tempfile
import unittest
from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, mastery, pbq, readiness
from security_plus_engine import web_service as ws

ROOT = _Path(__file__).resolve().parents[1]
ARTEFACT = ROOT / "docs/completion/independence/ruleb-d1d4/families-final-v5.json"
T = datetime(2026, 11, 9, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}
VALID = [q for q in QUESTIONS if q.purpose == "assessment" and not q.retired
         and q.content_review.get("status") in evidence.VALIDATED]


def answer(q, when, **extra):
    return dict(question_id=q.question_id, concept_id=q.concept_id, answer=q.correct_answer, correct=True,
                confidence="sure", timestamp=when.isoformat(), content_fingerprint=evidence.content_fingerprint(q),
                **extra)


def ledger_row(item_id, when, **extra):
    return dict(record_type="exposure", item_id=item_id, timestamp=when if isinstance(when, (dict, type(None)))
                else when.isoformat(), **extra)


def report(qs, history, **kw):
    kw.setdefault("session_showings", [])
    return readiness.readiness(qs, history, [], [], {qs[0].domain: 100}, T, **kw)


def counted(r):
    """Every readiness bucket an unseen confident first attempt reaches."""
    m = r["mcq"]
    return {"unseen_sure": m.get("unseen_sure", {}).get("total", 0),
            "domains": sum(v["total"] for v in m["by_domain"].values()),
            "objectives": sum(v["total"] for v in m["by_objective"].values()),
            "application": m.get("application", {}).get("total", 0) + m.get("recognition", {}).get("total", 0)}


# --------------------------------------------------------------------------- CYC8-01

class ReadinessOneExposureObjectTests(unittest.TestCase):
    """CYC8-01: readiness keeps the full exposure object (tags, taint) and includes open-session showings."""

    def setUp(self):
        self.q = B["Q1733"]
        self.a = answer(self.q, T - timedelta(days=1), attempt_id="ANSWER-1")

    def test_control_unexposed_answer_counts(self):
        self.assertEqual(counted(report([self.q], [self.a]))["unseen_sure"], 1)

    def test_valid_ledger_exposure_before_the_answer(self):
        ledger = [ledger_row(self.q.question_id, T - timedelta(days=1, hours=1))]
        ctx = evidence.build_context([self.q], [self.a], ledger=ledger, now=T)
        self.assertEqual(ctx.verdict(self.a).blocker, "revealed_repeat")
        self.assertEqual(set(counted(report([self.q], [self.a], exposure_ledger=ledger)).values()), {0})

    def test_malformed_ledger_time_taints_readiness(self):
        ledger = [ledger_row(self.q.question_id, {})]
        ctx = evidence.build_context([self.q], [self.a], ledger=ledger, now=T)
        self.assertEqual(ctx.verdict(self.a).blocker, "exposure_unknown_time")
        self.assertEqual(set(counted(report([self.q], [self.a], exposure_ledger=ledger)).values()), {0})

    def test_mcq_evidence_keeps_tags_and_taint_of_an_exposure_object(self):
        for led in ([ledger_row(self.q.question_id, T - timedelta(days=1, hours=1))],
                    [ledger_row(self.q.question_id, {})]):
            seen = evidence.collect_exposures(ledger=led, now=T)
            m = readiness.mcq_evidence([self.q], [self.a], T, exposures=seen)
            self.assertEqual(m.get("unseen_sure", {}).get("total", 0), 0, led)

    def test_open_session_showings_reach_readiness(self):
        other = dict(item_id=self.q.question_id, shown_at=(T - timedelta(days=1, hours=1)).isoformat(),
                     owner_attempt_id="OTHER")
        own = dict(other, owner_attempt_id="ANSWER-1")
        self.assertEqual(counted(report([self.q], [self.a], session_showings=[other]))["unseen_sure"], 0)
        self.assertEqual(counted(report([self.q], [self.a], session_showings=[own]))["unseen_sure"], 1,
                         "the answer's own open showing is exempt")
        # the audit's form: readiness called without showings reads them like evidence.load_context
        with patch.object(evidence, "open_session_showings", return_value=[other]):
            r = readiness.readiness([self.q], [self.a], [], [], {self.q.domain: 100}, T)
        self.assertEqual(counted(r)["unseen_sure"], 0)
        with patch.object(ws, "read_pbq_history", return_value=[]), \
                patch.object(ws, "read_mock_history", return_value=[]), \
                patch.object(ws, "read_exposure_ledger", return_value=[]), \
                patch.object(evidence, "open_session_showings", return_value=[other]):
            self.assertEqual(ws.evidence_context([self.a], now=T).verdict(self.a).blocker, "revealed_repeat")
            self.assertEqual(counted(ws.readiness_report([self.q], [self.a], [], [], {self.q.domain: 100}, T))
                             ["unseen_sure"], 0)

    def test_malformed_session_document_fails_closed(self):
        with patch.object(evidence, "open_session_showings", side_effect=evidence.MalformedExposure("bad")):
            with self.assertRaises(evidence.MalformedExposure):
                readiness.readiness([self.q], [self.a], [], [], {self.q.domain: 100}, T)
            with patch.object(ws, "read_exposure_ledger", return_value=[]), self.assertRaises(ws.HistoryError):
                ws.readiness_report([self.q], [self.a], [], [], {self.q.domain: 100}, T)

    def test_revealed_answer_never_seeds_retention(self):
        by_concept = defaultdict(list)
        for q in VALID:
            by_concept[q.concept_id].append(q)
        q1, q2 = next(v[:2] for v in by_concept.values() if len(v) >= 2)
        a1 = answer(q1, T - timedelta(days=10), attempt_id="A1")
        a2 = answer(q2, T - timedelta(days=1), attempt_id="A2")
        self.assertEqual(report([q1, q2], [a1, a2])["mcq"]["retained"]["total"], 1, "control")
        for led in ([ledger_row(q1.question_id, T - timedelta(days=10, hours=1))], [ledger_row(q1.question_id, {})]):
            self.assertNotIn("retained", report([q1, q2], [a1, a2], exposure_ledger=led)["mcq"], led)


# --------------------------------------------------------------------------- CYC8-02

def pbq_record(mode="mock_exam", **extra):
    p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0002")
    rec = pbq.create_pbq_attempt(p, pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}), "sure", mode,
                                 timestamp=(T - timedelta(hours=1)).isoformat())
    # FL-11a (2026-11-13): stamp the version shown, as every production writer does (mock_exam / exam_cli /
    # web_service). PBQ-0002 now has a recorded revision, so a fingerprint-less record is a legacy attempt and is
    # rightly superseded (OQ-1); without the stamp the positive controls below could never hold.
    rec.update(shown_at=(T - timedelta(hours=2)).isoformat(), attempt_id="PBQ-ANSWER",
               content_fingerprint=evidence.pbq_fingerprint(p), **extra)
    return p, rec


class PbqIntraAttemptExposureTests(unittest.TestCase):
    """CYC8-02: a PBQ shown (mock or practice) and revealed elsewhere before its answer is never positive or
    first-attempt evidence, with or without an explicit answer time."""

    def seen(self, pid, **extra):
        return evidence.collect_exposures(ledger=[ledger_row(pid, T - timedelta(hours=1, minutes=30), **extra)],
                                          now=T)

    def levels(self, rec, seen):
        q = B["Q2526"]
        m = mastery.concept_mastery(QUESTIONS, [answer(q, T - timedelta(days=3))], [rec], T, exposures=seen)
        return m[q.concept_id]["advanced"]["level"], m[q.concept_id]["pbq"]["level"]

    def test_mock_pbq_revealed_mid_sitting_promotes_nothing(self):
        p, rec = pbq_record()
        self.assertEqual(self.levels(rec, evidence.collect_exposures(now=T)), ("demonstrated", "demonstrated"),
                         "control: no intervening showing")
        self.assertEqual(self.levels(rec, evidence.collect_exposures(
            ledger=[ledger_row(p["pbq_id"], T - timedelta(hours=1, minutes=30), sitting=rec["shown_at"])], now=T)),
            ("demonstrated", "demonstrated"), "control: the sitting's own showing is exempt")
        advanced, pbq_level = self.levels(rec, self.seen(p["pbq_id"]))
        self.assertNotEqual(advanced, "demonstrated")
        self.assertNotEqual(pbq_level, "demonstrated")

    def test_readiness_pbq_first_attempt(self):
        p, rec = pbq_record()
        self.assertEqual(readiness.pbq_evidence([rec], T, exposures=evidence.collect_exposures(now=T))["by_pbq"],
                         {"PBQ-0002": 100.0}, "control")
        self.assertEqual(readiness.pbq_evidence([rec], T, exposures=self.seen(p["pbq_id"]))["by_pbq"], {})

    def test_verdict_with_any_answer_time(self):
        for mode in ("mock_exam", "practice"):
            for extra in ({}, {"answered_at": (T - timedelta(hours=1)).isoformat()},
                          {"answered_at": (T - timedelta(days=200)).isoformat()},  # impossible: before the showing
                          {"answered_at": "not a time"}):
                p, rec = pbq_record(mode, **extra)
                seen = self.seen(p["pbq_id"])
                for use in ("evidence", "first_attempt"):
                    v = evidence.attempt_verdict(p, rec, kind="pbq", use=use, positive=True, exposures=seen, now=T)
                    self.assertFalse(v.eligible, (mode, extra, use, v))
                    self.assertTrue(evidence.attempt_verdict(p, rec, kind="pbq", use=use, positive=True,
                                                             exposures=evidence.collect_exposures(now=T),
                                                             now=T).eligible, (mode, extra, use, "control"))

    def test_answer_cutoff(self):
        shown, stamp = T - timedelta(hours=2), T - timedelta(hours=1)
        inside = T - timedelta(hours=1, minutes=40)
        self.assertEqual(evidence.answer_cutoff({"answered_at": inside.isoformat()}, shown, stamp), inside)
        for bad in ((T - timedelta(days=3)).isoformat(), T.isoformat(), None, "x", 5):
            self.assertEqual(evidence.answer_cutoff({"answered_at": bad}, shown, stamp), stamp, bad)
        self.assertEqual(evidence.answer_cutoff({}, shown, stamp), stamp, "never the showing time")


# --------------------------------------------------------------------------- CYC8-03

def mock(qs):
    return dict(record_type="mock_exam", started_at=(T - timedelta(hours=2)).isoformat(),
                submitted_at=(T - timedelta(hours=1)).isoformat(), minutes_used=60,
                overall=dict(percent=100, items=len(qs)), unseen=dict(percent=100),
                items=[dict(id=q.question_id, kind="mcq", points=1, max=1, correct=True, answered=True,
                            chosen=q.correct_answer, confidence="sure", domain=q.domain,
                            content_fingerprint=evidence.content_fingerprint(q)) for q in qs])


class MockValidationTests(unittest.TestCase):
    """CYC8-03: incomplete scored rows and impossible answer times reject the mock."""
    QS = VALID[:90]

    def assess(self, m, study=()):
        return readiness.mock_evidence([m], T, validated_ids={q.question_id for q in self.QS}, questions=self.QS,
                                       study_history=study, duration_minutes=90)["results"][0]

    def test_control_valid_mock_qualifies(self):
        r = self.assess(mock(self.QS))
        self.assertTrue(r["qualifying"], r["rejected"])
        m = mock(self.QS)
        for it in m["items"]:
            it["answered_at"] = (T - timedelta(hours=1, minutes=30)).isoformat()
        self.assertTrue(self.assess(m)["qualifying"], "answer times inside the sitting are fine")

    def test_missing_correct_with_wrong_choice(self):
        m = mock(self.QS)
        for it, q in zip(m["items"], self.QS):
            it.pop("correct")
            it["chosen"] = q.correct_answer % 4 + 1
        r = self.assess(m)
        self.assertFalse(r["qualifying"])
        self.assertIn("item_inconsistent_record", r["rejected"])

    def test_points_without_any_choice_or_flag(self):
        m = mock(self.QS)
        for it in m["items"]:
            it.pop("correct")
            it.pop("chosen")
        self.assertIn("item_inconsistent_record", self.assess(m)["rejected"])

    def test_answer_time_outside_the_sitting(self):
        for when in ((T - timedelta(days=200)).isoformat(), T.isoformat(), "garbage"):
            m = mock(self.QS)
            for it in m["items"]:
                it["answered_at"] = when
            study = [dict(answer(q, T - timedelta(hours=1, minutes=30)), correct=False,
                          answer=q.correct_answer % 4 + 1, provisional=True) for q in self.QS]
            r = self.assess(m, study)
            self.assertFalse(r["qualifying"], when)
            self.assertIn("invalid_answer_time", r["rejected"])
            self.assertEqual(r["fresh_items"], 0, "the during-sitting reveals are counted at the submission")


# --------------------------------------------------------------------------- CYC8-04 / 05 / 06

def temp_family_file(test, data):
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    path = _Path(tmp.name) / "scenario_families.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class FamilyLoaderTests(unittest.TestCase):
    """CYC8-06: the proposed review artefact loads (from a temp copy); malformed files are a controlled ValueError."""

    def test_artefact_loads_from_a_temp_copy(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = _Path(tmp.name) / "families-final-v5.json"
        shutil.copyfile(ARTEFACT, path)
        block = json.loads(ARTEFACT.read_text(encoding="utf-8"))["install_format"]
        fams = evidence.load_families(path)
        self.assertEqual(fams, {q: f for f, ids in block["families"].items() for q in ids})
        self.assertEqual(set(evidence.family_metadata(path)), set(block["families"]))
        # state update (W-APPLY step 3): the families file is installed and contains this artefact's families exactly
        installed = evidence.load_families()
        self.assertEqual({q: installed.get(q) for q in fams}, dict(fams))

    def test_malformed_files_raise_value_error(self):
        for data in ({"families": 211}, {"families": 211, "links": [{"pair": ["A", "B"]}]}, {"families": ["x"]},
                     {"install_format": {"families": 3}}, [], {"families": {"A": "Q1"}, "links": [{"pair": 1}]}):
            path = temp_family_file(self, data)
            with self.assertRaises(ValueError, msg=data):
                evidence.load_families(path)
            with self.assertRaises(ValueError, msg=data):
                evidence.family_metadata(path)
        self.assertEqual(evidence.validate_family_links({"families": 211, "links": []}), [])


class DistinctUnitTests(unittest.TestCase):
    """CYC8-04/05: distinct units = connected components over content identity UNION family membership."""

    def test_family_never_splits_identical_content(self):
        q = B["Q6502"]
        clone = replace(q, question_id="AUDIT-CLONE")
        h = [answer(q, T - timedelta(days=2)), answer(clone, T - timedelta(days=1))]
        for f in ({}, {"Q6502": "F", "Q2474": "F"}, {"AUDIT-CLONE": "F"}, {"Q6502": "F", "AUDIT-CLONE": "G"}):
            units = evidence.unit_map([q, clone, B["Q2474"]], f)
            self.assertEqual(units["Q6502"], units["AUDIT-CLONE"], f)
            m = mastery.concept_mastery([q, clone, B["Q2474"]], h, now=T, pbqs=[], subitems={}, families=f)
            self.assertNotEqual(m[q.concept_id]["advanced"]["level"], "demonstrated", f)
        # identical content joins two families transitively
        u = evidence.unit_map([q, clone, B["Q2474"]], {"Q6502": "F", "AUDIT-CLONE": "G", "Q2474": "G"})
        self.assertEqual(len(set(u.values())), 1)

    def test_adding_edges_only_merges(self):
        """Property: for random family assignments and random identical clones over a real-bank sample, adding a
        family membership or a clone never increases the unit count and never separates two items that shared a
        unit before."""
        rnd = random.Random(8)
        sample = rnd.sample(VALID, 60)
        for trial in range(40):
            bank = list(sample) + [replace(rnd.choice(sample), question_id=f"CLONE-{trial}-{i}") for i in range(3)]
            fams = {}
            for _ in range(rnd.randint(1, 25)):
                before = evidence.unit_map(bank, fams)
                free = [q.question_id for q in bank if q.question_id not in fams]  # adding, never moving, a member
                fams = dict(fams, **{rnd.choice(free): f"F{rnd.randint(1, 6)}"})
                after = evidence.unit_map(bank, fams)
                self.assertLessEqual(len(set(after.values())), len(set(before.values())))
                for a in bank:
                    for b in bank:
                        if before[a.question_id] == before[b.question_id]:
                            self.assertEqual(after[a.question_id], after[b.question_id])

    def test_known_same_family_pairs_count_once_when_grouped(self):
        """CYC8-04 mechanism: once the reviewed families (here: the proposed artefact's binding links plus the
        standard's two explicit SAME examples, via families_from_edges, loaded from a TEMP file) group a pair, the pair
        is one opportunity. Without a family file nothing is grouped (the data decision is the reviewers', not the
        engine's), and the artefact alone does not contain these Domain 3/5 pairs."""
        block = json.loads(ARTEFACT.read_text(encoding="utf-8"))["install_format"]
        pairs = [(lk["pair"][0], lk["pair"][1], lk["class"]) for lk in block["links"]]
        pairs += [("Q1733", "Q1734", "SAME_FAMILY"), ("Q2474", "Q6502", "SAME_FAMILY")]
        built = evidence.families_from_edges(pairs)
        path = temp_family_file(self, {**built, "links": []})
        fams = evidence.load_families(path)
        artefact_only = {q: f for f, ids in block["families"].items() for q in ids}
        for ids in (("Q1733", "Q1734"), ("Q2474", "Q6502")):
            qs = [B[i] for i in ids]
            h = [answer(q, T - timedelta(days=2 - i)) for i, q in enumerate(qs)]
            cid, dim = qs[0].concept_id, evidence.cognitive_level(qs[0])[0]
            lv = lambda f: mastery.concept_mastery(qs, h, now=T, pbqs=[], subitems={}, families=f)[cid][dim]["level"]  # noqa: E731,E501
            self.assertEqual(lv({}), "demonstrated", "control: ungrouped pair = two opportunities")
            self.assertEqual(lv(artefact_only), "demonstrated", "the proposal does not contain this pair")
            self.assertEqual(lv(fams), "emerging", ids)
            self.assertEqual(len(set(evidence.unit_map(qs, fams).values())), 1)
        plain, grouped = evidence.unit_map(QUESTIONS, {}), evidence.unit_map(QUESTIONS, fams)
        self.assertLess(len(set(grouped.values())), len(set(plain.values())))
        before, after = mastery.reachability(QUESTIONS, families={}), mastery.reachability(QUESTIONS, families=fams)
        self.assertEqual([(c, d) for c in before for d in mastery.CORE
                          if after[c][d]["reviewed_items"] > before[c][d]["reviewed_items"]], [])

    def test_unit_labels(self):
        q = B["Q1733"]
        self.assertEqual(evidence.independence_unit(q, {"Q1733": "F"}), "family:F")
        self.assertEqual(evidence.independence_unit(q, {}), "content:" + evidence.content_fingerprint(q))
        self.assertEqual(evidence.independence_unit("X-1", {}), "item:X-1")


if __name__ == "__main__":
    unittest.main()
