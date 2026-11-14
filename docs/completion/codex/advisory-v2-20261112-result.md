Snapshot audited: **snap-advv2-20261112**. All **1,698 manifest entries match**. This is an advisory review, outside the 18-cycle budget. No files or Git state were modified; `data/user/` was not read.

Persistence probes used in-memory files at `/tmp` paths with `PYTHONPATH=src` and `PYTHONDONTWRITEBYTECODE=1`. Real filesystem durability was not tested.

**ADV2-01 — high — OPEN: Recovery failures can still leave invalidating orphan rows**

Locations: `src/security_plus_engine/content_versions.py:234–242`; callers `tools/apply_revisions.py:121`, `tools/replace_pbq.py:97`.

Ordinary single-write failures now roll back correctly. However:

- The first rollback exception stops recovery, including restoration of the ledger.
- A write interrupted after replacement but before `done.append(path)` is omitted from recovery.

Own reproduction: initialize an in-memory ledger and two bank files; commit ledger → bank1 → bank2. Inject `OSError("bank2 write failed")` on bank2, then `OSError("bank1 rollback failed")` while restoring bank1. The ledger directory remains writable.

Exact output:

```text
rollback_failure: OSError: bank1 rollback failed
write_order= ['ledger.json', 'bank1.json', 'bank2.json', 'bank1.json restore']
bank2_unchanged= True ledger_rows= 1 current_class= superseded
```

Thus an ordinary exception during recovery prevents even attempting ledger restoration, leaving unchanged bank2 content explicitly superseded.

A second reproduction lets the mocked atomic writer persist the ledger and then raise `KeyboardInterrupt("after ledger replace")`. Because `done` is still empty:

```text
post_replace_interrupt: KeyboardInterrupt: after ledger replace
bank1= old1 ledger_rows= 1
```

Recovery needs to account for potentially completed replacements and preserve/report incomplete recovery without abandoning remaining restoration attempts.

Reachability: filesystem failures during a multi-file MCQ/PBQ rollback; or Ctrl-C after a replacement has completed. Neither requires a hard crash.

**ADV2-02 — medium — OPEN: Same-second revisions defeat the orphan check**

Locations: `src/security_plus_engine/content_versions.py:129`, `src/security_plus_engine/evidence.py:230`.

Rows serialize timestamps to whole seconds. `max(rows, key=revised_at)` selects the **first** row when timestamps tie, although subsequent rows document later transitions.

Own reproduction:

```python
T = datetime(2026, 11, 12, 12, tzinfo=timezone.utc)
q = dict(question_id="Q9", prompt="A", options=["a", "b", "c", "d"],
         correct_answer=2, explanation="why")
b, c = dict(q, prompt="B"), dict(q, prompt="C")

def revisions(target):
    rows = [
        cv.change_row("mcq", q, b, tool="probe", reason="first",
                      at=T + timedelta(milliseconds=100)),
        cv.change_row("mcq", b, target, tool="probe", reason="second",
                      at=T + timedelta(milliseconds=900)),
    ]
    return rows, {"Q9": [
        dict(r, revised_at=e.utc_time(r["revised_at"])) for r in rows
    ]}
```

I checked both a completed `A → B → A` revert and an unapplied second transition `B → C`, with B still live.

Exact output:

```text
stored timestamps= ['2026-11-12T12:00:00+00:00', '2026-11-12T12:00:00+00:00']
completed A->B->A: integrity_errors= 2
A->B committed; B->C orphan: integrity= []
unchanged current B= superseded
```

The check therefore produces false positives on legitimate reverts and misses actual orphan rows. A revert with distinct whole-second timestamps produced zero integrity errors. The live bank/ledger also produced zero errors.

Reachability: two revisions of one item within a second, including programmatic corrections/reverts. The false negative additionally requires an unapplied final transition.

**ADV2-03 — medium — OPEN: Plausible ordering and rollback regressions still pass**

Locations: `tests/test_content_versions.py:220`, `:226`, `:249`.

The new tests detect shared-writer ordering regressions, missing orphan detection, and both PBQ compatibility regressions. They still lack multi-file recovery and PBQ failure-ordering coverage.

Own mutation reproduction: compile each mutant independently in memory and run all tests from `test_content_versions`, `test_apply_revisions`, and `test_new_pbqs.ReplaceTests`.

Two surviving mutations were:

```python
# content_versions.commit: restore only the ledger
for path in reversed(done[:1]):
```

```python
# replace_pbq.replace: content first, ledger last
content_versions.commit(
    None, None,
    {live_file: live_text, subskills_path: sub_text, manifest: log_text})
content_versions.commit(ledger, ledger_text, {})
```

Exact output:

```text
baseline: tests=27 failures=0 errors=0
ordering mutation installed= True
shared content first: tests=27 failures=1 errors=0
rollback ledger only: tests=27 failures=0 errors=0
PBQ content first: tests=27 failures=0 errors=0
no orphan check: tests=27 failures=1 errors=0
PBQ canonical-only invalidation: tests=27 failures=1 errors=0
PBQ permits noninvalidating: tests=27 failures=1 errors=0
```

Reachability: a maintenance refactor that simplifies rollback or rearranges PBQ writes. Both surviving mutants violate the intended transaction guarantees.

| Previous finding | Verdict | Evidence |
|---|---|---|
| ADV-01 | **PARTIAL** | Ordinary rollback works; recovery and orphan-check gaps remain in ADV2-01/02. |
| ADV-02 | **VERIFIED-FIXED** | Canonical, round-9 and legacy whole-record PBQ fingerprints all become `superseded`. |
| ADV-03 | **VERIFIED-FIXED** | Non-invalidating PBQ revisions raise `ValueError`. |
| ADV-04 | **VERIFIED-FIXED** | Both stale PBQ generators and `seed_content_revisions` are retired; no additional unclassified live-item/ledger writer was found. |
| ADV-05 | **PARTIAL** | Important new mutants are detected, but the two regressions above survive. |
| ADV-06 | **VERIFIED-FIXED** | Q3110’s live wording correctly separates establishing StartTLS from enforcing protection. |

`revision_key_preserved`’s skip is safe for the **present ledger**: its six tool-tagged rows all come from `apply_revisions`, contain the computed key fields, and match their source transitions. The `tool` field itself is not an authenticity check.

The cycle-14 reproductions are **VERIFIED-FIXED**. Exact outputs from my rerun:

```text
control owner None evidence revealed_repeat first prior_exposure advanced emerging
bad_fp owner None evidence revealed_repeat first prior_exposure advanced emerging
bad_session owner None evidence revealed_repeat first prior_exposure advanced emerging
item None accepted ['O'] rejected ['inconsistent_record', 'malformed_field'] target inconsistent_record advanced emerging
item [] accepted ['O'] rejected ['inconsistent_record', 'malformed_field'] target inconsistent_record advanced emerging
item '' accepted ['O'] rejected ['inconsistent_record', 'malformed_field'] target inconsistent_record advanced emerging
item 7 accepted ['O'] rejected ['inconsistent_record', 'malformed_field'] target inconsistent_record advanced emerging
```

Honest own reveals, own open showings, legacy answers without `attempt_id`, and mock sitting tags retained `None` blockers for all three uses: `status`, `evidence`, and `first_attempt`. Tagged exposure maps without records retained their documented behavior:

```text
no_records map: previous= None between= False
```

Comparing reconstructed pre-slice behavior with current behavior across the 15 registered consumers:

```text
honest_corpus consumers= 15 changed= [] errors= []
legacy consumers= 15 changed= [] errors= []
production_mock consumers= 15 changed= [] errors= []
```

CLI labelling is correctly isolated. Dispatch probes produced:

```text
CLI labels ON= ['progress', 'plan', 'tracker', 'readiness', 'adaptive_session', 'review', 'adaptive']
CLI labels OFF= [] dispatch_return_values_equal= True
Study Release ON/OFF: consumers= 15 changed= [] errors= []
```

All 13 pure Study Release tests passed. The only `study_release` attribute used by `main.py` is `cli_banner`; no calculation reads the setting.

`loaded_view` agrees with the loaded bank for every current MCQ’s graded and display fingerprints. All **213** live MCQ files match the exact-format detector; none uses its fallback. The targeted content/ownership suite passed **32 tests, zero failures/errors**.

All six corrections—Q6822, Q1388, Q3780, Q2425, Q3110 and Q3352—equal their staged `after` records. Exactly six `apply_revisions` ledger rows exist, one per item, with no mismatch in transition fingerprints, keys, invalidation decisions or reasons. Q3110’s key remains uniquely correct; its revised StartTLS rationale agrees with [RFC 4513 §3.1.1](https://www.rfc-editor.org/rfc/rfc4513.html#section-3.1.1).

**Q0002 verdict: ACCEPT.**

At `src/security_plus_engine/data/questions/domain_1.json:3`, option **2, Least privilege**, is uniquely correct and agrees with [NIST’s definition](https://csrc.nist.gov/glossary/term/least_privilege).

Every option reason is accurate:

- Separation of duties divides responsibilities without itself minimizing each permission.
- Least privilege limits permissions to task or role needs.
- Non-repudiation provides evidence of actions/origin rather than allocating permissions.
- Open access does not impose the required permission limitation.

The explanation is accurate. Concept **1.2-C06 Authorization** is a defensible fit: the curriculum explicitly teaches least privilege under that concept, alongside permissions and access decisions. SY0-701 also explicitly lists least privilege under 4.6 and authorization under 1.2. [CompTIA objectives, version 5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf)

“Open access” is an easy distractor, but there is no material answer-length, grammar or wording giveaway beyond the intended foundational definition. Missing `content_review` metadata does not make the content incorrect; this read-only review adds no metadata.

Most prior fixes and both ownership repairs hold. Three findings remain open: incomplete recovery, ambiguous revision ordering, and regression-test gaps.

**Overall verdict: FAIL**