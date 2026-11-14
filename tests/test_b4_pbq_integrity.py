"""Phase 3 B4 — PBQ integrity (audit M4, M5, L2; G3 mapping omissions)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import unittest

from security_plus_engine import mastery, pbq

PBQS = {p["pbq_id"]: p for p in pbq.load_pbqs()}


def first(accepted):
    return accepted[0] if isinstance(accepted, list) else accepted


def reference(p):
    out = {}
    for t in p["tasks"]:
        k = t["kind"]
        out[t["task_id"]] = (t["reference_solution"] if k == "rule_table"
                             # a match item may accept several choices (e.g. PBQ-0038 N4): a learner submits one
                             else {i: first(v) for i, v in t["solution"].items()} if k == "match"
                             else t["solution"] if k != "numeric"
                             else {f["id"]: str(f["answer"]) for f in t["fields"]})
    return out


class OrderCueTests(unittest.TestCase):
    SEEDS = [str(s) for s in range(300)]

    def test_match_answers_do_not_follow_item_order(self):
        """Audit M4: in 7 of 10 match tasks the correct choices appeared in item order."""
        mono = total = 0
        for seed in self.SEEDS:
            for p in PBQS.values():
                view = pbq.public_view(p, seed=seed)
                for t, vt in zip(p["tasks"], view["tasks"]):
                    if t["kind"] == "match" and len(t["items"]) >= 3:
                        pos = {c["id"]: i for i, c in enumerate(vt["choices"])}
                        seq = [pos[first(t["solution"][it["id"]])] for it in vt["items"]]
                        total += 1
                        mono += all(a < b for a, b in zip(seq, seq[1:]))
        self.assertLess(mono / total, 0.17, "no more than chance (1/6 for three items)")

    def test_multi_select_answers_are_not_clustered_at_the_top(self):
        hits = total = 0
        for seed in self.SEEDS:
            for p in PBQS.values():
                for t, vt in zip(p["tasks"], pbq.public_view(p, seed=seed)["tasks"]):
                    if t["kind"] == "multi_select":
                        total += 1
                        hits += {c["id"] for c in vt["choices"][:len(t["solution"])]} == set(t["solution"])
        self.assertLess(hits / total, 0.15)

    def test_order_tasks_show_items_in_place_at_chance_rate(self):
        """Never the solution order; each item sits in its correct slot at about the 1/n chance rate — neither more
        (a cue) nor much less (the reverse cue a "few pre-placed" rule created; B4 review)."""
        for p in PBQS.values():
            for t in (t for t in p["tasks"] if t["kind"] == "order"):
                n, fixed = len(t["solution"]), 0
                for seed in self.SEEDS:
                    ids = [i["id"] for i in next(v for v in pbq.public_view(p, seed=seed)["tasks"]
                                                 if v["task_id"] == t["task_id"])["items"]]
                    self.assertNotEqual(ids, t["solution"])
                    fixed += sum(a == b for a, b in zip(ids, t["solution"]))
                rate = fixed / (n * len(self.SEEDS))
                self.assertTrue(0.6 / n < rate < 1.4 / n, (p["pbq_id"], t["task_id"], rate))

    def test_layout_is_stable_per_attempt_and_varies_between_attempts(self):
        p = PBQS["PBQ-0003"]
        self.assertEqual(pbq.public_view(p, seed="a1"), pbq.public_view(p, seed="a1"))
        self.assertNotEqual([pbq.public_view(p, seed=str(s))["tasks"][0]["choices"] for s in range(5)].count(
            pbq.public_view(p, seed="0")["tasks"][0]["choices"]), 5)

    def test_shuffling_never_changes_the_grade(self):
        for p in PBQS.values():
            for seed in ("x", "y"):
                pbq.public_view(p, seed=seed)
            self.assertEqual(pbq.grade(p, reference(p))["fraction"], 1.0, p["pbq_id"])

    def test_no_secret_or_hint_keys_in_public_view(self):
        """Audit L2: PBQ-0001's public view carried permitted_generalizations (describes the reference rules)."""
        def keys(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    yield k
                    yield from keys(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from keys(v)
        for p in PBQS.values():
            found = set(keys(pbq.public_view(p, seed="s"))) & (pbq.SECRET_KEYS | {"critical"})
            self.assertEqual(found, set(), p["pbq_id"])


class RuleGradingTests(unittest.TestCase):
    T = next(t for t in PBQS["PBQ-0001"]["tasks"] if t["kind"] == "rule_table")

    def grade(self, rules):
        return pbq.grade(PBQS["PBQ-0001"], {"T2": rules})["tasks"]["T2"]

    def test_over_permissive_rule_base_scores_zero(self):
        """Audit M5: this rule base scored 4.86/8 (61%) while letting the internet reach the mail server."""
        sql = [r for r in self.T["reference_solution"] if r["service"] == "sql"]
        bad = [{"action": "allow", "source": "any", "destination": "any", "service": "https"},
               {"action": "allow", "source": "any", "destination": "any", "service": "smtp"},
               {"action": "allow", "source": "mgmt_lan", "destination": "any", "service": "ssh"}] + sql
        result = self.grade(bad)
        self.assertEqual(result["score"], 0)
        self.assertIn("Critical security failure", result["note"])

    def test_each_critical_flow_alone_fails_the_task(self):
        for flow in [f for f in self.T["test_flows"] if f.get("critical")]:
            with self.subTest(flow=flow["id"]):
                rules = [{"action": "allow", **{k: flow[k] for k in ("source", "destination", "service")}}] \
                    + self.T["reference_solution"]
                self.assertEqual(self.grade(rules)["score"], 0)

    def test_single_extra_exposure_rule_scores_zero(self):
        """B4 review D1: one extra rule in front of the reference solution still scored 8/8."""
        extras = ["allow internet mgmt_lan any", "allow internet user_lan any", "allow internet db_server rdp",
                  "allow internet db_server ssh", "allow internet mail_server ssh", "allow internet mail_server https",
                  "allow internet web_server rdp", "allow web_server mgmt_lan any", "allow mail_relay mgmt_lan any",
                  "allow any mgmt_lan rdp", "allow internet mail_relay ssh",
                  # combined review B1/B2
                  "allow internet mail_relay rdp", "allow web_server db_server rdp", "allow web_server db_server ssh",
                  "allow mail_server internet any", "allow db_server internet any"]
        for line in extras:
            with self.subTest(rule=line):
                a, s, d, v = line.split()
                rules = [{"action": a, "source": s, "destination": d, "service": v}] + self.T["reference_solution"]
                self.assertEqual(self.grade(rules)["score"], 0)
        broad = [{"action": "deny", "source": "internet", "destination": "mail_server", "service": "any"},
                 {"action": "allow", "source": "internet", "destination": "any", "service": "smtp"}] \
            + self.T["reference_solution"]
        self.assertEqual(self.grade(broad)["score"], 0, "deny-then-broad-allow still opens internal hosts on smtp")

    def test_critical_rule_is_disclosed_before_submission(self):
        view = next(t for t in pbq.public_view(PBQS["PBQ-0001"], seed="s")["tasks"] if t["kind"] == "rule_table")
        self.assertIn("scores 0", view["critical_rule"])
        self.assertIn("screened-subnet", view["critical_rule"])

    def test_pbq_0002_labels_do_not_reveal_t1(self):
        """B4 review C1: T2 labels listed the exact log lines that answer T1."""
        t2 = next(t for t in PBQS["PBQ-0002"]["tasks"] if t["task_id"] == "T2")
        self.assertFalse(any("L0" in i["label"] for i in t2["items"]))

    def test_order_feedback_uses_labels(self):
        p = PBQS["PBQ-0002"]
        t3 = next(t for t in p["tasks"] if t["kind"] == "order")
        feedback = pbq.grade(p, {"T3": list(reversed(t3["solution"]))})["tasks"]["T3"]["feedback"]
        # FL-11a (2026-11-13): PBQ-0002 T3 now declares must_precede; a reversed order breaks it, so feedback[0] is
        # the "Prerequisite broken" row (by design) and the reference-order row follows it.
        row = next(f for f in feedback if "solution_labels" in f)
        self.assertTrue(row["solution_labels"][0].startswith("Confirm the alert"))

    def test_reference_full_marks_and_honest_partial_credit_kept(self):
        self.assertEqual(self.grade(self.T["reference_solution"])["score"], self.T["points"])
        partial = self.grade(self.T["reference_solution"][:-1])  # forgot the SQL rule: no critical breach
        self.assertTrue(0 < partial["score"] < self.T["points"])

    def test_critical_flows_must_be_expected_deny(self):
        allow_flow = next(f for f in self.T["test_flows"] if f["expected"] == "allow")
        broken = {**self.T, "test_flows": [dict(f, critical=True) if f is allow_flow else f for f in self.T["test_flows"]]}
        self.assertTrue(any("critical flow" in e for e in pbq._validate_rules(broken)))


class MappingTests(unittest.TestCase):
    def test_audit_mapping_omissions_are_linked(self):
        subskills = mastery.load_subskills()
        self.assertIn("2.5-C11", PBQS["PBQ-0001"]["concept_ids"])
        self.assertIn("2.5-C11", subskills["PBQ-0001"]["T2"])
        self.assertIn("4.3-C18", PBQS["PBQ-0007"]["concept_ids"])
        self.assertIn("4.3-C18", subskills["PBQ-0007"]["T1"])


if __name__ == "__main__":
    unittest.main()
