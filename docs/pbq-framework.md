# Interactive PBQ framework

Engine: `src/security_plus_engine/pbq.py` (exam-agnostic). Content: `src/security_plus_engine/data/pbqs/*.json`
(the live JSON is authoritative: the original `tools/pbq_source_*.py` generators are stale since Phase 3 and must not be re-run; new PBQs go through `tools/new_pbqs.py`). Tests: `tests/test_pbq.py`.

Run: `PYTHONPATH=src python3 -m security_plus_engine.main --pbq` (list) or `--pbq PBQ-0001`.

These are original practice items. They do not reproduce CompTIA's interface, items or scoring; CompTIA does
not publish PBQ counts or scoring rules.

## PBQ record

`pbq_id`, `title`, `objective_ids`, `concept_ids` (must belong to the listed objectives), `acronym_ids`
(official appendix rows), `difficulty` (medium/hard), `scenario`, `constraints`, `exhibits` (table / log / text),
`tasks`, `debrief` (post-submission explanation), `source`, `content_review`.

## Task kinds

| Kind | Learner action | Grading | Partial credit |
|---|---|---|---|
| match | choose a choice for each item (dropdown / drag target) | per item; `solution` value may list several accepted choices | per item (not chance-corrected) |
| multi_select | select all that apply (optional `select_count`) | hit rate − false-alarm rate | select-all scores 0; over `select_count` scores 0 |
| order | arrange steps | (concordant − discordant pairs) / pairs, floored at 0 | reversed/random ≈ 0 |
| numeric | enter values (`$`, `,`, `%` accepted) | within `tolerance` | per field |
| rule_table | build ordered rules from selectable columns | simulate hidden `test_flows`, first match, `default_action` | allow-pass-rate × deny-pass-rate, capped at 50% if any forbidden flow is open; allow-all and deny-all score 0; a critical flow/pair scores 0 |

`grade(pbq, responses, partial_credit=True)` is deterministic; `partial_credit=False` is all-or-nothing per task.
Missing or malformed responses are graded as incomplete/incorrect, never crash. This includes non-string entries in
multi-select lists (each counts as a wrong selection) and order lists (the order is incomplete, 0), and non-numbers in
numeric fields (`None`, NaN, infinity, huge integers such as `10**400`, huge strings: 0 for that field) — PBQ scoring
audit PS-01..PS-03, `tests/test_pbq_scoring_hardening.py`.

### Rule-table least-privilege cap (PS-04, 2026-11-08)

`RULE_TABLE_OVERPERMISSIVE_CAP = 0.5` in `pbq.py`. If a submission allows **any** hidden test flow whose expected
result is deny (other than flows declared in `permitted_extra_allows`), the task earns at most 50% of its points.

- Why: product-of-pass-rates credit dilutes a forbidden flow among 43–145 deny flows. Before the cap a single
  pair-wide `allow X Y any` rule kept 88–95% of a task (e.g. PBQ-0001 T2 `allow user_lan db_server any` 7.61/8),
  above the 0.8 PBQ mastery fraction, while one missing required allow cost 11–25%. Opening a forbidden flow is a
  least-privilege (security) failure; missing an allow is an availability error. The cap keeps every
  over-permissive answer below the 0.8 mastery fraction for that task.
- Critical flows and critical pairs still score the task 0. Missing required allows keep their existing partial
  credit (allow pass rate) when nothing forbidden is open. Strict mode (`partial_credit=False`) is unchanged: any
  wrong flow already scores 0. Reference solutions and declared permitted extra allows keep full marks.
- Feedback gets a visible "Least privilege: ..." problem row naming the opened flows.
- Measured (ref + one pair-wide rule, before → after): PBQ-0001 T2 `user_lan→db_server any`,
  `web_server→internet any`, `mgmt_lan→internet any`, `db_server→mail_relay any` 7.6138 → 4.0 /8; PBQ-0013 T2
  `dmz→internet any`, `mgmt→internal any` 5.2941 → 3.0 /6; PBQ-0034 T2 `staff→internet any` 5.5385 → 3.0,
  `voip→staff any` 5.4615 → 3.0 /6; PBQ-0067 T2 `resolver→internet any`, `staff→iot any` 5.4894 → 3.0 /6.
  Dropping one required allow is unchanged (e.g. PBQ-0001 T2 6.8571/8).
- Historical stored PBQ scores in `pbq_history.json` are **not** regraded; they keep the score recorded at the time.

## Validation guarantees (`validate_pbq`)

- Mapping: concepts exist and belong to listed objectives; acronym IDs exist.
- Every item/choice/field/flow has an explanation; solutions reference real choices; multi-select solutions are
  not "everything"; order solutions are permutations.
- rule_table: the `reference_solution` scores full marks, and **widening any one or two fields of any reference
  rule to `any` must lose credit** unless declared in `permitted_generalizations` with a rationale. This is the
  least-privilege check on the hidden flows themselves.

## Exam mode

`public_view(pbq)` removes `solution`, `explanations`, `test_flows`, `reference_solution`, `tolerance`,
`answer`, `debrief` and review metadata, and shows order items in a deterministic shuffled order that never
equals the solution. Tests walk the whole view for secret keys.

## History

`create_pbq_attempt` → `data/user/pbq_history.json` (separate from MCQ history so PBQ partial scores never
dilute MCQ evidence or spaced review). Mode `practice` or `mock_exam`; confidence is asked before feedback.

Since 2026-11-08 (Codex CX-1) each attempt also stores `item_results` (`pbq.subitem_results`):
`{task_id: {subitem_id: true|false}}`, one entry per scored subitem plus `"__task__"` (the whole task fully correct).
Older attempts lack it and therefore give no concept-specific mastery evidence.

## Subitem concept mapping (mastery policy v6, CX-1)

PBQ concept evidence comes ONLY from correctly answered, scored subitems mapped to a concept. The reviewed mapping
lives in `src/security_plus_engine/data/pbq_subitems.json` (installed by the coordinator from
`docs/completion/mastery-repair/pbq-subitems.reviewed.json`; absent file = PBQs give no concept evidence):

```json
{"items": {"PBQ-0073": {"T1": {"F2": {"concepts": ["2.2-C04"], "level": "application"},
                               "F13": {"concepts": []}}}}}
```

- Subitem IDs by task kind: `match` item IDs, `multi_select` choice IDs, `order` step (item) IDs, `numeric` field
  IDs, `rule_table` test-flow IDs. A subitem is correct when: match - the chosen choice is accepted; multi_select -
  selected exactly if it should be (all false when nothing is chosen or the task is over-selected); order - the step
  is at its reference position (all false when incomplete); numeric - within tolerance; rule_table - the flow gets its
  expected action (all false when no rule is entered or the task scores 0 for a critical/structural failure).
- `level` is the reviewed cognitive level the subitem evidences: `application` or `advanced`. An empty `concepts`
  list means deliberately unmapped (no evidence). Every concept must be one of the PBQ's own `concept_ids`.
- `mastery.validate_subitem_map(data, pbqs, concept_ids)` reports unknown PBQs, tasks or subitem IDs, non-list
  concepts, foreign or unknown concepts and invalid levels; `tests/test_codex_fixes.py` runs it on the installed
  file and on the staged reviewed file.
- Mastery (`mastery.pbq_subitem_results`): the FIRST attempt on a reviewed PBQ gives at most one item (the PBQ ID)
  per concept and level: every mapped subitem correct with confidence "sure" = sure-correct; all correct but not
  "sure" = correct, unconfident (never demonstrates); any mapped subitem wrong or missing = a miss. The PBQ
  performance dimension uses the fraction of the concept's mapped subitems answered correctly. Aggregate task scores
  and the whole-PBQ fraction are never concept evidence. `data/pbq_subskills.json` (task level) is kept only for
  remediation targeting (`adaptive_session.after_pbq`) and for reproducing policy v5.
- Policy v7 (final audit FA-02, 2026-11-08): subitems answered right only by leaving them alone
  (`pbq.omission_subitems`: multi-select choices that should NOT be selected, rule-table flows expected deny) are
  never positive evidence; they are left out when right and are still a miss when wrong (the distractor selected,
  the flow allowed). A should-select subitem marked right inside a task whose score is 0 (select-everything,
  allow-everything, a random order) is left out too. `item_results` still records every subitem as before; the rule
  is applied when mastery reads it, so older attempts are reinterpreted without migration.
