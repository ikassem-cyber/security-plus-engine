# FL-14 corrections r3: dispositions for Codex advisory-fl14-20261115 (2026-11-15)

**Status of every item below: FIXED BY THE IMPLEMENTER, NOT CLOSED.** Independent re-review `advisory-fl14r3-20261115` (FAIL): 12 RESOLVED, 10 PARTIALLY RESOLVED (01, 05, 06, 08, 10, 13, 15, 18, 20, 21) plus 17 open follow-up findings ADVFL14R-01..17. A finding closes only when an independent
re-review confirms it. All ten modules stay `agent_draft` (AI-written, not independently reviewed, not human-verified).

Inputs: `docs/completion/codex/advisory-fl14-20261115-result.md` (findings, quoted text, cited sources).
Applied with `tools/apply_lesson_depth.py` (r3 staged files `staged/objective_X_Y-r3.json`; before/after hashes in
`applied.json`). Regression checks: `tests/test_fl14_lessons.py` `AdvFl14CorrectionTests` (one test per finding; every
one was confirmed to FAIL on the pre-correction content of commit 989429f and pass after) and `ToolTests`.

| Finding | Sev. | Disposition | Change (module / field) | Source the correction follows | Regression check |
|---|---|---|---|---|---|
| ADVFL14-01 | med | fixed | 3.1-C01 cloud defined as an on-demand model (public, private, hybrid, community); 3.1-C05 on-premises describes location, can host a private cloud | NIST SP 800-145 | `test_01` |
| ADVFL14-02 | med | fixed | 3.1-C06 explanation and misconception: centralization is a common failure point unless redundant; decentralization reduces some, not all, shared failures | NIST SP 800-82 Rev. 2 §5.15 (cited by the review) | `test_02` |
| ADVFL14-03 | med | fixed | 3.1-C11 explanation, misconception, exam cue: RTOS provides predictable, deterministic scheduling; deadlines also depend on application, workload and hardware (also "timing guarantee" wording later in C11) | IEEE real-time systems (cited) | `test_03` |
| ADVFL14-04 | med | fixed, **documented key change** | 3.1-C18 explanation and exam cue: no wired **or wireless** connection, enabled wireless defeats an air gap; 3.1-EX03 item 4 prompt/explanation; item 6 accepted answer changed from {physical isolation, air-gapped} to {physical isolation} (reason in `key_changes`; lesson exercise only, not a graded bank item, no learner evidence attaches) | RFC 4949 "air gap" | `test_04` |
| ADVFL14-05 | med | fixed | 3.2-C06, C09, C10, C13 explanations and misconceptions, the tap/passive comparison point, the added worked example: inline devices drop packets directly; out-of-band sensors cannot drop packets in the path but some can respond indirectly (resets, firewall or quarantine instructions) | NIST SP 800-94 §4.3.3 | `test_05` |
| ADVFL14-06 | med | fixed | 3.2-C26: tunnel mode = encapsulation, encrypted only when ESP with encryption is used; AH and integrity-only ESP give no confidentiality | RFC 4301, RFC 4303 §2 | `test_06` |
| ADVFL14-07 | med | fixed | 3.3-C15: enclaves isolate code and data in a protected boundary; data is normally decrypted for processing inside it | Intel confidential computing brief (cited) | `test_07` |
| ADVFL14-08 | med | fixed | 3.3-C22 explanation, summary item, added worked example: vault-based and cryptographic tokenization; scope reduction depends on implementation and connectivity | PCI SSC Tokenization Product Security Guidelines | `test_08` |
| ADVFL14-09 | med | fixed | 3.3-C24: tested segmentation can reduce assessment scope; connected systems, shared security services and segmentation controls may remain in scope | PCI SSC Scoping and Segmentation Guidance | `test_09` |
| ADVFL14-10 | med | fixed (pre-existing item) | 3.3-EX01 item 1 prompt and explanation: "binding payment-industry requirements", not law; accepted answer (regulated) unchanged | PCI SSC FAQ 1004 (cited) | `test_10` |
| ADVFL14-11 | med | fixed | 3.4-C16 and the added 3.4 worked example: offsite protects against site loss; ransomware resilience needs protected access and offline or immutable copies | CISA #StopRansomware Guide | `test_11` |
| ADVFL14-12 | med | fixed | 5.1-C21: applicability of national law depends on its scope (sector, activities, thresholds, covered entities; HIPAA example) | HHS covered entities guidance | `test_12` |
| ADVFL14-13 | med | fixed | 3.3-C16, 3.3-C17: location is one factor; establishment, activities and whose data also matter; 5.1-C22: GDPR Article 3(2) triggers; 5.4 added worked example rewritten (shop targets France; one European customer alone is not targeting) | GDPR Art. 3, recital 23, EDPB 3/2018 | `test_13` |
| ADVFL14-14 | med | fixed | 5.2-C31: zero data loss commonly needs synchronous replication; small nonzero RPO can use frequent asynchronous replication; related wording in 3.4-C21 ("no data is lost", "always available") qualified | IBM FlashSystem guidance (cited) | `test_14` |
| ADVFL14-15 | med | fixed (incl. pre-existing item) | 5.3-C09, C10, MOU/MOA comparison point, summary item: titles do not decide enforceability; 5.3-EX01 item 3 rewritten as a memorandum of specific cooperative duties after a broad intent statement (accepted answer MOA unchanged) | UK government and US State Department agreement guidance (cited) | `test_15` |
| ADVFL14-16 | med | fixed | 5.4-C19: withdrawn consent is a ground only when no other legal ground remains; retention exception tied to EU or Member State legal obligation, only the covered data, only for the required period; 5.4 worked example states the grounds and the assumed retention obligation | GDPR Art. 17(1)(b), 17(3)(b) | `test_16` |
| ADVFL14-17 | med | fixed | 5.5-C01: SOC 2 Type 1 (description and design at a point in time) vs Type 2 (operating effectiveness over a period); 5.5 worked example now names Type 2 | AICPA comparison (cited) | `test_17` |
| ADVFL14-18 | med | fixed | 5.5-C06: in a regulatory examination the regulator chooses examiner and scope; "examination" also names commissioned assurance engagements | AICPA examination engagements (cited) | `test_18` |
| ADVFL14-19 | low | fixed | 3.1-C01 "Most cloud breaches…" and 5.6-C12 "defeats most of these tricks" replaced with bounded statements | NIST SP 800-145, NIST SP 800-50 Rev. 1 | `test_19` |
| ADVFL14-20 | low | fixed | 5.6-C16: trends help evaluate when read with lure difficulty, audience and reporting conditions; falling click rates alone prove nothing | NIST Phish Scale (TN 2276) | `test_20` |
| ADVFL14-21 | med | fixed | `tools/apply_lesson_depth.py`: record validated before any write; staged bytes read once and hashed; outputs, backups and a journal written before replacement; lessons then record replaced; any failure restores every file byte for byte; an interrupted run's journal blocks new runs until `recover()` | Python `os.replace` contract (cited) | `ToolTests` failure injection (later replacement, record commit, malformed record, simulated crash + recovery, frozen staged bytes) |
| ADVFL14-22 | med | fixed | same tool: a batch naming an objective or resolved target twice is refused before any build or write | — | `test_duplicate_objective_in_one_batch_is_refused_before_any_write` |

**Additional related wording fixed in the same pass (self-audit, not reported by the review):** 3.1-C11 "timing
guarantee"; 3.4-C18 "cannot be read" → "without the key"; 3.4-C21 synchronous replication and "always available";
5.6-C10 "will never ask" → "should never need to ask"; 3.3-C22 "never hold" → "do not hold".

**Answer keys.** One lesson-exercise key changed (3.1-EX03 item 6, documented above). No graded question-bank answer key
changed. Related wording found in graded bank items (keys remain defensible; not changed in FL-14 because graded items
change only through the evidence-invalidating revision process): RTOS "guarantees deterministic timing" in Q0909, Q1895,
Q2725 (finding 03 theme); "tap/passive device cannot block" in Q0745, Q1988, Q2913, Q3878, Q5828, Q6314 (finding 05
theme; Q6120/Q6121 already teach the reset/quarantine nuance). Proposed for FL-11 review.

**Historical preservation.** The review could not check preservation of pre-FL-14 detail without git history. Exact
copies of the ten modules as they stood before FL-14 (commit `22ac353`, extracted with `git show`) are now in
`docs/completion/fl14/pre-fl14-reference/` for the re-review; they are reference files only and are not loaded by the
engine.
