# G-COV independent verification (W-COV2)

Date: 2026-11-09. Verifier: W-COV2 (independent AI agent; not human/SME).
Scope: **term coverage only** — that every official SY0-701 v5.0 objective bullet and acronym-list
row is present, correctly transcribed, placed and mapped. It does **not** assess definition
accuracy, lesson quality or question quality.

Section 1–5 were recorded before reading `reconciliation-report.md` or `pdf-v2-extraction.json`.
Section 6 is the comparison made afterwards.

## 1. Sources and metadata

| Item | Observed | Engine record | Result |
|---|---|---|---|
| v5.0 PDF (scratchpad copy) sha256 | `64e5a75d…c73690eba`, 191,074 bytes, 21 pages | `64e5a75d…c73690eba` (official_items, acronyms, coverage, objectives JSON) | match |
| v5.0 version footer | form-XObject footer reads "Exam Objectives Version 5.0", "Copyright © 2023" | `document_version: "5.0"` | match |
| v5.0 PDF dates | CreationDate/ModDate D:20230731 | — | informational |
| Recorded URL (`assets.ctfassets.net/…/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf`) | fetched 2026-11-09 with curl; downloaded file sha256 = `64e5a75d…c73690eba` | same URL | **URL serves the recorded file** |
| `retrieved_on: 2026-11-05` | not independently verifiable | — | unverified (plausible) |
| Transcription TSVs | objectives TSV sha256 `d2abf9c9…ef89ced03`; acronyms TSV `43e35e76…8111f086` | same hashes recorded | match |
| Owner v2.0 copy `docs/references/sy0-701-official-exam-objectives-v2.pdf` | sha256 `ed25b6ac…12abc16`, 190,813 bytes, dates D:20230320; footers say "Version 2.0" on most pages but "Version 1.0" on one acronym page | not referenced by engine data | engine correctly does not use v2 |

## 2. Method

1. No PDF library or renderer was available (pdftoppm absent, the Read tool cannot render; no
   installs). I wrote my own standard-library extractor in the scratchpad (not the engine's
   `tools/pdf_text.py`/`tools/official_objectives.py`, which I did not read): zlib-decoded content
   streams, parsed ToUnicode CMaps, tracked text/CTM matrices to get (page, x, y, text) runs.
2. Objective body (pages 4–16): items assigned to objectives by the vertical position of the
   left-margin objective numbers; level from bullet marker glyph and indentation (third-level
   glyph sequences and a deeper fourth-level glyph detected separately); wrapped lines joined
   when x/y continuity matched; one column-break wrap (SIEM, 4.4) joined by hand.
3. Acronym list (pages 17–20): two columns × four pages, acronym x=54/321, expansion x=108/375,
   rows keyed by y, continuation lines appended.
4. Normalized line-by-line diff (difflib) against `sy0_701_official_items.json` (per objective,
   level|text) and `sy0_701_acronyms.json` (term|expansion, in order), plus page checks,
   concept-ID existence/objective checks against `sy0_701_objectives.json`, `docs/acronym-inventory.md`
   row check, and a lexical-overlap screen of item→concept names (all low-overlap cases read by eye).
5. Same extractor run on the v2.0 copy and diffed against v5.0.

Extraction artifacts of my own tool (ligature glyphs mapped differently per font, hyphen/space
at wrap points, acronym and expansion in one run) were each checked against the raw runs and are
not counted as engine discrepancies.

## 3. Counts (independent extraction vs engine)

| Measure | Independent (v5.0) | Engine | Result |
|---|---:|---:|---|
| Objectives | 28 (5 domains, weights 12/22/18/28/20) | 28, same weights | match |
| Objective statements | 28 | 28 titles | text match (trailing-period style varies; cosmetic) |
| Body bullet items (all levels) | 797 | 797 (`sy0_701_official_items.json`, TSV) | match |
| Per-objective item counts | 1.1:12 1.2:36 1.3:21 1.4:42 2.1:22 2.2:32 2.3:29 2.4:47 2.5:20 3.1:35 3.2:34 3.3:30 3.4:30 4.1:41 4.2:12 4.3:38 4.4:23 4.5:33 4.6:41 4.7:24 4.8:21 4.9:13 5.1:36 5.2:38 5.3:20 5.4:24 5.5:21 5.6:22 | identical | match |
| Item text and order | 797 | 797 identical after normalizing my artifacts | 0 mis-transcriptions |
| Item page numbers | — | 0 mismatches | match |
| Acronym rows | 327 (321 distinct terms; MAC×3, PAM×2, RA×2, RBAC×2, SAN×2) | 327 | match |
| Acronym term + expansion | 327 | 327 identical (in order) after normalizing my artifacts | 0 mis-transcriptions |
| Acronym page numbers (17–20) | — | 0 mismatches (TSV) | match |
| `docs/acronym-inventory.md` rows | — | 327, 0 term/expansion mismatches vs JSON | match |
| Items with no mapping | — | 0 (85 grouping headings mapped via children; all children mapped) | match |
| Concept IDs not found / from another objective | — | 0 / 0 (719 concepts) | match |

## 4. Discrepancy table (engine vs v5.0)

| # | Location | Observation | Severity | Status |
|---|---|---|---|---|
| D1 | 3.2-T34 "Selection of effective controls" | PDF draws a level-1 bullet glyph (•) but at level-2 indentation (x=419 in column 3; other level-1 bullets there are at x=410). Engine records level 2 under "Secure communication/access". The engine's parser documents that level is taken from indentation, not glyph (it also handles the 'o' glyphs at level 2). | Structural/ambiguous, not a term gap: the term is present and mapped (3.2-C29). | Accept; recommend noting the glyph/indent ambiguity next to T34. Non-substantive for term coverage. |
| D2 | 3.1-T11 "Air-gapped" | Level 4 (under Physical isolation). My first pass said 3; the raw glyph is a distinct, deeper marker (text x=87.6 vs 78.3). Engine is correct. | none | resolved in engine's favour |
| — | Source-text oddities preserved verbatim by the engine (e.g. "Advanced Encryption Standards 256-bit", "Common Vulnerability Enumeration", "Security Assertions Markup Language", "Universal Resource Locator") | These are as printed in v5.0. Engine keeps them verbatim and flags several as ambiguous. | none (correct) | — |

Missing items: 0. Extra items: 0. Mis-transcribed: 0. Mis-mapped (concept absent or wrong
objective): 0. Lexical screen: 4 leaf mappings with zero word overlap (Authenticating
people/systems → Authentication; Fail over → Failover testing; Prioritize → Prioritization) and
63 partial-overlap mappings (acronym-only concept names such as "SAML", "WO/SOW"); all read by eye
and judged semantically correct. Acronym-to-concept dispositions (111 mapped / 182 supplemental /
22 ambiguous / 12 unresolved) are study-mapping states, not transcription errors; the 12
unresolved rows are disclosed in `docs/acronym-inventory.md`.

## 5. v2.0 vs v5.0 differences (full diff of my extraction of both)

| Area | v2.0 (owner's local copy) | v5.0 | Engine follows v5.0? |
|---|---|---|---|
| 1.2 Zero trust capitalization | "Zero trust", "Control plane", "Data plane", "Subject/system", "Policy enforcement point" | "Zero Trust", "Control Plane", "Data Plane", "Subject/System", "Policy Enforcement Point" | yes |
| 1.2 Control-plane children | Adaptive identity, Threat scope reduction, Policy-driven access control, **Secured zones** | Adaptive identity, Threat scope reduction, Policy-driven access control, **Policy Administrator, Policy Engine** | yes |
| 1.2 Data-plane children | Subject/system, **Policy Engine, Policy Administrator**, Policy enforcement point | **Implicit trust zones**, Subject/System, Policy Enforcement Point | yes (C15 correction documented in CLAUDE.md) |
| 2.2 | "Typo squatting" | "Typosquatting" | yes |
| 2.3 Race conditions | TOC, **Target of evaluation (TOE)**, TOU | TOC, TOU (TOE removed) | yes (no TOE item) |
| 4.1 | "Connections methods" | "Connection methods" | yes |
| 4.6 Privileged access tools | "Temporal accounts" | "Ephemeral credentials" | yes |
| Acronyms | DNAT "…Address Transaction"; TOE row present (328 rows) | DNAT "…Address Translation"; no TOE (327 rows) | yes |
| Test details | "Number of questions" / "Length of test" values not present in text | "Maximum of 90" / "90 minutes" | n/a |
| Back matter | Hardware/software list placed in a different position in page order | same content after the acronyms | n/a (outside objectives) |

v2.0 has 798 body items (v5.0: 797); every other line is identical. No v2-only term
(Secured zones, TOE, Temporal accounts, Typo squatting, Connections methods, "Transaction") is in the engine inventory.

## 6. Comparison with the existing reconciliation (read after sections 1–5)

Compared against W-COV's `reconciliation-report.md` and the summary counts in `pdf-v2-extraction.json`.
The tooling was independent: W-COV used the repo's `tools/pdf_text.py` and `official_objectives.py`,
and I used a separate scratch extractor.

| Topic | W-COV | W-COV2 (this file) | Agreement |
|---|---|---|---|
| v5.0 hash, URL and footer | match; URL re-fetched with the same hash | same | agree |
| Engine vs v5.0 | 0 discrepancies, 797/797 items, 327/327 acronyms incl. expansions and pages | same | agree |
| v2.0 counts | 798 items (L4 = 1), 328 acronyms, 69/92/87/80 per page | 798 items, 328 acronyms; Air-gapped is the single L4 | agree |
| v2→v5 edits | D-01…D-10, D-12, D-13 | the same set (§5) | agree. W-COV counts 4.1 as 4 rows (label plus 3 child paths); I counted the label only. Same edit. |
| Title trailing periods (D-11) | cosmetic (1.1–3.4 lack ".") | cosmetic, same observation | agree |
| v2.0 p.17 "Version 1.0" footer | noted | noted | agree |
| 3.2-T34 glyph/indent ambiguity | not mentioned | D1 (non-substantive) | **new observation**; it does not change the verdict |
| Mapping semantics | identity/prefix checks only | plus a lexical screen and eye review of 67 low-overlap mappings, all judged correct | complementary |
| Shared-method risk | W-COV notes its parser is the one that built the TSV | mitigated: a different extractor reproduced the TSV content | strengthens W-COV's result |

No disagreements on substance. W-COV's optional suggestions (alias keywords "typo squatting" and
"temporal accounts", and a v2.0 provenance note for C15) are reasonable but not needed for v5.0 term
coverage.

## 7. Verdict

**G-COV term-coverage: PASS** — 0 unresolved substantive discrepancies vs v5.0 (797/797 items,
327/327 acronym rows with expansions, 28/28 objectives; metadata URL/hash/version accurate).
One non-substantive structural note (D1). Limits: term presence, placement and mapping only;
definitions, teaching accuracy and question validity were not assessed; AI verification, not SME.
