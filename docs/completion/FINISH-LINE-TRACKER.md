# Finish-line tracker — Security+ SY0-701 Adaptive Mastery Study Engine

Owner directive: "SECURITY+ ENGINE — AUTONOMOUS FINISH-LINE DIRECTIVE" (2026-11-12, pasted). Scope = the agreed
scope only: Security+ SY0-701 adaptive mastery for the owner's own exam preparation. Out of scope: premium redesign,
commercialisation, multi-certification.

**Resume rule.** After any interruption, read this file first, then the last entries of `resume-checkpoint.md`. Do not
repeat a milestone marked DONE. The "Next executable task" line at the bottom is authoritative.

Authority (unchanged): no commits/pushes/merges/deploys, no destructive git, no learner-data changes (`data/user`
hashes progress `5bc5c31d…`, history `aa06d385…`), no paid APIs, no Claude Handoff project edits, no irreversible
migration, no unresolved product-policy decisions. Formal Codex cycles (14 of 18 used) are reserved for stable release
candidates (design §5.9). Content tools are never executed against the live tree in tests.

Status words: DONE (tests + review recorded) · DONE-LOCAL (tests pass; independent review pending) · IN PROGRESS ·
TODO · BLOCKED-OWNER (needs a decision listed in §B) · DEFERRED (out of finish-line scope, with reason).

## A. Milestones

| Id | Milestone | Depends | Priority | Acceptance criteria | Status | Evidence / review |
|---|---|---|---|---|---|---|
| FL-00 | Safety reconciliation | — | P0 | stale background tasks stopped; hashes; worktree unchanged | DONE | 5 stale watchers from earlier sessions stopped 2026-11-12; owner Codex terminals left alone; 476 uncommitted paths; hashes unchanged |
| FL-01 | Study Release landing page = Study (owner decided in this directive, Phase 4) | — | P1 | release ON opens on "Study"; OFF unchanged (Dashboard); AppTest + browser tests updated, failing first | DONE-LOCAL | §C 2026-11-12 #1; web 114 OK, browser 34 OK |
| FL-02 | S0 contract: record types, rule registry, invariants, interim policy values as named inputs | design §4.2 | P1 | `docs/completion/evidence-refactor/contract.md`; interim values = today's behaviour | DONE-LOCAL | §C #7 |
| FL-03 | S1 acceptance tests (design §5: HA, HR, INV, MEM, PBQ, MOCK, VER, DIFF) | FL-02 | P1 | tests exist; those encoding known defects fail for the stated reason; others pass | TODO (partial coverage exists from rounds 11–14 and today's VER/ownership tests) | |
| FL-04 | S2 typed events + shadow ingest | FL-03 | P1 | differential vs `accept_rows` on whole corpus = registered differences only; I1/I2/I3 property tests green | DONE-LOCAL (MCQ+PBQ rows) | §C #7; review pending |
| FL-05 | S3 mock + ledger typing | FL-04 | P1 | CYC14-01/03/05 by construction; MOCK-01..10 in shadow | DONE-LOCAL (shadow; reviewed) | §C #9, #14–#16; Codex advisory-s3fix2 PASS; final gates green on tree afb8404436a6242b |
| FL-06 | S4 ledger queries + exemption as one pure function (rule A default) | FL-04 | P1 | CYC14-02 (DONE-LOCAL today); T1–T6 tables per rule | DONE-LOCAL (shadow); gates running; review pending | §C #17; CYC14-02/04 VERIFIED-FIXED by advisory-v2 |
| FL-07 | S5 consumer switch-over (10 steps, design order) | FL-04..06 | P1 | per step: core suite green; corpus diff explained; DIFF-04 byte-identical | TODO | |
| FL-08 | S6 content versions | — | P1 | writer + registry (DONE-LOCAL); VER-09 roots (DONE-LOCAL #2); VER-01 per-tool fixture runs; legacy rule + backfill | PARTIAL; legacy rule/backfill BLOCKED-OWNER (P-1, P-2) | advisory-v1..v3 |
| FL-09 | S7 delete dict paths; AST guards in ban mode | FL-07 | P1 | full core/web/browser green; mutation sensitivity | TODO | |
| FL-10 | S8 fresh internal review + frozen snapshot + formal Codex cycle 15 | FL-09, owner P-1..P-3 or explicit waiver | P1 | design §5.9 exit criteria 1–9 | TODO | |
| FL-11a | PBQ correctness + scoring remediation (42 findings) | FL-08 writer | P1 | engine `must_precede`/`required_endpoint` failing-first; staged replacements; Codex re-review; applied via replace_pbq; suites green | DONE-LOCAL (42/42 applied; Codex round 4 PASS; core/web/browser green) | §C #4, #10-#13 |
| FL-11 | Content quality continuation | FL-08 writer (DONE-LOCAL) | P2 | further sampled passes, lesson-definition source checks, duplicate/contradiction scan, PBQ grading re-check; each change via the recording tool; AI vs source vs human clearly labelled | TODO | today: 260 items sampled, 0 wrong keys |
| FL-12 | Student experience checks (Phase 4 list) | FL-01 | P2 | each Phase-4 requirement mapped to a passing test or a documented limitation | TODO | |
| FL-13 | Final acceptance gates + student-readiness report | all | P0 at end | directive Phase 6 list | TODO | |
| FL-14 | Structured lesson completeness (owner-approved 2026-11-14; gap check `gap-check-20261114.md` L-1..L-3) | FL-11 | P1 | Domains 3 and 5 (3.1–3.4, 5.1–5.6) deepened to at least the instructional depth of Domains 1/2/4: beginner explanations, concrete scenarios, accurate CompTIA terms, worked examples, comprehension exercises, concept relationships; official topics still fully covered; new/revised content mapped to source evidence and labelled AI-reviewed; lesson exercises shown in the web lesson UI; Study page note no longer points to experimental pages; practice/selection/remediation preserved; regression tests; full gates; one independent read-only Codex advisory review | **CONTENT APPROVED — AUTHORING TOOL REMOVED** (2026-11-16, removal review CONFIRMED A/B/C; not an unconditional PASS; open against removed implementation: U-01, U-02, C-01, C-02; new D-01 low open) — history: r6 re-review FAIL 2026-11-16: 2 medium OPEN (ADVFL14U-01/U-02, category (b), internal authoring tool only), 0 low; converging 22→17→7→4→2, material 20→12→6→4→2; all 26 previously resolved retained; **all 10 lessons ACCEPT** incl. 3.2 diagram; restricted approval NOT met (C4/C5 NO); containment review NOT CONFIRMED (A, C: ADVFL14C-01 high open); authoring tool REMOVED 2026-11-16 (U-01/U-02/C-01/C-02 open against the removed implementation); modules stay agent_draft; S4 NOT started; r7 needs owner authorisation) | §C #18–#40; `codex/advisory-fl14r6-20261116-result.md` |
| FL-14-F1 | FL-14 follow-up: **Web exercise feedback through a properly designed, scanner-approved rendering path — design proposal required; not implemented.** | FL-14 | P2 | a design proposal (how exercise feedback is produced and rendered without weakening the reveal-gate scanner) approved by the owner before any implementation | TODO (deferred by owner decision 2026-11-14) | §C #19 |

## B. Owner-pending decisions (genuine blockers; work continues around them)

| Id | Decision | Where explained | Blocks |
|---|---|---|---|
| P-1 | Legacy rule L-a…L-e for fingerprint-less records | design §3.3 | FL-08 legacy side, FL-10 |
| P-2 | Approval of the content-version backfill (content data change) | design §3.3, §4.2 S6 | FL-08, FL-10 |
| P-3 | Permission for the read-only history census of `data/user` (or explicit waiver) | design §3.4 | FL-10 (exit criterion 8) |
| P-4 | B-27 / B-28 exemption rule (A/B/C/E) | policy-brief §1–§2 | trust in mastery; FL-10 prompt scope |
| P-5 | C2 accuracy ratio for "demonstrated" | policy-brief §4 | same |
| P-6 | C9 delayed same-item retrieval | policy-brief §3 | same |
| P-7 | Option B (AI tie-break, Domains 2/3/5) | policy-brief §5 | same |
| P-8 | `mastery_v2` (inactive): freeze or delete | design §6.3 | FL-07 last step |
| P-9 | Classification edges for difficulty/evidence-level relabels; D-1 | design §3.2 item 4 | FL-08 (optional) |
| P-10 | Legacy PBQ rows without responses: keep `legacy_derived` or exposure only | design §6.3 | FL-04 legacy role |
| P-11 | Q5124/Q5233 objective remap (moves mastery attribution) | content-fixes/README | FL-11 |
| P-12 | Commit / push authorisation | — | delivery |
| P-14 | **DECIDED (owner, 2026-11-14): human SME verification is NOT required for the owner's personal study release.** Conditions: every educational item stays labelled "AI-reviewed, not human-verified"; documented independent AI content review, authoritative source checks, official SY0-701 objective alignment, and resolution or clear disclosure of material factual uncertainties are required; unsupported or unverifiable claims are never marked verified; independent external practice exams add readiness evidence but do not replace content accuracy checks. Does NOT waive software acceptance gates, independent code reviews or release-blocking content defects, and is not permission to skip accuracy verification. | owner directive 2026-11-14 | — (decided) |
| P-13 | ADVS3-07 (2026-11-13): may a ledger reveal of UNKNOWN context (`LEGACY_UNKNOWN`) that names an attempt count as that attempt's own showing (exempting it)? Design §2.3 says no (unowned); production and the shadow say yes today. Interim: today's behaviour kept in both paths; contract §1.6. | owner / design decision | interim = today |

## E. Phase 4 (student experience) requirement map (FL-12)

| Requirement | Status | Evidence / gap |
|---|---|---|
| Study Release as default landing page | DONE-LOCAL | FL-01; `test_web_study_release`, `test_study_release`, browser `test_study_release` / `test_journey` |
| Functional practice and mock exams | DONE (tests) | browser `test_modes` (4 fixed forms), `test_mock_exam` (timer, resume, submit), `test_journey`; AppTests |
| Reliable answer feedback | DONE (tests); PBQ content under repair | reveal-gate tests, browser journey (explanation for every option). PBQ feedback/scoring defects: FL-11a |
| Confidence ratings | DONE (tests) | `test_web_app.test_quiz_requires_confidence_before_reveal_and_saves_once`; browser journey |
| Weakness identification | GAP (experimental only) | reliable pages give per-session per-objective breakdowns; the cross-session view (Weak areas, Objective Mastery) is mastery-based and experimental. Trustworthy version = FL-07 step 1 (progress figures on the typed ledger) |
| Spaced repetition | EXPERIMENTAL | Spaced Review schedule is a mastery consumer: FL-07 + owner policies P-4..P-6 |
| Accurate progress tracking | PARTIAL | saved-answer counts and raw scores reliable; analytics experimental (FL-07) |
| Transparent readiness indicators | DONE as labelling | readiness/tracker/planner labelled EXPERIMENTAL — UNVERIFIED (web + CLI); exam readiness NOT VERIFIED |
| Reliable session persistence | DONE (tests) | locked idempotent appends, mock resume (browser), open-session documents, fail-closed corrupt files (browser seeded/edge) |
| Clear experimental labels | DONE-LOCAL | web banner + sidebar marks; CLI banner (multi-hour session) |
| Clean navigation | DONE-LOCAL | grouped sidebar, every page reachable by unchanged name (AppTest) |

## F. Operating rules (owner)

| ID | Rule | Since | Scope and status |
|---|---|---|---|
| OR-1 | **Never run two full gate runs concurrently.** | 2026-11-17 (owner decision, FL-13 Study Release Readiness Report) | Temporary **operational mitigation for ADVS4T-01**. It is not a code fix and does not resolve the finding. ADVS4T-01 stays OPEN until S4 is explicitly reopened (S4 = SHADOW — NOT ACCEPTED, FROZEN). |

## C. Cycle log (newest last)

**#1 FL-01 (2026-11-12).** `study_release.LANDING_PAGE = "Study"`; `web_app.run()` opens on it when the release is ON.
Failing first: `test_web_study_release` sidebar test (AttributeError, then value). Found and fixed a latent defect
exposed by the change: `import web_app` (done by 5 test modules for helpers) executed the whole app in Streamlit bare
mode at import time; with a form on the first page this left the form attached to Streamlit's global main container
and 16 later AppTests in the process failed ("Forms cannot be nested"); it also drew the app against the default data
directory. Fix: `if __name__ == "__main__": run()` (both `streamlit run` and AppTest execute the file as __main__);
regression test `test_importing_web_app_draws_nothing` (leak reproduced by probe before the fix: main container form
`form-kc-Q0142`). Test helpers in `test_web_study_release`/`test_web_app` no longer assume Dashboard is first; browser
tests journey-01, study-release-01 and seeded-15 now check Study first, then open the Dashboard; release-OFF test
asserts Dashboard still lands. Results: web modules (study_release, web_study_release, web_app, web_br_fixes,
web_phase1, mastery_v5, web_modes) Ran 114 OK (skip 1); browser `run_e2e.sh` Ran 34 OK, data/user unchanged.
Review: not yet independently reviewed (batch with next advisory review).

**#2 FL-08 VER-09 (2026-11-12).** Gap: `revision_integrity` ignores items absent from the content baseline ("new"),
and `new_items`/`new_pbqs` never added them, so an unrecorded edit to a newly installed item went undetected until the
baseline was regenerated. Fix: `content_versions.baseline_for` (live/temp rule as `ledger_for`), `add_roots` (root =
loaded-view fingerprints; an existing root is never replaced), `unrooted` (every installed item must have a root);
`new_items.install`/`new_pbqs.install` write baseline roots + item file (+ subskills) + manifest in ONE
`content_versions.commit` (rollback on failure); `content_baseline.py --check` reports unrooted items. Failing first:
`tests/test_ver09_roots.py` 12 tests (4 failures, 8 errors) → OK. Existing tests changed (reason in file): the 6
temp-dir install calls in `test_new_items`/`test_new_pbqs` now pass a temp `baseline_path`. Targeted: ver09, new_items,
new_pbqs, content_versions, round13 Ran 84 OK. Live: 0 unrooted (5,224 MCQs, 77 PBQs); `content_baseline --check` agree.
No live content written. Review: pending (next advisory batch).

**#3 DIFF-04 selection pin (FL-07 guard, 2026-11-12).** `tools/diff04_selection_pin.py` + `tests/test_diff04_
selection_pin.py` + golden `tests/fixtures/diff04_selection_golden.json.gz`: 175 corpus histories x (4 fixed forms x 2
seeds + a whole-objective-2.1 plan that orders 290 already-seen items and pins 340 shortfalls) + Sequential next step
for 3 objectives; spacing holds pinned in every plan. Deterministic (two runs identical); the frozen snapshot
snap-advp-20261112's engine produces the identical golden (tool fixed to let PYTHONPATH win over the repo src).
Ran 2 OK (401 s). Every later refactor stage must keep it green.

**#4 PBQ content reviews (FL-11a, 2026-11-12).** Codex advisory reviews of all 77 PBQs (sample 24 + batches 26/27):
33 CORRECT, 22 DEBATABLE, 22 WRONG, 42 findings (9 high). Main class: order tasks give 86–90% credit to orders that
break a mandatory prerequisite (14 tasks). Triage + plan: `docs/completion/pbq-fixes/README.md`. Owner-visible
consequence recorded there (any PBQ change voids prior attempt credit for that PBQ, existing rule). Concept-declaration
findings (0007, 0049, 0073) → owner (P-11 class).

**#5 FL-11a step 1, engine (2026-11-12).** `pbq.py`: order tasks may declare `must_precede` [[earlier, later]] +
learner-visible `prerequisite_rule` (a reversed pair zeroes the task, names the broken prerequisite, voids subitem
credit; other ordering errors keep partial credit; pairs hidden from the public view); rule tables may declare
`required_endpoint` (a rule naming that host as neither side is a structural error). Web and CLI show the
prerequisite rule before answering. No live PBQ declares either field yet (asserted), so grading of all 77 is
unchanged. Failing first: `tests/test_pbq_prerequisites.py` (7 failures → 15 OK). PBQ modules + exam_cli Ran 86 OK.
Step 2 (staging corrected PBQs) dispatched to a content agent (staging dir only, no live writes).

**#6 FL-11a step 2-3 (2026-11-12).** Content agent staged 42 PBQ revisions (`docs/completion/pbq-fixes/staged/`;
ORD 14, RT 3, KEY 11, EXPL 13, plus 0078 outside the triage table, flagged); CON findings not staged (owner).
`tests/test_pbq_fix_staging.py` (gate pass, references full marks, 23 probes met on staged and NOT on live, diff limited
to declared paths, ids unchanged): coordinator rerun Ran 24 OK (with prerequisites tests). Nothing live written.
Extra metadata flagged: `competency` added to 0001/0002 (gate requires it); new subitems (0048 approve, 0067 F57–F96)
unmapped in pbq_subitems.json until mapped. Codex re-review `advisory-pbqfix-20261112` on snap-advpf-20261112 running.

**#7 S2 delivered + PBQ apply round 1 (2026-11-12).** S0/S2 implementer: `contract.md` (24 row-rejection rules,
14+4 verdict blockers, proposed S3/S4 rule groups), `evidence_schema.py`, `evidence_ingest.py` (shadow; reuses
evidence.py's rule functions; union-find identity groups; policies as frozen named parameters at today's values),
`tests/test_refactor_s2_ingest.py` Ran 21 OK (differential vs accept_rows on 175 corpus histories + ≥400 mutants: 0
differences; I1 1,200 / I2 1,000 / I3 1,000 property cases; writer round trip 0 rejections; rule-registry meta-test;
mutation-sensitivity shown). Its full-suite run (concurrent edits) exposed two coordinator defects, now fixed:
`tests/test_modes7_repairs.load_web_app` cut a bare trailing `run()` (31 errors after the FL-01 guard) → executes the
whole file under a non-main name; registry test lacked `diff04_selection_pin` → classified non-content. 7 other
failures did not reproduce: affected modules Ran 189 OK. Defects reported by S2 (not fixed yet): `answered_at` typed
but never parsed as a time (imported rows only); 6 MCQ field-type checks no writer uses; PBQ `mode`/`record_type`
values unchecked → FL-05 backlog.
Codex re-review of the 42 staged PBQs: 22 ACCEPT, 20 REVISE (ADVPF-01..08; 2 high). The 22 accepted were APPLIED via
`replace_pbq` (ledger 41 → 63 rows, 22 `replace_pbq`), `content_baseline --check` agrees, reports regenerated,
`AppliedRevisionTests` checks live = staged. Earlier attempts at those 22 PBQs are now historical practice (OQ-1).
Round 2 for the 20 dispatched to the content agent. Clean full core suite running (scratchpad/full4).

**#8 Advisory v4 + fixes (2026-11-12).** Codex `advisory-v4-20261112` (snap-advv4; NOT a formal cycle): FAIL with
4 findings, all fixed: ADV4-01 (medium) DIFF-04 pinned only Sequential's first level → pin now covers all four levels
+ the saved-current-item re-check (wall-clock `shown_at`/attempt ids stripped; remediation NOT pinned: it needs a
wall-clock-stamped answer — residual gap), golden re-recorded; current tree == snap-pre-pbqapply engine; Codex's
mutant now gives 70 differences on 7 histories (was 0). ADV4-02 (medium) shadow `freeze` recursion + lost duplicate
count → iterative freeze, every copy accounted; regression test fails on the snapshot code, passes now. ADV4-03 (low)
baseline path colliding with an output → `content_versions.require_distinct` in both installers + test. ADV4-04 (low)
prerequisite tests assumed no live declarations → pre-feature fixtures + "every live declaration has a recorded
replace_pbq row". Areas verified by Codex: A (landing/guard) PASS, E (22 applied PBQs: integrity, 62 old fingerprint
forms superseded, honest current attempts accepted on all 77) PASS; D: 8,158 grading probes, no crash or
score/regrade inconsistency; 1,032 order cases without new fields identical to the old algorithm.
Full core suite (full4, run DURING concurrent edits): Ran 1690, failures 25, errors 3. Classified: 21 staging-test
failures + 2 prerequisite tests = files changed mid-run / ADV4-04 (fixed); 4 genuine effects of the first PBQ revision
rows: test_round14 assumed every ledger row is an MCQ (3 errors) → MCQ/PBQ rows split + new `PbqRevisionRowTests`;
cyc7 and readiness-acronym tests used fingerprint-less attempts on PBQ-0001 (now revised, so rightly historical) →
use an unrevised PBQ. Affected modules rerun: round14 41 OK, mock_and_readiness 14 OK, cyc7/prereq/S2/staging 63 OK.
A clean full suite is still required (no concurrent edits).
PBQ round 2 (20 files) staged by the content agent (11 staging tests OK; ADVPF-06 decisions documented: one
narrowed to a single key, five kept as genuinely equal answers); Codex re-review `advisory-pbqfix2-20261112` running.

**#9 FL-05 S3 delivered (2026-11-12).** Shadow mock + ledger + session typing in `evidence_schema.py` /
`evidence_ingest.py` (ShowingKind, Showing with owner resolved once via `owner_of`, MockMCQ/MockPBQ with native-link
state, MockSitting, Qualification); 15 record rules + 12 qualification rules + K/O rules; reuses production helpers.
`tests/test_refactor_s3_typing.py` 27 tests: differential vs `readiness.mock_evidence`, `collect_exposures`,
`owner_of`, `previous_exposure` on 175 corpus histories + 240 mock + 400 ledger/session mutants; MOCK-01..08, -10
via production writers, MOCK-09 AST; INV-09/INV-10 1,000 mutants each; I3 120 permutations; registry meta-test;
10 mutants all detected. Registered differences: CYC14-03 typed rejection; unknown item kind rejected in decode;
answered_at validated in shadow (diagnostic only). Coordinator rerun S2+S3 Ran 49 OK; no consumer imports the shadow
modules. Consequence noted: every corpus mock now contains a revised PBQ → `item_superseded_version` (production
agrees; OQ-1): older real mock sittings containing one of the revised PBQs no longer qualify for readiness
(experimental). Reported existing-code observations (not fixed; FL-07 backlog): mock_evidence context with now=None
skips the future shown_at check; reveal_kind trusts a declared kind for an unknown context (design INV-10 says
LEGACY_UNKNOWN → owner/design decision); stable sort by submitted_at can make latest_mocks order-dependent on ties;
mock_pbq_problems keyed by (started_at, pbq) collides for same-start mocks; unknown item kind judged as MCQ;
mock_exams.count includes malformed-id mocks; contract.md §1.3–1.5 to update.

**#10 Process-monitor repair + FL-11a round 2 applied, round 3 staged (2026-11-13).** Status check found no worker
running: all 8 polling shells were hung. Root cause: `until ! pgrep -f PATTERN` waiters match their own command line
(the pattern is in it), so they never exit; the round-2 Codex review had finished on 2026-11-12 16:50 unnoticed.
With owner approval the 7 engine-owned waiters (PIDs 1642240, 1040359, 1039162, 1043092, 1086521, 1087070, 1085549;
command lines verified first) were terminated; the security-plus-actions shell (1612931) was left untouched.
Replacement design: scratchpad `bin/tracked.sh NAME TIMEOUT CMD...` runs CMD as a known child, waits on that PID
only, enforces `timeout --kill-after=30`, and always writes `jobs/NAME.rc` (124 = timed out); it is itself launched
with the harness's background mode, so completion is reported on exit. No pgrep-based waits are used any more.
Round-2 result `advisory-pbqfix2-20261112` (AI, not SME): 13 ACCEPT, 7 REVISE; ADVPF2-01 high (5 order tasks still
over-credit impossible orders), ADVPF2-02 medium (0041/0069 notes narrate the full order). Applied the 13 ACCEPTs
via `replace_pbq` (review JSON `pbq-fixes/review-advisory-pbqfix2-20261112.json`; backup of every touched file in the
scratchpad `round2/backup-*`): 0002 0004 0005 0016 0019 0029 0031 0051 0054 0067 0068 0077 0080. Ledger 63 → 76 rows
(35 replace_pbq). PBQ-0067 subitem rows installed (36 added F57-F92, nothing changed; `validate_subitem_map` clean).
Live == applied file for all 35; reports regenerated; `content_baseline --check`: agree. Learner hashes unchanged.
Round 3: the 7 REVISE files rebuilt with Codex's exact must_precede additions and rule texts (new probes score 0;
0048 probes not live-comparable). `test_pbq_fix_staging` FINDING pattern widened to the ADVPF2 prefix (only that
prefix; reason in file); staging + prerequisite tests Ran 26 OK. Codex `advisory-pbqfix3-20261113` running on
`snap-advpf3-20261113` (7 files only). Clean core + web suites running on an unchanged tree (fingerprint checked
before and after).

**#11 FL-11a complete: all 42 PBQ revisions live (2026-11-13).** Core suite rerun (alone, 9000 s cap; the first
run was stopped because its 5400 s cap was below the last run's 5600 s) on the unchanged tree 19e76b37f8d04d8b:
Ran 1722, failures 5, errors 1, skipped 91, expected failures 2 (5572 s). All six were PBQ-0002 fixtures, which
round 2 revised: cyc8 x3 and round9 x2 built fingerprint-less attempts (now rightly superseded legacy attempts,
OQ-1) → the fixtures stamp `pbq_fingerprint` exactly as every production writer does, negative assertions unchanged;
b4 `test_order_feedback_uses_labels` assumed feedback[0] was the label row (now the prerequisite-broken row by
design) → finds the label row. Modules rerun: Ran 54 OK. Web suite (first run): Ran 108 OK (1 data-conditional skip).
Round 3 (`advisory-pbqfix3-20261113`): 6 ACCEPT applied (0020 0024 0038 0041 0048 0069 + 0048 `approve` subitem);
PBQ-0037 REVISE (ADVPF3-01 high) fixed with Codex's exact proposal; round 4 (`advisory-pbqfix4-20261113`) ACCEPT,
0 findings, PASS; applied. Ledger 82 rows; baseline check agrees; reports regenerated; staged/ empty (42 in applied/).
`test_pbq_fix_staging` FINDING pattern now accepts ADVPF2/ADVPF3 only. Learner hashes unchanged. Final gates (core
alone → web → browser, sequential, PID-tracked) running on tree a403a45be6441561.

**#12 Final gates on tree a403a45be6441561 (2026-11-13; sequential, PID-tracked; fingerprint identical after).**
Web: Ran 108 OK (skipped 1, data-conditional). Browser: Ran 34 OK (data/user sha256 identical before and after).
Core: Ran 1722 in 5375 s, failures 1, skipped 91, expected failures 2. The failure: `test_staged_files_exist`
required a non-empty staged/, which is empty because the remediation is complete. Fixed without weakening: it now
passes only if staged files exist OR exactly 42 are applied; the applied-file test now requires exactly 42 (was
>= 22); a new test requires both carried subitem maps (0048, 0067) to be installed exactly and the live map to
validate. Module Ran 12 OK; in-memory mutant (expected total 43) fails both count checks. Slowest modules:
modes_repair4 1277 s, diff04_selection_pin 782 s, modes_repair5 770 s, b2_adaptive 412 s, round14 365 s (the first
three are exhaustive property tests; 53% of the run). A clean single full core run is in progress (core_final2).

**#13 Clean core gate (2026-11-13).** core_final2 on tree 5d3413d08f02c66c (fingerprint identical after; only
change since a403a45b is tests/test_pbq_fix_staging.py): **Ran 1723 in 6375 s, OK (skipped 91, expected failures
2)**. Skips explained: 86 Streamlit-only (run in the web suite, Ran 108 OK), 1 needs the local CompTIA PDF via
SY0701_PDF (kept local by policy), 4 runtime data-conditional skipTest. Web (108 OK) and browser (34 OK) ran on
a403a45b; the later change is a test-only file they do not import. Learner hashes unchanged. **FL-11a DONE-LOCAL.**

**#14 FL-05 S3 reviewed and repaired (2026-11-13).** Codex `advisory-s3-20261113` (snapshot snap-advs3-20261113):
FAIL, 7 findings (5 medium, 2 low); neutrality PASS. Fixed test-first (`AdvS3ReviewTests`; each new test failed on the
reviewed code): ADVS3-01 shadow PBQ native link reads production's per-(started_at, PBQ) aggregation; ADVS3-02 owner
index holds only answers <= now; ADVS3-03 one tie rule in both paths, (submitted_at, canonical row hash):
**production change** `readiness.mock_evidence` sort key (was file order), helper `evidence.canonical_row_sha`;
ADVS3-04 **production change** `readiness._num` rejects non-finite / float-overflowing numbers (crash before),
`readiness._finite_total`; ADVS3-05 differential compares every qualification field in order + independent pins for
retired / superseded / unknown mock items (both Codex mutants now killed); ADVS3-06 tag-only exclusion with an empty
owner index (`EvidenceLedger.owner_records`); ADVS3-07 contract §1.6 + P-13 (LEGACY_UNKNOWN ownership, owner/design)
+ MockSitting form/auto_submitted deferred to S5. Codex re-check `advisory-s3fix-20261113`: 5/7 RESOLVED; new
ADVS3F-01 (PBQ overflow still crashed via `evidence._num`), ADVS3F-02 (**my regression**: math.fsum changed an honest
46.3% to 46.2%), ADVS3F-03 (boolean scores pinned only by the shared predicate). Fixed: `evidence._num` overflow-safe;
`_finite_total` back to plain `sum` + finiteness check; independent tests (fail on the re-checked snapshot 4/3, and on
the boolean mutant). S2+S3 modules Ran 55 OK before the ADVS3F fixes; AdvS3ReviewTests 9 OK after. Codex
`advisory-s3fix2-20261113` running; then full core + web + browser gates (production code changed).

**#15 S3 re-check 2 PASS (2026-11-13).** Codex `advisory-s3fix2-20261113`: **Overall verdict: PASS**; ADVS3-04 and
ADVS3F-01/02 RESOLVED; 2 low test gaps (ADVS3G-01 `False` scores, ADVS3G-02 hash order not pinned independently).
Honest-data neutrality confirmed by Codex: zero differences across 175 corpus histories (112 mocks; no ties) and 44
readiness/tracker/dashboard histories + 7 fresh honest fixtures. Both lows closed in tests (both boolean values in
both fields and predicates on a consistent incorrect answer; expected order computed from ascending canonical hashes);
the False-is-zero and reversed-hash mutants now fail. Final gates running (core alone → web → browser).

**#16 Final gates green; fast suite delivered (2026-11-13).** Final gates on tree fingerprint afb8404436a6242b
(unchanged before and after; learner hashes unchanged): core alone Ran 1732 in 5573 s OK (skipped 91, expected
failures 2), web Ran 108 OK (skipped 1), browser Ran 34 OK. FL-05 S3 → DONE-LOCAL (reviewed). Owner-approved fast
regression suite `tools/fast_suite.py` (development-time only; `docs/completion/fast-suite/README.md`): verified
per-file SHA-256 baseline `docs/completion/fast-suite/verified-baseline.json` (initial one = that gated tree, 535
files), filesystem change detection, fail-closed fallback to the full gates, DIFF-04 trigger; `tests/test_fast_suite.py`
29 tests, 5 mutants killed. Full gates stay mandatory at stage exits, before evidence-counting Codex reviews, after
content batches and for the final student-readiness report.

**#17 FL-06 S4 delivered in shadow (2026-11-14).** `evidence_queries.py`: `LedgerQueries` (previous / unit-previous
showing, shown-between, sitting answers, own-showing exemption, qualification, mate reveal, verdict / first_attempt)
over typed events, and `exempt(showing, answer, queries, rule)` as the one exemption function; rules A/B/C/E by
letter or name, default rule A (interim, P-4 owner-pending). Status derivation injected from `EvidenceContext.judge`
(the round-14 B4 guard forbids `attempt_verdict` calls outside evidence.py; the fast suite caught my first draft).
PBQ events now carry `session_id`. `tests/test_refactor_s4_queries.py` 9 tests: corpus differential (175
histories, 4 rules x 2 uses, sitting answers, every owned showing's exemption) zero differences; T1-T6 table per rule
from the shadow, every shadow verdict = production; CYC14-02 by construction; while-open reveal; neutrality (no
production import of shadow modules). 7 mutants killed (1 survivor fixed with a new test). Production helpers NOT
rewired to wrappers: deferred to S5 with reason (contract §1.7). S2 22 / S3 36 / S4 9 OK. Fast suite: two real
failures found and fixed (tool registry; source guard). Stage-exit full gates running via `tools/fast_suite.py gates`.

**#18 Checkpoint commit + P-14 + FL-14 implemented (2026-11-14).** Local checkpoint commit `22ac353` (S4 shadow state;
gates passed; Codex S4 FAIL, 6 open; not approved, not student-ready). P-14 recorded as DECIDED. FL-14: all 261
concept explanations of 3.1–3.4 and 5.1–5.6 rewritten for beginners (median 77–98 words, minimum 67; was 30–42),
+1 worked example and +1 exercise per objective (now 3 and 3), via the new recording tool
`tools/apply_lesson_depth.py` (lessons_only; staged files and before/after hashes in `docs/completion/fl14/`).
Definitions, misconceptions, exam cues, sources, sections and all questions unchanged; lessons carry no answer
evidence, so no learner history or mastery figure changes. The 10 modules are now `agent_draft` (UI: "draft
(agent-written, not independently reviewed)"; content-status 18 complete_reviewed / 10 complete_unreviewed) until an
independent review is recorded. The acronym gate caught one regression (SAN dropped from 3.4); fixed by recorded
corrective revision r2. Web: Study page Exercises tab (`render_exercises`, `curriculum.exercise_feedback`, unsaved);
Study note now names Sequential Learning / Objective Test. Tests: `tests/test_fl14_lessons.py`, curriculum and web
AppTests, browser `test_study_release.test_02b`.

**#19 FL-14 gate failure, owner decision and re-scope (2026-11-14).** The first FL-14 core gate (21:19:56Z–22:50:21Z,
tree 41d9bcdca709da69) FAILED, 2 failures: `test_reveal_gate.GateScanTests.test_web_app_obtains_feedback_only_through_the_gate`
and `test_round11_workflows.Modes1002ScannerFormsTests.test_forms_are_caught_and_live_page_is_clean`, both reporting
"render_exercises names the key field 'explanation' outside the renderers". Root cause: the new web exercise grader
rendered exercise explanations outside the four approved renderers, which accept only reveal-gate payloads; the
targeted pre-gate selection had not included these scanner tests. No existing approved renderer fits exercise
feedback without changing the scanner or evading it, so development stopped and options were proposed. **Owner
decision (2026-11-14): FL-14's current scope is prompt-only web exercises; web exercise feedback is DEFERRED**
(FL-14-F1). `render_exercises` now shows prompts and choices read-only (no answers, explanations, verdicts, inputs or
buttons); `curriculum.exercise_feedback` removed; CLI `--exercise` unchanged (it checks an objective's first exercise
only, so EX02/EX03 have no answer-checking path until F1). Scanner and its tests unchanged. Targeted validation passed:
reveal-gate and round-11 scanner tests, lesson/content tests, web AppTests, browser Study Release 8/8.

**#20 FL-14 gates green (2026-11-15).** After the re-scope (#19): full gates 04:17:26Z–06:26:17Z on tree
892e9884652d733b, unchanged before and after; core Ran 1783 OK (skipped 93, expected failures 2), web Ran 110 OK
(skipped 1), browser Ran 35 OK; learner hashes unchanged (5bc5c31d / aa06d385); verified baseline updated (541 files,
tree 0cdff520614f57de). Original failure, root cause and fix: #19. Next: local checkpoint commit, then the independent
read-only Codex FL-14 review.

**#21 Codex FL-14 review FAIL (2026-11-15).** Local checkpoint commit `989429f` (FL-14; gates green). Independent
read-only review `advisory-fl14-20261115` on snapshot `snap-advfl14-20261115` (1,876 manifest entries verified):
critical 0, high 0, **medium 20, low 2, all OPEN**. ADVFL14-01..18: factual or precision errors in rewritten 3.x/5.x
explanations, exercises (3.1-EX03 air-gap items; pre-existing 3.3-EX01 item 1; 5.3-EX01 item 3) and two worked examples
(3.2, 5.4); -19/-20 (low) unsupported claims; -21/-22 recording-tool atomicity and duplicate-objective defects. Accepted
by the reviewer: beginner depth, current official coverage, honest labelling, student interface (prompt-only tab,
scanner unchanged), 5.2 arithmetic. Stopping condition met (mediums affect lesson correctness): FL-14 corrections and S4
remediation NOT started; awaiting owner authorisation.

**#22 FL-14 corrective remediation r3 (2026-11-15, owner-authorised).** Recovery after a Windows restart: scratchpad
lost (raw gate logs, snapshot copy); prior gates confirmed from committed evidence (verified baseline in `989429f`:
core 1783 OK, web 110 OK, browser 35 OK; browser unittest log); working tree source = verified baseline; learner hashes
unchanged. All 22 findings of `advisory-fl14-20261115` addressed; dispositions in `docs/completion/fl14/corrections-r3.md`
(FIXED BY IMPLEMENTER, NOT CLOSED until independent re-review). Tool `apply_lesson_depth.py`: transactional batch
(record validated first, frozen staged bytes, backups + journal, full byte-for-byte rollback, `recover()` after a
crash), duplicate objective/target refusal, in-place corrective edits (worked examples, exercise items with mandatory
`key_changes` reasons, examples/misconceptions/exam cues, comparison points, summary; definitions not editable).
Corrections applied as r3 to all ten modules (still `agent_draft`). One lesson-exercise key change documented
(3.1-EX03 item 6); no graded bank key changed; 9 bank items with related wording listed for FL-11. Pre-FL-14
reference copies (from `22ac353`) added for the re-review. Tests: `AdvFl14CorrectionTests` (20 per-finding checks, all
confirmed failing on the pre-correction content) and 8 new tool failure-injection/duplicate/edit tests. Targeted
validation passed (scanners unchanged and green; lesson, content, web AppTests; browser Study Release 8/8).

**#23 FL-14 r3 gates green; independent re-review FAIL (2026-11-15).** Full gates 15:53:39Z–17:38:09Z on tree
43a16031a6c92782 (unchanged before/after): core Ran 1812 OK (skipped 93, expected failures 2), web Ran 110 OK
(skipped 1), browser Ran 35 OK; logs kept in `docs/completion/fl14/gate-logs-r3/`; learner hashes unchanged; verified
baseline updated (541 files, tree 49a691b0c8c96fce). Re-review `advisory-fl14r3-20261115` (snapshot
`snap-advfl14r3-20261115`, 1,906 manifest entries verified, manifest sha256 219f7ccc…): **critical 0, high 0, medium
12, low 5, all OPEN; verdict FAIL.** Original findings: 12 RESOLVED (02, 03, 04, 07, 09, 11, 12, 14, 16, 17, 19, 22),
10 PARTIALLY RESOLVED (01, 05, 06, 08, 10, 13, 15, 18, 20, 21): the corrections reached explanations but not every
definition, comparison, exam cue or summary repeating the claim (ADVFL14R-01, -03..-10), plus a new RTOS
resource-limit overgeneralization (R-02), KRI leading/lagging regression and three pre-FL-14 teaching losses (R-13..-16),
tool recovery after an interrupted cleanup and malformed record rows (R-11, -12), and inaccurate generated review
summaries (R-17). Reviewer confirmed: official coverage (290 rows), 21 application records replay byte-exactly, all
historical exercise keys unchanged and the 3.1-EX03 key change correct, labels and prompt-only interface, scanner
byte-identical. Stopping condition met: no checkpoint commit; evidence kept uncommitted; next correction cycle needs
owner authorisation.

**#24 FL-14 correction cycle r4 (2026-11-15, owner-authorised).** WIP checkpoint `f03bcdb` after reproducing the r3
gate fingerprint 43a16031a6c92782 with the original treehash command. ADVFL14R-01..17 addressed (dispositions:
`docs/completion/fl14/corrections-r4.md`, FIXED BY IMPLEMENTER, NOT CLOSED): every claim swept across all field
types; two finding-named definition changes with machine-readable records (`definition-changes-r4.json`); three lost
teachings restored; tool recovery states, record-row and continuity validation, generated review notes. Regression
evidence: 15 content checks failing on `f03bcdb` content, 7 tool tests failing on the r3 tool. Targeted validation
passed. Resume state: `docs/completion/fl14/r4-progress.json`.

**#25 FL-14 r4 gates green; independent re-review FAIL (2026-11-15).** Full gates 18:13:15Z–20:32:28Z on tree
71b18a0f7f7c18b0 (unchanged): core Ran 1833 OK (skipped 93, expected failures 2), web Ran 110 OK, browser Ran 35 OK;
logs `docs/completion/fl14/gate-logs-r4/`; learner hashes unchanged; baseline tree f3b8023cb438d15c. Re-review
`advisory-fl14r4-20261115` (snapshot `snap-advfl14r4-20261115`, 1,928 entries verified, manifest sha256 13e63fce…):
critical 0, high 0, **medium 6, low 1, all OPEN; FAIL**. ADVFL14R: 11 RESOLVED, 6 PARTIAL (03, 05, 06, 11, 12, 17).
Previously resolved originals: all 12 retained. Definition changes 3.1-C01, 5.3-C09 ACCEPTED; 259 other definitions
unchanged. Lessons: 3.1, 3.4, 5.1–5.6 ACCEPT; 3.2, 3.3 REVISE. Open: S-01 (a) 3.2-C09/C10 definitions "at most reset
sessions"; S-02 (c) 3.3-C01 definition "laws or regulations"; S-03 (a) 3.3-C22 tokenization wording + definition needs
"reversible" qualifier; S-04 (b) overlapping tool runs can drop a ledger entry (no transaction lock); S-05 (b) interrupt
right after record replacement leaves a false ledger; S-06 (b) nested definition metadata, identity and full hash
chain not validated; S-07 (b, low) key-change declarations not validated in review notes. Root causes (reviewer):
corrections leaving conflicting definitions/revision aids; generalising one implementation into the concept;
transaction/provenance checks covering selected cases rather than the full invariant. WIP checkpoint commit follows;
no r5 started.

**#26 FL-14 correction cycle r5 (2026-11-15, owner-authorised; S4 conditional on an independent PASS).** Verified
before editing: HEAD `92828b9`, r4 fingerprint 71b18a0f7f7c18b0 reproduced with the original treehash command, r4
snapshot copy and manifest (13e63fce…) verified, review artifacts intact, learner hashes unchanged. ADVFL14S-01..07
addressed (dispositions `docs/completion/fl14/corrections-r5.md`, FIXED BY IMPLEMENTER, NOT CLOSED): four authorised
definition changes (3.2-C09, 3.2-C10, 3.3-C01, 3.3-C22) with eight-field records; tool transaction lock, hash-verified
rollback/recovery, full ledger and chain validation, diff-derived key changes and notes; dated correction of the 11
inaccurate earlier notes (`review-note-corrections-20261115.md`). Regression evidence: checks fail on `92828b9` / the
r4 tool and pass now. Targeted validation passed. Resume state: `docs/completion/fl14/r5-progress.json`.

**#27 FL-14 r5 gates green; independent re-review FAIL; S4 not started (2026-11-15).** Full gates 21:47:16Z–23:45:50Z
on tree aa244062f934728f (unchanged): core Ran 1845 OK (skipped 93, expected failures 2), web Ran 110 OK, browser
Ran 35 OK; logs `docs/completion/fl14/gate-logs-r5/`; learner hashes unchanged; baseline tree 033a45663cdcc59a.
Snapshots: `snap-advfl14r5-20261115` and `-r5b-` superseded (they captured the empty gitignored tool lock file, then two
untracked unrelated images; documented in their snapshot records); review ran on `snap-advfl14r5c-20261115` (1,955
entries verified, manifest sha256 d322d46b…, no learner data or artifacts). Re-review `advisory-fl14r5-20261115`:
**critical 0, high 0, medium 4, low 0; FAIL.** ADVFL14S: 02, 03, 07 RESOLVED; 01, 04, 05, 06 PARTIAL. All 23 previously
resolved findings retained; six definition changes and records PASS; 255 other definitions unchanged; 40 ledger
applications reproduce; note corrections accurate; exercise keys unchanged. Open: T-01 (a) 3.2 diagram and its
accessibility text "OBSERVE only; cannot block" (diagram fields were outside my sweep); T-02 (b) lock scoped to the
record directory, not the shared curriculum; T-03 (b) an interrupted abort after the persisted commit marker leaves a
mixed state recovery refuses; T-04 (b) newly generated definition records are not validated/normalised before commit.
FL-14 r5 PASS condition not met: Phase B (S4) not authorised; WIP checkpoint; no r6 started.

**#28 FL-14 correction cycle r6 (2026-11-16, owner-authorised with r6 pass criteria).** Verified before editing:
HEAD `579596f`, r5 fingerprint aa244062f934728f reproduced, r5c snapshot and manifest verified, artifacts intact,
learner hashes unchanged. ADVFL14T-01..04 addressed (`docs/completion/fl14/corrections-r6.md`, FIXED BY IMPLEMENTER,
NOT CLOSED): 3.2 diagram + text alternative; canonical ledger/journal/lock per curriculum; persisted transaction state
machine with a 132-case interruption grid; definition records normalised once and new rows/chain validated before
any write. Content checks now read every learner-facing field case-insensitively. Owner r6 criteria: full PASS
preferred; "CONTENT APPROVED — AUTHORING TOOL RESTRICTED" only on the owner's listed conditions, judged by the
independent reviewer. Resume: `docs/completion/fl14/r6-progress.json`.

**#29 FL-14 r6 independent re-review advisory-fl14r6-20261116: FAIL (2026-11-16).** Gates passed on tree
2b2abbbb34b063e3 (core 1850, web 110, browser 35); snapshot snap-advfl14r6-20261116 == gated baseline. Reviewer: T-01
and T-04 RESOLVED; T-02/T-03 PARTIALLY RESOLVED; all ten lessons ACCEPT; all 26 earlier resolved findings hold. Open:
**ADVFL14U-01** (medium, (b), tool-only: record filename not fixed; split ledgers and a journal-temporary collision)
and **ADVFL14U-02** (medium, (b), tool-only: relative journal paths let recovery from another cwd discard evidence
and leave a contradictory ledger). Owner restricted-approval conditions: C1-C3 YES, **C4 NO, C5 NO** -> status is NOT
"CONTENT APPROVED — AUTHORING TOOL RESTRICTED". Root causes and dispositions: `docs/completion/fl14/corrections-r6.md`.
Owner rule applied: T-03 class unresolved -> `tools/apply_lesson_depth.py` writes disabled (see #30). S4 NOT started.
No automatic r7.

**#30 FL-14 authoring-tool containment (2026-11-16).** Owner rule (T-03 class unresolved): production writes
disabled in code (`_refuse_production`, journal path validation; details `docs/completion/fl14/corrections-r6.md`).
ADVFL14U-01/U-02 stay OPEN (medium). The first, curriculum-directory-only guard was found by the implementer to be
bypassable (index traversal, ledger as record, planted symlinks) and was hardened before any checkpoint or review.
Owner queued decision: no r7; independent containment review (A production isolation, B evidence integrity,
C risk containment) before any "CONTENT APPROVED — AUTHORING TOOL DISABLED" status and S4.

**#31 FL-14 containment review containment-fl14-20261116: NOT CONFIRMED (A, C) (2026-11-16).** B evidence integrity
YES. New: **ADVFL14C-01 high** (symlink + `..` bypass of the path guard reaches the production lock, lessons and
ledger through supported apply/main/recover calls) and **ADVFL14C-02 low** (generator input consumed). ADVFL14U-01
and U-02 remain OPEN. Per the owner's queued decision: FL-14 NOT approved, S4 NOT started, evidence preserved, stop.
Details and root cause: `docs/completion/fl14/corrections-r6.md`.

**#32 FL-14 authoring tool REMOVED (2026-11-16, owner decision; containment change, not r7).**
`tools/apply_lesson_depth.py` deleted (preserved in Git history, last at d65588e); its tool tests removed; content,
ledger and evidence tests preserved; removal guards added; `content_versions.CONTENT_TOOLS` entry removed (registry
test requires listed files to exist). **ADVFL14U-01 (medium), ADVFL14U-02 (medium), ADVFL14C-01 (high) and
ADVFL14C-02 (low) stay OPEN against the removed implementation.** Re-enabling: restore from history, fix all four,
independent verification, explicit owner approval. Details: `docs/completion/fl14/corrections-r6.md`.

**#33 Removal gates (2026-11-16).** Tree e20067ddde775048. Attempt 1: core and web passed; browser failed once in
`tests_e2e/test_modes.py::LearningModes.test_04_end_of_session_review` (the second answer's submit click was lost
during a rerun; page still showed "1 of 2 answered"). No web or learner code changed. `test_modes.py` then passed
3/3 alone; attempt 2 on the unchanged tree passed all gates (core 1827, web 110, browser 35). Logs:
`docs/completion/fl14/gate-logs-removal-attempt1-browser-flake/` and `gate-logs-removal/`. **Observed intermittent
browser test (not fixed; a timing fix to a test needs owner approval).**

**#34 FL-14 removal review removal-fl14-20261116: CONFIRMED (A, B and C) → FL-14 = CONTENT APPROVED — AUTHORING
TOOL REMOVED (2026-11-16; NOT an unconditional PASS).** Snapshot snap-removal-fl14-20261116 (1,991 entries == gated
tree, commit 96c9c8c). A: no implementation, byte-code, copy or entry point of the removed tool; other writers
(`tools/apply_c1_batch.py`, generic atomic writers, explicit-output tools) are pre-existing, separately governed and
do not reproduce the removed tool or its four failure mechanisms. B: all ten lessons byte-identical to r6; 41/41
ledger replays; staged hashes, nested definition records and chains agree; labels and caveats intact. C: learner
paths load and validate all 28 lessons without the tool. **Open findings preserved:** ADVFL14U-01 (medium),
ADVFL14U-02 (medium), ADVFL14C-01 (high), ADVFL14C-02 (low) against the removed implementation; new **ADVFL14D-01
(low)** removal guard misses `from tools import apply_lesson_depth` (aliases in `ImportFrom.names`); not fixed (no
further containment cycle authorised). Content stays labelled AI-reviewed, not human-verified; modules `agent_draft`.
Containment mechanism: removal from the working tree plus `AuthoringToolRemovedTests`. Remaining risks: a renamed
re-implementation would not be caught by the name-based guards (D-01 and the reviewer's note); pre-existing
generic writers can write any path they are explicitly given. **Re-enabling condition:** restore from history, fix
U-01, U-02, C-01 and C-02, independent verification, explicit owner approval. S4 independence reconfirmed (no S4
file references the tool or FL-14 evidence); S4 remediation started.

**#35 S4 remediation (2026-11-16, owner-authorised).** ADVS4-01..06 and both surviving mutants addressed test-first
(`docs/completion/s4-remediation-20261116.md`; FIXED BY IMPLEMENTER, NOT CLOSED). Shadow queries: per-type status
cache, per-call `positive`/`window_start`, stored-confidence comparison, owner-aware Rule C through `exempt()`.
`tools/fast_suite.py gates`: all gates against one frozen read-only copy with verified import provenance; recursion-
safe baseline loading. Mutation run: 12/12 killed (both survivors, four fix reverts, five earlier mutants). Production
evidence/mastery/policy code unchanged. **Open for the owner:** production Rule C (`evidence._qualifies_now`, not the
installed rule) keeps the raw-tag exclusion; the shadow is now stricter on crafted contradictory-owner histories under
Rule C (no corpus difference). Next: full gates, checkpoint, snapshot, independent S4 review, STOP.

**#36 Independent S4 re-review advisory-s4r2-20261116: FAIL (2026-11-16).** Gates passed (frozen copy; core 1842,
web 110, browser 35), checkpoint 9df6c1b, snapshot snap-advs4r2-20261116 (2,004 entries == gated tree).
ADVS4-01/02/03/06 RESOLVED; ADVS4-04/05 PARTIALLY RESOLVED; both surviving mutants killed (12/12). Open medium:
**ADVS4R-01** (reverted edit inside the frozen copy still certifiable: directories writable, endpoint comparison),
**ADVS4R-02** (browser gate that runs zero tests because Playwright/Chromium is missing counts as passing),
**ADVS4R-03** (shadow Rule C stricter than production Rule C; equivalence exception not registered in contract
§1.7). No learner-facing effect (installed rule A; shadow unused by production). STOPPED per owner instruction.

**#37 S4 round r3 (2026-11-16, owner decision; bounded, final for S4 before S5 planning).** ADVS4R-02 fixed (gate
runner + expected test inventory `docs/completion/fast-suite/gate-inventory.json`, sha256 bound to the baseline,
changed only via `--accept-inventory-change REASON`); ADVS4R-03 registered as equivalence exception **EQX-01**
(contract §1.7; production Rule C unchanged; alignment deferred to P-4); ADVFL14D-01 fixed; bounded wait in
`test_04_end_of_session_review` (3/3 passes). **ACCEPTED LIMITATION ADVS4R-01 (medium, owner-accepted):** the frozen
gate copy is not a write barrier (writable directories; same-user permission restore); an edit-and-restore of the
copy during a run is undetected; out of scope under the single-operator threat model. Consequence: a baseline proves
the recorded tree passed all gates only if nothing else writes the temporary copy during the run. Details:
`docs/completion/s4-remediation-20261116.md`. Gates: run 1 passed and recorded the initial inventory; count
validation (1,855 runs under 1,848 ids) was added before review; run 2 passed (core 1856, web 110, browser 35).

**#38 Independent S4 r3 re-review advisory-s4r3-20261117: FAIL (2026-11-17). S4 NOT ACCEPTED. Stopped.** Gates passed
(core 1856, web 110, browser 35; inventory with counts), checkpoint 3700136, snapshot snap-advs4r3-20261117 (2,028
entries == gated tree). RESOLVED: ADVS4R-03 (EQX-01, production unchanged), ADVFL14D-01. ACCEPTED LIMITATION:
ADVS4R-01 (documentation judged accurate). Bounded browser wait passed review. PARTIALLY RESOLVED: ADVS4R-02. Open
(gate-certification integrity; no learner-facing effect): **ADVS4S-01 medium** (an earlier run's results file can
be replayed; no run, gate or tree identity), **ADVS4S-02 medium** (inventory changed mid-run is certified: validated
bytes differ from hashed bytes), **ADVS4S-03 medium** (zero-start "pass" records and `successful:false` accepted;
the acceptance flag bypasses the zero-tests rule), **ADVS4S-04 low** (skipped subtests break the runner's own results
file). Root causes: `docs/completion/s4-remediation-20261116.md`.

**#39 S4 round r4 (2026-11-17, owner decision; final S4 round).** ADVS4S-03 and ADVS4S-04 fixed test-first.
ADVS4S-01: accidental stale reuse checked first. Leftover, interrupted and failed runs were already refused; one
accidental path (overlapping runs sharing `--log-dir`) was closed with private per-run results directories. The
deliberate-replacement mechanism is an **ACCEPTED LIMITATION**. **ADVS4S-02 ACCEPTED LIMITATION** (mid-run inventory
edit undetected). Each limitation's mechanism, assumption and residual risk:
`docs/completion/fast-suite/README.md`. Accepted limitations now: ADVS4R-01, ADVS4S-01, ADVS4S-02.

**#40 Final S4 review advisory-s4r4-20261117: FAIL → S4 SHADOW — NOT ACCEPTED, FROZEN (2026-11-17). Hard stop; no r5.**
Gates passed (core 1862, web 110, browser 35; inventory change logged), checkpoint 68a0226, snapshot
snap-advs4r4-20261117 (2,041 entries == gated tree). Resolved: ADVS4S-03; the accidental part of ADVS4S-01.
Accepted limitations, accurately scoped: ADVS4R-01, ADVS4S-01 (deliberate replacement). ADVS4S-02 is NOT accurately
scoped as documented. Open: **ADVS4T-01 medium** (an ordinary overlapping `--accept-inventory-change` run can make
another run certify an inventory it never validated) and **ADVS4T-02 low** (message-labelled skipped subtests record
the parent as an error). No learner-facing or production effect. Details: `docs/completion/s4-remediation-20261116.md`.

## D. Next executable task
None authorised. **S4 SHADOW — NOT ACCEPTED, FROZEN** (owner rule: no r5). FL-14 = CONTENT APPROVED — AUTHORING TOOL
REMOVED. Owner decision needed before any further S4 or S5 work: ADVS4T-01 (medium) and ADVS4T-02 (low) remain open.
No S5, no push, no deployment.
