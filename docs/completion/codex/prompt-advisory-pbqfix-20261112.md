ADVISORY CONTENT REVIEW: NOT a formal mastery audit cycle; does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. No git writes. Never run tools/replace_pbq.py or any tool that writes content. Probes: PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, in-memory copies only.

Context: earlier Codex reviews (docs/completion/codex/advisory-pbq-20261112-result.md, advisory-pbq-b1-20261112-result.md, advisory-pbq-b2-20261112-result.md) reported 42 PBQ findings. Triage: docs/completion/pbq-fixes/README.md. Corrected revisions are STAGED (not live) in docs/completion/pbq-fixes/staged/PBQ-xxxx.json (field "pbq" = full revised record; "changes" = path/before/after/finding/source; "probes"). New engine features used: order-task "must_precede" + "prerequisite_rule", rule-table "required_endpoint" (src/security_plus_engine/pbq.py; tests/test_pbq_prerequisites.py).

For EVERY staged file:
1. Does each change fix its finding correctly and completely? Is every new/changed sentence technically accurate for SY0-701 (cite primary sources for any dispute)?
2. Does the revised PBQ still have exactly one defensible keyed answer per item, consistent explanations and debrief, no new give-away cues, and no new contradiction with its scenario/constraints/exhibits?
3. Grading: probe the STAGED record in memory (pbq.grade) with the original misconception responses AND at least one new plausible wrong response of your own; report any over-credit or any defensible answer now rejected. Check prerequisite_rule texts disclose the prerequisites without giving away the full order.
4. Note any change beyond what the findings require (the implementer reports: competency fields added to PBQ-0001/0002; PBQ-0078 staged although not in the triage table; new subitems in 0048 and 0067 not yet mapped in pbq_subitems.json; PBQ-0058 NYDFS 23 NYCRR 500.17(b) wording written without fetching the source — verify it).
5. Engine features: any way a must_precede / required_endpoint task can be gamed or crash on odd input?

Output: per file "PBQ-xxxx: ACCEPT | REVISE | REJECT — <one line>"; each issue as "**ADVPF-NN — <critical|high|medium|low> — OPEN: <title>**" with file + path, evidence (own probe output for grading claims), source, exact proposed wording; summary count line; final line "**Overall verdict: PASS**" (every file ACCEPT) or "**Overall verdict: FAIL**". No style findings.
