# Website enquiry form: install guide

## For a new clinic (you, once per clinic)
1. Add the clinic to the **Dental Hub - Clinics** data store in Make (key = clinic ID, e.g. `smile-studio-leeds`):
   `clinic_name`, `alert_phone` (staff mobile, +44…), `booking_link`, `price_from` (the only prices the AI may quote),
   `website`, `active = true`. Setting `active` to false switches the clinic's form off.
2. Generate its snippet:
   ```
   python3 build_snippet.py smile-studio-leeds https://clinic-site.co.uk/privacy > snippet-smile-studio-leeds.html
   ```

## For the clinic's web person
Paste the snippet into a **Custom HTML / Embed code** block on any page (WordPress, Wix, Squarespace, Webflow…).
The form can go on several pages, and you can change the heading or button text:
`data-heading="Free implant consultation"` `data-button="Check if I'm suitable"`.

## What it does
- Fields: name, UK mobile, email (optional), treatment, message (optional), contact consent (required),
  marketing consent (optional).
- Keeps the **Google/Meta ad click ID** and **UTM tags** from the landing URL for 90 days, so an enquiry is
  linked to the ad even if the visitor browses first. Source is set to `google_ads`, `meta_ad`, the UTM
  source, or `website_form`.
- Spam protection: hidden honeypot field, minimum 2.5 s fill time, server-side UK phone check, known/active
  clinic check. Rejected submissions never reach the AI.
- On success it fires `dataLayer` event `dental_hub_enquiry` (Google Tag Manager) and `fbq('track','Lead')`
  (Meta Pixel) if the site has them.
- The clinic's staff mobile and prices stay server-side and never appear in the page source.

## Flow
form → **Scenario 4 · Website Form Intake** (validate + add clinic settings) → **Enquiry Desk** (Claude reply
within a minute, scoring, staff alert, CRM record) → **Staff inbox**.
