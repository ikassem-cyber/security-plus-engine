# Batch review rules (acronym remediation batches)

Follow everything in REVIEW_RULES.md (same folder) — read-only repo, no data/user/, no invented citations, edit
constraints, difficulty rubric — with these additions.

You review one integrated batch file: tools/acronym_supplement_batches/<name>.json in the repository
(notes + questions with final question_id values). Compare against existing lessons
(src/security_plus_engine/data/curriculum/*.json) and notes (src/security_plus_engine/data/acronym_notes.json)
for contradictions or duplication.

Check every note: technical accuracy of every sentence, overstated absolutes, whether the cited standard actually
supports the claim, correct handling of overloaded abbreviations and non-standard official expansions, and that
it teaches the required depth (what/how; for apply rows also when to use and distinctions).
Check every MCQ: key correct and unique, distractors plausible and wrong for substantive reasons, no answer
leakage (incl. key uniquely longest/most specific, stem words echoed only by the key), honest difficulty,
explanations accurate, and that it requires applying the targeted term rather than recalling a note sentence.

Output JSON object written to your output file:
{"batch": "<name>",
 "questions": [ REVIEW_RULES item objects keyed by question_id; changes may also include "prompt" for a stem fix ],
 "notes": [{"note_id": "AN-xx", "verdict": "ok"|"fix", "issues": [...],
            "changes": {only replaced fields: "explanation", "when_to_use", "distinctions", "misconceptions", "sources", "title"}}],
 "summary": {"confirmed_defects": n, "key_problems": [...], "ready": true|false}}
Validate the JSON parses. Final reply: confirmed defects, key problems, and whether the batch is ready after your
proposed changes are applied.
