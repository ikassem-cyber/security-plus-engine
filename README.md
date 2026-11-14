# Security+ Study Engine

A Python-based study application designed to help learners prepare for the CompTIA Security+ certification.

## Current Features

- Interactive multiple-choice quizzes
- Questions organized by cybersecurity topic
- Automatic answer validation
- Input validation
- Confidence (sure / unsure / guess) before feedback; explanations for all four options
- Automatic score calculation
- Automated unit tests
- JSON question-bank loading with required objective/concept mapping checks
- Persistent local attempt history with atomic saves after each answer
- Spaced review with conservative concept evidence and optional session limits
- Concept maps for all 28 SY0-701 objectives with source traceability and uncertainty records
- Progress report across all 28 objectives: weak, learning, supported, not started, and untested (no questions yet), with misconception flags, confidence calibration and next steps (`--progress`)
- Due-only spaced review, weakest concepts first (`--review`)
- Interactive performance-based questions: firewall rule tables graded by traffic simulation, log analysis, matching, ordering and calculations, with chance-corrected partial credit (`--pbq`; see [PBQ framework](docs/pbq-framework.md))
- Timed, domain-weighted mock exam with navigation, flags and post-submission review; raw percentages only, no scaled-score claim (`--mock`)
- Readiness evidence report: unseen vs repeated, retention, application vs recognition, PBQ, mock and confidence calibration (`--readiness`)
- Official acronym coverage gate and per-term study notes (`--acronyms`, [report](docs/acronym-coverage.md))
- Lesson modules with definitions, examples, comparisons, text diagrams, worked examples and a classification exercise (pilot: objective 1.1)

## Technologies

- Python 3.10+
- Git and GitHub
- Python unittest
- Setuptools

## Installation

Clone the repository:

```bash
git clone https://github.com/ikassem-cyber/security-plus-engine.git
cd security-plus-engine

```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project:

```bash
python -m pip install -e .
```

## Run the Application

```bash
python -m security_plus_engine.main
python -m security_plus_engine.main --adaptive --limit 10

# Lessons (reading lessons and doing exercises never writes study history)
python -m security_plus_engine.main --lessons          # status of all 28 objectives
python -m security_plus_engine.main --lesson 1.1       # read a lesson
python -m security_plus_engine.main --exercise 1.1     # classification practice
python -m security_plus_engine.main --objective 1.1 --adaptive   # quiz one objective
python -m security_plus_engine.main --coverage 1.2     # official-item coverage (reads history, never writes)
python -m security_plus_engine.main --progress         # what is weak, due, untested; next steps (reads only)
python -m security_plus_engine.main --review --limit 10  # only questions due for spaced review
python -m security_plus_engine.main --pbq               # list interactive PBQs; --pbq PBQ-0001 to run one
python -m security_plus_engine.main --mock              # 90-item, 90-minute mock exam (saves a result)
python -m security_plus_engine.main --readiness         # readiness evidence (reads only)
python -m security_plus_engine.main --acronyms RAID     # acronym coverage and study note
```

Lessons so far (complete):
- **1.1** Security controls: 20 assessment questions (Q0034–Q0053) and 11 knowledge checks.
- **1.2** Fundamental security concepts: CIA, AAA, authorization models, gap analysis, zero trust, physical security and deception technology. 79 assessment questions (Q0002, Q0054–Q0131) and 41 knowledge checks.
- **1.3** Change management: approval, ownership, stakeholders, impact analysis, testing, backout plans, maintenance windows, SOPs, technical implications, documentation and version control. 40 scenario-based assessment questions (Q0184–Q0223) and 18 knowledge checks (Q0224–Q0241). See [the 1.3 coverage checklist](docs/objective-1.3-coverage.md).

In progress:
- **1.4 Part A** Cryptography foundations: symmetric and asymmetric encryption, public and private keys, key exchange, algorithms, key length, and full-disk, partition, volume, file, database, record and transport encryption. It teaches 15 of 43 concepts; Parts B and C are planned and shown as not yet taught. 34 new assessment questions (Q0242–Q0275, plus the original Q0003) and 15 knowledge checks (Q0276–Q0290). See [the 1.4 coverage checklist](docs/objective-1.4-coverage.md).

Recommended way to study an objective: `python -m security_plus_engine.main --study 1.2`.
- It walks through short sections.
- After each section it asks 2–5 knowledge checks, explaining every option and showing remediation when you are wrong.
- It then runs the objective assessment on questions you have not seen.
- Progress is saved after every step (`data/user/learning_progress.json`), so you can stop and resume.
- Knowledge checks never enter your quiz history. See [the study workflow](docs/study-workflow.md).

Check where you stand with `--progress`, and clear due reviews with `--review`. See [progress and review](docs/progress-and-review.md), which also lists what is complete versus missing.

Both were reviewed by independent AI agents, not by a human subject-matter expert. See [the full-platform roadmap](docs/full-platform-roadmap.md) and the [official coverage audit](docs/coverage-audit.md).

## Web Interface (optional)

A local browser interface with Dashboard, Study, Adaptive Quiz, Spaced Review and Progress Analytics pages. It uses the same engine and the same history file as the CLI. Install and launch from the repository root:

```bash
python3 -m venv .venv-web
.venv-web/bin/pip install -e ".[web]"
.venv-web/bin/streamlit run src/security_plus_engine/web_app.py
```

Then open http://localhost:8501. The server is bound to localhost, and telemetry is off. Don't run a CLI quiz at the same time. See [the web interface notes](docs/web-interface.md).

## Run Tests

```bash
python -m unittest discover -s tests -v
```

The 9 browser-interface tests need Streamlit, so they skip under `.venv`. Run them with `.venv-web/bin/python -m unittest tests.test_web_app -v`.

## Project Status

Phase 2 mapping implementation and agent source comparison cover all 28 objectives in the official SY0-701 objectives, document version 5.0. There are now 719 concepts: the original 682 (677 source-aligned, 5 supplemental) plus 37 concepts for substantive official headings, added in batch 3. This is not independent SME verification or a claim of exhaustive exam coverage. Generated keyword expansions and relationships remain study aids.

The bank now contains 290 questions: 205 assessment questions (the original 33 plus 172 written with the 1.1, 1.2, 1.3 and 1.4 Part A lessons) and 85 immediate knowledge checks. Most of the 28 objectives still have no questions; run `--coverage` for current counts. Concept-map coverage does not imply question coverage or exam readiness. The adaptive milestone (policy v1) added confidence, per-option explanations, atomic evidence and deterministic spaced review; it added no questions itself. See [policy v1](docs/adaptive-learning.md) and [question review](docs/question-review.md).

See [the Phase 2 checklist](docs/phase-2-checklist.md) and [source review, uncertainties and compatibility notes](docs/phase-2-review.md). The machine-readable source crosswalk is `src/security_plus_engine/data/sy0_701_coverage.json`.

Run the read-only map/coverage report with the existing environment:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_phase2.py
```

Normal `load_question_bank(directory, Question)` calls now check mappings against the bundled blueprint. Existing `objectives_path` callers can supply a custom blueprint; invalid identities report the file, question, IDs and corrective guidance. No permissive bypass is used by normal loading.

Private progress remains in `data/user/study_history.json` relative to the working directory. Tests use mocks or temporary files. Q0001 retains its question ID but now uses 4.5-C01 for HTTPS protocol selection. Historical 4.1-C01 is reserved as HTTPS and points to its replacement; saved attempts are not migrated or rewritten. Old HTTPS attempts are folded into the corrected identity in memory, once per attempt. For the semantic correction to 1.2-C15, unversioned/older evidence remains in a separate legacy summary; future attempts are stamped with revision 2. No raw progress is rewritten.

The [acronym inventory](docs/acronym-inventory.md) accounts for all 327 official appendix rows, including overloaded abbreviations. Assignments remain explicit: 111 mapped, 182 supplemental, 22 ambiguous, and 12 unresolved. Every remaining unresolved row records a specific review reason. Inventory accounting and structural agreement do not prove content accuracy. Separate source-derived regression tests check 14 selected concepts and important technical distinctions; they do not certify arbitrary explanations or all exam content.

Adaptive ordering prioritizes unseen variants, due reviews, then future reviews. A correct guess is reviewed after ten minutes; sure successes advance through 1/3/7/14/30 days. Concept evidence needs distinct questions at least 24 hours apart; one memorized question cannot establish it. Older missing confidence stays unknown. This heuristic is not an exam-readiness estimate.
