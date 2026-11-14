# PBQ scoring audit (final run, 2026-11-08)

An independent, read-only audit by an AI agent. This is not SME verification. The findings are in
`review-pbq-scoring.json` (PS-01 to PS-19). No PBQ data or engine code was changed.

## Scope

- **Mechanical checks:** all 77 live PBQs, 209 tasks (112 match, 61 multi-select, 18 order, 12 numeric, 6 rule tables).
  The probe script ran from a fresh `mktemp -d` scratch directory outside the repository, with `PYTHONPATH=src`.
- **Judgement review (26 PBQs):** the 18 final-run PBQs (PBQ-0063 to PBQ-0080), plus 8 older PBQs picked with
  `random.Random(77)`: PBQ-0008, 0013, 0016, 0017, 0021, 0054, 0055 and 0059.

## Counts

| Severity | Count | IDs |
|---|---|---|
| Critical | 0 | - |
| High | 2 | PS-04 (engine: rule-table severity inversion), PS-05 (PBQ-0001 T2 dilution) |
| Medium | 7 | PS-01, PS-02, PS-03 (grader raises on invalid input), PS-06 (PBQ-0013), PS-08 (PBQ-0034), PS-10 (PBQ-0067), PS-18 (mastery overstated by rule tables) |
| Low | 10 | PS-07, PS-09, PS-11, PS-12, PS-13, PS-14, PS-15, PS-16, PS-17, PS-19 |

## Mechanical results

| Check | Result |
|---|---|
| Reference scores full marks (partial and strict) | PASS 77/77 |
| Empty submission scores 0; select-all, reversed order, allow-all and deny-all score 0 | PASS |
| 41,800 random valid submissions (seed 77, 200 per task) never exceed the reference | PASS, 0 violations |
| Partial credit is monotonic (230,597 single fixes) | PASS, 0 violations |
| Strict mode is all-or-nothing | PASS |
| Invalid input never raises | **FAIL**: 418 cases in 91 tasks (multi-select 61, order 18, numeric 12). No invalid input ever scored above 0. |
| `public_view` (3 seeds): no secret keys, no explanation or debrief text, order never shown in solution order | PASS |
| Graded cross-task leak above 25% (multi-select per task and union; match split heuristic) | PASS, 0 cases. The PBQ-0042 gap is closed in the live data. |
| `undetected_extra_allows(strict=True)` | PASS, [] for 6/6 rule tables; probe status `probed` 6/6 |
| Critical pairs × every service, and critical flows, zero the task | PASS, 93 pairs |

## Main issues

1. **Rule-table severity inversion (PS-04, PS-05, PS-18; high).** Dropping one required allow costs 11–25% of the
   task. Opening a forbidden, non-critical flow costs 0.7–2.3%. A single `allow X Y any` rule on a non-critical
   pair keeps 88–95%. On PBQ-0001, `allow user_lan db_server any` and `allow web_server internet any` each keep 95%.
   On PBQ-0001, three such rules together still score 0.883, which is above the 0.8 mastery fraction. Partial credit
   is also on in the mock exam. This is the open "dilution" decision in `pbq-known-gaps.md`. The probe shows it
   affects all six rule tables, including the final-run PBQ-0065 and PBQ-0067. The JSON lists data-only fixes
   (more critical pairs) for PBQ-0001, 0013, 0034 and 0067.
2. **Grader robustness (PS-01 to PS-03; medium).** Three inputs make the grader raise an error instead of scoring 0:
   - A list or dict inside a multi-select response (TypeError).
   - Mixed types or None in an order response (TypeError).
   - A huge integer in a numeric response (OverflowError).

   The UI widgets cannot send these values, but API, JSON and mock-exam callers can. Each fix is a one-line guard.
3. **Numeric edge cases (PS-11, PS-12; low).**
   - PBQ-0045 accepts 99.43 but rejects 99.45, because of a float boundary at tolerance 0.01.
   - The entry "20,0" is read as 200.

## Judgement summary (26 PBQs)

- All scenarios and exhibits were realistic and self-consistent. No factual errors were found in any explanation.
- Every item has one defensible answer. Two items carry low-risk wording: PBQ-0073 F2 (a QR code keyed as
  "image-based") and PBQ-0078 A6 (isolating the file server when the encrypting host may be a client).
- Partial-credit weights for match, multi-select, order and numeric tasks are sensible. Rule tables are not (see
  above).
- All concept IDs resolve. Two PBQs map concepts that are only distractors or only touched indirectly (PBQ-0064
  implicit trust zones; PBQ-0066 power/compute).
