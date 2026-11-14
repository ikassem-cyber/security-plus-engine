# Gate 3 — Curriculum and assessment quality (read-only)

Reviewer: independent read-only AI agent (scratch scripts outside the repository). The audit lead reproduced the starred
(★) findings. All conclusions are AI judgements: agreement with earlier AI reviews is not proof of correctness, and
**no human or SME review exists anywhere in the repository** (no `human_verified` status, `independently_verified`
false everywhere).

## Verdict

- **Gap counts: correct arithmetic.** Every reported count reproduces from raw data (612 / 62 / 576 / 95 / 580 / 34).
- **"Applied" coverage is label-inflated: HIGH, metric validity.**
  - ★ 600 assessment items are tagged `scenario` + `medium` but have prompts under 20 words.
  - In a random sample of 22, about 20 were pure recall. Some short stems are light applied items (e.g. Q0073 "move toward zero trust… MOST directly supports"), so the count below is an estimate.
  - With a ≥20-word realism proxy, concepts at "applied" fall from 656 to 362. The real scenario-diversity gap is therefore about 356, not 62.
- **Answer keys:** no suspected wrong key in 106 sampled assessment MCQs, stratified across all domains. 59 came from the hard bank and 18 from supplements. An automated check of all 2,611 items found no key/rationale contradiction. No critical content defect was found. A sample cannot exclude errors in the remaining ~1,780 assessment items.
- **Knowledge checks leak assessment items: HIGH, evidence validity.**
  - ★ 91 assessments use exactly a knowledge check's option set.
  - 233 assessments share their correct-answer text with a same-concept knowledge check (D3 88, D5 85).
  - The lesson effectively previews the assessment item, which inflates assessment evidence.
  - Exception: shared category option sets (control types, risk strategies) are legitimate.

## Per-objective coverage (718 taught concepts; reserved 4.1-C01 excluded)

Column key:
- **Found.**: concepts with an easy or foundational assessment item.
- **Applied tool / ≥20w**: concepts at "applied" as the tool counts them, and with the ≥20-word realism proxy.
- **Hard**: concepts with at least one hard item.
- **PBQ**: concepts covered by a PBQ.
- **Primary def**: concepts with a `primary_source` definition.

| Obj | Concepts | Assess | KC | Found. | Applied tool | Applied ≥20w | Hard | PBQ | Primary def |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1.1|10|24|11|8|4|4|2|0|4|
|1.2|38|91|41|20|17|16|7|0|16|
|1.3|18|47|18|3|16|16|4|0|4|
|1.4|43|142|43|12|39|38|13|10|27|
|2.1|19|75|19|10|19|18|3|0|2|
|2.2|30|72|30|1|30|14|5|0|4|
|2.3|23|65|23|1|23|15|8|0|6|
|2.4|40|112|40|3|40|25|7|2|10|
|2.5|20|50|20|0|20|6|4|0|1|
|3.1|32|82|32|0|32|8|5|0|0|
|3.2|30|93|30|3|30|14|11|3|0|
|3.3|25|59|25|0|25|5|4|0|0|
|3.4|27|65|27|0|27|10|3|6|0|
|4.1|33|86|33|3|32|16|5|5|7|
|4.2|10|26|10|2|10|10|3|0|4|
|4.3|33|77|33|1|32|21|6|9|9|
|4.4|20|49|20|4|16|14|4|0|7|
|4.5|32|84|32|6|29|15|7|9|10|
|4.6|36|86|36|3|33|12|5|0|15|
|4.7|21|49|21|5|17|12|2|0|2|
|4.8|20|58|20|8|16|16|4|5|6|
|4.9|11|30|11|1|10|10|1|1|4|
|5.1|33|80|33|4|30|7|4|0|0|
|5.2|38|94|38|7|34|10|9|5|0|
|5.3|18|48|18|0|18|9|4|0|0|
|5.4|21|55|21|0|21|9|5|0|0|
|5.5|18|45|18|1|17|8|5|0|0|
|5.6|19|45|19|0|19|4|2|0|0|
|**Total**|718|1889|722|106|656|362|142|55|138|

`docs/coverage-matrix.*` and `docs/content-backlog.*` match this table exactly. The discrepancies come from the labels and review statuses they trust, not from their arithmetic.

Further discrepancies:
- `tools/content_audit.py:53` treats the status `not_recorded` as reviewed. 33 legacy items, Q0001–Q0033, have no `content_review` record; their review is documented only in prose (`docs/question-review.md`). Even so, the objectives containing them (1.2, 1.4, 2.1, 4.5) show `complete_reviewed`.
- CLAUDE.md says the bank holds 1,253 questions. ★ The actual bank holds 2,611: 1,889 assessments and 722 knowledge checks.

## Reported gaps: count check and educational appropriateness

### Foundational assessment: 612 reported, 612 recomputed
This is mostly a design choice:
- Every concept (718/718) has knowledge checks, but knowledge checks deliberately give no mastery evidence.
- 297 assessments, 266 of them labelled medium, are keyed to the literal concept name and are effectively foundational.
- The real problem is difficulty mislabelling, not missing items.

### Scenario diversity: 62 reported, 62 recomputed
The tool's rule counts correctly but understates the gap. With the ≥20-word proxy it is about 356.

### Hard-item candidates: 576 reported, 576 recomputed
Sample of 44: 11 warranted (25%), 10 unclear, 23 not warranted. Estimated about 145 concepts warrant a hard item (roughly 75–230; up to about 280 if every unclear case is warranted).
- **Warranted:** 1.4-C25, 1.4-C33, 2.2-C17, 2.4-C17, 3.2-C23, 4.5-C04, 4.6-C11, 4.6-C35, 5.1-C27, 5.2-C33, 5.2-C38.
- **Not warranted, e.g.:** 1.2-C07 Accounting, 2.4-C05 Bloatware, 3.3-C03 IP, 4.9-C10 Dashboards, 5.1-C03 AUP.

### PBQ candidates: 95 reported, 95 recomputed
This is a lower bound: 171 of 327 acronym rows have no skill family.
- Sample of 35: 20 warranted, mostly as items inside composite PBQs; 4 unclear; 11 not warranted.
- About 8–10 composite PBQs would cover most of the warranted gaps.
- Some gaps are mapping omissions:
  - PBQ-0001 practises ACLs, but 2.5-C11 is not linked.
  - PBQ-0007 uses CVE/KEV, but 4.3-C18 is not linked.

### Definitions without primary-source verification: 580 reported, 580 recomputed
- The 138 `primary_source` citations were checked by AI only.
- Domains 3 and 5 have no primary-source definitions at all (261 concepts).
- `docs/source-verification-2026-11-07.md` cites 2026 documents (RFC 9846, RFC 9989, CISA BOD 26-04) that the reviewer could not confirm. Treat them as unverified claims.

### Ambiguous or unresolved acronyms: 34 reported, 34 recomputed
The 34 rows are 22 ambiguous and 12 unresolved, and most dispositions are justified:
- **Ambiguous:** the terms are overloaded (MAC, PAM, RA, RBAC, SAN), or CompTIA's own expansion is wrong (CVE, FTPS, URL, FIM).
- **Unresolved:** each of the 12 (AI, ML, CIO, CTO, PBX, UAV, …) has a stated reason.
- CTM and ISO could reasonably be mapped to 1.4 and 5.1.

## Item defects (no critical)

| ID(s) | Issue | Severity | Confidence |
|---|---|---|---|
| ~600 items, e.g. Q1114, Q1399, Q2028, Q2089, Q2146, Q2186, Q1594, Q1658, Q1448, Q0663, Q1548, Q1972 | Labelled scenario/medium; mostly one-line recall; inflates applied coverage and mastery dimensions | High | High |
| ★ 91 assessments / 233 answer-text overlaps | Knowledge checks preview assessment items | High | High |
| Q1291, Q1293, Q1540, Q2028, Q1658, Q0663, Q0685 and similar | Absurd distractors ("A larger monitor", "bigger MTU", "brighter lighting", "Issuing a press release") | Medium | High |
| ★ Q1734 | Stem "In that same arrangement…" depends on Q1733's context; served alone it is unanswerable | Medium | High |
| ★ PBQ-0001 T2 (`pbq._grade_rules`) | Over-permissive rule set (any→any https, any→any smtp, mgmt_lan→any ssh, plus sql) scores 4.86/8 (61%) while allowing the "must never" flow internet→mail_server and 10 other forbidden flows | Medium | High (reproduced) |
| Q1705 | "Fine" vs "Sanction" overlap | Low | Medium |
| Q0782 and several core "hard" items | Hard label on short, single-step items | Low | Medium |
| 394 of 863 BEST/MOST/FIRST items | Qualifier explanation under 15 words and often circular | Low–Medium | Medium |
| Q2285 | DLL search-order hijacking mapped to 2.3-C01 Memory injection | Low | Medium |
| Match PBQ tasks | Per-item credit without chance correction (a constant answer earns 1–2 points); documented | Low | High |

### Duplicates
- No exact duplicate prompts.
- 29 near-duplicate prompt pairs at Jaccard ≥ 0.6, e.g. Q1648/Q1781, Q0436 (knowledge check)/Q2165, Q0638/Q0889, Q0084/Q0085.
- 101 groups share an identical option set (91 assessment–knowledge-check pairs, above).

### PBQs (all 7)
- Each reference solution scores full marks.
- The reviewer found no wrong solution:
  - PBQ-0003: SFTP is chosen for the single-port partner constraint.
  - PBQ-0004: TACACS+ "encryption" is correctly hedged.
  - PBQ-0006: SLE 120k, ALE 60k → 12k, net 3k.
- Blank, select-all, reversed-order and allow-any-any submissions score 0 on the chance-corrected task kinds.

## Verification levels

| Content | No record | AI-generated, unreviewed | AI-reviewed | Primary-source basis | Human-verified |
|---|---:|---:|---:|---:|---:|
| Assessment MCQs (1,889) | 33 (Q0001–Q0033) | 0 | 1,856 | n/a | 0 |
| Knowledge checks (722) | 0 | 0 | 722 | n/a | 0 |
| PBQs (7) | 0 | 0 | 7 | n/a | 0 |
| Lesson modules (28) | 0 | 0 | 28 | — | 0 |
| Lesson definitions (718) | — | — | — | 138 (citations AI-checked) / 580 official term only | 0 |
| Blueprint concepts (719) | — | 597 generated, 122 generated + audited | 714 source-checked (AI) + 5 supplemental | — | 0 |
| Acronym rows (327) | — | — | 327 generated_reviewed | — | 0 |

## Content-quality roadmap (domain weight, then educational importance)

### Cross-cutting, do first
1. Re-label difficulty and `question_type` on the ~600 recall items, or add a scenario-richness rule to `coverage_matrix.concept_level`. Then regenerate the backlog; every coverage metric depends on this.
2. Separate the knowledge checks that duplicate assessment option sets or answer text.
3. Fix Q1734 and rewrite the absurd distractors.
4. Make `content_audit` stop counting `not_recorded` as reviewed, and add review records for Q0001–Q0033.
5. Rework rule-table partial credit: weight "must never" flows, or cap the score when one is allowed.
6. Set the hard-item target at about 145 warranted concepts, not 576.
7. Have a human or SME spot-check a stratified sample. This is the only way past L3.

### By domain

| Order | Domain (weight) | Objectives in priority order | Main actions |
|---|---|---|---|
| 1 | D4 (28%) | 4.6, 4.5, 4.1, 4.3, 4.4, 4.7, 4.8, 4.2, 4.9 | IAM composite PBQ (4.6). Email-authentication DNS PBQ (4.5-C20..C22). Real scenarios for 4.6, 4.5 and 4.1. Link 4.3-C18 to PBQ-0007. SIEM/log-correlation PBQ (4.4-C15, 4.9-C11). |
| 2 | D2 (22%) | 2.4, 2.2, 2.5, 2.3, 2.1 | Attack-identification PBQ from logs (SQLi/XSS/on-path/DDoS). Rich scenarios for 2.5 (6/20) and 2.2 (14/30). Link 2.5-C11 to PBQ-0001. |
| 3 | D5 (20%) | 5.2, 5.1, 5.6, 5.4, 5.5, 5.3 | Weakest scenario realism (5.1 7/33, 5.2 10/38, 5.6 4/19). BIA/RPO/MTTR numeric PBQ. Primary-source definitions (0/147). Separate the 5.2 knowledge checks. |
| 4 | D3 (18%) | 3.1, 3.3, 3.4, 3.2 | 3.3 (5/25) and 3.1 (8/32) are mostly recall. Device-placement PBQ (3.2). De-duplicate option sets in 3.4/3.3/3.1. Primary-source definitions (0/114). |
| 5 | D1 (12%) | 1.2, 1.4, 1.1, 1.3 | Scenario items for 1.2 (21 concepts at basic). Data-protection selection PBQ (1.4). Applied items for 1.1 (4/10). |
