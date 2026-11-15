# FL-14 correction cycle r4: dispositions for the re-review advisory-fl14r3-20261115 (2026-11-15)

**Status of every item: FIXED BY THE IMPLEMENTER, NOT CLOSED.** A finding closes only when an independent re-review
confirms it. All ten modules stay `agent_draft` (AI-written, not independently reviewed, not human-verified).

Method (owner directive, r4): every flagged claim was swept across **every field type** of all ten modules
(definitions, explanations, examples, misconceptions, exam cues, comparisons, summaries, worked examples, exercise
items) with broad patterns, not only the quoted sentence; the sweep was rerun on the live modules after applying, and
none of the flagged phrasings remains in any field. Applied with the corrected tool as r4 staged files
(`staged/objective_X_Y-r4.json`; 3.4 had no open finding); hashes in `applied.json`.

Regression evidence: `tests/test_fl14_lessons.py` `AdvFl14RCorrectionTests` (one test per content finding plus a
definitions-lock test; all 15 confirmed FAILING on the r3 checkpoint `f03bcdb` content and passing now) and
`ToolTests` (7 r4 tests, confirmed failing against the r3 tool before the fix). The r3 per-finding tests
(`AdvFl14CorrectionTests`) still pass: previously resolved findings stay resolved.

| Finding | Sev. | Disposition | Changes (all fields swept) | Source | Check |
|---|---|---|---|---|---|
| ADVFL14R-01 | med | fixed (**definition change**) | 3.1-C01 definition (recorded), example, misconception, exam cue; C05 misconception; C27 example; C32 explanation; "On-premises vs cloud" comparison point; summary: cloud is an on-demand model; renting is public cloud; private cloud may be organization-run | NIST SP 800-145 | `test_r01` |
| ADVFL14R-02 | med | fixed | 3.1-C11 explanation and example: resource limits common in embedded RTOS deployments, not inherent; controls tested against timing | QNX system architecture (cited) | `test_r02` |
| ADVFL14R-03 | med | fixed | 3.2-C09, C13 explanations; C10, C13 examples; C10 misconception; "Inline/active vs tap/passive" and "IDS vs IPS" comparison points: inline drops directly, out-of-band sensors can request resets/blocks through other devices | NIST SP 800-94 §4.3.3–4.3.4 | `test_r03` |
| ADVFL14R-04 | med | fixed | 3.2 "TLS vs IPsec" comparison point; C26 exam cue: IPsec confidentiality only with ESP encryption | RFC 4301 §3.1, RFC 4303 | `test_r04` |
| ADVFL14R-05 | med | fixed | 3.3-C22 both misconceptions, exam cue; comparison point: recovery only through the authorized tokenization system (vault mapping or protected key) | PCI SSC Tokenization Product Security Guidelines | `test_r05` |
| ADVFL14R-06 | med | fixed | 3.3-C01 misconception, exam cue; summary: law, regulation or binding industry rules | PCI SSC FAQ 1004 | `test_r06` |
| ADVFL14R-07 | med | fixed | 3.3-C16 misconception; C17 example; pre-existing 3.3 worked example 2 ("laws of wherever it is stored"); 5.4-C14 example: location/residency are factors, targeting under Art. 3(2) | GDPR Art. 3, EDPB 3/2018 | `test_r07` |
| ADVFL14R-08 | med | fixed (**definition change**) | 5.3-C09 definition (recorded); example ("binding commitments") | UK KAM guide; US State Dept guidance | `test_r08` |
| ADVFL14R-09 | med | fixed | 5.5-C06 exam cue, misconception; summary: regulatory examinations are authority-driven; examination also covers commissioned engagements (SOC 2) | AICPA SOC 2 description criteria | `test_r09` |
| ADVFL14R-10 | low | fixed | 5.6-C16 last sentence; pre-existing 5.6 worked example 1 (scenario "prove the effort works", analysis "trending down") | NIST Phish Scale research | `test_r10` |
| ADVFL14R-11 | med | fixed | tool: journal states prepared/committed/rolled_back; `recover()` finishes a committed or rolled-back batch, rolls back only a prepared one after verifying every needed backup (missing backup: raises, keeps recovery material); journal written atomically and removed last | Python `os.replace` contract | `ToolTests` r4 recovery tests |
| ADVFL14R-12 | med | fixed | tool: every existing record row validated (type, required fields, sha256 format, ISO date, definition_changes list) and per-target continuity (latest row's `sha256_after` = current bytes) before any write; production record (21 rows) validates | repository record consumer | `ToolTests` malformed/continuity test |
| ADVFL14R-13 | med | fixed | 5.2-C18: KRIs can be leading or lagging, interpreted against thresholds (restores the pre-FL-14 leading/lagging teaching) | HHS quantitative risk management guidance | `test_r13` |
| ADVFL14R-14 | low | fixed (restored teaching) | 5.1-C29: a processor deciding purposes and means can be treated as a controller | GDPR Art. 28(10) | `test_r14` |
| ADVFL14R-15 | low | fixed (restored teaching) | 3.3-C07, C08, C11: course labelling convention restored (private = personal data, confidential = business information, choose the most specific label); "personal details" and "employee records" examples corrected | Microsoft classification taxonomy guidance (cited) | `test_r15` |
| ADVFL14R-16 | low | fixed (restored teaching) | 5.1-C16: playbooks exercised or tested periodically and updated after exercises and incidents | NIST SP 800-61 Rev. 3 | `test_r16` |
| ADVFL14R-17 | low | fixed | tool: the self-review note is generated from the operations actually performed (counts per field, key changes, definition changes); states "Definitions and source references were preserved" only when true | staged r3/r4 operations | `ToolTests` review-note test |

**Definition changes (2, owner-authorised scope).** Machine-readable records with objective, concept, finding,
original, replacement, reason, source and verification status: `definition-changes-r4.json` (also in the
`applied.json` rows). The tool accepts a definition change only for (3.1-C01, ADVFL14R-01) and (5.3-C09,
ADVFL14R-08); `test_definitions_are_locked_except_recorded_finding_named_changes` checks that every other definition
equals its pre-FL-14 text.

**Locked definitions left as they are (not named by any ADVFL14R finding; disclosed, not edited):** 3.2-C10 ("at most
it can attempt to reset sessions", omits requesting blocks through other devices), 3.3-C01 ("laws or regulations",
narrower than the corrected explanation), 3.3-C22 ("for example, a token vault", acceptable), 5.5-C06 ("by an
external authority such as a regulator", matches the objective's External context). If the re-review judges any of
these material, a further owner-approved definition edit is needed.

**Answer keys.** No graded question-bank key changed; no lesson-exercise key changed in r4.
