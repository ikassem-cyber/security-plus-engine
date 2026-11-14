"""FL-11a (2026-11-12; Codex advisory ADVP-06, ADVP1-01, ADVP2-01): order tasks may declare MANDATORY PREREQUISITES.

Pairwise (Kendall-style) order credit gave 86-90% of a task to an order that breaks a step the scenario makes
mandatory (for example shutting a host down before capturing RAM, PBQ-0024 T1). An order task may now declare
`must_precede` pairs [a, b] ("a must come before b") with a learner-visible `prerequisite_rule`; a submission that
reverses any declared pair scores 0 for the task, says which prerequisite it broke, and gives no subitem credit.
Other ordering errors keep their partial credit. A task without `must_precede` is graded exactly as before."""
import copy
import unittest

from security_plus_engine import exam_cli, pbq

ITEMS = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]


def base_pbq(**task_extra):
    item = copy.deepcopy(next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0024"))
    task = next(t for t in item["tasks"] if t["task_id"] == "T1")
    for key in ("must_precede", "prerequisite_rule"):  # ADV4-04: a pre-feature fixture, whatever the live bank says
        task.pop(key, None)
    assert task["kind"] == "order" and task["solution"] == ITEMS
    task.update(task_extra)
    return item, task


RULE = "Capture volatile memory (S2) before the host is shut down (S3): reversing them destroys the evidence."


def reference_responses(item):
    """Every task answered with its reference solution (graded per task, so other tasks do not matter)."""
    out = {}
    for t in item["tasks"]:
        if t["kind"] == "order":
            out[t["task_id"]] = list(t["solution"])
    return out


class ValidationTests(unittest.TestCase):
    def errors(self, **extra):
        item, task = base_pbq(**extra)
        return pbq._validate_order(task)

    def test_valid_declaration(self):
        self.assertEqual(self.errors(must_precede=[["S2", "S3"]], prerequisite_rule=RULE), [])

    def test_unknown_or_repeated_item_rejected(self):
        self.assertTrue(self.errors(must_precede=[["S2", "S9"]], prerequisite_rule=RULE))
        self.assertTrue(self.errors(must_precede=[["S2", "S2"]], prerequisite_rule=RULE))
        self.assertTrue(self.errors(must_precede=[["S2"]], prerequisite_rule=RULE))
        self.assertTrue(self.errors(must_precede="S2<S3", prerequisite_rule=RULE))
        self.assertTrue(self.errors(must_precede=[], prerequisite_rule=RULE))

    def test_reference_must_satisfy_every_prerequisite(self):
        self.assertTrue(self.errors(must_precede=[["S3", "S2"]], prerequisite_rule=RULE))

    def test_rule_text_is_required_and_visible(self):
        self.assertTrue(self.errors(must_precede=[["S2", "S3"]]))
        self.assertTrue(self.errors(must_precede=[["S2", "S3"]], prerequisite_rule="  "))
        item, _ = base_pbq(must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        public = next(t for t in pbq.public_view(item, seed="x")["tasks"] if t["task_id"] == "T1")
        self.assertNotIn("must_precede", public, "the pairs are grading data (they reveal part of the order)")
        self.assertEqual(public["prerequisite_rule"], RULE)

    def test_whole_pbq_validates(self):
        item, _ = base_pbq(must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        self.assertEqual(pbq.validate_pbq(item), [])


class GradingTests(unittest.TestCase):
    def grade_t1(self, order, partial=True, **extra):
        item, _ = base_pbq(**extra)
        return item, pbq.grade(item, {"T1": order}, partial_credit=partial)["tasks"]["T1"]

    def test_reference_scores_full_marks(self):
        _, res = self.grade_t1(list(ITEMS), must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        self.assertEqual((res["score"], res["status"]), (res["max"], "correct"))

    def test_breaking_a_prerequisite_scores_zero_and_says_why(self):
        bad = ["S1", "S3", "S2", "S4", "S5", "S6", "S7"]  # Codex probe: shutdown before RAM capture
        _, before = self.grade_t1(bad)
        self.assertGreater(before["score"], 0.85 * before["max"], "the defect: ~90% credit without the declaration")
        for partial in (True, False):
            item, res = self.grade_t1(bad, partial, must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
            self.assertEqual(res["score"], 0, partial)
            self.assertEqual(res["status"], "incorrect")
            self.assertIn("Prerequisite broken", res["note"])
            self.assertIn(RULE, res["note"])
            self.assertEqual(res["feedback"][0].get("problem"), res["note"])
            self.assertTrue(any("solution" in f for f in res["feedback"]), "the reference order is still shown")

    def test_other_ordering_errors_keep_partial_credit(self):
        swapped_late = ["S1", "S2", "S3", "S4", "S6", "S5", "S7"]
        _, without = self.grade_t1(swapped_late)
        _, with_rule = self.grade_t1(swapped_late, must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        self.assertEqual(with_rule["score"], without["score"])
        self.assertGreater(with_rule["score"], 0)

    def test_incomplete_order_unchanged(self):
        _, without = self.grade_t1(["S1", "S2"])
        _, with_rule = self.grade_t1(["S1", "S2"], must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        self.assertEqual(with_rule, without)

    def test_broken_prerequisite_gives_no_subitem_credit(self):
        bad = ["S1", "S3", "S2", "S4", "S5", "S6", "S7"]  # S1 and S4..S7 sit at their reference positions
        item, _ = base_pbq(must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        result = pbq.grade(item, {"T1": bad})
        row = pbq.subitem_results(item, result)["T1"]
        self.assertFalse(any(row.values()), row)
        plain, _ = base_pbq()
        row = pbq.subitem_results(plain, pbq.grade(plain, {"T1": bad}))["T1"]
        self.assertTrue(row["S1"] and row["S7"], "without a declaration, correctly placed steps still count")

    def test_live_declarations_were_installed_with_a_recorded_revision(self):
        """ADV4-04: a live task declares must_precede / required_endpoint only if its PBQ reached its current version
        through tools/replace_pbq.py (a recorded, invalidating revision row ending at the current fingerprint)."""
        from security_plus_engine import evidence
        rows = evidence.load_content_revisions()
        declared = 0
        for item in pbq.load_pbqs():
            if any("must_precede" in t or "required_endpoint" in t for t in item["tasks"]):
                declared += 1
                fps = evidence.pbq_fingerprints(item)
                self.assertTrue(any(r.get("tool") == "replace_pbq" and r.get("fingerprint_after") in fps
                                    and r.get("invalidates_prior_evidence") for r in rows.get(item["pbq_id"], ())),
                                item["pbq_id"])
        self.assertGreaterEqual(declared, 1)


class DisplayTests(unittest.TestCase):
    def test_cli_shows_the_prerequisite_before_the_answer(self):
        item, _ = base_pbq(must_precede=[["S2", "S3"]], prerequisite_rule=RULE)
        public = next(t for t in pbq.public_view(item, seed="x")["tasks"] if t["task_id"] == "T1")
        lines = []
        exam_cli.collect_task(public, lambda prompt: "", lines.append)
        self.assertTrue(any(RULE in line for line in lines), lines)

    def test_web_shows_the_prerequisite_before_the_answer(self):
        from pathlib import Path
        src = (Path(pbq.__file__).with_name("web_app.py")).read_text(encoding="utf-8")
        self.assertIn('task.get("prerequisite_rule")', src)


if __name__ == "__main__":
    unittest.main()


class RequiredEndpointTests(unittest.TestCase):
    """FL-11a (Codex ADVP-12, PBQ-0065): a host-firewall rule table may declare `required_endpoint`; a submitted rule
    naming that host as neither source nor destination is a structural error (the task scores 0 and says why)."""

    def task(self, **extra):
        item = copy.deepcopy(next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0065"))
        t = item["tasks"][0]
        t.pop("required_endpoint", None)  # ADV4-04: a pre-feature fixture (the live PBQ-0065 now declares it)
        t.update(extra)
        return item, t

    def test_validation(self):
        _, t = self.task(required_endpoint="cat01")
        self.assertEqual(pbq._validate_rules(t) if hasattr(pbq, "_validate_rules") else pbq._VALIDATORS["rule_table"](t), [])
        for bad in ("any", "db_srv_x", 7, ""):
            _, t = self.task(required_endpoint=bad)
            self.assertTrue(pbq._VALIDATORS["rule_table"](t), bad)
        _, t = self.task(required_endpoint="internet")  # the reference itself has rules not naming it
        self.assertTrue(pbq._VALIDATORS["rule_table"](t))

    def test_a_rule_not_naming_the_host_fails_the_task(self):
        ref = self.task()[1]["reference_solution"]
        probe = [{"action": "deny", "source": "internet", "destination": "db_srv", "service": "postgres"}] + ref
        item, _ = self.task()
        self.assertEqual(pbq.grade(item, {"T1": probe})["tasks"]["T1"]["status"], "correct", "the defect")
        item, _ = self.task(required_endpoint="cat01")
        res = pbq.grade(item, {"T1": probe})["tasks"]["T1"]
        self.assertEqual(res["score"], 0)
        self.assertTrue(any("cat01" in f.get("problem", "") for f in res["feedback"]), res["feedback"])
        self.assertEqual(pbq.grade(item, {"T1": ref})["tasks"]["T1"]["status"], "correct")
        any_src = [{"action": "allow", "source": "any", "destination": "cat01", "service": "https"}] + ref[1:]
        self.assertNotEqual(pbq.grade(item, {"T1": any_src})["tasks"]["T1"]["feedback"][0].get("problem", "")[:5],
                            "rule ", "naming the host as destination is enough")
