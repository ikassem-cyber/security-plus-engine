# Synthetic challenge adjudication (W-T, independent AI agent)

**SYNTHETIC: DO NOT INGEST.** This is AI adjudication under Rule B, **not SME verification**. It is kept separate from the real-bank results in `../benchmark-adjudication.md`.

Method: I judged each pair from its full text (stem, options, key, explanation, option explanations) and only then compared it with W-U's label. Disclosure: the first look at the file printed the draft's labels and rationales for SC-01, 02 and 12–14 before I had judged them. For those five pairs the judgment is therefore not fully blind. All other pairs were judged from a label-free dump.

## Counts

| split | SAME_FAMILY | INDEPENDENT | DISPUTED |
|---|---|---|---|
| calibration | 5 | 3 | 0 |
| held_out | 9 | 7 | 0 |

Verdict agreement with the drafter: 24/24. Difficulty changes: SC-04 hard->clear (its distractors are literally identical); SC-22 clear->hard (A's explanation previews B's cues). The held-out set has 9 linked pairs.

## Technical accuracy

No wrong key or explanation was found, so no pair is unusable. Minor wording only: SC-14-A says captured SAE exchanges "cannot be attacked offline", which is absolute but acceptable. SC-09-A says "fail SPF/DKIM alignment"; DMARC fails only when neither identifier aligns.

## Scenario-sharing checks

- All 24 scenario_tags are unique. No calibration scenario reappears in a held-out pair: I checked by content as well as by tag.
- Cross-set note: several synthetic items closely echo real-bank items. SC-06-A is near-verbatim Q0088. Others are SC-12 (Q0056), SC-18-A (Q0417), SC-20-A (Q0789), SC-21-A (Q0893) and SC-22-B (Q0405). Judges who are calibrated on the real benchmark may recognise them, so the two sets should be scored separately.
- Coverage gap: every INDEPENDENT pair is clear-cut. The set contains none of the hard "canonical setup restated plus key embedded" pattern behind most real-bank DISPUTED pairs, so it does not test that boundary.

## Per-pair gold

| id | split | gold | drafter | agree | clause | diff | rationale |
|---|---|---|---|---|---|---|---|
| SC-01 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Identical live-host order-of-volatility task and option set; only organisation, host and option order change. |
| SC-02 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | clear | Same control (sign warning of video surveillance) classified the same way; wording differs only. |
| SC-03 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same assessment reworded: a private-key signature prevents credible denial, so the answer is non-repudiation; B obscures the vocabulary only. |
| SC-04 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same incident template (unapproved change, no CAB/sign-off, working rollback); distractors are literally identical; key is approval process. |
| SC-05 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same requirement (self-encrypting flash media unreadable but reusable) and same elimination of degauss, shred and overwrite; key is cryptographic erase. |
| SC-06 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Both ask which zero-trust element decides allow/deny from policy and signals; same key (policy engine) and same PE/PA/PEP distinction. |
| SC-07 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same sequence (containment done, malware and attacker accounts removed) reworded; key is eradication by identical reasoning. |
| SC-08 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same finding pattern: scanner trusts a stale version banner, package check shows a fix; false positive. |
| SC-09 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | clear | Same requirement (publish reject/quarantine policy for failed From-domain authentication plus aggregate reports); key is DMARC in both. |
| SC-10 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same requirement (replace standing admin rights with approved, time-limited, auto-revoked elevation); key is just-in-time permissions. |
| SC-11 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same need (endpoints verify publisher and post-build integrity of distributed binaries), reworded; key is code signing. |
| SC-12 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | clear | Same task (computed digest matches vendor-published digest); only file type and algorithm change; key is integrity. |
| SC-13 | held_out | SAME_FAMILY | SAME_FAMILY | yes | 2-paraphrase/superficial variation | hard | Same description (random surrogates for card numbers reversible only by vault lookup, no key) in different words; key is tokenization. |
| SC-14 | calibration | SAME_FAMILY | SAME_FAMILY | yes | 1-same concrete scenario reused | clear | Same requirement (keep one shared passphrase, stop offline cracking of captured handshakes) at another venue; key is WPA3-Personal/SAE. |
| SC-15 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Different deception artefacts and keys: planted credential (honeytoken) vs decoy FTP server (honeypot). |
| SC-16 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Same key (compensating) from unrelated reasoning: isolating an unpatchable pump vs manager review where separation of duties is infeasible. |
| SC-17 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | A defines OCSP stapling; B applies it to a ticketing site latency and privacy problem. A explanation teaches the benefits, which is not grounds alone. |
| SC-18 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Different preservation duties and keys: custody log for a seized drive vs suspending deletion before litigation (legal hold). |
| SC-19 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Same key (SAML) reached differently: choosing a federation standard from requirements vs recognising ACS POST and XML assertion artefacts in a capture. |
| SC-20 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Different requirements and keys: alert on System32 binary change (FIM) vs block SSN spreadsheet uploads (DLP). |
| SC-21 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: shared correct answer reached by different reasoning | hard | Same key (sandboxing) in unrelated contexts: detonating an attachment vs mobile per-app isolation. |
| SC-22 | calibration | INDEPENDENT | INDEPENDENT | yes | not-alone: definition vs application in a meaningfully different scenario | hard | A asks the definition; B applies it to a CISO budget/no-impact planning case. A explanation (no systems, low cost) previews B cues, so closer than drafter clear. |
| SC-23 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | hard | Opposite needs: metadata only (NetFlow) vs payload reconstruction (packet capture), where more NetFlow is a distractor. |
| SC-24 | held_out | INDEPENDENT | INDEPENDENT | yes | not-alone: same concept/terminology only | clear | Different name-scope problems and keys: one-level subdomains (wildcard) vs three registered domains (SAN). |
