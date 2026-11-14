"""Adaptive question sourcing (synthetic bank and history only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import unittest

from security_plus_engine import sourcing
from security_plus_engine.main import QUESTIONS

NOW = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
OK = {"status": "independent_agent_reviewed"}


@dataclass
class Q:
    question_id: str
    concept_id: str
    difficulty: str
    prompt: str
    content_review: dict = field(default_factory=lambda: dict(OK))
    purpose: str = "assessment"


@dataclass
class D:
    concept_id: str = "X-C1"
    difficulty: str = "medium"
    new_scenario: bool = True
    misconception_check: bool = False


BANK = [
    Q("A", "X-C1", "medium", "A retailer firewall blocks partner traffic after a rule change on the edge"),
    Q("B", "X-C1", "medium", "A retailer firewall blocks partner traffic after a rule change on the perimeter"),
    Q("C", "X-C1", "medium", "An auditor finds service accounts with interactive logons during weekends"),
    Q("E", "X-C1", "easy", "Which control type is a warning banner on a login page"),
    Q("H", "X-C1", "hard", "Two plausible containment steps compete during an active ransomware outbreak"),
    Q("R", "X-C0", "medium", "A related concept scenario about segmentation of building systems"),
    Q("U", "X-C1", "medium", "Unreviewed draft scenario about backup encryption keys", {"status": "agent_draft"}),
]


def seen(qid, hours_ago):
    return {"question_id": qid, "concept_id": "X-C1", "timestamp": (NOW - timedelta(hours=hours_ago)).isoformat()}


class SourcingTests(unittest.TestCase):
    def test_prefers_unseen_validated_and_avoids_near_copy_of_last_question(self):
        c = sourcing.choose(D(), BANK, [seen("A", 1)], NOW, just_answered="A")
        self.assertEqual((c.source, c.question_id, c.provisional), ("bank", "C", False), c.reason)
        same = sourcing.choose(D(new_scenario=False), BANK, [seen("A", 1)], NOW, just_answered="A")
        self.assertIn(same.question_id, {"B", "C"})

    def test_cooldown_then_least_recently_seen(self):
        history = [seen("A", 50), seen("B", 30), seen("C", 2)]
        c = sourcing.choose(D(new_scenario=False), BANK, history, NOW)
        self.assertEqual(c.question_id, "A", c.reason)
        hot = [seen("A", 3), seen("B", 2), seen("C", 1)]
        c = sourcing.choose(D(new_scenario=False), BANK, hot, NOW)
        self.assertEqual((c.source, c.question_id, c.provisional), ("fallback", "E", False),
                         "a validated adjacent-tier item beats an unreviewed draft")
        only_drafts = [q for q in BANK if q.question_id in {"A", "U"}]
        c = sourcing.choose(D(new_scenario=False), only_drafts, [seen("A", 1)], NOW)
        self.assertEqual((c.question_id, c.provisional), ("U", True), "drafts are the last resort, marked provisional")

    def test_unreviewed_items_can_be_disallowed(self):
        hot = [seen("A", 3), seen("B", 2), seen("C", 1)]
        s = sourcing.SourcingSettings(allow_unreviewed_practice=False)
        c = sourcing.choose(D(new_scenario=False), BANK, hot, NOW, settings=s)
        self.assertEqual(c.source, "fallback")
        self.assertIn(c.difficulty, {"easy", "hard"})

    def test_cache_then_generation_only_when_enabled_then_fallback(self):
        exhausted = [seen("A", 1), seen("B", 1), seen("C", 1), seen("U", 1)]
        cached = [Q("G1", "X-C1", "medium", "Generated scenario about cloud key rotation evidence")]
        c = sourcing.choose(D(), BANK, exhausted, NOW, cache=cached, just_answered="C")
        self.assertEqual((c.source, c.question_id, c.provisional), ("cache", "G1", True))
        c = sourcing.choose(D(), BANK, exhausted, NOW, just_answered="C",
                            settings=sourcing.SourcingSettings(generation_enabled=True))
        self.assertEqual((c.source, c.question_id), ("generate", None))
        self.assertEqual(c.generation_request["difficulty"], "medium")
        c = sourcing.choose(D(), BANK, exhausted, NOW, just_answered="C")
        self.assertEqual(c.source, "fallback", "generation is disabled by default; offline fallback")

    def test_related_concept_and_none(self):
        everything = [seen(q.question_id, 1) for q in BANK if q.concept_id == "X-C1"]
        c = sourcing.choose(D(), BANK, everything, NOW, related=["X-C0"], just_answered="C")
        self.assertEqual((c.source, c.concept_id, c.question_id), ("fallback", "X-C0", "R"))
        c = sourcing.choose(D(), BANK, everything, NOW, just_answered="C")
        self.assertEqual(c.source, "none")

    def test_review_regressions(self):
        # Mixed timestamp formats (naive dropped, Z accepted, offsets compared as instants).
        history = [{"question_id": "A", "timestamp": "2026-11-06T11:00:00+00:00"},
                   {"question_id": "A", "timestamp": "2026-11-06T10:00:00-08:00"},
                   {"question_id": "B", "timestamp": "2026-11-07T01:00:00Z"},
                   {"question_id": "C", "timestamp": "2026-11-05T00:00:00"}]
        c = sourcing.choose(D(new_scenario=False), BANK, history, NOW)
        self.assertEqual((c.source, c.question_id), ("fallback", "E"),
                         "A was seen 18 h ago in UTC terms (in cooldown), B 11 h ago, and C's naive stamp counts as seen")
        # Too-similar validated item is still preferred over generation.
        near = [BANK[0], BANK[1]]
        c = sourcing.choose(D(), near, [seen("A", 1)], NOW, just_answered="A",
                            settings=sourcing.SourcingSettings(generation_enabled=True))
        self.assertEqual((c.source, c.question_id), ("bank", "B"))
        self.assertIn("least similar", c.reason)
        # A validated cache item beats an unreviewed draft.
        exhausted = [seen("A", 1), seen("B", 1), seen("C", 1)]
        cached = [Q("G1", "X-C1", "medium", "Generated scenario about cloud key rotation evidence")]
        self.assertEqual(sourcing.choose(D(), BANK, exhausted, NOW, cache=cached, just_answered="C").question_id, "G1")
        # move_on asks for another concept; cache items without prompts do not crash.
        @dataclass
        class MoveOn(D):
            action: str = "move_on"
        self.assertEqual(sourcing.choose(MoveOn(), BANK, [], NOW).source, "next_concept")
        @dataclass
        class Bare:
            question_id: str = "G2"; concept_id: str = "X-C1"; difficulty: str = "medium"
            content_review: dict = field(default_factory=lambda: dict(OK)); purpose: str = "assessment"
        sourcing.choose(D(), BANK, exhausted, NOW, cache=[Bare()], just_answered="C")

    def test_untimed_sighting_is_never_unseen(self):
        history = [{"question_id": "C", "timestamp": "2026-11-07T11:59:00"}]  # naive: time unknown
        c = sourcing.choose(D(new_scenario=False), BANK, history, NOW)
        self.assertNotEqual(c.question_id, "C")

    def test_reviewed_generated_items_are_cache_eligible_but_unreviewed_are_not(self):
        exhausted = [seen("A", 1), seen("B", 1), seen("C", 1)]
        gen = Q("G9", "X-C1", "medium", "Generated scenario about token revocation after an OAuth consent abuse",
                {"status": "generated_unreviewed"})
        c = sourcing.choose(D(), BANK, exhausted, NOW, cache=[gen], just_answered="C")
        self.assertNotEqual(c.question_id, "G9")
        gen.content_review = {"status": "generated_reviewed"}
        c = sourcing.choose(D(), BANK, exhausted, NOW, cache=[gen], just_answered="C")
        self.assertEqual((c.source, c.question_id, c.provisional), ("cache", "G9", True))

    def test_inventory_counts_and_real_bank_smoke(self):
        self.assertEqual(sourcing.unseen_inventory("X-C1", BANK, [seen("A", 1)]), {"easy": 1, "medium": 2, "hard": 1})
        hard = next(q for q in QUESTIONS if q.purpose == "assessment" and q.difficulty == "hard")
        c = sourcing.choose(D(concept_id=hard.concept_id, difficulty="hard"), QUESTIONS, [], NOW)
        self.assertEqual(c.source, "bank")
        self.assertIn(c.question_id, {q.question_id for q in QUESTIONS if q.concept_id == hard.concept_id})


if __name__ == "__main__":
    unittest.main()
