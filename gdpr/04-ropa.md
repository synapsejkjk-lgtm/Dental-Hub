# 04 · Records of Processing Activities (UK GDPR Art 30)

## Part A: Ascend as PROCESSOR (Art 30(2))
| Item | Record |
|---|---|
| Processor | `[Ascend Clinic Growth Ltd]`, `[address]`, privacy@ascendclinicgrowth.co.uk `[placeholder]`. DPO: not required (not large-scale *core* monitoring/special-category processing as a public body; review as client numbers grow). Privacy lead: `[name]` |
| Controllers acted for | Each client clinic (list kept in the inbox Clinics table + signed DPAs folder) |
| Categories of processing | Receiving and storing enquiries; AI-drafted replies and summaries; sending SMS/WhatsApp/email; booking and diary entries; plan pages and e-signature; follow-up and win-back messages; reporting; data-subject request support; retention deletion |
| Transfers outside UK | Anthropic (USA), Twilio (USA), Google (USA). Safeguards in `03-subprocessors.md` |
| Security | DPA Annex B |

## Part B: Ascend as CONTROLLER (Art 30(1))
| Activity | Purpose | Data subjects | Data | Recipients | Retention | Basis |
|---|---|---|---|---|---|---|
| Staff user accounts | Provide logins, security | Clinic staff | Name, email, role, login times, activity log | Lovable/Supabase | Account life + 30 days; activity log 24 months | 6(1)(b), 6(1)(f) |
| Client management and billing | Contracts, invoicing | Clinic owners/managers | Name, business contact details, billing | Accountant, Stripe (later) | 6 years after contract ends (tax) | 6(1)(b), 6(1)(c) |
| Sales prospecting | Win new clinic clients | Clinic owners/managers (business contacts) | Name, business email/phone, public practice info | Anthropic (research agent) | 12 months if no response, then delete | 6(1)(f); PECR corporate-subscriber rules |
| Support and complaints | Help clients | Clinic staff; occasionally patients | Contact details, issue description | — | 24 months | 6(1)(b)/(f) |
| Anonymised benchmarks | Product improvement, marketing claims | — | Aggregated, anonymised metrics | — | Indefinite (not personal data) | n/a |
