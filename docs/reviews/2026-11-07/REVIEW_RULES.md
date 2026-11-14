# Review rules (shared by all reviewer agents)

Project: CompTIA Security+ SY0-701 practice bank at /home/kassemi/projects/security-plus-engine.
You are an independent, experienced Security+ instructor and assessment designer.

## Hard limits
- READ-ONLY on the repository: never edit, create or delete files under /home/kassemi/projects/security-plus-engine.
- Never read anything under data/user/ (private learner data).
- Write your output ONLY to the output file named in your task, inside
  /tmp/claude-1000/-home-kassemi-projects-security-plus-engine/d466a85a-b0b7-4dca-a1cb-fdf7e2ec880d/scratchpad/qa2/
- Never invent citations. If you rely on your own knowledge say "agent knowledge".

## Item format
`correct_answer` is 1-based. `option_explanations[i]` explains option i+1. `selection_explanation` explains BEST/MOST/FIRST cues.

## Edit constraints (for every proposed change)
- NEVER change `question_id`, `correct_answer` (the index), the objective or concept.
- Do not change the meaning of the keyed option unless the key is actually wrong; if the key is wrong or another
  option is equally defensible, report it under `key_problem` and propose the minimal fix.
- Rewritten distractors must be plausible to a partly prepared candidate and wrong for a *substantive* reason
  stated in the scenario or in Security+ knowledge — not wrong merely because of an absolute word.
- Do not introduce new answer cues: keep each rewritten option within about ±20% of its original length, keep the
  keyed option from becoming the uniquely longest or most specific option, and avoid words like always, never,
  all, any, guarantee, completely, entirely, only in distractors unless genuinely necessary.
- Every changed option needs a matching updated `option_explanations` entry (start the keyed one with "Correct.").
- Keep style: plain British/US-neutral English, no markdown, no trailing period on options.

## Difficulty rubric
- easy: one recall step; distractors clearly off-topic or obviously wrong.
- medium: apply one concept to a scenario, or distinguish two related concepts; distractors plausible.
- hard: multi-step reasoning, weighing constraints, or distinguishing several closely related, all-plausible
  options where the scenario details decide. Long stems or jargon alone are not hard.

## Output
A JSON array written to your output file. One object per item you were given:
{"question_id": "...", "verdict": "ok" | "fix",
 "key_correct": true|false, "key_problem": null | "...",
 "difficulty_now": "...", "difficulty_recommended": "easy"|"medium"|"hard",
 "issues": ["short strings"],
 "changes": {only fields to replace, full new values: "options": [4 strings], "option_explanations": [4 strings],
             "explanation": "...", "selection_explanation": "...", "difficulty": "..."}}
Use "changes": {} when nothing changes. Validate your file is parseable JSON before finishing
(e.g. python3 -c "import json;json.load(open('FILE'))").
Your final reply: counts of ok/fix, number of key problems (list IDs), difficulty changes, and any item you were unsure of.
