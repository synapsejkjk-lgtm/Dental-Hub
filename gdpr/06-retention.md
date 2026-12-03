# 06 · Retention schedule

| Data | Where | Kept for | How it's removed |
|---|---|---|---|
| Enquiry that never started treatment | Make data store (master) + inbox DB | **24 months after last contact** (clinic can change) | Daily job: Make record + diary entry deleted, inbox copy anonymised (stats kept) |
| Patient who started treatment | Same | **24 months after treatment started**. The clinical record lives in the clinic's own practice system, not here. | Same daily job |
| Erasure request | Same | Immediately on request (within 1 month) | Inbox → Privacy → Erase |
| Opted-out people | Do-not-contact list | **Hash only**, kept while the clinic is a client, so they are never re-contacted | Deleted with the clinic's data at contract end |
| Win-back contacts never contacted | Inbox DB | 12 months after import | Daily job |
| Activity (audit) log | Inbox DB | 24 months | Daily job |
| Data-subject request register | Inbox DB | 24 months after completion | Daily job |
| Make execution logs | Make | ~30 days (Make default) | Automatic at Make; consider confidential mode |
| Message logs | Twilio, Gmail sent items | Per supplier/account settings `[set and confirm]` | Configure in each service |
| AI request data | Anthropic | Supplier's commercial retention `[confirm]` | Automatic at supplier |
| Staff user accounts | Inbox | Until removed + 30 days | Team page → Remove |
| Clinic data at contract end | Everywhere | Export offered, then deleted within 30 days (backups within further 30) | Offboarding checklist |
| Ascend billing records | Accounts | 6 years | Manual |

Anonymised rows keep only: clinic, status, source, channel, treatment category, score/tier, key dates and £ values.
No name, contact details, messages or summary. This keeps monthly results accurate without personal data.
