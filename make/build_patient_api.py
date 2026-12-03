"""Generates 'Dental Hub · 6 · Patient API' - public backend for the patient booking + treatment-plan pages.

GET  ?action=config&clinic_id=ID            -> {"clinic": {...public clinic fields}, "taken": ["<ISO>", ...]}
POST action=book (form-encoded)             -> books consult (+ demo deposit ref) -> Enquiry Desk status_update
GET  ?action=get_plan&token=T               -> {"plan": {...public plan fields}, "clinic": {...}}
POST action=accept_plan (token, signed_name, choice=deposit|finance, consent=yes, deposit_ref)

Only public fields leave Make: private fields are stripped from the JSON with a regex blacklist
(STRIP below). A plan is only reachable with its unguessable token (UUID).
"""
import json, sys

HOOK = 4546645
LEADS, CLINICS = 215105, 215184
from secrets_local import EVENT_BUS  # includes ?bus_key=
TWILIO, FROM = 13527408, "+447588744649"
CORS = [{"key": "Access-Control-Allow-Origin", "value": "*"}, {"key": "Content-Type", "value": "application/json"}]

CLINIC_PRIVATE = ["alert_phone", "twilio_number", "meta_page_id", "calendar_id", "booking_link", "price_from"]
LEAD_PRIVATE = ["clinic_id", "clinic_name", "clinic_alert_phone", "booking_link", "price_from", "plan_link", "phone",
                "email", "source", "channel", "click_id", "treatment", "first_message", "score", "tier",
                "finance_interest", "timeline", "ai_summary", "takeover", "created_at", "first_reply_at",
                "callback_due_at", "called_back_at", "consult_booked_via", "consult_deposit", "consult_deposit_status",
                "consult_deposit_ref", "plan_token", "plan_viewed_at", "plan_deposit_ref", "started_at", "chase_step",
                "next_action_at", "last_contact_at", "conversation", "consent_marketing",
                "email_subject", "email_message_id", "email_reply_to", "calendar_event_id",
                "booking_token", "cancelled_at", "cancel_reason", "wants_rebook", "reschedule_count", "booking_changed_at",
                "ai_day", "ai_count"]

def STRIP(expr, keys):
    pat = r'/\x22(' + "|".join(keys) + r')\x22:(\x22(?:[^\x22\\]|\\.)*\x22|[^,}\x22]*),?/g'
    return 'replace(replace(%s; "%s"; emptystring); "/,\\}/g"; "}")' % (expr, pat)

PHONE_KEY = '{{replace(replace(1.phone; "/[^0-9]/g"; emptystring); "/^0/"; "44")}}'
UK = r"^(0|44)[1-9][0-9]{8,9}$"

def c(a, o, b=None):
    d = {"a": a, "o": o}
    if b is not None: d["b"] = b
    return d

def respond(i, body, status=200, name="Respond"):
    return {"id": i, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
            "mapper": {"status": status, "body": body, "headers": CORS}, "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}

def to_json(i, obj, name):
    return {"id": i, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
            "mapper": {"object": obj}, "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}

def forward(i, fields, name, flt=None):
    m = {"id": i, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
         "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                    "urlEncodedBodyContent": [{"name": k, "value": v} for k, v in fields.items()],
                    "parseResponse": False, "stopOnHttpError": True,
                    "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
         "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
    if flt: m["filter"] = flt
    return m

def search(i, ds, flt, name, limit=1):
    return {"id": i, "module": "datastore:SearchRecord", "version": 1,
            "parameters": {"datastore": ds, "limit": limit, "continueWhenNoRes": True},
            "mapper": {"filter": flt}, "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}

ACT = lambda a: c("{{1.action}}", "text:equal", a)

# ---- Google Calendar (clinic's consultation diary; optional per clinic via Clinics.calendar_id)
GCAL = 12893938          # Make Google connection with calendar scope
EVENT_DS = 668154        # data structure "Dental Hub - Calendar event" (so names/briefs are JSON-escaped)
INBOX = "https://dental-hub-inbox.lovable.app"
CAL = "{{2.data.calendar_id}}"
ISO = '"YYYY-MM-DDTHH:mm:ss[Z]"; "UTC"'
SLOT_START = "{{formatDate(parseDate(1.consult_at); %s)}}" % ISO
SLOT_END = "{{formatDate(addMinutes(parseDate(1.consult_at); ifempty(2.data.consult_minutes; 45)); %s)}}" % ISO
HAS_CAL = c("{{2.data.calendar_id}}", "exist")
NO_CAL = c("{{2.data.calendar_id}}", "notexist")

def gcal(i, url, method, name, qs=None, body=None, flt=None, ignore=False):
    m = {"id": i, "module": "google-calendar:makeApiCall", "version": 5, "parameters": {"__IMTCONN__": GCAL},
         "mapper": {"url": url, "method": method, "headers": [{"key": "Content-Type", "value": "application/json"}],
                    "qs": [{"key": k, "value": v} for k, v in (qs or {}).items()]},
         "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
    if body: m["mapper"]["body"] = body
    if flt: m["filter"] = flt
    if ignore: m["onerror"] = [{"id": i + 100, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]
    return m

def router(i, routes):
    return {"id": i, "module": "builtin:BasicRouter", "version": 1, "mapper": None,
            "metadata": {"designer": {"x": 0, "y": 0}}, "routes": [{"flow": r} for r in routes]}

# ---- config
r_config = {"flow": [
    search(10, LEADS, [[c("clinic_id", "text:equal", "{{ifempty(1.clinic_id; \"none\")}}"), c("status", "text:equal", "booked")]],
           "Booked consults (taken slots)", limit=500),
    {"id": 11, "module": "util:TextAggregator", "version": 1,
     "parameters": {"feeder": 10, "rowSeparator": "other", "otherRowSeparator": ","},
     "mapper": {"value": "\"{{10.data.consult_at}}\""}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Taken list"}}},
    to_json(12, "{{2.data}}", "Clinic to JSON"),
    router(17, [
        [gcal(14, "/v3/calendars/" + CAL + "/events", "GET", "Busy times in clinic calendar (next 22 days)",
              qs={"timeMin": "{{formatDate(now; %s)}}" % ISO, "timeMax": "{{formatDate(addDays(now; 22); %s)}}" % ISO,
                  "singleEvents": "true", "maxResults": "250", "fields": "items(start,end,transparency,status)"},
              flt={"name": "clinic has a calendar", "conditions": [[HAS_CAL]]}),
         to_json(15, "{{14.body.items}}", "Busy to JSON"),
         respond(16, "{\"clinic\":{{%s}},\"taken\":[{{11.text}}],\"busy\":{{ifempty(15.json; \"[]\")}}}" % STRIP("12.json", CLINIC_PRIVATE),
                 name="Return config + busy")],
        [dict(respond(13, "{\"clinic\":{{%s}},\"taken\":[{{11.text}}],\"busy\":[]}" % STRIP("12.json", CLINIC_PRIVATE), name="Return config"),
              filter={"name": "no calendar", "conditions": [[NO_CAL]]})],
    ]),
]}
r_config["flow"][0]["filter"] = {"name": "config for active clinic", "conditions": [[ACT("config"), c("{{2.data.active}}", "boolean:equal", "true")]]}

# ---- book
VALID_BOOK = [ACT("book"), c("{{1.company_website}}", "notexist"), c("{{1.name}}", "exist"),
              c('{{replace(1.phone; "/[^0-9]/g"; emptystring)}}', "text:pattern", UK),
              c("{{1.consent_contact}}", "text:equal:ci", "yes"), c("{{1.consult_at}}", "exist"),
              c("{{2.data.active}}", "boolean:equal", "true")]
def SAVE(i, flt):
    m = {"id": i, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": LEADS},
     "mapper": {"key": PHONE_KEY, "upsert": True, "overwriteArrays": False, "data": {
         "name": "{{ifempty(20.name; trim(1.name))}}",
         "phone": "+" + PHONE_KEY.strip("{}").join(["{{", "}}"]),
         "email": "{{ifempty(trim(1.email); 20.email)}}",
         "clinic_id": "{{1.clinic_id}}", "clinic_name": "{{2.data.clinic_name}}",
         "clinic_alert_phone": "{{2.data.alert_phone}}", "booking_link": "{{2.data.booking_link}}",
         "price_from": "{{2.data.price_from}}",
         "source": "{{ifempty(20.source; \"booking_page\")}}",
         "channel": "{{ifempty(20.channel; \"sms\")}}",
         "created_at": "{{ifempty(20.created_at; now)}}",
         "takeover": "{{if(20.takeover; true; false)}}",
         "consent_marketing": "{{if(1.consent_marketing = \"true\"; true; ifempty(20.consent_marketing; false))}}",
         "consult_booked_via": "booking_page",
         "consult_deposit": "{{ifempty(2.data.consult_deposit; 0)}}",
         "consult_deposit_status": "{{if(1.deposit_ref; \"paid\"; \"none\")}}",
         "consult_deposit_ref": "{{1.deposit_ref}}",
     }}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Save booking + deposit"}}}
    m['filter'] = flt
    return m
def FWD(i):
    return forward(i, {"event": "status_update", "phone": PHONE_KEY, "status": "booked", "consult_at": "{{1.consult_at}}",
                 "name": "{{trim(1.name)}}", "clinic_id": "{{1.clinic_id}}", "clinic_name": "{{2.data.clinic_name}}",
                 "clinic_alert_phone": "{{2.data.alert_phone}}", "booking_link": "{{2.data.booking_link}}",
                 "price_from": "{{2.data.price_from}}"}, "Enquiry Desk: booked (confirmation, brief, reminder)")
r_book = {"flow": [
    {"id": 20, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": LEADS},
     "mapper": {"key": PHONE_KEY, "returnWrapped": False},
     "filter": {"name": "valid booking", "conditions": [VALID_BOOK]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Existing lead?"}}},
    router(60, [
        # A: clinic calendar configured -> re-check the slot is still free in the diary, then book + create event
        [gcal(24, "/v3/calendars/" + CAL + "/events", "GET", "Is the slot still free in the diary?",
              qs={"timeMin": SLOT_START, "timeMax": SLOT_END, "singleEvents": "true", "maxResults": "5",
                  "fields": "items(id,transparency,status)"},
              flt={"name": "clinic has a calendar", "conditions": [[HAS_CAL]]}),
         router(61, [
             [SAVE(51, {"name": "slot free", "conditions": [[c("{{length(24.body.items)}}", "number:equal", "0")]]}),
              FWD(52),
              respond(53, "{\"ok\":true}", name="Booked"),
              {"id": 54, "module": "json:CreateJSON", "version": 1, "parameters": {"type": EVENT_DS, "space": ""},
               "mapper": {
                   "summary": "Consultation – {{trim(1.name)}}",
                   "location": "{{2.data.address}}",
                   "description": "Implant consultation booked online via Dental Hub.\n\nPatient: {{trim(1.name)}}\nPhone: +" + PHONE_KEY +
                                  "\nEmail: {{ifempty(trim(1.email); 20.email)}}\nSource: {{ifempty(20.source; \"booking page\")}}" +
                                  "\nDeposit: £{{ifempty(2.data.consult_deposit; 0)}} {{if(1.deposit_ref; \"paid\"; \"not paid\")}}" +
                                  "\n\nPatient brief (AI):\n{{ifempty(20.ai_summary; \"No conversation yet - booked directly online.\")}}" +
                                  "\n\nOpen in the inbox: " + INBOX + "/?lead=" + PHONE_KEY,
                   "start": {"dateTime": SLOT_START, "timeZone": "Europe/London"},
                   "end": {"dateTime": SLOT_END, "timeZone": "Europe/London"},
                   "extendedProperties": {"private": {"dentalhub_lead": PHONE_KEY}}},
               "metadata": {"designer": {"x": 0, "y": 0, "name": "Calendar event body"}}},
              gcal(55, "/v3/calendars/" + CAL + "/events", "POST", "Add consultation to clinic diary", body="{{54.json}}", ignore=True),
              {"id": 56, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": LEADS},
               "mapper": {"key": PHONE_KEY, "upsert": False, "overwriteArrays": False,
                          "data": {"calendar_event_id": "{{55.body.id}}"}},
               "metadata": {"designer": {"x": 0, "y": 0, "name": "Remember calendar event"}}}],
             [dict(respond(57, "{\"ok\":false,\"error\":\"slot_taken\",\"message\":\"Sorry, that time has just been taken - please choose another.\"}", 409, "Slot taken"),
                   filter={"name": "slot busy in diary", "conditions": [[c("{{length(24.body.items)}}", "number:greater", "0")]]})],
         ])],
        # B: no calendar -> book as before
        [SAVE(21, {"name": "no calendar", "conditions": [[NO_CAL]]}), FWD(22), respond(23, "{\"ok\":true}", name="Booked")],
    ]),
]}
r_book_bad = {"flow": [respond(25, "{\"ok\":false,\"error\":\"Please check your details and try again.\"}", 400, "Reject booking")]}
r_book_bad["flow"][0]["filter"] = {"name": "invalid booking", "conditions": [
    [ACT("book"), c("{{1.company_website}}", "exist")], [ACT("book"), c("{{1.name}}", "notexist")],
    [ACT("book"), c('{{replace(1.phone; "/[^0-9]/g"; emptystring)}}', "text:notpattern", UK)],
    [ACT("book"), c("{{1.consent_contact}}", "text:notequal:ci", "yes")], [ACT("book"), c("{{1.consult_at}}", "notexist")],
    [ACT("book"), c("{{2.data.active}}", "boolean:notequal", "true")]]}

# ---- get_plan
TOKEN = "{{ifempty(1.token; \"none\")}}"
r_plan = {"flow": [
    search(30, LEADS, [[c("plan_token", "text:equal", TOKEN)]], "Plan by private code"),
    {"id": 31, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(30.data.clinic_id; \"none\")}}", "returnWrapped": True},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic"}}},
    to_json(32, "{{30.data}}", "Plan to JSON"),
    to_json(33, "{{31.data}}", "Clinic to JSON"),
    respond(34, "{\"plan\":{{ifempty(%s; \"null\")}},\"clinic\":{{ifempty(%s; \"null\")}}}" % (
        STRIP("32.json", LEAD_PRIVATE), STRIP("33.json", CLINIC_PRIVATE)), name="Return plan"),
    {"id": 35, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": LEADS},
     "mapper": {"key": "{{30.key}}", "upsert": False, "overwriteArrays": False, "data": {"plan_viewed_at": "{{now}}"}},
     "filter": {"name": "first view", "conditions": [[c("{{30.key}}", "exist"), c("{{30.data.plan_viewed_at}}", "notexist")]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Mark plan viewed"}}},
    {"id": 36, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": "https://hook.eu2.make.com/ugxthdanwudbb1228v8y3k457575w4dy", "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": "key", "value": "{{30.key}}"}], "parseResponse": False, "stopOnHttpError": False,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "onerror": [{"id": 37, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Mirror to Supabase"}}},
]}
r_plan["flow"][0]["filter"] = {"name": "get_plan", "conditions": [[ACT("get_plan")]]}

# ---- accept_plan
STARTED = "{{if(1.choice = \"deposit\"; \"started\"; \"plan_accepted\")}}"
r_accept = {"flow": [
    search(40, LEADS, [[c("plan_token", "text:equal", TOKEN)]], "Plan by private code"),
    {"id": 41, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": LEADS},
     "mapper": {"key": "{{40.key}}", "upsert": False, "overwriteArrays": False, "data": {
         "plan_accepted_at": "{{now}}", "plan_signed_name": "{{trim(1.signed_name)}}",
         "plan_payment_choice": "{{1.choice}}", "plan_deposit_ref": "{{1.deposit_ref}}"}},
     "filter": {"name": "valid, not yet accepted", "conditions": [[
         c("{{40.key}}", "exist"), c("{{1.signed_name}}", "exist"), c("{{1.consent}}", "text:equal:ci", "yes"),
         c("{{1.choice}}", "text:pattern", "^(deposit|finance)$"), c("{{40.data.plan_accepted_at}}", "notexist")]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Save e-signature"}}},
    forward(42, {"event": "status_update", "phone": "{{40.key}}", "status": STARTED},
            "Enquiry Desk: started / plan_accepted"),
    respond(43, "{\"ok\":true}", name="Accepted"),
    {"id": 44, "module": "twilio:SendSMS", "version": 2, "parameters": {"__IMTCONN__": TWILIO},
     "mapper": {"fromType": "phone", "from": FROM, "to": "{{40.data.clinic_alert_phone}}", "messageBody": "body",
                "body": "✅ Plan accepted: {{40.data.name}} {{40.data.phone}} signed \"{{40.data.plan_title}}\" "
                        "(£{{40.data.plan_value}}). {{if(1.choice = \"deposit\"; \"Deposit paid - case started.\"; \"Applying for finance - follow up on approval.\")}}"},
     "onerror": [{"id": 45, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Tell clinic"}}},
]}
r_accept["flow"][0]["filter"] = {"name": "accept_plan", "conditions": [[ACT("accept_plan")]]}
r_accept_bad = {"flow": [respond(46, "{\"ok\":false,\"error\":\"Please type your full name and tick the box to sign.\"}", 400, "Reject signature")]}
r_accept_bad["flow"][0]["filter"] = {"name": "invalid signature", "conditions": [
    [ACT("accept_plan"), c("{{1.signed_name}}", "notexist")], [ACT("accept_plan"), c("{{1.consent}}", "text:notequal:ci", "yes")],
    [ACT("accept_plan"), c("{{1.choice}}", "text:notpattern", "^(deposit|finance)$")]]}

# ---- manage booking (patient link /booking/<token>; staff use the same actions with staff_token = inbox token)
import pathlib
INBOX_TOKEN = pathlib.Path(__file__).resolve().parent.parent.joinpath("secrets/inbox_token.txt").read_text().strip()
UUID = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
BTOK = "{{ifempty(1.token; \"none\")}}"
STAFF_OK = c("{{1.staff_token}}", "text:equal", INBOX_TOKEN)
NOT_STAFF = c("{{ifempty(1.staff_token; \"x\")}}", "text:notequal", INBOX_TOKEN)
BY = "{{if(1.staff_token = \"%s\"; \"staff\"; \"patient\")}}" % INBOX_TOKEN
def clinic_of(i, lead):
    return {"id": i, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
            "mapper": {"key": "{{ifempty(%d.data.clinic_id; \"none\")}}" % lead, "returnWrapped": True},
            "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic of booking"}}}
def cutoff(clin):
    return "{{addHours(now; ifempty(%d.data.change_cutoff_hours; 24))}}" % clin
def upd_lead(i, key, data, name):
    return {"id": i, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": LEADS},
            "mapper": {"key": key, "upsert": False, "overwriteArrays": False, "data": data},
            "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
NAME_CLEAN = "{{replace(first(split(ifempty(70.data.name; \"there\"); \" \")); \"/[^A-Za-z' -]/g\"; emptystring)}}"

r_getb = {"flow": [
    dict(search(70, LEADS, [[c("booking_token", "text:equal", BTOK)]], "Booking by private code"),
         filter={"name": "get_booking", "conditions": [[ACT("get_booking"), c("{{1.token}}", "text:pattern", UUID)]]}),
    router(71, [
        [dict(clinic_of(72, 70), filter={"name": "found", "conditions": [[c("{{70.key}}", "exist")]]}),
         to_json(73, "{{72.data}}", "Clinic to JSON"),
         respond(74, "{\"booking\":{\"first_name\":\"" + NAME_CLEAN + "\",\"consult_at\":\"{{70.data.consult_at}}\","
                 "\"status\":\"{{70.data.status}}\",\"clinic_id\":\"{{70.data.clinic_id}}\","
                 "\"cutoff_hours\":{{ifempty(72.data.change_cutoff_hours; 24)}},"
                 "\"consult_minutes\":{{ifempty(72.data.consult_minutes; 45)}},"
                 "\"deposit_status\":\"{{ifempty(70.data.consult_deposit_status; \"none\")}}\"},"
                 "\"clinic\":{{%s}}}" % STRIP("73.json", CLINIC_PRIVATE), name="Return booking")],
        [dict(respond(75, "{\"error\":\"not_found\"}", 404, "Unknown link"),
              filter={"name": "not found", "conditions": [[c("{{70.key}}", "notexist")]]})],
    ]),
]}

# reschedule
R_BASE = [c("{{80.key}}", "exist"), c("{{80.data.status}}", "text:equal", "booked"),
          c("{{1.consult_at}}", "date:greater", "{{addHours(now; 2)}}"), c("{{1.consult_at}}", "text:notequal", "{{80.data.consult_at}}")]
NEW_START = "{{formatDate(parseDate(1.consult_at); %s)}}" % ISO
NEW_END = "{{formatDate(addMinutes(parseDate(1.consult_at); ifempty(81.data.consult_minutes; 45)); %s)}}" % ISO
OTHERS_IN_SLOT = "{{length(remove(map(84.body.items; \"id\"); ifempty(80.data.calendar_event_id; \"none\")))}}"
def resched_do(i0, with_cal):
    mods = [
        upd_lead(i0, "{{80.key}}", {"reschedule_count": "{{ifempty(80.data.reschedule_count; 0) + 1}}", "booking_changed_at": "{{now}}"},
                 "Count the change"),
        forward(i0 + 1, {"event": "status_update", "phone": "{{80.key}}", "status": "booked", "consult_at": "{{1.consult_at}}",
                         "change": "rescheduled", "changed_by": BY}, "Enquiry Desk: moved (confirm + tell clinic)"),
        respond(i0 + 2, "{\"ok\":true,\"consult_at\":\"{{1.consult_at}}\"}", name="Moved"),
    ]
    if with_cal:
        mods.append(gcal(i0 + 3, "/v3/calendars/{{81.data.calendar_id}}/events/{{80.data.calendar_event_id}}", "PATCH",
                              "Move diary entry",
                              body="{\"start\":{\"dateTime\":\"" + NEW_START + "\",\"timeZone\":\"Europe/London\"},"
                                   "\"end\":{\"dateTime\":\"" + NEW_END + "\",\"timeZone\":\"Europe/London\"}}",
                              flt={"name": "has diary entry", "conditions": [[c("{{80.data.calendar_event_id}}", "exist")]]},
                              ignore=True))
    return mods
r_resched = {"flow": [
    dict(search(80, LEADS, [[c("booking_token", "text:equal", BTOK)]], "Booking by private code"),
         filter={"name": "reschedule", "conditions": [[ACT("reschedule"), c("{{1.token}}", "text:pattern", UUID), c("{{1.consult_at}}", "exist")]]}),
    clinic_of(81, 80),
    router(82, [
        [router(83, [
            [gcal(84, "/v3/calendars/{{81.data.calendar_id}}/events", "GET", "Is the new slot free in the diary?",
                  qs={"timeMin": NEW_START, "timeMax": NEW_END, "singleEvents": "true", "maxResults": "10", "fields": "items(id,transparency,status)"},
                  flt={"name": "clinic has a calendar", "conditions": [[c("{{81.data.calendar_id}}", "exist")]]}),
             router(85, [
                 [dict(m, **({"filter": {"name": "slot free (ignoring own entry)", "conditions": [[c(OTHERS_IN_SLOT, "number:equal", "0")]]}} if k == 0 else {}))
                  for k, m in enumerate(resched_do(86, True))],
                 [dict(respond(90 + 0, "{\"ok\":false,\"error\":\"slot_taken\",\"message\":\"Sorry, that time has just been taken - please choose another.\"}", 409, "Slot taken"),
                       filter={"name": "slot busy", "conditions": [[c(OTHERS_IN_SLOT, "number:greater", "0")]]})],
             ])],
            [dict(m, **({"filter": {"name": "no calendar", "conditions": [[c("{{81.data.calendar_id}}", "notexist")]]}} if k == 0 else {}))
             for k, m in enumerate(resched_do(186, False))],
         ])],
        [respond(91, "{\"ok\":false,\"error\":\"cannot_change\",\"message\":\"This booking can't be changed online any more - please call the clinic.\"}", 400, "Can't move")],
    ]),
]}
# route filters on router 82: allowed vs not allowed
r_resched["flow"][2]["routes"][0]["flow"][0]["filter"] = {"name": "allowed (before cut-off, or staff)", "conditions": [
    R_BASE + [c("{{80.data.consult_at}}", "date:greater", cutoff(81))], R_BASE + [STAFF_OK]]}
r_resched["flow"][2]["routes"][1]["flow"][0]["filter"] = {"name": "not allowed", "conditions": [
    [c("{{80.key}}", "notexist")], [c("{{80.data.status}}", "text:notequal", "booked")],
    [c("{{1.consult_at}}", "date:lessorequal", "{{addHours(now; 2)}}")],
    [c("{{80.data.consult_at}}", "date:lessorequal", cutoff(81)), NOT_STAFF]]}

# cancel
C_OK = [c("{{92.key}}", "exist"), c("{{92.data.status}}", "text:equal", "booked"), c("{{92.data.consult_at}}", "date:greater", "{{now}}")]
REASON = "{{substring(replace(ifempty(1.reason; emptystring); \"/[\\r\\n\\t]+/g\"; \" \"); 0; 200)}}"
REBOOK = "{{if(1.rebook = \"yes\"; \"yes\"; \"no\")}}"
def cancel_fwd(i, late):
    return forward(i, {"event": "status_update", "phone": "{{92.key}}", "status": "cancelled", "cancel_reason": REASON,
                       "wants_rebook": REBOOK, "late": late, "changed_by": BY}, "Enquiry Desk: cancelled" + (" (late)" if late == "yes" else ""))
r_cancel = {"flow": [
    dict(search(92, LEADS, [[c("booking_token", "text:equal", BTOK)]], "Booking by private code"),
         filter={"name": "cancel_booking", "conditions": [[ACT("cancel_booking"), c("{{1.token}}", "text:pattern", UUID)]]}),
    clinic_of(93, 92),
    router(94, [
        [router(95, [
            [gcal(96, "/v3/calendars/{{93.data.calendar_id}}/events/{{92.data.calendar_event_id}}", "DELETE", "Remove from diary",
                  flt={"name": "has diary entry", "conditions": [[c("{{93.data.calendar_id}}", "exist"), c("{{92.data.calendar_event_id}}", "exist")]]},
                  ignore=True)],
            [dict(cancel_fwd(97, "yes"), filter={"name": "inside cut-off (late)", "conditions": [[c("{{92.data.consult_at}}", "date:lessorequal", cutoff(93))]]}),
             respond(98, "{\"ok\":true,\"late\":true}", name="Cancelled (late)")],
            [dict(cancel_fwd(99, "no"), filter={"name": "before cut-off", "conditions": [[c("{{92.data.consult_at}}", "date:greater", cutoff(93))]]}),
             respond(100, "{\"ok\":true,\"late\":false}", name="Cancelled")],
        ])],
        [respond(101, "{\"ok\":false,\"error\":\"cannot_cancel\",\"message\":\"This booking can't be cancelled online - please call the clinic.\"}", 400, "Can't cancel")],
    ]),
]}
r_cancel["flow"][2]["routes"][0]["flow"][0]["filter"] = {"name": "can cancel", "conditions": [C_OK]}
r_cancel["flow"][2]["routes"][1]["flow"][0]["filter"] = {"name": "cannot cancel", "conditions": [
    [c("{{92.key}}", "notexist")], [c("{{92.data.status}}", "text:notequal", "booked")], [c("{{92.data.consult_at}}", "date:lessorequal", "{{now}}")]]}

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Patient API"}}},
    {"id": 2, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(1.clinic_id; \"none\")}}", "returnWrapped": True},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Clinic (booking actions)"}}},
    {"id": 3, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 600, "y": 0}},
     "routes": [r_config, r_book, r_book_bad, r_plan, r_accept, r_accept_bad, r_getb, r_resched, r_cancel]},
]
for r_i, r in enumerate(flow[2]["routes"]):
    for m_i, m in enumerate(r["flow"]):
        m["metadata"]["designer"].update({"x": 900 + 300 * m_i, "y": -750 + 300 * r_i})
bp = {"name": "Dental Hub · 6 · Patient API (booking + plans)", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
