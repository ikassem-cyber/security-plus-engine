# Study Release setting (2026-11-11)

Status: **FIXED-LOCALLY (pending independent verification).** Implemented by Claude Code (AI agent) under the owner
approval of 2026-11-11 (`resume-checkpoint.md`, "OWNER APPROVAL — 2026-11-11"). Uncommitted. Nothing here has been
reviewed by a human.

Background: `release-assessment.md` §1–§4. Grading, feedback, explanations, confidence and history saving do not
depend on the unverified mastery/evidence code. Mastery, readiness, adaptive selection, the spaced-review schedule
and the planner are **not verified**.

## 1. What the setting does

One environment variable, `SPE_STUDY_RELEASE`, read by `src/security_plus_engine/study_release.py` (`enabled()`).

| Value | Effect |
|---|---|
| unset, empty, `1`, `true`, `on`, `yes`, or anything else | **ON** (the default). An unrecognised value errs toward showing the labels. |
| `0`, `false`, `off`, `no` (any case, spaces ignored) | **OFF**: the app is exactly as before this setting existed. |

With the setting ON, the web app (`web_app.py` `run()`) shows the following:

- **Sidebar.** The same 18 page names, with the reliable pages listed first:
  - Reliable study: Study, Sequential Learning, Objective Test, Domain Test, Mixed Practice, Custom Quiz,
    PBQ Practice, Mock Exam.
  - Experimental, each marked "(experimental)": Dashboard, Today, Objective Mastery, Adaptive Session, Adaptive Quiz,
    Spaced Review, Readiness, Progress Analytics, Readiness Tracker, Study Planner.
  - A caption explains the two groups. The radio's values are still the page names, and the `PAGES` tuple is
    unchanged, so existing links and tests keep working. Since 2026-11-12 (owner finish-line directive) the app opens
    on **Study** (`study_release.LANDING_PAGE`) when the setting is ON; OFF still opens on the Dashboard.
- **One page banner** (`study_release.PAGE_BANNER`) at the top of each experimental page. It starts
  "**EXPERIMENTAL — UNVERIFIED** (Study Release)". It says the page's mastery, adaptive-selection, review-schedule,
  readiness and planner calculations are not independently verified, and that grading, explanations and saved
  answers are not affected.
- **One embedded label** (`study_release.embedded_label`, starting "**EXPERIMENTAL — UNVERIFIED:**") next to each
  experimental figure shown inside a page:
  - **Mock Exam** (start screen): the mock's readiness qualification, that is, which mocks count toward the readiness
    gate. The label states that the raw percentage and the answer review are reliable practice scoring. The result
    screen shows only the raw score and the review, so it carries no label.
  - **PBQ Practice** (after grading): the "Next step" suggestion, which comes from adaptive selection
    (`adaptive_session.after_pbq`). The score and feedback stay unlabelled.
  - **Adaptive Quiz / Spaced Review** (after each answer): the "Concept evidence … next review …" caption.
  - **Study page:** it shows no mastery or evidence figure, so it has no label. Its knowledge checks are never
    saved. The concept-evidence caption the brief mentions is the Adaptive Quiz / Spaced Review caption above.

What the labels mean for a learner: use the reliable pages and the per-answer feedback freely. Treat any figure under
an "EXPERIMENTAL — UNVERIFIED" banner or label as unverified. Do not use it to decide what or when to study.

The setting changes labelling and navigation only:
- **Nothing is hidden or deleted.** Every page stays reachable, and no question, lesson, PBQ or history record is
  changed.
- **Nothing computes differently.** No calculation module reads the setting. Only `web_app.py`, which draws pages,
  imports `study_release`, and `study_release` imports only `os`. `tests/test_study_release.py` (IsolationTests)
  checks both facts.

Start it (it is ON by default):

```bash
tools/run_web.sh                          # Study Release ON (default)
SPE_STUDY_RELEASE=0 tools/run_web.sh      # the previous UI, unchanged
```

To reverse the change entirely, delete `study_release.py` and the `sr.` calls in `web_app.py`: the import, the
`experimental_label` helper and its 3 call sites, and the sidebar/banner block in `run()`.

## 2. The spacing hold on fixed-form quizzes (explained; NOT changed)

The owner asked that the quiz-selection holds stay as they are until their purpose is explained and any change is
shown to be safe. This section explains them. **No selection code was changed.**

### 2.1 What it does

- **Where it runs.**
  - When a fixed-form session is built (Objective Test, Domain Test, Mixed Practice, Custom Quiz), the candidate
    items are sorted unseen-first. They then pass through `mastery.filter_spacing_holds`
    (`src/security_plus_engine/test_sessions.py:350`).
  - The hold is checked again each time an item is served: `next_item` → `holds_for` → `mastery.spacing_holds`
    (`test_sessions.py:972-977`, `:980-996`, `serve_status` `:944-956`).
  - Held items are skipped, never served early. The page explains each one with its release time
    (`test_sessions.py:999-1008`, shown at `web_app.py:1727-1729`). A shortfall reports the number held
    (`test_sessions.py:409`, `:418`).
- **Which items are held.** An item is held only when all of these are true:
  - it has never been shown to the learner, with no attempt, mock or ledger exposure of any kind
    (`mastery.py:1079-1082`);
  - it is reviewed and is an assessment item;
  - every *other* independence unit of the same concept and mastery dimension that already has eligible
    "sure"-and-correct evidence got its first such answer less than `demonstrated_min_spacing_hours` (12 h, policy
    v7: `data/mastery_policy_v1.json:35-37`) ago, and at least one such unit exists (`mastery.py:1083-1088`).
- **Items in the same new quiz.** A fixed quiz is set when it starts. So `filter_spacing_holds` also drops a later
  unseen item when an earlier unseen item of the same concept and dimension is already in the list: both could be
  answered "sure"-correct minutes apart in one sitting (`mastery.py:1102-1127`, especially `:1123-1126`).
- **What it never touches.**
  - Seen items are never held, so repeats and due reviews are unaffected (`mastery.py:1082`; test
    `tests/test_codex_fixes.py:268`).
  - It never changes a grade. Grading is `engine.check_answer` against the key (`release-assessment.md` §2).
  - With `demonstrated_spacing_distinct_questions_only` off, nothing is held (`mastery.py:1047-1048`, `:1109-1110`).

### 2.2 Why it exists (CX-2, mastery policy, Rule B families)

- **The mastery rule.** Mastery policy v2 and later (v7 is active) demonstrates a dimension only from **two different
  questions**, both answered correct and "sure", **at least 12 hours apart**
  (`data/mastery_policy_v1.json:28`, `:35-37`; `docs/adaptive-policy.md`, policy v6 CX-2).
- **What would go wrong without the hold.** Suppose a concept's second never-seen item is served minutes after the
  first item's sure-correct answer. That spends the second item's one *first* answer at a moment when it cannot count
  as spaced evidence. The item can only supply spaced evidence later through the 7-day delayed-retrieval rule
  (`docs/adaptive-policy.md` CX-2).
  - The bank is finite. Many concept/dimension pairs have only 2–3 reviewed items (`mastery.reachability`). Spending
    them early can make a dimension undemonstrable for a long time.
  - So the hold keeps the item back until the spacing has passed (`mastery.py:1037-1046`, docstring).
- **Every selection path.** CX-2 (Codex ledger; requirement R-061, `docs/completion/requirements-matrix.md:138`)
  requires the hold on every selection path: the adaptive start (both passes), after_answer, PBQ remediation,
  quizzes and the web queues (`web_service.py:174-177`, `_spacing_filtered`). The fixed-form modes were added later
  and use the same shared function, so they follow the rule.
- **Rule B families.** "Other item" means another **independence unit**, not merely another question ID.
  - Units are the connected components of content identity plus scenario-family membership (`evidence.py:1691-1699`,
    `unit_map`; CYC7-06/MV-01; Rule B: `docs/completion/limitations.md` §5).
  - The hold reads `ctx.units` (`mastery.py:1060`, `:1076-1077`, `:1084-1085`). So an item from the same Rule B family
    as the one just answered does not count as a different question. It neither releases nor triggers the hold for
    its own unit.
  - Families are deliberately over-grouped (ambiguous and Pattern-P pairs stay grouped). This makes the hold
    conservative: it errs toward less mastery credit, not false mastery.

### 2.3 Dependence on the evidence context, and the fail-closed path

- **Inputs.** The hold needs the learner's full exposure picture: study history, PBQ history, mock history, the
  exposure ledger and open test-session showings.
  - `build_session` reads the study history (`test_sessions.py:331`, via `web_service.read_history`,
    `web_service.py:52-57`).
  - When no exposures are passed, it reads the shared evidence context (`test_sessions.py:332-333`; `holds_for`
    `:975-976`).
  - That context is `web_service.evidence_context` (`web_service.py:113-123`): `evidence.build_context` over every
    history file plus `_open_showings()`.
  - Inside `spacing_holds` the rows are judged by the shared evidence verdict (`mastery.py:1054-1056`, `ctx.judge`
    at `:1062-1072`): a repeat, a revealed repeat or a pre-revision answer does not create "first sure-correct"
    evidence.
- **Why the hold depends on the evidence code.** The hold reuses the same evidence judgement as mastery, so it can
  only be as right as that judgement. If a mastery-evidence bug wrongly accepted or rejected a sure-correct answer,
  the hold could delay a sibling item by up to 12 hours, or fail to delay it. Either way it never changes a grade or
  a saved record.
- **Fail closed.** A malformed history file never yields a partial picture.
  - A malformed study history raises `HistoryError` (`web_service.py:57`). So does a malformed ledger, PBQ or mock
    history, or session document (`evidence.MalformedExposure` → `HistoryError`, `web_service.py:122-123`, `:147`,
    `:458`).
  - The quiz page builds the session through `guarded(ts.build_session, …)` (`web_app.py:1690`). `guarded`
    (`web_app.py:147-153`) shows the error and calls `st.stop()`, so the session **does not start and nothing is
    written**. Serving the next item takes the same path (`guarded(ts.next_item, …)`, `web_app.py:1727`).
  - Any other `HistoryFormatError` that reaches `run()` is shown as a "learner data file cannot be used" message,
    never a crash (`web_app.py:1978-1980`).
  - Consequence: a learner with a damaged history file cannot start a fixed-form quiz until the file is repaired,
    even though grading itself does not need the history. `release-assessment.md` §2 lists this coupling, and §3
    step 1 (first launch on the owner's real data) is the check for it.

### 2.4 What a future change would have to show to be safe (proposal only; not implemented)

Removing or relaxing the hold for the Study Release (the "optional hardening" in `release-assessment.md` §3) would
trade mastery-evidence efficiency for independence from the evidence code. It should not be done until each of these
is shown with tests that fail first:

1. **No grade, record or reveal changes.** Every recorded field (answer, correct, confidence, timestamp, fingerprint)
   is byte-identical with and without the change, for the same answers. Add a writer-corpus test like the one in
   `tests/test_study_release.py`.
2. **Mastery honesty is preserved.** Over synthetic learners, mastery never rises because of the change. In
   particular, two items of one unit (Rule B family) answered minutes apart must still never demonstrate a
   dimension, which is the mastery rule itself, independent of selection. Measure how many first answers get spent
   without spacing (the cost the hold avoids) and get the owner's agreement to that cost.
3. **The other paths keep CX-2.** Adaptive Session, Adaptive Quiz, PBQ remediation and the web queues keep the hold
   (R-061), unless the owner rules otherwise. Their existing tests (`tests/test_codex_fixes.py:245-268`,
   `tests/test_final_learner_scenarios.py:1243-1264`, `tests/test_final_audit_fixes.py:202`) stay green.
4. **Fail-closed behaviour is decided explicitly.** If fixed-form selection no longer needs the evidence context, the
   change must say whether a malformed side file (ledger, PBQ, mock) should still block a quiz. Recording a new answer
   while the ledger is unreadable can lose exposure facts that later mastery recomputation needs (CDX4-02). The safe
   default is to keep failing closed, or to block only the write that needs the damaged file.
5. **The shortfall and explanation text stay honest.** No "held" message for an item that is no longer held, and no
   padding with ineligible items.
6. **It is reversible and independently verified.** Gate it behind the Study Release setting (OFF keeps today's
   behaviour), with a fresh independent review before the owner accepts it.

## 3. Tests (all synthetic data; data/user never read)

| Test | What it proves |
|---|---|
| `tests/test_study_release.py` SettingTests, GroupingTests | ON/OFF parsing (default ON); 18 names unchanged; each page classified once; reliable-first order; labels |
| `tests/test_study_release.py` IsolationTests | only `web_app.py` and `study_release.py` mention the setting; `study_release` imports only `os` |
| `tests/test_study_release.py` ComputationNeutralityTests (+ `tests/study_release_probe.py`) | two fresh processes, ON and OFF, over 6 synthetic learners (empty; honest; all study-mode sources with reveals and 4 PBQs; full 90-item + 10-item mocks with native PBQ rows; revised items answered on an invalidated version then the current one; repeated revealed answers). They compare all 15 registered consumers (`tests/round14_support.CONSUMERS`: learning state, review schedule, due queues, next review, mastery, readiness, PBQ evidence, tracker, study plan, progress, adaptive start, verdicts, dashboard) plus 11 web entry points (readiness/tracker reports, concept mastery, review and adaptive queues, next review, dashboard, coverage, planner, fixed-form session build, spacing holds). Every output is identical. The session build's random attempt and session ids are excluded. |
| `tests/test_web_study_release.py` (AppTest) | sidebar ON/OFF; banner on every experimental page and on no reliable page; labels absent everywhere when OFF; Study knowledge check, Custom Quiz to result, Objective/Domain/Mixed build, Sequential Learning, PBQ grading and a 10-item mock all work; the embedded labels appear exactly where listed above; every page shows identical values ON and OFF once the labels are removed |
| `tests_e2e/test_study_release.py` (Chromium via `tools/run_e2e.sh`) | a learner on the Study Release, in a temporary data dir: grouped sidebar and Dashboard banner; Study lesson and knowledge check; Custom Quiz to its 100% result; PBQ graded with its next-step label; a short mock submitted with its raw result; every experimental page bannered and no reliable one; OFF server shows no label; data/user sha256 unchanged |

`tests_e2e/support.py` `go()` now clicks the page's sidebar text, which is "<name> (experimental)" for an
experimental page when the setting is on. `Server` accepts extra environment variables.

## 4. Open

- **Pending independent verification.** No human or independent agent has reviewed this change.
- **The spacing hold is unchanged** (§2). Whether to relax it for fixed-form quizzes is an owner decision, after the
  evidence in §2.4.
- **First launch on the owner's real `data/user`** (`release-assessment.md` §3 step 1) has still not been run by any
  agent, by rule.
- **Landing page (updated 2026-11-12):** the app opens on Study with the setting ON (owner directive); the Dashboard
  stays available and labelled experimental.
- **The CLI** (updated 2026-11-12): the experimental CLI modes print the same EXPERIMENTAL — UNVERIFIED banner
  (`study_release.cli_banner`).
