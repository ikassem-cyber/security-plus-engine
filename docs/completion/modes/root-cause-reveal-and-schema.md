# Root-cause investigation — recurring reveal-exposure and saved-session validation defects (2026-11-09)

Trigger: user rule "if the same issue persists after three repair attempts, investigate its root cause before continuing".
Seven-mode phase Codex cycles used: M1–M5 (5 of 15).

## Class A — answer keys revealed without a reveal-time exposure
History: MODES1-01 (final review of unanswered items) → MODES4-02 (deferred end-of-session feedback) → MODES5-01 (cached feedback
re-rendered later: web_app.py ~1292 sessions, ~1442 Sequential, Adaptive Session) and MODES5-02 (PBQ re-answer).
Root cause: reveal accounting is OPT-IN at each call site. `test_sessions.reveal_exposure` is called from 6 hand-picked places
(test_sessions.py:149–177, 952, 976, 1029, 1532) while the web pages hold feedback payloads (keys, option explanations) in session
state / st.session_state and can render them from any path. Each repair added the missing call sites Codex found; every new or
overlooked render path re-opened the defect. The tests enumerated known paths, so they could not detect unknown ones.
Structural fix (no policy change): make reveal accounting the ONLY way to obtain displayable feedback —
1. one gate function (e.g. `test_sessions.reveal(state_or_context, item, where)`) that records the reveal-time exposure via the existing
   ledger (fail closed: if the write fails, return no feedback) and returns the feedback payload; it is the sole producer of keys /
   option explanations / BEST-MOST text for the seven modes, mock review and Adaptive Session;
2. never persist or cache displayable feedback in session state or st.session_state — cache only a reference (item id, attempt id,
   shown fingerprint, saved verdict); every render calls the gate (minute-bucket dedup keeps the ledger small);
3. an AST/scan test (like tests/test_cdx0_evidence.py) failing if web_app.py or any page helper reads key/explanation fields
   (correct answer index, option_explanations, explanation, PBQ task feedback/expected values) other than through the gate.

## Class B — persisted session records that pass validation and then crash or half-process
History: MODES1-04 → MODES2-03 → MODES3-03 → MODES4-01 → MODES5-03 (10**400 numeric → OverflowError in float accumulation;
the repair-4 fuzz walker visited only the first three list elements).
Root cause: validation is a hand-written checker kept in parallel with the consumers ("validate, then use raw dicts"), so every
consumer assumption not mirrored in the checker is a gap; the fuzz test sampled the structure instead of covering it; and scoring /
recording is not structured as compute-then-commit, so an unanticipated value can still raise mid-path.
Structural fix (no policy change):
1. parse-don't-validate: one loader converts a persisted session/sitting into typed, bounded records (finite floats, integer ranges,
   index bounds, enum sets, string lengths, resolvable IDs or explicit `removed` markers, cross-field consistency); consumers receive
   only parsed records, never raw JSON;
2. compute-then-commit: scoring/recording builds all results in memory first; only after full success are history/ledger/session
   writes performed (existing locked atomic writers); a boundary guard converts ANY exception raised before commit into SessionError
   with nothing written — a safety net, not a substitute for the parser;
3. exhaustive fuzz: every field at every list index (and dict key), all invalid shapes including huge/NaN/inf numbers; property: either
   SessionError with zero writes or a correct result.
These two fixes target the mechanism, so unseen instances are covered rather than patched one by one.
