Snapshot: **snap-advpf2-20261112**. Advisory review only; **0 formal audit cycles consumed**. Read `CLAUDE.md`. No files modified, git writes performed, or `data/user/` accessed. All **1,806 manifest entries** matched before and after probing.

PBQ-0002: ACCEPT — Containment/recovery prerequisites corrected; new `A1=brute` response scores 2/3.  
PBQ-0004: ACCEPT — Secure transport qualification and equivalent configuration answers are sound; new `netadmin=radius` scores 2/3.  
PBQ-0005: ACCEPT — Enrollment dependencies and self-signature evidence corrected; installing before issuance scores 0/3.  
PBQ-0016: ACCEPT — Tailoring/testing prerequisites corrected; new `B4=setenforce` scores 5.3333/6.  
PBQ-0019: ACCEPT — Dependencies match the exhibit; dashboard before application scores 0/3.  
PBQ-0020: REVISE — Confirmation before identification still scores 2.4/3; ADVPF2-01.  
PBQ-0024: REVISE — Collection before scene documentation and reporting before analysis each score 2.7143/3; ADVPF2-01.  
PBQ-0029: ACCEPT — Approval, readiness and recovery-site validation dependencies enforced; early reporting retains 2.6/3 partial credit.  
PBQ-0031: ACCEPT — Header qualification and security prerequisites corrected; new `A7=recover` scores 5.25/6.  
PBQ-0037: REVISE — Validating the rollout before Ring 2 deployment still scores 2.6/3; ADVPF2-01.  
PBQ-0038: REVISE — Legacy classification corrected, but CAB approval before request submission scores 2.2/3; ADVPF2-01.  
PBQ-0041: REVISE — Dependencies are correct, but the prerequisite note supplies the complete order; ADVPF2-02.  
PBQ-0048: REVISE — Approval and mapping corrected, but extraction before receipt and closure before removal each score 2.7857/3; ADVPF2-01.  
PBQ-0051: ACCEPT — Both protected-copy answers satisfy the qualified requirement; new `Q3=snap` scores 3/4.  
PBQ-0054: ACCEPT — Hierarchy correction and playbook/procedure decision are sound; omitting `doc03` scores 3.3333/4.  
PBQ-0067: ACCEPT — Destination restrictions, proxy policy and mappings resolve the findings; new forbidden DNS rule scores 3/6 with mapped misses.  
PBQ-0068: ACCEPT — PSK qualification and overlapping partition/volume answers are sound; new `K1=ssh_tunnel` scores 3/4.  
PBQ-0069: REVISE — Decommissioning dependencies are correct, but the prerequisite note supplies the complete order; ADVPF2-02.  
PBQ-0077: ACCEPT — Residency and hash/token qualifications corrected; new `Q5=encryption` scores 4.4444/5.  
PBQ-0080: ACCEPT — PaaS and suitable serverless platforms both qualify; new `W4=paas` scores 4.4444/5.

**ADVPF2-01 — high — OPEN: Mandatory input and completion dependencies remain unenforced**

Files below are under `docs/completion/pbq-fixes/staged/`. Paths are within each file’s `pbq` record.

Every supplied prerequisite-violation probe now scores zero, but additional impossible sequences still receive substantial partial credit. These are dependencies on an existing input or completed result.

Own `pbq.grade` probes, with other tasks answered correctly:

| File/task | Submitted order | Missing dependency | Partial score |
|---|---|---|---:|
| PBQ-0020.json / T3 | `S2,S1,S3,S4,S5` | Identify the reported finding before confirming it | 2.4/3 |
| PBQ-0024.json / T1 | `S2,S1,S3,S4,S5,S6,S7` | Record the original scene before collection changes it | 2.7143/3 |
| PBQ-0024.json / T1 | `S1,S2,S3,S4,S5,S7,S6` | Establish analysis findings before reporting them | 2.7143/3 |
| PBQ-0037.json / T1 | `o1,o2,o3,o5,o4,o6` | Complete deployment before validating remediation across affected systems | 2.6/3 |
| PBQ-0038.json / T2 | `s2,s3,s1,s4,s5,s6` | Submit the request before CAB approves it | 2.2/3 |
| PBQ-0048.json / T1 | `o2,o1,o3,o4,o5,approve,o6,o7` | Receive the report/message before extracting its indicators | 2.7857/3 |
| PBQ-0048.json / T1 | `o1,o2,o3,o4,o5,approve,o7,o6` | Complete removal before reporting its outcome and closing the ticket | 2.7857/3 |

Strict mode scores zero for these responses; that does not correct the partial-credit over-credit.

Source: the task labels, explanations and disclosed workflows. Forensic scene documentation before touching the system, and reporting results produced by analysis, are supported by [NIST SP 800-86, §§3.1.2 and 3.4](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-86.pdf). Change submission and post-implementation verification follow [NIST SP 800-128, §3.3](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-128.pdf).

Exact additions to `pbq.tasks[Tn].must_precede`, preserving existing pairs:

| File/task | Add |
|---|---|
| PBQ-0020.json / T3 | `[["S1","S2"]]` |
| PBQ-0024.json / T1 | `[["S1","S2"],["S6","S7"]]` |
| PBQ-0037.json / T1 | `[["o4","o5"]]` |
| PBQ-0038.json / T2 | `[["s1","s3"]]` |
| PBQ-0048.json / T1 | `[["o1","o2"],["o6","o7"]]` |

In-memory additions validate, preserve full reference marks, and zero the demonstrated violations.

Exact proposed disclosure changes:

- **0020, replace `pbq.tasks[T3].prerequisite_rule`:**  
  “Required inputs must exist before a dependent action uses them. Confirm reported findings before making the approved change, and close a finding only with completed validation evidence. Breaking any mandatory dependency scores 0 for the task.”
- **0024, replace `pbq.tasks[T1].prerequisite_rule`:**  
  “Preserve and document the original scene before collection changes it. Preserve volatile evidence before actions that destroy it. Examine only acquired, integrity-verified copies, and report findings only after establishing them through analysis. Breaking any mandatory dependency scores 0 for the task.”
- **0037, append to `pbq.tasks[T1].prerequisite_rule`:**  
  “A rescan used to confirm rollout completion must follow deployment to all affected systems.”
- **0038, append to `pbq.tasks[T2].prerequisite_rule`:**  
  “CAB approval requires a submitted change request.”
- **0048, replace `pbq.tasks[T1].prerequisite_rule`:**  
  “Each action requires its input to exist. Apply the stated verdict and approval policies; approval must cover the actual search results. Complete the authorized mailbox changes before reporting their outcome and closing the ticket. Breaking any mandatory dependency scores 0 for the task.”

**ADVPF2-02 — medium — OPEN: Two prerequisite notes disclose the complete reference order**

Files and paths:

- `docs/completion/pbq-fixes/staged/PBQ-0041.json`, `pbq.tasks[T2].prerequisite_rule`.
- `docs/completion/pbq-fixes/staged/PBQ-0069.json`, `pbq.tasks[T3].prerequisite_rule`.

0041’s note narrates all six actions in reference order: eradicate, confirm, restore, verify, reconnect, monitor. 0069’s note likewise narrates approval, copy, disconnect, sanitize, certificate, register closure. Both notes survive `public_view` and appear before submission.

Own probe: translating each visible note directly into item IDs yields:

```text
0041 T2: r1,r2,r3,r4,r5,r6 -> strict 3/3
0069 T3: s1,s2,s3,s4,s5,s6 -> strict 3/3
```

The declarations themselves are justified. Exhaustive permutation checks leave exactly one valid order for each, consistent with their stated policies. The defect is the additional answer narration, contrary to the requested prerequisite-disclosure criterion.

Source: the staged records, `pbq.public_view`, and the CLI/web prerequisite rendering.

Exact proposed replacements:

- **0041:**  
  “Each action requires its input and system state to exist. Completed work must be verified before dependent recovery work proceeds. Apply the task’s isolation and production-return requirements. Breaking any mandatory dependency scores 0 for the task.”
- **0069:**  
  “Apply the decommissioning standard and the input requirements of each action. Approval is required for decommissioning work, and destructive work must preserve retained data. An action cannot use evidence that has not yet been produced. Breaking any mandatory dependency scores 0 for the task.”

ADVPF-02/03/04/05/07/08 are resolved. Both proposed subitem maps pass `validate_subitem_map`; 0048’s approval maps appropriately to guard rails, and all 36 new 0067 flows have appropriate firewall/service mappings, including DNS filtering where relevant. Prepending `allow resolver vendor_cloud dns` now produces a false F73 result and misses for **4.5-C02, 4.5-C04 and 4.5-C19**. The proxy exception and application policy also resolve the prior DoH premise. [RFC 8484](https://www.rfc-editor.org/rfc/rfc8484.html)

The ADVPF-06 decisions are sound: equivalent configuration values, protected tape/object copies, playbook/procedure, partition/volume encryption, and PaaS/serverless merit acceptance. All retained alternatives independently earn full strict credit. Supporting primary documentation includes [AWS Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html), [Microsoft volume encryption](https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/), and [Cloud Run OS/runtime updates](https://docs.cloud.google.com/run/docs/configuring/services/automatic-base-image-updates).

Engine verification: **26 targeted tests passed; 102 declared-pair reversal checks scored zero; 3,342 odd-input grading/subitem calls produced no crash.** Unrelated host-firewall rows fail `required_endpoint`; wildcard host access still encounters normal security checks. Extra-allow enumeration and 91 wildcard-widening probes across 0067/0065 found no unintended full-credit bypass. No over-strict declared prerequisite was established.

Summary: **20 files — 13 ACCEPT, 7 REVISE, 0 REJECT. 2 OPEN findings — 0 critical, 1 high, 1 medium, 0 low.**

**Overall verdict: FAIL**