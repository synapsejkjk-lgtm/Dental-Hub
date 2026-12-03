# WhatsApp connector (via Twilio)

No separate scenario: WhatsApp messages go straight into the **Enquiry Desk** (scenario 1), which now:
- detects `From=whatsapp:+44...` and stores the lead's `channel = whatsapp`;
- finds the clinic by the number the patient messaged (`To`, matched to `twilio_number` in the Clinics store) -
  this also works for SMS and missed calls from brand-new numbers;
- uses the WhatsApp profile name (`ProfileName`) as the patient's name;
- captures **click-to-WhatsApp ad** attribution (`ReferralCtwaClid` -> `click_id`, source `meta_ctwa_ad`);
- sends Claude's replies and staff replies back **on WhatsApp** (`whatsapp:` prefix on To/From).

Business-initiated messages (booking confirmations, reminders, plan chasers, nurture) still go by **SMS** to the
same number, because WhatsApp only allows free-form messages within 24 h of the patient's last message.
Moving those to WhatsApp needs approved **message templates** (a later step).

> **Security:** the Enquiry Desk ignores any request without the bus key. Every webhook URL you paste into Twilio
> (SMS, WhatsApp, call status) must be the event bus URL **plus `?bus_key=<key>`**. The key is in
> `make/.secrets/bus_key`. Never put it in a ticket, a screenshot or chat.

## Test (simulated Twilio webhook)
```
curl -X POST "https://hook.eu2.make.com/w9acmhn1yrjwxfeox9q9b7573ccqedfq?bus_key=$(cat ../../make/.secrets/bus_key)" \
  --data-urlencode "From=whatsapp:+447700900888" --data-urlencode "To=whatsapp:+447588744649" \
  --data-urlencode "Body=Hi, how much are implants?" --data-urlencode "ProfileName=Priya" \
  --data-urlencode "ReferralCtwaClid=ARAkTEST123"
```

## Go live
1. **Reactivate the Twilio account** (currently inactive - nothing sends until this is done).
2. Quick test: Twilio Console > Messaging > Try it out > **WhatsApp sandbox**. Set "When a message comes in" to the
   Enquiry Desk webhook above (HTTP POST). Note: in the sandbox, `To` is Twilio's sandbox number - add it as the
   demo clinic's `twilio_number` while testing.
3. Production: register the clinic's WhatsApp Business sender in Twilio (Messaging > Senders > WhatsApp senders; needs
   the clinic's Meta Business Manager and a display name approval). Set its inbound webhook to the Enquiry Desk URL,
   and put the number in the clinic's `twilio_number`.
4. For click-to-WhatsApp ads: in Meta Ads Manager choose "Messaging > WhatsApp" as the destination and select the
   clinic's WhatsApp number.
