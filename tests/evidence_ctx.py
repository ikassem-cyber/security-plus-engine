"""Test helper (CDX3): the evidence context the engine's display/report APIs require, built by the ONE constructor
evidence.build_context. Tests pass their own bank where they have one; PBQ, mock and ledger histories default to
empty (synthetic tests have none)."""
from datetime import datetime, timezone

from security_plus_engine import evidence


def ctx(history, now=None, questions=None, pbq_history=(), mock_history=(), ledger=()):
    if questions is None:
        from security_plus_engine.main import QUESTIONS as questions
    now = now if now is not None and now.tzinfo is not None else datetime.now(timezone.utc)
    return evidence.build_context(questions, [a for a in history or () if isinstance(a, dict)], pbq_history,
                                  mock_history, ledger, now=now)
