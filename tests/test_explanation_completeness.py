"""Overnight 2026-11-12 (owner priority: "each question explains the correct answer and why every incorrect option is
wrong or less appropriate"). The loader accepts an item WITHOUT option_explanations (question_bank.py:200 checks
them only when present); this bank-wide guard makes their presence a requirement so a future content change cannot
silently drop them. Structural check only: it proves an explanation exists for every option, not that it is right
(content accuracy is AI-agent reviewed, not SME verified; docs/completion/limitations.md)."""
import re
import unittest

from security_plus_engine.main import QUESTIONS
from security_plus_engine import pbq as pbq_engine


class McqExplanationCompletenessTests(unittest.TestCase):
    def test_every_question_has_an_overall_explanation(self):
        missing = [q.question_id for q in QUESTIONS if not (q.explanation or "").strip()]
        self.assertEqual(missing, [])

    def test_every_option_has_its_own_nonempty_explanation(self):
        bad = [q.question_id for q in QUESTIONS
               if len(q.option_explanations) != len(q.options)
               or any(not isinstance(e, str) or not e.strip() for e in q.option_explanations)]
        self.assertEqual(bad, [], f"{len(bad)} items lack a reason for some option")

    def test_explanation_labels_never_contradict_the_key(self):
        """The key's reason never opens with 'Incorrect'/'Wrong'; a distractor's never opens with 'Correct'."""
        bad = []
        for q in QUESTIONS:
            for i, e in enumerate(q.option_explanations, 1):
                if i == q.correct_answer and re.match(r"\s*(incorrect|wrong|not correct)\b", e, re.I):
                    bad.append((q.question_id, i, "key labelled wrong"))
                if i != q.correct_answer and re.match(r"\s*correct\b", e, re.I):
                    bad.append((q.question_id, i, "distractor labelled correct"))
        self.assertEqual(bad, [])


class PbqExplanationCompletenessTests(unittest.TestCase):
    def test_every_pbq_task_item_choice_and_field_is_explained(self):
        bad = []
        for p in pbq_engine.load_pbqs() if hasattr(pbq_engine, "load_pbqs") else []:
            if not str(p.get("debrief", "")).strip():
                bad.append((p["pbq_id"], "debrief"))
            for t in p["tasks"]:
                ex = t.get("explanations")
                if t["kind"] == "numeric":
                    bad += [(p["pbq_id"], t["task_id"], f["id"]) for f in t.get("fields", [])
                            if not str(f.get("explanation", "")).strip()]
                elif t["kind"] == "rule_table":  # ADV-02: each test flow explains its expected outcome
                    flows = t.get("test_flows") or []
                    if not flows:
                        bad.append((p["pbq_id"], t["task_id"], "no test flows"))
                    bad += [(p["pbq_id"], t["task_id"], f.get("id")) for f in flows
                            if not isinstance(f.get("explanation"), str) or not f["explanation"].strip()]
                elif t["kind"] == "order":
                    if not str(t.get("explanation", "")).strip():
                        bad.append((p["pbq_id"], t["task_id"]))
                elif t.get("items"):
                    bad += [(p["pbq_id"], t["task_id"], i["id"]) for i in t["items"]
                            if not str((ex or {}).get(i["id"], "")).strip()]
                elif t.get("choices"):
                    bad += [(p["pbq_id"], t["task_id"], c["id"]) for c in t["choices"]
                            if not str((ex or {}).get(c["id"], "")).strip()]
        self.assertEqual(bad, [])

    def test_pbq_loader_is_available(self):
        self.assertTrue(hasattr(pbq_engine, "load_pbqs"), "update this test to the PBQ loader's name")


if __name__ == "__main__":
    unittest.main()
