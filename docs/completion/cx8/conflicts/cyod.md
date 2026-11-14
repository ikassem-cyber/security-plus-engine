# CX-8 source-conflict adjudication: CYOD (4.1-C20)

- Date: 2026-11-09. Adjudicator: Claude Code (AI agent), acting independently. It did not write the lessons or the
  d4-verification records. **This is an AI adjudication, not SME or human verification.**
- Trigger: `docs/completion/cx8/d4-verification.md` marks 4.1-C20 CONTRADICTED. The lesson says the organization "usually
  buys and manages" CYOD devices; NIST SP 800-124 Rev. 2 says the employee buys them. Standard applied: the 2026-11-09
  "source-conflict reconciliation standard" in `docs/completion/resume-checkpoint.md`, plus QUEUED #6 items (3), (4) and (5).
- Staged output: `docs/completion/cx8/conflicts/cyod-revisions.json`. This is a `tools/apply_revisions.py` batch of 9 items
  plus a separate curriculum proposal. **Nothing has been applied**, and no curriculum or question file was edited.

## 1. Sources inspected

Every quote below was fetched on 2026-11-09 with curl into the session scratchpad. PDFs were text-extracted with the
repository's stdlib `tools/pdf_text.py`. The extraction splits and reorders words in places, so quotes are reconstructed
in reading order. Only the term being looked up was sent in requests.

| # | Source (org, exact title, version) | Location | URL | What it says (exact quote) |
|---|---|---|---|---|
| S1 | CompTIA, *CompTIA Security+ SY0-701 Certification Exam: Exam Objectives Version 5.0* (local copy; the running header reads "Version 5.0") | p. 10, Obj. 4.1 > Mobile solutions > Deployment models; acronym list p. 17 | local `scratchpad/sy0-701-v5.pdf` | "Deployment models / Bring your own device (BYOD) / Corporate-owned, personally enabled (COPE) / Choose your own device (CYOD)"; acronym list: "CYOD Choose Your Own Device". **Term only, no definition.** This is a scope source only. The Read tool could not render the page because poppler is missing, so the text came from `pdf_text.py`. |
| S2 | NIST, *SP 800-124 Rev. 2, Guidelines for Managing the Security of Mobile Devices in the Enterprise*, May 2023 (sha256 4f6c8584…c55c8f) | §5.1.3 (printed p. 35, PDF p. 45) | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-124r2.pdf | "A deployment model captures alternative options for device ownership, as well as policy and technological controls that manage device behavior. The spectrum of options ranges from devices issued by (i.e., purchased or leased by) and fully managed by the enterprise to devices owned by individuals with little or no enterprise management…" |
| S2 | same | §5.1.3.3 "BYOD and Choose Your Own Device (CYOD)" (printed pp. 36–37, PDF pp. 46–47) | same | "A choose your own device (CYOD) device is purchased by an employee for personal use but selected from a list of devices provided by the enterprise for interacting with the enterprise's networks and software. If the employee's personal device is on the approved list and the employee installs software required by the enterprise, then the employee may use that device to access the enterprise's data and services." … "For the organization, CYOD offers the opportunity to limit the hardware supply chain risk and to control access to enterprise data and backend systems through enterprise protection software (e.g., an EMM or MTD agent). The advantage of CYOD over BYOD is that employees are informed in advance of the devices that are capable of running the necessary enterprise protection software…" … "Device ownership status: Employee" |
| S2 | same | §5.1.3.2 COPE (PDF p. 46) | same | "COPE devices are issued by the enterprise to employees. … While the enterprise owns (or leases) the device and enforces usage restrictions, these restrictions are more lenient … Device ownership status: Organization" |
| S2 | same | §5.2/5.3 "Implement Enterprise Mobility Strategy" (PDF p. 48) | same | "Some organizations must have full control of all components … so all mobile equipment must be purchased by the organization … Other organizations allow employees to bring their own devices (possibly from an approved list)…" |
| S3 | NIST CSRC Glossary, "Choose Your Own Device" and "CYOD" (live pages) | term pages | https://csrc.nist.gov/glossary/term/choose_your_own_device ; …/term/cyod | Abbreviation entry only ("Abbreviations / Acronyms / Synonyms: CYOD", source NIST SP 800-124r2). **No definition text.** |
| S4 | NIST CSRC Glossary, "corporate-owned personally enabled" (live) | term page | https://csrc.nist.gov/glossary/term/corporate_owned_personally_enabled | "A device owned by an enterprise and issued to an employee. Both the enterprise and the employee can install applications onto the device." (SP 1800-21B/C) |
| S5 | Microsoft Learn, *Intune planning guide* ("Personal devices vs Organization-owned devices") (live) | section | https://learn.microsoft.com/en-us/intune/fundamentals/planning-guide | "BYOD/personal devices are part of a mobile application management (MAM) strategy…"; "Organization-owned devices are part of a mobile device management (MDM) strategy that: Gives full control to IT admins…". **Does not use the term CYOD.** |
| S6 | Microsoft Learn, *Device enrollment guide* and *Identify devices as corporate-owned* (live) | pages | https://learn.microsoft.com/en-us/intune/device-enrollment/guide ; https://learn.microsoft.com/en-us/intune/device-enrollment/add-corporate-identifiers | "Corporate-owned devices, including phones, tablets, and PCs owned by your organization and distributed to employees…"; Intune records an "ownership" property of corporate or personal, and Apple automated enrollment marks devices corporate-owned. **No CYOD category.** |
| S7 | Google, *Android Enterprise terminology* (live) | glossary | https://developers.google.com/android/work/terminology | "bring your own device (BYOD) A personally owned device that an employee also uses for work." "company-owned device … A device owned and fully managed by an employee's organization." "corporate-owned, personally enabled (COPE) Deprecated. See work profile for mixed-use company-owned devices." **No CYOD entry.** |
| S8 | NIST SP 800-46 Rev. 2; SP 800-114 Rev. 1; SP 1800-21; SP 1800-22 (PDFs) | full-text search | nvlpubs.nist.gov | **No occurrence of "CYOD" or "choose your own".** SP 800-46r2 uses the categories "organization-issued, third-party-controlled, and BYOD client devices". |

Not used as evidence:

- A web search turned up only third-party explainers (TechTarget, vendor blogs). Most say the company buys CYOD devices.
  They are excluded under the QUEUED #6 source hierarchy (no blogs), but they show that industry usage differs from NIST.
- A Microsoft Learn training module on a "device strategy framework" that lists CYOD has been retired; its URL redirects to
  the catalogue, so it was not inspected.
- Authorized Security+ study materials were not inspected. The earlier record's statement that "Security+ study materials
  commonly describe CYOD as organization-purchased" is **unverified** here.
- No Apple deployment page that discusses ownership models was reached; the Apple URL redirected to a welcome page.

## 2. How the sources differ

| Attribute | NIST SP 800-124r2 CYOD | Common industry usage (non-authoritative, not inspected as evidence) | Vendor MDM docs (Microsoft, Google) | CompTIA SY0-701 |
|---|---|---|---|---|
| Who selects the model | Employee, from an enterprise-provided list | Employee, from an approved list | (no CYOD concept) | term only |
| Who sets the list | Enterprise | Organization | n/a | term only |
| Who purchases | Employee | Organization | ownership flag set per device: corporate or personal | term only |
| Who owns | Employee ("Device ownership status: Employee") | Organization | per device | term only |
| Who manages | Enterprise protection software (EMM/MTD agent) installed by the employee | Organization, often full MDM | Corporate-owned devices get full MDM; personal devices get MAM or a work profile | term only |
| Reimbursement | not stated | varies (stipends sometimes mentioned) | not stated | term only |

All the sources agree on one thing: the employee chooses from an organization-approved list, and the list exists so the
organization can support and secure a small set of models that run its management software. The sources disagree on
purchase and ownership, and NIST itself says deployment models are a spectrum of ownership options (S2 §5.1.3). The two
policies are different real-world implementations; neither source is simply wrong. Vendor MDM tooling sets ownership per
device (corporate or personal) and does not define CYOD at all. So "CYOD" cannot tell you who owns the device; only the
program's policy can.

COPE and BYOD show no conflict. NIST S2, the NIST glossary S4, Microsoft S5–S6 and Google S7 all agree that COPE is
organization-owned and BYOD is personally owned.

## 3. Final determination

**Definition for the engine (lesson 4.1-C20, objective 4.1).** CYOD is a deployment model in which employees choose a
device from an organization-approved list. Purchase and ownership vary by program: NIST SP 800-124r2 describes an
employee-purchased device, and other programs have the organization buy, own and manage it. Scenarios must state
ownership whenever an answer depends on it. The previous lesson said "organization usually buys"; that frequency claim is
dropped because no inspected authoritative source supports it.

New status for 4.1-C20 once the lesson change is applied: PARTIALLY VERIFIED (definition_basis unchanged). The defining feature (the approved list)
and the NIST ownership statement are verified against S2. The "other programs are organization-owned" clause is common
usage that no inspected primary source supports, and the lesson presents it as variation, not as a rule.

| Item | Issue | Determination | Proposed change |
|---|---|---|---|
| Lesson 4.1-C20 (definition, explanation, misconception[0], exam_cues; diagram row; comparison point; caveat[0]; sources) | Says or shows "company-owned" as the CYOD rule | CORRECT IT | Use the neutral definition above. Diagram Owner cell becomes "varies". Add source `nist-sp800-124r2` (primary_technical_reference) to source_refs. definition_basis **stays official_term_only** and "cyod" stays in caveats[0], because the definition is only partially verified. Upgrading the basis would also need 4.1-C20 added to `C1_UPGRADED` in `tests/test_objective_modules.py`; that is not proposed. Full text is in the JSON `curriculum_proposal`. Exercise EX01 item 5 already states "company-purchased", so it is unchanged. |
| **Q0916** (KC, key 1 "The organization") | The key answers a contested detail ("Who usually owns…") that NIST contradicts | THE KEY HINGES ON THE CONTESTED DETAIL, so the item is fixed so it no longer does | New stem: "In a CYOD model, who decides which device models employees may choose from?" Key text and index stay the same and are correct under every source. Distractor explanations rewritten. **Recommendation (not an edit):** add an override in `content_revisions_overrides.json` (invalidates_prior_evidence: true), because the unchanged key now asserts something different. |
| Q0865 (key 2, BYOD) | Distractor explanation: "CYOD devices are company-bought" | Explanation only | Explain the distractor using the restricted model list and the lack of data separation instead. |
| Q0869 (key 1) | The stem states company purchase; option_explanations[0] generalises it | Explanation only | Tie ownership to "in this scenario". |
| Q0870 (key 4) | Distractor explanation: "company usually buys" (the distractor is in fact true under NIST) | Explanation only, and the key still holds: paying is not a security advantage | Re-ground the distractor explanation; remove the ownership claim from the correct-option explanation. |
| Q0914 (BYOD KC, key 4) | "Company-owned devices are COPE or CYOD" | Explanation only | "COPE (and CYOD programs in which the company buys the device)". |
| Q4436 (key 3) | Explanation says "Both … normally company-owned" | The key (choice from a list vs a company-selected device) does not depend on ownership | Rewrite the explanation and option_explanations[0], [2] and [3]. |
| Q2484, Q5429, Q6211 | The scenario or option states company purchase (so the key is fine), but the explanation states it as a general CYOD rule | Explanation only | Scope the ownership statement to the stated program or option. |
| Q3192 | The scenario states company purchase; the explanations make no general claim | No change | none |
| PBQ-0057 | Its constraint[1] says CYOD devices "remain agency property"; the debrief and cyod_apps follow from that policy | Low risk; no change required | Optional: reword as "under this agency's policy" via `tools/replace_pbq.py`. |

## 4. Engine-wide search for the same inconsistency

The bank was loaded with `security_plus_engine.main.QUESTIONS` (4,955 items, read-only, cwd = repo, PYTHONPATH=src). Its
prompt, options and explanations were scanned with a regex for CYOD, "choose your own", COPE, corporate-, company-,
organization- and employee-owned, "personally owned", and company-bought/buys. The same scan covered all curriculum JSONs,
PBQs, acronyms, the acronym-competency file, acronym notes, evidence_levels and objectives. `data/user/` was not read.

- **CYOD ownership asserted as a general rule:** Q0916 (key), Q0865, Q0870, Q0914, Q4436, Q0869, Q2484, Q5429 and Q6211
  (explanations), plus the 4.1 lesson (definition, explanation, misconception, diagram, comparison). All are covered by the
  staged batch and proposal.
- **Ownership stated in the scenario, consistent, no change:** Q3192, PBQ-0057, lesson EX01 item 5.
- **Neutral CYOD mentions:** Q0867 ("choose from an approved list") and Q0913 ("Buying a device from an approved list",
  which is consistent with NIST). evidence_levels 4.1-C18/C19/C20 reasons are fine as written ("ownership constraints").
- **COPE/BYOD ownership statements:** Q0867, Q0868, Q0915, Q3189, Q3190, Q3191, Q3225, Q4435, Q6209, Q6210, and lesson
  4.1-C18/C19. These agree with all sources and need no change.
- **"company-owned" used only as scenario context, unrelated to CYOD:** Q3092, Q3591, Q2991, Q5150. Q0686, Q1569, Q1965
  and Q3609 match only on "company buys" (insurance or procurement). No issue in any of them.
- No other curriculum objective, acronym note or PBQ mentions CYOD ownership.

## 5. Checks performed

- Each staged `before` record equals the live bank record. `tools/apply_revisions.plan()` accepts the batch with in-memory
  approvals: 9 applicable, 0 errors, and question_id, concept_id, purpose, domain, objective_id and correct_answer are
  unchanged. Option texts are unchanged.
- The batch and the curriculum proposal were applied to a **scratch copy** of the repository (not the repo itself) and
  tested from a temporary cwd. These modules passed: test_answer_cues, test_question_integrity, test_question_bank,
  test_question_identity, test_content_independence, test_independence_gate, test_b1_integrity, test_apply_revisions,
  test_curriculum, test_objective_modules, test_lesson_overlap_tool and test_content_audit. The **full suite was not
  completed**: it exceeded the 900 s limit in this session. An earlier version of the proposal set definition_basis to
  primary_source; that failed `test_definition_basis_is_honest`, so the change was withdrawn.
- Before anything is installed, an independent review file is still required; this adjudicator's own approval does not
  count.

## 6. Limits

- AI adjudication only, with no SME review. Industry usage of "CYOD = organization-owned" is documented here as an
  existing implementation, but it is not supported by any inspected authoritative source.
- PDF quotes come from a stdlib extraction; the typeset text differs trivially (word order, ligatures).
- Live glossary and vendor pages may change.
