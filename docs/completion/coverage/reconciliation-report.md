# G-COV — Official PDF v2.0 reconciliation and "version 5.0" provenance

Worker: W-COV (agent). Date: 2026-11-09. Scope: QUEUED #5, plus the v5.0 provenance part of QUEUED #6 (`docs/completion/resume-checkpoint.md`).
Status: **agent extraction and comparison. Not human or SME verified.** No engine code, data, curriculum, question or learner file was changed. The only files written are this report and `pdf-v2-extraction.json`.

## 1. Bottom line

- **Provenance.** "Version 5.0" is **an official CompTIA document version**. It is not an internal dataset number and not a documentation error. The local PDF `docs/references/sy0-701-official-exam-objectives-v2.pdf` is an **earlier official edition, Version 2.0**, of the same SY0-701 blueprint. The derived inventories were built from the later Version 5.0 edition, and they still match it exactly.
- **Derived inventories against v5.0:** 0 discrepancies across 797/797 outline items and 327/327 acronym rows, including expansions and page numbers.
- **Derived inventories against the local v2.0 PDF:** 13 discrepancy rows (§5). Every one is a CompTIA edit between v2.0 and v5.0, not a transcription defect. Six of them affect coverage meaning, but only if v2.0 were treated as the authority. It should not be, because v5.0 is the later edition (§4).
- **Domains, objectives and weights:** 5 domains, 28 objectives and the weights 12/22/18/28/20 are identical in both editions and in the derived data. The objective titles are word-identical too. The only title difference is a missing trailing period, which is cosmetic (D-11).

## 2. Method

1. **PDF text.** I ran `python3 -I tools/pdf_text.py` on the local PDF. That is the repo's standard-library extractor; I used it read-only. It gave 2,670 positioned text runs over 21 pages. Page rendering was not possible because poppler is not installed, and I installed nothing. So there was **no visual check**: layout was judged from x/y coordinates only.
2. **Outline parse.** I imported `parse()` and `outline()` from `tools/official_objectives.py` unchanged, using a scratch wrapper outside the repo that skips that tool's SHA gate. I also wrote a column- and row-based acronym parser in scratch.
3. **Parser validation.** I fetched the URL recorded in `sy0_701_coverage.json` (CompTIA's public asset host). Its SHA-256 is `64e5a75d…690eba`, which equals the recorded hash. Running the same parsers on that copy reproduced `docs/sources/sy0-701-v5-objectives.tsv` (797/797 rows: level, page, path and text) and `sy0-701-v5-acronyms.tsv` (327/327 rows: page, term and expansion) **exactly**. The fetched copy stayed in the session's tool-results folder. It was not copied into the repo or committed.
4. **Completeness check on v2.0.** Every word in the body text of pages 4–16 is accounted for by an extracted item or objective title. What is left over is only domain headings, objective numbers and bullet glyphs. I checked the zero-trust block (page 4) and 2.3 race conditions (page 7) directly from raw coordinates.
5. **Edition diff.** I diffed the raw text of v2.0 against v5.0 line by line, without using the outline parser. Apart from the footers, it found only the differences in §5 and §4.
6. **Comparison with derived data.** I compared the v2.0 extraction with `src/security_plus_engine/data/sy0_701_official_items.json` (items and acronyms), `sy0_701_acronyms.json` (expansions), `sy0_701_objectives.json` (domains, weights, titles) and the curriculum `objective_*.json` files (title and `sources` metadata only). Items were matched on objective plus case-folded text, then parent, with 4 manual pairings for renamed labels. I also checked for duplicate IDs, duplicate paths, item-ID versus objective prefixes and concept IDs that cross objectives.
7. **Version references.** I grepped the whole repo, excluding `data/user/`, `.git` and the venvs (§4.3).

## 3. Counts

| | Local PDF v2.0 | Derived (= v5.0) |
|---|---|---|
| Domains / objectives | 5 / 28 | 5 / 28 |
| Outline items (L1/L2/L3/L4) | 798 (176/533/88/1) | 797 |
| Items matched to a derived item_id | 797 (all 797 derived items matched; 0 extra derived) | — |
| Item rows with any difference | 18 (11 in 1.2 zero trust, 1 in 2.2, 1 in 2.3, 4 in 4.1, 1 in 4.6) | — |
| Acronym rows (pp. 17/18/19/20) | 328 (69/92/87/80) | 327 (69/92/87/79) |
| Acronym rows with any difference | 2 (DNAT expansion, TOE extra) | — |
| Duplicate acronym terms (identical in both) | MAC, PAM, RA, RBAC, SAN | same |
| Repeated item labels within one objective (legitimate, distinct paths and concepts) | 2.4 Brute force ×2, 2.5 Encryption ×2, 5.1 Change management ×2 | same |
| Duplicate item IDs / duplicate paths / ID–objective prefix mismatch / cross-objective concept links | — | 0 / 0 / 0 / 0 |
| Derived mapping status | — | 797 mapped (651 crosswalk, 85 children, 61 manual) |

## 4. Version provenance (QUEUED #6 part 1)

### 4.1 Evidence

| Property | Local PDF (`…-v2.pdf`) | Recorded source (`comptia-sy0-701-v5`) |
|---|---|---|
| SHA-256 | `ed25b6ac…a21abc16` | `64e5a75d…690eba` (equals the value recorded in `sy0_701_coverage.json`, `sy0_701_acronyms.json` and `sy0_701_official_items.json`) |
| Running footer | "Exam Objectives Version 2.0" on pp. 1–16 and 18–20, but **"Version 1.0" on p. 17** (an internal inconsistency in v2.0) | "Exam Objectives Version 5.0" on all pages checked (1–20) |
| Copyright line | © 2023 CompTIA | © 2023 CompTIA |
| PDF CreationDate (Info dictionary) | 2023-03-20 | 2023-07-31 |
| Print code, p. 21 | 10179-Jan2023 | 10179-Jan2023 |
| Test details, p. 3 | the values for "Number of questions" and "Length of test" are **empty** | "Maximum of 90" and "90 minutes" |
| Retrieval | user-copied 2026-11-09 | CompTIA asset URL, retrieved 2026-11-05 and fetched again 2026-11-09 by this worker (same hash) |

### 4.2 Classification

- **Official publication version.** Both editions are CompTIA publications that state their version in the running footer. Version 5.0 is CompTIA's own label, and it is the one currently served at the recorded CompTIA URL. Version 2.0 is an earlier edition: it was created about four months before v5.0 and has the same print code and copyright.
- **Not an internal dataset version.** The repo's `schema_version` is 1. The labels `comptia-sy0-701-v5` and `document_version: "5.0"` copy the PDF footer. They are not a dataset counter.
- **Not a documentation error.** CLAUDE.md, README.md, the curriculum source titles ("…Exam Objectives, version 5.0…") and `docs/coverage-audit.md` ("footer reads Exam Objectives Version 5.0") are accurate.
- **The actual gap.** The repo has no record that the local reference PDF is a different, earlier edition. A reader comparing it with the docs would see a version mismatch. I could not confirm which edition CompTIA considers in force for current exam delivery beyond "v5.0 is what the official URL serves today". No CompTIA changelog was inspected.

### 4.3 Where "version 5.0" / v5 appears (99 files)

| Area | Files | What the reference is |
|---|---|---|
| Engine data | 5 | `source.document_version "5.0"` and `id comptia-sy0-701-v5` in `sy0_701_coverage.json`, `sy0_701_objectives.json`, `sy0_701_acronyms.json` and `sy0_701_official_items.json`; source refs in `acronym_notes.json` |
| Curriculum (28 objective files) | 28 | `sources[].title` "CompTIA Security+ SY0-701 Exam Objectives, version 5.0, objective X.Y", URL = the recorded asset, plus `*_source_refs: comptia-sy0-701-v5` |
| Engine code | 2 | UI and coverage captions "v5.0 objectives" (`web_app.py:504`, `coverage.py:233`) |
| Tools / tests | 6 / 3 | `official_objectives.py`, `build_coverage_matrix.py`, `check_phase2.py`, `acronym_coverage.py` and others; `test_coverage.py:54` and `test_phase2_coverage.py:41` assert `document_version == "5.0"` |
| Docs | CLAUDE.md, README.md, 37 other docs, 16 under `docs/completion` | Phase-2 / coverage audit / handoff / per-objective checklists / Codex logs |

All of these correctly describe the v5.0 basis, so none of them needs correcting. Grep hits on "mastery v5" or "policy v5" are a different subject and were excluded.

## 5. Discrepancy table (derived inventories compared with local PDF v2.0)

The "Derived entry" column always equals v5.0. Severity rates what would happen if v2.0 were adopted as the authority. **Recommended authority: v5.0**, so for most rows the proposed correction is "no data change".

| ID | Type | PDF v2.0 page | v2.0 entry | Derived entry (= v5.0) | Proposed correction | Severity |
|---|---|---|---|---|---|---|
| D-01 | mis-transcription: case | 4 | "Zero trust", "Control plane", "Data plane", "Subject/system", "Policy enforcement point" | 1.2-T08/T09/T15/T17/T18: "Zero Trust", "Control Plane", "Data Plane", "Subject/System", "Policy Enforcement Point" | None (v5.0 casing) | cosmetic |
| D-02 | hierarchy (mis-mapped parent) | 4 | Policy Engine under **Data plane** | 1.2-T14 Policy Engine under **Control Plane** (1.2-C18) | None. v5.0 is the later edition. Placing PE under the control plane also agrees with the agent's understanding of NIST SP 800-207, which was not re-inspected in this run. | affects-coverage (v2-only) |
| D-03 | hierarchy (mis-mapped parent) | 4 | Policy Administrator under **Data plane** | 1.2-T13 under **Control Plane** (1.2-C19) | None (as D-02) | affects-coverage (v2-only) |
| D-04 | label + hierarchy | 4 | "Secured zones" under **Control plane** | 1.2-T16 "Implicit trust zones" under **Data Plane** (1.2-C15) | None to items. This is the source of the existing **C15 semantic correction**: the original blueprint's "Secured zones / control-plane" meaning matches v2.0. Propose recording v2.0 p. 4 as the documented origin of C15's legacy meaning (docs or provenance note only). | affects-coverage (already handled by C15 revision 2) |
| D-05 | label (spelling) | 6 | "Typo squatting" | 2.2-T32 "Typosquatting" (2.2-C28) | None. Optionally add "typo squatting" as a search or alias keyword on 2.2-C28. | cosmetic |
| D-06 | extra in PDF (missing from derived) | 7 | 2.3 Application / Race conditions / "Target of evaluation (TOE)" (L3) | absent (2.3 has 29 items; v5.0 also has 29) | Do not add as an official item, because v5.0 removed it (it is a Common Criteria term misplaced under race conditions). Optional: note it as a v2-only term. | affects-coverage (v2-only) |
| D-07 | label (spelling) | 10 | "Connections methods" (and the 3 children's parent path) | 4.1-T26 "Connection methods"; T27–T29 paths | None | cosmetic |
| D-08 | label (terminology) | 12 | "Temporal accounts" | 4.6-T41 "Ephemeral credentials" (4.6-C34) | None to items. Propose adding "temporal accounts" as an alias keyword or note on 4.6-C34, so that learners using v2.0-era material recognise the term. | affects-coverage (terminology) |
| D-09 | acronym expansion | 17 | DNAT = "Destination Network Address Transaction" | ACR-066 "…Translation" | None. The v2.0 wording is a typo, corrected in v5.0. | cosmetic |
| D-10 | acronym extra in PDF | 20 | TOE = "Target of Evaluation" (row 287 of 328) | absent (327 rows) | Do not add to the 327-row v5.0 baseline. Optional: record as a v2-only row. | affects-coverage (v2-only) |
| D-11 | title punctuation | 4–9 | objective titles end with "." | `sy0_701_objectives.json` and curriculum `title` for 1.1–3.4 lack the final period (4.1–5.6 keep it) | Normalise in a later metadata pass, or leave as is: the words are identical. Touches engine data and curriculum metadata. Check tests and IDs first. | cosmetic |
| D-12 | front matter | 3 | number of questions and test length empty | README/roadmap "90 items, 90 minutes" (matches v5.0 p. 3) | None | cosmetic |
| D-13 | page footer | 17 | footer says "Version 1.0" (all other pages say 2.0) | — | None. This is an internal inconsistency in the v2.0 PDF; documented here only. | cosmetic |

Not inventoried, and out of scope in both editions: page 21's hardware/software sample list and the policy and front-matter text on pages 1–3.

Rows that are mis-transcriptions against the edition actually used (v5.0): **0**. Missing / extra / duplicated / mis-mapped derived entries against v5.0: **0**.

## 6. Corrections that would touch curriculum, question or engine metadata (proposed only)

None of these is required for coverage accuracy against v5.0. The coordinator should route any adopted change through the reviewed pipelines.

1. **Provenance note (docs or data metadata).** Record the local PDF as `comptia-sy0-701-v2` (sha `ed25b6ac…`, Version 2.0, created 2023-03-20) and mark it superseded by v5.0. Recommend keeping a local, uncommitted copy of v5.0 for future audits. Touches docs only, unless a `superseded_sources` field is added to the coverage JSON, which would be an engine-data change needing test updates.
2. **Alias keywords** on 2.2-C28 ("typo squatting") and 4.6-C34 ("temporal accounts"). This is a concept-map change in `sy0_701_objectives.json`. It is generated study-aid content and should go through review.
3. **C15 legacy-meaning provenance.** Cite v2.0 p. 4 as evidence for the pre-correction "Secured zones" meaning. Docs only; the revision policy stays unchanged.
4. **Title trailing periods** (D-11), in `sy0_701_objectives.json` and curriculum objective files 1.1–3.4. Cosmetic.
5. **No question, answer-key, mastery or learner-data change** follows from this reconciliation.

## 7. Limits

- Agent work only. The outline parser that produced the derived TSV is the same one used here. I validated it against v5.0, and the word-accounting and raw edition diff do not depend on it, but a layout error affecting both editions in the same way would not be detected. There was no rendered or visual page check (poppler is absent and nothing was installed).
- This confirms **term and outline coverage only**. The PDF lists topics, not definitions, so it says nothing about definition accuracy (CX-8 remains open). Keyword expansions, relationships and concept mappings beyond item identity were not re-reviewed.
- Which edition CompTIA treats as current is inferred from the official URL serving v5.0. No CompTIA revision history was inspected.
- The PDF is copyrighted. `pdf-v2-extraction.json` stores identifiers, short topic and acronym labels, and page references only, which is the same granularity as the committed TSVs. Neither PDF was committed or copied into the repo.

## 8. Files

- `docs/completion/coverage/pdf-v2-extraction.json`: domains (with heading pages), 28 objectives (title, first page, item count), 798 items (level, page, path, label, matched `derived_item_id`, differences), 328 acronym rows (page, term, expansion, matched `derived_entry_id`, differences), and counts.
- `docs/completion/coverage/reconciliation-report.md`: this file.
