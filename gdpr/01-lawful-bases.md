# 01 · Lawful bases, special-category conditions, PECR and AI

Enquiry data counts as **health data** (UK GDPR Art 9) once someone says, for example, "I wear a denture" or "my implant
failed". Treat **all** enquiry content as special category.

## Clinic (controller): patient and enquiry processing
| Purpose | Art 6 basis | Art 9 condition | Notes |
|---|---|---|---|
| Reply to an enquiry, qualify it, book a consultation | 6(1)(b), steps at the person's request before a contract; 6(1)(f) as fallback | **9(2)(a) explicit consent** (form checkbox), and/or **9(2)(h)** provision of health care under a duty of confidentiality (DPA s.11). **Have a lawyer confirm which the clinic relies on.** | Inbound SMS/WhatsApp/email carries no checkbox. The first AI reply identifies the assistant and links the notice, and 9(2)(h) is the stronger basis there. |
| Reminders and follow-ups about *this* enquiry (up to 3 touches) | 6(1)(f) legitimate interests (service messages) | as above | Service messages, not marketing. Every message allows STOP. |
| Nurture beyond the enquiry, offers, newsletters | 6(1)(a) consent | n/a (no health detail in marketing copy) | **PECR reg 22**: needs consent, or the soft opt-in (see below). |
| Win-back of old enquiries / unsigned plans | 6(1)(f) or 6(1)(a) | as first row | Only contacts with marketing consent, or a soft opt-in where an opt-out was offered at collection. The importer records `consent_marketing`; the AI cap and STOP apply. |
| Lead scoring and AI summary | 6(1)(f) | as first row | Profiling, **not** a solely automated decision with legal or similarly significant effect. See below. |
| Booking deposit / plan e-signature | 6(1)(b) contract | 9(2)(h) | Stripe is added later. |
| Ad conversion feedback (click IDs to Meta/Google) | 6(1)(f), or consent if the clinic's cookie/consent setup requires it | **No health data sent**: click ID + stage only | Check PECR reg 6 (cookies) on landing pages before turning on pixels. |

### Soft opt-in (PECR reg 22(3))
Allowed only if:
1. contact details were obtained during the sale *or negotiations for a sale* (a treatment enquiry counts);
2. the messages are about similar services; and
3. a simple opt-out was offered at collection **and** in every message.

The form's optional marketing checkbox and "Reply STOP" satisfy point 3. Without these, use explicit consent.

### AI and Article 22
- The AI writes replies and suggests a score.
- It does **not** decide whether someone gets treatment, credit or a consultation. Everyone can book, and staff see
  every lead and can take over at any time.
- So Art 22 (solely automated decisions with legal or similarly significant effects) is **not engaged**. It is still
  profiling, so the patient notice explains it and patients can ask for a person.
- **Finance:** the AI never assesses creditworthiness. It only uses the FCA-approved wording, and decisions sit with
  the broker or lender.

## Ascend (controller): its own data
| Purpose | Basis |
|---|---|
| Clinic staff user accounts, login security, activity log | 6(1)(b) contract with the clinic, 6(1)(f) security and accountability |
| Clinic business contacts, billing | 6(1)(b) and 6(1)(c) legal obligation (tax records, 6 years) |
| Prospecting clinics (Prospector agent) | 6(1)(f). PECR: email/SMS to **corporate subscribers** (Ltd/LLP) is allowed with an opt-out. **Sole traders and partnerships need consent.** Phone calls: screen against TPS/CTPS. |
| Anonymised benchmarks across clinics | Data is anonymised first, so it's outside UK GDPR. Clinics are told in the DPA. |
