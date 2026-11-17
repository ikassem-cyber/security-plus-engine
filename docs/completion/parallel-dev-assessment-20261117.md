# Parallel study, advanced features and premium UI: assessment and plan (2026-11-17)

**Scope.** Read-only assessment, owner decision "Parallel Study, Advanced Features & Premium UI Assessment"
(2026-11-17). Written by Claude Code (AI agent). Nothing was modified for it: no code, tests, content, configuration,
network settings or learner data (`data/user/` not read). No worktrees, environments or servers were created; no
gates or audits ran. S4 stays **SHADOW — NOT ACCEPTED, FROZEN**; ADVS4T-01/02 are not fixed; S5 is not started; OR-1
stands. Saved to this file on the owner's authorisation of the same day.

## 1. Current environment

- **How it runs.** `tools/run_web.sh` launches **Streamlit 1.65** from the repository root. It binds to **127.0.0.1
  only**, which `.streamlit/config.toml` reinforces (`address = "localhost"`). It runs locally in WSL, and you open
  it in a desktop browser at `http://localhost:8501`. It is not reachable remotely.
- **Code layout.** The UI lives in `web_app.py` (2,020 lines; the only custom CSS is a focus ring, and no theme is
  set). A separate service layer, `web_service.py`, does not import Streamlit, so a future front end can reuse it.
- **Where your progress lives.** `data/user/` holds study history, PBQ and mock history, sessions, the exposure ledger
  and benchmarks. The path is **relative to the folder the app is started from**, unless `SPE_DATA_DIR` is set
  (`history.data_dir()`). The folder is gitignored.
- **What's shared today.** One working tree, one `.venv-web`, one `data/user`, and one default port.
  - Tests and browser runs already use temporary data directories and working folders, and every browser run checks
    that `data/user` is byte-identical before and after.
  - Development edits still happen in the same folder the app runs from, so a code change takes effect the next time
    you start the app. A 2-hour gate run also competes for CPU with a study session.
- **Another worktree exists.** `security-plus-actions` (branch `automation/pilot5-implementation`) shares the Git
  store. It is unrelated and should be left alone.

## 2. Recommended parallel setup

| | Study release (pinned) | Development |
|---|---|---|
| Code | new Git worktree, e.g. `~/projects/spe-study`, checked out at a **tag** (`study-r1` = commit `0c2e558`; code identical to the gate-verified tree) | the current worktree |
| Python env | its own `.venv-web` (editable install pointing at the pinned code) | the current `.venv-web` |
| Learner data | `SPE_DATA_DIR=~/spe-data/study` (absolute path, outside both worktrees) | synthetic temp data only |
| Port | 8501 | 8502+ for any dev preview |

- **Moving your data (one-time, about 10 minutes, done by the owner).** Copy `data/user/*` to `~/spe-data/study`,
  check the SHA-256 hashes match, and keep the original as a backup.
- **Upgrading the study release.** A new tag is offered only after full gates pass (never concurrently, OR-1), an
  independent review, and owner approval. Then: back up `~/spe-data/study`, check out the new tag, restart. History
  stores raw facts that are never rewritten, so a newer engine recomputes from the same files. Any schema change needs
  a migration test and a backup step first.
- **Running both at once.** They use different code, environments, data and ports. The only interaction left is CPU
  load during gate runs; schedule those outside study time.

**iPhone access (private options only).**
- **Recommended: Tailscale** on Windows and on the iPhone, with `tailscale serve` proxying `localhost:8501` inside the
  private tailnet.
  - The app **stays bound to 127.0.0.1**. Traffic is end-to-end encrypted (WireGuard), and only signed-in devices can
    connect.
  - Trade-offs:
    - Tailscale's coordination service sees device metadata, so enable MFA on the account.
    - Streamlit has no login, so any device in your tailnet can use the app.
    - **Never use `tailscale funnel`**, which publishes to the internet.
  - WSL2-to-Windows localhost forwarding and websocket proxying are likely to work but need verifying.
- **Not recommended: same-Wi-Fi access.** It would need the binding changed to `0.0.0.0` plus a reverse proxy with TLS
  and a password, and it exposes the app to everyone on the network.
- **On a phone today:** lessons and quizzes read acceptably; PBQs and the sidebar are cramped; there is no
  mobile-specific layout.

## 3. Feature blockers

**Blocker types:** **M** = measurement validity, **E** = insufficient independent evidence, **F** = functional/UX gap,
**P** = owner policy pending, **C** = content.

| Feature | Why it isn't SAFE today | Type | Needs S4/S5? | Minimum path to SAFE (P-14) | Effort | Pre-exam value |
|---|---|---|---|---|---|---|
| **Mock Exam** | The % reads like readiness; the start screen shows an unverified "readiness qualification" | M (presentation) | **No** | In the study release, drop the qualification line. Add a **familiarity indicator** (share of questions seen before), a domain breakdown and question flagging. Present the % as raw practice only. | 1–2 agent-days ±50 % | **High** |
| **Progress Analytics** / `--progress` | Reliable counts mixed with unverified mastery and calibration | M | **No** for the counts | A descriptive panel: answered, first-attempt accuracy, guesses and misses per objective, untouched objectives. Mastery parts stay labelled. | 1–2 days | **High** |
| **Weakness identification** (FL-12 GAP) | No reliable cross-session view | F | **No** | **"My mistakes and weak areas"** from raw facts (misses, lucky guesses, first-attempt accuracy, recency per objective), with one-click re-practice via Custom Quiz. Labelled "descriptive, not mastery". | 2–3 days | **Very high** |
| **Spaced Review** / `--review` | The schedule (`learning.py`) never passed a clean audit; it uses the contested evidence rules | E, P | Repository plan says yes, for *this* scheduler (FL-07, P-4…P-6) | Don't fix it before the exam. Add a **separate, transparent review queue** (Leitner-style intervals from your own outcomes: a miss or guess comes back after 1 day, then 3, 7 and 14). Deterministic, fully testable, no mastery claims. | 3–4 days | **Very high** |
| **Adaptive Quiz / Session** / `--adaptive*` | Selection driven by unverified mastery | M, E, P | Yes, for mastery-driven selection | A **"Targeted practice"** mode: Custom Quiz pre-filled from the weak-area view and the review queue. Rule-based and explainable, not adaptive mastery. | 1–2 days (after the two items above) | High |
| **Objective Mastery** / Dashboard mastery figures | Mastery engine: recurring defects, 3 stop-rule triggers, policies P-4…P-7 open, no clean audit | M, E, P | **Yes.** The repository's own analysis concludes patches won't converge and the refactor is needed (`release-assessment.md` §5; FL-12 "trustworthy version = FL-07") | S5 (10 steps), the owner's P-4…P-7 decisions, then one clean independent audit | 3–6 weeks, high uncertainty | Low before 11 Jan (not achievable in time) |
| **Readiness**, **Readiness Tracker** verdicts / `--readiness`, `--tracker` | Heuristics with no outcome validation; mock-qualification fixes not re-verified | M (predictive) | Partly | Not achievable as a predictor (§4). Make the **benchmark log** a plain external-score log with no verdict (SAFE as a log). | 1 day | Medium |
| **Study Planner** / `--plan`, **Today** | Driven by the readiness verdict | M | No, if re-based | A **calendar planner**: exam date, the 28 objectives weighted by domain, progress through lessons, plus the due review queue. No readiness claims. | 2–3 days | High |
| **`--acronyms`** | Notes cite mostly unfetched sources | C | No | Source-check the 52 notes, or show official expansions only | 1–2 days | Low |
| **Dashboard** | Mastery overview | M | — | Rebuild it as the new home dashboard (UI milestone) from the SAFE data above | in UI work | High |

**What you could rely on after this work:** a correctly scored mock with a familiarity warning, honest descriptive
weak areas, a transparent review queue, targeted practice and a calendar plan. All functionally verified and
independently reviewed, and labelled as **study indicators, not mastery or pass predictions**.

## 4. What can and can't be validated before 11 January

| | Achievable pre-exam? |
|---|---|
| **Functional correctness** (computes what it says, deterministic, tested) | **Yes**, for every feature in §3 |
| **Measurement validity** (does "mastery" really mean mastery?) | **Partly.** Only by definition and simulation; the mastery engine needs S5 and the policy decisions first |
| **Predictive validity** (does it predict passing Security+?) | **No, for any feature.** That needs real exam outcomes, ideally from many learners; the owner will have one data point, after 11 January |

**Can't be validated as exam predictors before 11 January:** the Readiness verdict, the Readiness Tracker verdict, the
mock percentage, Objective Mastery levels, adaptive "mastered" states, and any planner or Today advice derived from
them.
- **Pre-exam goal for these:** functionally correct, deterministic and tested, tracking documented evidence, labelled
  "internal study indicator", and never claiming to predict passing or overstating mastery or readiness.
- **Readiness itself:** judge it with third-party exams (`study-release-readiness-20261117.md` §6).

## 5. Premium UI recommendation

**Visual identity.**
- **Theme:** dark-first, with a deep navy and charcoal base and one accent: teal for actions, violet reserved for
  highlights such as "concept" and "exam tip". A light theme too.
- **Type:** Inter (or the system UI font) for text, JetBrains Mono for ports, commands and rules.
- **Spacing and shape:** an 8 px spacing grid, 12 px corner radii, soft shadows and very restrained gradients.
- **Status colours:** green, amber and red, always paired with text or an icon. All colours meet WCAG AA contrast.
- **Motion:** at most 150–200 ms transitions, only on feedback reveals and progress changes.

**Reusable design system.**
- Page header with breadcrumb.
- Stat tile.
- Objective progress row (domain colour band and counts).
- Lesson section card (definition callout, example, common mistake, exam cue).
- Question card (stem, option buttons, confidence chips, explanation drawer with per-option rationale).
- PBQ task panel (instructions, exhibit, controls, score breakdown).
- Exam shell (timer, question navigator grid, flag button).
- Empty, error and success states, and a consistent "Study indicator, not a prediction" badge.

**Navigation.**
- **Today** (home)
- **Learn**: Lessons, Sequential path
- **Practice**: Quick quiz, Objective / Domain / Mixed, Targeted practice, Review queue
- **PBQs**
- **Exam simulation**
- **Progress**: weak areas, history
- **Lab (experimental)**: mastery and adaptive pages, collapsed

**Home dashboard.** The top row shows:
- days to the exam;
- today's plan (two or three items, e.g. "Read 3.2", "15 review cards", "1 PBQ");
- a "Continue where you left off" card.

Below that: a five-domain strip with lessons read and first-attempt accuracy per domain; then "Weak areas" (three
objectives, each with a Practise button) and "Due reviews". On a phone it becomes one column with the sidebar as a
bottom sheet.

**Lessons:** a readable 70-character column, a sticky objective table of contents, definition callouts, collapsible
examples, inline knowledge checks, previous/next objective links.

**Quizzes:**
- one question per card, with large tap targets;
- confidence chips shown before the reveal;
- after the reveal, the correct option marked, each option's rationale inline, and a "Review lesson" link;
- a level tag: knowledge, understanding, application or advanced application;
- an end-of-session mistakes list.

**PBQs:** split layout (exhibit left, task right) that stacks on a phone, with clear per-task scores and an explained
partial-credit breakdown.

**Exam simulation:** distraction-free full screen, a navigator grid (answered / flagged / unanswered), a
review-before-submit screen, and results by domain with the readiness disclaimer.

**Which approach.**

| | **Option A: premium Streamlit** (theme, custom CSS, component layer) | **Option B: dedicated front end** (React/Next.js + FastAPI over `web_service`) |
|---|---|---|
| Achievable look | "Polished and professional"; theming, fonts, cards and dark mode are good; fine-grained motion is limited | Truly app-like, with full control |
| Interaction | Every click reruns the page (the cause of the flaky-click test); drag-and-drop PBQs need custom components | Instant interactions, keyboard support, native mobile feel |
| Mobile | Acceptable, not native | Excellent |
| New risks | Low: same stack and tests; the reveal-gate scanner keeps working | High: a new stack (Node dependencies need approval), an API that must enforce answer reveals on the server, authentication for iPhone use, a new test suite, a parity rebuild of 18 pages |
| Effort | 6–10 agent-days for the core redesign | 4–8 weeks to parity |
| Fits before 11 Jan | **Yes, incrementally** | **No** (for parity) |

**Recommendation:**
1. **Before the exam, Option A**, released incrementally page group by page group (theme and shell, then home,
   lessons, quizzes, PBQs, exam), each behind the pinned-release process.
2. **After the exam, Option B**, if Option A's ceiling still bothers the owner. Its first step would be a
   Streamlit-free API around `web_service.py`.

**Acceptance criteria for "premium":**
- one consistent design system on every page;
- WCAG AA contrast, visible keyboard focus and full keyboard operation;
- no horizontal scrolling at 390 px (iPhone width);
- browser screenshots at desktop and phone width;
- every existing browser and web test still passing;
- the reveal-gate scanner unchanged and green;
- the owner's sign-off from a 10-minute visual walkthrough per release.

## 6. Roadmap (each milestone isolated, gated, independently reviewed once, separately releasable)

| # | Milestone | Learner benefit | S4/S5? | Agent effort | Owner time per week | Before 11 Jan? |
|---|---|---|---|---|---|---|
| **M0** | **Study/dev isolation** (pinned worktree and venv, external data dir, ports, upgrade and backup procedure, Tailscale guide) | Development can never disturb the study app | No | 0.5 day | 15 min once, plus the 10-minute data copy | **Certain** |
| **M1** | **Honest progress**: weak areas and mistakes view, descriptive Progress panel, targeted practice | Know and fix weak objectives every day | No | 3–5 days | 30 min | **Very likely** |
| **M2** | **Transparent review queue** (Leitner-style) plus a Today home | Real spaced repetition from week 3 of the plan | No | 3–4 days | 30 min | **Likely** |
| **M3** | **Exam simulation upgrade**: familiarity indicator, flagging and navigator, domain results, readiness wording | Better timed practice; can reach SAFE | No | 2–3 days | 20 min | **Likely** |
| **M4** | **Premium UI, Option A** (incremental: shell → home → lessons → quizzes → PBQs → exam) | Pleasant, focused, iPhone-friendly study | No | 6–10 days | 20–30 min per release | **Partly** (shell, home, lessons and quizzes likely; the rest uncertain) |
| **M5** | **Calendar planner** (no readiness verdict) and benchmark log | A daily plan built from the exam date | No | 2–3 days | 15 min | Possible |
| **M6** | **Mastery engine**: S5, owner P-4…P-7 decisions, clean audit; then Objective Mastery and adaptive selection | A trustworthy mastery map | **Yes** | 3–6 weeks, high uncertainty | 1–2 h of decisions, once | **Unlikely**; after the exam |
| **M7** | **Dedicated front end (Option B)**, optional | App-level experience | No | 4–8 weeks | moderate | **No**; after the exam |

**Verification for every milestone:**
- written first: scope, file list and stop conditions;
- tests first;
- full sequential gates (OR-1);
- **one** independent review;
- a fix-only second round only if the review finds a medium-or-higher issue;
- otherwise stop and report;
- then the owner's release acceptance.

The SAFE features stay untouched, except that M4 restyles the SAFE pages, so its gates include every existing
study-page test.

## 7. Owner time and study protection

- **Cap: 60 minutes per week** for all development management, as **one consolidated Sunday checkpoint** after the
  weekly study check:
  - 15 minutes to read one summary;
  - 15 minutes for approvals;
  - 30 minutes for a manual walkthrough of whatever is ready.
- No mid-week interruptions except a genuine safety stop.
- **≥ 90 minutes of daily study** is never used for development.
- Routine implementation choices are made within the authorised scope and reported in the weekly summary.
- **Release freeze 29 December – 10 January:** no study-app upgrades in the last 12 days before the exam.

## 8. First recommended milestone: M0, study/dev isolation

1. Create the `study-r1` tag at `0c2e558` and a study worktree at `~/projects/spe-study`.
2. Create a separate `.venv-web` there (installs dependencies; needs approval).
3. A launch script that sets `SPE_DATA_DIR=~/spe-data/study`, keeps `127.0.0.1` and uses port 8501.
4. A one-page guide: upgrade and backup procedure, optional Tailscale iPhone setup (instructions only).

The owner copies the data files and verifies their hashes (about 10 minutes). Network bindings and `data/user`
untouched; no push. Then M1 + M2 as one unattended block with defined stop conditions.

## 9. Risks and trade-offs

- **Audit loops are the biggest schedule risk.** FL-14 took six rounds and S4 four rounds. Hence one review per
  milestone, small scopes, and stopping on failure rather than looping.
- **Features that look like mastery can mislead.** M1 and M2 must stay descriptive and must not drift into mastery
  claims; their labels will be tested.
- **UI work touches the SAFE pages.** Mitigated by the pinned release, the full gates and the owner's walkthrough
  before any upgrade.
- **Data migration.** No schema change is planned for M0–M5, and every upgrade starts with a backup.
- **iPhone access.** Tailscale adds a third-party account (use MFA), and anyone in the tailnet can use the app because
  it has no login. Never use Funnel or LAN exposure.
- **CPU contention.** Gate runs take about 2 hours; run them outside study time.
- **M6 and M7 will very likely land after 11 January.** That is acceptable, because M1–M3 provide the useful parts
  (weak areas, review, targeted practice) without them.
