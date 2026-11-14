ADVISORY REVIEW: this is NOT a formal mastery audit cycle and does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files.
- Do NOT read data/user/.
- Make no git writes.
- For probes use PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1 and a /tmp SPE_DATA_DIR.

SCOPE: only the overnight changes of 2026-11-12, described in docs/completion/overnight-2026-11-12.md and in resume-checkpoint.md under "Overnight increment".
1. CYC14-01 fix in src/security_plus_engine/readiness.py, mock_evidence.item_blockers: the `unanswered` branch.
   - An item the writer records as unanswered (answered False, chosen None, correct False/None, 0 points) is judged for status only.
   - Can a hand-edited or imported record use this branch to gain credit, avoid a rejection it should get, or change any qualifying result wrongly?
   - Check the interaction with the "contradictory_answered" rule and with summary_mismatch.
2. CYC14-05 fix in src/security_plus_engine/evidence.py, mock_pbq_problems: an answered PBQ needs its native row even at 0 points. Does any honest production path now get falsely rejected? Check the page and the CLI mock, a PBQ changed during the sitting, a blank PBQ, and a partial PBQ.
3. CYC14-03 fix in readiness.py: a non-string mock item id gives the reason "malformed_item_id", and its items are filtered.
   - Is it total, with no crash, for every non-string id type?
   - Is the mock always rejected?
   - Are the tracker (readiness_tracker.build_tracker) and the Readiness page safe?
4. MODES13-02 in src/security_plus_engine/web_app.py: rejected_note on Progress Analytics and the Dashboard. Is the count correct, and is the caption shown exactly when there are rejected rows?
5. The tests: tests/test_overnight_fixes.py, tests/test_web_overnight.py, tests/test_explanation_completeness.py, and the REJECTION_RULES additions in tests/test_round14.py.
   - Do they test what they claim?
   - Would a plausible regression pass them?
6. The documentation corrections: docs/completion/limitations.md, the 2026-11-12 correction about the 65 CompTIA-only lesson notes, and round14-verdict-diff.md (CYC14-06).
   - Are they accurate against the code?

TRUST BOUNDARY (owner Q1/Q8):
- Production-written records must be judged correctly.
- Hand-edited or imported records must fail safely: no credit, no schedule change, no crash.
- Classify each finding by reachability × impact.

Write your OWN reproduction for every alleged defect, with exact output.

Output format:
- each finding as "**ADV-NN — <critical|high|medium|low> — OPEN: <title>**", with file:line, the reproduction and its exact output, and a "Reachability:" line;
- a short summary;
- a final line, either "**Overall verdict: PASS**" or "**Overall verdict: FAIL**".

No style findings.
