"""Refactor stage S4 slice (design §4.2: one owner-aware previous-showing query): CYC14-02 and CYC14-04.

CYC14-02: previous_exposure / _other_between excluded an attempt's "own" tags without honouring owner_of, so a reveal
whose recorded fingerprint or session contradicts the answer it names (owner_of -> None: UNOWNED) vanished from that
answer's exposure history and the answer earned first-attempt and mastery credit.
CYC14-04: accept_rows dropped a row with a missing/empty/non-string item id BEFORE identity grouping, so a valid row
sharing its attempt_id stayed accepted although the identity group is contradictory.
Both are hand-edited/imported-record defects (owner Q1/Q8: fail safely, no credit). Honest controls must not move."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)
from datetime import timedelta
import unittest

from tests.round14_support import B, T, QUESTIONS, prod, reveal
from security_plus_engine import evidence as e, mastery


def level(h, exposures=None):
    q = B["Q3283"]
    return mastery.concept_mastery(QUESTIONS, h, now=T, pbqs=[], exposures=exposures)[q.concept_id]["advanced"]["level"]


class UnownedRevealIsNotOwnTests(unittest.TestCase):
    def setUp(self):
        self.q, other = B["Q3283"], B["Q6506"]
        self.t = T - timedelta(days=1)
        self.h = [prod(other, T - timedelta(days=3), "O"), prod(self.q, self.t, "A")]

    def judge(self, aid, **extra):
        led = reveal(self.q, self.t - timedelta(minutes=1), aid, **extra)
        c = e.build_context(QUESTIONS, self.h, ledger=[led], now=T)
        return c, c.verdict(self.h[-1]).blocker, c.verdict(self.h[-1], use="first_attempt").blocker

    def test_control_a_foreign_reveal_blocks_the_answer(self):
        _, ev, first = self.judge("FOREIGN")
        self.assertEqual((ev, first), ("revealed_repeat", "prior_exposure"))

    def test_contradictory_fingerprint_or_session_leaves_the_reveal_unowned(self):
        for extra in ({"content_fingerprint": "sha256:bad"}, {"session_id": "WRONG"}):
            with self.subTest(extra=extra):
                c, ev, first = self.judge("A", **extra)
                self.assertEqual((ev, first), ("revealed_repeat", "prior_exposure"))
                self.assertNotEqual(level(self.h, c.exposures), "demonstrated")

    def test_honest_own_reveal_after_the_answer_is_still_its_own(self):
        """Production order: answer, then its own reveal. The answer keeps its credit."""
        led = reveal(self.q, self.t + timedelta(seconds=5), "A")
        c = e.build_context(QUESTIONS, self.h, ledger=[led], now=T)
        self.assertIsNone(c.verdict(self.h[-1]).blocker)
        self.assertIsNone(c.verdict(self.h[-1], use="first_attempt").blocker)


class MissingItemIdClosesTheIdentityGroupTests(unittest.TestCase):
    def test_a_malformed_row_sharing_an_attempt_id_rejects_its_group(self):
        q, other = B["Q3283"], B["Q6506"]
        h = [prod(other, T - timedelta(days=3), "O"), prod(q, T - timedelta(days=1), "A")]
        for item in (None, [], "", 7):
            with self.subTest(item=item):
                bad = dict(h[-1], question_id=item)
                c = e.build_context(QUESTIONS, h + [bad], now=T)
                self.assertEqual([a["attempt_id"] for a in c.accepted_study], ["O"])
                self.assertIsNotNone(c.verdict(h[-1]).blocker)

    def test_honest_control_is_unchanged(self):
        q, other = B["Q3283"], B["Q6506"]
        h = [prod(other, T - timedelta(days=3), "O"), prod(q, T - timedelta(days=1), "A")]
        c = e.build_context(QUESTIONS, h, now=T)
        self.assertEqual([a["attempt_id"] for a in c.accepted_study], ["O", "A"])
        self.assertEqual(c.rejected, [])


if __name__ == "__main__":
    unittest.main()
