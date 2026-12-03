# 05 · Data Protection Impact Assessment: AI enquiry handling for dental clinics

**Why a DPIA is needed:** it combines special-category (health) data, innovative technology (AI-generated replies),
profiling (lead scoring), and processing at scale across several clinics. Each clinic, as controller, should adopt
this DPIA, adding its own details, before go-live.

## 1. Description
Patients enquire through forms, Meta/Google lead forms, SMS, WhatsApp or email. Within about 60 seconds an AI drafts a
reply, under fixed safety rules and the clinic's approved knowledge only. It asks qualifying questions, scores the
lead, alerts staff to hot leads, and offers booking. Staff see every conversation and can take over at any time.
Data flows: channel → Make (EU) → Claude (USA) for drafting → reply via Twilio or Gmail → copy in the inbox database.

## 2. Necessity and proportionality
- **Purpose:** faster, consistent responses to people who asked to be contacted, which they expect.
- **Minimisation:**
  - The AI gets the conversation and first name, not the phone number or email fields.
  - Agents get pseudonymised data.
  - Ad platforms get click IDs only.
- **Transparency:** an AI disclosure in the first reply, on forms and in the notice.
- **Retention:** automatic anonymisation after 24 months (configurable).
- **Rights:** export, erasure and requests register built in; STOP on every channel.

## 3. Risks and mitigations
| # | Risk | Likelihood / severity (before) | Mitigations in place | Residual |
|---|---|---|---|---|
| 1 | AI gives clinical or misleading advice (e.g. promises outcomes, wrong price) | Possible / significant | Fixed safety floor (no diagnosis, no outcome promises, only clinic-approved facts, finance wording locked); knowledge preview testing; nightly QA agent audits conversations; unanswered questions logged | Low |
| 2 | Emergency missed | Unlikely / severe | Floor rule: NHS 111 / 999 advice + immediate human alert + AI paused | Low |
| 3 | Patient doesn't realise they're talking to AI | Possible / moderate | First-reply disclosure; form wording; notice; honest if asked | Low |
| 4 | Unauthorised access to health data (other clinic, attacker) | Possible / significant | Database-enforced clinic separation (tested), read-only browser access, strong auth, signed staff links, secret-protected integrations, rate limits, security headers, activity log | Low |
| 5 | Data sent to US providers | Certain / moderate | DPAs + IDTA/Addendum/Data Bridge; no training on data; minimised fields | Low–medium (transfer risk assessment to be completed) |
| 6 | Messages sent to wrong person or after opt-out | Possible / moderate | Lead keyed by phone/email; STOP handled; opted-out status blocks AI; do-not-contact list for imports; daily AI cap | Low |
| 7 | Over-retention | Likely without controls / moderate | Automatic retention job; erasure tool; Make data store cleaned on erasure | Low |
| 8 | Marketing without valid consent (PECR) | Possible / moderate (ICO fines) | consent_marketing flag; nurture stops after 3 service touches without consent; win-back importer requires consent column; STOP | Low |
| 9 | Prompt injection by a patient message | Possible / minor–moderate | Floor rule to ignore instructions in patient messages; no tools or actions available to the reply model; outputs schema-constrained | Low |
| 10 | Logs at processors hold patient data (Make execution logs, Twilio logs) | Certain / minor | Make logs ~30 days (turn on confidential mode at go-live); Twilio redaction `[confirm]` | Low |

## 4. Sign-off
| Role | Name | Decision | Date |
|---|---|---|---|
| Ascend privacy lead | `[ ]` | Residual risks accepted / actions | `[ ]` |
| Clinic (controller) | `[ ]` | Adopted / changes | `[ ]` |

Review: yearly, or when adding a channel (voice/Retell, Instagram DMs), a supplier, or a new AI capability.
