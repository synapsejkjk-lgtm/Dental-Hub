# 02 · Data Processing Agreement (template)

**Between** `[CLINIC LEGAL NAME]` ("Clinic", controller), `[address]`, ICO reg `[no.]`,
**and** `[ASCEND CLINIC GROWTH LTD]` ("Ascend", processor), company no. `[no.]`, `[address]`, ICO reg `[no.]`.

This DPA forms part of the services agreement dated `[date]` ("Agreement"). It meets UK GDPR Art 28(3).

## 1. Subject matter and duration
Ascend processes Personal Data for the Clinic to provide the Ascend Clinic Growth service: answering and qualifying
treatment enquiries, booking, follow-ups, reporting and related support. The DPA runs for as long as Ascend processes
Clinic Personal Data.

## 2. Details of processing (Annex A)
- **Data subjects:** people who enquire about treatment, the Clinic's prospective and existing patients, Clinic staff users.
- **Data:**
  - name and contact details (phone, email)
  - enquiry messages and conversation history
  - treatment interest, timeline and finance interest
  - booking details, plan details and e-signature name
  - ad click IDs and source
  - for staff: name, email, role and activity log
- **Special category:** health information that patients volunteer in messages.
- **Operations:** collection from the Clinic's channels; storage; AI-assisted drafting of replies and summaries;
  sending messages; scheduling; reporting; deletion.
- **Retention:** per `06-retention.md`, or as the Clinic sets in its settings.

## 3. Ascend's obligations
Ascend shall:
- (a) process only on the Clinic's documented instructions (this DPA, the Agreement and the Clinic's settings), and tell
  the Clinic if an instruction appears to break data-protection law;
- (b) ensure everyone with access is under confidentiality;
- (c) apply the security measures in Annex B;
- (d) use sub-processors only as in clause 4;
- (e) help the Clinic answer data-subject requests: the inbox provides export, erasure and a requests register, and
  Ascend forwards any request it receives directly within **2 working days**;
- (f) help with security, breach notification, DPIAs and ICO consultation (Arts 32–36);
- (g) at the end of the service, at the Clinic's choice, return (export) and then delete Clinic Personal Data within
  **30 days**, unless law requires retention. Backups expire within a further 30 days;
- (h) make available the information needed to show compliance, and allow audits at most once a year on 30 days'
  notice, or after a breach.

## 4. Sub-processors
The Clinic gives general authorisation for the sub-processors in `03-subprocessors.md` (Annex C). Ascend will give
**30 days'** notice of additions or replacements by email. The Clinic may object on reasonable data-protection grounds;
if unresolved, the Clinic may terminate the affected service. Ascend imposes equivalent obligations on each
sub-processor and stays liable for them.

## 5. International transfers
Where a sub-processor processes data outside the UK, Ascend ensures a valid transfer mechanism: UK adequacy
regulations, the UK IDTA or the UK Addendum to the EU SCCs, or the UK-US Data Bridge for certified US companies, with a
transfer risk assessment.

## 6. Personal data breaches
Ascend notifies the Clinic **without undue delay and in any case within 24 hours** of becoming aware of a breach
affecting Clinic data. The notice includes what is known about the nature, categories and approximate numbers, likely
consequences, and measures taken, and is updated as facts emerge. The Clinic decides on notifying the ICO (72 hours)
and patients. See `08-breach-response.md`.

## 7. AI
Ascend uses AI models (Annex C) to draft replies and summaries:
- AI providers process data only to return the output, and do **not** use Clinic data to train models under Ascend's
  commercial terms.
- The AI does not make decisions with legal or similarly significant effects.
- The Clinic can see every message, pause the AI for any conversation, and edit the knowledge and rules the AI follows.

## 8. Liability, law
As per the Agreement. Governed by the law of England and Wales.

**Annex A:** processing details (clause 2). **Annex B:** security measures (below). **Annex C:** sub-processors
(`03-subprocessors.md`).

### Annex B: security measures (summary, keep in sync with ARCHITECTURE.md)
- **Encryption and access:**
  - TLS everywhere; data at rest encrypted by the hosting providers.
  - Role-based access; each clinic's staff see only their clinic (enforced in the database, tested).
  - Leaked-password check, 12-character passwords, 8-hour idle sign-out, login throttling.
- **Monitoring:** an activity log of logins, failed logins, exports, erasures, invites and publishes, which app users
  can't change.
- **Integrations:**
  - Secrets live server-side only.
  - Every integration endpoint needs a secret key and is rate-limited.
  - Staff text-message links are signed per lead.
- **AI:** a per-patient daily cap on AI replies; fixed safety rules the clinic can't switch off.
- **Data handling:** automatic retention deletion, and a do-not-contact list stored as hashes.
- **People:** staff confidentiality; least-privilege admin access; supplier due diligence.
