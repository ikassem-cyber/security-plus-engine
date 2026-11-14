# Hard-question rules (drafters and reviewers)

Project: CompTIA Security+ SY0-701 study engine, /home/kassemi/projects/security-plus-engine.

## Hard limits
- READ-ONLY on the repository. Write ONLY your named output file inside
  /tmp/claude-1000/-home-kassemi-projects-security-plus-engine/d466a85a-b0b7-4dca-a1cb-fdf7e2ec880d/scratchpad/qa3/
- Never read data/user/. Original content only; never copy commercial or CompTIA items. Never invent citations;
  say "agent knowledge" unless you fetched and read a source in this task.
- Stay inside the official SY0-701 objective scope (src/security_plus_engine/data/sy0_701_objectives.json and the
  lesson modules src/security_plus_engine/data/curriculum/objective_*.json). No obscure trivia, no vendor
  minutiae, no version numbers that only a product specialist would know.

## What makes a question HARD (the rubric)
A hard item must satisfy AT LEAST TWO of:
 H1 Competing plausible answers: two or more options are each partly right or would be right in a different
    situation; a specific scenario constraint (stated in the stem) decides which is BEST/MOST/FIRST.
 H2 Multi-step reasoning: the learner must first infer something not stated (the attack, root cause, failure,
    risk, requirement) and then choose the response/control.
 H3 Trade-off weighing: realistic constraints in tension (cost, availability, legal/regulatory, operational
    impact, user friction, time) that rule out a technically good option.
 H4 Troubleshooting/diagnosis from symptoms, logs or observed behaviour.
 H5 Order/priority decisions (FIRST/NEXT, triage, remediation priority) where the order follows from a reason in
    the scenario, not from memorised phase lists alone.
NOT hard: long stems, jargon, trivia, single recall steps, "which term", distractors that are off-topic or
obviously wrong, answers revealed by echoing stem words, or difficulty that comes from ambiguity.

## Item requirements
- Stem: a realistic scenario, 40-110 words, ending in one clear question. Prefer BEST / MOST / FIRST / NEXT /
  MOST likely. Each scenario detail that decides the answer must be stated, not assumed.
- Exactly one defensible correct answer. Three plausible distractors, each wrong for a substantive reason tied to
  the scenario (a real alternative that loses on a stated constraint, a common misconception, a right control in
  the wrong order). At least one distractor should be "partly right" (H1).
- Options: 6-22 words, parallel in form; key NOT the uniquely longest or most specific; no absolute/qualifier
  words (always, never, all, any, only, every, guarantee, completely, entirely, mainly, just, usually) unless
  technically essential; no stem words echoed only by the key.
- explanation: 2-4 sentences explaining why the key is correct.
- option_explanations: one per option; the keyed one starts "Correct." and the others say why they lose here.
- selection_explanation: REQUIRED for every item; explains why the key is BEST when alternatives are partly
  reasonable (name the deciding constraint).
- hard_criteria: list of the rubric codes (H1-H5) the item satisfies, with a one-line justification each.
- Vary formats across a batch (root cause, best control, first action, next step, remediation priority,
  architecture choice, interpreting a log/configuration). Do not reuse one scenario template for many items.
- Check existing questions for the same concept (grep src/security_plus_engine/data/questions/) and do NOT
  duplicate an existing scenario.

## Draft output format
{"batch": "<name>", "questions": [
  {"draft_id": "<batch>-<n>", "objective_id": "4.8", "concept_id": "4.8-C04", "difficulty": "hard",
   "prompt": "...", "options": [4 strings], "correct_answer": 1-4, "explanation": "...",
   "option_explanations": [4 strings], "selection_explanation": "...",
   "hard_criteria": [{"code": "H1", "why": "..."}, ...], "sources": ["agent knowledge" or fetched citation]}]}
concept_id must be an existing concept whose objective matches objective_id. Spread correct_answer evenly over
1-4. Validate that your JSON parses. Final reply: counts per objective and any uncertainty.

## Reviewer output format (for each draft_id)
{"draft_id": "...", "verdict": "pass_hard" | "revise_hard" | "relabel" | "reject",
 "hard_criteria_confirmed": ["H1", ...], "key_correct": true|false, "key_problem": null|"...",
 "issues": [...], "recommended_difficulty": "easy"|"medium"|"hard",
 "changes": {full replacement values for any of prompt, options, option_explanations, explanation,
             selection_explanation; never correct_answer}}
- pass_hard: meets >=2 criteria as written, key unique and defensible, no defect.
- revise_hard: a fixable defect; with your changes it meets >=2 criteria. Provide the changes.
- relabel: sound question but not hard; give recommended_difficulty (no changes needed unless a defect).
- reject: wrong/ambiguous key not fixable minimally, out of scope, duplicate of an existing item, or trivia.
Be strict: do not accept "hard" because the author said so.
