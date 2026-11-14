# gap-d235-p1-r2 — independent re-review (15 revised items)

**AI review, not SME review.** I am an independent AI agent and did not draft these items; nothing here is human_verified. The standard is the same as in `gap-d235-p1-r1-review.md`: Rule B and the conservative Pattern-P ruling, applied in both directions, plus a bank-wide near-copy check. Machine-readable verdicts are in `docs/completion/staged/gap-d235-p1-r2-review.json`. The staged file, the drafter notes and the bank were read only. Nothing was installed.

## Gate
I ran `PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d235-p1-r2.json` from a temp cwd. Result: **passed: true**, item_problems {}, batch_problems [].

The tool also raised advisory warnings:
- **Shared key with a same-concept item:** Q6922 (Q1322, Q1368), Q6937 (Q1983, Q2037), Q6952 (Q2081, Q2121).
- **Similar items:** Q6922 (Q2623), Q6929 (Q1889, Q1211).

I judged each of these below. Running `check()` on the 11 installable items alone also passed, with no problems.

**How I checked independence:** I re-read every same-concept item. I also ran a bank-wide token-overlap search (top hits per item) and keyword searches over the whole bank, for example NULL cipher, signature definitions, EAPOL, iSCSI and 'subject to availability'.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 11 |
| approve_with_minor_edits | 0 |
| revise | 4 |
| reject | 0 |

Combined with the 47 items approved in r1, **58 of 62** are now installable.

## Evidence level
| Level | Targets | Reviewer, all 15 | Reviewer, installable 11 |
|---|---|---|---|
| foundational | 6 | 8 | 4 |
| understanding | 5 | 3 | 3 |
| application | 2 | 2 | 2 |
| advanced | 2 | 2 | 2 |

Agreement with the drafter's target levels: **13/15** (foundational 6/6, understanding 3/5, application 2/2, advanced 2/2).

**The two levels you asked about:**
- **Q6923** now genuinely requires the advanced level, so it matches. Interpreting the resource readings decides each option: unchanged share files rule out ransomware, and archive deletion matched to the outbound volume rules out a capacity problem.
- **Q6954** is still foundational, not understanding. The stem asserts the data 'is in transit while it travels between server and array', and the key paraphrases that sentence.

**Q6938** is also foundational: its key restates the definition of fail-closed.

## r1 conflicts resolved
All 15 r1 conflicts were addressed.

**Pattern-P and duplicate items now independent:**
- Q6904: no longer built on Q5149.
- Q6929: no longer a reversed copy of Q1889 (the 'guest' wording is gone).
- Q6937: now an MFA fail-open example, not Q4315's lock.
- Q6951: the Q2079 merger setup is gone.
- Q6952: now gym attendance records, not employee contact details.
- Q6960: the Q2474 distributor scenario and Q2479's key are gone.

**Cross-concept copies replaced:**
- Q6924: no longer copies Q0847.
- Q6926: no longer copies Q0254; it now covers NULL cipher suites.
- Q6941: no longer duplicates Q3675.
- Q6938: no longer copies Q3294.

**Concept fit fixed:** Q6923 and Q6961.

## New findings (4 revise)
| Item | Finding |
|---|---|
| Q6922 | Rule B cl. 2: a near-paraphrase of Q2623 (two distant sign-ins minutes apart, the user did not travel). It has the same four options, the same key and the same reasoning (Q1322 likewise). GROUPED. |
| Q6927 | Cross-concept reversed copy of Q0514 (4.4-C16: 45-day-old definitions will miss recently identified malware). Its distractors (TLS certificates, DHCP leases, switch firmware) are not same-family, so the key can be found by elimination. |
| Q6938 | The key ('a broken check defaults to blocking access') restates the definition and reverses Q2038 (KC: 'a broken device that denies all traffic' is fail-closed). Q2918's explanation also gives this setup with its key. FLAGGED. Its level is foundational, below the understanding target. |
| Q6954 | Stem cue: the stem states that the data is in transit, the key paraphrases the stem, and options 2 and 4 are false absolutes. Its level is foundational, below the understanding target. |

**Borderline pairs judged INDEPENDENT:**
- Q6923 / Q3496: they share the 'overnight file server disk filling with archives' setup, but Q3496's key ('resource consumption') is not named, and the reasoning moves from the definition to advanced interpretation.
- Q6929 / Q1889: they share only the virtualization definition.
- Q6960 / Q3565 and Q6501: contention reasoning, but for a different resource (cold-site hardware delivery).

## Accuracy
I judged no key incorrect. Sources, named from reviewer knowledge and **not re-fetched**:
- RFC 5246 App. A.5 for NULL cipher suites (Q6926).
- IEEE 802.1X for the unauthorized port state, which passes EAPOL only (Q6941).

Everything else is AI judgement only. Q6904 relies on factory-infected media incidents that are publicly reported but not cited here.

**Weak distractors (not blocking):** Q6904 options 1, 3 and 4; Q6951 options 1, 2 and 4; Q6961 options 2 and 3.

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Independence | Verdict |
|---|---|---|---|---|---|
| Q6904 | 2.2-C07 | understanding | understanding | INDEPENDENT | approve |
| Q6922 | 2.4-C35 | foundational | foundational | GROUPED | revise |
| Q6923 | 2.4-C36 | advanced | advanced | INDEPENDENT | approve |
| Q6924 | 2.5-C09 | application | application | INDEPENDENT | approve |
| Q6926 | 2.5-C13 | understanding | understanding | INDEPENDENT | approve |
| Q6927 | 2.5-C14 | foundational | foundational | INDEPENDENT | revise |
| Q6929 | 3.1-C08 | foundational | foundational | INDEPENDENT | approve |
| Q6937 | 3.2-C07 | foundational | foundational | INDEPENDENT | approve |
| Q6938 | 3.2-C08 | understanding | foundational | FLAGGED | revise |
| Q6941 | 3.2-C16 | foundational | foundational | INDEPENDENT | approve |
| Q6951 | 3.3-C10 | understanding | understanding | INDEPENDENT | approve |
| Q6952 | 3.3-C11 | foundational | foundational | INDEPENDENT | approve |
| Q6954 | 3.3-C14 | understanding | foundational | INDEPENDENT | revise |
| Q6960 | 3.4-C08 | advanced | advanced | INDEPENDENT | approve |
| Q6961 | 3.4-C08 | application | application | INDEPENDENT | approve |
