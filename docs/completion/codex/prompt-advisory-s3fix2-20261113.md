ADVISORY CODE REVIEW: NOT a formal mastery audit cycle; does not count toward the 18-cycle budget. You are an independent, read-only reviewer (Codex CLI, sandbox read-only). Read CLAUDE.md.
- Do NOT modify files. Do NOT read data/user/. No git writes. Never run tools that write content. Probes: PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, in-memory only; redirect learner paths to in-memory or read-only locations.

Context: your re-check docs/completion/codex/advisory-s3fix-20261113-result.md (ADVS3F-01 medium, ADVS3F-02 medium, ADVS3F-03 low; ADVS3-04 NOT RESOLVED). Fixes:
- ADVS3F-01: evidence._num (src/security_plus_engine/evidence.py) now returns False for an integer too large for a float (OverflowError caught); readiness._num already did.
- ADVS3F-02: readiness._finite_total is back to plain left-to-right sum(), returning None only when float(total) overflows or is not finite (math.fsum removed).
- ADVS3F-03 and the honest rounding fixture: tests/test_refactor_s3_typing.py AdvS3ReviewTests.test_advs3f_01/02/03 (PBQ points and max = 10**400; 42 + 1.2 + 0.0 + 1.2 of 96 = 46.3%; boolean MCQ points/max), independent of the production-vs-shadow oracle.
- contract.md §1.6 "Scores" bullet rewritten.

Review:
1. Re-run your ADVS3F-01/02/03 probes and the original ADVS3-04 probes. Are they all resolved? Any regression?
2. Honest-data neutrality of the two production changes since the original S3 snapshot (readiness._num, readiness._finite_total, the mock tie order by evidence.canonical_row_sha, evidence._num): re-run your corpus and honest-fixture comparisons (readiness, tracker, dashboard, stored mock results). Report any difference for finite, non-tied, honest histories.
3. Any surviving mutant of the shared numeric predicates or the tie rule that the suite misses?

Output: each issue as "**ADVS3G-NN — <critical|high|medium|low> — OPEN: <title>**" with file:line, evidence (own probe output), reachability, proposed fix; status of ADVS3-04 and ADVS3F-01..03 (RESOLVED / NOT RESOLVED); summary count line; final line "**Overall verdict: PASS**" (no open critical/high/medium) or "**Overall verdict: FAIL**". No style findings.
