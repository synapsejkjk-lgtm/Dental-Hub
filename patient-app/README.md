# Patient app: booking, consult deposit, treatment-plan acceptance

**Live (public):** https://dental-hub-patient.lovable.app  ·  **Lovable project:** https://lovable.dev/projects/6684b65f-171b-4df4-9fe7-e451a9878838
**Backend:** Make `Dental Hub · 6 · Patient API` (10243740) - `https://hook.eu2.make.com/nbt7esmjdehrguj6r9tg78378vbdy9tf`

## Pages
- `/book/<clinic_id>` (optional `?name=&phone=` prefill): pick a slot from the clinic's consult days/times (Europe/London),
  enter details, pay the refundable consult deposit, get a confirmation and calendar file.
  This is the clinic's `booking_link`, so Claude shares it in conversations.
- `/plan/<private code>`: the patient sees the itemised plan, total and deposit, chooses **pay deposit** or **finance**
  (opens the clinic's broker link), e-signs with typed name + acceptance tick.

## What happens behind it
| Patient action | Result |
|---|---|
| Books a slot | Lead created/updated (source `booking_page`), deposit status `paid` + ref, status `booked`; Enquiry Desk texts a confirmation, sends the patient brief to staff, schedules the day-before reminder and the no-show check; the slot disappears for other patients. |
| Opens plan link | `plan_viewed_at` recorded (staff can see the plan was opened). |
| Signs + pays deposit | `plan_accepted_at`, signature name, deposit ref saved; status `started`; staff alerted; review/referral ask scheduled at +14 days. |
| Signs + chooses finance | Same, but status `plan_accepted` (awaiting finance approval); staff alerted to follow up; plan chasers stop. |

Staff create plans in the inbox (plan builder) -> Inbox API `create_plan` -> UUID private code, items saved,
status `plan_sent`, patient texted the link, day 2/7/14 chasers start.

## Clinic settings used (Clinics data store)
`consult_days` (1=Mon..7=Sun), `consult_times` (HH:mm), `consult_minutes`, `consult_deposit` (£, 0 = no deposit),
`deposit_terms`, `finance_link` (broker application URL), `finance_wording` (FCA wording shown verbatim), `address`.

## Privacy
The Patient API strips private fields (staff mobile, AI notes, score, conversation, contact details, click ids...)
before responding. Plans are reachable only by their unguessable UUID link. Booking availability exposes only taken
start times, never who booked them.

## Payments - TEST MODE
`src/lib/payments.ts` -> `payDeposit(amount, description)` currently returns a `DEMO-xxxx` reference without charging.
To go live: create a Stripe account, then replace `payDeposit` with Stripe Checkout (a Make scenario creates the
Checkout Session with the clinic's Stripe Connect account; Stripe's `checkout.session.completed` webhook calls the
Patient API with the real payment reference). Until then nothing is charged and pages say "TEST MODE".

## Known limits (prototype)
- No server-side double-booking lock (two people choosing the same slot in the same minute could both book).
- No cancel/reschedule page yet (patients reply to the text; staff change it in the inbox).
- Consult bookings aren't yet written to the clinic's calendar / practice-management system (`calendar_id` field is reserved for this).
- Finance approval isn't confirmed automatically; staff move `plan_accepted` -> `started` when the broker approves.
