# Email channel

Patients email the clinic. The AI replies in the same email thread within about a minute, qualifies and scores them,
and the conversation appears in the staff inbox like any text or WhatsApp lead.

## How it works
1. **Inbound**: the clinic's enquiry mailbox forwards every email to the Make mailhook
   `iyavj5vovf5tt4appjlwa9ct0rczpg5f@hook.eu2.make.com`.
   - Scenario 8 "Email Intake" runs instantly and uses no operations while idle.
2. **Clinic match**: the address the patient wrote to (To/CC) must appear in that clinic's `enquiry_email`
   (Clinics data store; comma list allowed). Forwarded mail keeps the original To address, so this works with
   auto-forwarding.
3. **Lead match**: one record per patient.
   - If the email contains a UK mobile number, the lead is keyed by that number. Texts, forms and email then share one
     record.
   - Otherwise it uses an existing lead with the same email address.
   - Otherwise it creates a new key `em-<email>`.
4. **Reply**: the Enquiry Desk sends the reply from the connected Gmail account with:
   - subject `Re: <original subject>`
   - `In-Reply-To` / `References` set, so it threads in the patient's mail app
   - `Reply-To` = the clinic's enquiry address, so the patient's answer comes back through the same route
5. **Everything else is channel-aware**: staff replies from the inbox, booking confirmations, plan links, reminders,
   no-show rebooks, plan chasing and review requests all go by email for email leads, and by SMS/WhatsApp for everyone
   else.

## Ignored automatically
- auto-replies (`Auto-Submitted`, `Precedence: bulk/list/junk`, `List-Unsubscribe`)
- no-reply, mailer-daemon and bounce senders
- mail from a Make mailhook (loop guard)
- unknown or inactive clinics
- empty bodies

Quoted history ("On ... wrote:", Outlook headers, `>` lines) is stripped before the AI sees the message.

## Setting up a real clinic
1. Add the clinic's enquiry address (e.g. `hello@clinic.co.uk`) to `enquiry_email` on its Clinics record.
2. Set up forwarding in the clinic's mailbox:
   - **Google Workspace or Gmail**: Settings → Forwarding → add the mailhook address. Make shows Google's
     verification email in the scenario history; copy the code from there. Then add a filter to forward enquiries, or
     forward everything.
   - **Microsoft 365**: add a mail-flow or inbox rule that forwards to the mailhook address.
3. Sending: for the prototype, replies are sent from the platform Gmail account and `Reply-To` points back to the
   clinic's address. For production, send as the clinic. Either add the clinic address as a verified "Send mail as"
   alias, or connect the clinic's own Gmail or Microsoft 365, or use SendGrid with SPF/DKIM on the clinic's domain.

## Demo setup
The demo clinic's `enquiry_email` is the mailhook address itself, so any email sent straight to the mailhook goes to
Smile Studio Leeds.

`Dental Hub · DEV · Send test patient email` (webhook `https://hook.eu2.make.com/3xy9zwgue9jb4rfxfcih4fwte92ayrgo`,
fields `subject`, `body`) sends a test email to the mailhook from the platform Gmail account. It can only send to the
mailhook. Delete it before going live.

## Requirements
The Gmail connection "My Gmail connection" (id 12895544) must include the **gmail.send** permission. If replies don't
arrive, reauthorise it in Make → Credentials.
