ADVISORY CONTENT REVIEW: NOT a formal mastery audit cycle; does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. Make no git writes. Never run a tool under tools/ that writes content.
- For probes use PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1 and in-memory copies only.

Scope: these PBQs (batch 2 of the 53 not covered by advisory-pbq-20261112) in src/security_plus_engine/data/pbqs/:
PBQ-0036 PBQ-0037 PBQ-0038 PBQ-0039 PBQ-0041 PBQ-0042 PBQ-0043 PBQ-0044 PBQ-0045 PBQ-0047 PBQ-0048 PBQ-0049 PBQ-0050 PBQ-0051 PBQ-0059 PBQ-0060 PBQ-0062 PBQ-0063 PBQ-0064 PBQ-0068 PBQ-0071 PBQ-0073 PBQ-0075 PBQ-0076 PBQ-0077 PBQ-0078 PBQ-0080

For EACH PBQ, as an SY0-701 subject reviewer:
1. Technical correctness of every keyed solution (match, multi_select, order, numeric, rule_table): is each keyed answer correct and the only defensible one given the scenario, constraints and exhibits? Recompute every arithmetic answer yourself.
2. Every per-item explanation and the debrief: accurate, consistent with the key?
3. Scoring (src/security_plus_engine/pbq.py grade/scoring rules): probe with in-memory responses that the reference answer scores full marks, an empty answer 0, and that a plausible WRONG answer (one you construct from a real misconception) does not score as correct; report any response that scores higher than it deserves.
4. Objective/concept fit (objective_ids, concept_ids) against the SY0-701 objectives (docs/references is local; cite objective numbers).
5. Give-away cues (wording, lengths, elimination) that let a learner score without the skill.
Cite authoritative sources (NIST, RFCs, vendor docs, CompTIA objectives) for any factual claim you dispute.

Prior AI audit for context (do not trust it; verify): docs/completion/pbq/audit.md. The earlier sample review docs/completion/codex/advisory-pbq-20261112-result.md shows the defect classes found so far (over-credited unsafe orders, unenforced constraints, overbroad explanations): look for the same classes.

Output format: per-PBQ verdict line "PBQ-xxxx: CORRECT | DEBATABLE | WRONG — <one line>"; then each finding as "**ADVP2-NN — <critical|high|medium|low> — OPEN: <title>**" with PBQ id + task/item, evidence (your own probe output for scoring claims), source, and an exact proposed correction; a summary count line; final line "**Overall verdict: PASS**" (no wrong key, no scoring defect) or "**Overall verdict: FAIL**". No style findings.
