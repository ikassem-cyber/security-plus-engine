# PBQ subitem → concept mapping brief (Codex CX-1)

Goal: a PBQ may give concept-specific mastery evidence only from the scored subitems that genuinely test that concept.
You are a mapping drafter for the Security+ SY0-701 engine at /home/kassemi/projects/security-plus-engine. Read
CLAUDE.md. Never touch `data/user/`; never git commit; edit no file except your output file; scratch in a fresh
`mktemp -d`; `PYTHONPATH=/home/kassemi/projects/security-plus-engine/src`
(`from security_plus_engine import pbq; pbq.load_pbqs()`; curriculum in `src/security_plus_engine/data/curriculum/`).

For every PBQ in your range and every task, list each SCORED subitem — match: each item id; multi_select: each choice
id (both should-select and should-not-select choices are scored); order: each step id; numeric: each field id;
rule_table: each test-flow id or, if more meaningful, each critical pair — and map it to the concept id(s) from the
PBQ's own `concept_ids` that answering THAT subitem correctly genuinely demonstrates. Leave a subitem unmapped (empty
list) if it demonstrates none of them (e.g. a "complies/no change" row that tests only careful reading). Never map a
concept that no subitem tests. Also give each mapped subitem a level: "application" (choose/configure/interpret in the
scenario) or "advanced" (only if that subitem itself requires multi-constraint reasoning or evidence analysis).

Output JSON: `{"drafter": "...", "items": {"PBQ-####": {"T1": {"<subitem id>": {"concepts": [...], "level":
"application"}}}}, "unmapped_concepts": {"PBQ-####": ["concept ids in concept_ids that no subitem tests"]}}`.
Every scored subitem of every task in your range must appear exactly once. Final report ≤ 50 words.
