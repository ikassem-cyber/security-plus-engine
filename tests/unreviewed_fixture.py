"""Test-only fixture (2026-11-12): an UNREVIEWED assessment item in the installed bank.

Q0002 was the bank's last item without review metadata, and several tests used it (or "the bank still holds an
unreviewed legacy item") as the control for the unreviewed-item rules. On 2026-11-12 Q0002 received an independent
AI review (docs/completion/content-fixes/batch-q0002-2026-11-12.json), so the bank no longer has one. These tests still
need one: `install(test_case)` puts Q0002 back in its pre-review state (empty content_review, exactly as before)
inside the in-memory bank list that every module shares, and restores the reviewed record on cleanup. Nothing on
disk changes."""
import dataclasses

from security_plus_engine import evidence
from security_plus_engine.main import QUESTIONS

ITEM_ID = "Q0002"


def _swap(record):
    i = next(n for n, q in enumerate(QUESTIONS) if q.question_id == ITEM_ID)
    old, QUESTIONS[i] = QUESTIONS[i], record
    return old


def install(test_case=None):
    """Make ITEM_ID unreviewed until cleanup; returns the unreviewed record. With a TestCase, cleanup is registered;
    without one (setUpClass), call `restore(original)` in tearDownClass."""
    original = next(q for q in QUESTIONS if q.question_id == ITEM_ID)
    draft = dataclasses.replace(original, content_review={})
    _swap(draft)
    if test_case is not None:
        test_case.addCleanup(_swap, original)
    return draft, original


def restore(original):
    _swap(original)
