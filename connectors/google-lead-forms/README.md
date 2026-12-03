# Google Ads lead form connector

Leads from a Google Ads **lead form asset** (Search, YouTube, Discover/Demand Gen) reach the Enquiry Desk within
seconds. The AI replies by text, or by email if the patient gave no phone number. The lead is scored and appears in
the inbox with source "google_lead_form". The `gclid` is kept for offline conversion upload later.

Scenario: `Dental Hub · 9 · Google Ads Lead Form Intake` (10256156)

## Set up one clinic (about 5 minutes)
1. **Choose a key** for the clinic, a long random string, e.g. from a password manager.
2. **Make → Data stores → "Dental Hub - Settings (private)"**: add or edit the record
   - key: `google_lead_key__<clinic_id>` (demo: `google_lead_key__demo-smile-studio`)
   - value: the key from step 1
   The demo record currently holds the placeholder `TEST-KEY-replace-me`. Replace it.
3. **Google Ads** → Campaign → Assets → Lead form → edit the form → **Lead delivery** → Webhook integration:
   - Webhook URL: `https://hook.eu2.make.com/3w9jq6pquwgsjswfimu6yyd8o8cqedui?clinic=<clinic_id>`
     (demo: `...?clinic=demo-smile-studio`)
   - Key: the same key as step 2
   - Click **Send test data**. You should get a success tick. A test lead appears in the inbox marked
     "(TEST LEAD)", with source `google_lead_form_test`, so it is kept apart from real results.
4. In the form, ask at least **name + phone** (and email). Recommended qualifying questions:
   - "What treatment are you interested in?": single tooth / several teeth / all teeth (full arch) / dentures
   - "When would you like to start?": as soon as possible / within 3 months / 3-12 months / just researching
   These answers go to the AI, so its first reply skips questions already answered.

## Behaviour
- **Wrong key, unknown clinic or inactive clinic**: Google gets a 401 and nothing is stored.
- **Valid lead**: Google gets a 200 straight away, then the lead goes to the Enquiry Desk as `new_enquiry`.
- **Phone present**: the lead is keyed by mobile number and replies go by text/WhatsApp. If the patient already
  exists, it merges into their record.
- **No phone**: the lead is keyed by email and replies go by email.
- **Consent**: `consent_marketing` is false. Google lead forms give consent to be contacted about this enquiry, not
  long-term marketing, so nurture stops after the first 3 touches (PECR).

## Testing without Google
`sample_lead.json` is a real-format payload:
```
curl -X POST "https://hook.eu2.make.com/3w9jq6pquwgsjswfimu6yyd8o8cqedui?clinic=demo-smile-studio" \
  -H 'content-type: application/json' --data-binary @sample_lead.json
```
(It uses the placeholder key, so it stops working once you replace the key, which is the point.)
