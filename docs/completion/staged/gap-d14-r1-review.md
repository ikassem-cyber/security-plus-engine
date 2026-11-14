# gap-d14-r1 — independent review (Q6800–Q6865)

**AI review, not SME review.** Independent AI agent; did not draft these items. Nothing is human_verified. Machine-readable verdicts: `docs/completion/staged/gap-d14-r1-review.json` (format consumed by `tools/new_items.py install` / `tools/mr_install.py`: `verdict`, `edits` {field, from, to}, per-item reviewer `evidence_level`).

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d14-r1.json` from a temp cwd: **passed: true**, item_problems {}, batch_problems []. Advisory: same_concept_key_warnings Q6809→Q0119 (upheld as a Rule-B conflict, see below); similar_items for 16 items reviewed individually. Dry run of this review (edits applied, 55 installable items) through `check()`: passed true, no problems. Nothing was installed; the staged file and bank were not modified.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 54 |
| approve_with_minor_edits | 1 |
| revise | 11 |
| reject | 0 |

Installable after review: **55**. Edit: Q6831 options[3] removes the stem echo '192-bit' from the key.

## Evidence level (reviewer vs drafter target)

| Level | Drafter targets | Reviewer, all 66 | Reviewer, installable 55 |
|---|---|---|---|
| foundational | 1 | 2 | 1 |
| understanding | 36 | 36 | 30 |
| application | 28 | 27 | 23 |
| advanced | 1 | 1 | 1 |

Agreement with target: 64/66. Disagreements: Q6807 (target application; genuinely understanding — three of four locations are plainly not vehicle-exposed), Q6848 (target understanding; genuinely foundational — defines a term). Both are `revise`. Per-level agreement: foundational 1/1, understanding 35/36, application 27/28, advanced 1/1.

## Independence findings (Rule B, conservative Pattern-P ruling)

Every existing same-concept item (assessments and knowledge checks, live bank, read-only) was read for each new item; full option explanations were read for the conflicting pairs. The drafter's notes were checked, not trusted; 9 of their 'independent' claims are not upheld:

| New | Conflicts with | Finding |
|---|---|---|
| Q6804 | Q4018, Q0083 | same reasoning as Q4018 key + its per-app distractor explanation → GROUPED/FLAGGED, `revise` |
| Q6809 | Q0119, Q3068 (Q4036) | same key, same penetration reasoning (need vs symptom direction) → GROUPED/FLAGGED, `revise` |
| Q6814 | Q4043 | same template; answerable from Q4043 key (owner accountable) → GROUPED/FLAGGED, `revise` |
| Q6817 | Q0263 | same assessment: constraint forbids OS encryption → encrypt data partition → GROUPED/FLAGGED, `revise` |
| Q6821 | Q0304 | Q0304 key 'stolen token cannot be decrypted' answers it → GROUPED/FLAGGED, `revise` |
| Q6835 | Q0558, Q0559 | Q0558 key/explanation (serials, method, date, who) gives the key; mirrored distractors → GROUPED/FLAGGED, `revise` |
| Q6839 | Q0679 (Q4508) | canonical two-server same-CVE setup; sensitive server higher → GROUPED/FLAGGED, `revise` |
| Q6840 | Q4509, Q0682 | reversed direction of deadline ↔ tolerance; same base-score distractor → GROUPED/FLAGGED, `revise` |
| Q6859 | Q0600 | Q0600 'retrain' + growth explanation answers it; weak distractors → GROUPED/FLAGGED, `revise` |

Borderline pairs judged INDEPENDENT with stated reasons: Q6801/Q0065 (opposite direction: excess rights vs denial), Q6805/Q0084-Q0085-Q0157 (each keys a different data-plane element), Q6815/Q0207, Q6818/Q0270, Q6825/Q5104, Q6851/Q0956 (different unrelated example control; standard.md INDEPENDENT example), Q6853/Q5606, Q6855/Q5923, Q6857/Q3835, Q6863/Q2518. No Pattern-P restatement (existing setup + its key in a new stem, either direction) found among approved items.

## Accuracy

No key judged incorrect. Notes: Q6817 premise (FDE ⇒ pre-boot PIN) holds only because option A says so — TPM-only FDE can boot unattended (part of its revise). Q6848 'targeted' policy is more detailed than the SY0-701 SELinux bullet. Q6838 uses CWE, not a listed SY0-701 acronym (acceptable). Sources relied on, named from reviewer knowledge and **not re-fetched in this review**: CIS Controls v8 Safeguard 6.4 (Q6802); PCI DSS v4.0 req. 8.3.6 (Q6854) and hosted-field scope reduction (Q6822); NIST SP 800-63B (Q6855) and 800-63A IAL1 (Q6850); OWASP Password Storage and Path Traversal guidance (Q6825/Q6826/Q6832); RFC 6962/9162 Certificate Transparency (Q6827); Wi-Fi Alliance WPA3 (PMF mandatory, 192-bit GCMP-256; Q6830/Q6831); FIRST CVSS v3.1 security requirements (Q6839); MITRE CVE/CWE (Q6838). Everything else: AI judgement only.

Quality notes (not blocking): weak/implausible distractors in Q6825, Q6836 (D), Q6837 (C), Q6841 (D); Q6829 key is the longest option (batch cue limits still pass).

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Verdict |
|---|---|---|---|---|
| Q6800 | 1.1-C05 | understanding | understanding | approve |
| Q6801 | 1.2-C06 | understanding | understanding | approve |
| Q6802 | 1.2-C09 | application | application | approve |
| Q6803 | 1.2-C09 | understanding | understanding | approve |
| Q6804 | 1.2-C15 | understanding | understanding | revise |
| Q6805 | 1.2-C16 | foundational | foundational | approve |
| Q6806 | 1.2-C18 | understanding | understanding | approve |
| Q6807 | 1.2-C21 | application | understanding | revise |
| Q6808 | 1.2-C22 | application | application | approve |
| Q6809 | 1.2-C31 | application | application | revise |
| Q6810 | 1.2-C32 | application | application | approve |
| Q6811 | 1.2-C36 | application | application | approve |
| Q6812 | 1.2-C36 | understanding | understanding | approve |
| Q6813 | 1.2-C38 | understanding | understanding | approve |
| Q6814 | 1.3-C02 | understanding | understanding | revise |
| Q6815 | 1.3-C10 | understanding | understanding | approve |
| Q6816 | 1.4-C03 | understanding | understanding | approve |
| Q6817 | 1.4-C05 | application | application | revise |
| Q6818 | 1.4-C08 | understanding | understanding | approve |
| Q6819 | 1.4-C13 | application | application | approve |
| Q6820 | 1.4-C16 | application | application | approve |
| Q6821 | 1.4-C21 | understanding | understanding | revise |
| Q6822 | 1.4-C21 | application | application | approve |
| Q6823 | 1.4-C21 | advanced | advanced | approve |
| Q6824 | 1.4-C24 | application | application | approve |
| Q6825 | 1.4-C24 | understanding | understanding | approve |
| Q6826 | 1.4-C26 | application | application | approve |
| Q6827 | 1.4-C33 | application | application | approve |
| Q6828 | 4.1-C04 | application | application | approve |
| Q6829 | 4.1-C18 | application | application | approve |
| Q6830 | 4.1-C24 | application | application | approve |
| Q6831 | 4.1-C26 | application | application | approve_with_minor_edits |
| Q6832 | 4.1-C28 | application | application | approve |
| Q6833 | 4.1-C29 | application | application | approve |
| Q6834 | 4.2-C04 | understanding | understanding | approve |
| Q6835 | 4.2-C08 | application | application | revise |
| Q6836 | 4.2-C09 | understanding | understanding | approve |
| Q6837 | 4.3-C11 | understanding | understanding | approve |
| Q6838 | 4.3-C18 | understanding | understanding | approve |
| Q6839 | 4.3-C21 | understanding | understanding | revise |
| Q6840 | 4.3-C23 | understanding | understanding | revise |
| Q6841 | 4.3-C28 | understanding | understanding | approve |
| Q6842 | 4.4-C14 | understanding | understanding | approve |
| Q6843 | 4.4-C16 | understanding | understanding | approve |
| Q6844 | 4.4-C18 | understanding | understanding | approve |
| Q6845 | 4.5-C06 | understanding | understanding | approve |
| Q6846 | 4.5-C08 | understanding | understanding | approve |
| Q6847 | 4.5-C10 | understanding | understanding | approve |
| Q6848 | 4.5-C15 | understanding | foundational | revise |
| Q6849 | 4.5-C19 | application | application | approve |
| Q6850 | 4.6-C03 | application | application | approve |
| Q6851 | 4.6-C14 | understanding | understanding | approve |
| Q6852 | 4.6-C16 | understanding | understanding | approve |
| Q6853 | 4.6-C24 | understanding | understanding | approve |
| Q6854 | 4.6-C26 | application | application | approve |
| Q6855 | 4.6-C28 | application | application | approve |
| Q6856 | 4.6-C32 | understanding | understanding | approve |
| Q6857 | 4.6-C34 | understanding | understanding | approve |
| Q6858 | 4.7-C11 | understanding | understanding | approve |
| Q6859 | 4.7-C14 | application | application | revise |
| Q6860 | 4.7-C14 | understanding | understanding | approve |
| Q6861 | 4.7-C15 | application | application | approve |
| Q6862 | 4.7-C16 | understanding | understanding | approve |
| Q6863 | 4.7-C21 | application | application | approve |
| Q6864 | 4.8-C12 | understanding | understanding | approve |
| Q6865 | 4.8-C13 | application | application | approve |
