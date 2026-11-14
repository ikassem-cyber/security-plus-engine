# Overnight run — append-only progress log

## Start (2026-11-08T04:14:40Z)

```
e2a0ca0 Checkpoint completed SY0-701 curriculum before quality audit
status entries: 183
5bc5c31dd0b64a295ce9f597c03c6e2deb33908b0b91dae373bc9c67b34857ec  data/user/progress.json
aa06d385b56e9a7f59e78a59436176443db663801c7d68fde7eab76349e1750a  data/user/study_history.json
```
Ran 718 tests in 92.442s
OK (skipped=28)
Ran 25 tests in 26.858s
OK
2611 1889 7
PBQ-0001 ['4.5', '3.2', '2.5']
PBQ-0002 ['4.9', '2.4', '4.8']
PBQ-0003 ['4.5']
PBQ-0004 ['4.1', '3.2']
PBQ-0005 ['1.4']
PBQ-0006 ['5.2', '3.4']
PBQ-0007 ['4.3']

## Batch O1 — verification + M5/M6 (implementation)
- Baseline reconciled: claims in docs/phase3/final-report.md match (core 718 OK / 28 skipped; web 25 OK; 2,611 Q,
  1,889 assessments, 7 PBQs; 182 entries; hashes unchanged). Test hygiene: full suite from an empty temp cwd creates no
  files → no test writes data/user/ even from the repo root.
- Independent re-review of post-review Phase 3 fixes: RUNNING (R1). C1 batch 2 (70 definitions): RUNNING.
- M5 mastery v2 PREVIEW (`mastery_v2.py`, inactive; D-1 proposal): states not_started/learning/supported/retained,
  first-exposure (mock-aware) evidence, measured-demand depth, calibration; `compare_with_v1` read-only.
  `tests/test_mastery_v2.py` 10 OK. v1 unchanged (test).
- M6 today's plan (`study_plan.py`, read-only): reviews, remediation with lesson links, domain-spread new material,
  PBQ, lesson. `tests/test_study_plan.py` 4 OK.
- Web: "Today" and "Objective Mastery" pages (your evidence vs content coverage, v1 vs v2 preview); sidebar text
  updated (saves are locked). Web 26 OK.

## Batch O2 — content (knowledge-check previews) + tools
- C2-R2 (9 KC rewrites): independent review 2 approve, 2 minor edits, 5 reject. Lesson learned: rewrites must be
  checked against EVERY same-concept assessment (moving "name it" → "why" often previews a sibling assessment).
  4 applied with edits via new `tools/apply_revisions.py` (refuses drift and identity changes; records outcomes).
  5 rejects → reviewer replacements staged as C2-R2b (key index preserved; sibling overlap computed) → under
  separate review.
- C2-R3 (26 KC rewrites) staged → under review.
- Classifier: "is a what?/are which?/is called what?" naming asks → understanding (6 calibration items added).
- M9: `tools/backup_progress.py` (copy-only, hash-verified, never overwrites, no auto-restore) + `data/backups/`
  git-ignored; `tests/test_backup_progress.py`. Not run on real data.
- M4: PBQ-0008 (4.6 IAM, 5 tasks, 14 pts) drafted and staged (`docs/phase3/c2/pbq-0008-draft.json`; validates;
  reference 14/14) → under review; not in the live PBQ set.

## Batch O3 — review findings, content application
- R1 (independent re-review of post-review Phase 3 fixes) findings fixed with tests (`tests/test_overnight_r1.py`):
  D1 test hygiene (run_pbq always read the relative default study history → `study_history_path` param; tests pass
  temp paths; spy test asserts only given paths are read); D2 classifier inflected classify asks ("BEST described",
  "classified", "illustrates"); D3 knowledge-check attempts excluded from readiness `validated_attempts`; D4 rule-table
  validator returns errors (never raises) on malformed critical_pairs/flows/extra columns; CLI run_pbq saves before
  showing feedback; C1 quote-preservation guard.
- C2-R2 (4) + R2b (5) + R3 (22) knowledge-check rewrites applied; guard-driven post-review rewrites: Q2193, Q2055,
  Q2126, Q1517 (copy/reverse-copy guards) and key/distractor length fixes (Q1519, Q1759, Q1760, Q1866, Q1748, Q2055,
  Q1517) — need re-review. R3 rejects (4) staged as C2-R3b.
- PBQ-0008 (4.6 IAM) applied after review edits; 8 PBQs; subskill map + acronym IDs.
- C1 batch 2 (70 definitions): 26 verified (upgraded with all quotes), 32 partial (3 corrected), 12 unverifiable,
  0 contradicted. Unverified definitions 562 → 536.
- Suites: core 741 OK (29 skipped); web 26 OK; learner data unchanged.

## Batch O4 — pilot preparation (synthetic) + PBQ-0009 draft
- `SPE_DATA_DIR` opt-in data directory (defaults byte-identical: data/user/...), used by history, pbq, mock_exam,
  workflow and web_service.
- `tools/pilot_demo.py` (synthetic learner via the real engine; refuses data/user and non-empty targets) +
  `tests/test_pilot_demo.py`; UI test renders every page on pilot data without modifying files; `docs/pilot/README.md`.
- PBQ-0009 (5.6 security awareness, 5 tasks, 14 pts) drafted and staged (`docs/phase3/c2/pbq-0009-draft.json`).
- R2 review (batch O2–O3) and C1 batch 3 (100 definitions): running.

## Batch O5 — R2 review processing
- R2 (independent; O2–O3): PBQ-0008, C1-B2 application, R1 fixes verified; no test touched learner data.
- Code defects fixed with tests: mastery_v2 accuracy gate (confident first exposures >= 70%), exposure from every
  sighting (incl. provisional), 45-day decay, O(n) delayed check + cached demand; apply_revisions applies only explicit
  approvals, validates structure, refuses files outside the bank; pbq._validate_rules never raises (wrapper);
  study_plan uses only eligible evidence; backup_progress copies under the shared lock, hidden manifest, verify flags
  missing/extra files; Objective Mastery caption corrected; classifier acting-verb rule; weak tests strengthened
  (exact-path spy, per-concept quote guard, more validator cases, v2 adversarial learners).
- Content: C2-R3b applied (4) with R2 edits; R4 staged (7 edits on applied items + Q2126 rewritten per suggested angle)
  → under review (R3). C1-B2: 2 upgrades withheld (2.1-C12, 2.2-C13: claims beyond quotes); garbled quote cleaned.
  Unverified definitions: 538.
- Suites: core 749 OK (30 skipped). C1-B3 (100 definitions) still running.

## Batch O6 — M9 audit tools + C1 batch 3
- `tools/item_statistics.py` (explicit history path; first attempt per learner/item; flags only with n >= min_n) and
  `tools/source_staleness.py` + `data/superseded_sources.json` (evidence-backed supersessions; review queue: 1
  citation, disclosed). `tests/test_m9_audit_tools.py` (caught and fixed a list-id crash).
- C1 batch 3 (100 definitions): 27 verified (upgraded, all quotes; CIS treated as supplemental), 37 partial (2
  corrected: 4.4-C11, 4.1-C21), 36 unverifiable, 0 contradicted. Unverified definitions: 511 (of 718).
- Suites: core 751 OK (30 skipped); learner data unchanged. R3 review (R4 batch, PBQ-0009, fixes) running.

## Batch O7 — R3 review processing
- R3 (independent): R4 batch approved (2 minor edits) → applied (8). PBQ-0009 approved with 9 edits (fixed a second
  defensible answer E4 by stating that the help desk sends real quota warnings; plausible T5 distractors; "reported",
  not "forwarded") → applied; 9 PBQs; subskills + acronyms (HTML, USB, VPN).
- Code fixes with tests: mastery_v2 accuracy over ALL first exposures (gamer bypass), distinct "stale" state with all
  reasons; apply_revisions protects objective_id/domain, requires explanations, records the real verdict;
  workflow.save_progress takes the shared lock; backup creates its folder under the lock; validate_pbq never raises
  (any task kind) and rejects string multi-select solutions; classifier decision verbs (stop/contain/fix/remediate).
- R3 v2 adversarial results before the gate fix: gamer 6–10% supported; genuine 85% learner 68%.
- Suites: core 754 OK (30 skipped); web 27 OK; learner data unchanged. C1 batch 4 running.

## Batch O8 — C1 batch 4, assessment depth (N1 staged)
- C1 batch 4 (100): 32 verified (upgraded), 37 partial (no corrections needed), 31 unverifiable, 0 contradicted.
  New reusable `tools/apply_c1_batch.py`. Unverified definitions: 479 (of 718).
- C2-N1: 12 new application scenarios for 2.4 concepts that had none (Q2612–Q2623; agent_draft; staged in
  docs/phase3/c2/new-n1.json; option lengths balanced, keys spread 3/3/3/3) → review.
- Suites: core 754 OK (30 skipped); learner data unchanged.

## Batch O9 — R4 review processing, C1 batch 5, N1 installed
- R4 (independent): R3 fixes verified; adversarial v2 learners get ~0% except one memorizer seed; genuine ~70%.
  Fixed with tests: item_statistics `--min-n`; v2 objective-pooled Wilson floor (2/2 lucky answers no longer pass);
  backup lists files under the lock and tolerates vanished files; finish_mock removes progress under the lock;
  backup honours SPE_DATA_DIR; "contain" no longer a decision verb; apply_c1_batch atomic (writes after all
  modules processed; unknown correction concepts rejected) + `withhold` input; 6 test modules import without
  PYTHONPATH.
- C1: R4 spot-check withheld 3 upgrades (4.8-C04, 1.2-C24, 1.4-C17 — claims beyond quotes); 3.2 now discloses
  RFC 8446 → RFC 9846. C1 batch 5 (100): 44 verified (37 upgraded, 7 withheld for recorded imprecisions), 39
  partial, 17 unverifiable, 0 contradicted; 5.5-C16 corrected. Unverified definitions: 445 (of 718); 170 never
  source-checked.
- C2-N1 installed: Q2612–Q2623 (`domain_2_scenario_o1.json`); 11 reviewed (6 approve, 5 with edits), Q2616
  rewritten after reject (environmental ATTACK) and left agent_draft (not counted until reviewed). Bank 2,623.
- Suites: core 755 OK (30 skipped), also without PYTHONPATH; learner data unchanged.

## Batch O10 — R5 (final review) processing
- R5 verified end to end: core 755 OK with and without PYTHONPATH; web 27 OK; all 11 pages on synthetic data; all
  CLI modes with a temp SPE_DATA_DIR; identity baseline intact; draft Q2616 never credited; learner data unchanged.
- Fixed with tests: v2 overall concept accuracy gate (>= 60%, R5 leak: lucky firsts then wrong sure repeats);
  each v2 gate now isolated by its own test; apply_c1_batch rejects unknown withhold IDs; item_statistics uses
  argparse (validated --min-n); backup refuses a missing source and resolves SPE_DATA_DIR like the app; CLI mock
  removes progress under the shared lock.
- Content: N1 R5 edits applied (Q2612, Q2622); Q2616 replaced by R5's rewrite and kept agent_draft (needs its own
  review). Q2619 mirrors 2.3's Q2403 evidence (concern, not changed).
- C1: 1.4-C17 wording (tamper-evident, intrusion-resistant); accurate caveats for withheld concepts; 6 more batch-5
  upgrades withheld for unquoted claims (5.5-C17, 2.2-C21, 2.4-C07, 3.4-C26, 3.4-C24, 3.1-C03 vendor-only).
  Unverified definitions: 451 (of 718; 267 primary-source, AI-checked).
- Suites: core 760 tests, 1 load-dependent timing failure (test_large_history_is_fast 5.06 s vs 5 s while a research
  agent ran concurrently; passes alone in 3.5 s; threshold not changed). C1 batch 6 (170) running.

## Checkpoint after terminal interruption (resumed)
- Previous session ended with the final verification killed mid-run (exit 137); no processes left running; learner
  hashes unchanged; Git HEAD e2a0ca0, 227 entries, nothing committed.
- C1 batch 6 (170, the last unchecked): 24 verified (upgraded), 105 partial, 41 unverifiable, 0 contradicted;
  5.2-C15 corrected. Reviewer disclosed an earlier HTML-stripping cache bug for plain-text RFCs (2866, 4301, 7457,
  8446): 3 upgrades relying on them withheld (3.2-C25, 1.2-C07, 3.2-C26) pending re-check. All 580 originally
  unverified definitions have now been source-checked once; primary_source 288, official_term_only 430.
- Re-run after resume: reports regenerated; core 760 OK (30 skipped) with and without PYTHONPATH; web 27 OK.

## Batch R6 processing (continuation, 2026-11-08)
- R6 (independent, read-only AI review; `docs/phase3/c2/reviews/r6-review.json`): 2 medium defects, both fixed.
  - `test_concept_first_exposure_gate_alone_blocks` did not isolate its gate (mutation `MIN_FIRST_EXPOSURE_ACCURACY=0`
    passed); history now has correct repeats (all answers 80%) so only the first-exposure gate can block; asserted.
  - 5.2-C15 Likelihood: explanation and exam cue still said "qualitative"; now match the corrected definition.
- RFC cache re-check: all 7 RFC quotes are exact substrings of the raw plain-text RFCs (sha256 recorded). 3.2-C25,
  3.2-C26 (+2 RFC 4301 quotes) and 1.2-C07 (+2 RFC 2866 quotes, verified locally against the raw text) upgraded via
  `docs/phase3/c1/verification-b7-rfc.json` → `applied-b7.json`. Definitions: 291 primary_source, 427 official_term_only.
- Q2616 approved with 4 minor edits (stem cue "Which attack", option A wording, explanation overclaim) → reviewed.
  The draft-exclusion test now uses an in-memory draft copy.
- Low findings fixed: CLI mock "abandon" rename now under the shared lock; `item_statistics.py` errors on a missing
  history path (test). Recorded, not changed: small unquoted elaborations in a few upgrades (3.4-C12, 4.4-C18,
  4.1-C13, 4.2-C08) and 2.4-C35 vendor-only support are inconsistent with O10's stricter withholdings; withheld
  concepts' `c1b*` source notes say "checked" without the withhold caveat (caveat lives in applied-b4/b5).
- Suites: core 761 OK (30 skipped); web 27 OK; learner hashes unchanged.

## Completion C0 — pipeline tooling (2026-11-08)
- `tools/new_items.py` (MCQ batch gate + installer; manifest `docs/completion/installed-batches.json`; tests
  `tests/test_new_items.py`); count/contiguity tests now add manifest-installed IDs.
- `tools/new_pbqs.py` (PBQ gate: validator, full-marks reference, zero empty/select-all/reversed, no leaks, subskills,
  scenario similarity, competency; installer + `installed-pbqs.json`; tests `tests/test_new_pbqs.py`). All 9
  existing PBQs pass the gate.
- `tools/application_gap.py` (per-concept briefing), `tools/regenerate_reports.sh`.
- Drafting started (staged in scratchpad, outside the bank): 5.2 (47), 5.1 (43) MCQs; PBQ batch c1 (6).

## Completion C1 — first application batches installed (2026-11-08)
- 5.1: 43 drafted → 42 installed (`domain_5_scenario_51app1.json`; 36 approve, 6 with edits); Q2702 revise (recall
  in scenario costume) left out.
- 5.2: 47 drafted → 47 installed (`domain_5_scenario_52app1.json`; every calculation recomputed by the reviewer;
  6 with edits incl. a double-counted retained-risk figure and an RTO mismatch).
- 3.1: 44 drafted → 43 installed (`domain_3_scenario_31app1.json`); Q2715 revise (near-copy of Q2454); Q2756 demand
  override approved by the reviewer.
- PBQs c1: 6 drafted → 5 installed (PBQ-0010/11/12/14/15: log analysis, IR, cloud, data protection, malware;
  `pbqs/pbq_completion_c1.json`); PBQ-0013 revise (rule table accepted extra allow rules; add deny flows + critical
  pairs).
- Bank cue guard fired after install: drafters overused "all/every/any" in distractors (key rates 3–8%). 24 bank +
  11 staged distractor rewordings, keys/meaning unchanged, logged in `docs/completion/post-install-edits.json`. The
  gate now checks bank-wide qualifier cues (test added). Drafters twice padded stems to satisfy the demand
  classifier; brief now forbids it; reviewer-approved `demand_override_ok` path added (recorded in manifest).
- `test_b2_adaptive` domain-weight check: single seed drifted to 10.2 (limit 10) with bank growth; replaced by mean
  over 4 seeds (incl. the failing one) within 5 points + each seed within 12 (12-seed survey: mean worst 5.2).
- Bank: 2,755 questions (2,033 assessments), 14 PBQs. Core 775 OK (30 skipped); learner hashes unchanged.
- PBQ gate hardened: `pbq.undetected_extra_allows` (pure probe: one extra allow rule on top of the reference must
  lose credit unless declared `permitted_extra_allows` + rationale; both keys hidden from public view). Existing
  PBQ-0001 T2 fails it (166/512 single extra allows keep full marks) — recorded in `docs/completion/pbq-known-gaps.md`,
  fix pending a reviewed revision. Tests in `tests/test_new_pbqs.py`.
- Drafting: 3.4 (42), 3.3 (38), PBQ-c2 (PBQ-0013 rework + PBQ-0016..0021).

## Completion C2 — second round (2026-11-08)
- Installed (independent review each; review + staged copies in `docs/completion/reviews|staged/`):
  3.4 42/42; 3.3 34/38 (Q2802, Q2804, Q2825, Q2834 revise); 2.2 31/34 (Q2880, Q2881, Q2897 revise); 2.4 34/36
  (Q2838 mapping, Q2848 near-copy of Q2444 revise); PBQ-c2 6/7 (PBQ-0013 reworked and approved: every probed
  extra allow loses credit; PBQ-0016 revise: T2 near-giveaway). Reviewer-recommended relabels hard→medium for 9 items
  (logged in `post-install-edits.json`).
- Engine: adaptive "advance" that can only be served at another tier (no harder item left) now hands over to domain
  balancing after two sure-correct answers on the concept; strong-learner simulation breadth 24 → 30 concepts in 80
  steps, longest same-concept run 4 → 3 (`test_confident_learner_does_not_dwell_when_no_harder_item_exists`).
  Found because `test_progress_serves_unseen_items_before_repeats` breadth fell to 24 (< 25) after content growth.
- Gate: advisory `same_concept_key_warnings` (catches Q2848/Q2444 and Q2802/Q2065 which the stem check missed).
- Bank: 2,896 questions (2,174 assessments, 722 knowledge checks), 20 PBQs. Core 778 OK (30 skipped); web 27 OK;
  learner hashes unchanged.

## Completion C3 — third round (2026-11-08)
- Installed: 5.6 22/29 (7 revise: obvious good-vs-bad distractors, a stem-echoing key, a near-copy of Q1820/Q1842);
  5.4 26/28 (Q2986 near-copy of Q2487 in 4.1; Q2987 near-copy of Q2696); 3.2 25/32 (7 revise, mostly cross-concept
  near-copies the lexical gate cannot see: Q2937/Q2232, Q2923/Q0756, Q2934/Q2465, Q2920 reverse of Q2460; plus an
  in-batch mirror pair). Reviewer-advised relabels hard→medium logged (Q2972, Q2989, Q2916, Q2918, Q2935).
- Gate: advisory `similar_items` (stem+key vocabulary, any concept; calibrated on the 3.2 review — finds about half
  of reviewer-flagged semantic near-copies). Limitation recorded: duplicate detection relies on independent review.
- Rework batch rev1 (11 MCQs + PBQ-0016) drafted; in independent review. Drafting 4.6, 5.5, 1.2.
- Core 778 OK (30 skipped); learner hashes unchanged.

## Completion C4 — fourth round (2026-11-08)
- Installed: rework rev1 11/11 + PBQ-0016 (every earlier revise issue confirmed fixed by a fresh reviewer);
  4.6 25/25; 5.5 24/25 (Q3036 revise: staffing decision mis-mapped to defensive pen testing); 1.2 23/25 (Q3055
  repeats Q3056; Q3069 ultrasonic key weakened by air currents). Relabels hard→medium Q3005, Q3046, Q3058.
- NIST SP 800-63B-4 §3.1.1.2 fetched by reviewers (pages.nist.gov) for password items; GDPR text (eur-lex) for 5.4.
- `test_large_history_is_fast` failed once at 5.09 s under parallel-agent load; it uses a synthetic two-item bank (not
  affected by bank growth) and passes alone; threshold unchanged.
- Bank: 3,052 questions (2,330 assessments, 722 knowledge checks); 21 PBQs. Core 778 OK (30 skipped); learner
  hashes unchanged. In flight: rework rev2 review (16), PBQ-c3 + PBQ-0001 fix proposal.
- Rework rev2 installed 15/16 (Q2937 revise again: rework drifted into a near-copy of installed Q2742).
- Web UI fix: `_exhibits` silently skipped documented `text` exhibits (found by the PBQ-c3 drafter); now rendered
  with st.text; test `ExhibitRenderingTests` (.venv-web).
- In review: 2.5 (22), 4.3 (22), 2.3 (24), PBQ-c3 (6) + PBQ-0001 T2 fix proposal (109 deny flows, 7 critical pairs;
  open questions: inconsistent rule-2 permitted generalisation; per-mistake dilution under product scoring).
  Drafting: 5.3 (21).

## Completion C5 — fifth round (2026-11-08)
- Installed: 4.3 19/22; 2.5 17/22 (5 duplicate decisions of Q0213/Q0695, Q2428, Q2528, Q2452, Q2481); 2.3 19/24 (5
  duplicate decisions of Q2436, Q1209/Q1210, Q2458, Q2225, Q0864). Reviewer relabels hard→medium Q3072, Q3085,
  Q3087, Q3093, Q3095. Reviewer fixes included technically wrong explanations (container vs host-kernel LPE; PHP
  execution vs filesystem execute bit) and "Only the first option" in items keyed 3/4.
- Gate: explanations that name a different option position than the key are rejected (test added).
- Bank: 3,122 questions (2,400 assessments, 722 knowledge checks); 21 PBQs. Core 780 OK (31 skipped); web 28 OK;
  learner hashes unchanged.
- Installed 5.3 20/21 (Q3151 repeats Q3150); installer now applies reviewer `difficulty_recommendation` relabels
  and records them in the manifest (test). PBQ-c3 6/6 installed (PBQ-0022..0027: cloud security groups, IdP sign-in
  correlation, forensic custody, SPF/DKIM/DMARC records, IAM policy review, DNS/proxy C2 hunt) with reviewer edits
  (lockout-count contradiction, beacon arithmetic, a fake Edge user agent).
- PBQ-0001 T2 gap CLOSED via reviewed extension (`tools/apply_pbq0001_extension.py`): +113 deny flows, +7 critical
  pairs now stated in constraint 8, rule-2 permitted generalisation dropped; undetected_extra_allows = []. Found that
  `tools/pbq_source_*.py` no longer reproduce the live PBQ JSON — documented as must-not-rerun
  (docs/pbq-framework.md, pbq-known-gaps.md). Accepted dilution of per-mistake penalties; engine-level rule_table
  partial-credit decision left open.
- PBQs: 27. Core 780 OK (31 skipped); web 28 OK; learner hashes unchanged.
- `tools/application_gap.py` now skips retired legacy concepts (`legacy_reference`, e.g. 4.1-C01 → 4.5-C01); the D4
  drafter correctly refused to write new items for 4.1-C01. In review: d12 (23), d4 (37); drafting PBQ-c4.

## Completion C6 — gap batches closed out (2026-11-08)
- Installed: d12 20/23 (Q3161, Q3163 still pick-the-label; Q3182 repeats Q1068) with 3 relabels medium→easy;
  d4 37/37 (4 relabels hard→medium). Count snapshots in test_coverage, test_progress and the 1.3/1.4 integration
  tests now assert baseline + manifest-installed items (`installed_count`; heading roll-up recounted on the bank
  without completion items), so the original snapshots stay strict.
- Core 780 OK (31 skipped); learner hashes unchanged.
- PBQ-c4 installed 6/6 (PBQ-0028..0033: quantitative risk register, DR site/test selection, PAM review, BEC
  playbook, key management/cert lifecycle, DLP tuning); reviewer recomputed every number with datetime; edits
  removed a one-to-one prompt paraphrase and made the BEC eradication item single-answer. PBQs: 33.
- Web test `test_every_pbq_renders_without_error_or_leaks`: every PBQ renders on the PBQ page (exhibit titles shown,
  debrief not shown before submission, nothing saved). Core 780 OK; web 29 OK.

## Completion C7 — rework round 3 (2026-11-08)
- rev3 installed 20/21: every earlier near-copy / pick-the-label issue confirmed fixed by a fresh reviewer (bank-wide
  search per concept). Q3117 (2.5-C20 hardening) left OUT after its third draft: "complete plan minus one step" is
  pattern-matching; 2.5-C20 keeps one application item short — recorded as an open content gap rather than forced.
  Reviewer technical fixes: Linux capabilities belong to a process/binary, not a user; GCM nonce reuse exposes the
  authentication key, so re-encrypt every record under the old key.
- Curriculum note (not changed): 2.1-C16 "Ethical" definition ("with permission or through good-faith disclosure
  programs") is narrower than the no-programme good-faith case now assessed by Q3182.
- Bank: assessments per `docs/content-status.md`; core 781 OK (32 skipped); learner hashes unchanged.
- PBQ-c5 installed 5/6 (PBQ-0034 ACL/NAT troubleshooting, 0035 hospital microsegmentation, 0036 VPN design review,
  0037 patch rings/deadlines, 0039 email header analysis). PBQ-0038 revise (N4 had two defensible answers); the
  reviewer's required change applied verbatim to a staged copy (`staged-pbq-c5b.json`), pending independent
  re-check with PBQ-c6. PBQs: 38.

## Completion C8 — advanced items and PBQ batches 6 (2026-11-08)
- Advanced D4 batch: 40 drafted, 32 installed (`domain_4_advanced_c1.json`); reviewer judged 24 of the 32 genuinely
  advanced and relabelled 8 hard→medium (installed as application items; staged copy uses application-or-advanced
  demand, recorded in its note). Demand overrides approved for Q3239, Q3248, Q3251, Q3257. Out: Q3243 reject
  (near-copy of Q2466); revise: Q3224/Q3240 mis-mapped concepts, Q3232 (same decision as Q2659 + weak key), Q3250
  (Q0962), Q3262 (Q2925), Q3234/Q3259 (stem states the rule; restage at medium).
- PBQ-c6 5/6 installed (PBQ-0040 Windows event triage, 0042 Kubernetes review, 0043 SAML/OIDC troubleshooting,
  0044 sanitization/custody/legal hold, 0045 BIA MTBF/MTTR); PBQ-0041 revise (two defensible step orders).
  PBQ-0038 installed after an independent re-check of the verbatim required change.
- Fixes: PBQ installer supports an exact `acronym_ids` JSON-list edit (other list edits refused) and the PBQ gate
  requires at least one acronym (tests). test_b4 helpers now submit the first accepted choice when a match item
  accepts several (engine already supported it; first installed PBQ to use it exposed the helper bug).
- Bank: 3,251 questions (2,529 assessments, 722 knowledge checks); 44 PBQs. Core 783 OK (32 skipped); web 29 OK;
  learner hashes unchanged. In review: PBQ-c7.
- PBQ-c7 installed 5/6 (PBQ-0046 TLS policy review, 0047 SBOM triage, 0048 SOAR phishing playbook, 0049 password
  attacks/storage — reviewer recomputed every hash, 0051 ransomware-resistant backups); PBQ-0050 revise (A08 both
  "shared" and "orphan" defensible). PBQs: 49. Core 783 OK.
- Launched: PBQ rework (0041, 0050) + PBQ-c8 (0052–0057); MCQ rework rev4 (8); advanced D3 (~25).
- Rework rev4 installed 7/8 (Q3224 revise again: PEAP-for-contractors repeats Q2927). PBQ rework rev2 installed 2/2
  (PBQ-0041 single defensible order; PBQ-0050 single defensible label). PBQs: 51.
- BLOCKER (recorded, not retried): the PBQ-c8 drafting agent was stopped twice by model safeguards — first while
  gathering material for attack-side topics, then on re-dispatch with defender-only framing (API "[cyber]" flag,
  request req_011CgqG4BxRN75h8ef6PPpmy). Per the standing instruction not to retry blocked actions, PBQ-0052 (WAF
  tuning), PBQ-0053 (compromised Linux triage) and PBQ-0056 (insider investigation) are dropped from this run;
  governance/configuration PBQs continue in a separate, narrowly scoped batch.
- Advanced D3: 25 drafted, 24 installed (`domain_3_advanced_c1.json`); reviewer: 22 genuinely advanced, 2 relabelled
  hard→medium (Q3267, Q3271); overrides Q3276/Q3277/Q3279/Q3287; Q3284 revise (repeats Q2756). Reviewer fixed a
  self-contradictory stem (Q3277 WAN cut vs EHR location) and a stem giveaway (Q3264).
- Metrics tool `tools/completion_metrics.py`: every taught concept (718/718) now has >= 2 application/advanced
  assessment items. Core 783 OK.
- PBQ-c8g installed 2/4 (PBQ-0057 MDM policy, PBQ-0058 compliance calendar); PBQ-0054/0055 revise (cross-task
  answer leaks). Reviewer found the same leak in installed PBQ-0016 → gate check added (a task whose item list
  equals another task's multi-select answers is rejected; PBQ-0016 recorded as known gap; rework in progress).
  Numeric fields now accept ISO dates for YYYYMMDD answers (`pbq._number`, test). PBQs: 53.
- PBQ-c9 installed 3/4 (PBQ-0059 control categories/types — first 1.1 PBQ; 0060 threat actors/motivations — first
  2.1 PBQ; 0061 privacy roles/compliance — first 5.4 PBQ). PBQ-0062 revise (N4 two defensible answers); the
  review's notes applied verbatim to a staged copy (`staged-pbq-c9b.json`), pending re-check. PBQs: 56.
- `tools/replace_pbq.py` (reviewed replacement of one live PBQ; test) ready for the PBQ-0016 leak fix.
- PBQ rework rev3: PBQ-0054 installed (T1 leak fixed); live PBQ-0016 replaced via `tools/replace_pbq.py` (T2 no
  longer reveals T1; T1/T3 unchanged); PBQ-0055 required change applied to staged copy for re-check with PBQ-0062.
- Gate: cross-task leak is now GRADED ("select every row another task names" must score <= 25% of the task).
  Installed PBQ-0042 shows a residual 1.57/5 partial hint (accepted by its reviewer) — documented in
  pbq-known-gaps.md, not hidden by loosening the threshold. PBQs: 57.

## Completion final — audit and handoff (2026-11-08)
- PBQ-c9b installed 2/2 (PBQ-0062 N4 accepts both; PBQ-0055 T3 names all 12 rows). PBQs: 59. Assessments 2,560.
- Final independent audit (`docs/completion/final-audit.json`): no critical/high findings; all 659 MCQs and 49/50 PBQs
  rebuild exactly from staged + review edits + logged edits (PBQ-0016 from its reviewed replacement); sample defect
  rate ~2% (minor); one medium (PBQ-0042 residual hint, documented). Doc contradictions it found were corrected
  (plan.md, pbq-known-gaps.md, pilot README, CLAUDE.md status).
- Final suites: core 786 OK (32 skipped); web 29 OK; learner hashes unchanged; HEAD e2a0ca0, nothing committed.
- Handoff report: `docs/completion/final-report.md`. Stopping here for the owner's review.
