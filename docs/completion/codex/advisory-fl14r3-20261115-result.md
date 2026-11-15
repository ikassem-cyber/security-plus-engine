Snapshot: **`snap-advfl14r3-20261115`**. Independent advisory AI re-review; **AI-reviewed, not human-verified**. This is not a formal mastery audit cycle.

All **1,906 manifest entries matched**, including a final recheck. No files were modified, no git writes occurred, and `data/user/` was not read. Application and recovery probes used an entirely in-memory filesystem.

The corrections substantially improve the lessons, but **10 original findings remain partially resolved**. Additional regressions and preservation gaps are detailed below.

Lesson filenames refer to `src/security_plus_engine/data/curriculum/`. Array indexes are zero-based unless an exercise item number is stated.

**ADVFL14R-01 — medium — OPEN: Cloud definition and revision aids still exclude organization-owned private clouds**

Location: `objective_3_1.json:44`, C01 definition, misconceptions and exam cue; “On-premises vs cloud” comparison and summary.

Current text includes “over the internet from a provider,” “servers you rent rather than own,” and “Cloud: on-demand rented resources with shared-responsibility security.”

These contradict the corrected explanation. Private clouds may be organization-owned and operate on premises. [NIST SP 800-145, deployment models](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf).

Proposed wording: “Cloud provides on-demand network access to pooled, configurable resources. Public cloud commonly uses provider-supplied resources; private cloud may be organization-owned and operate on or off premises.” Qualify purchasing and shared-responsibility comparisons as public-cloud examples.

**ADVFL14R-02 — medium — OPEN: RTOS explanation makes resource limitations inherent to real-time operation**

Location: `objective_3_1.json:276`, C11 explanation.

Exact text: “To keep timing predictable, an RTOS is small and runs on limited hardware, which leaves little room for extra security software such as antivirus or heavy encryption.”

Predictable timing does not require limited hardware. QNX explicitly supports systems ranging from constrained embedded devices to high-end distributed computing environments. [QNX system architecture](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html).

Proposed wording: “Many embedded RTOS deployments have limited resources. Security controls must be selected and tested against the system’s resource budget and timing requirements; resource limitations are not inherent to every RTOS.”

The original deadline-guarantee error is corrected in the explanation; this is a separate overgeneralization.

**ADVFL14R-03 — medium — OPEN: Comparisons still rule out out-of-band prevention**

Location: `objective_3_2.json:744,756`, comparisons; C13 explanation at line 313.

Exact text: “Only inline can enforce; only tap avoids affecting flow”; “An IPS can affect flow; an IDS cannot disrupt it”; and “dropping malicious packets or blocking a source, which requires it to be inline.”

The last phrase incorrectly extends the inline requirement from direct packet dropping to source blocking through other devices. Passive sensors can initiate resets and reconfigure firewalls or switches. [NIST SP 800-94, §4.3.4](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf).

Proposed wording: “Inline devices can drop observed packets directly. Out-of-band sensors cannot remove packets from the observed link, but some initiate resets or request blocking or quarantine through other devices.”

**ADVFL14R-04 — medium — OPEN: TLS/IPsec comparison still implies unconditional IPsec encryption**

Location: `objective_3_2.json:781`, “TLS vs IPsec” comparison, point 2.

Exact text: “Both encrypt data in transit, at different layers.”

This loses the distinction now correctly taught in C26: AH and integrity-only ESP provide no confidentiality. [RFC 4301, §3.1](https://www.rfc-editor.org/rfc/rfc4301).

Proposed wording: “TLS protects application sessions. IPsec protects IP traffic and provides confidentiality when ESP encryption is selected.”

**ADVFL14R-05 — medium — OPEN: Tokenization misconceptions and comparison still require a vault**

Location: `objective_3_3.json:523–527`, C22 misconceptions and exam cue; comparison point at line 646.

Exact text includes “Only the secure vault can map it back,” “it is not an algorithmic cipher,” “mapped back only in a vault,” and “real value in a vault.”

The explanation now recognizes cryptographic tokenization, but these revision aids contradict it. PCI SSC describes cryptographic tokens whose PAN is recovered through decryption without storing the PAN in a vault. [PCI SSC Tokenization Product Security Guidelines, pp.7–8, 40–42](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf).

Proposed wording: “Tokenization substitutes a token for sensitive data. Reversible implementations may use protected vault mappings or cryptographic transformations; authorized recovery depends on the implementation.”

**ADVFL14R-06 — medium — OPEN: Regulated-data cues still make payment-industry requirements statutory**

Location: `objective_3_3.json:55,59`, C01 misconception and exam cue; summary at line 957.

Exact text: “Its handling is specifically required by law”; “Regulated: handling required by law (PII, health, cardholder)”; and “regulated (handling required by law).”

The corrected exercise now expressly uses binding payment-industry requirements, while these passages still classify that obligation as law. PCI compliance programs are administered by participating payment brands; the standard itself does not establish a statutory duty. [PCI SSC FAQ 1004](https://www.pcisecuritystandards.org/faqs/1004/).

Proposed wording: “In this course, regulated data includes data governed by applicable law, regulation or binding industry requirements. Identify which basis applies.”

**ADVFL14R-07 — medium — OPEN: Location and EU residency remain overstated legal-scope tests**

Location: `objective_3_3.json:389,405`, C16 misconception and C17 example; `objective_5_4.json:336`, C14 example.

Exact text: “Location determines the governing laws”; “Where a gadget physically sits picks the governing rules”; and “A firm overseas is still bound when it serves EU residents.”

The corrected explanations and erasure scenario properly discuss targeting. These remaining passages still suggest decisive tests based on location or residency. Article 3 distinguishes establishment and relevant activities concerning people in the Union; residency alone is insufficient. [GDPR Article 3](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/), [EDPB territorial-scope guidelines](https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_3_2018_territorial_scope_after_public_consultation_en_1.pdf).

Proposed wording: “Location can affect applicable law alongside establishment and activities.” For C14: “A non-EU shop targeting people located in the EU may fall within Article 3(2) for the related processing.”

**ADVFL14R-08 — medium — OPEN: MOA definition still assigns legal force by title**

Location: `objective_5_3.json:226`, C09 definition.

Exact text: “Memorandum of agreement: a formal agreement documenting agreed roles, responsibilities and commitments, more binding than an MOU.”

The explanation and revised exercise correctly qualify enforceability, but the definition does not. Government agreement guidance emphasizes the document’s language and intended obligations. [UK government agreement guidance](https://www.gov.uk/government/publications/knowledge-asset-management-kam-hub/kam-guide-ip-in-agreements).

Proposed wording: “An MOA commonly documents specific cooperative roles and commitments. Its legal enforceability depends on its terms, intent and applicable law; the title alone does not determine it.”

**ADVFL14R-09 — medium — OPEN: Examination summary still excludes commissioned examinations**

Location: `objective_5_5.json:170,803`, C06 exam cue and summary.

Exact text: “Examinations: in-depth external authority inspections” and “regulatory assessments and examinations are authority-driven.”

C06 now acknowledges commissioned assurance examinations, but the summary restores the generalization. SOC 2 is itself an examination engagement. [AICPA SOC 2 description criteria](https://www.aicpa-cima.com/resources/download/get-description-criteria-for-your-organizations-soc-2-r-report).

Proposed wording: “Regulatory examinations are authority-driven. Examination also describes commissioned assurance engagements, including SOC 2.”

**ADVFL14R-10 — low — OPEN: Awareness metrics still presuppose a worthwhile investment**

Location: `objective_5_6.json:382`, C16 final sentence.

Exact text: “The results also show leadership that the investment in awareness is worthwhile.”

The preceding correction appropriately contextualizes rates, but this conclusion still presupposes a favorable result and demonstrated value. Measurement can reveal ineffective training or inconclusive results. [NIST Phish Scale research](https://csrc.nist.gov/pubs/journal/2020/09/categorizing-human-phishing-detection-difficulty-a/final).

Proposed wording: “The results help leadership evaluate the program’s value alongside costs, comparable measurements and other evidence.”

**ADVFL14R-11 — medium — OPEN: Cleanup interruption makes recovery silently preserve an unrecorded partial batch**

Location: `tools/apply_lesson_depth.py:163`, `_rollback()`; line 176, `_cleanup()`; line 186, `recover()`; line 270, successful-commit cleanup.

Exact code includes:

```python
if backup.exists():
    Path(entry["target"]).write_bytes(backup.read_bytes())
```

and cleanup deletes each backup before deleting the journal:

```python
Path(entry[key]).unlink(missing_ok=True)
```

Independent in-memory counterexample:

1. Apply valid revisions to 3.1 and 3.2 and commit the record.
2. Interrupt cleanup immediately after deleting 3.1’s backup.
3. Call `recover()`.

Observed result: `recover()` returns `True`; 3.1 remains revised, 3.2 returns to its original bytes, the old record is restored, and the journal disappears. With no previous record, recovery instead removes the record while leaving revised 3.1 installed.

Thus recovery converts a fully committed batch into an unrecorded partial batch. Individual atomic replacements do not make the transaction atomic. [Python `os.replace`](https://docs.python.org/3/library/os.html#os.replace).

Proposed implementation: persist a transaction state distinguishing committed transactions from transactions requiring rollback. Recover committed transactions by finishing cleanup. Before rollback, validate every required backup; never silently skip one. Keep recovery material until the selected outcome is complete and verified.

**ADVFL14R-12 — medium — OPEN: Record validation accepts malformed history rows**

Location: `tools/apply_lesson_depth.py:149`, `_load_record()`.

Exact validation:

```python
if not isinstance(data, dict) or not isinstance(data.get("applied"), list):
```

Independent in-memory probe: an existing record containing `{"applied":[null]}` is accepted. `apply()` changes the lesson and commits a ledger whose first row remains `null`.

This violates the record structure consumed by `RecordTests`, which indexes each row using `r["objective_id"]`. It also permits missing hashes and malformed historical entries to survive a supposedly validated application.

Source: the repository’s record consumer, `tests/test_fl14_lessons.py`, `RecordTests.test_every_fl14_module_matches_its_latest_recorded_write`.

Proposed implementation: validate individual rows, required field types, hash formats and applicable per-target continuity before mutation. Reject malformed rows without changing lessons or the existing record.

**ADVFL14R-13 — medium — OPEN: KRI rewrite removes valid lagging indicators**

Location: `objective_5_2.json:427`, C18 explanation.

Exact current text: “Good KRIs are measurable, available regularly and actually predict the risk, rather than only describing what has already happened.”

The pre-FL-14 explanation explicitly taught “leading or lagging metrics.” Lagging indicators are valid KRIs; the rewrite replaces that teaching with an exclusion. HHS expressly identifies leading and lagging KRI types. [HHS quantitative risk-management guidance, slide 11](https://www.hhs.gov/sites/default/files/quantitative-risk-management-for-healthcare-cybersecurity.pdf).

Proposed wording: “KRIs may be leading, current or lagging indicators. Choose relevant, timely measures and interpret them against defined thresholds; leading indicators can support earlier intervention.”

**ADVFL14R-14 — low — OPEN: Processor-to-controller transition teaching was removed**

Location: `objective_5_1.json:660`, C29 explanation; same location in `pre-fl14-reference/objective_5_1.json`.

The historical text taught: “If a processor begins deciding its own purposes for the data, it can take on controller responsibilities for that use.”

The replacement explains instruction-bound processing and direct processor duties, but omits this transition. The generic statement elsewhere that an organization can hold different roles does not teach this consequence. [GDPR Article 28(10)](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/).

Proposed addition: “A processor that determines purposes and means contrary to its processor role may become a controller for that processing.”

**ADVFL14R-15 — low — OPEN: Course-specific classification guidance was weakened without explanation**

Location: `objective_3_3.json:182,204`, C07/C08 explanations; historical C07/C08/C11 explanations.

Historical teaching explicitly distinguished the course’s personal-data/private and business-data/confidential conventions and advised choosing the most specific offered label.

Current text instead includes “Personal details” under sensitive and “employee records” under confidential. Those overlapping usages can be legitimate, but the prior course convention and selection guidance have disappeared.

Classification taxonomies vary and need explicit definitions. [Microsoft classification-taxonomy guidance](https://learn.microsoft.com/en-us/compliance/assurance/assurance-data-classification-and-labels).

Proposed addition: “These labels can overlap across organizational schemes. Where a course question distinguishes them, use its stated scheme and the most specific supported label; private denotes personal information in this course’s classification exercises.”

**ADVFL14R-16 — low — OPEN: Playbook testing was lost during deepening**

Location: `objective_5_1.json:371`, C16 explanation; corresponding historical explanation.

Historical text said playbooks “are maintained and tested so they stay accurate.” Current text requires updating them after incidents but omits exercising or testing them.

That removes a useful validation step from the teaching of this official item. [NIST SP 800-61 Rev. 3, p.9](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-61r3.pdf).

Proposed addition: “Exercise or test playbooks periodically to verify their accuracy, roles and usability, and update them after exercises and incidents.”

**ADVFL14R-17 — low — OPEN: Generated review records falsely claim corrective fields were unchanged**

Location: `tools/apply_lesson_depth.py:141`; for example, `objective_3_1.json:1338`, r3 review outcome.

Exact text: “Definitions, misconceptions, exam cues, source references and all questions unchanged.”

The r3 operation changes misconceptions, exam cues and exercise prompts, explanations and one accepted-answer set. The staged input documents the key change, but the generated review outcome contradicts it.

Authoritative local evidence: `docs/completion/fl14/staged/objective_3_1-r3.json`, especially `concept_items_replace`, `exercise_items_replace` and `key_changes`; confirmed by in-memory replay.

Proposed wording: “Definitions and source references were preserved. Corrective edits to other fields and any exercise-key changes are documented in the staged revision.” Generate the statement from the operations actually performed.

The original findings have these dispositions. “Partially resolved” means the correction works in some locations but the underlying problem remains elsewhere.

| Original finding | Status | Current evidence and source |
|---|---|---|
| ADVFL14-01 | **PARTIALLY RESOLVED** | Explanation recognizes private clouds, but cue still says “on-demand rented resources.” R-01. [NIST 800-145](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf). |
| ADVFL14-02 | **RESOLVED** | C06 qualifies central failure with “unless the central service is made redundant” and acknowledges “shared dependencies.” [NIST 800-82r2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r2.pdf). |
| ADVFL14-03 | **RESOLVED** | C11 says deadline satisfaction “also depends on the application, its workload and the hardware.” Separate hardware overgeneralization: R-02. [QNX real-time requirements](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html). |
| ADVFL14-04 | **RESOLVED** | EX03 item 4 excludes “wired or wireless” connections. Item 6 accepts physical isolation alone and explains the missing air-gap condition. [RFC 4949](https://www.rfc-editor.org/rfc/rfc4949.txt). |
| ADVFL14-05 | **PARTIALLY RESOLVED** | Corrected C06 mentions “sending TCP resets,” but comparisons still say “Only inline can enforce.” R-03. [NIST 800-94](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf). |
| ADVFL14-06 | **PARTIALLY RESOLVED** | C26 correctly distinguishes “integrity-only ESP”; comparison still says “Both encrypt.” R-04. [RFC 4301](https://www.rfc-editor.org/rfc/rfc4301). |
| ADVFL14-07 | **RESOLVED** | C15 states data is “normally decrypted for processing inside that boundary.” [Intel confidential-computing brief](https://www.intel.com/content/dam/www/public/us/en/documents/solution-briefs/intro-to-confidential-computing-solution-brief.pdf). |
| ADVFL14-08 | **PARTIALLY RESOLVED** | Explanation includes cryptographic implementations; cue still requires mapping “only in a vault.” R-05. [PCI tokenization guidelines](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf). |
| ADVFL14-09 | **RESOLVED** | C24 retains connected systems, shared services and “segmentation controls themselves” in potential scope. [PCI scoping guidance](https://listings.pcisecuritystandards.org/documents/Guidance-PCI-DSS-Scoping-and-Segmentation_v1_1.pdf). |
| ADVFL14-10 | **PARTIALLY RESOLVED** | Exercise now says “binding payment-industry requirements”; C01 cue still groups cardholder handling under law. R-06. [PCI FAQ 1004](https://www.pcisecuritystandards.org/faqs/1004/). |
| ADVFL14-11 | **RESOLVED** | C16 states “Location alone does not stop ransomware” and requires protected access and offline or immutable copies. [CISA guide](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf). |
| ADVFL14-12 | **RESOLVED** | C21 expressly limits HIPAA to covered entities and business associates, “not to every company.” [HHS applicability guidance](https://www.hhs.gov/hipaa/for-professionals/covered-entities/index.html). |
| ADVFL14-13 | **PARTIALLY RESOLVED** | Revised scenario establishes targeting France; residual location and residency shortcuts remain. R-07. [GDPR Article 3](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14-14 | **RESOLVED** | C31 allows a “small but nonzero RPO” with asynchronous replication whose lag meets the target. [IBM replication guidance](https://www.ibm.com/docs/en/spectrum-accelerate/11.5.3?topic=abilities-determining-replication-mirror-states). |
| ADVFL14-15 | **PARTIALLY RESOLVED** | Revised exercise supplies memorandum/cooperation context; definition still says “more binding than an MOU.” R-08. [Government agreement guidance](https://www.gov.uk/government/publications/knowledge-asset-management-kam-hub/kam-guide-ip-in-agreements). |
| ADVFL14-16 | **RESOLVED** | C19 requires “no other legal ground”; worked example supplies erasure grounds and an assumed applicable Member State retention obligation. [GDPR Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14-17 | **RESOLVED** | C01 distinguishes Type 1 description/design from Type 2 operating effectiveness; worked example names Type 2. [AICPA SOC 2 guide](https://assets.ctfassets.net/rb9cdnjh59cm/2paxzm46AxmwDDSZGkdtFS/c01813c67d26de154898653c121a92ea/AAGSOP22E.pdf). |
| ADVFL14-18 | **PARTIALLY RESOLVED** | C06 acknowledges commissioned examinations; summary still makes examinations “authority-driven.” R-09. [AICPA examination criteria](https://www.aicpa-cima.com/resources/download/get-description-criteria-for-your-organizations-soc-2-r-report). |
| ADVFL14-19 | **RESOLVED** | C01 now identifies customer-side problems as “important cloud risks”; C12 says awareness “reduces the risk” and complements controls. [AWS responsibilities](https://aws.amazon.com/compliance/shared-responsibility-model/), [NIST learning-program guidance](https://csrc.nist.gov/pubs/sp/800/50/r1/final). |
| ADVFL14-20 | **PARTIALLY RESOLVED** | C16 contextualizes lure difficulty and says falling rates do not prove improvement, but its final sentence still presupposes worthwhile investment. R-10. [NIST Phish Scale research](https://csrc.nist.gov/pubs/journal/2020/09/categorizing-human-phishing-detection-difficulty-a/final). |
| ADVFL14-21 | **PARTIALLY RESOLVED** | Normal replacement failures roll back; cleanup interruption and malformed record rows remain unsafe. R-11/R-12. [Python replacement contract](https://docs.python.org/3/library/os.html#os.replace). |
| ADVFL14-22 | **RESOLVED** | Duplicate objective IDs and resolved target paths are refused. In-memory duplicate probe confirmed no writes. Current code: “appears more than once in one batch.” |

The content comparison covered all **261 explanations**, associated definitions, examples, misconceptions, exam cues, comparisons, summaries, worked examples and **186 exercise items**.

All **21 application records** replayed from the supplied historical modules and staged inputs reproduce the installed module bytes exactly, including recorded hashes. No unexplained difference between staged operations and installed content was found.

All 186 exercise items have exactly one stored accepted answer set. Semantic review found no remaining material item-level key ambiguity. **3.1-EX03 item 6 correctly accepts physical isolation alone**: separate equipment does not establish absence of every external connection. All **126 historical exercise keys** remain unchanged; the documented change concerns an exercise added by FL-14.

Historical preservation is incomplete:

| Modules | Preservation result |
|---|---|
| 3.1, 3.2 | No additional material teaching loss identified beyond the residual accuracy findings. |
| 3.3 | Course-specific classification discrimination weakened: R-15. |
| 3.4 | SAN teaching preserved. The removed SAN snapshot-loss detail remains taught under C19; no additional loss identified. |
| 5.1 | Processor-role transition and playbook testing omitted: R-14/R-16. |
| 5.2 | Leading/lagging KRI distinction replaced with an incorrect exclusion: R-13. |
| 5.3–5.6 | No additional material historical teaching loss identified. |

Concept identities, definitions, sections, source references and historical exercise keys are preserved. The documented corrective edits explain the changes to existing misconceptions, cues, comparisons, summaries and exercise wording.

Every official Domain 3/5 item remains represented and taught at the topic level. The **290 hierarchy rows** match the local TSV transcription and retain their concept/section mappings. This was checked against the official v5.0 topic lists on PDF pages 8–9 and 14–16. Coverage does not establish factual correctness. [CompTIA SY0-701 objectives v5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf).

The tool probes independently confirmed:

| Case | Result |
|---|---|
| Failure replacing the second lesson | Entire batch restored byte-for-byte. |
| Failure committing the record | Entire batch restored byte-for-byte. |
| Invalid JSON or malformed record envelope | Refused before writes. |
| Duplicate objective | Refused before writes. |
| Staged input changed after planning | Installed output and recorded staged hash use the frozen bytes. |
| Interrupted successful-commit cleanup | **Recovery leaves an unrecorded partial batch: R-11.** |
| Malformed history row inside an `applied` list | **Accepted and retained: R-12.** |

All ten modules remain `agent_draft`, with `independently_verified=false` and explicit AI-written/not-human-verified caveats. The inaccurate change summaries in R-17 need correction, but no human SME approval requirement is imposed by this review.

`web_app.py`, `reveal_gate.py` and `tests/test_reveal_gate.py` are byte-identical to the preceding FL-14 snapshot. Independent checks passed:

- **28** targeted read-only FL-14 tests.
- **Nine** scanner/source/mutation checks, executed without filesystem-writing fixtures.
- In-memory prompt-only rendering of all **28 modules**, with answer-field access forbidden and input controls unavailable.

The supplied logs record 1,812 core tests, 110 web tests and 35 browser tests, with their documented skips/expected failures. Those complete suites were not independently rerun in this read-only review.

| Objective | Verdict | Open findings |
|---|---|---|
| 3.1 | **REVISE** | R-01, R-02 |
| 3.2 | **REVISE** | R-03, R-04 |
| 3.3 | **REVISE** | R-05, R-06, R-07, R-15 |
| 3.4 | **ACCEPT** | None |
| 5.1 | **REVISE** | R-14, R-16 |
| 5.2 | **REVISE** | R-13 |
| 5.3 | **REVISE** | R-08 |
| 5.4 | **REVISE** | R-07 |
| 5.5 | **REVISE** | R-09 |
| 5.6 | **REVISE** | R-10 |

| Review area | Verdict | Basis |
|---|---|---|
| 1. Original findings | **REVISE** | 12 resolved; 10 partially resolved. |
| 2. Regressions and exercises | **REVISE** | RTOS and KRI overgeneralizations remain; exercise keys accepted. |
| 3. Historical preservation | **REVISE** | R-13 through R-16. |
| 4. Official coverage | **ACCEPT** | All 290 official hierarchy rows retained and taught. |
| 5. Tool safety | **REVISE** | Recovery and record-validation counterexamples. |
| 6. Labelling and interface | **REVISE** | Draft labels, caveats, prompt-only interface and scanner accepted; review metadata needs R-17. |

**Summary count: critical 0 · high 0 · medium 12 · low 5 · total OPEN 17.**

**Overall verdict: FAIL**