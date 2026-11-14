# Final-run drafter brief (2026-11-08)

Shared by every drafting agent in the final run. Drafters write ONLY their own staged file under
`docs/completion/staged/`. They never edit the bank, the engine, tests, other staged files, or anything under
`data/user/`. Run tools from a temporary working directory with `PYTHONPATH=<repo>/src` (data paths are relative).

## Common rules
- Original Security+ SY0-701 practice content. Not CompTIA items; never claim official provenance.
- `source`: "Original Security+ SY0-701 practice question (Claude Code, 2026-11-08)" or the PBQ equivalent.
- Map every item to the real objective and concept IDs in `src/security_plus_engine/data/curriculum/objective_*.json`.
  Read the concept definitions; test what the concept actually means in SY0-701.
- Defender framing only (configuration, design, triage, governance). No attack tooling, payloads, exploitation steps.
- Every technical claim must be standard and checkable (vendor docs, NIST, RFCs). If unsure, leave the claim out.
  No invented statistics, laws, fines or deadlines; for legal items stay general.
- No answer cues: the key must not be the longest/shortest by habit, must not echo the stem's words, and distractors
  must be things a partly-prepared candidate would genuinely choose. No "all of the above".
- Explanations: why the key is right AND why each wrong option is wrong or less appropriate, in plain language.
  BEST/MOST/FIRST/NEXT/LEAST stems need a `selection_explanation` naming the constraint that decides it.
- Do not repeat a decision an existing item already tests (search the bank for the concept ID and similar stems).
  A new setting for the same decision is a repeat. Do not pad stems to inflate measured demand.
- Iterate with the gate until it passes, then stop. Report in <= 150 words: file path, IDs, gate result, any topic
  you dropped and why.

## MCQ batches (advanced)
- Format: copy the record shape of `docs/completion/staged/staged-adv-d3.json` (`correct_answer` is 1-based).
- Staged file: `{"batch": "<tag>", "target": "domain_N_advanced_c1.json", "items": [...]}`.
- Gate: `PYTHONPATH=<repo>/src python3 <repo>/tools/new_items.py check <staged>` must pass.
- "Advanced" = genuine multi-constraint reasoning: two or more stated constraints (time, cost, legal, operational,
  technical) that eliminate otherwise-good options, so exactly one option satisfies all of them. Label `hard` only if
  that holds; otherwise label `medium` and say so in your report. Spread across the domain's objectives by exam weight.

## PBQ batches
- Format: copy the record shape of the live PBQs in `src/security_plus_engine/data/pbqs/pbq_completion_c9.json`
  and the staged shape of `docs/completion/staged/staged-pbq-c9b.json` (`pbqs` + `subskills`).
  Task kinds: match, multi_select, order, numeric, rule_table (see `src/security_plus_engine/pbq.py`).
- Each PBQ: 2–3 tasks, >= 6 points, a realistic exhibit (table/text), constraints that make exactly one answer per
  item defensible, explanations for every choice/item, a debrief, `competency`, `acronym_ids` only if the acronym is in
  learner-visible text.
- No cross-task leaks: a later task's item list must not reveal an earlier task's answers (list every row, with a
  "No change needed" choice for compliant rows, as PBQ-0055 T3 does).
- Gate: `PYTHONPATH=<repo>/src python3 <repo>/tools/new_pbqs.py check <staged>` must pass.
- Do not reuse PBQ-0052, PBQ-0053 or PBQ-0056 (dropped IDs). Use only the IDs you are given.
- Check the 59 existing PBQ titles/scenarios and differ from them in decision, not just setting.

## Easy assessment batches (acceptance extension A2)
- Scope: concepts listed in `docs/completion/final-run/easy-gap.json` for your objectives — ONE easy item per concept.
- "easy" = foundational recognition, terminology, basic comprehension or a straightforward application with one
  clear clue. Still a real assessment item: 4 options that are all real SY0-701 terms/actions from the same family
  (no joke distractors), per-option explanations, `difficulty: "easy"`, `question_type` "MCQ" (or
  "scenario" only when there is a genuine short scenario).
- It must NOT duplicate the concept's lesson knowledge check or any existing item (the gate checks the whole bank,
  knowledge checks included); test the concept from a different angle (e.g. purpose, example, distinguishing feature).
- Staged file adds `"allow_demand": ["recall", "understanding", "application"]` so recall-level items pass the gate.
- Skip a concept (and say so) if the curriculum entry is a heading or legacy reference unsuitable for its own item.

## Mastery-repair batches (evidence levels; 2026-11-08)
- Each item must genuinely require the TARGET evidence level for its concept (definitions in
  `docs/completion/mastery-repair/design.md`). Understanding items: explain/distinguish/classify by meaning, why or
  how something works, compare related concepts — NOT bare recall and NOT a situational decision. Application items:
  a realistic situation requiring a choice among plausible alternatives. Advanced: multi-constraint
  prioritisation, evidence/log/configuration analysis, troubleshooting or trade-offs.
- Record the target level per item in the staged file's top-level map `"evidence_levels": {"Q....": "understanding"}`.
  Difficulty label: understanding → easy or medium as it genuinely is; application → medium; advanced → hard.
- Distinct means distinct: a new item must test a different facet/situation from every existing item and knowledge
  check on that concept (search them all first); no paraphrases or reversed copies.
- Staged file adds `"allow_demand": ["recall", "understanding", "application", "advanced"]`.
