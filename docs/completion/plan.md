# Continuous development to completion — recalculated plan (2026-11-08)

Recalculated from the verified repository state after the overnight run (`docs/overnight/report.md`). Targets are
quality-gated, never quotas. Counts below are measured, not carried over from prompts.

## Starting position (measured)
- Assessment MCQs 1,901 (1,856 reviewed + 12 new 2.4 + 33 legacy unrecorded; 1 draft); knowledge checks 722; PBQs 9.
- Concepts 718: basic 427 / applied 249 / deep 42 (measured demand).
- Application-level items needed so every concept has >= 2 distinct application/advanced items: **606**
  (`gap-application.json`; largest: 5.2 47, 3.1 44, 5.1 43, 3.4 42, 3.3 38, 2.4 37, 2.2 34, 3.2 32).

## Target allocation (quality-gated)
1. **Application scenarios for basic-level concepts (~600):** two genuine decision scenarios per concept that lacks
   them; objective order by exam weight x gap (D5, D3, D2, then D1/D4 remainder).
2. **Warranted advanced items (~150):** only for concepts where multi-constraint reasoning is genuinely tested
   (Phase 2 estimate ~145).
3. **Scenario diversity extras (~300):** varied settings/roles for high-weight objectives.
   => projected bank ~2,950 assessments if every batch passes review; fewer if quality requires.
4. **PBQs toward 75:** practical competencies (rule tables/ACLs, segmentation and placement, log triage, incident
   response, vulnerability prioritisation, IAM/authn/authz, cloud security, crypto/PKI, secure architecture,
   malware/attack analysis, risk/GRC calculations, BC/DR). Not equal per objective.

## Pipeline per batch (every batch)
draft (staged JSON outside the bank) → automated gate (schema, 4 options + 4 explanations, BEST/MOST selection
explanation, measured demand = application/advanced, key position and length-rank cues, near-duplicate and
reversed-copy checks against the WHOLE bank incl. knowledge checks) → independent read-only AI review → fixes →
install into a new `questions/domain_N_scenario_<batch>.json` (review status recorded) → regenerate reports → full
suites from a temp cwd → checkpoint in `progress-log.md`.

## Status tracking
drafted (staged) | implemented (in bank, agent_draft) | independently AI-reviewed | human/SME-verified (none).

## Approvals still required
D-1 (mastery v2 activation), real-user pilot, commit/push, human/SME review.

## Outcome (2026-11-08, measured by `tools/completion_metrics.py` → `metrics.json`)
- Assessment MCQs 1,901 → 2,560 (knowledge checks unchanged at 722). Completion batches installed 659 items after
  the gate and an independent AI review per batch; 59 left-out verdicts (56 distinct items) at first review; all but 3 (Q3224, Q3243, Q3284) were reworked
  and re-reviewed; reviewer relabels and implementer distractor rewordings are logged (manifest
  `installed-batches.json`, `post-install-edits.json`).
- Every taught concept (718/718) has >= 2 application/advanced assessment items (target 1 met). Measured demand:
  recall 369, understanding 538, application 1,304, advanced 349. Warranted advanced items: 65 drafted for D3/D4,
  56 installed from those batches, 46 of them judged genuinely advanced by reviewers (10 relabelled medium); 6 more
  reworked advanced-batch items were installed later at medium in rework batch rev4 (target 2 partly met; D1/D2/D5 advanced batches not done).
- Scenario diversity (target 3) was addressed only through the application batches; no separate diversity batch.
- PBQs 9 → 59 (target 4: 75–100 not reached). Every completion PBQ passed the gate in force when it was installed and an independent review; the graded
  cross-task-leak check was added late and installed PBQ-0042 fails it (1.57/5 partial hint, documented debt); 14 competencies covered. Three attack-analysis PBQ topics
  were dropped after model safeguards stopped their drafting twice (logged; not retried).
- Status: implemented items are independently AI-reviewed; NONE is human/SME-verified.
