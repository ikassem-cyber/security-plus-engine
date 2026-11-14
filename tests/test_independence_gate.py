"""G-RB condition C-2: the 10 integration tests required by docs/completion/independence/standard.md.

  Family construction rule (1)-(5)  evidence.families_from_edges + the independence units used by every consumer
  Independence != mastery (1)-(5)   a classification is evidence ELIGIBILITY only, never evidence achievement
plus the proposed real family file (docs/completion/independence/ruleb-d1d4/families-final-v5.json, "install_format")
loaded through evidence.load_families from a temp data dir: it parses and only NARROWS eligibility. It is NOT
installed into src/.../data (that happens only after Codex cycle 8). Synthetic data and temp files only.
"""
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
from datetime import datetime, timedelta, timezone
import json
import tempfile
import unittest

from security_plus_engine import evidence, learning, mastery, readiness
from security_plus_engine.main import QUESTIONS

ROOT = _Path(__file__).resolve().parents[1]
REAL_FILE = ROOT / "docs/completion/independence/ruleb-d1d4/families-final-v5.json"
T = datetime(2026, 11, 9, 12, tzinfo=timezone.utc)
VALID = [q for q in QUESTIONS if q.purpose == "assessment" and not q.retired
         and q.content_review.get("status") in evidence.VALIDATED]
POLICY = mastery.load_policy()


def triple():
    """Three reviewed items of ONE concept and ONE core dimension (so two distinct units would demonstrate it)."""
    by = {}
    for q in VALID:
        by.setdefault((q.concept_id, evidence.cognitive_level(q)[0]), []).append(q)
    return next(qs[:3] for (c, d), qs in sorted(by.items()) if len(qs) >= 3)


A, B, C = triple()
CID, DIM = A.concept_id, evidence.cognitive_level(A)[0]


def att(q, days_ago, correct=True, confidence="sure"):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct, "confidence": confidence,
            "answer": q.correct_answer if correct else q.correct_answer % 4 + 1,
            "timestamp": (T - timedelta(days=days_ago)).isoformat(),
            "content_fingerprint": evidence.content_fingerprint(q)}


def fam(pairs):
    return {qid: f for f, ids in evidence.families_from_edges(pairs)["families"].items() for qid in ids}


def level(history, families, qs=(A, B, C)):
    return mastery.concept_mastery(list(qs), history, (), T, pbqs=[], subitems={}, compatibility={},
                                   families=families).get(CID, {}).get(DIM, {}).get("level", "none")


class FamilyConstructionRuleTests(unittest.TestCase):
    """standard.md "Family construction rule", integration tests (1)-(5)."""

    def test_1_chain_with_direct_independence_is_one_family_one_opportunity(self):
        f = fam([(A.question_id, B.question_id, "SAME_FAMILY"), (B.question_id, C.question_id, "SAME_FAMILY"),
                 (A.question_id, C.question_id, "INDEPENDENT")])
        self.assertEqual(len({f[A.question_id], f[B.question_id], f[C.question_id]}), 1)
        hist = [att(A, 3), att(C, 1)]  # A and C, directly "independent", answered sure-correct 2 days apart
        self.assertEqual(level(hist, {}), "demonstrated", "control: no families, two distinct items")
        self.assertNotEqual(level(hist, f), "demonstrated", "one family = one opportunity")
        self.assertLess(mastery.reachability([A, B, C], families=f)[CID][DIM]["mcq_items"], 2)

    def test_2_only_binding_edges_join_and_a_shared_concept_does_not(self):
        f = fam([(A.question_id, B.question_id, "SAME_FAMILY"), (B.question_id, C.question_id, "INDEPENDENT"),
                 (A.question_id, C.question_id, "INDEPENDENT")])
        self.assertEqual(f[A.question_id], f[B.question_id])
        self.assertNotIn(C.question_id, f, "C is its own family although it shares the concept")
        self.assertEqual(level([att(A, 3), att(C, 1)], f), "demonstrated", "{A,B} and {C}: two opportunities")
        self.assertNotEqual(level([att(A, 3), att(B, 1)], f), "demonstrated")

    def test_3_ambiguous_or_unknown_is_grouped(self):
        for cls in ("GROUPED", "GROUPED_AMBIGUOUS", "UNRESOLVED_WHATEVER"):
            with self.subTest(cls=cls):
                f = fam([(A.question_id, B.question_id, cls)])
                self.assertEqual(f[A.question_id], f[B.question_id])
                self.assertNotEqual(level([att(A, 3), att(B, 1)], f), "demonstrated")

    def test_4_removing_an_erroneous_edge_splits_only_without_a_binding_path(self):
        base = [(A.question_id, B.question_id, "SAME_FAMILY"), (B.question_id, C.question_id, "GROUPED_AMBIGUOUS"),
                (A.question_id, C.question_id, "SAME_FAMILY")]
        fixed = [(a, b, "INDEPENDENT" if (a, b) == (A.question_id, C.question_id) else c) for a, b, c in base]
        f = fam(fixed)  # A-C adjudicated INDEPENDENT, but A-B-C still binds
        self.assertEqual(len({f[A.question_id], f[B.question_id], f[C.question_id]}), 1)
        fixed2 = [(a, b, "INDEPENDENT" if (a, b) == (B.question_id, C.question_id) else c) for a, b, c in fixed]
        f2 = fam(fixed2)  # B-C also adjudicated INDEPENDENT: no binding path to C remains
        self.assertEqual(f2[A.question_id], f2[B.question_id])
        self.assertNotIn(C.question_id, f2)

    def test_5_reclassification_without_activity_creates_nothing(self):
        grouped = fam([(A.question_id, B.question_id, "SAME_FAMILY"), (B.question_id, C.question_id, "GROUPED")])
        split = fam([(A.question_id, B.question_id, "INDEPENDENT"), (B.question_id, C.question_id, "INDEPENDENT")])
        for f in (grouped, split, {}):
            with self.subTest(families=len(f)):
                self.assertEqual(mastery.concept_mastery([A, B, C], [], (), T, pbqs=[], subitems={}, families=f), {})
                ctx = evidence.build_context([A, B, C], [], now=T, families=f)
                self.assertEqual(learning.learning_state([], {CID}, T, context=ctx), {})
                self.assertEqual(learning.review_schedule([], {CID}, T), {})


class IndependenceIsNotMasteryTests(unittest.TestCase):
    """standard.md "Independence != mastery", gate tests (1)-(5)."""

    def test_1_reclassification_without_new_activity_awards_nothing(self):
        hist = [att(A, 10, False, "unsure"), att(B, 9, True, "guess")]  # existing activity, none of it evidence
        frozen = copy.deepcopy(hist)
        grouped = fam([(A.question_id, B.question_id, "SAME_FAMILY")])
        split = {}
        results = []
        for f in (grouped, split):
            m = mastery.concept_mastery([A, B, C], hist, (), T, pbqs=[], subitems={}, compatibility={}, families=f)
            ctx = evidence.build_context([A, B, C], hist, now=T, families=f)
            results.append(({d: m[CID][d]["level"] for d in mastery.CORE + ("retention",)},
                            learning.learning_state(hist, {CID}, T, {}, context=ctx)[CID]["status"],
                            learning.review_schedule(hist, {CID}, T, {})))
        self.assertEqual(hist, frozen, "no attempt is created or edited")
        self.assertEqual(results[0][2], results[1][2], "the review schedule does not depend on the classification")
        for levels, status, _ in results:
            self.assertNotIn("demonstrated", levels.values())
            self.assertEqual(levels["retention"], "none")
            self.assertEqual(status, "learning")

    def test_2_two_independent_items_answered_incorrectly_give_nothing(self):
        hist = [att(A, 3, False), att(C, 1, False)]
        m = mastery.concept_mastery([A, B, C], hist, (), T, pbqs=[], subitems={}, compatibility={}, families={})[CID]
        self.assertTrue(all(e["correct"] is False for e in m[DIM]["evidence"]))
        self.assertIn(m[DIM]["level"], {"none"})
        self.assertIsNone(m["stage"])

    def test_3_repeated_exposure_within_one_family_cannot_satisfy_independence(self):
        f = fam([(A.question_id, B.question_id, "SAME_FAMILY")])
        hist = [att(A, 20), att(B, 12), att(A, 3), att(B, 1)]  # repeated, spaced, all sure-correct, one family
        self.assertNotEqual(level(hist, f, (A, B)), "demonstrated")
        ctx = evidence.build_context([A, B], hist, now=T, families=f)
        self.assertEqual(learning.learning_state(hist, {CID}, T, {}, context=ctx)[CID]["status"], "learning")

    def test_4_previously_exposed_answers_are_not_fresh_independent_evidence(self):
        shown = [{"record_type": "exposure", "item_id": q.question_id,
                  "timestamp": (T - timedelta(days=d, hours=1)).isoformat()} for q, d in ((A, 3), (C, 1))]
        hist = [att(A, 3), att(C, 1)]
        seen = evidence.collect_exposures(ledger=shown, now=T)
        self.assertEqual([evidence.attempt_verdict(q, a, exposures=evidence.all_exposures(hist, extra=seen, now=T),
                                                   now=T).blocker for q, a in ((A, hist[0]), (C, hist[1]))],
                         ["revealed_repeat", "revealed_repeat"])
        m = mastery.concept_mastery([A, B, C], hist, (), T, pbqs=[], subitems={}, compatibility={}, families={},
                                    exposures=seen)
        self.assertNotEqual(m.get(CID, {}).get(DIM, {}).get("level", "none"), "demonstrated")
        r = readiness.mcq_evidence([A, B, C], hist, T, {}, exposures=seen)
        self.assertEqual(r.get("unseen", {}).get("total", 0), 0, "not fresh first attempts")

    def test_5_readiness_separates_eligible_coverage_from_demonstrated_evidence(self):
        reach = mastery.reachability([A, B, C], families={})[CID][DIM]
        self.assertTrue(reach["reachable"], "eligible coverage: the bank can evidence the dimension")
        report = readiness.readiness([A, B, C], [], [], [], {A.domain: 100}, T, compatibility={})
        self.assertEqual(report["concepts_supported"], 0, "no demonstrated support without attempts")
        self.assertEqual(report["mcq"].get("retained", {}).get("total", 0), 0, "no delayed retention")
        self.assertNotEqual(report["verdict"], readiness.TOP_VERDICT)
        self.assertEqual(mastery.concept_mastery([A, B, C], [], (), T, pbqs=[], subitems={}, families={}), {})


@unittest.skipUnless(REAL_FILE.exists(), "the proposed family file is not present")
class ProposedFamilyFileTests(unittest.TestCase):
    """The proposed real file parses through the loader (temp data dir, never installed) and only narrows."""

    @classmethod
    def setUpClass(cls):
        data = json.loads(REAL_FILE.read_text(encoding="utf-8"))
        cls.block = data["install_format"]
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = _Path(cls.tmp.name) / "scenario_families.json"
        cls.path.write_text(json.dumps(cls.block), encoding="utf-8")
        cls.families = dict(evidence.load_families(cls.path))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_parses_and_is_not_installed(self):
        self.assertEqual(evidence.validate_families(self.block), [])
        self.assertGreater(len(self.families), 0)
        # state update (W-APPLY step 3, owner-approved install): the file is now installed; it must contain this
        # artefact's families exactly (replaces the pre-install "not installed" assertion)
        installed = evidence.load_families()
        self.assertTrue(evidence.FAMILIES_PATH.exists(), "installed into src/.../data")
        self.assertEqual({q: installed.get(q) for q in self.families}, self.families)
        bank = {q.question_id for q in QUESTIONS}
        self.assertEqual(sorted(set(self.families) - bank), [], "every member is a bank question")

    def test_only_narrows_eligibility(self):
        plain, fam_units = evidence.unit_map(QUESTIONS, {}), evidence.unit_map(QUESTIONS, self.families)
        self.assertLessEqual(len(set(fam_units.values())), len(set(plain.values())))
        for qid in self.families:  # a family only merges items; it never splits one item into two units
            self.assertTrue(fam_units[qid].startswith("family:"))
        before, after = mastery.reachability(QUESTIONS, families={}), mastery.reachability(QUESTIONS,
                                                                                            families=self.families)
        rising = [(c, d) for c in before for d in mastery.CORE
                  if after[c][d]["reviewed_items"] > before[c][d]["reviewed_items"]]
        self.assertEqual(rising, [], "no concept/dimension gains eligible opportunities from families")

    def test_mastery_never_rises_under_the_families(self):
        fam_of = self.families
        members = {}
        for qid, f in fam_of.items():
            members.setdefault(f, []).append(qid)
        by = {q.question_id: q for q in QUESTIONS}
        pair = next(([by[a], by[b]] for ids in members.values() for a in ids for b in ids
                     if a < b and by[a].concept_id == by[b].concept_id
                     and evidence.cognitive_level(by[a])[0] == evidence.cognitive_level(by[b])[0]), None)
        if pair is None:
            self.skipTest("no same-concept, same-level family pair")
        cid, dim = pair[0].concept_id, evidence.cognitive_level(pair[0])[0]
        hist = [att(pair[0], 3), att(pair[1], 1)]
        lv = lambda f: mastery.concept_mastery(pair, hist, (), T, pbqs=[], subitems={}, compatibility={},  # noqa
                                               families=f)[cid][dim]["level"]
        order = ["none", "emerging", "at_risk", "demonstrated"]
        self.assertLessEqual(order.index(lv(fam_of)), order.index(lv({})))
        self.assertNotEqual(lv(fam_of), "demonstrated", "one family, one opportunity")


class LinkClassTests(unittest.TestCase):
    """Owner addendum: install_format "links" (SAME_FAMILY | GROUPED_AMBIGUOUS) and "link_class_note": (a) both
    classes bind for eligibility, (b) metadata keeps the distinction (an ambiguous link is never a confirmed
    duplicate), (c) the extra keys are accepted."""

    def write(self, data):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = _Path(tmp.name) / "scenario_families.json"
        path.write_text(json.dumps({"install_format": data}), encoding="utf-8")
        return path

    def test_a_b_c(self):
        a, b, c = A.question_id, B.question_id, C.question_id
        data = {"families": {"FAM-1": [a, b], "FAM-2": [b.replace(b, c), "X-UNUSED"]},
                "links": [{"pair": [a, b], "concept_id": CID, "class": "SAME_FAMILY", "meaning": "m",
                           "decided_by": "AD", "family": "FAM-1"},
                          {"pair": [c, "X-UNUSED"], "concept_id": CID, "class": "GROUPED_AMBIGUOUS",
                           "meaning": "precautionary", "decided_by": "AD", "family": "FAM-2"}],
                "link_class_note": "note"}
        path = self.write(data)
        fams = dict(evidence.load_families(path))  # (c) extra keys accepted
        self.assertEqual((fams[a], fams[b], fams[c]), ("FAM-1", "FAM-1", "FAM-2"))  # (a) both classes bind
        self.assertNotEqual(level([att(A, 3), att(B, 1)], fams), "demonstrated")
        meta = evidence.family_metadata(path)  # (b) the distinction is preserved
        self.assertEqual(meta["FAM-1"]["basis"], "confirmed_dependency")
        self.assertEqual(meta["FAM-2"]["basis"], "precautionary_grouping")
        self.assertEqual(meta["FAM-2"]["link_classes"], ["GROUPED_AMBIGUOUS"])
        bad = dict(data, links=data["links"] + [{"pair": [a, c], "class": "INDEPENDENT", "family": "FAM-1"}])
        with self.assertRaises(ValueError):
            evidence.load_families(self.write(bad))  # a non-binding or cross-family link is never silently used

    @unittest.skipUnless(REAL_FILE.exists(), "the proposed family file is not present")
    def test_real_file_links(self):
        block = json.loads(REAL_FILE.read_text(encoding="utf-8"))["install_format"]
        self.assertEqual(evidence.validate_family_links(block), [])
        meta = evidence.family_metadata(self.write(block))
        ambiguous = {f for f, m in meta.items() if "GROUPED_AMBIGUOUS" in m["link_classes"]}
        self.assertTrue(all(meta[f]["basis"] == "precautionary_grouping" for f in ambiguous))
        self.assertTrue(all(m["basis"] != "confirmed_dependency" or m["link_classes"] == ["SAME_FAMILY"]
                            for m in meta.values()))


if __name__ == "__main__":
    unittest.main()
