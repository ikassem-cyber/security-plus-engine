Snapshot audited: **snap-advvv3-20261112**—correction: **snap-advv3-20261112**. All **1,714 manifest entries match**. Advisory review only; no audit-cycle budget consumed. No files or Git state were modified; `data/user/` was not accessed.

**ADV3-01 — medium — OPEN: Q4557 still assumes TCP 389 permits unprotected LDAP**

Location: `docs/completion/content-fixes/batch-v2-2026-11-12.json`, Q4557 `after`, lines 191–202.

Evidence: The unchanged stem establishes migration to LDAPS and an unused TCP 389 listener. The revised rationale nevertheless asserts that “the 389 listener still accepts plain, unprotected LDAP.” Neither the stem nor the port number establishes that configuration.

Counterexample: All clients now use LDAPS on 636, while the unused 389 listener requires protection and rejects unprotected binds. This satisfies the stem, but option 2’s claim that leaving it open permits unencrypted LDAP is false. Closing it still reduces exposed services. Servers can require confidentiality protection, and TCP 389 supports StartTLS. [RFC 4513 §§6.1, 6.3.3](https://www.rfc-editor.org/rfc/rfc4513.html#section-6.3.3), [Microsoft AD protocol specification](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-adts/8e73932f-70cf-46d6-88b1-8d9f86235e81).

**Reachability:** Approving and applying this staged record retains an unsupported premise in the keyed answer and its rationale.

Specify in the stem that the listener permits unencrypted binds, or revise the keyed option around closing an unnecessary service. Either stem/option correction becomes a **graded change**, requiring the corresponding invalidation decision.

| Previous finding | Verdict | Evidence |
|---|---|---|
| ADV2-01 | **VERIFIED-FIXED** | Attempts are recorded before writes; recovery continues after restore failures; ledger restoration is last; failed restores raise `IncompleteRecovery`. |
| ADV2-02 | **VERIFIED-FIXED** | Microseconds survive serialization. Ledger position resolves identical timestamps, including legacy whole-second ties. |
| ADV2-03 | **VERIFIED-FIXED** | Both formerly surviving mutants now fail the expanded tests. |

My independent ADV2-01 reproduction used an in-memory ledger and two content files. It failed bank2’s write, then bank1’s restoration. Exact output:

```text
rollback_failure: IncompleteRecovery: commit failed and these files could not be restored: /tmp/adv3-bank1.json: OSError: bank1 rollback failed
write_order= ['adv3-ledger.json', 'adv3-bank1.json', 'adv3-bank2.json', 'adv3-bank2.json restore', 'adv3-bank1.json restore', 'adv3-ledger.json restore']
banks_restored= [False, True] ledger_rows= 0
```

The second reproduction persisted the ledger and immediately raised `KeyboardInterrupt`:

```text
post_replace_interrupt: KeyboardInterrupt: after ledger replace
write_order= ['adv3-ledger.json', 'adv3-ledger.json restore']
banks_restored= [True, True] ledger_rows= 0
```

An ordinary last-write failure restored all files. A `KeyboardInterrupt` during restoration also produced `IncompleteRecovery` while allowing the remaining restorations.

My ADV2-02 reproduction exercised completed `A → B → A` reverts and unapplied `B → C` transitions with B remaining live:

```text
microsecond rows: revert_errors=0 unapplied_errors=2
identical timestamps: revert_errors=0 unapplied_errors=2
legacy whole-second ties: revert_errors=0 unapplied_errors=2
```

The two expected errors identify the graded and display orphan targets. Current live-bank integrity returned `[]`.

I found no additional verdict-changing ambiguity from ordering same-instant revision rows. `record_version` uses Python’s stable ascending sort, preserving ledger order for ties. An independent tied `A → B → C` probe correctly recovered A for a legacy answer preceding both transitions:

```text
same-instant legacy answer before A->B->C: recovered_A= True class= superseded
```

The native test run could not create temporary directories under the read-only sandbox. I reran the unchanged tests using an in-memory filesystem and compiled each mutation independently in memory:

```text
baseline (in-memory filesystem): tests=33 failures=0 errors=0
rollback ledger only: tests=33 failures=3 errors=0
PBQ content first: tests=33 failures=1 errors=0
```

“Rollback ledger only” fails two `CommitRecoveryTests` cases and the PBQ recovery test. “PBQ content first” fails `test_replacement_writes_the_ledger_first_and_restores_everything_on_failure`. These establish control-flow coverage; filesystem durability was not tested.

All five staged `before` records exactly match live content. Rendering each in its live file’s existing format also produced byte-identical record text.

| id | ACCEPT/REVISE | note |
|---|---|---|
| Q1883 | **ACCEPT** | Corrects private-cloud ownership. Key 2 remains the best supported answer; other reasons remain consistent. Display-only: records `false`. |
| Q3568 | **ACCEPT** | Removes the unsupported claim that office generators cannot support remote users. Key 2 remains unique. Display-only: records `false`. |
| Q4557 | **REVISE** | ADV3-01: the stem still does not establish an unprotected listener. Current staged display-only change records `false` correctly. |
| Q6316 | **ACCEPT** | Correctly separates bypassing SAML authentication from SCIM account deactivation. Key, option reasons and selection explanation agree. Display-only: records `false`. |
| Q6514 | **ACCEPT** | Guest-escape description establishes contractors’ access path and host impact. Key 3 is uniquely supported. Graded: defaults to `true`. |

The NIST source supports Q1883’s private-cloud correction. Q6316’s sources support disabling the mapped application account; its added verification of every sign-in route appropriately accounts for implementation differences. [NIST private-cloud definition](https://csrc.nist.gov/glossary/term/private_cloud), [RFC 7643 §4.1.1](https://www.rfc-editor.org/rfc/rfc7643.html#section-4.1.1), [Microsoft deprovisioning documentation](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/how-provisioning-works#deprovisioning).

For Q6514, the added sentence makes exploit-path reasoning substantially easier, but does not itself answer the business-priority comparison. I do not judge it a material answer cue: it supplies the premise previously missing. Option 1’s network-access statement remains true, but no longer justifies prioritizing B over an accessible host-compromise flaw threatening payment VMs when B’s outage is accepted. The explanation now correctly distinguishes the vulnerability description from what `S:C` establishes. [FIRST CVSS v3.1 specification](https://www.first.org/cvss/v3.1/specification-document#2-2-Scope-S).

Scope A passes. Scope B has **four ACCEPT, one REVISE**, with **one medium content finding** and no new code defect identified.

**Overall verdict: FAIL**