# Multi-hour autonomous session — 2026-11-12 (morning)

Owner directive: "MULTI-HOUR AUTONOMOUS DEVELOPMENT" (refactor approved in principle; content fixes only with working
revision tracking and independent verification; no commits/pushes, no learner-data changes, no formal audit cycles).
Resume log: `docs/completion/resume-checkpoint.md` (entries from "OWNER DIRECTIVE — MULTI-HOUR ...").

## 1. Starting and ending state

| | Start | End |
|---|---|---|
| Branch / HEAD | automation/github-agent-setup / e2a0ca0 | unchanged (nothing committed, pushed, reset or stashed) |
| Uncommitted paths | 472 | see §8 (all earlier work preserved) |
| data/user hashes | progress 5bc5c31d…, history aa06d385… | identical (never read) |
| Formal Codex audit cycles | 14 of 18 | 14 of 18 (four ADVISORY reviews, not counted) |
| security-plus-actions worktree | untouched | untouched |

## 2. Completed changes

### 2.1 Refactor stage V1 — content-version writer (design §3.2; closes the WRITER side of MODES13-01)
- `src/security_plus_engine/content_versions.py`: the one writer of revision rows. `change_row` computes graded and
  display fingerprints and key indexes from the before/after content (a dict record is first given the loader's
  defaults, `loaded_view`); display-only changes never invalidate evidence (owner Q9); graded changes invalidate by
  default (old answers become historical practice, OQ-1); PBQ rows invalidate every accepted fingerprint form and a
  "non-invalidating" PBQ row is refused. `ledger_for` never mixes live and temp ledgers. `commit` writes the ledger
  first, then the content, and on any failure restores every attempted file (ledger last), raising
  `IncompleteRecovery` if a restore fails.
- `tools/apply_revisions.py` and `tools/replace_pbq.py` record rows through it.
- `evidence.revision_integrity` now also reports an ORPHAN row (latest row of an item not ending at the current
  version; ties ordered by ledger position).
- Retired (refuse to run): `apply_review_changes`, `apply_pbq0001_extension`, `hard_bank_source`,
  `acronym_supplement_source`, `pbq_source_network_and_incident`, `pbq_source_controls_and_resilience`,
  `seed_content_revisions` (it would have dropped every new row). `revision_key_preserved` skips writer rows.
  Every writing tool is now classified (registry test).
- Pre-existing bug fixed: `apply_revisions` rewrote 2-space-indented bank files with indent 1 (line-count heuristic);
  it now reproduces the exact original format.

### 2.2 Evidence fixes (refactor S4 slice)
- **CYC14-02**: an "own showing" is excluded only when `owner_of` confirms the link (`evidence._excluded_own`); a reveal
  with a contradictory fingerprint/session no longer disappears from the answer's exposure history.
- **CYC14-04**: a row with a missing/invalid item id now joins identity grouping, so its valid twin (same attempt id)
  is rejected too.
- Honest-corpus comparison (175 synthetic histories from the production writers, old tree vs new, 15 consumers): the
  only changed history is the CYC14-04 imported mutant; no honest, legacy or mock history changed.

### 2.3 Study experience
- CLI Study Release labels: `--progress`, `--plan`, `--tracker`, `--readiness`, `--adaptive-session`, `--review` and
  `--adaptive` print the EXPERIMENTAL — UNVERIFIED banner first (OFF with `SPE_STUDY_RELEASE=0`); no calculation reads
  the setting (AST test).

### 2.4 Content corrections (12 items) — applied through the recording tool
All AI work, NOT SME verification. Each changed claim was checked by the coordinator against a primary source and
reviewed by an independent read-only Codex pass before it was applied.

| Item | Change | Row | Past answers | Source |
|---|---|---|---|---|
| Q6822 | explanation: tokenization overclaim | display | unchanged | PCI SSC Tokenization Guidelines |
| Q1388 | option 4 reason: standing access | display | unchanged | NIST glossary, least privilege |
| Q2425 | explanation: segmentation overclaim | display | unchanged | MITRE ATT&CK M1030 |
| Q3110 | option 4 reason: LDAPS vs StartTLS | display | unchanged | RFC 4513 §3 |
| Q1883 | option 1 reason: private cloud | display | unchanged | NIST SP 800-145 (glossary) |
| Q3568 | option 4 reason: generator vs technology capacity | display | unchanged | scenario logic |
| Q6316 | explanation: SAML vs SCIM | display | unchanged | RFC 7643 §4.1.1 (via summary), Microsoft provisioning docs |
| Q3780 | option 3 made explicitly offensive | graded | historical practice only | NIST glossary, blue team |
| Q3352 | prompt states the policy's exception process | graded | historical practice only | scenario fix (no external fact) |
| Q4557 | prompt states 389 still accepts unprotected binds; reasons | graded | historical practice only | MS-ADTS, RFC 4513 |
| Q6514 | prompt states A is a guest-escape flaw; reasons | graded | historical practice only | FIRST CVSS v3.1 §2.1.1/§2.2 |
| Q0002 | review metadata only (independent AI review ACCEPT) | none | **now counts as reviewed evidence** | — |

Content accuracy evidence, three advisory passes (260 distinct items): **0 wrong keys**, 3 debatable keys (Q3780,
Q3352, Q6514 — all fixed), 11 explanation/reason corrections (all applied), 2 objective-fit notes (Q5124, Q5233 — NOT
applied: remapping moves mastery attribution; owner decision). Coverage: 28/28 objectives `complete_reviewed`,
797/797 official items taught and assessed (L3 = AI review, not SME).

## 3. Bugs fixed
CYC14-02, CYC14-04 (evidence); MODES13-01 writer side; the apply_revisions format bug; and 9 defects in my own V1 code
found by the advisory reviews (ADV-01..05, ADV2-01..03) plus one found by the live integrity check on the first
apply (fingerprints from raw JSON ≠ loaded questions; the apply was rolled back byte-for-byte, fixed, re-applied).

## 4. Incident (my error, repaired)
While testing the retired-tool guards I executed each tool's CLI; one guard had not been inserted, so
`acronym_supplement_source.py` regenerated live acronym content (6 files; it reverted earlier revisions incl. the
retired flags of Q2285/Q2341). All files under `src/security_plus_engine/data` were restored byte-for-byte from the
frozen snapshot `snap-advh-20261112` and verified identical (sha256); learner data was never involved. Rule adopted:
content tools are never executed against the live tree; guards are tested statically and in temp directories.

## 5. Independent reviews (Codex CLI, read-only, ADVISORY — not formal cycles, not proof)
| Review | Scope | Result |
|---|---|---|
| advisory-v1 | V1 writer + 6 staged fixes | FAIL: ADV-01..06 (all fixed) |
| advisory-v2 | fixes, CYC14-02/04, CLI labels, Q0002 | FAIL: ADV2-01..03 (all fixed); CYC14-02/04 VERIFIED-FIXED; Q0002 ACCEPT |
| advisory-content-weighted | 100 items by domain weight | 99 correct, 1 debatable, 0 wrong; 5 findings (all fixed) |
| advisory-v3 | ADV2 fixes + batch v2 | ADV2-01..03 VERIFIED-FIXED; 4 ACCEPT, Q4557 REVISE (fixed as proposed) |
Not yet independently reviewed: the final Q4557 stem wording (the reviewer's own proposal), the fixture/test edits of
§6, and the orphan-check behaviour on the 11 new rows beyond `content_baseline --check`.

## 6. Tests
New: `tests/test_content_versions.py`, `tests/test_refactor_s4_ownership.py`, `tests/unreviewed_fixture.py`; CLI
banner tests in `tests/test_study_release.py`. Changed (each with a stated reason in the file): `test_apply_revisions`,
`test_new_pbqs` (reason + temp ledger now required), `test_study_release` (isolation allows main.py's banner call
only), `test_codex_fixes` (writer rows appended after the seeded prefix), `test_web_open_showings` (owner's answer
present, plus an explicit absent-owner assertion), eight tests that used Q0002 as "the bank's unreviewed item" now use
an explicit in-memory fixture. Mutation checks: 10 mutants (incl. the reviewers' 2 survivors), all detected.

Final suite results: §9.

## 7. Outstanding issues (ranked)
1. **MODES13-01 legacy side (medium, production)** — fingerprint-less old records on the 8 historical PBQ
   replacements / pre-graph MCQ versions are still judged as the current version. Needs the owner's legacy rule
   (design §3.3, L-a…L-e) and, ideally, the read-only history census (design §3.4, needs permission).
2. **Owner policy decisions** — B-27/B-28 (exemption rule), C2, C9, Option B (policy-brief.md). Full adaptive mastery
   cannot be trusted until these are decided and implemented.
3. **Refactor stages S2–S8** — typed ingest, mock typing, one ledger query layer, consumer switch-over, deletion,
   formal verification (cycle 15). Today's work covers part of S4 and the core of S6.
4. **Content** — AI review only; 95 lesson definitions unverified, 268 partly verified; Q5124/Q5233 objective fit;
   remaining ~4,200 assessment items not sampled by the 2026-11-12 passes (sample error rate ≈ 4% need a wording fix,
   0% wrong keys in 260).
5. **Study Release** — the Dashboard (experimental) is still the landing page (owner choice).

## 8. Files changed this session
Source: `src/security_plus_engine/{content_versions.py (new), evidence.py, main.py, study_release.py}`.
Data: `src/security_plus_engine/data/content_revisions.json` (30 → 41 rows), 12 question files (one record each, plus
Q0002's metadata). Tools: `apply_revisions, replace_pbq, revision_key_preserved, seed_content_revisions,
apply_review_changes, apply_pbq0001_extension, hard_bank_source, acronym_supplement_source, pbq_source_*` (guards).
Tests: listed in §6. Docs: this report, `content-fixes/` (batches v1, v2, Q0002 + reviews, README), reports
regenerated (`content-status.*`, `coverage-matrix.json`), `blocking-defects.md` (B-36), `resume-checkpoint.md`,
`codex/` (4 prompts, results, logs, manifests, samples).

## 9. Final test results (final tree, run sequentially from a temp cwd, logs in the session scratchpad `final/`)
| Suite | Result |
|---|---|
| Core (`python3 -m unittest discover -s tests -t .`) | **Ran 1628, OK** (skipped 90, expected failures 2) — 0 failures, 0 errors |
| Web (`.venv-web`, `test_web*.py`) | **Ran 107, OK** (skipped 1) |
| Browser end-to-end (`tools/run_e2e.sh`, Playwright + Chromium) | **Ran 34, OK**; data/user unchanged |
| Content integrity (`tools/content_baseline.py --check`) | baseline and revision ledger agree |
| learner data hashes after all runs | progress 5bc5c31d…, history aa06d385… (unchanged) |

An intermediate core run (content changed mid-run) had 7 failures / 6 errors: 3 were the bank changing during the
run, 8 were tests that used Q0002 as "the bank's unreviewed item" (now an explicit fixture), 1 a seed-ledger equality
that the new writer rows legitimately extend, 1 an open-showing test that judged an answer absent from its own
history (now spec-consistent, see §6). All addressed; the final run above is clean. The known timing-sensitive
`test_generation` check passed this time; its limit was not changed.
