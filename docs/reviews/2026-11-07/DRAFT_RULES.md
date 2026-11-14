# Drafting rules: acronym remediation batches

Project: CompTIA Security+ SY0-701 study engine at /home/kassemi/projects/security-plus-engine.
You are an experienced Security+ instructor writing ORIGINAL teaching notes and scenario MCQs for official
SY0-701 acronym-appendix rows that the lessons do not yet teach or assess.

## Hard limits
- READ-ONLY on the repository. Write ONLY your output file in
  /tmp/claude-1000/-home-kassemi-projects-security-plus-engine/d466a85a-b0b7-4dca-a1cb-fdf7e2ec880d/scratchpad/qa2/
- Never read data/user/. Never copy commercial question banks. Never invent citations: name the standard a
  claim rests on and set "basis": "agent_knowledge" unless you actually fetched and read it in this task
  (then "fetched YYYY-MM-DD" and give the URL in the citation).
- Before writing about a term, grep the repo's lessons (src/security_plus_engine/data/curriculum/*.json),
  existing notes (src/security_plus_engine/data/acronym_notes.json) and questions
  (src/security_plus_engine/data/questions/*.json) so you do not duplicate or contradict existing teaching.
  Read the anchor concept you pick to make sure your note fits it.
- Accuracy first. Prefer precise, defensible statements; avoid overstated absolutes. Flag anything uncertain
  in the note's "uncertain" list instead of asserting it.

## Inputs per row
entry_id (e.g. "ACR-013"), term, official expansion, required depth:
- recognize: the term must be named and explained in one or two sentences of context in a note. No MCQ needed.
- explain: a note must explain what it is and how it works, and at least ONE scenario MCQ must require
  understanding it.
- apply: a note must explain what it is, how it works, when to use it and how it differs from related
  concepts, and at least ONE scenario MCQ must require applying it.
Use the abbreviation itself (exactly as given, e.g. "MAC", "S/MIME") AND its expansion at least once in the
note text (title, explanation, when_to_use or distinctions). When the official expansion is non-standard, say so.

## Note object
{"note_id": "DRAFT-<batch>-<n>", "title": "...", "objective_ids": ["4.5"], "concept_ids": ["4.5-C16"],
 "acronym_ids": ["ACR-261", ...], "explanation": "one paragraph, 120-260 words",
 "when_to_use": "1-2 sentences", "distinctions": ["...", "..."], "misconceptions": ["\"...\" Correction."],
 "sources": [{"citation": "RFC 5321 (SMTP)", "basis": "agent_knowledge"}], "uncertain": []}
concept_ids must be existing concept IDs whose objective is listed in objective_ids. Group 2-8 related rows per note.

## MCQ object
{"draft_id": "<batch>-Q<n>", "objective_id": "4.5", "concept_id": "4.5-C16", "difficulty": "easy"|"medium"|"hard",
 "targets": ["ACR-261"], "prompt": "...", "options": [4 strings], "correct_answer": 1-4,
 "explanation": "one sentence", "option_explanations": [4 strings, the keyed one starting "Correct."],
 "selection_explanation": "required if the prompt contains BEST/MOST/FIRST/NEXT/LEAST/PRIMARY/MAIN"}
- Scenario-based: a realistic situation the learner must reason about. NOT "What does X stand for" and not a
  bare definition question.
- Each targeted abbreviation (or its expansion) must appear in the prompt or the keyed option, and
  understanding that term must be necessary to answer. A term appearing only in a distractor does not count.
- One correct answer; three plausible distractors wrong for substantive reasons; no absolute words
  (always/never/all/any/only/guarantee/completely/entirely) in distractors unless genuinely needed; the key must
  not be the uniquely longest or most detailed option (aim: key length within the range of the distractors);
  do not reuse note sentences as stems or keys (test application, not recall of the note).
- Difficulty per rubric: easy = one recall step; medium = apply one concept or distinguish two; hard = multi-step
  or several closely plausible options decided by scenario details. Be honest.
- Spread correct_answer across 1-4.

## Output file
{"batch": "<name>", "notes": [...], "questions": [...], "skipped": [{"entry_id": "...", "reason": "..."}]}
Every input row must be covered by a note (and by an MCQ for explain/apply) or listed in "skipped" with a
reason (e.g. already taught under different wording — cite the file and concept). Validate the JSON parses.
Final reply: counts of notes, questions, skipped rows, and any uncertainty.
