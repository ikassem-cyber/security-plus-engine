# Repair round 13: compatibility effects of the owner decisions (2026-11-11)

Implementer: Claude Code (AI agent; not SME or human verification; nothing here is independently verified). Measured
on synthetic data and test fixtures only; data/user was never read (its effect on the owner's real history is
therefore NOT measured: see "Not measured").

## Q6: a legacy reveal is owned only through an exact answer reference

Rule: a reveal row without an `attempt_id` field (written before round 11) belongs to an answer only when the ref
inside its `exposure_id` (`<context>:<sitting>:<ref>[:<minute>]:<item>`, `test_sessions._ledger_row`) is exactly that
answer's attempt id on the same item, with a matching fingerprint when the row records one. The round-11/12a fallback
that also accepted the row's `sitting` is gone.

What the pre-round-11 writers wrote (code reading, `test_sessions.py` / `reveal_gate.py` / `web_app.py` history):

| Page | ref in exposure_id | Effect of Q6 |
|---|---|---|
| Adaptive Session | the attempt id | none (exact reference) |
| Adaptive Quiz, Spaced Review, PBQ Practice | the attempt id (sitting = attempt id too) | none |
| Sequential Learning | the attempt id | none |
| Fixed-form immediate feedback, session results / reviews | the item index | none: unowned before and after (round 11 already failed them closed) |
| Mock reviews | n/a ("mock" contexts are never ownership candidates) | none |

Measured:
- **Page-written legacy-shaped histories.** The 48 page-written runs of round 12a with every round-11 provenance field
  stripped (reveal `attempt_id` / `content_fingerprint`, Adaptive showing `session_id` / `content_fingerprint`, PBQ
  `responses`): the pre-round-11 writer shape. Round 12a vs round 13: `26887 rows compared, 0 differ`; consumer
  outputs: the same 143 differing figures as the unstripped runs (C9 labels and the 5 Q3 support figures), so **0
  attributable to Q6**.
- **Fixtures.** One fixture shape relied on the sitting fallback: `tests/test_round9_repairs.page_shaped`, whose
  reveal rows had ref `"0"` (not page-faithful: no page writes that ref with sitting = attempt id). It is used by 1
  round-9 and 2 round-10 tests; the fixture now writes the exact reference the pages write
  (`reveal_<where>:<attempt>:<attempt>:<minute>:<item>`). `test_round13.LinkContradictionTests` pins both shapes.

## Q5 and the stored-wrong-answer rule

- A record whose stored outcome contradicts its stored answer, in either direction, or whose answer is unusable
  (missing next to a stored outcome, null, a string, a bool, out of range) is rejected. Every persisted writer since the
  first history writer has stored `answer` (git history of `history.create_attempt_record`, `main.py`, the web and
  session writers), so production rows always carry it. Page-written histories: 0 rejected rows.
- Fixtures that stored an outcome without its answer, or another item's key, were updated (engine-notes section 25,
  "Existing tests changed").

## Q1: malformed fields

- A list / dict / other non-scalar value in a scalar field (FV-02's hand-edited rows), an out-of-enum confidence, a
  non-string fingerprint or a non-string attempt id rejects the record (`malformed_field`). FV-02 read such rows as
  "missing" (unknown confidence etc.) and still counted them; they now give no credit, no penalty and no schedule.
- Page-written histories: 0 such rows (the writers validate every field).

## CYC12-03: one identity per record

- Byte-identical copies still collapse (CDX1-09). Two different rows under one attempt id, or two different id-less
  rows for the same item at the same time, are all rejected, in any order. Page-written: 0 (the writers are idempotent
  per attempt id under the shared lock). Fixture: one codex test relied on file order dropping the second row
  (updated).

## Q7: mock PBQ evidence

- A mock-served PBQ's first attempt is its native PBQ row (written by the mock submit with the responses). The mock
  record's PBQ points must equal it (else the mock does not qualify: `item_inconsistent_record`); an answered mock PBQ
  without its native row is unverifiable (`item_pbq_unverifiable`) and gives no first attempt.
- Production: the web mock requires an answer AND a confidence before saving a PBQ response, and both the web and
  the CLI submit write the native row for every answered PBQ (the CLI since round 12a also with responses). So only
  imported / hand-edited mocks lose a PBQ first attempt. Page-written: no mocks in the validity runs (0 effect).
- Fixtures: four tests built mocks with PBQ points and no native row; each now carries the native row the submit
  writes (engine-notes section 25).

## Q2 / Q3

- Q2: non-conforming records no longer schedule reviews (`learning_state`, `review_schedule` and every due-queue
  function). Page-written: 0 such rows.
- Q3: support uses each item's latest ACCEPTED answer, never the review due date. Page-written: 5 figures in 4
  forgetter runs became `supported` (the accepted delayed answer keeps its own time).

## Q4: own-answer exemption bounded to the same sitting

- Page-written Adaptive histories: every exempt reveal is the immediate feedback in the answer's own session, so 0
  verdict changes there (section 1 of round13-verdict-diff.md). The effect is on results pages reopened later, session
  reviews, re-renders after the sitting or in another sitting (the MODES11-01 path): those now block siblings for the
  seven-day gap. Real-page test: `test_round13.ReopenedResultsPageWorkflowTests`.

## Not measured

- The owner's real history (data/user) was not read. A read-only census of its record shapes (fields present, legacy
  reveal refs, answer types) with the owner's permission would turn the "0 on page-written histories" figures into
  real ones.
