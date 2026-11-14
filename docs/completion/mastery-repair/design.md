# Mastery repair — design (2026-11-08)

## Measured root causes (before)
With mastery policy v4 and the live reviewed bank (2,999 reviewed, non-retired assessment items):
- A question's mastery dimension came from **difficulty × question_type labels** (`dimension_of` in
  `data/mastery_policy_v1.json`): understanding = easy-scenario or medium-MCQ. Only 5 reviewed medium-MCQ items exist
  and 312 of the 408 easy-scenario items measure as *recall*, so "understanding" was reachable for 50/718 concepts.
  The type label was never designed or reviewed as a measure of cognitive level.
- 41 concepts had only 2–4 reviewed items, at most one per bucket, so no dimension could reach 2 distinct items.
- Advanced (2 distinct hard items) reachable for 40 concepts; application for 646.

## Repair (no threshold lowered; ≥ 2 distinct reviewed items per level stays)
1. **Explicit evidence level per item**, assigned by independent AI reviewers against the definitions below and
   stored in `src/security_plus_engine/data/evidence_levels.json` (item → level, reviewer, batch). Cross-checked
   against the `assessment_demand` classifier (disagreements must carry a reason) and a second reviewer on a random
   sample (inter-rater agreement reported). Keys, text and difficulty labels are not changed by this step.
2. **Intended levels per concept**: foundational, understanding, application for every taught concept; advanced only
   where a reviewer judges the concept genuinely supports multi-constraint decisions/analysis
   (`advanced_applicable`, same file). A concept is never declared "complete" on levels it does not intend.
3. **Engine (policy v5)**: a dimension is evidenced by items whose reviewed evidence level equals it; ≥ 2 distinct
   reviewed items, first sure-correct answers ≥ 12 h apart, fresh-evidence at_risk rule (FR-01), foundational implied
   by higher levels (v3) kept. PBQ tasks mapped to a concept (subskills) may count as one distinct item for
   application/advanced when scored on a first attempt at ≥ the demonstrated fraction. Items without a reviewed level
   fall back to the v4 mapping and are reported.
4. **Content**: for every concept × intended level still short of 2 reviewed items, new items through the existing
   gate + independent review pipeline; each reviewer also assigns the item's evidence level.
5. **Readiness**: audit and repair so readiness uses fresh, weighted, timed mocks, first-attempt PBQs, domain floors,
   retention and calibration; repeated or unreviewed items cannot inflate it; bank mastery ≠ exam readiness.

## Evidence-level definitions (given to every reviewer)
- **foundational** — recognise or recall a term, definition, acronym or fact; one clue identifies the answer.
- **understanding** — explain or distinguish: why/how something works, compare related concepts, classify an example
  by meaning, identify a property or consequence; no situational decision under constraints.
- **application** — use the concept in a realistic situation to choose an action, control, configuration or
  interpretation among plausible alternatives.
- **advanced** — prioritise or analyse under multiple stated constraints (BEST/FIRST/MOST with competing
  requirements), interpret evidence/logs/configurations, troubleshoot, or evaluate trade-offs.
Assign the **highest** level the item genuinely requires of a prepared candidate, not the wording length.
