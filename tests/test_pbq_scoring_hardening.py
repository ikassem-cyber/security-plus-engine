"""PBQ scoring audit 2026-11-08 (docs/completion/final-run/review-pbq-scoring.md): PS-01..PS-03 malformed input never
raises and scores 0 for that item; PS-04/05/06/08/10/18 the rule-table least-privilege cap."""
import copy
import math
import unittest

from security_plus_engine import pbq

ITEMS = {p["pbq_id"]: p for p in pbq.load_pbqs()}
JUNK = [None, 5, 2.5, float("nan"), float("inf"), True, [1], {}, {"a": 1}, ["x"], "x" * 1_000_000, 10 ** 400, "nan"]
NOT_A_NUMBER = [None, float("nan"), float("inf"), True, [1], {}, {"a": 1}, ["x"], "x" * 1_000_000, 10 ** 400,
                -(10 ** 400), "nan", "1e400"]


def tasks_of(kind):
    return [(p, t) for p in ITEMS.values() for t in p["tasks"] if t["kind"] == kind]


def reference(task):
    return {"multi_select": task.get("solution"), "order": task.get("solution"),
            "rule_table": task.get("reference_solution"),
            "numeric": {f["id"]: f["answer"] for f in task.get("fields", [])},
            "match": task.get("solution")}[task["kind"]]


class MalformedResponseTests(unittest.TestCase):
    def grade(self, item, task, response, partial=True):
        return pbq.grade(item, {task["task_id"]: response}, partial)["tasks"][task["task_id"]]

    def test_multi_select_junk_entries_never_raise_and_cost_credit(self):  # PS-01
        for item, task in tasks_of("multi_select"):
            ref = list(task["solution"])
            for junk in JUNK:
                with self.subTest(item["pbq_id"], task=task["task_id"], junk=repr(junk)[:20]):
                    self.assertEqual(self.grade(item, task, [junk])["score"], 0)
                    mixed = self.grade(item, task, ref + [junk])
                    self.assertLess(mixed["score"], task["points"])  # a junk entry is a wrong selection
                    self.assertEqual(self.grade(item, task, ref + [junk], partial=False)["score"], 0)

    def test_order_junk_entries_never_raise_and_score_zero(self):  # PS-02
        for item, task in tasks_of("order"):
            ref = list(task["solution"])
            for junk in JUNK:
                for response in ([junk], ref + [junk], [junk] + ref[1:], [1, "a"]):
                    with self.subTest(item["pbq_id"], task=task["task_id"], junk=repr(junk)[:20]):
                        result = self.grade(item, task, response)
                        self.assertEqual(result["score"], 0)
                        self.assertEqual(result["status"], "incomplete")

    def test_numeric_invalid_values_score_zero_for_that_field_only(self):  # PS-03
        for item, task in tasks_of("numeric"):
            ref = reference(task)
            first = task["fields"][0]["id"]
            for junk in NOT_A_NUMBER:
                with self.subTest(item["pbq_id"], task=task["task_id"], junk=repr(junk)[:20]):
                    result = self.grade(item, task, dict(ref, **{first: junk}))
                    n = len(task["fields"])
                    self.assertAlmostEqual(result["score"], round(task["points"] * (n - 1) / n, 4), places=4)
                    row = next(r for r in result["feedback"] if r["item"] == first)
                    self.assertFalse(row["correct"])

    def test_huge_int_is_invalid_not_overflow(self):  # PS-03 auditor example
        self.assertIsNone(pbq._number(10 ** 400))
        self.assertIsNone(pbq._number(-(10 ** 400)))
        self.assertEqual(pbq._number(10 ** 6), 1e6)

    def test_auditor_examples(self):
        self.assertEqual(pbq.grade(ITEMS["PBQ-0063"], {"T3": ["n1", ["n4"]]})["tasks"]["T3"]["score"], 0)
        self.assertEqual(pbq.grade(ITEMS["PBQ-0069"], {"T3": ["s1", None, "s3", "s4", "s5", "s6"]})["score"], 0)
        self.assertEqual(pbq.grade(ITEMS["PBQ-0075"], {"T1": {"c1_click": 10 ** 400}})["tasks"]["T1"]["score"], 0)

    def test_junk_whole_task_responses_never_raise(self):
        for item in ITEMS.values():
            for task in item["tasks"]:
                for junk in JUNK:
                    with self.subTest(item["pbq_id"], task=task["task_id"], junk=repr(junk)[:20]):
                        self.assertEqual(self.grade(item, task, junk)["score"], 0)


class RuleTableLeastPrivilegeCapTests(unittest.TestCase):
    CAP = 0.5  # the documented policy value; test_cap_constant_is_below_pbq_mastery_fraction checks the engine's

    def score(self, pbq_id, task_id, rules, partial=True):
        return pbq.grade(ITEMS[pbq_id], {task_id: rules}, partial)["tasks"][task_id]

    def test_cap_constant_is_below_pbq_mastery_fraction(self):
        self.assertEqual(pbq.RULE_TABLE_OVERPERMISSIVE_CAP, self.CAP)
        self.assertLess(pbq.RULE_TABLE_OVERPERMISSIVE_CAP, 0.8)

    def test_auditor_pair_wide_any_rules_are_capped(self):  # PS-05, PS-06, PS-08, PS-10 (were 88-95%)
        cases = {("PBQ-0001", "T2"): [("user_lan", "db_server"), ("web_server", "internet"),
                                      ("mgmt_lan", "internet"), ("db_server", "mail_relay")],
                 ("PBQ-0013", "T2"): [("dmz", "internet"), ("mgmt", "internal")],
                 ("PBQ-0034", "T2"): [("staff", "internet"), ("voip", "staff")],
                 ("PBQ-0067", "T2"): [("resolver", "internet"), ("staff", "iot")]}
        for (pid, tid), pairs in cases.items():
            task = next(t for t in ITEMS[pid]["tasks"] if t["task_id"] == tid)
            for src, dst in pairs:
                rules = [{"action": "allow", "source": src, "destination": dst, "service": "any"}]
                rules += task["reference_solution"]
                with self.subTest(pid, rule=f"{src}->{dst}"):
                    result = self.score(pid, tid, rules)
                    self.assertEqual(result["score"], self.CAP * task["points"])
                    self.assertEqual(result["status"], "partial")
                    self.assertIn("Least privilege", result["note"])
                    self.assertTrue(any("Least privilege" in r.get("problem", "") for r in result["feedback"]))
                    self.assertEqual(self.score(pid, tid, rules, partial=False)["score"], 0)

    def test_every_single_extra_allow_on_every_rule_table_is_capped_or_zero(self):
        for item, task in tasks_of("rule_table"):
            ref = task["reference_solution"]
            cols = task["columns"]
            permitted = {tuple(x) for x in task.get("permitted_extra_allows", [])}
            for s in (x for x in cols["source"] if x != "any"):
                for d in (x for x in cols["destination"] if x != "any"):
                    for v in (x for x in cols["service"] if x != "any"):
                        flow = {"source": s, "destination": d, "service": v}
                        if s == d or (s, d, v) in permitted or pbq.evaluate_flow(task, ref, flow)[0] == "allow":
                            continue
                        rules = [{"action": "allow", **flow}] + ref
                        if len(rules) > task["max_rules"]:
                            continue
                        result = self.score(item["pbq_id"], task["task_id"], rules)
                        with self.subTest(item["pbq_id"], flow=(s, d, v)):
                            self.assertLessEqual(result["score"], self.CAP * task["points"])

    def test_reference_and_permitted_extras_keep_full_marks(self):
        for item, task in tasks_of("rule_table"):
            ref = task["reference_solution"]
            for partial in (True, False):
                self.assertEqual(self.score(item["pbq_id"], task["task_id"], ref, partial)["score"], task["points"])
            for s, d, v in task.get("permitted_extra_allows", []):
                rules = [{"action": "allow", "source": s, "destination": d, "service": v}] + ref
                if len(rules) <= task["max_rules"]:
                    with self.subTest(item["pbq_id"], permitted=(s, d, v)):
                        self.assertEqual(self.score(item["pbq_id"], task["task_id"], rules)["score"], task["points"])

    def test_missing_required_allow_keeps_existing_partial_credit(self):
        task = ITEMS["PBQ-0001"]["tasks"][1]
        result = self.score("PBQ-0001", "T2", task["reference_solution"][1:])
        self.assertAlmostEqual(result["score"], 8 * 6 / 7, places=3)  # allow pass rate 6/7, no forbidden flow open
        self.assertNotIn("note", result)

    def test_overpermissive_and_missing_allow_never_exceeds_cap(self):
        task = ITEMS["PBQ-0001"]["tasks"][1]
        rules = [{"action": "allow", "source": "user_lan", "destination": "db_server", "service": "any"}]
        rules += task["reference_solution"][1:]
        result = self.score("PBQ-0001", "T2", rules)
        self.assertGreater(result["score"], 0)
        self.assertLessEqual(result["score"], self.CAP * task["points"])

    def test_critical_pair_still_zeroes_the_task(self):
        task = copy.deepcopy(ITEMS["PBQ-0001"]["tasks"][1])
        src, dst = task["critical_pairs"][0]
        rules = [{"action": "allow", "source": src, "destination": dst, "service": "any"}] + task["reference_solution"]
        self.assertEqual(self.score("PBQ-0001", "T2", rules)["score"], 0)

    def test_extra_allow_gate_still_clean_on_every_live_rule_table(self):
        for item, task in tasks_of("rule_table"):
            with self.subTest(item["pbq_id"]):
                self.assertEqual(pbq.extra_allow_probe_status(task), "probed")
                self.assertEqual(pbq.undetected_extra_allows(task, strict=True), [])


if __name__ == "__main__":
    unittest.main()
