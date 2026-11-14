# Gold re-examination: BM-47, BM-49, BM-51, BM-52

Adjudicator: W-X (independent AI), 2026-11-09. This is an AI review, not SME verification. I read all eight items in full through the
engine loader and decided each label under Rule B and the USER RULING on Pattern P before I read the existing gold rationales.
Machine-readable copy: `gold-reexam.json`.

| ID | Pair | Old gold | New gold | Change |
|----|------|----------|----------|--------|
| BM-47 | Q0072 / Q6402 | INDEPENDENT | INDEPENDENT | no |
| BM-49 | Q0869 / Q2484 | FLAGGED | INDEPENDENT | **yes** |
| BM-51 | Q0060 / Q2355 | INDEPENDENT | INDEPENDENT | no |
| BM-52 | Q0417 / Q0419 | FLAGGED | FLAGGED | no |

- **BM-47:** Q6402 states the "no location trust" principle in its own stem, so remembering Q0072 gives no advantage. To get the key, the learner has to work through separate constraints: unmodifiable code rules out SAML, the office bypass has to be closed, and per-request checks rule out session trust. Distinct reasoning is established.
- **BM-49:** The shared wording ("short approved list the company buys") is the standard CYOD definition, and the ruling says a shared definition is not enough by itself. Q2484 uses a new law-firm scenario, gives the options as full descriptions, and requires eliminating against three constraints: BYOD fails ownership, COPE fails choice, VDI fails support. Distinct reasoning is established, so the pair moves from FLAGGED to INDEPENDENT.
- **BM-51:** Q0060's clue that only the signer holds the key is a fact the learner can be taught, which the standard allows. Q2355 is a new portal scenario. It requires ranking key custody above a logging gap and rejecting misconceptions about public keys and hashing. Remembering Q0060's answer does not give the key.
- **BM-52:** Both items use the same standard scenario of handing over a seized device. Q0417's stem (a signed, timed record at every transfer) is essentially Q0419's key, and Q0419 names Q0417's answer. Q0419 adds tamper-evident packaging and the need to log at the time of transfer, but distinct reasoning is not clearly established. The pair is ambiguous, so it stays FLAGGED and grouped.
