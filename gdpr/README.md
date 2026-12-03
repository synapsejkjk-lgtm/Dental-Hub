# Ascend Clinic Growth: GDPR pack

> **Not legal advice.** These documents are working drafts based on how the platform is actually built (Nov 2026).
> Have a UK data-protection professional review them before you sign your first clinic, and again when you add a new
> channel or supplier. Placeholders look like `[THIS]`.

## Who is responsible for what
| Party | Role | Why |
|---|---|---|
| **Each dental clinic** | **Controller** of patient/enquiry data | It decides why and how patients are contacted; patients are its prospective patients. |
| **Ascend Clinic Growth** | **Processor** for the clinic's patient data | It runs the inbox, AI replies and automations only on the clinic's instructions under a DPA. |
| **Ascend Clinic Growth** | **Controller** for its own data | Clinic staff user accounts, the activity log for security, clinic business contacts, sales prospects, billing. |
| Make, Lovable/Supabase, Anthropic, Twilio, Google, etc. | **Sub-processors** | See `03-subprocessors.md`. |
| Meta and Google *as ad platforms* | Separate controllers | Lead-form data is collected under their own terms before it reaches us. |

## Files
| File | What it is | Who uses it |
|---|---|---|
| `01-lawful-bases.md` | Lawful basis + special-category condition for every processing purpose, PECR, AI/Art 22 analysis | Ascend + clinic |
| `02-dpa-template.md` | Data Processing Agreement (UK GDPR Art 28) between Ascend and each clinic | Sign with every clinic |
| `03-subprocessors.md` | Sub-processor list, locations, transfer safeguards, what each one sees | Annex to the DPA; keep current |
| `04-ropa.md` | Records of Processing Activities (Art 30) for Ascend as processor and as controller | Keep; the ICO can ask for it |
| `05-dpia.md` | Data Protection Impact Assessment (special-category data + AI) | Complete before go-live; clinics may reuse |
| `06-retention.md` | Retention schedule and how deletion actually happens | Ascend + clinic |
| `07-data-subject-requests.md` | Procedure + templates for access, erasure, objection, etc. | Ascend support + clinic reception |
| `08-breach-response.md` | Incident/breach plan with 24h/72h timelines | Ascend |
| `09-patient-notice-and-consent.md` | Patient privacy notice text, form consent wording, SMS/AI disclosure | Clinic website + forms |
| `10-golive-checklist.md` | What must be done before the first real patient | Ascend |

## What the product now does for GDPR (built in)
- **Erasure:** inbox → Privacy → Erase deletes the Make master record and the diary entry, and anonymises the inbox copy
  so results history still counts. The person goes on a do-not-contact list. The activity log stores a hash, not their
  details.
- **Access (SAR):** inbox → Privacy → Export downloads everything held about a person as JSON plus a readable page.
- **Requests register:** every data-subject request is logged with its 1-month deadline and overdue warnings.
- **Retention:** a daily job anonymises old enquiries automatically. Defaults: 24 months after last contact, or 24
  months after treatment started. Each clinic can change these.
- **Do-not-contact list:** opt-outs and erasures are stored as hashes. Win-back imports and sends skip them.
- **Transparency:** the AI says it's a virtual assistant on first contact and never claims to be human. Forms carry
  explicit consent wording that covers health information and AI, and there's a patient privacy page per clinic.
- **Security:** see the security section in `../ARCHITECTURE.md`.
