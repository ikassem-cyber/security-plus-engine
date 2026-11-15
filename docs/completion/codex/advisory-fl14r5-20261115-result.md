Snapshot: **`snap-advfl14r5c-20261115`**. Independent advisory review: **AI-reviewed, not human-verified**. This is not a formal mastery audit cycle and does not consume its budget.

**Four medium findings remain open.** Three r4 findings are resolved; four are partially resolved. No previously resolved finding reopened.

All **1,955 manifest entries matched**, including the final recheck. No files were modified, no git writes occurred, and `data/user/` was not accessed. Application and recovery probes used an in-memory filesystem. Multi-process behavior was assessed from the lock design and simulated interleavings; no real competing-process test was run.

Lesson locations below are relative to `src/security_plus_engine/data/curriculum/`. Array indexes are zero-based.

**ADVFL14T-01 — medium — OPEN: Deployment diagram still rules out indirect prevention**

Location: `objective_3_2.json:38`, `diagrams[1].text`; line 39, its `text_alternative`.

Exact current text:

> “(OBSERVE only; cannot block)”

The accessibility text likewise says the passive sensor:

> “can observe and alert but cannot block.”

The corrected C09/C10 definitions distinguish direct packet dropping from requesting action through another device. The diagram omits that distinction and reinstates the unconditional restriction.

Passive sensors can initiate session resets, and sensors can request blocking, rerouting or quarantine through firewalls, routers and switches. [NIST SP 800-94, §4.3.4](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf).

Proposed fix: correct **both** diagram representations to say:

> “Receives a copy and cannot drop packets from the observed link directly; some sensors can initiate resets or request blocking through other devices.”

Add diagram text and accessibility alternatives to the regression check. The current phrase checks did not detect this uppercase occurrence.

**CATEGORY: (a) exam correctness.** Repeated manifestation of **ADVFL14-05 / ADVFL14R-03 / ADVFL14S-01**.

**ADVFL14T-02 — medium — OPEN: Different record directories bypass transaction exclusion for shared lessons**

Location: `tools/apply_lesson_depth.py:374`, `_transaction_lock()`; line 490, shared lesson temporary and backup filenames.

Exact lock identity:

```python
path = Path(record).parent / LOCK_NAME
```

Lesson working files instead depend on the target:

```python
tmp, backup = target.with_name(target.name + ".tmp"), target.with_name(target.name + ".fl14bak")
```

Thus two supported calls using the **same curriculum** and records in **different directories** acquire different locks while modifying the same targets, temporaries and backups. `recover()` uses the same insufficient record-directory lock.

Independent in-memory interleaving, with locking modeled according to those identities:

1. A prepares a two-lesson batch and replaces its first lesson.
2. B uses another record directory against the same curriculum.
3. B successfully applies its batch and removes the shared lesson backups.
4. A resumes, fails, and cannot roll back because its backups are gone.
5. A’s `recover()` also fails with missing-backup errors.

The same-record-directory exclusion is correctly placed and held through cleanup. It does not establish exclusion across all supported ways to address the shared lessons. Linux locks apply to the selected lock file; locking separate files does not serialize access to other shared resources. [Linux `flock(2)`](https://man7.org/linux/man-pages/man2/flock.2.html).

Proposed fix: use a canonical curriculum-level transaction lock and journal, or enforce one canonical record/journal location per curriculum. If multiple locks are necessary, acquire them in a fixed order. Apply and recovery must share the same exclusion scope.

**CATEGORY: (b) student safety or release-control integrity.** Residual manifestation of **ADVFL14-21 / ADVFL14R-11 / ADVFL14S-04**.

**ADVFL14T-03 — medium — OPEN: Interrupted abort can contradict a persisted committed journal**

Location: `tools/apply_lesson_depth.py:507`, commit-marker persistence; line 509, exception handling; line 519, `_abort()`.

Exact code:

```python
journal["state"] = "committed"
_write_journal(journal, journal_path)
except BaseException:
    _abort(journal, journal_path)
```

The abort restores files before persisting the changed transaction state:

```python
_rollback(journal)
journal["state"] = "rolled_back"
_write_journal(journal, journal_path)
```

Independent in-memory counterexample:

1. Commit both lessons and the ledger.
2. Successfully replace the journal with its `"committed"` version, then raise `KeyboardInterrupt`.
3. `_abort()` starts restoring originals.
4. Terminate execution immediately after restoring the first lesson.
5. Restart and call `recover()`.

Observed state:

- Journal: **committed**.
- First lesson: **original**.
- Second lesson and ledger: **revised**.
- Both original backups: present and hash-valid.
- `recover()`: refuses because the first lesson does not match `sha_after`.

Recovery retains evidence, which is safer than deleting it, but cannot complete either outcome despite intact backups. The persisted state does not describe the action that abort has begun.

Python permits signal exceptions between operations; successful atomic replacement does not make the subsequent Python control flow indivisible. [Python signal execution](https://docs.python.org/3/library/signal.html#execution-of-python-signal-handlers), [Python `os.replace`](https://docs.python.org/3/library/os.html#os.replace).

Proposed fix: make the persisted commit marker definitive, or persist a recoverable rollback-intent state **before restoring any target**. Recovery must understand that state and tolerate interruption during its restoration.

**CATEGORY: (b) student safety or release-control integrity.** Residual interruption manifestation of **ADVFL14-21 / ADVFL14R-11 / ADVFL14S-05**.

**ADVFL14T-04 — medium — OPEN: Newly generated definition records bypass their own validation rules**

Location: `tools/apply_lesson_depth.py:139`, definition application; line 149, normalization; line 300, ledger validation; line 470, retention of staged records.

Installation normalizes the replacement:

```python
concepts[cid]["definition"] = change["replacement"].strip()
```

The ledger retains the original staged object:

```python
staged.get("definition_changes") or []
```

Existing-row validation rejects:

```python
if d["original"] == d["replacement"]:
    return "original and replacement are identical"
```

That rule is not enforced on newly generated records before committing them.

Two independent in-memory applications passed actual module validation and returned success:

- **Identical original/replacement:** the application committed a row that `_row_problem()` immediately rejected. The next `_load_record()` refused the ledger as malformed.
- **Whitespace around a replacement:** the installed definition was stripped, but the ledger’s `replacement` retained its surrounding whitespace. The recorded replacement did not equal the installed definition, and row validation accepted it.

The first case can block subsequent applications with a ledger produced by the tool itself. The second breaks the promised exact agreement between definition records and module text.

Authoritative local contract: `_definition_record_problem()`, `DEFINITION_CHANGE_FIELDS`, and the definition-record/module equality checks in `tests/test_fl14_lessons.py`. Python’s normalization behavior is specified by [`str.strip()`](https://docs.python.org/3.10/library/stdtypes.html#str.strip).

Proposed fix: validate and normalize definition changes once, reject normalized no-ops, and use the same normalized records for installation and recording. Validate every newly generated row and the combined chain before mutation.

**CATEGORY: (b) student safety or release-control integrity.** Residual provenance-validation defect related to **ADVFL14R-12 / ADVFL14S-06**.

The r4 finding dispositions are:

| Finding | Status | Current evidence and assessment |
|---|---|---|
| ADVFL14S-01 | **PARTIALLY RESOLVED** | C09 now permits “request blocking through other devices”; C10 also permits quarantine. Definitions, corrected comparisons, summary and exercise prompt are accepted. The diagram still says “OBSERVE only; cannot block”: **T-01**. [NIST §4.3.4](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf). |
| ADVFL14S-02 | **RESOLVED** | 3.3-C01 now includes “applicable law, regulation or binding industry requirements.” Explanation, misconception, cue, summary and exercise consistently distinguish the bases. [PCI SSC FAQ 1004](https://www.pcisecuritystandards.org/faqs/1004/). |
| ADVFL14S-03 | **RESOLVED** | C22 distinguishes reversible and irreversible tokens; its misconception expressly permits encryption as an implementation. Masking now contrasts with “encryption or reversible tokenization.” Vault examples are defensible in their stated context. [PCI tokenization guidance](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf). |
| ADVFL14S-04 | **PARTIALLY RESOLVED** | `LOCK_EX` is acquired before journal/ledger inspection and held through cleanup. Correct for one record directory; shared-curriculum exclusion remains incomplete: **T-02**. |
| ADVFL14S-05 | **PARTIALLY RESOLVED** | The post-ledger-replacement flag is gone; original record existence determines restoration. Backup checks and committed-state verification work. The commit-marker/abort transition remains inconsistent: **T-03**. |
| ADVFL14S-06 | **PARTIALLY RESOLVED** | Existing malformed nested records, wrong objective/file identities and broken historical chains are rejected. The production ledger validates. Newly generated definition records can still violate the invariant: **T-04**. |
| ADVFL14S-07 | **RESOLVED** | Nonempty string reasons and exact actual/declaration key sets are enforced. Notes derive operation counts from differences. The dated corrections accurately identify the earlier r3/r2 operations and preserve the original notes. |

All findings previously marked resolved remain resolved:

| Finding | Status | Retained evidence and source |
|---|---|---|
| ADVFL14-02 | **RESOLVED — retained** | Centralization qualifies failure concentration with redundancy and acknowledges shared dependencies. [NIST SP 800-53r5](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf?hsLang=en). |
| ADVFL14-03 | **RESOLVED — retained** | RTOS deadlines also depend on application, workload and hardware. [QNX architecture](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html). |
| ADVFL14-04 | **RESOLVED — retained** | Air-gap exercise excludes wired and wireless external connections; physical isolation alone does not establish an air gap. [RFC 4949](https://www.rfc-editor.org/rfc/rfc4949.txt). |
| ADVFL14-07 | **RESOLVED — retained** | Enclave data is “normally decrypted for processing inside that boundary.” [Intel confidential computing](https://www.intel.com/content/dam/www/public/us/en/documents/solution-briefs/intro-to-confidential-computing-solution-brief.pdf). |
| ADVFL14-09 | **RESOLVED — retained** | Connected systems, shared services and segmentation controls can remain in PCI scope. [PCI scoping guidance](https://listings.pcisecuritystandards.org/documents/Guidance-PCI-DSS-Scoping-and-Segmentation_v1_1.pdf). |
| ADVFL14-11 | **RESOLVED — retained** | “Location alone does not stop ransomware”; offline/immutable copies and protected access remain taught. [HHS ransomware guidance](https://www.hhs.gov/hipaa/for-professionals/security/guidance/cybersecurity/ransomware-fact-sheet/index.html). |
| ADVFL14-12 | **RESOLVED — retained** | HIPAA applicability remains limited to covered entities and business associates. [HHS applicability](https://www.hhs.gov/hipaa/for-professionals/covered-entities/index.html). |
| ADVFL14-14 | **RESOLVED — retained** | Small nonzero RPOs permit asynchronous replication within the required lag. [IBM replication guidance](https://www.ibm.com/docs/en/spectrum-accelerate/11.5.3?topic=abilities-determining-replication-mirror-states). |
| ADVFL14-16 | **RESOLVED — retained** | Erasure requires an applicable ground; withdrawal assumes no other legal ground, and the retention exception is qualified. [GDPR Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14-17 | **RESOLVED — retained** | SOC 2 Type 1 and Type 2 retain their design/operating-effectiveness distinction. [AICPA §1.05](https://assets.ctfassets.net/rb9cdnjh59cm/2paxzm46AxmwDDSZGkdtFS/c01813c67d26de154898653c121a92ea/AAGSOP22E.pdf). |
| ADVFL14-19 | **RESOLVED — retained** | Unsupported majority claims remain removed. [AWS responsibilities](https://aws.amazon.com/compliance/shared-responsibility-model/), [NIST learning guidance](https://csrc.nist.gov/pubs/sp/800/50/r1/final). |
| ADVFL14-22 | **RESOLVED — retained** | Duplicate objectives and resolved targets remain rejected before mutation. Source: `apply()` planning checks. |
| ADVFL14R-01 | **RESOLVED — retained** | Cloud definition includes organization-run private clouds on or off premises. [NIST SP 800-145](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf). |
| ADVFL14R-02 | **RESOLVED — retained** | Resource limits are “common but not inherent to every RTOS.” [QNX](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html). |
| ADVFL14R-04 | **RESOLVED — retained** | Comparison makes confidentiality conditional on ESP encryption. [RFC 4301](https://www.rfc-editor.org/rfc/rfc4301). |
| ADVFL14R-07 | **RESOLVED — retained** | Location is one factor; the non-EU-shop example expressly targets people located in the EU. [GDPR Article 3](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14R-08 | **RESOLVED — retained** | MOA enforceability depends on terms, intent and applicable law. [UK agreement guidance](https://www.gov.uk/government/publications/knowledge-asset-management-kam-hub/kam-guide-ip-in-agreements). |
| ADVFL14R-09 | **RESOLVED — retained** | Cue and summary retain commissioned assurance examinations, including SOC 2. [AICPA SOC 2 guide](https://assets.ctfassets.net/rb9cdnjh59cm/2paxzm46AxmwDDSZGkdtFS/c01813c67d26de154898653c121a92ea/AAGSOP22E.pdf). |
| ADVFL14R-10 | **RESOLVED — retained** | Metrics help evaluate value alongside costs, comparable measurements and other evidence. [NIST Phish Scale](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2276.pdf). |
| ADVFL14R-13 | **RESOLVED — retained** | Leading and lagging KRIs remain explicitly taught. [HHS, slide 11](https://www.hhs.gov/sites/default/files/quantitative-risk-management-for-healthcare-cybersecurity.pdf). |
| ADVFL14R-14 | **RESOLVED — retained** | Processor-to-controller transition remains explicit. [GDPR Article 28(10)](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). |
| ADVFL14R-15 | **RESOLVED — retained** | Course-specific private/confidential distinctions and most-specific-label guidance remain. [Classification taxonomy guidance](https://learn.microsoft.com/en-us/compliance/assurance/assurance-data-classification-and-labels). |
| ADVFL14R-16 | **RESOLVED — retained** | Playbooks remain periodically exercised/tested and updated after exercises and incidents. [NIST SP 800-61r3](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-61r3.pdf). |

Review covered every field type across all ten modules, including definitions, explanations, examples, misconceptions, cues, diagrams and accessibility alternatives, comparisons, worked examples, summaries, exercise instructions/prompts/rationales/accepted answers, source references and review records.

The six authorized definition changes pass the production-record audit:

| Concept | Authorized finding | Accuracy, eight fields, reference/module/ledger agreement |
|---|---|---|
| 3.1-C01 | ADVFL14R-01 | **PASS** |
| 5.3-C09 | ADVFL14R-08 | **PASS** |
| 3.2-C09 | ADVFL14S-01 | **PASS** |
| 3.2-C10 | ADVFL14S-01 | **PASS** |
| 3.3-C01 | ADVFL14S-02 | **PASS** |
| 3.3-C22 | ADVFL14S-03 | **PASS** |

The standalone r4/r5 definition records exactly equal their embedded ledger records. Each original matches the pre-FL-14 reference; each replacement matches the installed definition. **All other 255 definitions are unchanged.** T-04 concerns what the tool can subsequently emit, not a discrepancy in these six production records.

All **40 applications reproduce their recorded after-hashes in memory**, retaining historical review entries during replay. The historical checkpoints also match all ten lesson hashes in each original, r3 and r4 snapshot manifest.

The review-note addendum agrees with the reconstructed historical differences:

- Every r3 operation count matches, including `3.1-EX03#5`’s accepted-answer change.
- The 3.4 r2 correction correctly identifies the two explanation changes, C10 and C21.
- Original inaccurate notes remain present, followed by linked dated corrections.

All **186 current exercise items** have defensible accepted sets within their offered choices. All **126 pre-FL-14 exercise keys** remain unchanged, and **no exercise key changed in r5**. No additional material historical teaching loss was identified.

The **290 relevant official hierarchy rows** match the TSV and retain valid taught-concept mappings. Topic alignment remains intact against official v5.0 pages 8–9 and 14–16; the coverage files are unchanged from r4. This verifies alignment, while T-01 still prevents factual acceptance of 3.2. [Official SY0-701 objectives](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf).

Independent verification produced:

| Check | Result |
|---|---|
| Read-only content, honesty, record and interface tests | **47 passed** |
| Scanner assertions, invoked without writing fixtures | **9 passed** |
| Guarded prompt-only exercise rendering | **All 28 modules passed**; answer-field access and input capabilities forbidden |
| Single-interruption grid: before/after mutation transitions, with/without prior ledger, abort/crash modes | **160 passed** |
| Commit-marker followed by interrupted abort | **Mixed state; recovery refused: T-03** |
| Shared curriculum with different record directories | **Interleaving defeats exclusion: T-02** |
| Newly generated definition metadata | **Invalid or mismatching records committed: T-04** |

The 160 passing cases cover single interruptions followed by uninterrupted recovery. They do not establish safety under interruption of abort itself.

All ten modules remain `agent_draft`, with `independently_verified=false` and explicit AI-written/not-human-verified caveats. No human SME gate is imposed under P-14. `web_app.py`, `reveal_gate.py` and its scanner tests are byte-identical to r4. Assessment-bank JSON is unchanged; no graded answer-key change was found.

Supplied gate logs report **1,845 core**, **110 web** and **35 browser** tests passing, with documented skips/expected failures. Those full suites and the real competing-process test were not independently rerun.

Per-objective verdicts concern lesson content; shared tool defects separately block release acceptance.

| Objective | Verdict | Basis |
|---|---|---|
| 3.1 | **ACCEPT** | Corrections and historical teaching retained |
| 3.2 | **REVISE** | Diagram/accessibility contradiction: T-01 |
| 3.3 | **ACCEPT** | Regulated-data and tokenization corrections accepted |
| 3.4 | **ACCEPT** | Recovery, backup and SAN teaching retained |
| 5.1 | **ACCEPT** | Governance, processor transition and playbook testing retained |
| 5.2 | **ACCEPT** | KRI and RPO qualifications retained |
| 5.3 | **ACCEPT** | Agreement distinctions and authorized definition accepted |
| 5.4 | **ACCEPT** | Territorial scope and erasure qualifications retained |
| 5.5 | **ACCEPT** | Examination and SOC 2 distinctions retained |
| 5.6 | **ACCEPT** | Measurement qualifications retained |

| Review area | Verdict | Basis |
|---|---|---|
| 1. ADVFL14S-01..07 | **REVISE** | Three resolved; four partially resolved |
| 2. Previously resolved findings | **ACCEPT** | All 23 remain resolved |
| 3. Regressions, exercises, history and coverage | **REVISE** | Residual diagram error; preservation and keys otherwise pass |
| 4. Definition authorization and production records | **ACCEPT** | Exactly six authorized differences; complete matching records |
| 5. Transaction and recovery integrity | **REVISE** | T-02, T-03 |
| 6. Ledger, notes and release controls | **REVISE** | T-04; current ledger, note corrections, labels and interfaces pass |
| 7. Convergence | **REVISE** | Progress continues, but recurring correctness/integrity roots remain |

The convergence analysis is:

| Review | Critical/high/medium | Low | Total open |
|---|---:|---:|---:|
| Original | 20 | 2 | 22 |
| r3 | 12 | 5 | 17 |
| r4 | 6 | 1 | 7 |
| **r5 independent review** | **4** | **0** | **4** |

**(a)** Material findings continue decreasing: **20 → 12 → 6 → 4**; total findings decrease **22 → 17 → 7 → 4**.

**(b)** Previously resolved findings remain resolved. The remaining issues extend findings that were still open or partially resolved.

**(c)** All four findings repeat earlier root causes:

| Finding | Root cause |
|---|---|
| T-01 | Corrections leave conflicting learner-facing representations; diagram and accessibility fields were missed |
| T-02 | Exclusion protects one chosen record location rather than the full shared transaction resource |
| T-03 | Persisted transaction state does not cover every interruption transition |
| T-04 | Validation covers existing history but is not enforced consistently on newly emitted records |

**(d)** The system is approaching independently verifiable correctness: replay, historical anchoring, definition records and note corrections now provide strong reproducibility. It has **not reached stable correctness** while one teaching contradiction and three transaction/provenance invariants remain unresolved.

**Summary count: critical 0 · high 0 · medium 4 · low 0 · total OPEN 4.** Categories: **(a) 1 · (b) 3 · (c) 0 · (d) 0**.

**Overall verdict: FAIL**