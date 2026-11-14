ADVISORY CONTENT SPOT-CHECK: this is NOT a formal mastery audit cycle and does NOT count as verification. You are an independent, read-only Security+ SY0-701 content reviewer (Codex CLI, sandbox read-only). Do NOT modify files and do NOT read data/user/.

INPUT: docs/completion/codex/advisory-content-weighted-sample-20261112.json. It holds 100 assessment questions (all difficulties), a seeded sample stratified by SY0-701 domain weight, excluding the 160 items reviewed earlier today. Each item has: prompt, four options, correct_answer (1-based), explanation, and option_explanations (one per option).

FOR EACH ITEM judge, from your knowledge of CompTIA SY0-701 and of standard references (NIST, RFCs, vendor documentation):
1. KEY: is the keyed option the single best answer? Answer CORRECT, DEBATABLE (another option is defensible; name it), or WRONG (name the right one).
2. EXPLANATION: is the overall explanation technically accurate?
3. OPTION REASONS: does each distractor's reason correctly say why it is wrong or less appropriate? Flag any reason that is factually wrong.
4. CUES: is there a give-away? For example, the key is the only option that repeats a prompt word, or a grammatical mismatch.
5. OBJECTIVE FIT: does the item test its stated objective_id?

Be calibrated: say when you are unsure, and do not invent sources. Most items should be fine; report only real problems.

OUTPUT
- A table with one row per item: id | key verdict | issues (or "none").
- Then each problem as "**ADVC-NN — <high|medium|low> — OPEN: <question_id>: <title>**", with the evidence and the suggested correction.
  - high = wrong key or a factually wrong explanation;
  - medium = debatable key or a wrong distractor reason;
  - low = a cue or wording issue.
- A summary with counts.
- A final line: "**Overall verdict: PASS**" if there is no high or medium finding, otherwise "**Overall verdict: FAIL**".
