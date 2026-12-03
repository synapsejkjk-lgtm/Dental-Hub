# 10 · GDPR go-live checklist

## Ascend (once)
- [ ] Company set up; **register with the ICO and pay the data protection fee** (ico.org.uk/fee; check the current tier).
- [ ] Name a privacy lead; set up a privacy@ mailbox (replace the placeholders in the staff notice and docs).
- [ ] Accept or sign the DPAs of: Make, Lovable/Supabase, Anthropic, Twilio, Google Workspace (and Stripe later). File them.
- [ ] Confirm `[confirm]` items in `03-subprocessors.md`: Supabase region, Anthropic retention / zero-data-retention, Twilio redaction.
- [ ] Complete a short transfer risk assessment for US suppliers (Anthropic, Twilio, Google).
- [ ] Review these documents with a UK data-protection professional.
- [ ] Turn on Make **"confidential"** mode for patient-data scenarios (1, 3, 4, 5, 6, 8, 9, 10), so payloads stop
      being stored in Make's execution logs. Do this after testing is finished: it makes debugging harder.
- [ ] Delete all test leads (Linda, Ken, Debug, Calendar Test, Patricia, Owen, Barbara, Derek, Graham Test-Tidy, Referral Test (447700900557), AI Source Test (447700900558),
      Regression Test, Erase Test, demo leads) with Privacy → Erase, reason "duplicate/test data".
- [ ] Set Gmail/Twilio log retention.

## Per clinic (onboarding)
- [ ] Signed services agreement + **DPA** (`02-dpa-template.md`).
- [ ] Clinic adopts the DPIA (`05-dpia.md`), adding its details.
- [ ] Clinic privacy policy updated (section in `09`), or `privacy_url` left empty to use the built-in page.
- [ ] Retention settings confirmed (defaults 24/24/12 months).
- [ ] Clinic staff told how to log data requests (Privacy page) and to forward anything unusual to Ascend.
- [ ] Win-back lists: only import contacts with a lawful basis (consent column filled honestly).
- [ ] Cookie/consent banner on the clinic's own site if ad pixels are used (PECR reg 6).
