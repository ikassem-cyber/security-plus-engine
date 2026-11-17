# Evidence-subsystem contract (stage S0, FL-02)

Date: 2026-11-12. Author: the S0/S2 implementer (a Claude agent). This is AI-agent work; it is not SME, human or Codex
verification. It describes the evidence code **as it is today** (working tree, uncommitted), derived from the current
writers and readers. It decides no owner policy (B-27/B-28, C2, C9, Option B, legacy rule L-a..L-e, legacy PBQ role):
those are listed in §5 as named parameters with today's behaviour as the interim value.

**Labels.** Every claim cites `file:line` (paths under `src/security_plus_engine/` unless they start with `tests/`,
`tools/` or `docs/`). **UNCONFIRMED** marks a claim I could not check from the code. Line numbers are those of the
working tree on 2026-11-12.

**Scope (updated 2026-11-13, after stage S3 and Codex advisory-s3-20261113 ADVS3-07).** §1.1 (MCQ rows) and §1.2 (PBQ
rows) are ingested by the shadow since S2; §1.3–§1.5 (mock records, ledger rows, open-session showings) since S3
(`evidence_ingest.ingest` → `EvidenceLedger.mock_sittings` / `showings` / `withheld`). The shadow is still read by
tests only: no production consumer imports `evidence_ingest` or `evidence_schema`. Each section below states the
PRODUCTION reader first; §1.6 states the SHADOW outcome for the same rows and every registered difference.

---

## 1. Record types (closed schemas)

Conventions for every table:
- **Writer** = the production function(s) that write the field. **Reader rule** = the rule that inspects it when the
  row is read back. "absent" is always allowed unless the table says *required*.
- Unknown fields are ignored by every reader (no rule rejects an extra key). CONFIRMED: `RECORD_FIELD_TYPES` only
  checks listed keys (`evidence.py:886-891`).
- A field typed by the reader but written by no current writer is marked *reader-only*: a legacy or imported row may
  carry it.

### 1.1 MCQ answer row (`study_history.json`, record type `mcq`)

Writers:
- `history.create_attempt_record` (`history.py:139-180`) builds the row; `ATTEMPT_EXTRAS` (`history.py:183`) are the
  only extras it accepts (`provisional`, `source`, `adaptive_decision`, `session_id`).
- `web_service.record_attempt` (`web_service.py:68-93`) adds `attempt_id` and `interface` (`:90-91`), marks unreviewed
  items `provisional` (`:85-86`), and is idempotent on `attempt_id` (`:81-83`). It is called by the web pages
  (`web_app.py:448`, `:641`), the fixed-form sessions (`test_sessions.py:1051-1052`, extras `source`=mode and
  `session_id`), Sequential (`test_sessions.py:1596-1598`, `source` `sequential_learning`, `session_id`
  `sequential:<objective>`) and the CLI Adaptive session (`exam_cli.py:460-461`, `interface="cli"`).
- The CLI quiz (`main.py:337-345`) calls `create_attempt_record` and adds `attempt_id` (uuid hex); it adds no
  `interface` and no `session_id`. It is saved by `history.append_record` (`main.py:228`).
- `adaptive_session.after_answer` builds the judged record (`adaptive_session.py:363-367`); the page re-writes it
  through `record_attempt` with the judged timestamp (`web_app.py:641-642`).

| Field | Type / domain | Writer | Reader rule (rule id) |
|---|---|---|---|
| `question_id` | non-empty str, **required** | `history.py:159` | `decode.item_id` (`evidence.py:443-448`); `mcq_schema.cleaned` (scalar, `history.py:188`); `mcq_schema.field_types` (`evidence.py:870`) |
| `timestamp` | aware ISO-8601 str, **required** | `history.py:165` | `mcq_schema.cleaned`; `mcq_schema.field_types` (str); `time.no_timestamp` (`evidence.py:376-378`) |
| `attempt_id` | non-empty str | `web_service.py:90`, `main.py:345` | `mcq_schema.cleaned`; `mcq_schema.attempt_id` (`evidence.py:724-726`); identity key (`evidence.py:387-398`, `:975-985`) |
| `confidence` | `"sure"`/`"unsure"`/`"guess"`/null | `history.py:157` | `mcq_schema.cleaned`; `mcq_schema.confidence` (`evidence.py:717-721`) |
| `answer` | int, 1..len(options) | `history.py:163` | `mcq_schema.cleaned`; `mcq_schema.answer` (`evidence.py:784-795`) |
| `correct` | bool, = (answer == key of the version answered) | `history.py:164` | `mcq_schema.outcome` (`evidence.py:798-813`) |
| `mastery_evidence` | object `{policy_version, sure_correct}`; `sure_correct` = correct and confidence sure | `history.py:158` | `mcq_schema.field_types` (dict); `mcq_schema.derived_sure_correct` (`evidence.py:816-827`) |
| `concept_id` | str = the bank item's concept (after `equivalent_concept_ids`) | `history.py:161` | `mcq_schema.cleaned`; `mcq_schema.concept` (`evidence.py:1057-1067`) |
| `objective_id`, `difficulty` | str | `history.py:160-162` | `mcq_schema.cleaned`; `mcq_schema.field_types` |
| `concept_revision` | int | `history.py:168-170` (only for concepts with a semantic revision) | `mcq_schema.field_types` (`evidence.py:871`) |
| `content_fingerprint` | `"sha256:<16 hex>"` of the version answered | `history.py:172-174` (CX-3, 2026-11-08; absent on older rows) | `mcq_schema.fingerprint_type` (`evidence.py:729-731`); `mcq_schema.version` (`evidence.py:763-766`, via `record_version` `:171-193`) |
| `provisional` | bool | `history.py:176-179` via extras; `web_service.py:85-86`; `adaptive_session.py:364` | `mcq_schema.field_types` (bool) |
| `source` | str | extras | `mcq_schema.cleaned`; `mcq_schema.field_types` |
| `adaptive_decision` | object | extras (Adaptive) | `mcq_schema.field_types` (dict) |
| `session_id` | str | extras | `mcq_schema.cleaned`; `mcq_schema.field_types` |
| `interface` | str (`"web"`/`"cli"`) | `web_service.py:91` | `mcq_schema.cleaned`; `mcq_schema.field_types` |
| `shown_at`, `answered_at`, `sitting`, `mode`, `owner_attempt_id`, `record_type` | str | *reader-only*: no current MCQ writer writes them (`history.py:183`, `web_service.py:87-91`) | `mcq_schema.field_types` (`evidence.py:872-873`); `shown_at` also `time.invalid_shown_time` (`evidence.py:379-383`); `answered_at` is NOT checked by any rejection rule (only `answer_cutoff`, `evidence.py:1500-1508`, falls back to the timestamp) |
| `__malformed_fields__` | never persisted | `history.clean_attempt` (`history.py:193-207`) in memory | `mcq_schema.cleaned` (`evidence.py:853-858`) |

### 1.2 PBQ row (`pbq_history.json`, record type `pbq`)

Writers:
- `pbq.create_pbq_attempt` (`pbq.py:744-763`) builds the row.
- `web_service.record_pbq_attempt` (`web_service.py:320-345`) adds `attempt_id`, `interface`, optional `shown_at`
  (`:340-341`) and `content_fingerprint` (`:342-343`); idempotent on `attempt_id` (`:332-334`). Callers: PBQ Practice
  (`web_app.py:837-838`, fingerprint + responses), fixed-form sessions (`test_sessions.py:1128-1131`, `shown_at` = the
  item's showing time), the web mock (`web_app.py:1027-1031`, `mode="mock_exam"`, `attempt_id
  "mock-<started_at>-<pbq_id>"`, `shown_at` = sitting start), the CLI PBQ practice (`exam_cli.py:153-154`) and the CLI
  mock (`exam_cli.py:294-299`, same shape as the web mock, `interface="cli"`).

| Field | Type / domain | Writer | Reader rule (rule id) |
|---|---|---|---|
| `pbq_id` | non-empty str, **required** | `pbq.py:754` | `decode.item_id`; `pbq_schema.cleaned`; `pbq_schema.field_types` (`evidence.py:874`) |
| `timestamp` | aware ISO str, **required** | `pbq.py:763` | `pbq_schema.field_types`; `time.no_timestamp` |
| `attempt_id` | non-empty str | `web_service.py:338` | `pbq_schema.attempt_id`; identity key |
| `record_type` | `"pbq_attempt"` | `pbq.py:754` | `pbq_schema.field_types` (str only; the value is not checked) |
| `schema_version` | int (1) | `pbq.py:754` | `pbq_schema.field_types` |
| `objective_ids`, `concept_ids`, `acronym_ids` | list | `pbq.py:755-756` | `pbq_schema.field_types` (list; members unchecked) |
| `mode` | `"practice"` / `"mock_exam"` | `pbq.py:752-756` | `pbq_schema.cleaned`; `pbq_schema.field_types` (str only) |
| `confidence` | sure/unsure/guess/null | `pbq.py:750-756` | `pbq_schema.confidence` |
| `score`, `max`, `fraction` | finite numbers; 0≤fraction≤1; fraction=score/max | `pbq.py:757` | `pbq_schema.field_types` (`_N`); `pbq_schema.scores` (`evidence.py:579-637`, `:843-845`) |
| `complete`, `partial_credit` | bool | `pbq.py:758` | `pbq_schema.field_types` |
| `task_scores` | `{task_id: [score, max, status]}` | `pbq.py:759` | `pbq_schema.field_types` (dict); `pbq_schema.scores`; `pbq_schema.regrade` |
| `item_results` | `{task_id: {subitem: bool, "__task__": bool}}` | `pbq.py:761` | `pbq_schema.scores`; `pbq_schema.regrade` |
| `responses` | object (the learner's input) | `pbq.py:762` (round 11; absent on older rows) | `pbq_schema.field_types` (dict); `pbq_schema.regrade` (`evidence.py:645-679`): stored scores must equal `pbq.grade(item, responses)` |
| `content_fingerprint` | str, one of `pbq_fingerprints(item)` or reachable by the version graph | `web_service.py:342-343` (MODES7-02; absent on older rows) | `pbq_schema.fingerprint_type`; `pbq_schema.version` (`evidence.py:835-840`) |
| `interface` | str | `web_service.py:339` | `pbq_schema.field_types` |
| `shown_at` | aware ISO str ≤ timestamp | `web_service.py:340-341` | `pbq_schema.field_types`; `time.invalid_shown_time` |
| `answered_at`, `sitting`, `owner_attempt_id`, `session_id` | str | *reader-only* (no current PBQ writer) | `pbq_schema.field_types` (`evidence.py:877-878`) |
| `provisional` | bool | *reader-only* (no current PBQ writer; UNCONFIRMED for legacy writers) | `pbq_schema.field_types` |

**Legacy PBQ rows without `responses`.** Written before round 11 (`pbq.py:746-747` docstring). They pass the same
schema; `pbq_regrade_problem` then checks only the task scores that `item_results` fully determine
(`evidence.py:680-703`). Their provenance is `"legacy_derived"` (`evidence.py:640-642`). In S2 they become
`LegacyPBQResult` events (`evidence_schema.py`), `regradable=False`, role = policy parameter `legacy_pbq_role`
(interim `"legacy_derived"`, §5).

### 1.3 Mock record + mock items (`mock_exam_history.json`) — S3, not ingested by S2

Writers: `mock_exam.score_session` (`mock_exam.py:166-252`) builds the result; `mock_exam.mock_record`
(`mock_exam.py:255-262`) drops the per-item `result`; `web_service.finish_mock` / `append_mock_record`
(`web_service.py:649-668`, idempotent on `(started_at, seed)`); CLI `exam_cli.py:289`.

| Field | Type / domain | Writer | Reader rule |
|---|---|---|---|
| `record_type` | `"mock_exam"` | `mock_exam.py:258` | readiness filter (`readiness.py:443`) |
| `schema_version` | 1 | `mock_exam.py:258` | none |
| `exam_code`, `seed` | str / int | `mock_exam.py:234` | `seed` part of the idempotence key (`web_service.py:653-654`) |
| `started_at`, `submitted_at` | aware ISO str | `mock_exam.py:235` | `submitted_at` required, ≤ now (`readiness.py:447`); `over_time_or_untimed`, `invalid_answer_time` (`readiness.py:556-570`) |
| `minutes_used` | number | `mock_exam.py:236` | `over_time_or_untimed` (`readiness.py:557-560`) |
| `overall`, `mcq`, `pbq`, `unseen`, `repeated` | `{items, points, max, percent}` | `mock_exam.py:237-239` | `overall.percent` / `unseen.percent` in 0..100 or the record is ignored (`readiness.py:443-446`); `summary_mismatch` (`readiness.py:546-548`) |
| `by_domain`, `unanswered` | object / int | `mock_exam.py:240` | none (display) |
| `items` | list of mock items | `mock_exam.py:261` | non-list raises `MalformedExposure` (`evidence.py:2302-2303`) |

Mock item, MCQ (`mock_exam.py:183-194`): `index` int, `kind` `"mcq"`, `id` str, `domain`, `objective_id`,
`concept_id`, `points` (weight or 0), `max`, `answered` bool, `correct` bool, `chosen` int or null, `unseen` bool,
`confidence`, `question_type`, optional `content_fingerprint`, optional `version_changed_since_shown`.
Mock item, PBQ (`mock_exam.py:205-216`): `index`, `kind` `"pbq"`, `id`, `domain`, `objective_ids`, `points`
(`pbq_points(weight, fraction)`, `mock_exam.py:247-252`, or 0 when changed), `max`, `answered`, `correct`, `unseen`,
`confidence`, optional `content_fingerprint` / `version_changed_since_shown`. Items carry **no** `answered_at` from
the current writers (`mock_exam.py:183-216`); `readiness.py:566-569` reads it when present (*reader-only*).

Mock rules (qualification, `readiness.MOCK_REJECTION_REASONS`, `readiness.py:416-419`; appended in
`readiness.mock_evidence`, `readiness.py:526-613`): `malformed_item_id` (`:528`), `short` (`:531`), `provenance`
(`:533`), `item_<blocker>` from the pseudo-record verdict (`:471-503`, `:536`), `item_pbq_unverifiable` /
`item_inconsistent_record` from `evidence.mock_pbq_problems` (`evidence.py:2030-2075`), `unscored_items` (`:540`),
`summary_mismatch` (`:548`), `contradictory_answered` (`:553`), `over_time_or_untimed` (`:560`),
`invalid_answer_time` (`:570`), `not_fresh` (`:593`), `stale` (`:595`), `guess_majority` (`:613`).

### 1.4 Exposure-ledger row (`exposure_ledger.json`) — S3, not ingested by S2

Writers (all through `evidence.record_exposures`, `evidence.py:2426-2443`: locked, idempotent on `exposure_id`):

| Writer | Context(s) | Fields written |
|---|---|---|
| `test_sessions._ledger_row` via `reveal_exposure` (`test_sessions.py:164-185`, `:222-235`) | `reveal_<where>` | `record_type="exposure"`, `exposure_id="<context>:<sitting>:<index>[:<bucket>]:<item>"`, `item_id`, `kind`, `context`, `sitting`, `timestamp`; optional `attempt_id`, `content_fingerprint`, `reveal_kind` |
| `record_review_reveal` (`test_sessions.py:191-198`) | `reveal_<mode>_review`, kind `results` | as above |
| `record_mock_reveal` (`test_sessions.py:211-219`) | `reveal_mock_review`, kind `mock_review`, no `attempt_id` | as above |
| `main._record_cli_reveal` (`main.py:232-250`) | `reveal_cli_quiz`, kind `immediate` | as above + `attempt_id` |
| `web_service.record_adaptive_showing` (`web_service.py:380-396`) | `adaptive_open` | `owner_attempt_id`, optional `session_id`, `content_fingerprint` |
| `web_service.close_orphaned_adaptive_showings` (`web_service.py:399-419`), `record_adaptive_unanswered` (`:422-429`) | `adaptive_unanswered` | `sitting` |
| `evidence.mock_state_exposures` (`evidence.py:2401-2423`) via `web_service.record_mock_exposures` (`web_service.py:373-377`), `exam_cli.py:210` | `mock_exam`, `mock_exam_archived`, `mock_exam_set_aside` (`web_service.py:631-632`) | `sitting` = started_at |
| `test_sessions` terminal transitions (stored as `pending_exposures`, flushed by `flush_pending`, `test_sessions.py:131-148`) | `<mode>_{review,abandoned,replaced,open}`, `sequential_<reason>` | UNCONFIRMED: the row builders were not re-read row by row; the contexts are those of the closed table `evidence.py:1344-1356` |

Reader (`collect_exposures`, `evidence.py:2314-2348`): a row that is not `{"record_type": "exposure"}` or names no
item raises `MalformedExposure` (file-level fail closed, `:2315-2319`); a row with an item and no valid time taints the
item (`:2272-2274`, `:2320`); kind from `reveal_kind` (declared) else the closed `LEDGER_CONTEXTS` table, contradiction
or unknown → None (`evidence.py:1366-1379`); owner tag `("open", owner_attempt_id)` / `("attempt", attempt_id)` /
`("sitting", …)` (`evidence.py:2205-2216`), reveal rows `("reveal", attempt_id or legacy exposure_id ref)`
(`:2324-2332`, `:2219-2233`); per-showing facts with conflict detection (`:2335-2342`, `:2150-2157`).

### 1.5 Open-session showing — S3, not ingested by S2

Writer: `test_sessions.open_showing_exposures` (`test_sessions.py:1705-1729`): `{item_id, kind, shown_at, sitting,
owner_attempt_id, context}` with context `<mode>_open` or `sequential_open`. Read by `evidence.open_session_showings`
(`evidence.py:2078-2090`, a `SessionError` becomes `MalformedExposure`) and `collect_exposures` (`evidence.py:2352-2366`:
non-object or item-less raises; tag `("open", owner)`; the owner must answer this item, `links` `:2363-2364`).
`test_sessions.open_showing_ledger_rows` (`test_sessions.py:1698-1702`) renders them in ledger shape.

### 1.6 Shadow outcomes for §1.3–§1.5 (stage S3; `evidence_ingest.py`, rules `S3_RECORD_RULES` / `QUALIFY_RULES`)

Every mock, ledger and session row ends exactly once as **accepted** (a `MockSitting`, or ≥ 1 `Showing`) or as a
**rejection** with a rule id (`S3_RECORD_RULES`); a rule whose action is `withhold` also puts its id in
`EvidenceLedger.withheld`, the shadow form of production raising `MalformedExposure` for the whole context (no
evidence is built). Nothing raises (I1); `tests/test_refactor_s3_typing.py` checks accounting and totality.

- **Mock records.** A record failing the readiness summary filter (`mock.record_type`, `mock.summary`,
  `mock.submitted_at`, `mock.future`, `mock.not_object`) is rejected, where production silently ignores it.
  Item-level structure problems are rejections (`mock.items_not_list`, `mock.item_no_id` withhold, as production
  raises). A sitting's qualification is a `Qualification` from the M-rules (`QUALIFY_RULES`, production reason names
  in production order), not record validity.
- **PBQ native link.** Decided per **(sitting `started_at` string, PBQ id) over every mock record**, read from
  `evidence.mock_pbq_problems` through the context exactly as `readiness.mock_evidence` does (ADVS3-01): records that
  share a start share the decision. Each `MockPBQ.link` keeps this record's own link as a diagnostic.
- **Order of sittings.** `(submitted_at, canonical payload hash)` in BOTH paths (`evidence.canonical_row_sha`;
  `readiness.mock_evidence` since ADVS3-03, 2026-11-13): equal submission instants no longer depend on file order.
- **Scores.** A boolean, non-finite or float-overflowing item score is not a number in either numeric predicate
  (`readiness._num` for mock items, `evidence._num` for PBQ rows and the mock PBQ native link; ADVS3-04 / ADVS3F-01,
  production crashes before 2026-11-13). An unusable MCQ score, or a total that no float can hold
  (`readiness._finite_total`), makes the sitting `unscored_items`; an oversized PBQ score is also
  `item_inconsistent_record` (its native link cannot be verified). Totals are a plain left-to-right `sum`, so honest
  percentages round exactly as the writer's (ADVS3F-02).
- **Showings and owners.** One `Showing` per showing with its owner resolved once (`evidence.owner_of` over an owner
  index of the accepted answers **at or before `now`**, as `collect_exposures(now)` builds `Exposures.records`;
  ADVS3-02). With no answer record in that index, an owner link is excluded by its tag alone, as
  `evidence._excluded_own` does (`EvidenceLedger.owner_records`, ADVS3-06).
- **Registered differences** (`REGISTERED_DIFFERENCES` in the S3 tests; any other difference fails):
  `CYC14-03-typed` (a list mock item id rejects the record, production keeps a non-qualifying result),
  `typed-item-kind` (an unknown item kind is a decode failure, production judges it as an MCQ and rejects through
  `provenance`), `answered-at-note` (shadow-only diagnostic; no decision differs).
- **Known gaps against design.md (open, not decided here).** (a) `LEGACY_UNKNOWN` showings: design §2.3 (K-rule) and
  the `ShowingKind` docstring say such a showing is unowned; production (and therefore the shadow) still lets one
  that names an attempt be that attempt's own showing. Whether an unknown-context reveal may exempt its attempt is
  an evidence-policy question (tracker P-13); until it is decided both paths keep today's behaviour. (b) The design's
  `MockSitting` fields `form` and `auto_submitted` are not implemented, so design MOCK-05's `auto_submitted` assertion
  is absent; no S3 decision reads them, and they are deferred to S5 (mock readiness switch-over).

### 1.7 Ledger queries and the exemption function (stage S4, shadow; `evidence_queries.py`)

`LedgerQueries(ledger, accepted_rows, *, units, revisions, policy, now, unknown, pbqs)` answers, from TYPED events
only (showings carry their kind and the owner resolved once in ingest; no code compares tags to decide ownership):

- `previous_showing(item, before, own)`, `unit_previous_showing`, `shown_between` (the item revealed while open),
  `sitting_answers()`, and `is_own(showing, own)`: a link in `own` counts as the answer's own only when ingest
  resolved its owner (CYC14-02).
- `own_showing_exempt(showing, owner)`: the showings an answer may excuse (its own showing at or before it, its own
  answer row, its same-sitting immediate feedback before the unit's next event and the sitting's next answer).
- `qualifies(key, rule)`, `mate_revealed(...)`, `verdict(event, use, rule)` / `first_attempt(event, rule)`: the
  blocker `evidence.attempt_verdict` gives for `first_attempt` / `evidence`.
- **`exempt(showing, answer, queries, rule, before=None)`**: THE exemption policy, one pure function. Rules are
  selectable by letter or name (`A status_valid`, `B evidence`, `C key_honest`, `E none`); `DEFAULT_RULE` is
  `Policy.exemption_rule` = rule A, the interim value, **until the owner rules on B-27/B-28 (P-4)**. Under B and C
  only an answer earlier than the judged one may excuse (well-founded).

Two facts still come from production derivations (one derivation, not a copy): an answer's content status and
derived correctness (`attempt_verdict` use `"status"` on the accepted row) and the policy values.

**Shadow outcome (2026-11-13).** Every accepted MCQ and PBQ answer of the 175-history corpus, under all four rules
and both uses, gets the same blocker as production; `sitting_answers` and every owned showing's exemption are
identical; the T1–T6 timelines (design MEM-03..06) give the documented table from the shadow for every rule, with
every shadow verdict equal to production's. No registered difference was needed.

**Registered equivalence exception EQX-01 (2026-11-16, owner decision S4 r3; ADVS4R-03).** The ONLY permitted
difference between the shadow and production. Scope: rule C (`key_honest`) only, when a showing of the answer's own
item in its gap carries the answer's own link but ingest left it UNOWNED (contradictory fingerprint or session,
CYC14-02). The shadow does not skip it as "own" (`is_own`, ADVS4-04), so the answer is not key-honest. Production
`evidence._qualifies_now` skips it by raw tag (`tag in own`) and qualifies the answer. Fixture
(`tests/test_refactor_s4_remediation.RuleCEquivalenceExceptionTests`):
- answer A: sure-correct Q0009 at t;
- reveal row at t − 1 min naming A, with `content_fingerprint="sha256:bad"`;
- sure-correct sibling Q0023 at t + 7 d − 30 s.

Outputs:

| Path | `qualifies(A, C)` | sibling evidence / first_attempt |
|---|---|---|
| Production | True | None / None |
| Shadow | False | `revealed_repeat` / `prior_exposure` |

Rationale: the shadow applies the one owner-aware ownership rule (O-rule) that production already uses for
previous-showing checks; production's Rule C is not the installed rule (A is interim). Production is NOT changed
here; alignment is deferred to owner decision P-4. Every other case, including every other rule C case, remains
subject to exact equivalence. The corpus differential is unfiltered, and the regression test checks neighbouring rule C
variants and rules A, B and E against production.

**Deferred to S5 (not done in S4).** The design lists `previous_exposure`, `_other_between`,
`unit_previous_exposure`, `owner_of`, `conflicting_ids` and `own_answer_exempt` as becoming thin wrappers in S4.
They are NOT rewired here: a wrapper over the typed ledger needs every consumer to hold a ledger, which is exactly
the S5 switch-over (each step gated by the core suite, the corpus diff and DIFF-04). Until then the production
helpers are the reference the shadow is checked against. PBQ events now also carry the row's `session_id`
(reader-only; no production writer stores one on a PBQ row, but `evidence._sitting_answers` reads it, so an
imported row with one is treated alike).

---

## 2. The rule registry (RULES)

### 2.1 Row rejection rules for MCQ and PBQ rows (implemented by `evidence.accept_rows`, shadowed by `evidence_ingest`)

`accept_rows` (`evidence.py:422-486`) reasons are `REJECTION_BLOCKERS` (`evidence.py:358-364`). The shadow ingest
names the single rule; the rule ids are generated from the code (`evidence_ingest.RULES`), so this table has the same
24 entries as `RULES`.

| Rule id | Reason (accept_rows) | Source | Applies without the item? |
|---|---|---|---|
| `decode.not_object` | malformed_field | `evidence.py:440-442` | yes |
| `decode.item_id` | malformed_field | `evidence.py:443-448` (row still joins identity groups: CYC14-04) | yes |
| `decode.unreadable` | malformed_field | `evidence.py:450-453` (a rule raised) | yes |
| `mcq_schema.cleaned` / `pbq_schema.cleaned` | malformed_field | `evidence.py:853-858` | yes (`ITEM_FREE_ROWS`, `:903`) |
| `mcq_schema.field_types` / `pbq_schema.field_types` | malformed_field | `evidence.py:869-891` | yes |
| `mcq_schema.confidence` / `pbq_schema.confidence` | malformed_field | `evidence.py:717-721` | yes |
| `mcq_schema.attempt_id` / `pbq_schema.attempt_id` | malformed_field | `evidence.py:724-726` | yes |
| `mcq_schema.fingerprint_type` / `pbq_schema.fingerprint_type` | malformed_field | `evidence.py:729-731` | yes |
| `mcq_schema.version` | unverified_version | `evidence.py:763-766` | no |
| `mcq_schema.concept` | concept_mismatch | `evidence.py:769-770`, `:1057-1067` | no |
| `mcq_schema.answer` | inconsistent_record | `evidence.py:784-795` | no |
| `mcq_schema.outcome` | inconsistent_record | `evidence.py:798-813` | no |
| `mcq_schema.derived_sure_correct` | inconsistent_record | `evidence.py:816-827` | no |
| `pbq_schema.version` | unverified_version | `evidence.py:835-840` | no |
| `pbq_schema.scores` | inconsistent_record | `evidence.py:843-845`, `:579-637` | no |
| `pbq_schema.regrade` | inconsistent_record | `evidence.py:848-850`, `:645-703` | no |
| `time.no_timestamp` | no_timestamp | `evidence.py:376-378` (called at `:451`) | yes |
| `time.invalid_shown_time` | invalid_shown_time | `evidence.py:379-383` | yes |
| `identity.conflict` | inconsistent_record | `evidence.py:455-478` (union-find over `_identity_keys`, `:387-398`) | yes |

Order of evaluation (first failing rule wins): decode → schema rows in table order (`MCQ_SCHEMA` `evidence.py:894-897`,
`PBQ_SCHEMA` `:898-900`; rows not in `ITEM_FREE_ROWS` are skipped when the item is unknown, `:917-918`) → time
(`:451`) → identity (`:476-477`, only for rows no earlier rule refused). An **unknown item** is not a rejection: the
row is accepted and later judged `unknown_item` (exposure only) by the verdict (`evidence.py:1114-1115`).

### 2.2 Verdict blockers (not rejections; `attempt_verdict`, `evidence.py:1070-1190`)

Accepted rows are judged per use (`USES`, `evidence.py:360`); a rejected row is judged by its rejection reason
(`evidence.py:1841-1844`, `:1898-1901`). Blockers: `no_timestamp` (`:1111`), `future` (`:1113`), `unknown_item`
(`:1115`), `invalid_shown_time` (`:1125`), schema blockers via `conforming` (`:1129`), status `provisional` /
`unreviewed` / `retired` / `superseded_version` (`:925-945`, `:335-348`), `not_assessment` (`:1135-1136`), duplicate
attempt id backstop `inconsistent_record` (`:1141-1143`), `exposure_unknown_time` (`:1158`, `:1172`),
`prior_exposure` (`:1160`, `:1166`), `revealed_repeat` (`:1176`, `:1187`), `stale` (`:1189`).
`STATUS_BLOCKERS` (`evidence.py:353-355`) is the list the mock rules prefix with `item_`.

### 2.3 Exposure / link rules (`collect_exposures` and helpers; S3/S4)

| Rule id (proposed) | Effect | Source |
|---|---|---|
| `ledger.not_exposure` | raises `MalformedExposure` | `evidence.py:2315-2316` |
| `ledger.no_item` | raises `MalformedExposure` | `evidence.py:2318-2319` |
| `ledger.no_time` | item tainted | `evidence.py:2320`, `:2272-2274` |
| `ledger.reveal_kind` | unknown / contradictory kind → None (an unowned showing) | `evidence.py:1366-1379` |
| `ledger.meta_conflict` | two fact sets for one showing → unowned | `evidence.py:2150-2157`, `:1240-1241` |
| `link.owner` | owner only if the named answer is accepted, same item, not conflicting, same fp/session | `evidence.py:1227-1249` |
| `link.conflicting_ids` | duplicate / shared ids own nothing | `evidence.py:1252-1257`, `:2137-2148` |
| `mock.items_not_list` | raises `MalformedExposure` | `evidence.py:2302-2303` |
| `mock.item_no_id` | raises `MalformedExposure` | `evidence.py:2309-2311` |
| `session.not_object` / `session.no_item` | raises `MalformedExposure` | `evidence.py:2353-2357` |
| `exemption` | own-answer exemption (rule A, interim) | `evidence.py:1393-1427`, `:1448-1478` |

### 2.4 Mock qualification rules

See §1.3 (`readiness.MOCK_REJECTION_REASONS`, `readiness.py:416-419`), plus `evidence.mock_pbq_problems`
(`evidence.py:2030-2075`: `pbq_unverifiable`, `inconsistent_record`).

**Rule count.** 24 row-rejection rules (§2.1; = `len(evidence_ingest.RULES)`), 14 verdict blockers (§2.2,
`STATUS_BLOCKERS`) plus the verdict-only `prior_exposure`, `revealed_repeat`, `exposure_unknown_time`, `stale`, 11
exposure/link rule groups (§2.3), and the mock qualification reasons (`readiness.MOCK_REJECTION_REASONS`: 13 named +
`item_<blocker>` for 13 status blockers).

---

## 3. Invariants I1–I9 (design §2.4) and their state after S2

| # | Invariant | State today (2026-11-12) |
|---|---|---|
| I1 | Totality: no row crashes ingest; only a file-level non-list raises `HistoryFormatError` | MCQ/PBQ: shadow fuzz-tested (`tests/test_refactor_s2_ingest.TotalityPropertyTests`, 1,200 cases); `accept_rows` catches rule exceptions (`evidence.py:450-453`). Mock/ledger/session rows: `MalformedExposure` is raised for item-less rows (`evidence.py:2302-2357`), which is file-level fail-closed by design, not per-row totality (S3) |
| I2 | Neutrality of rejected rows | S2: ingest-level neutrality against generator labels for decode/identity/time rules (`NeutralityPropertyTests`); consumer-level neutrality: `tests/test_round14.NeutralityTests` (reference built from production accept: design §1.1 RC-ε) |
| I3 | Order independence | S2: shadow permutation test (1,000 cases); accept_rows sorts accepted rows by (time, canonical payload) (`evidence.py:413-419`, `:485`) |
| I4 | Time invariance | existing P7 tests (not re-checked in S2) |
| I5 | Writer and reader share one schema | partial: no shared encoder exists; S2 round-trip test drives the writers through the harness and asserts 0 rejections |
| I6 | Honest acceptance | S2: corpus web/CLI groups decode with 0 rejections; per-rule honest acceptance cases (`RuleRegistryTests`) |
| I7 | Monotonicity of honest work (mocks) | not addressed in S2 (S3) |
| I8 | Single derivation | S2 reuses `conforming`, `time_problem`, `_identity_keys`, `row_key`, `record_version`, `derived_correctness`, `pbq_provenance`, `_canon` (no copied rule) |
| I9 | Version completeness | FL-08 (S6); owner-pending P-1/P-2 |

---

## 4. Known gaps found while writing the contract (reported, not fixed)

1. `answered_at` on MCQ/PBQ rows is typed (str) but never validated as a time; an unparseable or out-of-range value is
   silently replaced by the timestamp in `answer_cutoff` (`evidence.py:1500-1508`). No current writer writes it on
   MCQ/PBQ rows, so this is reachable only by imported rows; the fallback is the conservative (widest) window.
2. `RECORD_FIELD_TYPES["mcq"]` types six fields no MCQ writer writes (`evidence.py:872-873`); they are reader-only.
3. `record_type` / `mode` on PBQ rows are typed as str but their values are not checked (`evidence.py:874-875`);
   `mock_pbq_problems` selects natives by `mode == "mock_exam"` (`evidence.py:2044`).

---

## 5. Policy parameters (owner-pending; interim = today's behaviour)

Represented in code as `evidence_schema.Policy` (frozen). `evidence_ingest.ingest` refuses any non-interim value
(ValueError), because the owner has not decided.

| Parameter | Decision id | Interim value | Where today's behaviour lives |
|---|---|---|---|
| `exemption_rule` | B-27 / B-28 (P-4) | `"status_valid"` (rule A) | `evidence.EXEMPTION_RULE` (`evidence.py:1223-1224`) |
| `c9_same_item_delayed` | C9 (P-6) | `"A_keep_cx2"`: a same-item sure-correct answer ≥ `retention_gap_days` (7) after its last exposure counts | `mastery_policy_v1.json` `retention_gap_days` / `evidence_excludes_revealed_repeats` (`data/mastery_policy_v1.json:39`, `:157`); `evidence.py:1173-1176` |
| `c2_accuracy_ratio` | C2 (P-5) | `None` (no ratio) | policy-brief §4 (`docs/completion/evidence-refactor/policy-brief.md:270`) |
| `option_b_domains` | Option B (P-7) | `()` (no extension) | policy-brief §5 |
| `legacy_rule` | L-a..L-e (P-1) | `"L-a"`: placed by the revision ledger, else current | `evidence.record_version` (`evidence.py:171-193`, `:185-186`) |
| `legacy_pbq_role` | P-10 | `"legacy_derived"` | `evidence.pbq_provenance` (`evidence.py:640-642`) |

---

## 6. Shadow-ingest interface (S2)

`evidence_ingest.ingest(study=(), pbq=(), *, questions, pbqs, revisions, compatibility=None, now, policy=INTERIM)`
→ `EvidenceLedger(answers, pbq_responses, rejections, policy)`; events and rejections are frozen dataclasses in
`evidence_schema.py` (`Answer`, `PBQResponse`, `LegacyPBQResult`, `VersionRef`, `RowRef` with `sha256` of
`evidence._canon(row)`, `Rejection`). Each input row becomes exactly one rejection or one copy of an event
(`EvidenceLedger.row_count`). The decision for a row is `evidence.conforming` then `evidence.time_problem` then the
identity group; the rule id of a schema rejection is attributed by walking the same schema table (diagnostic only).
No consumer reads the ledger in S2.
