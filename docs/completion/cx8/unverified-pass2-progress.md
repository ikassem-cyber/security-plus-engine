# CX-8 second-pass source finder for UNVERIFIED definitions: progress (W-CX8U, 2026-11-09)

Scope: the 128 records with status UNVERIFIED across d1..d5-verification.json (recounted: D1 18, D2 30, D3 23, D4 41, D5 16). Outputs: `unverified-pass2.json` / `.md`. This worker writes only these three files; the pass-1 files are unchanged.

- [x] Listed the 128 UNVERIFIED records.
- [x] Searched the existing first-pass fetched corpus for alternative primary sources the first pass had not used for these concepts.
- [x] Fetched new candidates: NIST SP 800-30 (2002, withdrawn), SP 800-98, SP 800-48r1, SP 800-52r2, IR 8496 ipd, RFC 9325, RFC 7664, govinfo US Code (18 USC 1831, 15 USC 6821, FRCP 37), Microsoft Learn (8 pages), AWS (2), systemd systemctl(1), MITRE ATT&CK T1027; about 25 NIST glossary lookups (all 404 or acronym-only).
- [x] Blocked (not inspected): DoD UFC 4-021-02 (403), NSA NISG (403 x2), Cisco IOS hardening (403), Wi-Fi Alliance WPA3 spec (login), uscourts.gov FRCP PDF (503), FreeRTOS (404 / JS-only).
- [x] Objectives 1.1-1.4 done; 2.1-2.5 done; 3.1-3.4 done; 4.1-4.9 done; 5.1-5.6 done (all 128 records built in one pass with programmatic quote matching; 0 quote failures).
- Result: VERIFIED 7, PARTIALLY VERIFIED 26, CONTRADICTED 0, still UNVERIFIED 95 (65 CompTIA-specific labels with no primary definition, 18 with no source located, 8 with inaccessible candidate sources, 4 where sources use the term without defining it).

## Resume / next steps
- Retry the blocked sources with human/browser access (UFC 4-021-02, NSA NISG, Wi-Fi Alliance WPA3 spec).
- 4.6-C14 rule-based access control: route the source-usage ambiguity to independent adjudication.
- The 65 CompTIA-label concepts need an explicit lesson limitation, not a source.
- Builder (session scratchpad, not in the repo): `p2/rec2.py` (records) and `p2/build2.py` (quote matching and JSON); the markdown is generated from the JSON.
