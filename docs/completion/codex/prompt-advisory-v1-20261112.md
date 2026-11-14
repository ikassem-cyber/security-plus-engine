ADVISORY REVIEW: this is NOT a formal mastery audit cycle and does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. Make no git writes.
- For probes use PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, a /tmp SPE_DATA_DIR, and temp copies of any file a tool would write. Never run a content tool against the snapshot's own data directory.

SCOPE A — refactor stage V1 (content-version writer; design docs/completion/evidence-refactor/design.md §3.2, finding MODES13-01):
1. src/security_plus_engine/content_versions.py (change_row, ledger_for, prepare_ledger, atomic_write, CONTENT_TOOLS, retired_tool_guard).
   - Is every row it writes accepted by evidence.validate_content_revisions and interpreted correctly by evidence.version_class / version_key / record_version / revision_integrity?
   - In particular: (i) a display-only MCQ change must never void evidence (owner Q9); (ii) a graded change invalidates by default; (iii) an answer on the old version of a graded change must become "superseded" (OQ-1: schedule only, no current credit, checked against its own key); (iv) a legacy fingerprint-less record dated before a display-only row must keep its classification; (v) a non-invalidating, key-preserving graded edge must be "gradable".
   - Can a non-live (temp) change ever be recorded in the live ledger, or a live change in a temp ledger?
2. tools/apply_revisions.py and tools/replace_pbq.py now call it, writing the ledger before the content. Check failure ordering, dry-run, rejected items, and that nothing is written on any ValueError.
3. Retired tools (apply_review_changes, apply_pbq0001_extension, hard_bank_source, acronym_supplement_source): is the guard first in each main block, and is the classification in CONTENT_TOOLS accurate (does any other tool rewrite existing live items)?
4. tests/test_content_versions.py and the edits to tests/test_apply_revisions.py and tests/test_new_pbqs.py: do they test what they claim? Would a plausible regression (e.g. dropping the ledger write, writing the content first, letting display-only rows invalidate) pass them?

SCOPE B — staged content batch docs/completion/content-fixes/batch-v1-2026-11-12.json (six items: Q6822, Q1388, Q3780, Q2425, Q3110, Q3352; NOT yet applied):
5. For each item: is every "before" byte-equal to the live bank record? Is the "after" technically accurate for CompTIA Security+ SY0-701? Is the key still uniquely correct, with no new ambiguity or give-away cue (e.g. the key becoming the longest/most specific option, or a distractor becoming obviously absurd)? Do the explanation and every option reason agree with the key? Are the cited sources accurate?
6. Is invalidates_prior_evidence appropriate for each (display-only items must be false; Q3780 and Q3352 are graded changes and default to true)?

Write your OWN reproduction for every alleged code defect, with exact output.
Output format: each finding as "**ADV-NN — <critical|high|medium|low> — OPEN: <title>**" with file:line (or item id), the evidence/reproduction, and a "Reachability:" line; for SCOPE B also a per-item table (id | verdict ACCEPT/REVISE | note). Then a short summary and a final line, either "**Overall verdict: PASS**" or "**Overall verdict: FAIL**". No style findings.
