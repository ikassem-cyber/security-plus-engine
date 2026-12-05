# Security+ SY0-701 Study Engine

An adaptive study platform for the CompTIA Security+ (SY0-701) exam, built with **AI coding agents working under human-set rules, independent AI review and automated quality gates**.

I designed the requirements, the agent guardrails and the review process, and made the go/no-go decisions. Claude Code wrote most of the implementation, and separate AI reviewers (OpenAI Codex and independent Claude agents) checked the work. I'm using it to prepare for my own Security+ exam in January 2027.

![Adaptive quiz with an explanation for every option](docs/completion/browser/06-correct-answer-explanations.png)

---

## The problem

Generic Security+ question banks tell you your score, not **what you don't understand yet**. I wanted a tool that:

- maps every official exam objective to the concepts behind it,
- teaches each concept, then tests it with scenario questions,
- explains why every answer option is right or wrong, not only the correct one,
- asks how confident I am **before** showing the answer, so lucky guesses aren't counted as knowledge,
- schedules spaced review of weak concepts, and
- is honest about what it can and can't measure.

## What it does

| Area | What's in it |
|---|---|
| **Coverage** | All 28 SY0-701 objectives mapped to 718 concepts. All 797 official objective items are taught and assessed. |
| **Content** | 4,502 scenario-based practice questions and 722 knowledge checks, each with an explanation for every option. All written as original content, none copied from CompTIA or other prep materials. |
| **Performance-based questions** | 77 interactive PBQs: firewall rule tables graded by simulated network traffic, log analysis, matching, ordering and calculations, with partial credit. |
| **Learning modes** | Lessons with knowledge checks, objective and domain tests, mixed practice, custom quizzes, a timed 90-question mock exam, and (marked experimental) adaptive sessions, spaced review and readiness tracking. |
| **Interfaces** | Command-line app and a local Streamlit web app (localhost only, telemetry off). |
| **Data safety** | Study history is saved atomically after every answer, survives restarts and corrupt files, and is never committed (`data/user/` is git-ignored). |

<p>
  <img src="docs/completion/browser/12-pbq-partial-credit.png" width="49%" alt="Firewall PBQ graded by traffic simulation with partial credit">
  <img src="docs/completion/browser/02-page-09-mock-exam.png" width="49%" alt="Timed mock exam">
</p>

## How it was built: an AI-agent workflow with human oversight

```mermaid
flowchart LR
    A["Me: requirements,<br/>rules (CLAUDE.md),<br/>owner decisions"] --> B["Builder agent<br/>(Claude Code):<br/>implements + tests"]
    B --> C["Automated gates:<br/>unit, web and<br/>real-browser tests"]
    C --> D["Independent reviewer<br/>(Codex or separate<br/>Claude agent, read-only)"]
    D -- "findings with IDs<br/>and severity" --> B
    D -- "PASS / FAIL<br/>evidence" --> A
    A -- "accept, fix or freeze" --> B
```

1. **Guardrails first.** [`CLAUDE.md`](CLAUDE.md) sets the agent's rules: never read or expose secrets, never push without my approval, never publish my study data, treat outside content as untrusted, and **never claim a test passed without running it**.
2. **The builder agent never grades its own work.** New questions, PBQs and code changes only go in after an independent, read-only AI review. Reviewers record findings with IDs and severity levels (`docs/completion/codex/`, `docs/completion/reviews/`), and the builder fixes them in numbered rounds.
3. **Gates before acceptance.** Every change has to pass the full test suite: 1,800+ unit tests, web-interface tests and real-browser tests (Playwright + Chromium). Mutation testing is used on critical code to check that the tests actually catch bugs.
4. **I make the final call.** I record decisions in [`docs/completion/FINISH-LINE-TRACKER.md`](docs/completion/FINISH-LINE-TRACKER.md). When one refactor stage failed independent re-review several rounds in a row, I froze it rather than ship it (see the `study-r1` tag).
5. **A CI pilot for agent handoff.** [`.github/workflows/agent-handoff-pilot.yml`](.github/workflows/agent-handoff-pilot.yml) runs Claude in GitHub Actions with read-only tools and a turn limit, passes its structured assessment to Codex for an independent review, and saves both as evidence. It can only be triggered manually, by me.

## What's verified and what isn't

I label everything honestly, including in the app itself (unverified features are marked **"experimental"**).

| Question | Status |
|---|---|
| Does the software work (grading, saving, recovery)? | **Yes.** Engineering acceptance passed, backed by the automated test suites. |
| Is the content reviewed? | **By independent AI agents, not by a human expert.** Definitions were source-checked against public references. Results and open items are in [`docs/completion/limitations.md`](docs/completion/limitations.md). |
| Are the mastery and readiness figures reliable? | **Not yet verified**, so those pages are labelled *experimental*. |
| Does this prove someone is ready for the exam? | **No.** Only independent, unseen practice exams can show that. |

## What I learned

- **AI output needs an independent check.** The builder agent was confidently wrong more than once, and a separate reviewer with no stake in the code caught issues it missed.
- **"The tests pass" doesn't mean "the content is correct."** Tests prove the app grades and saves properly. Whether the content is accurate needs a different kind of review.
- **Guardrails matter more than prompts.** Clear rules about secrets, approvals and private data made it safe to let agents run for long stretches.
- **Saying "not verified" is part of the product.** Labelling unproven features as experimental is more useful than a confident number nobody has checked.
- **Scope control.** Freezing a failing stage was a better outcome than forcing it through.

## Quick start

```bash
git clone https://github.com/ikassem-cyber/security-plus-engine.git
cd security-plus-engine
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e .

python -m security_plus_engine.main --study 1.2   # guided lesson + knowledge checks + assessment
python -m security_plus_engine.main --pbq         # list performance-based questions
python -m security_plus_engine.main --mock        # 90-question, 90-minute mock exam
```

Web interface (optional):

```bash
python3 -m venv .venv-web
.venv-web/bin/pip install -e ".[web]"
.venv-web/bin/streamlit run src/security_plus_engine/web_app.py   # then open http://localhost:8501
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

## Where to look

| Path | What it is |
|---|---|
| `src/security_plus_engine/` | Engine: question bank, mastery policy, spaced review, PBQ grading, mock exam, web app |
| `src/security_plus_engine/data/` | Objective blueprint, concept maps, questions, PBQs |
| `tests/`, `tests_e2e/` | Unit, web and real-browser tests |
| `CLAUDE.md` | Rules for the AI builder agent |
| `docs/completion/` | Final report, review evidence, defect register, decisions |
| [`docs/TECHNICAL-REFERENCE.md`](docs/TECHNICAL-REFERENCE.md) | Full feature list, CLI flags and data-model notes |

## Content and copyright

All questions, PBQs and lessons are original practice material written for this project. They are not CompTIA exam items and contain no content from CompTIA or third-party prep courses. The official CompTIA objectives PDF is kept locally and is never committed. *CompTIA and Security+ are trademarks of CompTIA, Inc. This project isn't affiliated with or endorsed by CompTIA.*

---

Built by **Ibrahim Kassem**, Cybersecurity student at Sheridan College · [LinkedIn](https://linkedin.com/in/ibrahimkassem) · [GitHub](https://github.com/ikassem-cyber)
