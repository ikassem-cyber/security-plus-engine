Snapshot: **`snap-advfl14r4-20261115`**. Independent advisory review: **AI-reviewed, not human-verified**. This review does not count toward the formal mastery-audit budget.

**Seven findings remain open: six medium and one low.** Eleven r3 findings are resolved; six are partially resolved. None of the 12 previously resolved original findings reopened.

All **1,928 manifest entries matched**, including a final recheck. No files were modified, no git writes occurred, and `data/user/` was not accessed. Application and recovery probes used an entirely in-memory filesystem.

Lesson filenames below refer to `src/security_plus_engine/data/curriculum/`. Array indexes are zero-based.

**ADVFL14S-01 — medium — OPEN: Definitions still exclude supported out-of-band responses**

Location: `objective_3_2.json:223,245`, definitions of **3.2-C09 and 3.2-C10**.

Exact text in both definitions:

> “at most it can attempt to reset sessions”

This excludes requesting firewall/router/switch changes, despite the corrected explanations teaching those responses. The implementer disclosed C10 but missed the same restriction in C09.

Passive sensors can request blocking, rerouting or quarantine through other network devices. [NIST SP 800-94, §4.3.4](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf).

Proposed wording:

> “An out-of-band sensor cannot drop packets directly from the observed link, but some products can initiate resets or request blocking or quarantine through other devices.”

Apply that distinction consistently to the definitions and revision aids that still say passive devices “only observe.”

**CATEGORY: (a) exam correctness.** Repeated manifestation of **ADVFL14-05 / ADVFL14R-03**.

**ADVFL14S-02 — medium — OPEN: Regulated-data definition contradicts the course’s corrected exercise**

Location: `objective_3_3.json:46`, **3.3-C01 definition**; contrast with **3.3-EX01 item 1**.

Exact definition:

> “Data whose handling is governed by laws or regulations, such as personal, health or cardholder data, requiring specific protections.”

The exercise expressly supplies **“binding payment-industry requirements”** and accepts Regulated. The explanation, cue and summary include those requirements; the definition excludes them unless independently incorporated into law.

Payment-brand compliance requirements do not themselves establish statutory obligations. [PCI SSC FAQ 1004](https://www.pcisecuritystandards.org/faqs/1004/).

Proposed wording:

> “In this course, regulated data means data whose handling is governed by applicable law, regulation or binding industry requirements. Identify which basis applies.”

The disclosure in `corrections-r4.md` accurately identifies the discrepancy but does not resolve the contradictory learner-facing teaching.

**CATEGORY: (c) material instructional ambiguity.** Repeated manifestation of **ADVFL14-10 / ADVFL14R-06**.

**ADVFL14S-03 — medium — OPEN: Tokenization correction still makes implementation-specific claims universal**

Location: `objective_3_3.json:512,524`, **3.3-C22 definition and misconception**; r4 staged `concept_items_replace`.

Exact new r4 text:

> “some products generate tokens cryptographically, but the token, not an encrypted copy, is what systems handle.”

The token can itself be produced through reversible encryption. Calling it a token does not establish that it is not ciphertext.

The locked definition also describes a token:

> “that maps back to the original only through a secure tokenization system”

That describes reversible tokenization without identifying the restriction. PCI SSC also recognizes irreversible tokens. Its cryptographic-token guidance expressly treats de-tokenization as decryption. [PCI SSC Tokenization Product Security Guidelines, terminology, token classes and Domain 2](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf).

Proposed wording:

> “Tokenization substitutes a surrogate for sensitive data. Reversible implementations permit controlled recovery through a protected mapping or cryptographic operation; irreversible implementations do not permit recovery. Encryption can implement cryptographic tokenization.”

The vault-only requirement is substantially corrected. The new ciphertext distinction is an r4 regression, and the general definition still needs a reversible qualifier.

**CATEGORY: (a) exam correctness.** New wording, recurring root cause: **ADVFL14-08 / ADVFL14R-05**.

**ADVFL14S-04 — medium — OPEN: Overlapping applications can silently discard committed ledger entries**

Location: `tools/apply_lesson_depth.py:317`, initial journal check and record load; line 359, new-record construction.

Exact code:

```python
if journal_path.exists():
    raise RuntimeError(...)
existing = _load_record(record)
```

```python
new_record = dict(existing, applied=existing["applied"] + rows)
```

The journal check does not serialize the complete read/plan/commit operation.

Independent in-memory interleaving:

1. A starts applying 3.1 and reads an empty ledger.
2. Before A creates its journal, B applies 3.2 completely.
3. A resumes using its previously read ledger and commits.

**Observed:** both calls return normally; both lessons change; the final ledger contains only **3.1**; no journal remains. B’s committed application is silently unrecorded.

Individual replacements provide no transaction-wide exclusion. [Python `os.replace`](https://docs.python.org/3/library/os.html#os.replace).

Proposed implementation: acquire a shared transaction lock **before checking the journal or reading the ledger**, and hold it through cleanup. `recover()` must use the same lock. Re-read and validate state after acquiring it.

**CATEGORY: (b) student safety or release-control integrity.** Newly demonstrated concurrency manifestation of **ADVFL14-21 / ADVFL14R-11**.

**ADVFL14S-05 — medium — OPEN: Interrupt after record replacement leaves a false successful-application ledger**

Location: `tools/apply_lesson_depth.py:261`, `_rollback()`; lines 382–383, record replacement and flag assignment.

Exact code:

```python
os.replace(journal["record"]["tmp"], record)
journal["record"]["written"] = True
```

Rollback removes a newly created record only when:

```python
Path(rec["path"]).exists() and rec.get("written")
```

Independent in-memory counterexample: start without an existing record; successfully replace the record, then raise `KeyboardInterrupt` before the following assignment.

**Observed:** `_abort()` restores both lessons, retains the new ledger claiming both changes were applied, and removes the journal. `recover()` subsequently has nothing to recover.

Python signal exceptions can occur between operations; the flag assignment is not inseparable from replacement. [Python signal-handler execution](https://docs.python.org/3/library/signal.html#execution-of-python-signal-handlers).

Proposed implementation: make in-process abort handle the uncertain record-replacement window as conservatively as prepared-journal recovery already does. With transaction exclusion established, restore the original record or remove the transaction-created record based on its original existence, rather than the post-replacement flag.

**CATEGORY: (b) student safety or release-control integrity.** Newly demonstrated interruption manifestation of **ADVFL14-21 / ADVFL14R-11**.

**ADVFL14S-06 — medium — OPEN: Record validation still accepts malformed identity, definition metadata and history chains**

Location: `tools/apply_lesson_depth.py:219`, `_row_problem()`; line 300, `_check_continuity()`.

Exact nested-metadata validation:

```python
if "definition_changes" in row and not isinstance(row["definition_changes"], list):
    return "definition_changes must be a list"
```

Continuity checks only the latest matching objective row against current bytes.

Independent in-memory applications accepted and retained:

- `definition_changes: [null]`;
- a nonempty but nonexistent objective identifier;
- an unrelated `file` value;
- two historical rows whose intervening before/after hashes do not connect, provided the latest after-hash matches the lesson.

The original `[null]` history-row counterexample is now rejected. The remaining cases still permit structurally or semantically invalid audit records to survive a validated application.

Authoritative local contract: the tool promises recorded before/after hashes and a complete definition-change record; `DEFINITION_CHANGE_FIELDS` specifies the required nested fields, while `RecordTests` consumes objective-specific application history.

Proposed implementation: validate objective/file identity, nested definition-change objects and authorization, and every consecutive per-target hash link before mutation. Preserve the existing record unchanged when validation fails.

**CATEGORY: (b) student safety or release-control integrity.** Repeated manifestation of **ADVFL14R-12**, originating in **ADVFL14-21**.

**ADVFL14S-07 — low — OPEN: Key-change metadata can still produce false review notes**

Location: `tools/apply_lesson_depth.py:131`, reason gate; line 189, `_operations_note()`.

Exact code:

```python
not str(key_changes.get(f"{eid}#{i}", "")).strip()
```

```python
f"{len(staged['key_changes'])} exercise answer-key change(s), each with a recorded reason "
```

Two independent in-memory applications passed full module validation:

1. An actual accepted-answer change with its reason set to JSON `null`. `str(None)` satisfies the gate.
2. No answer-key change, with `key_changes={"nonexistent#99": null}`.

The second generated:

> “1 exercise answer-key change(s), each with a recorded reason (nonexistent#99).”

The production r4 operation counts are accurate. However, the generator still trusts unvalidated declarations, and the earlier inaccurate r3 “all questions unchanged” entries remain without a linked correction.

Authoritative local evidence: the accepted-answer gate, generated-note implementation, staged r3 key changes, and the in-memory results above.

Proposed implementation: require nonempty string reasons; reject unknown or extraneous key-change identifiers; calculate changed keys from before/after content. Append a dated correction identifying the inaccurate historical r3 notes.

**CATEGORY: (b) student safety or release-control integrity.** Repeated provenance defect from **ADVFL14R-17**; not a style finding.

The r3 dispositions are:

| Finding | Status | Quoted current evidence and source |
|---|---|---|
| ADVFL14R-01 | **RESOLVED** | 3.1-C01: “a private cloud may be run by the organization itself, on or off premises.” Purchasing comparisons now identify public cloud. [NIST 800-145](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf). |
| ADVFL14R-02 | **RESOLVED** | 3.1-C11: “resource limits are common but not inherent to every RTOS.” Timing-dependent control testing remains taught. [QNX architecture](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html). |
| ADVFL14R-03 | **PARTIALLY RESOLVED** | Comparison correctly says “Only inline can drop packets directly”; C09/C10 definitions still say “at most it can attempt to reset sessions.” S-01. [NIST 800-94](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf). |
| ADVFL14R-04 | **RESOLVED** | TLS/IPsec comparison: “IPsec provides confidentiality when ESP encryption is selected.” C26 retains AH/integrity-only ESP distinctions. [RFC 4301](https://www.rfc-editor.org/rfc/rfc4301). |
| ADVFL14R-05 | **PARTIALLY RESOLVED** | Recovery now allows “a protected vault mapping, or a protected key”; the new misconception says “not an encrypted copy.” S-03. [PCI tokenization guidance](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf). |
| ADVFL14R-06 | **PARTIALLY RESOLVED** | Cue includes “binding industry rules”; definition remains “laws or regulations.” S-02. [PCI FAQ 1004](https://www.pcisecuritystandards.org/faqs/1004/). |
| ADVFL14R-07 | **RESOLVED** | 3.3-C16: “Location is one factor”; 5.4-C14: “targets people located in the EU.” No remaining residency-alone test identified. [EDPB territorial-scope guidance](https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_3_2018_territorial_scope_after_public_consultation_en_1.pdf). |
| ADVFL14R-08 | **RESOLVED** | 5.3-C09 definition: enforceability depends on “terms, the parties’ intent and applicable law, not on its title.” [UK government agreement guidance](https://www.gov.uk/government/publications/knowledge-asset-management-kam-hub/kam-guide-ip-in-agreements). |
| ADVFL14R-09 | **RESOLVED** | C06 cue: “the term also covers commissioned assurance engagements such as SOC 2.” Summary now qualifies regulatory examinations. [AICPA SOC 2 criteria](https://www.aicpa-cima.com/resources/download/get-description-criteria-for-your-organizations-soc-2-r-report). |
| ADVFL14R-10 | **RESOLVED** | 5.6-C16: results “help leadership evaluate the program’s value alongside its costs, comparable measurements and other evidence.” Worked example now measures whether the effort works. [NIST Phish Scale](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2276.pdf). |
| ADVFL14R-11 | **PARTIALLY RESOLVED** | Recovery distinguishes `"committed"` and `"prepared"`; original cleanup-interruption probe passes. Other transaction windows remain: S-04/S-05. [Python replacement contract](https://docs.python.org/3/library/os.html#os.replace). |
| ADVFL14R-12 | **PARTIALLY RESOLVED** | Null rows and bad digest formats are rejected; nested metadata and historical continuity remain under-validated. S-06. Source: `_row_problem()` and `_check_continuity()`. |
| ADVFL14R-13 | **RESOLVED** | 5.2-C18 explicitly permits “leading indicators” and “lagging indicators,” interpreted against thresholds. [HHS quantitative-risk guidance, slide 11](https://www.hhs.gov/sites/default/files/quantitative-risk-management-for-healthcare-cybersecurity.pdf). |
| ADVFL14R-14 | **RESOLVED** | 5.1-C29: a processor deciding purposes and means “can be treated as a controller for that processing.” [GDPR Article 28(10)](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14R-15 | **RESOLVED** | 3.3-C07 restores “private for personal data,” confidential business information, and “choose the most specific” supported label. [Classification-taxonomy guidance](https://learn.microsoft.com/en-us/compliance/assurance/assurance-data-classification-and-labels). |
| ADVFL14R-16 | **RESOLVED** | 5.1-C16: playbooks “should be exercised or tested periodically” and updated after exercises and incidents. [NIST 800-61r3, p.9](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-61r3.pdf). |
| ADVFL14R-17 | **PARTIALLY RESOLVED** | Valid r4 operations receive accurate counts, but “each with a recorded reason” can still be false. S-07. Source: staged inputs and `_operations_note()`. |

The previously resolved originals remain resolved:

| Finding | Status | Current evidence and source |
|---|---|---|
| ADVFL14-02 | **RESOLVED — retained** | C06 qualifies failure concentration with “unless the central service is made redundant” and acknowledges shared dependencies. [NIST ICS guidance](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r2.pdf). |
| ADVFL14-03 | **RESOLVED — retained** | C11 says deadlines also depend on “the application, its workload and the hardware.” [QNX](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html). |
| ADVFL14-04 | **RESOLVED — retained** | EX03 item 4 excludes wired and wireless connections; item 6 accepts physical isolation without assuming an air gap. [RFC 4949](https://www.rfc-editor.org/rfc/rfc4949.txt). |
| ADVFL14-07 | **RESOLVED — retained** | C15 states data is “normally decrypted for processing inside that boundary.” [Intel confidential-computing brief](https://www.intel.com/content/dam/www/public/us/en/documents/solution-briefs/intro-to-confidential-computing-solution-brief.pdf). |
| ADVFL14-09 | **RESOLVED — retained** | C24 retains connected systems, shared security services and segmentation controls in potential scope. [PCI scoping guidance](https://listings.pcisecuritystandards.org/documents/Guidance-PCI-DSS-Scoping-and-Segmentation_v1_1.pdf). |
| ADVFL14-11 | **RESOLVED — retained** | C16: “Location alone does not stop ransomware”; protected access and offline/immutable copies remain taught. [CISA ransomware guidance](https://www.cisa.gov/sites/default/files/publications/CISA_MS-ISAC_Ransomware%20Guide_S508C.pdf). |
| ADVFL14-12 | **RESOLVED — retained** | C21 limits HIPAA applicability to covered entities and business associates. [HHS applicability guidance](https://www.hhs.gov/hipaa/for-professionals/covered-entities/index.html). |
| ADVFL14-14 | **RESOLVED — retained** | C31 permits a small nonzero RPO using asynchronous replication within the required lag. [IBM replication guidance](https://www.ibm.com/docs/en/spectrum-accelerate/11.5.3?topic=abilities-determining-replication-mirror-states). |
| ADVFL14-16 | **RESOLVED — retained** | C19 requires no remaining legal ground; the worked example supplies erasure grounds and an assumed applicable Member State retention duty. [GDPR Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14-17 | **RESOLVED — retained** | C01 distinguishes Type 1 design/description from Type 2 operating effectiveness. [AICPA SOC 2 guide, §1.05](https://assets.ctfassets.net/rb9cdnjh59cm/2paxzm46AxmwDDSZGkdtFS/c01813c67d26de154898653c121a92ea/AAGSOP22E.pdf). |
| ADVFL14-19 | **RESOLVED — retained** | Unsupported majority claims remain replaced by “important cloud risks” and awareness that “reduces the risk.” [AWS responsibilities](https://aws.amazon.com/compliance/shared-responsibility-model/), [NIST learning-program guidance](https://csrc.nist.gov/pubs/sp/800/50/r1/final). |
| ADVFL14-22 | **RESOLVED — retained** | Duplicate objectives/targets remain rejected before mutation; independent in-memory duplicate probe passed. Source: `apply()` and probe results. |

Review covered definitions, explanations, examples, misconceptions, exam cues, comparisons, summaries, worked examples, exercise prompts, rationales and accepted keys across all ten modules.

The **nine r4 applications reproduce installed bytes exactly using the current tool**. The **21 earlier applications** also reproduce after preserving their retained historical review entries; this verifies their content operations without treating the old note generator as corrected retrospectively. Recorded before/after and staged hashes match.

All **186 exercise items** have one stored accepted answer set, and semantic review found each set defensible. All **126 historical exercise keys** remain unchanged. No r4 exercise-key change occurred. The restored KRI distinction, processor-role transition, classification convention and playbook testing address the identified teaching losses; no additional material historical teaching loss was identified.

The **290 Domain 3/5 hierarchy rows** match the TSV and retain their taught concept mappings. Topic alignment remains intact against official v5.0 PDF pages 8–9 and 14–16. Both coverage files are unchanged from r3. This establishes topic coverage, not factual acceptance. [Official SY0-701 objectives](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf).

The definition-change audit found:

| Check | Result |
|---|---|
| 3.1-C01 accuracy and authorized scope | **ACCEPT** |
| 5.3-C09 accuracy and authorized scope | **ACCEPT** |
| Complete standalone records, also embedded in application rows | **PASS**; records agree |
| Other definitions equal pre-FL-14 reference | **PASS: 259 unchanged** |
| Locked 3.2-C10 | **Material restriction remains**, also present in C09: S-01 |
| Locked 3.3-C01 | **Material contradiction remains**: S-02 |
| Locked 3.3-C22 | Vault example is acceptable; general recovery wording needs a reversible qualifier: S-03 |
| Locked 5.5-C06 | **ACCEPT in this objective’s External context**, with the explicit commissioned-examination qualification elsewhere |

No unauthorized definition modification was found.

Independent tool checks produced these results:

| Probe | Result |
|---|---|
| Failure before replacing second lesson | Entire batch restored |
| Failure before replacing record | Entire batch restored |
| Interrupted committed-batch cleanup | Recovery keeps committed lessons and record |
| Prepared-journal recovery | Restores original lessons and record state |
| Missing required backup | Refuses recovery without further mutation |
| Duplicate objective | Refused before writes |
| Null historical row | Refused before writes |
| Overlapping calls | **Lost ledger entry: S-04** |
| Interrupt immediately after record replacement | **False ledger survives rollback: S-05** |
| Malformed nested metadata/identity/history chain | **Accepted: S-06** |
| Null or phantom key-change declaration | **Accepted; inaccurate note: S-07** |

All ten modules remain `agent_draft`, with `independently_verified=false` and explicit AI-written/not-human-verified caveats. No human SME requirement is imposed here.

`web_app.py`, `reveal_gate.py` and `tests/test_reveal_gate.py` are byte-identical to r3. Independent verification passed **43 read-only content/record/interface tests**, **nine scanner checks without writing fixtures**, and guarded prompt-only rendering of **all 28 modules**, with answer-field access and input capabilities forbidden.

The supplied gate logs report 1,833 core tests, 110 web tests and 35 browser tests passing, with documented skips/expected failures. Those full suites were not independently rerun.

Per-objective verdicts concern lesson content; shared tooling defects separately block overall acceptance.

| Objective | Verdict | Basis |
|---|---|---|
| 3.1 | **ACCEPT** | Cloud and RTOS corrections accepted; earlier corrections retained |
| 3.2 | **REVISE** | S-01 |
| 3.3 | **REVISE** | S-02, S-03 |
| 3.4 | **ACCEPT** | Accepted r3 content retained |
| 5.1 | **ACCEPT** | Processor transition and playbook testing restored |
| 5.2 | **ACCEPT** | Leading/lagging KRIs restored |
| 5.3 | **ACCEPT** | MOA definition and exercise accepted |
| 5.4 | **ACCEPT** | Territorial scope and erasure qualifications retained |
| 5.5 | **ACCEPT** | Examination and SOC 2 distinctions accepted |
| 5.6 | **ACCEPT** | Measurement claims appropriately qualified |

| Review area | Verdict | Basis |
|---|---|---|
| 1. ADVFL14R-01..17 | **REVISE** | 11 resolved; six partially resolved |
| 2. Previously resolved findings | **ACCEPT** | All 12 retained; none reopened |
| 3. Regressions, exercises, history and coverage | **REVISE** | New tokenization wording; exercises, preservation and coverage otherwise accepted |
| 4. Definitions | **REVISE** | Two authorized changes and preservation pass; material locked-definition problems remain |
| 5. Tool safety | **REVISE** | S-04 through S-07 |
| 6. Labelling and interface | **ACCEPT** | Draft labels, caveats, prompt-only rendering and scanner preservation pass |
| 7. Convergence | **REVISE** | Counts decrease and closures hold, but recurring root causes remain |

The convergence evidence is:

| Review | Critical/high/medium | Low | Total open |
|---|---:|---:|---:|
| Original FL-14 | 20 | 2 | 22 |
| r3 | 12 | 5 | 17 |
| r4 independent re-review | **6** | **1** | **7** |

**Material findings are decreasing: 20 → 12 → 6.** Total findings decrease **22 → 17 → 7**, and previously resolved findings stay resolved.

Every remaining finding maps to an earlier root cause:

| Current finding | Relationship to earlier findings |
|---|---|
| S-01 | Repeated deployment-response overgeneralization: ADVFL14-05 / R-03 |
| S-02 | Repeated statutory/industry scope inconsistency: ADVFL14-10 / R-06 |
| S-03 | New r4 sentence and residual definition scope, repeating tokenization-variant generalization: ADVFL14-08 / R-05 |
| S-04 | Newly identified concurrency manifestation of transaction integrity: ADVFL14-21 / R-11 |
| S-05 | Newly identified interrupt window in the same transaction-integrity root: ADVFL14-21 / R-11 |
| S-06 | Incomplete record validation: ADVFL14-21 / R-12 |
| S-07 | Review provenance still derived from unvalidated declarations: R-17 |

The recurring causes are **corrections that leave conflicting definitions or revision aids**, **generalizing one implementation into the whole concept**, and **transaction/provenance checks that validate selected cases without enforcing the full invariant**. The changes show measurable progress, but those causes have not yet been eliminated.

**Summary count: critical 0 · high 0 · medium 6 · low 1 · total OPEN 7.** The low finding is category **(b)**, not presentation precision.

**Overall verdict: FAIL**