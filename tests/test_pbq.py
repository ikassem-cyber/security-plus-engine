"""Interactive PBQ framework: validation, deterministic grading, partial credit and exam-mode leakage."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import copy
import json
from pathlib import Path
import unittest

from security_plus_engine import pbq

DATA = Path(__file__).resolve().parents[1] / "src" / "security_plus_engine" / "data"


def concept_objectives():
    result = {}
    for path in (DATA / "curriculum").glob("objective_*.json"):
        module = json.loads(path.read_text(encoding="utf-8"))
        result.update({c["concept_id"]: module["objective_id"] for c in module["concepts"]})
    return result


def reference_response(item):
    """A fully correct submission built from the stored solutions."""
    response = {}
    for task in item["tasks"]:
        kind = task["kind"]
        if kind == "match":
            response[task["task_id"]] = {k: (v[0] if isinstance(v, list) else v) for k, v in task["solution"].items()}
        elif kind in {"multi_select", "order"}:
            response[task["task_id"]] = list(task["solution"])
        elif kind == "numeric":
            response[task["task_id"]] = {f["id"]: f["answer"] for f in task["fields"]}
        else:
            response[task["task_id"]] = copy.deepcopy(task["reference_solution"])
    return response


class BankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pbqs = pbq.load_pbqs()
        cls.by_id = {p["pbq_id"]: p for p in cls.pbqs}
        cls.concepts = concept_objectives()
        inventory = json.loads((DATA / "sy0_701_acronyms.json").read_text(encoding="utf-8"))
        cls.acronyms = {e["entry_id"] for e in inventory["entries"]}

    def test_bank_is_valid_and_mapped(self):
        self.assertGreaterEqual(len(self.pbqs), 7)
        for item in self.pbqs:
            with self.subTest(item["pbq_id"]):
                self.assertEqual(pbq.validate_pbq(item, self.concepts, self.acronyms), [])
                self.assertTrue(item["acronym_ids"], "every prototype maps acronyms")

    def test_every_task_kind_is_exercised(self):
        kinds = {t["kind"] for p in self.pbqs for t in p["tasks"]}
        self.assertEqual(kinds, pbq.TASK_KINDS)

    def test_reference_submission_scores_full_marks(self):
        for item in self.pbqs:
            for partial in (True, False):
                result = pbq.grade(item, reference_response(item), partial_credit=partial)
                self.assertEqual(result["score"], result["max"], item["pbq_id"])
                self.assertTrue(result["complete"])
                self.assertTrue(all(t["status"] == "correct" for t in result["tasks"].values()))

    def test_empty_submission_is_incomplete_and_zero(self):
        for item in self.pbqs:
            for empty in ({}, None, "garbage", {t["task_id"]: None for t in item["tasks"]}):
                result = pbq.grade(item, empty)
                self.assertEqual(result["score"], 0, item["pbq_id"])
                self.assertFalse(result["complete"])

    def test_grading_is_deterministic(self):
        item = self.by_id["PBQ-0002"]
        response = {"T1": ["L02", "L06", "L09"], "T3": ["S2", "S1", "S3", "S5", "S4"]}
        self.assertEqual(pbq.grade(item, response), pbq.grade(item, copy.deepcopy(response)))

    def test_exam_view_leaks_no_solution_material(self):
        def walk(value):
            if isinstance(value, dict):
                for key, inner in value.items():
                    self.assertNotIn(key, pbq.SECRET_KEYS)
                    walk(inner)
            elif isinstance(value, list):
                for inner in value:
                    walk(inner)
        for item in self.pbqs:
            view = pbq.public_view(item)
            walk(view)
            text = json.dumps(view)
            self.assertNotIn(item["debrief"], text)
            for task in item["tasks"]:
                if task["kind"] == "order":
                    shown = [i["id"] for i in next(t for t in view["tasks"] if t["task_id"] == task["task_id"])["items"]]
                    self.assertNotEqual(shown, task["solution"], "order task must not display the solution order")
                    self.assertEqual(sorted(shown), sorted(task["solution"]))
                if task["kind"] == "rule_table":
                    for flow in task["test_flows"]:
                        self.assertNotIn(flow["explanation"], text)
            # The original is never mutated by building a view.
            self.assertIn("debrief", item)


class RuleTableTests(unittest.TestCase):
    def setUp(self):
        self.item = {p["pbq_id"]: p for p in pbq.load_pbqs()}["PBQ-0001"]
        self.task = self.item["tasks"][1]
        self.ref = self.task["reference_solution"]

    def score(self, rules, partial=True):
        return pbq.grade(self.item, {"T2": rules}, partial)["tasks"]["T2"]

    def test_permissive_and_restrictive_extremes_score_zero(self):
        any_rule = {"action": "allow", "source": "any", "destination": "any", "service": "any"}
        self.assertEqual(self.score([any_rule])["score"], 0)
        self.assertEqual(self.score([dict(any_rule, action="deny")])["score"], 0)

    def test_first_match_order_matters(self):
        deny_all = {"action": "deny", "source": "any", "destination": "any", "service": "any"}
        self.assertEqual(self.score(self.ref + [deny_all])["score"], self.task["points"])
        self.assertEqual(self.score([deny_all] + self.ref)["score"], 0)

    def test_equivalent_alternative_rule_sets_get_full_credit(self):
        # Permitted generalization: any source to the public web site over HTTPS.
        alternative = copy.deepcopy(self.ref)
        alternative[0]["source"] = "any"
        self.assertEqual(self.score(alternative)["status"], "correct")
        # Reordering independent rules does not change behavior.
        self.assertEqual(self.score(list(reversed(self.ref)))["status"], "correct")

    def test_one_overbroad_rule_gives_partial_credit_with_feedback(self):
        broad = copy.deepcopy(self.ref)
        broad[4]["destination"] = "any"  # mgmt_lan may SSH anywhere
        result = self.score(broad)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(0 < result["score"] < self.task["points"])
        # PS-04 least-privilege cap: an open forbidden flow caps the task at 50% and adds a visible problem row.
        self.assertEqual(result["score"], pbq.RULE_TABLE_OVERPERMISSIVE_CAP * self.task["points"])
        self.assertIn("Least privilege", result["feedback"][0]["problem"])
        wrong = [f for f in result["feedback"] if "problem" not in f and not f["correct"]]
        self.assertTrue(all(f["expected"] == "deny" and f["matched_rule"] == 5 for f in wrong))
        self.assertEqual(self.score(broad, partial=False)["score"], 0)

    def test_malformed_rules_are_rejected_not_crashing(self):
        cases = [[{"action": "permit", "source": "internet", "destination": "web_server", "service": "https"}],
                 [{"action": "allow"}], ["not a rule"], "rules", self.ref * 2]
        for rules in cases:
            result = self.score(rules)
            self.assertEqual(result["score"], 0)
            self.assertIn("problem", result["feedback"][0])

    def test_validator_rejects_undetectable_overbroad_rules(self):
        broken = copy.deepcopy(self.item)
        # F40+ and the last 7 critical pairs come from the 2026-11-08 extension (tools/apply_pbq0001_extension.py), which
        # also covers this widening; strip them so the validator is exercised on the original flows as before.
        task = broken["tasks"][1]
        task["test_flows"] = [f for f in task["test_flows"] if f["id"] not in {"F24", "F18"} and int(f["id"][1:]) < 40]
        task["critical_pairs"] = task["critical_pairs"][:-7]
        self.assertTrue(any("widening rule 5 destination" in e for e in pbq.validate_pbq(broken)))

    def test_validator_rejects_reference_that_fails_flows(self):
        broken = copy.deepcopy(self.item)
        broken["tasks"][1]["reference_solution"] = broken["tasks"][1]["reference_solution"][:-1]
        self.assertIn("reference_solution does not pass every test flow",
                      " ".join(pbq.validate_pbq(broken)))


class OtherTaskKindTests(unittest.TestCase):
    def setUp(self):
        self.by_id = {p["pbq_id"]: p for p in pbq.load_pbqs()}

    def task_result(self, pbq_id, task_id, response, partial=True):
        return pbq.grade(self.by_id[pbq_id], {task_id: response}, partial)["tasks"][task_id]

    def test_multi_select_is_chance_corrected(self):
        everything = [f"L{n:02d}" for n in range(1, 11)]
        self.assertEqual(self.task_result("PBQ-0002", "T1", everything)["score"], 0)
        one_missed = ["L01", "L02", "L03", "L04", "L05", "L06"]
        partial = self.task_result("PBQ-0002", "T1", one_missed)
        self.assertEqual(partial["status"], "partial")
        self.assertAlmostEqual(partial["score"], 4 * 6 / 7, places=3)
        # Duplicates count once; unknown IDs are wrong selections.
        dup = self.task_result("PBQ-0002", "T1", ["L01"] * 5 + ["ZZZ"])
        self.assertLess(dup["score"], self.task_result("PBQ-0002", "T1", ["L01"])["score"])

    def test_select_count_blocks_over_selection(self):
        result = self.task_result("PBQ-0001", "T1", ["R1", "R3", "R4"])
        self.assertEqual(result["score"], 0)
        self.assertIn("More than 2", result["note"])
        self.assertEqual(self.task_result("PBQ-0001", "T1", ["R1"])["status"], "partial")

    def test_order_partial_credit(self):
        solution = ["S1", "S2", "S3", "S4", "S5"]
        self.assertEqual(self.task_result("PBQ-0002", "T3", solution)["status"], "correct")
        self.assertEqual(self.task_result("PBQ-0002", "T3", list(reversed(solution)))["score"], 0)
        swap = self.task_result("PBQ-0002", "T3", ["S2", "S1", "S3", "S4", "S5"])
        self.assertAlmostEqual(swap["score"], 3 * 0.8)
        self.assertEqual(self.task_result("PBQ-0002", "T3", ["S1", "S2"])["status"], "incomplete")
        self.assertEqual(self.task_result("PBQ-0002", "T3", solution + ["S1"])["status"], "incomplete")

    # Fixture data update (W-APPLY, B-13): the reviewed PBQ-0006 replacement (pbq-improve-r1, re-targeted to 2.3) has
    # no numeric task, so the pre-replacement PBQ-0006 T1 (SLE/ALE) is frozen here verbatim; assertions unchanged.
    OLD_PBQ_0006_T1 = {"task_id": "T1", "kind": "numeric", "points": 4, "prompt": "Calculate the following values.", "fields": [{"id": "sle", "label": "Single loss expectancy (SLE)", "unit": "$", "answer": 120000, "tolerance": 0, "explanation": "SLE = asset value x exposure factor = $400,000 x 0.30 = $120,000."}, {"id": "ale", "label": "Annualized loss expectancy (ALE) today", "unit": "$", "answer": 60000, "tolerance": 0, "explanation": "ARO = 1 / 2 years = 0.5. ALE = SLE x ARO = $120,000 x 0.5 = $60,000."}, {"id": "ale2", "label": "ALE with the managed detection service", "unit": "$", "answer": 12000, "tolerance": 0, "explanation": "New ARO = 1 / 10 = 0.1. ALE = $120,000 x 0.1 = $12,000."}, {"id": "net", "label": "Net annual benefit of the service (ALE reduction minus annual cost)", "unit": "$", "answer": 3000, "tolerance": 0, "explanation": "($60,000 - $12,000) - $45,000 = $3,000 per year, a small positive return. Qualitative factors (reputation, recovery effort) may still matter."}]}

    def numeric_fixture(self):
        item = copy.deepcopy(self.by_id["PBQ-0019"])
        item["pbq_id"], item["tasks"] = "PBQ-0006-OLD", [copy.deepcopy(self.OLD_PBQ_0006_T1)]
        self.by_id["PBQ-0006-OLD"] = item

    def test_numeric_parsing_tolerance_and_types(self):
        self.numeric_fixture()
        answers = {"sle": "$120,000", "ale": "60000", "ale2": 12000.0, "net": " 3,000 "}
        self.assertEqual(self.task_result("PBQ-0006-OLD", "T1", answers)["status"], "correct")
        wrong = self.task_result("PBQ-0006-OLD", "T1", dict(answers, net="93000"))
        self.assertEqual(wrong["status"], "partial")
        self.assertAlmostEqual(wrong["score"], 3.0)
        missing = self.task_result("PBQ-0006-OLD", "T1", {"sle": 120000, "ale": True, "ale2": "twelve"})
        self.assertEqual(missing["status"], "incomplete")
        self.assertAlmostEqual(missing["score"], 1.0)

    def test_match_accepts_lists_of_answers_and_rejects_unknown_choices(self):
        item = copy.deepcopy(self.by_id["PBQ-0003"])
        item["tasks"][0]["solution"]["ldap"] = ["ldaps", "ssh"]  # pretend two answers are acceptable
        result = pbq.grade(item, {"T1": {"ldap": "ssh", "telnet": "nonsense"}})["tasks"]["T1"]
        self.assertEqual(result["status"], "incomplete")
        self.assertAlmostEqual(result["score"], 1.0)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.item = copy.deepcopy(pbq.load_pbqs()[2])  # PBQ-0003

    def test_detects_schema_problems(self):
        checks = [
            (lambda p: p["tasks"][0]["explanations"].pop("ftp"), "every item needs an explanation"),
            (lambda p: p["tasks"][0]["solution"].update(ftp="nope"), "unknown choice"),
            (lambda p: p["tasks"][1].update(solution=[c["id"] for c in p["tasks"][1]["choices"]]), "cannot be every choice"),
            (lambda p: p.update(difficulty="easy"), "medium or hard"),
            (lambda p: p.pop("debrief"), "debrief"),
            (lambda p: p.update(content_review={"status": "agent_draft", "independently_verified": True}), "content_review"),
            (lambda p: p["tasks"][0].update(kind="drag"), "unknown task kind"),
        ]
        for mutate, message in checks:
            broken = copy.deepcopy(self.item)
            mutate(broken)
            self.assertIn(message, " ".join(pbq.validate_pbq(broken)), message)

    def test_detects_mapping_problems(self):
        errors = pbq.validate_pbq(self.item, {"4.5-C01": "4.5"}, {"ACR-275"})
        self.assertTrue(any("unknown concept" in e for e in errors))
        self.assertTrue(any("unknown acronym" in e for e in errors))
        errors = pbq.validate_pbq(self.item, {c: "9.9" for c in self.item["concept_ids"]})
        self.assertTrue(any("belongs to objective 9.9" in e for e in errors))

    def test_duplicate_ids_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.json").write_text(json.dumps([self.item, self.item]), encoding="utf-8")
            with self.assertRaises(ValueError):
                pbq.load_pbqs(Path(tmp))


class AttemptRecordTests(unittest.TestCase):
    def test_attempt_record_is_separate_and_complete(self):
        item = pbq.load_pbqs()[0]
        result = pbq.grade(item, {"T1": ["R1", "R3"]})
        record = pbq.create_pbq_attempt(item, result, "unsure", timestamp="2026-11-07T00:00:00+00:00")
        self.assertEqual(record["record_type"], "pbq_attempt")
        self.assertEqual(record["task_scores"]["T1"], [2, 2, "correct"])
        self.assertEqual(record["task_scores"]["T2"][2], "incomplete")
        self.assertNotIn("question_id", record, "must not look like an MCQ attempt")
        with self.assertRaises(ValueError):
            pbq.create_pbq_attempt(item, result, "very sure")
        with self.assertRaises(ValueError):
            pbq.create_pbq_attempt(item, result, None, mode="exam")
        self.assertNotEqual(pbq.PBQ_HISTORY_PATH.name, "study_history.json")


if __name__ == "__main__":
    unittest.main()
