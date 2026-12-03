# 09 · Patient privacy notice, consent wording and AI disclosure

The patient app now serves a per-clinic notice at `https://dental-hub-patient.lovable.app/privacy/<clinic_id>`,
built from the clinic's settings. If a clinic has its own website privacy policy, it should add a section like the one
below and set `privacy_url` in the clinic settings.

## Form consent (required, unticked)
> I agree to `{Clinic}` contacting me about my enquiry by phone, text, WhatsApp or email, and to them using any health
> information I share to help with my enquiry. Replies may come from an AI assistant supervised by the clinic team.
> See how we handle your enquiry.

## Marketing (optional, unticked)
> Send me occasional news and offers (optional) – unsubscribe any time.

## First AI reply (platform rule, automatic)
The assistant introduces itself as `{Clinic}`'s virtual assistant (an AI), says a team member can take over at any
time, and never claims to be human.

## Section for a clinic's own privacy policy
> **Enquiries and our virtual assistant.** When you enquire with us (online form, Facebook/Instagram or Google lead
> form, text, WhatsApp or email) we use your details and anything you tell us, including information about your teeth
> or health, to reply, answer your questions and help you book a consultation. Our enquiry service is provided by
> Ascend Clinic Growth, which acts on our instructions. Replies may be written by an AI assistant that follows rules we
> set; it doesn't diagnose or decide whether treatment is right for you (only our dentist does that at consultation),
> and you can ask to speak to a person at any time. Our providers include Make (EU), Lovable/Supabase, Anthropic (USA),
> Twilio (USA) and Google, under contracts and UK-approved safeguards for international transfers. If your enquiry
> doesn't go ahead we delete or anonymise it 24 months after we were last in touch. We only send offers if you opted
> in, and you can reply STOP at any time. You can ask for a copy of your data, or ask us to correct or delete it, by
> contacting `[clinic email/phone]`. You can also complain to the ICO (ico.org.uk).

Consent wording is versioned in the patient app (`CONSENT_VERSION`). Keep a changelog here when it changes:

| Version | Date | Change |
|---|---|---|
| v2026-11 | 2026-11-30 | First version: contact + health info + AI disclosure; separate optional marketing |
