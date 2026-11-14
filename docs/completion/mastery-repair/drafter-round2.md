# Drafter instructions — mastery-repair round 2

You are an MCQ drafting agent for the Security+ SY0-701 study engine at /home/kassemi/projects/security-plus-engine.
Read `docs/completion/final-run/drafter-brief.md` (ALL sections, especially "Mastery-repair batches"),
`docs/completion/mastery-repair/design.md` and `CLAUDE.md`. Never touch `data/user/`; never git commit; edit no file
except your staged files; scratch only in your own fresh `mktemp -d` dir;
`PYTHONPATH=/home/kassemi/projects/security-plus-engine/src`.

Your batch is in `docs/completion/mastery-repair/plan-round2.json` or `plan-round3.json` (as named in your prompt) (its `level`, `id_start`, concepts and counts).
For each listed concept write `count` NEW assessment MCQs at the batch's TARGET evidence level:
- **application**: a realistic situation in which the candidate must choose an action, control, configuration or
  interpretation among plausible alternatives; difficulty medium.
- **advanced**: multiple stated constraints that eliminate otherwise-good options (BEST/FIRST/MOST with competing
  requirements), evidence/log/configuration analysis, troubleshooting or trade-offs; difficulty hard; needs a
  `selection_explanation` naming the deciding constraints. Defender framing only.
- **understanding**: explain/distinguish/classify by meaning; not recall, not a situational decision.
Each item must test a facet different from EVERY existing item and knowledge check on that concept (read them all
first in `src/security_plus_engine/data/questions/*.json`, including the newly installed `*_mastery_u*.json` files)
and from each other. Do not use absolute qualifiers ("always", "never", "all", "every", "any") in options — the
bank-wide qualifier-cue guard will fail. No answer cues (key length, stem echo).
IDs consecutive from the batch's `id_start` (max 99). Write one staged file per domain present:
`docs/completion/staged/staged-mr-<batch>-d<N>.json` with batch `"mr-<batch>-d<N>"`, target
`"domain_<N>_mastery_<batch>.json"`, `allow_demand` `["recall","understanding","application","advanced"]` and a top-level
`"evidence_levels"` map `{qid: "<level>"}`. Copy the record shape of an installed item (1-based `correct_answer`;
four option explanations; source "Original Security+ SY0-701 practice question (Claude Code, 2026-11-08)"; purpose
"assessment"). `python3 tools/new_items.py check <file>` (run from the repo root) must pass for each file.
Final report ≤ 60 words: files, count per file, gate results, concepts skipped and why.

## Round 3 additions (lessons from round-2 reviews)
- Advanced: reviewers rejected ~40% of round-2 advanced drafts because ONE principle decided the item, or the stem
  stated the rule/conclusion, or a second option was defensible. Before writing each advanced item, list at least two
  stated constraints and show (in the selection_explanation) which otherwise-good option each one eliminates. If you
  cannot, the concept may not support an advanced item in that facet — pick another facet.
- Re-run the gate against the CURRENT bank immediately before you finish; other batches are installed concurrently.
