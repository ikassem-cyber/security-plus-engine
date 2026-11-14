"""Roadmap M6: today's plan — read-only, explained, bounded, domain-spread. Synthetic histories only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import unittest

from security_plus_engine import pbq, study_plan
from security_plus_engine.main import QUESTIONS

NOW = datetime(2027, 4, 1, 12, tzinfo=timezone.utc)
REVIEWED = [q for q in QUESTIONS if q.purpose == "assessment"
            and (q.content_review or {}).get("status") == "independent_agent_reviewed"]


def att(q, hours_ago, correct, confidence="sure"):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct, "confidence": confidence,
            "answer": 1, "timestamp": (NOW - timedelta(hours=hours_ago)).isoformat()}


class PlanTests(unittest.TestCase):
    def part(self, plan, kind):
        return next(p for p in plan["parts"] if p["kind"] == kind)

    def test_empty_history_gives_new_material_spread_over_domains_and_a_pbq(self):
        plan = study_plan.build_plan(QUESTIONS, [], (), pbq.load_pbqs(), NOW)
        new = self.part(plan, "new")
        self.assertEqual(new["count"], 6)
        self.assertGreaterEqual(len({i["domain"] for i in new["items"]}), 3, "not all from one domain")
        self.assertEqual(self.part(plan, "pbq")["count"], 1)
        self.assertEqual(self.part(plan, "review")["count"], 0)
        self.assertIn("not mean exam readiness", plan["note"])

    def test_misses_drive_reviews_and_remediation_with_lesson_links(self):
        distinct = list({q.concept_id: q for q in REVIEWED}.values())[:5]  # five different concepts
        h = [att(q, 3 + i, False) for i, q in enumerate(distinct)]
        plan = study_plan.build_plan(QUESTIONS, h, (), pbq.load_pbqs(), NOW)
        self.assertEqual(self.part(plan, "review")["due_total"], 5)
        rem = self.part(plan, "remediation")
        self.assertEqual(rem["count"], 4, "bounded")
        self.assertTrue(all("lesson_section" in i for i in rem["items"]))

    def test_never_mutates_and_ignores_bad_records_and_knowledge_checks(self):
        kc = next(q for q in QUESTIONS if q.purpose == "knowledge_check")
        h = [att(REVIEWED[0], 2, False), {"question_id": ["x"]}, "junk", att(kc, 1, False)]
        snap = deepcopy(h)
        plan = study_plan.build_plan(QUESTIONS, h, [7, {"pbq_id": None}], pbq.load_pbqs(), NOW)
        self.assertEqual(h, snap)
        self.assertEqual(self.part(plan, "review")["due_total"], 1, "the knowledge check is never a review item")

    def test_attempted_pbqs_are_not_suggested_while_others_are_untried(self):
        items = pbq.load_pbqs()
        done = [{"record_type": "pbq_attempt", "pbq_id": p["pbq_id"], "fraction": 0.9, "confidence": "sure",
                 "timestamp": NOW.isoformat()} for p in items[:-1]]
        plan = study_plan.build_plan(QUESTIONS, [], done, items, NOW)
        self.assertEqual(self.part(plan, "pbq")["items"][0]["pbq_id"], items[-1]["pbq_id"])


if __name__ == "__main__":
    unittest.main()
