# Gate 4 — End-to-end application audit (read-only)

Reviewer: independent read-only AI agent, about 1,000 scripted checks. Every run used a fresh temp directory as its
working directory, and the four web path constants were patched. Scripts are in `scratchpad/audit/g4/`. The audit lead
reproduced the starred (★) findings.

**Learner data:** `sha256sum data/user/*` was identical before and after this gate (progress.json `5bc5c31d…`,
study_history.json `aa06d385…`). No mode needed to target `data/user/`.

## Journeys

| Journey | Result | Notes |
|---|---|---|
| Dashboard | PASS | Matches history; viewing writes nothing; crashes on non-object entries (D4) |
| Study (web knowledge checks) | PASS | Nothing revealed before submit; not saved to quiz history |
| Adaptive Quiz | PASS | Confidence required before reveal; 4 option rationales; no duplicate on rerun |
| Spaced Review | PASS | Due queue correct; missed item due in 10 min |
| Adaptive Session (web) | PASS | Teach steps, decision and session ID saved; two tabs both kept |
| PBQ Practice (7 PBQs, 5 task kinds) | PARTIAL | Blank and no-confidence submits not saved; reference answers score full marks; saved once; ordering leak L1 |
| Mock Exam (web) | PARTIAL | Navigation, flags, save, restart resume, confirm, expiry auto-submit (time capped at 90 min) all work; D2, D6 |
| Readiness (web) | PARTIAL | Gates explained; raw `None%` (D10) |
| Progress Analytics | PASS | |
| CLI read-only modes (`--progress`, `--coverage`, `--lessons`, `--lesson`, `--exercise`, `--acronyms`, `--pbq` list) | PASS | Wrote nothing |
| CLI quiz (`--adaptive`/`--limit`/`--objective`), `--review` | PARTIAL | Confidence before reveal; D1, D5, D9 |
| CLI `--adaptive-session` | PASS | Locked, idempotent saves; clean SIGINT. Crashes on corrupt files (D5) |
| CLI `--pbq` (7) | PARTIAL | Full marks for reference answers; blank not saved; D3 |
| CLI `--mock` (90 items) | PARTIAL | No feedback before result; saved; no resume (D7) |
| CLI `--study` | PASS | Resumes after interruption |
| CLI `--readiness` | PASS | Crashes on corrupt files (D5) |

## Confirmed defects

| # | Sev | Defect | Location | Repro (`scratchpad/audit/g4/`) |
|---|---|---|---|---|
| D1 | **High** | CLI quiz, `--study` assessments and `--review` load history once and rewrite the whole file after each answer, unlocked. They silently erase answers saved meanwhile by the web or the CLI adaptive session. (Same as Gate 1 D2, reproduced there.) | `main.py:211-293` | `repro_cli_web_lost_update.py` |
| ★ D2 | Medium | A stale web `mock-submit` flag submits the next mock instantly. `session.expired(...) or st.session_state.pop("mock-submit")` short-circuits, so the flag survives when the exam has expired or another tab finished it. The next Start is submitted at once and a near-zero mock record counts toward Readiness. | `web_app.py:628` | `web_mock.py` (flag forced; natural trigger is a timing or two-tab race) |
| D3 | Medium | CLI `--pbq` shows full feedback, then crashes on unreadable history before saving; the first-attempt evidence is lost permanently (same as Gate 1 D1) | `exam_cli.py:142-146` | `repro_cli_pbq_corrupt_history.py` |
| D4 | Medium | Study-history entries are never type-checked. Web: `["x",1]` crashes all 9 pages; `[{}]` crashes Adaptive Quiz start. CLI: quiz, `--review`, `--coverage`, `--adaptive-session`, `--mock` and `--readiness` give tracebacks | `history.py:13-26` | `repro_web_history_entries.py` |
| D5 | Medium | CLI modes print raw tracebacks on bad history files: 82 of 300 corrupt-file cases (invalid JSON, empty, partial write, dict, permission, directory). Files were never destroyed. | `main.py:494-506` | `cli_corrupt.py`, `cli_corrupt_results.json` |
| D6 | Medium | Web mock result disappears on refresh (session state only); no page lists past mocks | `web_app.py:590-604` | `web_mock.py` |
| D7 | Low | CLI `--mock` writes no in-progress file; an interrupt loses the whole sitting | `exam_cli.py:151-233` | `cli_interrupt.py` |
| D8 | Low | Permission and directory errors crash PBQ, Mock, Readiness and Adaptive pages (25 of 468 cases) | `web_service.py:253-265`, `:381-386` | `web_corrupt_results.json` |
| D9 | Low | Ctrl-C in the CLI quiz prints a KeyboardInterrupt traceback; answers already given are kept | `main.py:555` | `cli_interrupt.py` |
| D10 | Low | Readiness shows "accuracy None% (need 80.0%)" | `readiness.py:199`, `:207` | — |
| D11 | Low | Shared mock across two tabs: tab B's answer plus Next on an item that tab A has moved past is silently dropped (no corruption, no duplicates) | web mock | `web_adaptive_multitab.py` |

## Answer leakage

- **MCQ: no leakage found.** The reviewer scanned every rendered element before submit, including after a failed no-confidence submit, on Quiz, Review, Adaptive Session, Study and mock items:
  - no explanations, rationales, ✅/❌ marks or "Correct" text appeared, and there was no hidden HTML;
  - correct-answer positions are balanced (470/488/473/458);
  - the longest option is correct only 20.8% of the time.
- **★ L1 (Medium): PBQ ordering leak.** `public_view` keeps the author's order for match and multi-select choices (reproduced):
  - In 7 of 10 match tasks, the correct choice for each item appears in strictly increasing display order: PBQ-0002 T2, PBQ-0003 T1, PBQ-0004 T1/T2, PBQ-0005 T1, PBQ-0006 T2/T4.
  - Multi-select correct answers cluster at the top: PBQ-0004 T3 = first 3 of 6; PBQ-0007 T2 = first 2 of 5.
  - The order-task shuffle accepts the first permutation that differs, which leaves PBQ-0005 T2 with 4 of 6 steps already in the correct position.
  - This affects web and CLI, practice and mock. Location: `pbq.py:250-280`.
- **L2 (Low):** PBQ-0001's public view includes `permitted_generalizations` and its rationale, which describe the reference rules. These keys are not in `SECRET_KEYS` (`pbq.py:38`). Neither UI displays them today.
- **Suspected, not visually verified:** Streamlit renders text between two `$` as LaTeX.
  - The reviewer found 9 risk-calculation items (Q0676, Q1547, Q1549, Q2243, Q2550, Q2551, Q2585, Q2589, Q2590) plus PBQ-0006 that could display garbled numbers.
  - The audit lead counted 10 items with two or more `$`.
  - It needs a real browser check.
- **Informational:** the question header shows the concept ID before answering, which is a small topic cue.

## Multiple tabs
- Two Adaptive Session tabs: both answers kept, distinct session IDs.
- Two quiz tabs: both saved.
- Reruns: no duplicates.
- Mock: a stale Start in tab B does not replace tab A's exam; double submit gives one record, and PBQ evidence is idempotent.
- Issues: D2 and D11.

## Not tested
- Real browser rendering: LaTeX, layout, live timer.
- Truly simultaneous web processes (AppTest is sequential; only CLI-vs-web was concurrent).
- Generation paths (covered in Gate 2 with a fake provider).
