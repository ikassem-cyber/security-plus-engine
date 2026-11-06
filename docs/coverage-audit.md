# Official objective coverage audit — SY0-701 v5.0 (2026-11-05)

Agent-performed audit. It is reproducible and checked by tests, but it is **not** independent human or SME verification. "Mapped" is an identity link only; see the status dimensions below.

## Source

- Re-fetched the official PDF on 2026-11-05 from the URL recorded in `sy0_701_coverage.json`. SHA-256 `64e5a75d…690eba` matches the recorded value, and the page footer reads "Exam Objectives Version 5.0".
- The PDF is not committed (copyrighted, and not ours to redistribute). The transcription is committed: `docs/sources/sy0-701-v5-objectives.tsv`.
- No PDF tools are installed, and none were installed. Extraction uses two standard-library tools:
  - `tools/pdf_text.py`: reads ToUnicode maps and Flate/ASCII85 streams.
  - `tools/official_objectives.py`: rebuilds the outline from layout. Bullet indentation gives the level, there are three columns, and wrapped lines are joined.
- `official_objectives.py` refuses any PDF whose SHA-256 differs from the recorded value.

### How the transcription was checked

- **Word-level completeness.** A bag-of-words check: every word in the body of PDF pages 4–16 appears exactly once in the extracted items, objective titles, objective numbers or domain headings. The only unaccounted tokens are the 94 "o" bullet glyphs.
  - This shows nothing was dropped or duplicated. It **cannot** show that an item sits under the right parent or objective, or in the right order.
  - It runs as `TestAgainstPdf` when `SY0701_PDF` points to the PDF; it is skipped otherwise.
- **Titles.** All 28 objective titles match the blueprint, apart from trailing periods. `TestAgainstPdf` asserts this.
- **Independent rebuild (review).** A separate read-only reviewer agent rebuilt the outline from raw glyph positions with its own grouping logic and compared it with the TSV.
  - All 797 rows agreed on objective, order, level and text.
  - The reviewer also read the full outline against its own knowledge of the v5.0 objectives and found no missing, extra, merged, split, misleveled or misattributed items.
  - This is still agent review, not human verification.
- **Hand-checked structure.** Zero Trust control and data plane children, the single level-4 item (3.1 Air-gapped), and Steganography/Tokenization/Data masking. Those three are drawn with an "o" glyph at level-2 indentation; level is taken from indentation, not glyph.
- **Fixed during the audit.** The two-line "5.0 Security Program Management / and Oversight" heading was first glued onto 4.9's last item. Domain-heading lines are now excluded.

### Remaining transcription risk

Hierarchy is inferred from indentation. A human comparison of the TSV against the PDF has not been done.

## Results (original audit, before batch 3; current figures are in the batch 3 section below)

| Measure | Result |
|---|---|
| Official items | **797**: 176 level 1, 533 level 2, 87 level 3, 1 level 4, across all 28 objectives |
| Linked directly to a concept | **675** (614 by crosswalk match, 61 by listed manual decision) |
| Grouping headings | **81**: organizing labels such as "Categories" or "Tools", mapped through their children |
| Substantive headings with no concept of their own | **41** (`missing_concept`). These are testable topics, such as "Risk register", "Digital forensics", "Public key infrastructure (PKI)" and "Multifactor authentication", that the concept map never gave their own concept. They are **gaps**, reported as not mapped. |
| Mapped (direct or grouping) | **756 / 797** at the original audit; **797 / 797** after batch 3 (see below) |
| Blueprint concepts with no official item | 5 (all deliberate): 1.4-C37/C38/C39 (supplemental certificate topics), 4.1-C01 (reserved historical HTTPS ID) and 4.5-C01 (supplemental HTTPS) |
| Acronym rows | 327: **81** appear in objective text as the acronym, **13** only as the expansion, **233** appendix-only vocabulary |

Machine-readable matrix: `src/security_plus_engine/data/sy0_701_official_items.json`.
- Each item has a stable ID (e.g. `1.2-T08`), exact official text, full parent path, PDF page, concept IDs and the basis for the mapping.
- Each manual decision carries its reason; the full list is in `MANUAL` in `tools/build_coverage_matrix.py`. Heading roles (grouping or substantive) are an agent judgment listed in `SUBSTANTIVE_HEADINGS`.
- The builder stops when more than one crosswalk topic matches and the parents cannot separate them. It does **not** check the parent when only one topic matches. Because the old crosswalk paraphrased parent names, most matches were leaf-only. The independent reviewer checked all 675 direct links for identity (concept name and keywords against the official path) and found them correct, but future rebuilds need the same scrutiny.

## Status dimensions (never combined into one score)

| Dimension | Meaning | Where computed |
|---|---|---|
| mapped | The item links to blueprint concepts, directly or (for a grouping heading) through its children. `missing_concept` headings are not mapped. | Matrix |
| taught | Every linked concept has a section in a lesson module that passes validation | `coverage.item_status` |
| assessed | Every linked concept has at least one question. Counts are **per concept**: items that share a concept (e.g. 1.2 "Authenticating people" and "Authenticating systems", both 1.2-C05) share its questions. | `coverage.item_status` |
| reviewed | Set only when an item is both taught and assessed: the lowest review status of the lesson module and questions involved. Questions with no recorded review count as drafts. "L3" in the report means independent AI-agent review, not human verification. | `coverage.item_status` |
| evidence | `supported` (policy v1) for every linked concept, from local history at run time; never stored; not proof of mastery | `--coverage` |

Run `python -m security_plus_engine.main --coverage` for the summary, or `--coverage 1.2` for item detail. It reads local history and never writes it.

## Findings

1. **The earlier crosswalk used paraphrased topic names**, not official wording ("SQL injection" for "Structured Query Language injection (SQLi)", "Cold site" for "Site considerations / Cold"). It had no entry for 124 of the 142 headings (122 are now grouping or missing-concept headings; 2 were linked manually, see finding 4).
   - Resolution: the new matrix keys on exact official text.
   - The old crosswalk is kept for provenance and remains what the Phase 2 validators use.
2. **4.4-C09 is named "Alert response and validation".** The official item is "Alert response and remediation/validation".
   - The concept name omits remediation. ID preserved; the item is linked by a manual decision with a note.
   - The 4.4 lesson must teach remediation explicitly.
3. **1.2-C05 Authentication covers three official items:** the AAA heading, "Authenticating people" and "Authenticating systems".
   - There is no separate concept for people versus systems. The 1.2 lesson teaches both explicitly. Q0062 tests people; Q0063 and Q0095 test systems.
   - The matrix cannot express or enforce that split, because counts are per concept. Splitting C05, or tagging questions with official item IDs, is an open design decision. Splitting would need a history-compatibility rule, so it was not done.
4. **Two items had concepts but were only reachable through their children:** 4.3 "Responsible disclosure program" (→ 4.3-C10) and the 4.4 heading above. Both are now linked directly.
5. **Repeated item names under different parents** are mapped by full path: 5.1 Change management under Policies (C09) and under Procedures (C14), and 2.5 Encryption at top level (C06) and under Hardening techniques (C13).
6. **Eight appendix rows are used in objective text** but are not `mapped` in the acronym inventory:
   - CVE, DMARC, MTTR, RFID and URL are `ambiguous` because their printed expansions are disputed. Their objective placement is clear.
   - PAM is `ambiguous`. Objective 4.6 uses "Privileged access management tools", which supports the Privileged Access Management reading for ACR-188.
   - DoS and IP are `supplemental`; their expansions occur only inside longer official terms.
   - Dispositions were **not changed** in this batch. This is reported for a decision.
7. **25 `mapped` acronyms never appear in objective text** (e.g. AES, RSA, CCTV, VLAN). They are useful study links, not official objective items. The matrix marks them `appendix_only`.
   - Review corrected the classifier. Two rows were missed: "SE Linux" (inventory spelling) against the official "SELinux", and CA "Certificate Authority" against the official plural "Certificate authorities".
8. **No duplicated, cross-objective or misplaced concept mappings** were found by the automated checks. Every linked concept belongs to the item's own objective.
   - A semantic word-overlap scan found only word-form differences ("Fail over"/"Failover testing", "Prioritize"/"Prioritization") and the known CVE expansion discrepancy.
   - These checks do not prove each concept is described correctly.

9. **41 substantive headings had no concept of their own** at the original audit. Batch 3 resolved them: 37 are now concepts (listed in `SUBSTANTIVE_HEADINGS`) and 4 are exceptions. `HEADING_EXCEPTIONS` also records reasons for 3 borderline grouping headings.
   - Found by the independent review: "797/797 mapped" was an overclaim, because these headings counted as mapped only through their children.
   - Resolution plan: each objective's lesson batch adds a concept and lesson section for its substantive headings, or records why the children fully carry the meaning. 1.2 "Physical security" and "Deception and disruption technology" belong to 1.2 Part B.
   - The re-review asked for consistency between similar headings. 1.2 "Physical security" and 4.5 "Email security" were moved from grouping to substantive to match their siblings. Borderline headings kept as grouping: 2.4 "Indicators", 3.3 "Data classifications" and 4.6 "Access controls".
10. **Content note (not identity):** 1.4-C05 "Partition encryption" lists "volume encryption" as a keyword, which blurs it with 1.4-C07. To fix in the 1.4 lesson batch.


## Batch 3 resolution of the 41 headings and the acronym rows (2026-11-05)

Rule: add a concept when an exam question could target the heading term itself in a way no child concept answers ("What is a risk register?"). Otherwise record a reviewed exception stating that the children carry the meaning.

**37 new concepts.** IDs were appended after each objective's last existing ID; all 682 existing concepts are byte-identical.
- Each new concept links to the concepts listed under its heading.
- Provenance: `content_origin: generated`, `source_checked` against the official heading path, `independently_verified: false`.
- Each has a matching crosswalk topic in `sy0_701_coverage.json`.

| Objective | New concepts |
|---|---|
| 1.2 | C37 Physical security, C38 Deception and disruption technology |
| 1.4 | C40 PKI, C41 Encryption, C42 Obfuscation, C43 Certificates |
| 2.2 | C29 Supply chain, C30 Human vectors/social engineering |
| 2.5 | C20 Hardening techniques |
| 3.2 | C30 Port security |
| 3.4 | C25 High availability, C26 Capacity planning, C27 Backups |
| 4.1 | C34 Secure baselines |
| 4.2 | C10 Disposal/decommissioning |
| 4.3 | C33 Threat feed |
| 4.5 | C29 Firewall, C30 IDS/IPS, C31 Web filter, C32 Email security |
| 4.6 | C35 Multifactor authentication, C36 Privileged access management tools |
| 4.8 | C19 Incident response process, C20 Digital forensics |
| 5.1 | C31 Policies, C32 Standards, C33 Procedures |
| 5.2 | C34 Risk assessment, C35 Risk analysis, C36 Risk register, C37 Risk management strategies, C38 Business impact analysis |
| 5.3 | C18 Vendor assessment |
| 5.4 | C20 Compliance monitoring, C21 Privacy |
| 5.5 | C18 Penetration testing |
| 5.6 | C19 Phishing |

**4 documented exceptions,** treated as grouping headings, with the reason stored in the matrix and in `HEADING_EXCEPTIONS`:
- 2.3 Supply chain: children carry the meaning; the attack vector is 2.2-C29.
- 5.3 Vendor selection.
- 5.5 Penetration testing / Reconnaissance: 5.5-C18 covers penetration testing itself.
- 5.6 Anomalous behavior recognition.

**Result:** 797/797 official items mapped (712 linked directly: 651 by crosswalk and 61 manual; 85 grouping headings through their children). The blueprint now has 719 concepts.

**After review:**
- Each heading concept links to every concept under its heading, including through grouping sub-headings. This is enforced by a test.
- New concepts link one way to same-name concepts in other objectives (for example 3.4-C25 to 3.1-C13, both High availability). The original concepts are unchanged.
- Three borderline grouping headings now record their reasons: 5.4 Compliance reporting, 3.3 Data classifications and 4.6 Access controls.
- 1.4-C40 to C43 list PBQ among their question types to meet 1.4's existing rule that every concept supports PBQs; this was not a separate teaching decision.
- **Mapping is not teaching.** Only objectives 1.1 and 1.2 are taught; the new concepts for other objectives have no lessons or questions yet.
- The keywords and relationships of the new concepts are generated study aids.

**Acronym rows used in objective text but not `mapped`.** These are required exam terminology, because each appears in official item text. Their inventory dispositions are deliberately unchanged, because the inventory defines `ambiguous` to include a printed-expansion discrepancy:

| Row | Status and resolution |
|---|---|
| ACR-052 CVE | Required exam term (4.3). The printed expansion "Common Vulnerability Enumeration" differs from the program name "Common Vulnerabilities and Exposures"; both are kept. Concept 4.3-C18. |
| ACR-065 DMARC | Required (4.5). The printed expansion omits "-based"; the objective text uses "Domain-based Message Authentication Reporting and Conformance". Concept 4.5-C20. |
| ACR-162 MTTR | Required (5.2). The appendix says "Recover"; the objective body says "Mean time to repair". Concept 5.2-C32. Teach both and note the discrepancy. |
| ACR-226 RFID | Required (2.4). Printed "Identifier" versus objective "identification". Concept 2.4-C11. |
| ACR-299 URL | Required (4.5). Printed "Universal", in both the appendix and the 4.5 text, versus the standard "Uniform" Resource Locator. Concept 4.5-C10. |
| ACR-188 PAM (Privileged Access Management) | Required (4.6). The objective text resolves the meaning. Concepts 4.6-C32/C33/C34. The new heading concept 4.6-C36 is the natural additional link when 4.6 is taught; the inventory row is unchanged in this batch. |
| ACR-189 PAM (Pluggable Authentication Modules) | Appendix-only: it does not appear in objective text. Disposition stays `ambiguous` (two PAM rows); linked to 4.1-C27. |
| ACR-068 DoS, ACR-123 IP | Supplemental vocabulary. The expansions occur only inside longer official terms (DDoS; IPSec). |

The 25 `mapped` rows that never appear in objective text remain mapped study links. They are reported as appendix-only vocabulary, not objective requirements.

## What this audit does not establish

- Human/SME confirmation of the transcription or of any mapping.
- That each concept's keywords, relationships or lesson prose are correct.
- Exhaustive exam coverage. CompTIA's examples are non-exhaustive, and the exam can test related knowledge.
