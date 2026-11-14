# Benchmark adjudication (W-T, independent AI agent)

**Status: AI adjudication, NOT SME verification.** Applied Rule B exactly as written in `standard.md`. Each pair's full text (stem, options, key, explanation, option explanations, selection explanation) came from the live bank (`engine.QUESTIONS`). I recorded my own verdict before I read the drafter's (W-S) verdict and reason. Ambiguous pairs are marked DISPUTED: they are left out of scoring and stay grouped (no credit).

## Counts after adjudication

| split | SAME_FAMILY | INDEPENDENT | DISPUTED | scorable |
|---|---|---|---|---|
| calibration | 6 | 10 | 7 | 16 |
| held_out | 7 | 17 | 14 | 24 |

**The held-out set does NOT have >= 15 linked pairs.** It has 7 SAME_FAMILY. The drafter labelled 16, and 9 of those are now DISPUTED. The benchmark needs more clearly linked held-out pairs before a 90%-agreement test on linked verdicts means anything.

## Disagreements with the drafter (22 of 61; agreement 39/61)

- Drafter SAME, now DISPUTED (14): BM-01, 02, 04, 06, 07, 12, 15, 16, 18, 19, 20, 24, 25, 26. Most follow one pattern. Item B's stem restates item A's canonical setup and names A's key, but B tests a different point. Rule B gives no way to decide between clause 3 (recall) and the not-grounds exception (definition vs application). BM-02, 06 and 15 are parallel scenarios from different organisations. BM-20 has near-identical keys reached through different mechanisms.
- Drafter INDEPENDENT, now DISPUTED (7): BM-40, 45, 46, 48, 49, 52, 53. These are inverse-definition pairs, or pairs where one item's key restates the other's stem.
- Drafter INDEPENDENT, now SAME (1): BM-42. Both items test the same contrast (FDE protects a powered-off device; an enclave protects keys from a compromised running OS). Q0297's distractor explanation is Q0298's key.
- Difficulty changes on agreed pairs: clear->hard BM-03, 11, 43, 44, 47, 50, 51, 54, 56; hard->clear BM-33, 35, 38.

Recommendation: the user or a qualified reviewer should rule on the canonical-setup pattern (B's stem restates A's canonical setup plus A's key). It drives most of the disputes, and the benchmark will keep oscillating until it is settled.

## Clause coverage (non-disputed gold)

- SAME: clause 1 = 8, clause 2 = 3, clause 3 = 2.
- INDEPENDENT: same concept = 9, definition vs application = 9, shared answer by different reasoning = 7, explanation teaches = 2 (thin).

## Checks

- No question ID appears in two pairs (122 distinct IDs).
- Calibration vs held-out leakage: no shared IDs and no identical key texts. The highest stem similarity across splits is 0.58 (Q0269 / Q0054), which is not a near-copy. Pattern-level overlap to note: Q2249 (calibration, TOTP clock skew after a VM-host move, fix NTP) and Q2219 (held-out, Kerberos clock skew on a VM host, fix NTP) share a template but belong to different concepts and different pairs.

## Per-pair gold

| id | split | gold | drafter | agree | clause | diff | rationale |
|---|---|---|---|---|---|---|---|
| BM-01 Q0960/Q4625 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q4625 stem restates Q0960 setup (business-hours-only account) and names its key, but tests a different point (stolen-credential window); Q0960 is the canonical use-case, answerable from its own stem. Recall vs understanding not separable. |
| BM-02 Q0603/Q3214 | held_out | DISPUTED | SAME_FAMILY | NO | 1-same concrete scenario reused | hard | Parallel template (small team, environment grew, no hires, automation) with changed numbers; Q3214 asks a metric, and Q0603 key appears only in Q3214 explanation. Same-scenario versus explanation-teaching cannot be settled. |
| BM-03 Q0688/Q3633 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same unpatchable controller; Q0688 stem gives the isolation action Q3633 keys, and both rest on one reasoning step (reduce reachability). Inverse framing of the same assessment. |
| BM-04 Q0652/Q3622 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q3622 stem states dark web monitoring found company customer data for sale (Q0652 key), but this is the canonical dark-web finding and Q3622 tests the response. Ambiguous between clause 3 and concept-only. |
| BM-05 Q3726/Q3878 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Same setup (two sensors, same signature, alert vs drop); Q3878 stem pairs INLINE-1 with drop and the tap sensor with alert, handing over Q3726 key (drop = inline block). |
| BM-06 Q0383/Q2278 | held_out | DISPUTED | SAME_FAMILY | NO | 1-same concrete scenario reused | hard | Different incidents (2 a.m. on-call vs hospital tabletop) with the same gap (no authority/legal contact); Q2278 stem says "preparation step", Q0383 key. Parallel scenario versus same facts is not clear-cut. |
| BM-07 Q0599/Q3707 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q3707 stem names the retention benefit for automating SOC work to keep analysts (Q0599 key), but Q3707 asks the measure and Q0599 is the canonical case. Recall versus understanding unresolvable. |
| BM-08 Q5506/Q6517 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same payment kiosk on a locked vendor image without antivirus; Q6517 stem states allowlisting was the approved compensating control, which is Q5506 key. |
| BM-09 Q5432/Q6630 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Sequel of the same office staff SSID migration; Q6630 stem states the switch from transition mode to SAE-only, exactly Q5432 keyed action. |
| BM-10 Q0609/Q3709 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Same three automated workflows (provisioning, alert routing, firewall changes) sharing one component; Q3709 stem names single point of failure, Q0609 key. Configuration varied, scenario reused. |
| BM-11 Q0767/Q4553 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Same facts (web server, permissive file permissions, SELinux enforcing blocks access) and same reasoning (mandatory labels override discretionary permissions); Q4553 stem gives Q0767 key. |
| BM-12 Q0305/Q2368 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q2368 stem restates Q0305 requirement (agents see only last four digits, masked), but tests a meaningfully different point (server- vs client-side masking). Clause 3 vs definition/application exception both arguable. |
| BM-13 Q0517/Q3240 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Same switches and monitoring server, five-minute SNMP polling, immediate port-down notification wanted; Q3240 stem describes the push notifications (traps) that Q0517 keys. |
| BM-14 Q0128/Q3408 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Same decoy salary/payroll spreadsheet with no real data that alerts when opened; only file name changes. Q3408 explanation names honeyfile, Q0128 key. |
| BM-15 Q3049/Q3401 | calibration | DISPUTED | SAME_FAMILY | NO | 1-same concrete scenario reused | hard | Q3049 stem states owner-set permissions (Q3401 key) on a file server folder, but incidents differ (intern/contracts/friend vs salaries/Everyone) and Q3401 own stem suffices. Same-scenario reading is arguable. |
| BM-16 Q0056/Q4006 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q4006 stem names integrity protection for a published SHA-256 download hash (Q0056 key), but this is the canonical setup and Q4006 tests a distinct weakness (same-server substitution). |
| BM-17 Q0042/Q4003 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Same event (firewall rule blocks an inbound connection); Q4003 key states the block is preventive, which is Q0042 entire answer; Q4003 only adds the log. |
| BM-18 Q0291/Q0292 | calibration | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q0292 stem states laptop disk keys unlock via TPM (Q0291 key), but Q0292 tests TPM-only weakness (add PIN). Canonical setup restated; clause 3 vs application exception unresolved. |
| BM-19 Q0263/Q0264 | calibration | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q0264 stem states only the data partition is encrypted (Q0263 key), but tests leakage via temp/swap on the OS partition. Restated configuration is the concept itself; ambiguous. |
| BM-20 Q0757/Q0758 | held_out | DISPUTED | SAME_FAMILY | NO | 2-paraphrase/superficial variation | hard | Near-identical keys (time-of-click URL scanning) but different mechanisms and contexts (web filter vs email link rewriting); paraphrase vs shared answer by different reasoning is unclear. |
| BM-21 Q0558/Q0559 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same vendor destruction of 500 drives; Q0559 shows a certificate without serial numbers fails, giving Q0558 key. |
| BM-22 Q0404/Q0405 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same discriminating cues (executives and legal discuss decisions, no systems touched/disrupted) lead to tabletop exercise by identical reasoning; scenario label (breach vs ransomware) is superficial. |
| BM-23 Q0391/Q2275 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | hard | Same threat report (group targeting the sector, scheduled-task persistence); Q2275 stem calls the follow-up a hunt, Q0391 key. |
| BM-24 Q0982/Q3695 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Both describe leaked credentials tried against company sign-ins (the canonical credential-stuffing case); Q0982 distractor explanation gives Q3695 key. Same facts vs explanation-teaching is ambiguous. |
| BM-25 Q0121/Q5806 | calibration | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q5806 stem states ultrasonic false alarms from ventilation airflow (Q0121 key) but asks the fix (dual technology). Canonical false-alarm source restated; ambiguous. |
| BM-26 Q0415/Q2521 | held_out | DISPUTED | SAME_FAMILY | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q2521 restates Q0415 facts (running server, memory-only malware, no reboot) and its key includes memory capture, but adds isolation sequencing. Clause 3 vs application exception unresolved. |
| BM-27 Q2249/Q2250 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Different facts and reasoning: server clock skew breaking TOTP (fix NTP) vs HOTP code lifetime when codes are written down. |
| BM-28 Q0774/Q6304 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | hard | Q6304 mentions IMAPS/993 but needs StartTLS-on-389 reasoning for one host; Q0774 needs both 993 and 995. Different scenario, partial clue only. |
| BM-29 Q2260/Q2261 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Unrelated scenarios: NFC relay countered by phone unlock vs replacing cloned 125 kHz badges with FIPS 201 PIV cards. |
| BM-30 Q2219/Q2220 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: explanation teaches a fact the other tests | hard | Q2219 distractor explanation mentions krbtgt reset as golden-ticket response (Q2220 key), but scenarios differ: clock-skew diagnosis vs forged TGT persistence. |
| BM-31 Q2305/Q2306 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: explanation teaches a fact the other tests | hard | Each key appears as the other distractor with explanation, but facts differ (foreign BGP prefix announcement vs rogue OSPF neighbour on a VLAN). |
| BM-32 Q3644/Q6712 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | clear | Q3644 asks which SCAP component names platforms (CPE); Q6712 applies OVAL with credentialed scans to find affected packages. |
| BM-33 Q3247/Q6314 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Opposite answers from different constraints: plaintext after load-balancer TLS termination (network IPS) vs end-to-end mTLS with no interception (host IPS). |
| BM-34 Q0788/Q3244 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | hard | Shared look-alike domain element, but Q3244 mail bypassed the gateway, making Q0788 key a wrong answer; different reasoning. |
| BM-35 Q3132/Q6232 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Q3132 compares finding ages to severity deadlines; Q6232 requires reclassifying a mis-tiered payments server. Different facts and reasoning. |
| BM-36 Q0762/Q6301 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | hard | Q0762 is rule precedence; Q6301 is rule scope (domain plus subdomains) where precedence is explicitly a wrong distractor. |
| BM-37 Q0076/Q5018 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Different triggers: sign-in from new country/unknown device vs unusual payroll export in a normal session; Q5018 names adaptive identity but not Q0076 scenario. |
| BM-38 Q0769/Q0770 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Q0769 key (HTTPS plus redirect) is a wrong distractor in Q0770, which needs HSTS preload for first-visit downgrade. |
| BM-39 Q0499/Q6238 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | hard | Similar nightly false-positive setting, but Q6238 rejects exclusion and needs per-group baselines to catch a 500 MB case; recalling Q0499 misleads. |
| BM-40 Q0070/Q4010 | held_out | DISPUTED | INDEPENDENT | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Two definitional items: Q4010 key and option explanation define gap analysis as listing missing items against a target, directly answering Q0070. Inverse definition vs concept-only is unresolved. |
| BM-41 Q0315/Q4107 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q4107 is an abstract mechanism question (memory per guess limits GPU parallelism); Q0315 scenario (salted SHA-256, GPU rig) is not restated and its key includes PBKDF2. |
| BM-42 Q0297/Q0298 | held_out | SAME_FAMILY | INDEPENDENT | NO | 2-paraphrase/superficial variation | hard | Same assessment in other words: both hinge on FDE protecting a powered-off device while an enclave protects keys from a compromised running OS; Q0297 distractor explanation equals Q0298 key. |
| BM-43 Q0789/Q3210 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q0789 defines FIM; Q3210 is a meaningfully different scenario requiring the untrusted-baseline insight; Q0789 requirement is not restated. |
| BM-44 Q0893/Q3198 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q0893 picks a sandbox; Q3198 names the sandbox as context and tests evasion (delay, VM checks). Genuine application in a different scenario. |
| BM-45 Q0088/Q0089 | calibration | DISPUTED | INDEPENDENT | NO | 2-paraphrase/superficial variation | hard | Q0089 key (evaluate request against policy and risk inputs) restates Q0088 stem; inverse of the same PE fact plus a combined-product twist. Paraphrase vs definition-learning unclear. |
| BM-46 Q0099/Q3060 | held_out | DISPUTED | INDEPENDENT | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q3060 stem states bollards installed against vehicle ramming at a glass front (Q0099 key) but tests spacing gaps. Canonical setup restated; ambiguous. |
| BM-47 Q0072/Q6402 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q0072 is a pure definition with no scenario; Q6402 is a rich design application. Its requirement wording echoes the definition, but no scenario is reused. |
| BM-48 Q3432/Q0269 | calibration | DISPUTED | INDEPENDENT | NO | 2-paraphrase/superficial variation | hard | Inverse definitions: Q0269 stem states transparent encryption of database files (Q3432 key) and asks the threat; same TDE fact both ways. Ambiguous. |
| BM-49 Q0869/Q2484 | held_out | DISPUTED | INDEPENDENT | NO | 3-answerable primarily by remembering the other's answer/clues/scenario | hard | Q2484 key restates Q0869 stem almost verbatim (pick from short approved list the company buys), though Q2484 adds constraints and a COPE distractor. Ambiguous. |
| BM-50 Q0555/Q6510 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Purge is common to both, but Q6510 matches clear vs purge to two populations under constraints; Q0555 donation scenario is not reused. |
| BM-51 Q0060/Q2355 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q2355 names non-repudiation as context but tests key custody on a portal server; Q0060 signer-held-key scenario is not reused. |
| BM-52 Q0417/Q0419 | held_out | DISPUTED | INDEPENDENT | NO | 2-paraphrase/superficial variation | hard | Inverse: Q0419 key (sealed bag, signed timed transfer) restates Q0417 stem content (signed, timed transfer records) for the same concept. Paraphrase vs definition/application unclear. |
| BM-53 Q0078/Q0079 | calibration | DISPUTED | INDEPENDENT | NO | 2-paraphrase/superficial variation | hard | Inverse definitions: Q0079 key (limit what an attacker reaches after one compromise) is Q0078 scenario summary. Ambiguous between paraphrase and concept-only. |
| BM-54 Q0101/Q3288 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Q0101 identifies an interlocking vestibule from containment needs; Q3288 tackles tailgating with occupancy sensing; Q0101 requirement not restated. |
| BM-55 Q0216/Q0217 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Both key identifying dependencies, reached differently: diagnosing a cert change that broke a batch job vs choosing the first step before retiring a server. |
| BM-56 Q0775/Q0776 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Both key an encrypted tunnel, but from different facts: branch-to-HQ legacy app (site-to-site IPsec) vs remote admins to an HTTP-only console. |
| BM-57 Q0614/Q2518 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | Near-identical key text, but Q0614 is generic and Q2518 requires diagnosing a silent ownerless script failure and rejecting rewrite/manual options. |
| BM-58 Q0044/Q0045 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | clear | Both Deterrent, for unrelated controls (fence sign vs logon banner): the standard different-example-controls case. |
| BM-59 Q0048/Q0049 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | clear | Both Corrective, for unrelated examples (backup restore vs EDR quarantine and rollback). |
| BM-60 Q0054/Q0055 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | clear | Both Confidentiality, via different reasoning (encrypted backup tape vs least-privilege read restriction). |
| BM-61 Q0036/Q0037 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | clear | Both Operational, for unrelated controls (help-desk callback vs awareness training). |

## Update 2026-11-09: Pattern P relabel (per coordinator; standard.md section "Pattern P")

Of the 21 DISPUTED pairs, 17 are now FLAGGED. 12 are Pattern P: BM-01, 04, 06, 07, 12, 15, 16, 18, 19, 25, 46, 48. 5 are inverse P, where A's key restates B's stem setup: BM-40, 45, 49, 52, 53. FLAGGED pairs are grouped and count with the linked class.

4 pairs remain DISPUTED (not P):

- BM-02: Not P: no stem names the other item's key; Q0603 key appears only in Q3214 explanation (parallel template).
- BM-20: Not P: neither stem restates the other setup; near-identical keys reached via different mechanisms (paraphrase vs different reasoning).
- BM-24: Not P: Q3695 stem restates the setup but not Q0982 key; the link runs through Q0982 distractor explanation (same facts vs explanation-teaching).
- BM-26: Not P: Q2521 stem does not name Q0415 key; its KEY contains memory capture (key-in-key, not stem), plus new sequencing reasoning.

| split | SAME | FLAGGED | INDEPENDENT | DISPUTED | linked+flagged |
|---|---|---|---|---|---|
| calibration | 6 | 7 | 10 | 0 | 13 |
| held_out | 7 | 10 | 17 | 4 | 17 |

Held-out linked+flagged = 17 (meets the >= 15 target). Linked-only SAME is still 7. The per-pair table above shows the pre-relabel DISPUTED labels; benchmark-gold.json is authoritative.
