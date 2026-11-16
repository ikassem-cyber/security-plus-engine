Snapshot: **`snap-advfl14r6-20261116`**. Independent advisory review: **AI-reviewed, not human-verified**. This is not a formal mastery audit cycle.

**Two medium findings remain open, both in the authoring tool. All ten lessons pass content review. Restricted approval conditions are not met because supported invocations can still leave curriculum and audit evidence inconsistent.**

All **1,968 manifest entries matched**, including the final recheck. No files were modified, no git writes occurred, and `data/user/` was not accessed. Mutation probes ran entirely in memory with `PYTHONPATH=src` and `PYTHONDONTWRITEBYTECODE=1`.

**ADVFL14U-01 — medium — OPEN: Canonical directory enforcement permits split ledgers and journal-file collisions**

Location: `tools/apply_lesson_depth.py:350`, `_require_canonical()`; journal temporary handling at lines 357 and 497; record construction at line 550.

Exact code:

```python
if Path(record).parent.resolve() != want:
```

This validates the directory but permits any record filename within it. Consequently, it does not enforce the promised “one ledger, journal and lock per curriculum.”

Two independent in-memory counterexamples succeeded:

1. Apply revision A using `applied.json`, then revision B against the same lesson using `other.json` in the same canonical directory. Both applications return success. The first ledger becomes stale; the second omits the first application. Returning to the first ledger produces:

   ```text
   ValueError: record continuity broken for 3.1:
   its latest recorded write does not match the current file
   ```

2. Use the accepted record filename `apply_lesson_depth.journal.json.tmp`. It collides with:

   ```python
   tmp = Path(str(journal_path) + ".tmp")
   ```

   The application installs the revised lesson, persists a `committed` journal, and loses the ledger path during journal replacement. Observed outcome:

   ```text
   journal state: committed
   record exists: False
   lesson changed: True
   original backup hash-valid: True
   ```

   Repeated `recover()` calls refuse with `state does not match the journal (sha_after)`. The tool cannot complete or roll back this transaction through its recovery API.

**Source:** the tool’s canonical-ledger and recoverable-transaction contracts, together with the reproduced states above. Atomic replacement operates on the specified filesystem paths; it does not prevent two logical resources from using the same path. [Python `os.replace`](https://docs.python.org/3/library/os.html#os.replace).

**Proposed fix:** enforce one complete, resolved ledger pathname per curriculum. Before mutation, verify that ledger, lock, journal, temporaries, backups and curriculum targets occupy distinct paths. Add alternate-filename and reserved-filename regression probes.

**CATEGORY: (b) student safety or release-control integrity. Internal-authoring-tool only**, with consequences for curriculum provenance and recovery. A single-writer rule does not mitigate either counterexample.

**ADVFL14U-02 — medium — OPEN: Relative journal paths allow recovery to discard evidence while leaving a contradictory ledger**

Location: `tools/apply_lesson_depth.py:550`, persisted record paths; restoration at lines 393–397; cleanup at line 400.

Exact code:

```python
"record": {"path": str(record),
           "tmp": str(record.with_name(record.name + ".tmp")),
           "backup": str(record.with_name(record.name + ".fl14bak"))
                     if record.exists() else None,
```

Recovery subsequently interprets those paths against its own working directory:

```python
if rec["sha_before"] is None:
    Path(rec["path"]).unlink(missing_ok=True)
```

Independent in-memory reproduction:

1. From `/virtual/start`, apply using relative record `work/applied.json`.
2. Interrupt immediately after replacement of the ledger, before the committed marker. The persisted journal remains `prepared`.
3. Restart from `/virtual/restart`.
4. Call `recover()` with the original **absolute** curriculum and record paths.

`recover()` returns `True`, restores the original lesson, and removes the journal and backup. However, its relative journal entry addresses a different ledger location. The actual ledger at `/virtual/start/work/applied.json` remains revised.

Observed final state:

```text
lesson original: True
ledger contradicts lesson: True
journal exists: False
backup exists: False
```

The next application refuses on record continuity. Recovery has reported success and removed its recovery material without restoring a consistent transaction.

**Source:** the persisted paths and reproduced recovery state. Python resolves relative filesystem paths against the current working directory; `Path.resolve()` provides an absolute resolved path. [Python `pathlib`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve).

**Proposed fix:** resolve the curriculum, record and state-directory paths at entry, and persist only absolute paths. Validate journal resource identities against that canonical transaction namespace before restoring or deleting anything. Add restart-from-another-directory tests, including interruption after ledger replacement.

**CATEGORY: (b) student safety or release-control integrity. Internal-authoring-tool only**, affecting verification evidence. This requires one writer and one interruption; a single-writer rule is insufficient.

The requested r5 dispositions are:

| Finding | Status | Current evidence |
|---|---|---|
| ADVFL14T-01 | **RESOLVED** | Diagram now says “cannot drop packets itself” and “may trigger resets or request a block elsewhere.” Its accessibility text likewise distinguishes direct dropping from indirect responses. |
| ADVFL14T-02 | **PARTIALLY RESOLVED** | Different record directories are refused, and ordinary calls share a lock. Full ledger identity remains unenforced: **U-01**. |
| ADVFL14T-03 | **PARTIALLY RESOLVED** | Committed state is definitive; rollback intent precedes restoration; restoration is repeatable. The original committed-marker counterexample now retains a consistent committed batch. Path-related recovery failures remain: **U-01/U-02**. |
| ADVFL14T-04 | **RESOLVED** | Definition fields are normalized with `change[f].strip()`, normalized no-ops are rejected, and new rows plus the combined chain are validated before transaction writes. |

For T-01, the case-insensitive sweep traversed **6,014 strings across every learner-facing field of all ten modules**, including diagrams, accessibility alternatives, definitions, explanations, examples, misconceptions, cues, comparisons, summaries, exercises, outcomes, sections and caveats.

The corrected deployment distinction agrees with passive reset and external-device response capabilities in [NIST SP 800-94 §4.3.4](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf).

All **26 findings previously marked RESOLVED remain resolved**:

| Finding | Status | Retained current evidence |
|---|---|---|
| ADVFL14-02 | RESOLVED | Centralization discussion qualifies failure concentration with redundancy and acknowledges shared dependencies. |
| ADVFL14-03 | RESOLVED | RTOS deadlines also depend on application, workload and hardware. |
| ADVFL14-04 | RESOLVED | Air-gap prompt excludes external wired and wireless connections; separate infrastructure alone does not establish an air gap. |
| ADVFL14-07 | RESOLVED | Enclave data is “normally decrypted for processing inside that boundary.” |
| ADVFL14-09 | RESOLVED | Connected systems, shared security services and segmentation controls may remain in compliance scope. |
| ADVFL14-11 | RESOLVED | “Location alone does not stop ransomware”; protected access and offline/immutable copies remain taught. |
| ADVFL14-12 | RESOLVED | National-law applicability depends on scope; HIPAA is limited to covered entities and business associates. |
| ADVFL14-14 | RESOLVED | Small nonzero RPOs permit asynchronous replication within the required lag. |
| ADVFL14-16 | RESOLVED | Erasure requires applicable grounds; withdrawal and retention exceptions remain qualified. |
| ADVFL14-17 | RESOLVED | SOC 2 Type 1 and Type 2 retain the design/operating-effectiveness distinction. |
| ADVFL14-19 | RESOLVED | Unsupported majority claims remain removed. |
| ADVFL14-22 | RESOLVED | Duplicate objectives and resolved targets are rejected before transaction writes. |
| ADVFL14R-01 | RESOLVED | Cloud includes organization-run private clouds, on or off premises. |
| ADVFL14R-02 | RESOLVED | Resource limits are “common but not inherent to every RTOS.” |
| ADVFL14R-04 | RESOLVED | IPsec confidentiality remains conditional on selecting ESP encryption. |
| ADVFL14R-07 | RESOLVED | Location is one jurisdictional factor; the example expressly targets people located in the EU. |
| ADVFL14R-08 | RESOLVED | MOA enforceability depends on terms, intent and applicable law. |
| ADVFL14R-09 | RESOLVED | Cues and summary retain commissioned assurance examinations, including SOC 2. |
| ADVFL14R-10 | RESOLVED | Awareness-program value is evaluated alongside costs, comparable measurements and other evidence. |
| ADVFL14R-13 | RESOLVED | Leading and lagging KRIs remain explicitly taught. |
| ADVFL14R-14 | RESOLVED | Processor-to-controller transition remains explicit. |
| ADVFL14R-15 | RESOLVED | Course-specific classification conventions and most-specific-label guidance remain. |
| ADVFL14R-16 | RESOLVED | Playbooks remain periodically exercised/tested and updated after exercises and incidents. |
| ADVFL14S-02 | RESOLVED | Regulated data includes applicable law, regulation and binding industry requirements. |
| ADVFL14S-03 | RESOLVED | Tokenization distinguishes vault mappings, cryptographic implementations and irreversible tokens. |
| ADVFL14S-07 | RESOLVED | Key-change declarations require actual changes and nonempty reasons; historical note corrections remain preserved and accurate. |

Authoritative checks support the retained distinctions: [NIST cloud models](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf), [QNX real-time architecture](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/what_is_realtime.html), [Intel confidential computing](https://www.intel.com/content/dam/www/public/us/en/documents/solution-briefs/intro-to-confidential-computing-solution-brief.pdf), [PCI scoping guidance](https://listings.pcisecuritystandards.org/documents/Guidance-PCI-DSS-Scoping-and-Segmentation_v1_1.pdf), [PCI tokenization guidance](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf), [GDPR Articles 3, 17 and 28](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/), [AICPA SOC 2 §1.05](https://assets.ctfassets.net/rb9cdnjh59cm/2paxzm46AxmwDDSZGkdtFS/c01813c67d26de154898653c121a92ea/AAGSOP22E.pdf), and [NIST Phish Scale guidance](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2276.pdf).

Content, preservation and provenance results:

| Check | Result |
|---|---|
| Historical application replay | **All 41 applications reproduce their recorded before/after hashes**, retaining historical review entries. |
| Actual r6 lesson delta | Only 3.2 diagram text, its accessibility alternative and the appended review entry changed from r5. |
| Definitions | Exactly **six authorized changes**; the other **255 definitions remain unchanged**. |
| Definition evidence | Each original matches the pre-FL-14 reference; each replacement matches installed text. Standalone records equal embedded ledger records. |
| Exercise correctness | All **186 current items** have defensible accepted sets within their offered choices. |
| Exercise preservation | All **126 original keys unchanged**; no exercise key changed in r6. |
| Graded assessments | Question and PBQ files checked against the r5 manifest are unchanged. |
| Official alignment | All **290 relevant hierarchy rows** match the TSV and retain valid taught-concept mappings. |
| Historical review notes | Corrections match reconstructed operations; the 3.4 r2 correction identifies C10 and C21. |
| Labels and caveats | All ten modules remain `agent_draft`, `independently_verified=false`, with AI-written/not-human-verified caveats. |
| Learner interface | Guarded prompt-only exercise rendering passed for all **28 modules**. |
| Reveal controls | `web_app.py`, `reveal_gate.py` and scanner tests are byte-identical to r5; **nine scanner checks passed**. |

Official scope remains aligned with [CompTIA SY0-701 objectives v5.0, pages 8–9 and 14–16](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf). No additional material factual uncertainty or instructional regression was identified.

The six authorized definition changes are:

| Concept | Authorization | Verdict |
|---|---|---|
| 3.1-C01 | ADVFL14R-01 | ACCEPT |
| 5.3-C09 | ADVFL14R-08 | ACCEPT |
| 3.2-C09 | ADVFL14S-01 | ACCEPT |
| 3.2-C10 | ADVFL14S-01 | ACCEPT |
| 3.3-C01 | ADVFL14S-02 | ACCEPT |
| 3.3-C22 | ADVFL14S-03 | ACCEPT |

Independent tool verification produced:

| Probe | Result |
|---|---|
| Read-only content/control tests | **48 passed** |
| Tool tests adapted to an in-memory filesystem | **29 passed**, including the supplied 132-case interruption grid |
| Expanded single-interruption checks | **184 passed** |
| Further interruption during recovery | **2,022 passed** |
| Exhaustive second interruptions during abort/cleanup, including selected torn writes | **1,110 passed** |
| Torn writes during application | **17 passed** |
| Malformed/crafted staged cases | **16 refused without changing lessons or the existing ledger** |
| Alternate ledger filenames / journal-temporary collision | **Failed integrity invariant: U-01** |
| Recovery from another working directory | **False successful recovery: U-02** |

The expanded passing grids used absolute, non-colliding record paths. They demonstrate substantial state-machine improvement, but do not cover the failing path configurations above. No real competing-process or power-loss test was independently run.

Supplied logs report **1,850 core**, **110 web** and **35 browser** tests passing, with documented skips/expected failures. Those full suites were not independently rerun.

Per-objective verdicts concern the frozen lesson content:

| Objective | Verdict | Basis |
|---|---|---|
| 3.1 | **ACCEPT** | Cloud, RTOS, isolation and architecture corrections retained |
| 3.2 | **ACCEPT** | Diagram and accessibility correction accepted |
| 3.3 | **ACCEPT** | Classification, tokenization, sovereignty and segmentation distinctions retained |
| 3.4 | **ACCEPT** | Recovery, backups, testing and SAN teaching retained |
| 5.1 | **ACCEPT** | Governance, legal scope, processors and playbook testing retained |
| 5.2 | **ACCEPT** | Risk calculations, KRIs and recovery objectives accepted |
| 5.3 | **ACCEPT** | Agreement distinctions and exercise discriminators accepted |
| 5.4 | **ACCEPT** | Territorial scope and qualified erasure example accepted |
| 5.5 | **ACCEPT** | SOC 2, examinations and assessment distinctions retained |
| 5.6 | **ACCEPT** | Awareness and measurement qualifications retained |

| Review area | Verdict | Basis |
|---|---|---|
| 1. T-01..04 dispositions | **REVISE** | Two resolved; two partially resolved |
| 2. Previously resolved findings | **ACCEPT** | All 26 remain resolved |
| 3. Content, exercises, definitions and coverage | **ACCEPT** | No new material content finding; preservation checks pass |
| 4. Transaction/recovery integrity | **REVISE** | U-01 and U-02 |
| 5. Ledger, notes and release controls | **REVISE** | Current evidence passes; supported tool calls can invalidate it |
| 6. Convergence | **REVISE** | Progress continues; path identity and recovery invariants remain incomplete |
| 7. Restricted-approval conditions | **REVISE** | C4 and C5 fail |

The required convergence assessment is:

| Review | Material findings: critical/high/medium | Low | Total open |
|---|---:|---:|---:|
| Original | 20 | 2 | 22 |
| r3 | 12 | 5 | 17 |
| r4 | 6 | 1 | 7 |
| r5 | 4 | 0 | 4 |
| **r6 independent review** | **2** | **0** | **2** |

**(a)** Findings continue decreasing: **22 → 17 → 7 → 4 → 2**; material findings decrease **20 → 12 → 6 → 4 → 2**.

**(b)** Every previously resolved finding remains resolved.

**(c)** Both remaining findings are new counterexamples within earlier transaction/provenance roots. U-01 exposes incomplete canonical resource identity; U-02 exposes invocation-dependent journal identity. Neither is a newly introduced lesson-content error.

**(d)** The system is approaching independently verifiable correctness. Content preservation and replay are strong, and the ordinary-path state machine survives extensive interruption checks. Stable tool correctness has not been reached while recovery can discard evidence and leave a contradictory ledger.

The owner’s restricted-approval conditions assess as follows:

| Condition | YES/NO | Evidence |
|---|---|---|
| **C1:** No unresolved critical/high findings | **YES** | Both open findings are medium. |
| **C2:** No unresolved exam-correctness, material instructional ambiguity or student-facing integrity/release-control findings | **YES for the frozen snapshot** | All ten lessons pass; installed hashes, keys, labels and learner controls are consistent. Open defects concern authoring operations. |
| **C3:** All ten lessons, including 3.2 diagrams/accessibility text, independently pass | **YES** | All-field sweep, source checks, preservation verification and exercise review pass. |
| **C4:** Remaining findings cannot affect approved content, audit evidence or the learner application | **NO** | U-01 can leave changed lessons without a consistent ledger; U-02 can restore lessons while retaining contradictory evidence and deleting recovery material. |
| **C5:** Remaining defects have adequate technical mitigation | **NO** | Full canonical-path enforcement, resource-path separation and absolute journal identities are not enforced. Single-writer operation does not prevent either failure. No malformed newly generated definition record was reproduced; T-04 is resolved. |

The frozen content is acceptable, but **CONTENT APPROVED — AUTHORING TOOL RESTRICTED** is not justified under all five owner conditions.

**Summary count: critical 0 · high 0 · medium 2 · low 0 · total OPEN 2.** Categories: **(a) 0 · (b) 2 · (c) 0 · (d) 0**.

**Overall verdict: FAIL**