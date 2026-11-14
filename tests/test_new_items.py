"""Gate and installer for new MCQ batches (tools/new_items.py) + the installed-batch manifest invariants."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import new_items  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402

BASE = {
    "question_id": "Q9001", "domain": "5.0", "objective_id": "5.2", "concept_id": "5.2-C15", "difficulty": "medium",
    "question_type": "scenario",
    "prompt": "A clinic's risk analyst compares two vendors. Vendor X had one breach in nine years; vendor Y reported "
              "four phishing compromises last year. Given equal data sensitivity, which vendor should be rated with "
              "the higher likelihood in the register?",
    "options": ["Vendor Y, because its recent frequency of compromise is far higher",
                "Vendor X, because a single breach indicates a mature attacker",
                "Neither vendor, because likelihood is only set after impact is known",
                "Both equally, because data sensitivity is the same for each vendor"],
    "correct_answer": 1,
    "explanation": "Likelihood reflects how often an event is expected; four recent compromises indicate a higher chance.",
    "option_explanations": ["Correct. Frequency is direct evidence of likelihood.", "One old breach is lower frequency.",
                            "Likelihood and impact are assessed independently.", "Sensitivity drives impact, not likelihood."],
    "source": "test", "purpose": "assessment",
}


def item(**kw):
    return {**json.loads(json.dumps(BASE)), **kw}


class GateTests(unittest.TestCase):
    def test_a_sound_new_item_passes(self):
        r = new_items.check([item()], allow_demand=None)
        self.assertEqual(r["item_problems"], {}, r)

    def test_existing_item_is_a_duplicate_and_existing_id_rejected(self):
        q = dataclasses.asdict(next(x for x in QUESTIONS if x.question_id == "Q2616"))
        problems = new_items.check([dict(q, question_id="Q9002")])["item_problems"]["Q9002"]
        self.assertTrue(any("near-duplicate stem of Q2616" in p for p in problems))
        problems = new_items.check([item(question_id="Q2616")], allow_demand=None)["item_problems"]["Q2616"]
        self.assertTrue(any("must be new" in p for p in problems))

    def test_structure_rules(self):
        cases = {
            "concept_id must exist": item(concept_id="5.1-C01"),
            "domain must match": item(domain="4.0"),
            "4 distinct": item(options=BASE["options"][:3] + [BASE["options"][0]]),
            "4 non-empty option explanations": item(option_explanations=BASE["option_explanations"][:3] + [" "]),
            "correct_answer": item(correct_answer=5),
            "selection_explanation": item(prompt=BASE["prompt"].replace("which vendor", "which vendor MOST likely")),
            "purpose": item(purpose="knowledge_check"),
        }
        for want, q in cases.items():
            with self.subTest(want):
                self.assertTrue(any(want in p for p in new_items.check([q], allow_demand=None)["item_problems"]["Q9001"]))

    def test_explanation_naming_the_wrong_option_position_is_rejected(self):
        """Reviewers found 'Only the first option ...' in items keyed 3 and 4 (Q2948, Q3106, Q3110)."""
        bad = item(selection_explanation="Only the third option meets both requirements.")
        self.assertTrue(any("names the third option" in p
                            for p in new_items.check([bad], allow_demand=None)["item_problems"]["Q9001"]))
        ok = item(selection_explanation="Only the first option meets both requirements; the first action is X.")
        self.assertEqual(new_items.check([ok], allow_demand=None)["item_problems"], {})

    def test_recall_demand_is_rejected_by_default(self):
        q = item(prompt="What does the term likelihood mean in risk management?")
        self.assertTrue(any("measured demand" in p for p in new_items.check([q])["item_problems"]["Q9001"]))

    def test_within_batch_duplicates_and_cue_skew(self):
        r = new_items.check([item(), item(question_id="Q9002")], allow_demand=None)
        self.assertIn("Q9002", r["item_problems"])
        batch = [item(question_id=f"Q{9100 + i}", prompt=f"Scenario {i}: " + " ".join(f"w{i}x{j}" for j in range(12)))
                 for i in range(8)]
        self.assertTrue(any("key position skew" in p for p in new_items.check(batch, allow_demand=None)["batch_problems"]))


class QualifierCueTests(unittest.TestCase):
    def test_batch_that_would_create_a_bankwide_qualifier_cue_fails(self):
        opts = ["Always rotate the key at once", "Never rotate the key at all", "Always escalate to the board", "Rotate"]
        batch = [item(question_id=f"Q{9200 + i}", options=[f"{o} {i}" for o in opts], correct_answer=4,
                      prompt=f"Case {i}: " + " ".join(f"z{i}y{j}" for j in range(12))) for i in range(30)]
        problems = new_items.check(batch, allow_demand=None)["batch_problems"]
        self.assertTrue(any("qualifier 'always'" in p for p in problems), problems)


class KeyWarningTests(unittest.TestCase):
    def test_same_decision_in_a_new_setting_is_flagged_for_the_reviewer(self):
        old = next(x for x in QUESTIONS if x.question_id == "Q2444")
        q = item(question_id="Q9300", concept_id=old.concept_id, objective_id=old.objective_id, domain=old.domain,
                 options=[old.options[old.correct_answer - 1], "b x", "c y", "d z"], correct_answer=1)
        self.assertIn("Q2444", new_items.key_warnings([q], QUESTIONS)["Q9300"])
        self.assertEqual(new_items.key_warnings([item()], QUESTIONS), {})


class InstallTests(unittest.TestCase):
    # VER-09 (2026-11-12): a temporary install must name a temporary content baseline for its root versions
    # (tests/test_ver09_roots.py); nothing else about these tests changed.
    def test_install_applies_review_records_manifest_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            staged = {"batch": "t1", "target": "domain_5_scenario_t1.json", "allow_demand": None,
                      "items": [item(), item(question_id="Q9002", prompt="Totally different stem about tabletop "
                                                                         "exercises and RTO targets for payroll")]}
            review = {"items": [{"question_id": "Q9001", "verdict": "approve_with_minor_edits",
                                 "edits": [{"field": "explanation", "from": BASE["explanation"], "to": "Edited."}]},
                                {"question_id": "Q9002", "verdict": "reject"}]}
            review["items"][0]["difficulty_recommendation"] = {"from": "medium", "to": "hard", "reason": "r"}
            (d / "s.json").write_text(json.dumps(staged))
            (d / "r.json").write_text(json.dumps(review))
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"):
                acc, out = new_items.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")
                self.assertEqual([q["question_id"] for q in acc], ["Q9001"])
                self.assertEqual(out, [("Q9002", "reject")])
                saved = json.loads((d / "domain_5_scenario_t1.json").read_text())
                self.assertEqual((saved[0]["explanation"], saved[0]["content_review"]["status"]),
                                 ("Edited.", "independent_agent_reviewed"))
                self.assertEqual(json.loads((d / "m.json").read_text())["batches"][0]["installed"], ["Q9001"])
                self.assertEqual(saved[0]["difficulty"], "hard")
                self.assertEqual(json.loads((d / "m.json").read_text())["batches"][0]["relabelled"], [["Q9001", "medium", "hard"]])
                with self.assertRaises(FileExistsError):
                    new_items.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")


class DemandOverrideTests(unittest.TestCase):
    def test_recall_item_installs_only_with_a_reviewer_override_and_is_recorded(self):
        recall = item(prompt="What does the term likelihood mean in risk management?")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "s.json").write_text(json.dumps({"batch": "t2", "target": "domain_5_scenario_x.json", "items": [recall]}))
            with mock.patch.object(new_items, "QDIR", d), mock.patch.object(new_items, "MANIFEST", d / "m.json"):
                (d / "r.json").write_text(json.dumps({"items": [{"question_id": "Q9001", "verdict": "approve"}]}))
                with self.assertRaises(ValueError):
                    new_items.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")
                (d / "r.json").write_text(json.dumps({"items": [{"question_id": "Q9001", "verdict": "approve",
                                                                 "demand_override_ok": True}]}))
                new_items.install(d / "s.json", d / "r.json", baseline_path=d / "baseline.json")
                self.assertEqual(json.loads((d / "m.json").read_text())["batches"][0]["demand_overrides"], ["Q9001"])


class ManifestTests(unittest.TestCase):
    def test_every_installed_batch_is_in_the_bank_and_reviewed(self):
        if not new_items.MANIFEST.exists():
            self.skipTest("no completion batches installed yet")
        bank = {q.question_id: q for q in QUESTIONS}
        for b in json.loads(new_items.MANIFEST.read_text(encoding="utf-8"))["batches"]:
            self.assertTrue((new_items.QDIR / b["file"]).exists(), b["file"])
            for qid in b["installed"]:
                self.assertEqual((bank[qid].content_review or {}).get("status"), "independent_agent_reviewed", qid)
                self.assertEqual(bank[qid].purpose, "assessment")


if __name__ == "__main__":
    unittest.main()
