# CX-8 definition inventory (2026-11-09, W-CX8)

Read-only recount of lesson concept definitions in `src/security_plus_engine/data/curriculum/objective_*.json` against prior source-check records (`docs/phase3/c1/verification*.json`, 7 batch files, 583 records). Machine-readable: `inventory.json`. Nothing in curriculum or questions was edited.

## Headline counts

- Lesson definitions: **718** (blueprint lists 719; 4.1-C01 is the reserved historical HTTPS concept with no lesson definition).
- `definition_basis`: official_term_only **427**, primary_source **291**. The often-quoted "427" is exactly the official_term_only count.
- **Definitions lacking an inspected primary source: 548** (not 427). Rule: no prior record with verdict `verified` backed by at least one fetched source with a recorded quote, for the current text.
  - 427 official_term_only (of which 17 have a prior `verified` record but were never upgraded);
  - 138 labelled primary_source whose only evidence is an authoring-time source_ref/URL (no inspection record; a URL alone is not verification);
  - minus/plus: 1 definition (1.4-C17) whose prior `verified` record predates a text change, so it counts as lacking.
- Prior-record categories: verified 170, partially verified 267, checked but no primary source found 142, cited at authoring with no inspection record 138, verified-then-changed 1.
- Referenced by items: **548 of 548** lacking definitions are the `concept_id` of at least one non-retired assessment question / knowledge check or listed in a PBQ. Every lesson concept is item-referenced, so priority within the queue is by item count (see `question_ids` per row).
- All prior records are AI-agent reviews, not SME/human verification. For CX-8 every definition starts as UNVERIFIED until inspected in this run.

## By domain

| Domain | Concepts | official_term_only | primary_source label | Lacking inspected source | Prior verified | Prior partial | Prior none-found | Cited, no record |
|---|---|---|---|---|---|---|---|---|
| 1 | 109 | 53 | 56 | 103 | 6 | 34 | 17 | 51 |
| 2 | 132 | 75 | 57 | 92 | 40 | 49 | 20 | 23 |
| 3 | 114 | 75 | 39 | 68 | 46 | 45 | 23 | 0 |
| 4 | 216 | 109 | 107 | 172 | 44 | 75 | 33 | 64 |
| 5 | 147 | 115 | 32 | 113 | 34 | 64 | 49 | 0 |

## By objective

| Objective | Concepts | official_term_only | Lacking inspected source | Lacking and item-referenced |
|---|---|---|---|---|
| 1.1 | 10 | 6 | 10 | 10 |
| 1.2 | 38 | 21 | 36 | 36 |
| 1.3 | 18 | 13 | 17 | 17 |
| 1.4 | 43 | 13 | 40 | 40 |
| 2.1 | 19 | 17 | 18 | 18 |
| 2.2 | 30 | 17 | 19 | 19 |
| 2.3 | 23 | 7 | 13 | 13 |
| 2.4 | 40 | 24 | 32 | 32 |
| 2.5 | 20 | 10 | 10 | 10 |
| 3.1 | 32 | 22 | 19 | 19 |
| 3.2 | 30 | 17 | 17 | 17 |
| 3.3 | 25 | 18 | 18 | 18 |
| 3.4 | 27 | 18 | 14 | 14 |
| 4.1 | 33 | 15 | 22 | 22 |
| 4.2 | 10 | 4 | 8 | 8 |
| 4.3 | 33 | 19 | 28 | 28 |
| 4.4 | 20 | 10 | 17 | 17 |
| 4.5 | 32 | 15 | 25 | 25 |
| 4.6 | 36 | 13 | 28 | 28 |
| 4.7 | 21 | 18 | 20 | 20 |
| 4.8 | 20 | 9 | 14 | 14 |
| 4.9 | 11 | 6 | 10 | 10 |
| 5.1 | 33 | 29 | 29 | 29 |
| 5.2 | 38 | 28 | 27 | 27 |
| 5.3 | 18 | 13 | 13 | 13 |
| 5.4 | 21 | 17 | 17 | 17 |
| 5.5 | 18 | 12 | 11 | 11 |
| 5.6 | 19 | 16 | 16 | 16 |

## Method and limits

- Item references come from the `concept_id` field of `data/questions/domain_*.json` (retired items excluded) and PBQ `concept_ids`. A definition can also influence items mapped to other concepts (distractors); that wider reach is not counted here.
- Text-change detection compares current definitions with the text stored in `definition-sample*.json`; 17 definitions changed after sampling (16 via applied C1 fixes).
- The objectives PDF (scope source) lists terms, not definitions: it can confirm coverage, never definition accuracy.
