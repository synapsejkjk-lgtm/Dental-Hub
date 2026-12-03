# Meta (Facebook + Instagram) lead ads connector

**Make scenario:** `Dental Hub · 5 · Meta Lead Ads Intake` (10243641)
**Test webhook:** `https://hook.eu2.make.com/avn9w3eminr26j87badwt3xuu3in5nse` (POST a lead in Graph API JSON shape)

## What it does
1. Receives a lead in Meta's standard shape (`field_data` name/values pairs + page/form/ad/campaign ids).
2. Finds the clinic by **Facebook Page ID** (`meta_page_id` in the Clinics store). Leads from unknown/inactive pages are ignored.
3. Extracts `full_name` (or `first_name`), `phone_number`, `email`; turns every other question into readable text
   ("how soon would you like treatment?: within 3 months") for Claude and the inbox.
4. Sets source `meta_lead_ad` or `instagram_lead_ad` (`platform = ig`), stores the **Meta lead id** as `click_id`
   (used later for Conversions API "started case" feedback), and reads marketing consent from any ticked custom
   disclaimer checkbox (`is_checked` "1"/true).
5. Sends `new_enquiry` to the Enquiry Desk -> Claude texts within a minute, scores, alerts staff, inbox.

## Test
```
curl -X POST https://hook.eu2.make.com/avn9w3eminr26j87badwt3xuu3in5nse -H 'Content-Type: application/json' --data @sample_lead.json
```
(`sample_lead.json` = Facebook full-arch lead with consent; `sample_lead_instagram.json` = Instagram single-implant lead, no consent.)

## Go live for a clinic (about 15 minutes)
1. Clinic adds you as an **admin/advertiser on their Facebook Page** (Business Manager > Page > Partners) and grants
   **Leads Access** (Business settings > Integrations > Leads access: allow your user / Make).
2. In Make: open scenario 5, replace module 1 (test webhook) with **Facebook Lead Ads > New Lead**, sign in with
   Facebook, pick the clinic's Page (and forms, or all). The output fields are the same names, so the other modules
   keep working.
3. Put the clinic's Page ID in the Clinics store (`meta_page_id`). The Page ID is in Page > About > Page transparency.
4. Lead form design: questions for treatment, timeline and dentures; a **custom disclaimer checkbox** for marketing
   consent; privacy policy link must mention SMS/WhatsApp follow-up by an automated assistant.
5. Use Meta's **Lead Ads Testing Tool** (developers.facebook.com/tools/lead-ads-testing) to send a test lead.

Notes: one Make Facebook connection can serve many clinic Pages. Duplicate submissions from the same phone update
the same lead (no duplicate CRM record), but Claude will send a fresh first text.
