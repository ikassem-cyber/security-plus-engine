# Evidence-subsystem refactor: design (DESIGN PHASE ONLY)

Date: 2026-11-11. Author: a fresh, independent Claude architect (AI agent). This is not SME, human or Codex
verification. Scope: the owner approved the **design phase only** ("OWNER APPROVAL — 2026-11-11" in
`docs/completion/resume-checkpoint.md`). Nothing here is implemented, and nothing here decides an owner question.

**How this was produced.**
- Read-only on `src/`, `tests/`, `tools/` and data. `data/user/` was never read. No git writes, network, installs or
  paid APIs.
- Only this file and `policy-brief.md` (same folder) were written in the repository.
- Probes ran from a fresh `mktemp -d` cwd under
  `/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/design/`
  with `PYTHONPATH=<repo>/src[:<repo>]`, `PYTHONDONTWRITEBYTECODE=1` and `SPE_DATA_DIR` inside that cwd. Every run
  ended with `[cwd files: 0]`. The probe scripts are in `.../scratchpad/design/probes/` (not committed).
- The evidence code in the working tree is byte-identical to snapshot `snap-c14-20261111` (`cmp` of evidence,
  mastery, readiness, learning, mock_exam, pbq, test_sessions, web_service, reveal_gate, history, progress,
  readiness_tracker and `tools/replace_pbq.py`: all "same"). So Codex cycle 14 and MODES13 audited the code this
  design starts from. `web_app.py` was not compared: another agent is editing it for the Study Release.

**Labels.** **CONFIRMED** = file:line or probe output. **HYPOTHESIS** = unproven; each says what would settle it.
Earlier documents (investigations, spec, audit reports) were treated as claims to check. Where I re-checked one, the
label says how.

---

## 0. The short version (plain English)

**What keeps going wrong.** The app saves your study history as plain JSON lists: answers, PBQ attempts, mock exams
and "the app showed you this question" rows. Every feature that reads history (mastery, review schedule, readiness,
progress, the tracker, the planner, adaptive selection) used to read those raw lists for itself. Each feature decided
on its own which rows to trust and how to interpret them. Fourteen audit rounds kept finding the same kind of bug: one
feature trusted a row another feature rejected, or two features computed "the same" fact differently. Each repair
fixed the reported example and moved the problem to the next place that still read raw rows. Round 14 centralised
answers and PBQ rows, and cycle 14 duly found the remaining problems in mock records and question showings, which
were still raw. Separately, the tools that edit questions never record that they changed a question, so old answers
can be graded against new content (MODES13-01).

**What this design proposes.** Read the history files in exactly one place. That place turns every row into a typed,
frozen "event" object (an answer, a showing, a PBQ response, a mock sitting) or puts it on a rejected list with a
reason. Every feature then works only from those events and cannot see raw rows. Every tool that edits a question must
record a "content version" row, and a test fails if one does not. Tests are written first, from the specification,
and every rule that can reject a record must also have a test proving that honest records pass it.

**What it does not do.** It does not change your history files (they stay the source of truth), it does not decide
B-27/B-28, C2, C9 or Option B (see `policy-brief.md`), and it does not touch the Study Release pages' behaviour.

---

## 1. Root causes of the recurring audit failures (cycles 9–14, MODES9–13)

### 1.1 Synthesis of the three investigations, re-checked against the current code

The three investigations (`mastery-repair/architecture-investigation.md` RC-1..9, `root-cause-investigation-2.md`
RX-1..7, `root-cause-investigation-3.md` R3-1..8) describe one underlying problem from three distances. I group them
into six root causes and say for each whether it still holds on the current tree.

**RC-α. There is no typed boundary between "bytes on disk" and "facts the engine believes".** (RC-4, RX-1, RX-2,
R3-1, R3-2.)
- Records are `dict`s. Validity is a set of checks, and each consumer decided which checks it applied.
- Round 14 built one ingest step, `evidence.accept_rows` (`evidence.py:404-466`), but only for **study and PBQ rows**.
  CONFIRMED by code:
  - the typed field table `RECORD_FIELD_TYPES` (`evidence.py:849-860`) has entries for `"mcq"` and `"pbq"` only. Mock
    records, mock items and ledger rows have no schema;
  - readiness still reads mock items as raw dicts and builds **pseudo answer records** from them
    (`readiness.py:483`: `pseudo = {"timestamp": sitting, ...}`; `:494`: `pseudo["answer"] = it["chosen"]`), then judges
    them with the ordinary answer rules (`ctx.judge(..., use="status")`, `readiness.py:495`);
  - `it.get("id") not in exposure.tainted` (`readiness.py:570`, `:575`) runs on the raw id.
- Still holds: CYC14-01 (an unanswered mock MCQ becomes a pseudo answer with `answer=None` and is rejected) and CYC14-03
  (a list-valued mock item id is used as a set key) are both at this boundary. CONFIRMED by probe `p1_cyc14.py`:
  `CYC14-01 skip True (99.0, False, ['item_inconsistent_record'])`.
- Around 180 raw field reads of history-shaped dicts remain outside `evidence.py` (grep for
  `.get("correct"|"confidence"|"answer"|"shown_at"|"timestamp"|"points"|"chosen")` and `["correct"|"points"|"chosen"]`;
  for example readiness 32, mastery 33, test_sessions 19, web_app 19). Some are writers, which is legitimate. CONFIRMED
  (count); which of them are consumers is HYPOTHESIS until the field-coverage scan in §2.4 is run.

**RC-β. One fact is computed in several places, with no single derivation.** (RC-3, RX-3, R3-3, R3-6.)
- "The latest earlier showing that is not this answer's own" exists as `previous_exposure` (`evidence.py:928-939`),
  `_other_between` (`:1478-1485`), `unit_previous_exposure` (`:1451`) and the ownership check `owner_of`
  (`:1194-1216`). `previous_exposure` and `_other_between` exclude a showing by its **tag** alone; only `owner_of`
  checks that the link is genuine. CONFIRMED by reading: `tag not in exclude` (`:935`, `:1485`) never calls
  `owner_of`. That is CYC14-02.
- Mock PBQ points: the writer (`mock_exam.pbq_points`) and the checker (`evidence.mock_pbq_problems`,
  `evidence.py:1996-2039`) now share the derivation (round 14 A1), but the checker only demands a native PBQ record
  when `points > 0` (`evidence.py:2024`: `"pbq_unverifiable" if _num(points) and points > 0 else None`). CONFIRMED by
  probe: `CYC14-05 zero native_present (90.6, True, []) native_missing (90.6, True, [])`.

**RC-γ. Rules are applied at different stages, so their order matters.** (R3-1, R3-4.)
- `accept_rows` rejects a row with a missing or non-string item id **before** it builds identity groups
  (`evidence.py:425-428`), so that row never joins the group of the attempt id it shares. CONFIRMED by probe:
  `CYC14-04 item None accepted ['O', 'A'] rejected ['malformed_field']` (the honest `A` that shares its attempt id
  with the broken row stays accepted).
- The general rule ("every row sharing an identity is in one group") was written in the spec; the code implemented
  the instance that was tested. This is R3-4, still holding.

**RC-δ. Content versions are not produced by the tools that change content.** (RX-5, R3-7, MODES13-01.)
- Which version of a question an old answer refers to is decided from `data/content_revisions.json`. The engine's
  version graph (`version_path` / `version_class` / `record_version`, `evidence.py:91-193`) is coherent **only if
  that ledger is complete**.
- No content-changing tool writes to it. CONFIRMED by grep of every bank-writing tool for `content_revisions`:
  `apply_batch_review, apply_c1_batch, apply_hard_review, apply_pbq0001_extension, apply_review_changes,
  apply_revisions, mr_install, relabel_difficulty, new_items, new_pbqs, replace_pbq`: 0 references each. Only
  `tools/seed_content_revisions.py` writes rows, after the fact, from batch documents, and only for revisions whose
  keyed option text or key index changed (`seed_content_revisions.py:5`, `:89-106`).
- The ledger has 30 rows and 0 PBQ rows; 8 PBQs were replaced live (`installed-pbqs.json` `replaced`: PBQ-0016,
  0042, 0004, 0005, 0006, 0008, 0045, 0058). CONFIRMED by probe.
- A legacy record without a fingerprint on an item with no revision row is treated as the **current** version
  (`evidence.py:185-186`: `if not later: return None, None`). CONFIRMED by probe `p2_legacy.py`:
  `PBQ-0058 revision rows 0 legacy placement (None, None)`.
- The content baseline was written after these edits, so the integrity check passes
  (`tools/content_baseline.py --check` → `baseline and revision ledger agree`, CONFIRMED). The check guards only
  changes made after the baseline.

**RC-ε. Tests were written from the implementation, mostly as rejection tests, with circular oracles.** (RC-7, RX-6,
R3-5.)
- Rejection rules had no "an honest production record passes this rule" counterpart until round 14. Every production
  false rejection so far (MODES12-01 high, MODES12-03, CYC14-01, MODES13-01's PBQ-0004/5/6/8) sat on a rule with no
  honest-acceptance test (investigation #3 §5.2, re-checked for CYC14-01: the registry lists mock rules, but no test
  drives an honest mock with an unanswered MCQ; HYPOTHESIS until the registry is re-read rule by rule).
- The neutrality oracle's reference is built from the production `accepted_*` decisions (Codex cycle 14, "an omitted
  acceptance rule can affect both sides and pass"), and P5 uses the production `owner_of`. An oracle that calls the
  code under test cannot find that code's omissions.
- The consumer registry (`tests/round14_support.py:160-178`) has 15 consumers but no mock-record type in its fuzz
  grammar. CYC14-03 was found by Codex on a fresh seed of the same fuzz generator, so the gap is the seed coverage of
  mock fields, not the registry (CONFIRMED from `cycle14-result.md`).

**RC-ζ. Undecided policy sits inside the evidence rules.** (RC-1, RX-7.)
- The family own-answer exemption (B-27/B-28) has no owner-approved definition. `EXEMPTION_RULE = "status_valid"`
  (`evidence.py:1191`) is an interim engineering rule. Any reviewer holding the written policy FA-03 ("every exposure
  reveals the key", `docs/adaptive-policy.md:46`) will find its edge. This is not a code defect; it is why an audit
  of the exemption can never come back clean until the owner rules.

### 1.2 Why the patch rounds did not converge

1. **Each round closed a boundary, and the next audit found the next open one.** The table in §1.3 shows the
   findings walking from boundary to boundary: raw answer rows (cycles 9–13), then identity (11–14), then ownership
   (10–14), then mock records (12–14), with content versions recurring throughout. Round 14 typed answers and PBQ
   rows; all five cycle-14 mediums are at boundaries round 14 did not type (mock items, same-item ownership helpers,
   the pre-group filter).
2. **Fail-closed rules without honest-acceptance tests turn into production false rejections.** Rounds 13 and 14 added
   rejection rules (correctly, per Q1/Q5). Each new rule that no honest-workflow test exercised rejected some honest
   artefact: MODES12-01 (every honest mock with an answered PBQ), CYC14-01 (every mock with an unanswered MCQ),
   MODES12-03 / MODES13-01 (honest old-version records).
3. **Instance fixes.** Repairs were accepted when "every probe fails on the pre-round copy" (engine-notes §21–§23).
   That pins the auditor's example, not the rule (R3-4). The general rules lived in the spec only.
4. **Redundant stored facts.** Round 11 added provenance fields to make links checkable; each redundant pair became a
   new contradiction the engine must detect (RX-3). The fix is to designate one canonical fact and derive the rest.
5. **Version information comes from outside the engine.** Content tools are not part of the "writer closure"
   (investigation #2 §5.2 defines W as page and CLI writers only). So no test or audit of the writers covered them,
   and the version graph's correctness rests on a ledger nobody is required to write.
6. **Unbounded audit standard until Q8** (RX-6). 13 of 23 Codex mediums in cycles 9–12 needed records no production
   writer makes. Q1/Q8 bounded this; findings since then are either production (CYC14-01, MODES13-01) or violate the
   G0 guarantee (crash, order dependence, credit), which Q8 says are never dismissed. So the remaining findings are
   real, not artefacts of the rubric.
7. **HYPOTHESIS: scope pressure per round.** Rounds 13 and 14 each carried owner decisions, documents and measurements
   alongside structural work (investigation #3 §4.2). Would confirm: the engine-notes show no design note weighing the
   lazy against the eager design.

### 1.3 Findings by cycle, category and boundary

Boundaries used below (where in the data flow the defect sits):
- **P** parse/validate of answer and PBQ rows;
- **I** identity across records (attempt id, same item and instant);
- **O** showing ownership, own-answer exemption, reveal kinds;
- **M** mock record and mock items versus native PBQ rows;
- **S** PBQ scores derived instead of re-graded from responses;
- **V** content version;
- **C** consumer re-derivation (previous exposure, schedule, support);
- **D** display, report or documentation.

| Cycle / review (snapshot) | Finding | Severity | Category tag | Boundary |
|---|---|---|---|---|
| Codex 9 (snap-c9-m7b) | CYC9-01 readiness drops malformed exposure records before strict parse | medium | RC-4 | P |
| | CYC9-02 future `shown_at` bypasses revealed-repeat | medium | RC-4 | P |
| | CYC9-03 contradictory PBQ scores pass | medium | RC-5 | S |
| | CYC9-04 any revision row exempts unknown fingerprint | medium | repair-induced | V |
| | CYC9-05 one dimension has one opportunity | medium | content gap | (content) |
| MODES9 (snap-c10) | MODES9-01 12 h expiry voids answered owner showings | high | RC-6 | O |
| | MODES9-02 family self-answer exemption defeated by reveal rows | low | RC-1/RC-7 | O |
| | MODES9-03 benchmark accepts scaled score; MODES9-04 scanner gaps | low | writer / guard | D |
| Codex 10 (snap-c10) | CYC10-01 readiness/mock freshness ignore family reveals | medium | RC-3 | M / C |
| | CYC10-02 (= MODES9-01) | medium | RC-6 | O |
| | CYC10-03 (= MODES9-02) honest showing blocks sibling | medium | RC-1 | O |
| | CYC10-04 PBQ impossible scores | medium | RC-5 | S |
| | CYC10-05 invalid sure-correct claims suppress family exposure | medium | RC-1 | O |
| | CYC10-06 PBQ fingerprint misses input grammar | medium | repair-induced | V |
| MODES10 (snap-c11) | MODES10-01 revealed-repeat mate answer keeps family key in view (= B-27) | medium | RC-1 + policy | O |
| | MODES10-02 scanner; MODES10-03 benchmark | low | guard / writer | D |
| Codex 11 (snap-c11) | CYC11-01 own showings disable delayed spacing | medium | RC-3 | C |
| | CYC11-02 forged/reused attempt ids | medium | RC-2/RC-8 | I |
| | CYC11-03 reveal exemptions lack provenance | medium | RC-1/RC-2 | O |
| | CYC11-04 partial PBQ score contradictions | medium | RC-5 | S |
| | CYC11-05 unknown-version misses counted | medium | RC-4 | P / V |
| | CYC11-06 rejected superseded misses erase support | medium | RC-4 | C |
| MODES11 (snap-c12) | MODES11-01 owned reveal exempt without time limit | medium | RC-1 | O |
| | MODES11-02 fixed-form immediate reveal unowned | low | RC-2 | O (writer) |
| Codex 12 (snap-c12) | CYC12-01 mock PBQ reconstruction bypasses regrade | medium | RC-5 | M |
| | CYC12-02 reveal ownership ignores version/session contradictions | medium | RC-2 | O |
| | CYC12-03 same-time conflicting payloads | medium | RC-2 | I |
| | CYC12-04 malformed MCQ misses count | medium | RC-4 | P |
| | CYC12-05 rejected answers erase support via schedule | medium | RC-4 | C |
| | CYC12-06 delayed-repeat bucket uses another previous exposure | low | RC-3 | C |
| MODES12 (snap-c13) | MODES12-01 honest mocks with answered PBQs rejected | **high** | R3-6 | M |
| | MODES12-02 Spaced Review feedback classed as results page | low | RC-6 / R3-8 | O |
| | MODES12-03 pre-revision answers classed inconsistent | low | R3-7 | V |
| Codex 13 (snap-c13) | CYC13-01 rejected rows reach consumers and crash | medium | RX-1 | P |
| | CYC13-02 schedule bypasses cross-record validation | medium | RX-2 | C |
| | CYC13-03 same item+time, different ids, order-dependent | medium | RX-1 | I |
| | CYC13-04 first-row-wins reveal metadata | medium | RX-3 | O |
| | CYC13-05 old revision row waives later unrecorded edits | medium | NEW | V |
| Codex 14 (snap-c14) | CYC14-01 honest mock with unanswered MCQ rejected (**production**) | medium | RX-1 | M |
| | CYC14-02 same-item exclusion ignores failed ownership | medium | R3-1 | O |
| | CYC14-03 list-valued mock item id crashes readiness/tracker | medium | R3-2 | M |
| | CYC14-04 early rejection bypasses identity closure | medium | R3-4 | I |
| | CYC14-05 answered zero-score mock PBQ without native row | medium | R3-6 | M |
| | CYC14-06 report totals disagree with JSON | low | NEW | D |
| MODES13 (snap-c14) | MODES13-01 content changes with no revision row (**production**) | medium | R3-7 / RX-5 | V |
| | MODES13-02 OQ-2 rejected count not on pages | low | R3-5 | D |

Sources: `codex/cycle9..14-classified.json` (ids, titles, severities), `architecture-investigation.md` §7 (classes for
cycles 9–11), `blocking-defects.md` B-23..B-34 and the checkpoint (RC/RX/R3 tags for cycles 12–14). The boundary
column is my classification (HYPOTHESIS in the sense that another reader could assign a few rows differently).

**Boundary counts (medium or high only):** O 12, M 6, V 5, P 6, I 4, C 5, S 3. Two observations:
- **O and V never went quiet.** Ownership has a finding in every cycle and review from MODES9 to cycle 14. Version has
  one in cycles 9, 10, 13, MODES12 and MODES13. Neither has ever had one canonical representation.
- **M is the newest raw boundary.** It appears from cycle 12 onward, as soon as mocks with native PBQ rows existed.
  After round 14 it holds three of the five cycle-14 mediums.

---

## 2. Target architecture: one validated evidence pipeline

### 2.1 Shape (plain English first)

```
  history files (never rewritten)                     content files + version ledger
  study_history.json, pbq_history.json,               questions/*.json, pbqs/*.json,
  mock_exam_history.json, exposure_ledger.json,       content_revisions.json (+ backfill),
  open session/sequential docs                         scenario_families.json
            │                                                    │
            ▼                                                    ▼
  ┌──────────────────────────────────────────────────────────────────────────┐
  │ ingest(raw, catalog, versions, now)   ONE parse/validate step, pure      │
  │   1. decode: each row → candidate of a known record type, or Rejection   │
  │   2. type-check every field (closed schema per record type)              │
  │   3. group by identity (attempt id, item+instant) BEFORE any rejection   │
  │   4. resolve version (ContentVersion graph), ownership, reveal kind      │
  │   5. derive every derived fact with its ONE function; compare to stored  │
  │   6. emit frozen events + rejections (raw kept, reason, rule id)         │
  └──────────────────────────────────────────────────────────────────────────┘
            │ EvidenceLedger (immutable, indexed, canonical order)
            ▼
  pure consumers (receive EvidenceLedger only; cannot import the file readers)
  mastery · review schedule · readiness (MCQ, PBQ, mock) · progress · tracker
  · planner / study plan · adaptive selection · spacing holds (selection only)
```

- **Raw history stays the source of truth.** The ledger is rebuilt from the files on every read, exactly as today
  (mastery "is recomputed from history on every read and no level is stored", policy note). Changing a rule never
  requires rewriting a learner file.
- **One place decides validity.** A rejected row becomes a `Rejection` (kept for diagnostics with its reason) and, if
  it names an item and a usable time, a `Showing` of kind `rejected_record`. Nothing else about it reaches a
  consumer.
- **Consumers get facts, not rows.** A consumer cannot ask "what does this row's `correct` field say?". It can only
  ask the ledger typed questions: "the accepted answers to item X", "the latest non-own showing of unit U before t".

### 2.2 Typed, immutable events (technical)

Standard library only: `dataclasses(frozen=True, slots=True)`, `enum.Enum`, `typing`. No new dependency.

| Event | Canonical fields (the facts) | Derived fields (computed in ingest by ONE function; a stored copy is checked, never trusted) |
|---|---|---|
| `ItemRef` | `kind` (MCQ / PBQ), `item_id: str` | — |
| `VersionRef` | `fingerprint: str \| None`, `placement` (RECORDED / LEGACY_TIMELINE / LEGACY_UNPLACED) | `version_class` (CURRENT / GRADABLE / SUPERSEDED / UNKNOWN) from the `ContentVersion` graph |
| `Answer` (MCQ) | `attempt_id`, `item`, `version`, `answer: int`, `confidence: Confidence`, `shown_at`, `answered_at`, `session: SessionRef`, `mode: Mode`, `interface`, `provisional`, `source: RowRef` | `correct` (answer vs the key **of the version answered**: current key, or `ContentVersion.key_index` of that version), `status: AnswerStatus` (OK / SUPERSEDED / PROVISIONAL / UNREVIEWED / RETIRED / GENERATED), `schedule_role`, `mastery_role` |
| `Showing` | `item`, `at`, `kind: ShowingKind` (SERVED_OPEN, UNANSWERED, REVEAL_IMMEDIATE, REVEAL_RESULTS, MOCK_SITTING, MOCK_REVIEW, REJECTED_RECORD, LEGACY_UNKNOWN), `sitting`, `version` | `owner: AttemptRef \| None` (resolved ONCE, in ingest; see §2.3 rule O) |
| `PBQResponse` | `attempt_id`, `item`, `version`, `responses` (frozen mapping), `confidence`, `shown_at`, `answered_at`, `mode`, `sitting` | `grade` (= `pbq.grade(version content, responses)`; stored `score`/`fraction`/`task_scores`/`item_results` checked against it), `subitem_results` |
| `LegacyPBQResult` | as `PBQResponse` but `responses` absent | marked `regradable=False`; its role is an owner-decided legacy rule (today: `legacy_derived`) |
| `MockSitting` | `started_at`, `submitted_at`, `form`, `items: tuple[MockItem, ...]`, `auto_submitted: bool`, `minutes_used` | `points`, `percent`, `by_domain`, `qualification` inputs |
| `MockItem` = `MockMCQ` \| `MockPBQ` | `MockMCQ(item, version, answered: bool, chosen: int \| None, confidence, answered_at)`; `MockPBQ(item, version, answered: bool, native: AttemptRef \| None)` | `MockMCQ.points` = 1 if `chosen` is the key of `version` else 0; `MockPBQ.points` = `mock_exam.pbq_points(weight, native.grade.fraction)` or 0 if unanswered |
| `ContentVersion` | `item`, `fingerprint`, `display_fingerprint`, `key_index`, `created_at`, `tool`, `reason` | edges (below) |
| `VersionEdge` | `item`, `from_fp`, `to_fp`, `revised_at`, `invalidates_prior_evidence`, `key_index_before`, `key_index_after`, `tool` | `key_preserved` = `key_index_before == key_index_after` and same keyed text |
| `Rejection` | `source: RowRef` (file, index, sha256 of the canonical row), `record_type`, `rule_id`, `reason`, `raw` (kept unchanged) | — |

Notes:
- An unanswered mock MCQ is `MockMCQ(answered=False, chosen=None)`. It is **not** an answer record and is never judged
  by answer rules. This removes CYC14-01 by construction: there is no pseudo-record to reject.
- A mock PBQ marked answered must name a native `PBQResponse`; a missing or rejected native makes the sitting's item
  `UNVERIFIABLE` whatever points the file claims (CYC14-05). Points are never read from the file except to compare.
- A mock item id is typed `str` at decode; a list id rejects the mock record with `malformed_field` (CYC14-03).
- `RowRef.sha256` makes rejections and diagnostics reproducible without copying learner content into reports.

### 2.3 Rules decided once, inside ingest

Each rule has an id, appears in one registry (`RULES`), and has both a rejection test and an honest-acceptance test
(§5).

- **Decode (D-rules).** Each record type has a closed schema: required fields, types, ranges, enums. Unknown fields
  are ignored. A row that matches no type is rejected `malformed_field`. A row that cannot be read never raises.
- **Identity (I-rules), group first, decide second.** All rows of one record type that share an attempt id, or an
  (item, instant), form one group, **including rows that fail decode for another reason** as long as they carry
  either key (fixes CYC14-04's ordering). A group with one canonical payload collapses to one event. A group with two
  payloads rejects every member `inconsistent_record`. Grouping is by union-find over canonical keys, so input order
  cannot matter.
- **Version (V-rules).** `VersionRef` is resolved from the `ContentVersion` graph (§3). A recorded fingerprint outside
  the graph is `unverified_version` (rejected, OQ-1). A legacy record is placed by the legacy rule (§3.3).
- **Derivation (X-rules).** Every derived field is computed by its one function (`correct` from the answered
  version's key; PBQ grade from responses; mock points from the item events). A stored copy that disagrees rejects
  the record (`inconsistent_record`, owner Q5). A stored "incorrect" whose answer is the key is rejected (owner
  decision).
- **Time (T-rules).** No aware timestamp → rejected (and a tainted showing if an item and some time are known);
  `shown_at` after `answered_at` or in the future relative to `now` → rejected.
- **Ownership (O-rule), one function.** A showing's owner is the attempt it names (`attempt_id` / `owner_attempt_id`,
  or the exact legacy `exposure_id` reference, owner Q6) **only if** that attempt is an accepted event on the same
  item, its identity group is not contradictory, and every recorded link fact (fingerprint, session) agrees. The
  owner is stored on the `Showing`. Every later question ("is this showing the answer's own?") reads `showing.owner`;
  no code compares tags (fixes CYC14-02).
- **Reveal kind (K-rule).** From the writer-declared `reveal_kind`, else the closed `LEDGER_CONTEXTS` table; unknown or
  contradictory → `LEGACY_UNKNOWN` (an unowned showing, never an exemption). Round 14 already does this
  (`evidence.py:1311-1355`); the refactor moves it into decode.
- **Mock (M-rules).** Applied to the typed `MockSitting`: short form, provenance, duration, answer times inside the
  sitting, freshness, staleness, the native-PBQ link. These are qualification rules, not record validity: a mock that
  fails one is a valid event that does not qualify, with a reason.

### 2.4 Invariants and how each is enforced

| # | Invariant (plain English) | Formal statement | Enforced by |
|---|---|---|---|
| I1 | **Totality.** No history file, however broken, crashes a page or a consumer. | For every JSON value v per file, `ingest(v)` returns a ledger or raises only `HistoryFormatError` (file-level: not a list). Every consumer on every ledger returns. | Type-space fuzz over **every** record type and field, including mock items and ledger rows (§5 INV-01). `ingest` wraps per-row decode; consumers receive only typed events, so a consumer cannot meet a malformed value. |
| I2 | **Neutrality of rejected rows.** A rejected row has exactly the effect of "the app showed you this question at that time" and nothing else. | For every H and every rejected row r: `consumers(H) == consumers(H − r + bare_showing(r))` (or `H − r` if r has no item or usable time), apart from registered diagnostic outputs. | Property test whose **reference is computed by the test generator**, not by the production accept decision (§5 INV-02): the mutation catalog labels each mutant valid/invalid from the spec. Plus a small independent reference decoder (about 200 lines, written from the spec by a different agent) for D-, I- and T-rules. |
| I3 | **Order independence.** Shuffling rows inside or across files never changes a result. | `consumers(H) == consumers(π(H))` for every permutation π. | Property test; ingest sorts events by a canonical key (time, then canonical payload hash); no "first wins" map exists (AST: no `setdefault`/`dict.get(..., first)` patterns inside ingest on identity or link maps — a reviewable list, not a perfect scan). |
| I4 | **Time invariance.** Asking later never changes the verdict about an old answer, except for the documented time effects (ageing to at_risk, future rows becoming present, retroactive revisions). | For events before t, verdicts at `now=t1` and `now=t2>t1` agree, minus the registered effects. | Existing P7 kept; extended to mock and PBQ events. |
| I5 | **Writer and reader share one schema.** | Every production writer builds its record from the same schema module the decoder uses, and `decode(encode(event)) == event`. | Writers call `schema.encode_answer(...)` etc.; a round-trip test per writer; the writer-closure test drives every writer (§5 HA) and asserts 0 rejections. |
| I6 | **Honest acceptance.** Nothing a production writer writes is ever rejected. | For every history in W (writer closure, including legacy writer versions from the frozen snapshots), `ledger.rejections == []`. | Workflow tests for every mode (§5 HA) and one honest-acceptance test per rule (§5 HR) with a registry meta-test that fails if a rule lacks one. |
| I7 | **Monotonicity of honest work.** Doing more honest work never turns a pass into a fail. | Adding an honest answer to an unanswered mock item, or answering a PBQ, never flips `qualifying` True→False for reasons other than score. | Property test over mock sittings (§5 MOCK-06). |
| I8 | **Single derivation.** Each derived fact has one function. | AST: `pbq_points`, `derive_correct`, `pbq.grade` are the only producers of their facts; consumers never recompute them. | AST scan + code review checklist. |
| I9 | **Version completeness.** Every content change has a version edge. | For every item, the baseline version reaches the current one by documented edges; every content tool writes an edge. | §3.4 tests. |

**How the typing is enforced mechanically.**
1. **Types.** Consumers' public functions keep their names and signatures (compatibility), but their first act is
   `ledger = evidence.ledger_for(...)` (or they receive one), and every internal helper is typed `EvidenceLedger`.
   Events are frozen; their constructors validate.
2. **AST scans** (stdlib `ast`, as the existing guards do):
   - only `evidence/ingest.py` and `evidence/schema.py` may construct event classes;
   - consumer modules (a registry: mastery, learning, readiness, readiness_tracker, progress, planner, study_plan,
     adaptive_session, coverage, the read paths of web_service and web_app) may not import `history.load_history`,
     `web_service.read_*`, `json`, or call `.get()`/subscript on names bound to history rows. Writers and pages are
     exempt for their write paths only, by an explicit allowlist with reasons;
   - no semantic string tests on contexts (`startswith`, `endswith`, `in` on context names) outside the decoder's
     closed tables.
3. **Property tests** (stdlib `random`, recorded seeds, at least 1,000 cases each, plus one fresh seed per run in CI
   notes): I1, I2, I3, I4, I7.
4. **Mutation sensitivity of the tests.** Deleting any one rule from `RULES` must make at least one test fail on the
   recorded seed. This proves the tests check rules, not only examples.

---

## 3. Explicit question-version tracking

### 3.1 The model

- **`ContentVersion` node** per item version: graded fingerprint (MCQ: stem, options, keyed text, key index,
  `evidence.py:41-51`; PBQ: learner-visible and graded content plus input order, `evidence.py:496-510`), display
  fingerprint, key index, created time, tool, reason.
- **`VersionEdge`** from one version to the next, with `revised_at`, `invalidates_prior_evidence`, key index before and
  after, and the tool that made the change. This is the existing `content_revisions.json` row shape (12 keys,
  CONFIRMED by probe: `batch, fingerprint_after, invalidated_fingerprints, invalidates_prior_evidence, judgement,
  key_index_after, key_preserved, previous_fingerprint, previous_key_index, question_id, reason, revised_at`) plus a
  `tool` field. Keep that file as the edge store; do not invent a second one.
- **Item history** = the path of edges from the item's first known version to its current version.
- **Version class** of an answer's version (unchanged from spec §18.1, which round 14 implemented): CURRENT, GRADABLE
  (all edges on the path are non-invalidating and key-preserving), SUPERSEDED (some edge invalidates or moves the
  key), UNKNOWN (not in the graph).

### 3.2 The writer rule and its enforcement

**Rule.** Every tool that writes question or PBQ content must, in the same atomic operation, append a `VersionEdge`
(or, for a new item, a root `ContentVersion` with no parent). The tool computes both fingerprints and both key indexes
itself, because it holds the old and the new content. `invalidates_prior_evidence` is set by the tool's caller
(reviewed decision) and defaults to **True** when graded content changes (conservative).

**Library.** One new function, e.g. `content_versions.record_change(kind, item_id, before, after, *, tool, reason,
invalidates=None, at=None)`, used by every tool. It refuses to write when `before` does not match the live content.

**Enforcement (tests, all content-only; no learner data):**
1. **VER-01 tool-run test.** A registry `CONTENT_TOOLS` lists every tool that writes content (currently 11:
   `replace_pbq, apply_revisions, apply_review_changes, apply_batch_review, apply_hard_review, apply_c1_batch,
   apply_pbq0001_extension, mr_install, new_items, new_pbqs, relabel_difficulty`). For each, the test runs the tool on
   a fixture bank in a temp dir and asserts one edge (or root) per changed item with correct fingerprints.
   **MODES13-01 is the first case: `tools/replace_pbq.py` (`replace_pbq.py:46-80`) writes the PBQ file, the subskills
   file and the install manifest, and no version row.** The test must fail on today's tree.
2. **VER-02 completeness of the registry.** An AST/grep test lists every `tools/*.py` that writes under
   `data/questions`, `data/pbqs` or the subskill and evidence-level files (by path constants: `PBQ_DIR`,
   `ALLOWED_ROOT`, `questions/`), and fails if one is not in `CONTENT_TOOLS`. Stale tools that must never run again
   (the CLAUDE.md note on `tools/pbq_source_*.py`) are listed as retired with a reason.
3. **VER-03 integrity at test time** (existing `revision_integrity`, kept): the committed baseline reaches the current
   content by documented edges, for graded and display chains. `tools/content_baseline.py` already refuses to write on
   failure (`content_baseline.py:27-31`, CONFIRMED).
4. **Metadata that is not content.** `relabel_difficulty` changes difficulty, which is not in either fingerprint
   (CONFIRMED for PBQs, `evidence.py:498-501`; for MCQs the fingerprint fields are prompt, options and key only). But
   difficulty and evidence levels can move an item between mastery dimensions (open decision D-1). HYPOTHESIS: such a
   change should write a separate `ClassificationEdge` (item, field, before, after) so mastery recomputation can
   explain itself. It must never void answer evidence. Owner decides whether to record it (§6).

### 3.3 Legacy records without a fingerprint

**Why it matters.** MCQ writers recorded no `content_fingerprint` before CX-3 (2026-11-08); PBQ Practice recorded none
before the m7-c8 snapshot (2026-11-09 18:05) (MODES13 §2, from the snapshot writer code; I did not re-derive the
dates). MODES13 counted 637 assessment-item versions in commit e2a0ca0 that are outside the current graph (87 with
different key text, 0 with a moved key index), and 8 live PBQ replacements. Every fingerprint-less record on one of
those items is today judged as the current version.

**Candidate rules** (the choice is the owner's; recommendation at the end):

| Rule | What a fingerprint-less record is judged as | Honest cost | Integrity risk |
|---|---|---|---|
| L-a (current) | the version current at its time per the ledger; no later edge → current | none when the ledger is complete | false current credit and false "contradiction" when it is not (MODES13-01) |
| L-b **timeline** | backfill the missing edges from the frozen snapshots and git history, then place by time as L-a | records on genuinely changed items become SUPERSEDED: they keep scheduling (OQ-1) but lose current mastery credit | low, if the backfill is correct |
| L-c era cutoff | if dated before the fingerprint era of its kind AND the item's content changed since that date (detected by comparing the earliest known content with current) → SUPERSEDED; else current | as L-b, but slightly wider (dates are proxies) | low; needs no exact edge times |
| L-d all legacy = practice only | every fingerprint-less record is SUPERSEDED-like (schedule, no mastery) | all early history loses mastery credit | lowest |
| L-e exclude unplaceable | as L-b, and a record whose version cannot be placed reliably is UNKNOWN (excluded from schedule and mastery), per OQ-1's last sentence | records in gaps of the version history | lowest of the placement rules |

**Backfill sources (content only):** the frozen snapshots `snap-m7-c8-20261109-1805` … `snap-c14-20261111` in the
scratchpad, and read-only `git show` of commits `e2a0ca0` and earlier. `docs/completion/installed-pbqs.json` names the
8 PBQ replacements; `installed-batches.json` and the revision batch documents name MCQ changes. Gaps (content before
the earliest snapshot and between commits) cannot be timed exactly; L-c covers them.

**Recommendation (HYPOTHESIS on effect size until the census runs):** L-b where the backfill can place the edge, L-e
where it cannot (OQ-1 says unvalidatable records are excluded), with L-c as the dating proxy for edges whose exact
time is unknown but whose before/after content is known. This is the only combination that satisfies all three owner
statements: "never regraded against the current key", "preserve the historical outcome", "if it cannot be validated
reliably, exclude it".

### 3.4 The read-only census of the owner's real history (designed, NOT run)

The effect of L-a…L-e on the owner's real history is unknown; this repository has never read `data/user`. Measuring it
needs the owner's explicit permission. The script below is a design; it must not exist or run until permitted.

**`tools/history_census.py` (proposed).**
- **Inputs.** `--data-dir PATH` (the owner points it at `data/user`), `--out PATH` (must be outside `data/user`;
  refused otherwise), `--rules L-a,L-b,L-c,L-d,L-e`.
- **Safety.**
  - Opens every file read-only (`open(..., "rb")`), records sha256 of every file before and after, and exits non-zero
    if any hash changes or any file is created in the data dir (directory listing compared before and after).
  - Copies nothing out except aggregate counts. No answers, no timestamps, no confidence values, no free text leave
    the process. Item ids appear only if `--item-ids` is passed (default off), because the owner may consider even
    which questions they missed private.
  - Sets `SPE_DATA_DIR` to an empty temp dir so no engine code path can write next to the real files; runs consumers
    in memory only. No network, no AI service.
- **Measurements** (each as counts, per record type):
  1. rows per file; rows accepted / rejected by the current tree's `accept_rows`, by reason (does the owner's real data
     contain any record the current tree rejects? This is the first check the release assessment says is missing);
  2. fingerprint presence by era (before CX-3, before m7-c8, after);
  3. for each legacy rule: records whose version class changes (CURRENT→SUPERSEDED, →UNKNOWN), and how many are
     correct/sure;
  4. downstream deltas per rule versus L-a: concept-dimension levels that change (up/down, by level pair), items whose
     review due date changes, readiness gates that change, PBQ first-attempt figures that change;
  5. ledger rows whose context is not in `LEDGER_CONTEXTS`; reveal rows with no attempt id; PBQ rows without
     `responses`; mock records with an unanswered MCQ (incidence of CYC14-01) or an answered PBQ without a native row;
  6. identity collisions (same attempt id or item+instant with different payloads) — expected 0.
- **Output.** One JSON file and one short Markdown table; both show the before/after hashes.
- **Who runs it.** The owner, or an agent with the owner's written permission for that one run. The coordinator then
  presents the numbers for the L-rule decision.

### 3.5 How OQ-1 maps onto the model

| OQ-1 statement (owner, 2026-11-11) | Model element |
|---|---|
| "valid answers from superseded question versions may influence the review schedule as historical practice evidence" | `Answer.status = SUPERSEDED` → `schedule_role = HISTORICAL_PRACTICE` (the schedule consumer reads it) |
| "must not grant mastery credit for the current version" | `mastery_role = NONE` for SUPERSEDED; mastery reads only `mastery_role = EVIDENCE` |
| "or be regraded against its answer key" | `correct` is derived from the **answered version's** key (`ContentVersion.key_index` of that node); the current key is never consulted for a SUPERSEDED answer |
| "Preserve original version, original answer and historical outcome" | the raw row is untouched; the event keeps `version.fingerprint`, `answer`, and the stored outcome (checked, never replaced) |
| "If the historical record cannot be validated reliably, exclude it from scheduling and mastery" | UNKNOWN version, an own-key contradiction, or legacy rule L-e's "unplaceable" → `Rejection` (neutral: a bare showing) |
| key of the old version not recoverable | the stored outcome is kept as stored (types checked only), as spec §18.1 says; flagged `key_unrecoverable` for diagnostics |

---

## 4. Migration plan

### 4.1 Principles

- **Never rewrite learner files.** No stage writes to `study_history.json`, `pbq_history.json`,
  `mock_exam_history.json`, `exposure_ledger.json` or session documents. The only file formats that change are
  additive writer fields (if any) and the content-side version ledger.
- **Raw history stays the source of truth.** Every number is recomputed from the files.
- **Behind the existing interfaces.** Public functions keep their names and signatures
  (`mastery.concept_mastery`, `learning.learning_state`, `readiness.readiness`, `evidence.build_context`,
  `web_service.*`). Internally they move to the ledger one at a time.
- **Shadow first.** The new ingest runs beside the old one and a differential test compares them before any consumer
  switches.
- **Each stage is independently testable and revertible.** Each ends with the full core suite green and a recorded
  corpus diff whose every difference has a registered reason.

### 4.2 Stages

| Stage | What | Exit test | Deleted / replaced |
|---|---|---|---|
| **S0 Contract** | Freeze the contract: one schema table per record type (from evidence-spec §2, §7, §9, §10, §18), the rule registry, the invariants I1–I9, and the policy parameters (B-27 rule, C9, C2) as named inputs with today's interim values. No code. | Owner reads the policy brief; interim values recorded. | evidence-spec sections superseded by the table are marked "replaced by contract". |
| **S1 Tests first** | Write every §5 test against a thin facade (`evidence.ledger_for`). Build the corpus generator from production writers for every mode (extending `tools/round14_consumer_diff.py corpus` and `tests/round11_harness.Workflow`), including legacy writer code from the frozen snapshots. Record golden outputs of the current tree. | Tests run; the ones that encode known defects fail for the stated reason (CYC14-01..05, MODES13-01/02, VER-01); everything else passes on the current tree. | — |
| **S2 Types + ingest (shadow)** | `evidence/schema.py` (events), `evidence/ingest.py` (decode, identity groups, time, derivation). Study and PBQ rows first. | Differential: shadow ingest accepts/rejects the same rows as `accept_rows` on the whole corpus, except the registered CYC14-04 difference. I1/I2/I3 property tests green on the shadow. | — |
| **S3 Mock + ledger typing** | `MockSitting`/`MockItem`, `Showing` with resolved owner and kind. | CYC14-01/03/05 tests pass; MOCK-01..10 pass in shadow. | readiness pseudo-record construction (`readiness.py:471-503`) scheduled for deletion. |
| **S4 Ledger queries** | One owner-aware `previous_showing(item or unit, before, exclude_owner)`; `first_attempt`; `sitting_answers`; the exemption policy as one pure function `exempt(showing, answer, ledger, rule)` with rules A/B/C/E selectable (default A until the owner rules). | CYC14-02 passes; T1–T6 parametrised tests produce the documented table for each rule. | `previous_exposure`, `_other_between`, `unit_previous_exposure`, `owner_of`, `conflicting_ids`, `own_answer_exempt` become thin wrappers, then are removed in S7. |
| **S5 Consumers, one per step** | Switch in this order, each behind its existing signature: progress + tracker practice figures (display; also closes MODES13-02 page rows) → review schedule and due queues → readiness MCQ → readiness PBQ → readiness mock → mastery → adaptive selection reads → planner and study plan → spacing holds (selection only) → `mastery_v2` (inactive: freeze or delete, owner's call). | After each switch: full core suite; corpus diff explained; DIFF-04 pin (Study Release selection) byte-identical. | Each consumer's raw-row reads. |
| **S6 Content versions** | `content_versions.record_change`; every content tool calls it; VER tests; backfill edges for the 8 PBQ replacements and MCQ versions from snapshots/git (**content data change: owner approval needed**); legacy rule implemented as a named parameter. Census run **only with owner permission**. | VER-01..10 pass; integrity check passes; census report presented (if permitted). | — |
| **S7 Delete** | Remove the dict path: `accept_rows`'s dict outputs, `Exposures(dict)` metadata maps, tag-comparison helpers, `unique_attempts`, readiness pseudo-records, `learning` replay over dicts. AST guards switch from allowlist to ban. | Full core, web and browser suites; mutation-sensitivity check. | everything listed in S4/S5 "deleted" columns. |
| **S8 Verify** | Fresh internal review (a new Claude reviewer, not the implementer) against the contract; then the frozen snapshot for Codex cycle 15. | Exit criteria §5.9. | — |

### 4.3 Keeping the ~1,550 tests and the history files compatible

- **History files.** Ingest decodes every shape any shipped writer has produced: today's shapes, the legacy reveal
  `exposure_id` format (Q6), PBQ rows without responses, rows without fingerprints. The corpus includes records written
  by the **frozen snapshots' own writer code** (MODES13 used `snap-m7-c8`'s writers this way), so "every shape ever
  written" is tested, not assumed. No file is migrated.
- **Tests.** The current suite has 1,540 `def test_` methods in 109 files (CONFIRMED by grep; the round-14 run reported
  1,549 including subtests/parametrisation). Three groups:
  1. **Black-box tests** through public functions (`concept_mastery`, `learning_state`, `readiness`, pages,
     writers): kept unchanged. They are the compatibility net.
  2. **Tests that build raw history dicts**: kept. Raw dicts are the file format; they now pass through ingest.
  3. **Tests that touch internals**: rewritten against the ledger API, each with a mapping row (old test → new test →
     reason). By grep: `collect_exposures` in 10 files (32 refs), `attempt_verdict` 10 files (27), `build_context` 15
     files (68), `.tagged` 7 files, `owner_of` 2, `own_answer_exempt` 2, `previous_exposure` 2, `unique_attempts` 2,
     `EXEMPTION_RULE` 1. `build_context` keeps working as a facade, so most of its 68 uses need no change.
     HYPOTHESIS: about 20–25 test files need edits. No assertion is deleted without a mapping row (round 14's rule).
- **Expected failures.** T1/T2 (B-27/B-28) stay `expectedFailure` until the owner rules; the parametrised MEM-03/04
  tests document every rule's result without asserting a policy.

### 4.4 The Study Release pages stay unaffected

The Study Release (owner approval 2026-11-11) uses Study, Sequential Learning, Objective Test, Domain Test, Mixed
Practice, Custom Quiz, PBQ Practice and Mock Exam (raw score), with feedback and explanations. Their correctness does
not depend on mastery (release-assessment §1–§2), but they touch the evidence code in three places (CONFIRMED by
grep):
- **writers** (`web_service.record_attempt`, `record_pbq_attempt`, `finish_mock`, `test_sessions.reveal_exposure`):
  the refactor does not change what they write (I5 adds a shared encoder; its output is byte-identical, pinned by a
  writer golden test);
- **selection** (`test_sessions.py:333-350`: the exposure map for freshness ordering and `mastery.filter_spacing_holds`):
  the owner said not to change quiz-selection holds until their purpose is explained. **DIFF-04** pins, for every
  corpus history and fixed seeds, the session item lists and the held-item sets to be byte-identical before and after
  each stage. A stage that changes them stops;
- **fail-closed history errors** (`web_app.py:155-160`): pages show a history-format error and refuse to start a
  session on unreadable files. Ingest keeps raising `HistoryFormatError` only at file level (not a list / not JSON),
  so the pages' behaviour is unchanged, and per-row problems become rejections instead of errors (they never raised
  on page-written data; E5 in the release assessment).

Every stage runs the real-browser suite (`bash tools/run_e2e.sh`) and the Study Release pages' AppTest tests. The
refactor touches no page layout and no Study Release setting; the other agent's `web_app.py` work is independent.

---

## 5. Acceptance tests (written to be implemented test-first)

Conventions:
- **Writer** = production writer functions under the controlled clock (`tests/round11_harness.Workflow`), or the real
  page through Streamlit `AppTest` where the field is page-written. "Page" = AppTest.
- Every test asserts, unless stated otherwise: `ledger.rejections == []` for honest histories; no unhandled exception;
  `data/user` untouched (hash check, as `run_e2e.sh` does).
- Names are proposals; numbers are stable ids for traceability.

### 5.1 Honest acceptance by workflow (HA): 19 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| HA-01 | `test_sequential_honest_path_accepted` | Page: Sequential, objective 1.1, lesson → questions across levels, one wrong answer → remediation → advance | 0 rejections; every answer `status OK`; reveals `REVEAL_IMMEDIATE` owned by their answer; sibling answered 13 min later is evidence (MODES11-02 class) |
| HA-02 | `test_objective_test_immediate_accepted` | Page: Objective Test, immediate feedback, 10 items | as HA-01; results page reveals are `REVEAL_RESULTS` and never exempt |
| HA-03 | `test_objective_test_end_feedback_accepted` | Page: Objective Test, end-of-session review | 0 rejections; results-page showings unowned-for-exemption |
| HA-04 | `test_domain_test_both_feedback_modes_accepted` | Page: Domain Test, immediate and end | 0 rejections; per-objective breakdown equals raw scoring |
| HA-05 | `test_mixed_practice_balanced_and_weighted_accepted` | Page: Mixed Practice, balanced and exam-weighted | 0 rejections |
| HA-06 | `test_custom_quiz_with_pbqs_immediate_accepted` | Page: Custom Quiz with PBQs, immediate | 0 rejections; PBQ rows are `PBQResponse` with `grade` equal to stored score |
| HA-07 | `test_custom_quiz_results_reopened_day10_accepted_but_not_exempt` | Page: Custom Quiz end feedback; reopen results on day 10 | 0 rejections; the day-10 reveal is a showing that blocks a sibling within 7 days (Q4) |
| HA-08 | `test_adaptive_session_open_unanswered_orphan_accepted` | Page: Adaptive Session with an answered, an unanswered and an orphaned showing | 0 rejections; open showing owned by its answer; orphan closed per MODES8-04 |
| HA-09 | `test_adaptive_quiz_accepted` | Page: Adaptive Quiz | 0 rejections |
| HA-10 | `test_spaced_review_accepted` | Page: Spaced Review, due items | 0 rejections; reveal kind `REVEAL_IMMEDIATE` (MODES12-02) |
| HA-11 | `test_pbq_practice_try_again_accepted` | Page: PBQ Practice, full answer, then "Try again" | 0 rejections; first attempt = attempt 1; attempt 2 `first_attempt: prior_exposure` |
| HA-12 | `test_mock_web_all_shapes_accepted` | Page or writer: Mock Exam with full, partial and blank PBQs, one unanswered MCQ, and an auto-submit at the time limit | 0 rejections; `MockMCQ(answered=False)` scores 0; mock qualifies if other requirements hold (CYC14-01) |
| HA-13 | `test_cli_quiz_accepted` | `main.run_quiz` | 0 rejections; CLI reveal rows typed |
| HA-14 | `test_cli_adaptive_accepted` | `exam_cli.run_adaptive_session` | 0 rejections |
| HA-15 | `test_cli_pbq_accepted` | `exam_cli.run_pbq` | 0 rejections; responses stored (W15) |
| HA-16 | `test_cli_mock_accepted` | `exam_cli.run_mock` incl. unanswered MCQ | 0 rejections; same events as the web mock for the same answers (MOCK-10) |
| HA-17 | `test_study_knowledge_checks_never_saved_ledger_only` | Page: Study, knowledge checks | no history rows; ledger `reveal_knowledge_check` rows typed; no rejection |
| HA-18 | `test_multimode_learner_nine_days_accepted` | Writer/page: the MODES13 `p08` mix (Adaptive, fixed forms, Sequential, Spaced Review, CLI quiz/Adaptive/PBQ/mock), days 0, 1, 9 | 0 rejections on every day; every read page renders |
| HA-19 | `test_legacy_snapshot_writers_accepted` | Records written by the writer code of each frozen snapshot (m7-c8 … c13) | 0 rejections except the registered legacy version classes (SUPERSEDED / per legacy rule) |

### 5.2 Honest acceptance per rejection rule (HR): 1 meta-test + one test per rule

- **HR-00 `test_every_rule_has_rejection_and_acceptance_tests`.** Enumerates `RULES` from the code; fails if any rule
  lacks a named rejection test and a named honest-acceptance test driving a writer that can produce the inspected
  field. Extends the round-14 registry (`test_round14.RejectionRuleRegistryTests`) to mock, ledger, version and
  identity rules.
- **HR-xx** one per rule. On today's code that is about 30 rules: decode rows (cleaned, field_types, confidence,
  attempt_id, fingerprint_type, mcq_version, mcq_concept, mcq_answer, mcq_outcome, mcq_derived, pbq_version,
  pbq_scores, pbq_regrade), time (no_timestamp, future, invalid_shown_time), identity group, link fact conflict, owner
  link, reveal kind, version unknown, own-key contradiction, and the mock rules (short, provenance, unscored,
  summary_mismatch, contradictory_answered, over_time, invalid_answer_time, not_fresh, stale, pbq_unverifiable, native
  mismatch). Each: setup = the writer that produces the field, honestly; expected = rule does not fire **and** the
  downstream gate accepts (eligible / scheduled / qualifying / owned).

### 5.3 Invalid, imported and hand-edited records (INV): 15 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| INV-01 | `test_type_space_fuzz_totality_all_record_types` | Honest corpus; replace each field of each record type (MCQ, PBQ, **mock record, mock item, ledger row, session doc**) with each value from a fixed JSON value set (null, bool, int, float, inf-string, "", str, list, dict, nested); ≥1,000 cases × every registered consumer and every page entry point | 0 unhandled exceptions (CYC14-03 class) |
| INV-02 | `test_neutrality_against_generator_labels` | Mutation catalog where each operator states, from the spec, whether the result is valid; reference = H with invalid rows replaced by bare showings, computed by the **test**, not by production accept | consumers equal on every case (except DIAGNOSTIC paths) |
| INV-03 | `test_order_independence_all_files` | Random permutations within and across files | identical outputs |
| INV-04 | `test_no_credit_from_invalid_rows` | Honest H plus mutants | every mastery level, readiness gate and first-attempt figure ≤ the honest-only value (dominance) |
| INV-05 | `test_no_schedule_change_from_invalid_rows` | same | review schedule and due queues equal the bare-showing reference (Q2) |
| INV-06 | `test_pages_render_with_mutant_histories` | AppTest every page with each mutant file | no exception; history-format error only for file-level corruption |
| INV-07 | `test_identity_groups_include_unreadable_members` | Rows sharing an attempt id or item+instant where one member has a missing/empty/list item id (CYC14-04), a bad time, or a different payload | every member rejected in any order; exact duplicates collapse |
| INV-08 | `test_failed_ownership_never_hides_a_showing` | Reveal naming answer A with a contradictory fingerprint or session (CYC14-02) | the showing is unowned; A's verdict `revealed_repeat` / `prior_exposure` as in the control |
| INV-09 | `test_mock_record_mutants` | list item ids, answered PBQ without native at 0 and >0 points (CYC14-05), points/max mismatch, duplicate items, answer time outside sitting | rejected or non-qualifying with the documented reason; never a crash |
| INV-10 | `test_ledger_row_mutants` | unknown context, declared kind contradicting the table, list attempt id, naive time | `LEGACY_UNKNOWN` or rejected; never an exemption |
| INV-11 | `test_two_device_merge` | Two honest histories concatenated, with byte-identical overlaps | overlaps collapse; outputs equal the union of distinct events |
| INV-12 | `test_file_level_corruption_fails_closed` | truncated JSON, a top-level object, an empty file | `HistoryFormatError`; pages refuse to start a session and write nothing |
| INV-13 | `test_time_invariance_extended` | Honest + mutant histories evaluated at now, +13 h, +8 d, +60 d | only registered time effects |
| INV-14 | `test_consumers_read_only_typed_events` (AST) | Scan consumer modules | no raw-row reads outside the allowlist |
| INV-15 | `test_events_constructed_only_in_ingest` (AST) | Scan `src/` | event constructors only in schema/ingest |

### 5.4 Memorisation resistance (MEM): 15 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| MEM-01 | `test_same_item_repeat_within_gap_is_exposure_only_every_mode` | Writer per mode: answer, reveal, same item sure-correct within 7 d | exposure only (FA-03), every mode |
| MEM-02 | `test_same_item_gap_boundary` | Re-answer at reveal + 7 d − 1 s, + 7 d, + 7 d + 2 s | per the C9 decision (today: accepted at ≥ 7 d); boundary is measured from the reveal, not the answer |
| MEM-03 | `test_family_chain_T1_by_rule` (B-27) | Page: guess A d0 → sure B d6 → sure C d7.5 | table per rule: A accepted; B, C, E blocked (documents, does not decide) |
| MEM-04 | `test_same_item_laundering_T2_by_rule` (B-28) | Page: guess A d0 → sure A d6 → sure C d7.5 | A accepted; B, C, E blocked |
| MEM-05 | `test_honest_reserve_then_sibling_T3` | sure A d0 → sure A d2 → sure B d3 | A, C accepted; B, E blocked |
| MEM-06 | `test_controls_T4_T5_T6` | sibling 2 min later; recovery after gap; unsure mate | as `round13-b27-measurements.md` table |
| MEM-07 | `test_reopened_results_page_never_renews` | Custom Quiz results reopened day 10, sibling 5 min later | sibling `revealed_repeat` (Q4) |
| MEM-08 | `test_rerender_after_13h_or_next_answer` | feedback re-rendered at 11 h, 13 h, and after the sitting's next answer | exempt at 11 h only (12 h TTL, Q4) |
| MEM-09 | `test_spaced_review_chain_by_rule` (new) | Spaced Review re-answer within gap, sibling 10 min later | documents each rule's outcome (MODES13 §4 observation) |
| MEM-10 | `test_fixed_form_immediate_chain_by_rule` (new) | Objective/Custom immediate re-serve within gap, then sibling | same |
| MEM-11 | `test_mock_review_reveal_then_sibling` | mock review shows keys; sibling answered within 7 d | blocked (mock review is never exempt) |
| MEM-12 | `test_chain_memoriser_in_gap_metric` | `tools/mastery_validity_sim.py` page-written runs, chain_memorizer/familiar/memorizer | in-gap acceptances per rule reproduce the recorded figures; any change registered |
| MEM-13 | `test_synthetic_learners_no_inappropriate_promotion` | All sim learners (transfer, improver, forgetter, memorizer, memorizer_long, guesser, guesser_unsure, guesser_sure, definitions, familiar, familiar_ledger, mixed, chain_memorizer) | no-knowledge learners: 0 promotions beyond the documented policy allowances (L-1, L-2); honest learners: attainability unchanged |
| MEM-14 | `test_exemption_reference_model_agreement` | Independent reference implementation of rules A/B/C/E (written from spec §12 by another agent) on 1,000 random page-shaped family timelines | production exemption equals the reference on every case |
| MEM-15 | `test_rerender_writes_no_new_owned_reveal_after_sitting` | Page: leave Adaptive feedback on screen past the sitting; rerender | any new reveal row is unowned for exemption |

### 5.5 PBQs (PBQ): 7 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| PBQ-01 | `test_native_responses_are_the_source_of_truth` | Writer: PBQ Practice; then mutate stored score/fraction/task_scores | grade recomputed from responses; mismatch → rejected (Q7) |
| PBQ-02 | `test_legacy_pbq_rows_without_responses` | m7-c8 writer rows (no responses, no fingerprint) | `LegacyPBQResult`; role per the legacy decision; never "contradictory" when honest |
| PBQ-03 | `test_regrade_after_grading_rule_change` | A versioned grading-rule change | old responses regraded with the rule of their version; time-only invalidating row supersedes |
| PBQ-04 | `test_pbq_replacement_supersedes_old_attempts` | Run `replace_pbq` on a fixture; old honest attempt before it | old attempt SUPERSEDED: schedules, no current credit (PBQ-0058 case); honest PBQ-0004/5/6/8-style attempts never rejected as contradictory |
| PBQ-05 | `test_first_attempt_slot_order_invariant` | Honest + rejected rows at one instant (N3) | first attempt = first accepted, any order |
| PBQ-06 | `test_omission_only_subitems_never_positive` | FA-02 cases | no positive concept evidence |
| PBQ-07 | `test_pbq_seen_in_mock_is_prior_exposure_for_practice` | Mock with PBQ, then PBQ Practice | practice attempt `first_attempt: prior_exposure` |

### 5.6 Mock exams (MOCK): 10 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| MOCK-01 | `test_full_mock_qualifies` | Writer: all answered | qualifying (other requirements met) |
| MOCK-02 | `test_partial_pbq_mock_qualifies` | partial PBQ answers | qualifying |
| MOCK-03 | `test_blank_pbq_mock_scores_zero_and_qualifies` | blank PBQs | PBQ points 0, no native needed, qualifying |
| MOCK-04 | `test_unanswered_mcq_scores_zero_not_inconsistent` (CYC14-01) | one unanswered MCQ | `MockMCQ(answered=False)`, 0 points, not `item_inconsistent_record`; today: `(99.0, False, ['item_inconsistent_record'])` |
| MOCK-05 | `test_auto_submit_at_time_limit` | page auto-submit (`web_app.py:989` per Codex) with unanswered items | `auto_submitted=True`; qualifies or not by the documented rules only |
| MOCK-06 | `test_mock_monotonicity_property` | random sittings; answer one more item honestly | `qualifying` never flips True→False except by score thresholds |
| MOCK-07 | `test_answered_pbq_without_native_is_unverifiable` (CYC14-05) | answered PBQ, native missing, points 0 or >0 | `item_pbq_unverifiable`; today 0-point case passes |
| MOCK-08 | `test_abandoned_and_resumed_mocks_never_inflate` | abandon; resume after restart | no qualification from abandoned; resumed equals uninterrupted |
| MOCK-09 | `test_mock_points_single_derivation` | AST + values | only `pbq_points` and the MCQ key comparison produce points |
| MOCK-10 | `test_cli_and_web_mock_events_identical` | same answers via web and CLI writers | identical `MockSitting` events (except interface) |

### 5.7 Version transitions (VER): 10 tests

| Id | Name | Setup | Expected |
|---|---|---|---|
| VER-01 | `test_every_content_tool_writes_a_version_row` | Run each `CONTENT_TOOLS` tool on a fixture bank in a temp dir | one edge/root per changed item; **fails today for `replace_pbq` (MODES13-01) and every other tool** |
| VER-02 | `test_content_tool_registry_complete` | Scan `tools/` for content writers | every writer registered or retired with reason |
| VER-03 | `test_integrity_for_every_item_including_revised` | synthetic unrecorded graded and display edits on every item, including the 30 with rows | each detected (CYC13-05 class) |
| VER-04 | `test_oq1_honest_old_version_answers` | Writer: answers on the previous version of each revised item, both outcomes | SUPERSEDED, scheduled by stored outcome, no current credit |
| VER-05 | `test_oq1_invalid_old_version_records` | unknown fingerprint; own-key contradiction | rejected; neither schedule nor mastery |
| VER-06 | `test_edge_classes_and_chains` | key-preserving, invalidating, key-moving edges; chains; an unrecorded edit after an old row | classes per §3.1 |
| VER-07 | `test_legacy_placement_by_timeline` | fingerprint-less records before/after backfilled PBQ and MCQ edges | per the chosen legacy rule; MODES13-01 PBQ-0058 record gets no current credit |
| VER-08 | `test_display_only_change_keeps_evidence` | explanation-only edit with its display edge | evidence unchanged; integrity passes |
| VER-09 | `test_new_item_writes_root_version` | `new_items` / `new_pbqs` install | root `ContentVersion` per new item |
| VER-10 | `test_retire_and_unretire` | retire then unretire an item | retired answers never evidence; unretire documented |

### 5.8 Production-writer diff corpus (DIFF): 5 tests/tools

| Id | Name | Setup | Expected |
|---|---|---|---|
| DIFF-01 | corpus build | All HA workflows + CLI + mocks (full/partial/blank/unanswered/auto-submit) + one history per revision row + backfilled PBQ replacements + stripped provenance + snapshot-writer legacy rows + fuzz mutants (175+ histories, as round 14 plus the new groups) | reproducible tarball with a manifest |
| DIFF-02 | consumer-output diff old vs new | dump every registered consumer under both trees, hooking every context constructor | every difference has a registered reason |
| DIFF-03 | honest subset unchanged | the honest groups | zero differences except the registered fixes (CYC14-01 mocks qualify; MODES13-01 records reclassified) |
| DIFF-04 | Study Release selection pin | fixed-form, Sequential and Custom Quiz session builds with fixed seeds | item lists and held sets byte-identical at every stage |
| DIFF-05 | 48 Adaptive runs + B-27 figures | `mastery_validity_sim --keep-histories` + `round11_b27_measure.py` | figures reproduce `round13-b27-measurements.md` under rule A, or every change is registered |

**Count per category:** HA 19; HR 1 meta + ≈30 per-rule; INV 15; MEM 15; PBQ 7; MOCK 10; VER 10; DIFF 5. Total ≈ 112.

### 5.9 Exit criteria before a Codex cycle is spent

Budget: 4 Codex cycles (15–18) plus one fresh study-mode review; the stop rules and the 18-cycle ceiling stay.

**Before cycle 15 (all must hold):**
1. Every §5 test passes on its recorded seed and on one fresh seed; tests that encoded known defects failed before
   their fix (saved runs, as round 14 did).
2. HR-00 passes; the mutation-sensitivity check (delete any one rule → some test fails) passes.
3. AST guards in **ban** mode (S7 done), not allowlist mode.
4. Full core, web and browser suites green from a temp cwd (`python3 -m unittest discover -s <repo>/tests -t <repo>`;
   `.venv-web` for web; `bash tools/run_e2e.sh`), attainability unchanged, validity sim criteria unchanged or every
   change registered.
5. DIFF-02/03/04/05 fully explained; DIFF-04 byte-identical.
6. A fresh internal Claude reviewer (not the implementer) checks the code against the contract and the rubric (Q8)
   and finds no medium-or-higher in W (production) and no G0 violation. This is cheap and catches what Codex would.
7. Owner decisions recorded for the legacy rule and the backfill (S6); B-27/B-28, C2, C9 and Option B either decided
   or explicitly marked "interim, out of audit scope" in the prompt.
8. Census run with permission and reported, **or** the owner explicitly accepts going ahead without it.
9. `data/user` hashes unchanged; frozen snapshot with manifest inside it.

**Use of the remaining cycles.**
- **Cycle 15 + study-mode review** on the refactor snapshot.
- **Cycle 16** only for fixes of cycle-15 findings in categories that did not recur. If a cycle-15 finding is in the
  same boundary as a cycle-14 finding (P, I, O, M, V), the stop rule applies; under this design that means the typed
  boundary failed, which is a design problem to report, not a patch to make.
- **Cycle 17** reserve.
- **Cycle 18** final acceptance on the final snapshot.

---

## 6. Risks, effort and what stays owner-pending

### 6.1 Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Big-bang regression in mastery/readiness | honest credit silently changes | shadow ingest (S2) + per-consumer switches (S5) + DIFF-02/03 after every step |
| Study Release selection drift | quiz contents change for the owner | DIFF-04 byte-identical pin; stop on any change |
| Backfill errors (wrong old version or time) | old answers mis-classed | content-only backfill reviewed independently; L-e excludes unplaceable records; census shows the size |
| Content history gaps (before the earliest snapshot) | some records cannot be placed | L-c era cutoff, L-e exclusion; measured by census |
| Circular oracles again | tests pass with the omission | generator-labelled neutrality (INV-02), reference models (MEM-14, decoder), mutation-sensitivity |
| Policy still undecided | exemption audits keep "finding" its edge | exemption is one pluggable function; the prompt states the interim rule is out of scope |
| Test-suite runtime (core suite took 1.6–2.3 h in round 14) | slow iteration | run focused modules per stage; full suite at stage end |
| Concurrent `web_app.py` work (Study Release) | merge conflicts | refactor stages S0–S6 avoid `web_app.py`; S7 touches only its read paths, after the Study Release lands |
| The owner's real history contains shapes no synthetic corpus has | first-launch rejections | census (§3.4) before S7; HA-19 legacy writers |
| Budget: 4 Codex cycles | not enough if the refactor leaks | exit criteria §5.9 front-load internal review |

### 6.2 Effort estimate (HYPOTHESIS; agent-days of one implementer plus reviewer time; suite runtime excluded)

| Stage | Estimate | Main uncertainty |
|---|---|---|
| S0 contract | 0.5 | how much of evidence-spec can be tabulated as-is |
| S1 tests + corpus | 3 | page-driven HA tests (AppTest harness exists) |
| S2 types + ingest (shadow) | 2 | identity grouping with unreadable members |
| S3 mock + ledger typing | 1.5 | legacy ledger formats |
| S4 ledger queries + exemption function | 1.5 | keeping rule-A figures byte-identical |
| S5 consumers (10 switches) | 4 | mastery and readiness are large (1,128 and 851 lines) |
| S6 content versions + backfill | 2 (+ owner review of backfill) | snapshot/git archaeology |
| S7 delete + ban-mode guards | 1 | hidden raw reads |
| S8 internal review + snapshot | 1 | — |
| **Total** | **≈ 16.5 agent-days** | ± 50 % |

### 6.3 Owner-pending (nothing here is decided by this design)

- **B-27/B-28** exemption rule (A/B/C/E): `policy-brief.md` §1–§2. The design makes it one function; T1/T2 stay
  expected failures until decided.
- **C9** delayed same-item retrieval; **C2** accuracy ratio; **Option B** for D2/3/5: `policy-brief.md` §3–§5.
- **Legacy rule** L-a…L-e for fingerprint-less records (§3.3), and approval of the **content backfill** (a content-data
  change, not learner data).
- **Census permission** (§3.4).
- **Classification edges** for difficulty / evidence-level relabels (§3.2 item 4) and open decision D-1.
- **Legacy PBQ rows without responses**: keep `legacy_derived` or demote to exposure only (investigation #1 Q6).
- **`mastery_v2`** (inactive): freeze or delete in S5.
- **Refactor implementation itself**, any Codex cycle, commits and pushes: not approved.

---

## 7. What I could not check

- I did not run the full core, web or browser suites (design only). Probes run: `p1_cyc14.py` (CYC14-01, -04, -05
  reproduced on the live tree), `p2_legacy.py` (legacy placement), `tools/content_baseline.py --check`.
- CYC14-02 and CYC14-03 are CONFIRMED by code reading only (`evidence.py:928-939`, `:1478-1485`; `readiness.py:570`),
  not by my own probe; Codex's reproductions are in `cycle14-result.md`.
- I did not re-derive MODES13's 637 MCQ versions or the fingerprint-era dates; they are cited from
  `modes13-claude-review.md`.
- The boundary column of §1.3 is my classification.
- I did not read `web_app.py` beyond grep hits, because the Study Release work is changing it.
- Effort estimates and the "≈ 20–25 test files to edit" figure are hypotheses.
- The owner's real history was never read; its effect on every rule is unmeasured (that is what §3.4 is for).
