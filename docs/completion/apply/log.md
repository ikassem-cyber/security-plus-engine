# W-APPLY log (2026-11-09)

Agent: W-APPLY (Claude Code; AI agent). Applies ONLY independently reviewed / approved content through the existing
pipelines. No git commits, no installs. `data/user/` is never read or modified; sha256 checked before and after.
Helper scripts (packaging / exact-match application only) live in the session scratchpad
(`/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/`):
`apply_all.sh`, `apply_lessons.py`, `split_pbq.py`, `merge_subitems.py`, `build_families.py`, `combine_rounds.py`,
`status_updates.py`, `fix_*.py`. Every step was first rehearsed on a scratch copy of the tree (no `data/user/`),
including the full core, web and attainability runs, before it was applied to the live tree.

## Hashes before
- `5bc5c31dd0b64a295ce9f597c03c6e2deb33908b0b91dae373bc9c67b34857ec  data/user/progress.json`
- `aa06d385b56e9a7f59e78a59436176443db663801c7d68fde7eab76349e1750a  data/user/study_history.json`

## Step 0 — full core baseline (unchanged tree)
- Command (fresh temp cwd): `python3 -m unittest discover -s /home/kassemi/projects/security-plus-engine/tests -t /home/kassemi/projects/security-plus-engine`
- Result: `Ran 1330 tests in 4461.942s` / `OK (skipped=64)`. No harness drift; nothing changed.

## Step 1 — CX-8 corrections (`apply_all.sh ROOT 1`)
- Batches copied (originals kept as history) to the path `tools/seed_content_revisions.py` scans:
  `docs/completion/mastery-repair/revisions-cx8-cyod.json` + `review-revisions-cx8-cyod.json`,
  `revisions-cx8-batch2.json` + `review-revisions-cx8-batch2.json` (as cyod-review §4 prerequisite 1).
- `PYTHONPATH=src python3 tools/apply_revisions.py <batch> <review>`: CYOD applied 9 (Q0916, Q0865, Q0869, Q0870,
  Q0914, Q4436, Q2484, Q5429, Q6211), rejected 0; batch 2 applied 2 (Q0978, Q3012), rejected 0. Keys/IDs unchanged
  (tool-enforced); only Q0916's fingerprint changes.
- `src/security_plus_engine/data/content_revisions_overrides.json`: Q0916 override added with the exact text from
  `cyod-review.json` (`invalidates_prior_evidence: true`); `tools/seed_content_revisions.py` regenerated
  `content_revisions.json` (+1 row: Q0916, reviewed_override, invalidated fingerprint sha256:8e867f67050e73b6).
- Lesson text (`apply_lessons.py`: every `from` must equal the live value; concept index checked): 19 edits in 7
  files — objective_4_1 (4.1-C20 definition/explanation/misconception/exam_cues with the reviewer's cue wording,
  source_refs, new source nist-sp800-124r2, diagram text + text alternative, comparison point), objective_4_6
  (4.6-C25 definition; 4.6-C14 cue, reviewer wording), objective_3_4 (3.4-C15 cue), objective_2_4 (2.4-C39
  explanation with the reviewer's attributed wording, cue, definition widened per reviewer), objective_5_1 (5.1-C30
  misconception + cue, reviewer wording), objective_2_5 (2.5-C13 explanation), objective_5_2 (5.2-C35 optional cue,
  approved). definition_basis unchanged everywhere.
- Test data update: `tests/test_codex_fixes.py` pinned override set + stem-only tuple gain Q0916 (justification: the
  reviewed Q0916 override is now installed; cyod-review §4 prerequisite 2).
- New file `docs/completion/cx8/status-updates.json` (history not rewritten; each `from` status checked against the
  original record): 1.2-C37 VERIFIED→PARTIALLY VERIFIED; 2.4-C39 VERIFIED→PARTIALLY VERIFIED; 2.5-C13
  UNVERIFIED→PARTIALLY VERIFIED; 4.6-C25 PARTIALLY→VERIFIED (condition met: definition edit applied); 5.5-C01 hold +
  attestation source; 4.6-C14 hold; 4.1-C20 CONTRADICTED→PARTIALLY VERIFIED (resolved, cyod.md l.70); new text
  hashes recorded for edited definitions; 7 record fixes from independent-recheck-d3d5 (3.3-C13 page 154→344 + note,
  5.1-C11 and 5.3-C07 stale 404s, thin quote sets 5.1-C32 / 5.4-C18 / 5.3-C18, 5.1-C30 → batch 2).

## Step 2 — PBQs (`apply_all.sh ROOT 2`)
- `split_pbq.py`: one REVISION file per PBQ (`docs/completion/pbq/staged/pbq-improve-r1-PBQ-00NN.json`, content
  copied from pbq-improve-r1.json).
- `PYTHONPATH=src python3 tools/replace_pbq.py <revision> docs/completion/pbq/staged/pbq-improve-r1-review.json` for
  PBQ-0004, 0005 (3 reviewer edits), 0006 (1 reviewer edit), 0008, 0045, 0058: 6 replaced, gate PASS each; logged in
  `docs/completion/installed-pbqs.json` ("replaced").
- `merge_subitems.py`: staged subitem map merged into `src/security_plus_engine/data/pbq_subitems.json` and
  `docs/completion/mastery-repair/pbq-subitems.reviewed.json` with the reviewer-required PBQ-0006 fix (T2 V1..V10 →
  `{"concepts": []}`; T3 V8 level → application); `mastery.validate_subitem_map` = [] for both (atomic, mode kept).
- `docs/completion/pbq-known-gaps.md`: stale PBQ-0042 "open" entry corrected to FIXED (replacement pbq-f0042 is live:
  12 T1 / 12 T2 rows; defect register says Fixed).
- Test data updates: `tests/test_pbq.py::test_numeric_parsing_tolerance_and_types` — the old PBQ-0006 T1 numeric task
  is frozen verbatim as an in-test fixture (the reviewed replacement has no numeric task); assertions unchanged.
  `tests/test_acronym_coverage.py::test_pbq_mappings_flow_through` — RAID now flows through PBQ-0051 (PBQ-0006 was
  re-targeted to 2.3 and no longer covers RAID).

## Step 3 — scenario families (`apply_all.sh ROOT 3`)
- `build_families.py` → `src/security_plus_engine/data/scenario_families.json` from both v5 `install_format`
  blocks (unchanged): 561 families (211 D1/D4 + 350 D2/3/5), 1,421 members, 947 links (285 SAME_FAMILY, 662
  GROUPED_AMBIGUOUS) with class, per-source `link_class_note`s and a combined note; D2/3/5 links gain the `family`
  they lie in (computed) and every link its `source`. Validated by `evidence.validate_families` +
  `validate_family_links`; `evidence.load_families()` reads 1,421 members; `family_metadata`: 102
  confirmed_dependency, 459 precautionary_grouping.
- Test state/data updates (the install was the pre-condition those assertions recorded):
  `test_independence_gate.ProposedFamilyFileTests.test_parses_and_is_not_installed` and
  `test_cyc8_evidence.FamilyLoaderTests.test_artefact_loads_from_a_temp_copy` — "not installed" replaced by "installed
  and contains this artefact's families exactly" (stricter). `test_cyc7_evidence`: the CYC7-02 control pair
  Q1733/Q1734 is now one family (FAM-D235-0182, the CYC8-04 case) → control uses Q1733 + Q3771 (same concept/level,
  distinct units); CYC7-06 control "no family file" now passes `families={}` explicitly. `test_b2_adaptive`
  (2 tests): fixture items chosen from distinct independence units (`evidence.unit_map`) instead of the first IDs,
  which are now one family; assertions unchanged.
- `tests/test_independence_gate.py`: OK (in the full run below).

## Step 4 — reviewed gap items (`apply_all.sh ROOT 4`; `PYTHONPATH=src python3 tools/mr_install.py STAGED REVIEW`)
- gap-d14-r1: 55 installed (54 approve + Q6831 minor edit; 11 revise left out) → domain_all_gap_d14_r1.json.
- gap-d14-r1-rev2: 11 (incl. Q6848 minor edits) → domain_all_gap_d14_r1_rev2.json. D1/D4 total 66.
- gap-d235-p1-r1 / r2 / r3: 47 / 11 / 4 = 62.
- Part 2: r2's approved subset fails the key-position gate alone (as its review stated; the reviewer verified the key
  gate on the combined 59), so `combine_rounds.py` packaged the approved items of r1+r2+r3 (records and verdicts
  copied unchanged, incl. Q7027 and Q7051 minor edits) as `docs/completion/staged/gap-d235-p2-combined{,-review}.json`
  → 59 installed (domain_all_gap_d235_p2.json). OPEN gaps not installed: Q7003, Q7013, Q7034, Q7036.
- Part 3 (coordinator addendum): r1 69 + r2 12 packaged the same way (`gap-d235-p3-combined`) → 81 installed
  (domain_all_gap_d235_p3.json). Q7152 rejected → OPEN gap, not installed.
- Levels recorded from the reviewers' `evidence_level` (staged + live evidence_levels.json). Total step 4: 268.
- `bash tools/regenerate_reports.sh`: "reports regenerated".
- File modes: no existing file under src/docs/tests changed mode; new files 644.

## Step 5 — reports + full suites on the final tree (fresh temp cwds)
- `bash tools/regenerate_reports.sh` → "reports regenerated".
- Core: `Ran 1330 tests in 4111.556s` / `FAILED (failures=1, skipped=64)`. The single failure is
  `test_final_audit_fixes.FA02OmissionNeverPositiveTests.test_installed_bank_stays_complete` (`717 != 718`): with the
  families installed, **5.1-C20 understanding** has only 1 independence unit (Q1487 and Q4750 are both in
  FAM-D235-0110; its gap item Q7013 is a recorded OPEN gap, not installed) → `insufficient_reviewed_items`. A genuine
  data gap, NOT fixed by relaxing the test. Needs one new independently reviewed 5.1-C20 understanding item.
- Web (`.venv-web`, `-p 'test_web*.py'`): `Ran 80 tests in 253.321s` / `OK (skipped=1)`.
- Browser (`bash tools/run_e2e.sh`): `Ran 26 tests in 232.307s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- Attainability (`python3 tools/attainability_sim.py --jobs 6`; rewrote the committed
  docs/completion/mastery-repair/attainability.{md,json}): `total 4616/4628 intended dimensions reached; 2758 s`
  (before 4618/4628). strong 2312/2314 (was 2314): 5.1 98/99 (5.1-C20 understanding), 5.3 53/54 (5.3-C10
  application). improving 2304/2314 (unchanged total): gains 1.2 116/117, 1.4 131/131, 3.2 110/110, 4.6 114/114;
  drops 4.1 111/112 (4.1-C09 und.), 4.3 108/110 (4.3-C01 und., 4.3-C06 app.), 5.1 96/99 (5.1-C13 app., 5.1-C17 und.,
  5.1-C20 und.), 5.3 53/54 (5.3-C10 app.); unchanged misses 1.2-C05 und., 3.1-C25 und., 4.8-C12 adv. Statically
  unreachable: only 5.1-C20 understanding (the others are within-30-day spacing in the simulation). Nothing relaxed.

## Hashes after
- `5bc5c31dd0b64a295ce9f597c03c6e2deb33908b0b91dae373bc9c67b34857ec  data/user/progress.json` (unchanged)
- `aa06d385b56e9a7f59e78a59436176443db663801c7d68fde7eab76349e1750a  data/user/study_history.json` (unchanged)

## Not applied
- Q7003, Q7013, Q7034, Q7036 (p2 open gaps), Q7152 (p3 rejected). Optional PBQ-0057 / PBQ-0061 rewordings (not approved
  edits). Nothing committed.
