# 03 · Sub-processors (Annex C)

Last reviewed: 2026-11-30. **Confirm each supplier's current DPA, data region and retention before go-live.** Items
marked `[confirm]` couldn't be verified from inside the build.

| Supplier | Used for | Data it sees | Location | Transfer safeguard | Retention at supplier |
|---|---|---|---|---|---|
| **Make** (Celonis) | Automation engine; **master copy** of each lead (data store); runs all scenarios | Everything in a lead | EU (eu2 region) | EU→UK adequacy | Data store until deleted (erasure deletes it). **Execution logs ~30 days**: consider "data is confidential" mode on patient scenarios at go-live, which stops payloads being stored in logs. |
| **Lovable** + **Lovable Cloud (Supabase)** | Inbox, staff logins, database mirror, patient booking/plan pages, hosting (Cloudflare) | Everything in a lead; staff accounts | `[confirm DB region]`; Lovable is EU (Sweden) | UK adequacy for EU; IDTA/Addendum for any US hosting | Until deleted/anonymised by the app; backups `[confirm]` |
| **Anthropic** | Claude: AI replies, summaries, knowledge preview; Managed Agents (reports) | Conversation, first name, treatment interest, clinic knowledge. Phone and email fields are not sent; they appear only if the patient types them into a message. Agents get pseudonymised data only (contact details redacted). | USA | UK Addendum/IDTA via Anthropic's DPA `[confirm UK-US Data Bridge status]` | Commercial API: not used for training; inputs/outputs kept for a limited period for trust and safety `[confirm current period; ask about zero-data-retention]` |
| **Twilio** | SMS, WhatsApp, missed-call text-back | Phone number, message text | USA/Ireland | UK-US Data Bridge / IDTA via Twilio DPA | Message logs per Twilio settings; set message-body redaction where available `[confirm]` |
| **Google** (Workspace: Gmail, Calendar) | Email replies to patients; consultation diary entries | Email address, message text; name, phone and AI brief in the diary entry | USA/EU | Google Cloud DPA, UK Addendum | Per the clinic's/Ascend's Workspace retention; erasure deletes the diary entry |
| **Meta** (Lead Ads, WhatsApp Business) | Receiving lead forms; WhatsApp channel | Lead-form answers; WhatsApp messages | Ireland/USA | Meta's terms; Meta is a separate controller for its own ad data | Meta's terms |
| **Google Ads** | Receiving lead forms; conversion feedback (later) | Lead-form answers; click ID + stage only (no health data) | USA/EU | Google Ads data processing terms | Google's terms |
| **Stripe** *(planned)* | Deposits | Name, email, amount | USA/Ireland | Stripe DPA | Stripe's terms (financial records 6+ years) |

## What we do NOT do
- Sell or share patient data with anyone outside this list.
- Use patient data to train AI models.
- Send messages, phone numbers or emails to ad platforms (only the click ID and stage).
- Mix one clinic's patient data into another clinic's view. Cross-clinic benchmarks use anonymised figures only.
