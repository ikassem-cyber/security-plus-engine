# PBQ correctness and scoring remediation (FL-11a, started 2026-11-12)

**Why.** Three read-only Codex content reviews (advisory, NOT formal cycles) covered all 77 PBQs:
`codex/advisory-pbq-20261112-result.md` (seeded sample of 24), `advisory-pbq-b1-20261112-result.md` (26) and
`advisory-pbq-b2-20261112-result.md` (27). Verdicts: **33 CORRECT, 22 DEBATABLE, 22 WRONG; 42 findings** (9 high).
The earlier AI audit (`docs/completion/pbq/audit.md`, 2026-11-09) had reported 0 defects; it did not probe
misconception answers against the grader, which is how most WRONG verdicts were found.

**Status of this evidence.** AI review only (Codex), checked by the coordinator (also AI) against the cited primary
sources. Not SME or human verification. Nothing below has been applied yet.

**How fixes are applied.** Every PBQ change goes through `tools/replace_pbq.py`, which writes an invalidating revision
row in the same atomic commit (`content_versions.commit`). Consequence the owner should know: any PBQ content change,
including an explanation-only change, makes earlier attempts at THAT PBQ historical practice (they still schedule
reviews; no current mastery credit). This is the existing rule (a PBQ has one fingerprint covering everything the
learner sees; a non-invalidating PBQ row is refused, advisory ADV-03), not a new decision.

## Triage (coordinator verdict on each finding)

Classes: **ORD** order-task prerequisite not enforced (engine feature + data) · **RT** rule-table requirement not
enforced · **KEY** keyed answer or graded data changes · **EXPL** explanation/debrief/option wording only · **CON**
declared concepts not assessed.

| Finding | PBQ / task | Class | Coordinator check | Plan |
|---|---|---|---|---|
| ADVP-06, ADVP1-01, ADVP2-01 | 0024 T1, 0069 T3, 0002 T3, 0005 T2, 0016 T3, 0019 T2, 0020 T3, 0029 T2, 0031 T1, 0037 T1, 0038 T2, 0041 T2 (2 pairs), 0048 T1, 0071 T2 | ORD (high) | agree: each violated step is a stated or standard prerequisite (NIST SP 800-86 §5.2.1.3 volatile data; 800-61r3 contain→eradicate, verify→reconnect; 800-53 CM-3 approve→implement; 800-128 test→deploy; 800-34r1 recovery dependencies; CA/B BR validate→issue) | engine: optional `must_precede` pairs on order tasks (a breached pair zeroes the task, feedback names it; disclosed in the prompt); data: add pairs per task |
| ADVP-01 | 0001 T2 | RT (high) | partly agree: the 5 `permitted_extra_allows` were a reviewed design choice (public web over HTTPS) but are not disclosed to the learner, contradicting "block every connection not required" | disclose the permitted paths in the requirement text, or remove them and add deny tests (decide at staging; either is a graded change) |
| ADVP-12 | 0065 T1 | RT (medium) | agree: the explicit "every rule names cat01" constraint is unenforced | engine: optional `required_endpoint` on rule tables (rows naming neither side rejected); data |
| ADVP-13 | 0067 T2 | RT (high) | agree: `allow iot internet https` permits DoH to any resolver (RFC 8484) | data: vendor_cloud / upstream_dns destinations + deny tests |
| ADVP-07, ADVP-08 | 0046 T2 N01; T1 S03 | KEY / EXPL | agree (RFC 8446 §4.2.1, §4.2.9 psk_ke) | add the TLS 1.2 client requirement; fix S03 wording |
| ADVP-09 | 0054 T2 x3 | KEY | agree (internal inconsistency) | reword the task as proposed |
| ADVP-10, ADVP-14 | 0055 T2, T3 | KEY | agree (AWS security groups; answer-distribution cue) | add ingress exhibit; rebalance T3 |
| ADVP-11 | 0058 T1/T2 | KEY | agree (regime unnamed; NYDFS distinguishes certification from acknowledgment) | name the regime, key acknowledgment of noncompliance |
| ADVP2-07, ADVP2-08 | 0045 | KEY (medium) | agree: RTO is a maximum (NIST SP 800-34r1 §3.2.1); 99.43 must not pass at two decimals | key ORD `rto`; tolerance 0.0001 |
| ADVP2-09 | 0048 T1 | KEY | agree | fix order + approval gate (with ORD) |
| ADVP2-04 | 0042 T1–T2 | KEY | agree (menu discloses the diagnosis) | add distractor remediations |
| ADVP2-10, ADVP2-15 | 0049 L05; 0071 Q9 | KEY/EXPL | agree (evidence vs proof) | reword or rekey as proposed |
| ADVP2-11 | 0051 Q1 | KEY | agree (30-day retention unstated for the accepted option) | state the retention in the option or rekey |
| ADVP2-12 | 0060 T3 r5res | KEY (high) | agree: expenditure ≠ available resources (NIST SP 800-30r1 App. D) | remove r5res from the solution |
| ADVP2-17, ADVP2-18 | 0077 T2 | KEY/EXPL | agree | fix residency premise; masking/hash wording |
| ADVP2-20 | 0080 T1 W5 | KEY (high) | agree: serverless platforms can host long-running web services | accept paas and serverless; fix W1 wording |
| ADVP-02, -03, -04, -05; ADVP1-02, -03, -04, -05, -06, -08; ADVP2-02, -03, -05, -06, -13, -14, -16 | 0004, 0014, 0015, 0010, 0005/0017, 0017, 0031, 0032, 0006, 0036, 0042, 0043, 0044, 0064, 0068, 0076 | EXPL (medium/low) | agree on each (RFC 8907 §10.1; PCI SSC tokenization; process tokens; NIST SP 800-83; HTTP 500 is not proof; issuer=subject is not proof of self-signature; servers may omit the root; headers can be forged; ECDSA key exposure ≠ decrypting (EC)DHE traffic; trusted firmware restore; possession+possession is not MFA; ephemeral storage; signature present ≠ verified; overwrite-formatting; NIST SP 800-207 location as a signal; PSK modes; vendor diversity limits) | rewrite as proposed (graded change under the PBQ rule above) |
| ADVP1-07, ADVP2-19 | 0007, 0049, 0073 concept_ids | CON (low) | agree in substance | **owner decision** (removing a declared concept moves mastery attribution, like Q5124/Q5233: P-11) |

## Order of work
1. Engine: `must_precede` (order) and `required_endpoint` (rule table), failing-first tests; no existing PBQ changes
   behaviour (fields absent → identical grading; `pbq_regrade_problem` unchanged for old attempts).
2. Stage replacements in `docs/completion/pbq-fixes/staged/` (one file per PBQ, exact before/after), each validated
   by the `new_pbqs` gate in memory.
3. Independent read-only Codex re-review of the staged replacements.
4. Apply with `tools/replace_pbq.py` (records rows), regenerate reports, `content_baseline --check`, suites.

## Staging log

**2026-11-12, step 2 (staging; nothing applied).** 42 revision files in `staged/` (`PBQ-xxxx.json`, replace_pbq REVISION
format plus `findings`, `changes` with exact before/after and a source per change, and `probes`). Built from the live
records; no file under `src/` or `data/user/` was touched and `tools/replace_pbq.py` was not run.
`tests/test_pbq_fix_staging.py` checks each file: replace_pbq's `new_pbqs.check` gate against the other live PBQs,
reference full marks, every probe met on the staged record and not met on the live one, a live-vs-staged diff that
touches only the listed paths, and unchanged concept/objective/acronym IDs (CON findings untouched).
- ORD (`must_precede` + learner-visible `prerequisite_rule`): 0002, 0005, 0016, 0019, 0020, 0024, 0029, 0031, 0037,
  0038, 0041 (2 pairs), 0048, 0069, 0071 (the about-to-roll-over log first). 0048 also gets the review's local
  "search after verdict" constraint and a new `approve` step (not yet in `pbq_subitems.json`).
- RT: 0001 discloses the five permitted HTTPS paths (grading unchanged by design); 0065 `required_endpoint: cat01`;
  0067 new `vendor_cloud`/`upstream_dns` destinations, 36 new deny flows (F57–F92; count corrected in round 2),
  critical pair iot->internet, disclosed `permitted_extra_allows` (internet->new zones, proxy HTTP/HTTPS to them).
- KEY: 0045 (ORD keyed `rto`, avail tolerance 0.0001), 0055 (ingress stated; D09/D12 made real errors), 0060 (r5res
  removed), 0080 (W5 accepts serverless), 0042 (5 distractor remediations), 0046/0051/0054/0058/0077 (premise or
  wording fixes; keys unchanged), 0049/0071 Q9.
- EXPL: 0004, 0006, 0010, 0014, 0015, 0017, 0032, 0036, 0043, 0044, 0064, 0068, 0076.
- Also staged, outside the triage row: 0078 (ADVP2-10 names it; the triage row lists only 0049 L05). Drop if not wanted.
- Metadata: 0001 and 0002 have no `competency`, which the gate requires; staged as `firewall_acl` / `log_analysis`
  (owner may change).
Next: step 3 (independent re-review of `staged/`).

**2026-11-12, round 2 (Codex `advisory-pbqfix-20261112-result.md`, ADVPF-01..08; nothing applied).** The 22 ACCEPTed
files were applied by the coordinator (`staged/applied/`, not edited). The 20 REVISE files were rebuilt from the live
records (build script in the session scratchpad):
- ADVPF-01: every order task now declares all mandatory dependencies (Codex pairs plus a few the scenario states:
  0020 S2<S3, 0029 prep<switch kept, 0031 prep<detect and detect<analyze, 0048 o5<approve). Each prerequisite rule
  states them plainly. For 0019, 0041 and 0069 the dependencies leave a single valid order; those dependencies come
  from the dependency table, the prompt ("each step depends on the one before it") and the decommissioning standard.
  Each new Codex probe scores 0 staged (live 2.2-2.7857).
- ADVPF-02: staged `subitems` entries (proposed `data/pbq_subitems.json` rows; replace_pbq does not write this file)
  for 0048 `approve` (4.7-C03) and 0067 F57-F92 (4.5-C02 and 4.5-C04, plus 4.5-C19 for DNS and IoT-HTTPS flows).
  These concepts were already declared on each PBQ.
- ADVPF-03/04 (0067), ADVPF-05 (0077), ADVPF-07 (0031), ADVPF-08 (0048): Codex wording adopted.
- ADVPF-06 decided on the merits. One-best-answer: 0038 N4 (the prompt says "most specifically"; the note is
  reworded and keyed `legacy`). Both answers kept: 0004 (explicit value = keep), 0051 Q1, 0068 E2 and 0080 W5 (the
  prompt now says fully equal alternatives are accepted), and 0054 P5 (the charter itself makes playbooks
  procedures; no change). The reasons are in each file's change `source` or `decisions`.

**2026-11-13, rounds 2-4 applied (all 42 revisions live).** Round 2 (`codex/advisory-pbqfix2-20261112-result.md`):
13 ACCEPT applied via `tools/replace_pbq.py` (review `review-advisory-pbqfix2-20261112.json`): 0002 0004 0005 0016
0019 0029 0031 0051 0054 0067 0068 0077 0080; PBQ-0067 subitem rows F57-F92 installed in `data/pbq_subitems.json`
(36 added, none changed; `validate_subitem_map` clean). 7 REVISE (ADVPF2-01 high: further mandatory input/completion
dependencies; ADVPF2-02 medium: 0041/0069 notes narrated the full order) rebuilt with Codex's exact proposals.
Round 3 (`advisory-pbqfix3-20261113-result.md`): 6 ACCEPT applied (0020 0024 0038 0041 0048 0069; PBQ-0048 `approve`
subitem row installed); 1 REVISE (ADVPF3-01 high: PBQ-0037 deployment could precede the affected-system list) fixed
with Codex's exact proposal. Round 4 (`advisory-pbqfix4-20261113-result.md`): PBQ-0037 ACCEPT, 0 open findings,
**Overall verdict: PASS**; applied. Ledger: 82 rows; `content_baseline --check` agrees; reports regenerated.
Evidence status: AI review only (Codex), coordinator-checked; not SME or human verification. Consequence for the
learner: earlier attempts on all 42 revised PBQs are historical practice (schedule reviews, no current credit).
Observation for the owner: with complete prerequisite sets most order tasks now leave only one (or few) orders with
any credit (Codex permutation checks: e.g. 0024 T1 1 of 5,040; 0037 T1 3 of 720), so these tasks are effectively
all-or-nothing; Codex found no over-strict declaration. Still open: CON findings 0007/0049/0073 (owner, P-11).
