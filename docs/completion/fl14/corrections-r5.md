# FL-14 correction cycle r5: dispositions for the re-review advisory-fl14r4-20261115 (2026-11-15)

**Status of every item: FIXED BY THE IMPLEMENTER, NOT CLOSED** until an independent re-review confirms it. All ten
modules stay `agent_draft` (AI-written, not independently reviewed, not human-verified).

Root causes named by the reviewer and how r5 addresses them:
1. *Corrections that leave conflicting definitions or revision aids* → the four definitions the reviewer named are now
   corrected (owner-authorised), and every field of the affected concepts was checked for the same claim (examples,
   misconceptions, exam cues, comparisons, summaries, exercise prompts).
2. *Generalising one implementation into the whole concept* → tokenization now distinguishes reversible (vault or
   cryptographic) from irreversible tokens everywhere it is defined or summarised; passive/tap devices "cannot drop
   packets themselves" but "can trigger indirect responses" everywhere.
3. *Checks that cover selected cases, not the full invariant* → the tool now holds one exclusive OS lock for the whole
   transaction, verifies hashes of every backup and every restored or committed file, validates every ledger row,
   nested record, identity and the complete per-objective hash chain, and derives key changes and review notes from
   the actual before/after diff.

| Finding | Sev. | Disposition | Changes | Source | Regression check (fails on r4 `92828b9`, passes now) |
|---|---|---|---|---|---|
| ADVFL14S-01 | med (a) | fixed (**2 definition changes**) | 3.2-C09 and 3.2-C10 definitions; C09 explanation ("only observes"), two examples, misconception, exam cue; C10 exam cue; "IDS vs IPS" comparison point; summary item; 3.2-EX01 item 2 prompt (key unchanged) | NIST SP 800-94 §4.3.3–4.3.4 | `test_s01_…` |
| ADVFL14S-02 | med (c) | fixed (**definition change**) | 3.3-C01 definition: law, regulation or binding industry requirements (explanation, cue, summary and exercise already aligned in r3/r4) | PCI SSC FAQ 1004 | `test_s02_…` |
| ADVFL14S-03 | med (a) | fixed (**definition change**) | 3.3-C22 definition (reversible vs irreversible; vault or cryptographic key); explanation ("random substitute"; irreversible tokens added); both misconceptions (the r4 "not an encrypted copy" regression replaced); exam cue; comparison point; related 3.3-C21 masking sentence ("unlike tokenization" → "unlike encryption or reversible tokenization") | PCI SSC Tokenization Product Security Guidelines | `test_s03_…` |
| ADVFL14S-04 | med (b) | fixed | `_transaction_lock`: exclusive non-blocking `fcntl.flock` on `apply_lesson_depth.lock`, acquired before the journal check and ledger read and held through cleanup, for every `apply()` and `recover()`; a competing process is refused before reading or writing anything | POSIX advisory locking | `test_s04_…` (real competing processes: second apply and a recover both refused while the first holds the lock; afterwards both writes recorded and the ledger validates) |
| ADVFL14S-05 | med (b) | fixed | rollback no longer depends on a post-replacement flag: under the lock, a ledger absent before the batch is removed, otherwise restored from its verified backup; every backup is hash-checked before and every restored file after; recovery of a committed journal verifies the committed hashes before cleaning up; any mismatch raises and keeps all recovery material | Python signal-handler semantics (cited by the review) | `test_s05_…` (interrupt right after ledger replacement, with/without a prior ledger, in-process abort and crash + recover; tampered backup; altered committed file) |
| ADVFL14S-06 | med (b) | fixed | ledger rows: objective must be an FL-14 objective, file must be that objective's module, nested definition records must have exactly the eight fields, matching identity and an authorised (concept, finding) pair, original ≠ replacement; complete per-objective hash chain; production ledger (40 rows) validates | tool contract | `test_s06_…` |
| ADVFL14S-07 | low (b) | fixed | key changes computed from the actual diff; declarations must be nonempty text and match exactly (no undeclared, phantom or null); review notes derived entirely from the actual diff; **dated correction** of all ten inaccurate r3 notes and the 3.4 r2 note, originals preserved, addendum `review-note-corrections-20261115.{md,json}` and a correction entry in each module | staged inputs and committed module versions (`989429f` → `f03bcdb`) | `test_s07_…` (tool) and `test_s07_inaccurate_earlier_notes_…` (records) |

**Definition changes (4, owner-authorised).** Eight-field records: `definition-changes-r5.json` (also in the
`applied.json` rows). With r4 there are now six changed definitions in total; the definitions-lock test checks that
every other definition still equals its pre-FL-14 text.

**Answer keys.** No graded question-bank key and no exercise key changed in r5 (checked against `92828b9`).
