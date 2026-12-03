"""Generates the Make blueprint for 'Dental Hub · 1 · Enquiry Desk (event bus)'.

One webhook receives every event. Event types:
  new_enquiry      - form / landing page / Meta lead ad / IG / FB / WhatsApp / email (normalised upstream)
  inbound_message  - patient replied (Twilio SMS webhook can point straight at the hook: From/Body)
  missed_call      - Twilio call status callback (From/CallStatus) -> missed-call text-back
  takeover         - one-tap staff takeover (?event=takeover&phone=..&takeover=true|false)
  status_update    - clinic marks called_back / booked / attended / plan_sent / started / lost
  reactivate       - week-1 reactivation of old enquiries & unsigned plans
"""
import json, sys

DS = 215105
CLINICS = 215184   # Dental Hub - Clinics (key = clinic_id)          # Dental Hub - Leads data store
HOOK = 4545846       # Dental Hub - Event Bus webhook
from secrets_local import BUS_KEY, EVENT_BUS_HOOK as HOOK_URL, SIG_EXPR
SIG = "&sig={{%s}}" % SIG_EXPR   # per-lead signature for staff one-tap links (key never sent by SMS)
CLAUDE_CONN = 14763147  # Make connection "Dental Hub Claude"
TWILIO = 13527408
FROM = "+447588744649"
MODEL = "claude-opus-5-5"

_id = [100]
def nid():
    _id[0] += 1
    return _id[0]

def keep(field, new=None):
    """Prefer new value, else keep what is already stored (record = module 3)."""
    return "{{ifempty(%s; 3.%s)}}" % (new or f"1.{field}", field)

def sms(to, body, flt=None, label="SMS", from_=None):
    m = {
        "id": nid(), "module": "twilio:SendSMS", "version": 2,
        "parameters": {"__IMTCONN__": TWILIO},
        "mapper": {"fromType": "phone", "from": from_ or FROM, "to": to, "messageBody": "body", "body": body},
        "metadata": {"designer": {"x": 0, "y": 0, "name": label}},
        # Keep the flow alive if SMS fails (e.g. Twilio suspended) so the CRM still updates.
        "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
    }
    if flt: m["filter"] = flt
    return m

GMAIL = 12895544   # Make Gmail connection used to send patient emails (needs gmail.send scope)
IS_EMAIL = "{{6.channel}}"
def _and(flt, c, name):
    if not flt: return {"name": name, "conditions": [[c]]}
    return {"name": flt["name"] + " / " + name, "conditions": [g + [c] for g in flt["conditions"]]}

def email(body, label="Email patient", flt=None):
    """Reply in the patient's email thread. Reply-To = clinic enquiry address so answers come back to the mailhook."""
    m = {
        "id": nid(), "module": "google-email:sendAnEmail", "version": 4,
        "parameters": {"__IMTCONN__": GMAIL},
        "mapper": {
            "to": ["{{ifempty(1.email; 3.email)}}"],
            "subject": "Re: {{replace(ifempty(1.email_subject; ifempty(3.email_subject; \"Your enquiry\")); \"/^(re:\\s*)+/i\"; emptystring)}}",
            "bodyType": "rawHtml",
            "content": "<div style=\"font-family:Arial,sans-serif;font-size:15px;line-height:1.5;white-space:pre-line\">" + body + "</div>",
            "emailHeaders": [
                {"key": "Reply-To", "value": "{{ifempty(1.email_reply_to; 3.email_reply_to)}}"},
                {"key": "In-Reply-To", "value": "{{ifempty(1.email_message_id; 3.email_message_id)}}"},
                {"key": "References", "value": "{{ifempty(1.email_message_id; 3.email_message_id)}}"},
            ],
        },
        "metadata": {"designer": {"x": 0, "y": 0, "name": label}},
        "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
    }
    m["filter"] = _and(flt, {"a": IS_EMAIL, "o": "text:equal", "b": "email"}, "channel = email")
    return m

def to_patient(to, body, label, flt=None, from_=None):
    """Same message on the patient's channel: SMS/WhatsApp, or email for email leads."""
    s_ = sms(to, body, label=label + " (SMS/WhatsApp)", from_=from_)
    s_["filter"] = _and(flt, {"a": IS_EMAIL, "o": "text:notequal", "b": "email"}, "channel not email")
    e_ = email(body, label=label + " (email)", flt=flt)
    return s_, e_

def update(data, label="Update lead", flt=None):
    m = {
        "id": nid(), "module": "datastore:UpdateRecord", "version": 1,
        "parameters": {"datastore": DS},
        "mapper": {"key": "{{2.phone}}", "upsert": True, "overwriteArrays": False, "data": data},
        "metadata": {"designer": {"x": 0, "y": 0, "name": label}},
    }
    if flt: m["filter"] = flt
    return m

def cond(a, o, b=None):
    c = {"a": a, "o": o}
    if b is not None: c["b"] = b
    return c

PATIENT = "+{{2.phone}}"   # SMS (business-initiated messages: confirmations, plan links)
EMAIL_KEY = "contains(2.phone; \"em-\")"
PHONE_FIELD = "{{if(%s; emptystring; \"+\")}}{{if(%s; 3.phone; 2.phone)}}" % (EMAIL_KEY, EMAIL_KEY)
EMAIL_FIELDS = {"email_subject": "{{ifempty(1.email_subject; 3.email_subject)}}",
                "email_message_id": "{{ifempty(1.email_message_id; 3.email_message_id)}}",
                "email_reply_to": "{{ifempty(1.email_reply_to; 3.email_reply_to)}}"}
WA = "{{if(6.channel = \"whatsapp\"; \"whatsapp:\"; emptystring)}}"
PATIENT_CH = WA + "+{{2.phone}}"      # replies go back on the channel the patient used
FROM_CH = WA + FROM
STAFF = "{{ifempty(1.clinic_alert_phone; 3.clinic_alert_phone)}}"
CLINIC = "{{ifempty(1.clinic_name; ifempty(3.clinic_name; \"the clinic\"))}}"
BOOK = "{{ifempty(1.booking_link; 3.booking_link)}}"
NAME = "{{ifempty(1.name; ifempty(3.name; \"there\"))}}"
STAMP = "{{formatDate(now; \"DD/MM HH:mm\"; \"Europe/London\")}}"
TAKEOVER_LINK = HOOK_URL + "?event=takeover&takeover=true&phone={{2.phone}}" + SIG
CALLED_LINK = HOOK_URL + "?event=status_update&called_back=true&phone={{2.phone}}" + SIG

# ---------------------------------------------------------------- AI coordinator
from bot_prompt import FLOOR, CONTEXT_FALLBACK, FIELDS, SCHEMA, FALLBACKS
INBOX_APP = "https://dental-hub-inbox.lovable.app"
SYNC_CONN = 14764631   # Make HTTP API-key connection "Dental Hub Inbox sync" (x-sync-secret)
CTX_ID = nid()
ctx = {"id": CTX_ID, "module": "http:MakeRequest", "version": 4,
       "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
       "mapper": {"url": INBOX_APP + "/api/public/bot-context?clinic_id={{encodeURL(ifempty(6.clinic_id; \"none\"))}}",
                  "method": "get", "parseResponse": True, "stopOnHttpError": False,
                  "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
       "metadata": {"designer": {"x": 0, "y": 0, "name": "Bot rules + clinic knowledge"}}}
SYSTEM = FLOOR + "\n\n{{ifempty(%d.data.system; \"%s\")}}" % (CTX_ID, CONTEXT_FALLBACK)

RAW = (
    "CLINIC: " + CLINIC + "\n"
    "BOOKING LINK: {{ifempty(1.booking_link; ifempty(3.booking_link; \"not provided - offer a callback instead\"))}}\n"
    "EVENT: {{2.event}}\nCHANNEL: {{6.channel}}\n"
    "SOURCE: {{ifempty(1.source; ifempty(3.source; \"sms\"))}}\n"
    "KNOWN NAME: {{ifempty(1.name; ifempty(3.name; 1.ProfileName))}}\n"
    "TREATMENT SELECTED ON FORM: {{ifempty(1.treatment; 3.treatment)}}\n"
    "PREVIOUS SCORE: {{3.score}}\n"
    "CONVERSATION SO FAR:\n{{ifempty(3.conversation; \"(none - this is first contact)\")}}\n\n"
    "NEW MESSAGE FROM PATIENT:\n{{ifempty(2.message; \"(no text)\")}}"
)


AI_ID = nid()
ai = {
    "id": AI_ID, "module": "anthropic-claude:createAMessage", "version": 1,
    "parameters": {"__IMTCONN__": CLAUDE_CONN},
    "mapper": {
        "model": MODEL,
        "effort": "medium",                          # Opus 5.5 default; set explicitly
        "fallbacks": FALLBACKS,   # server-side fallback if Opus 5.5 declines
        "max_tokens": 16000,
        "system": SYSTEM,
        "messages": [{"role": "user", "inputType": "single", "content": RAW}],
        "outputFormat": {"type": "json_schema", "schema": SCHEMA},
    },
    "metadata": {"designer": {"x": 0, "y": 0, "name": "Claude coordinator: reply + qualify + score"}},
}
A = AI_ID
LOG_AI = ("{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] PATIENT ({{2.event}}): {{ifempty(2.message; \"-\")}}\n["
          + STAMP + "] AI: {{" + f"{A}.reply_sms" + "}}")

# Daily AI reply budget per lead (cost + loop protection). Over the cap the chat is handed to staff.
AI_DAILY_CAP = 25
TODAY = 'formatDate(now; "YYYY-MM-DD"; "Europe/London")'
USED = "{{if(3.ai_day = %s; ifempty(3.ai_count; 0); 0)}}" % TODAY

ai_update = update({
    "clinic_id": keep("clinic_id"), "clinic_name": keep("clinic_name"),
    "clinic_alert_phone": keep("clinic_alert_phone"), "booking_link": keep("booking_link"),
    "price_from": keep("price_from"),
    "name": "{{ifempty(1.name; ifempty(3.name; ifempty(1.ProfileName; %d.patient_name)))}}" % A,
    "phone": PHONE_FIELD,
    "email": keep("email"),
    **EMAIL_FIELDS,
    "source": "{{ifempty(3.source; ifempty(1.source; if(1.ReferralCtwaClid; \"meta_ctwa_ad\"; if(6.channel = \"whatsapp\"; \"whatsapp\"; if(6.channel = \"email\"; \"email\"; if(2.event = \"missed_call\"; \"phone\"; \"sms\"))))))}}",
    "channel": "{{6.channel}}",
    "click_id": "{{ifempty(1.click_id; ifempty(1.ReferralCtwaClid; 3.click_id))}}",
    "treatment": "{{%d.treatment}}" % A,
    "first_message": "{{ifempty(3.first_message; 2.message)}}",
    "score": "{{%d.score}}" % A, "tier": "{{%d.tier}}" % A,
    "finance_interest": "{{%d.finance_interest}}" % A, "timeline": "{{%d.timeline}}" % A,
    "ai_summary": "{{%d.patient_brief}}" % A,
    "status": "{{if(%d.opt_out; \"opted_out\"; if(ifempty(3.status; \"new\") = \"new\"; \"contacted\"; 3.status))}}" % A,
    "takeover": "{{%d.needs_human}}" % A,
    "created_at": "{{ifempty(3.created_at; now)}}",
    "first_reply_at": "{{ifempty(3.first_reply_at; now)}}",
    "callback_due_at": "{{if(%d.tier = \"hot\"; if(3.tier = \"hot\"; ifempty(3.callback_due_at; addMinutes(now; 5)); addMinutes(now; 5)); ifempty(3.callback_due_at; if(%d.tier = \"warm\"; addMinutes(now; 60); addHours(now; 24))))}}" % (A, A),
    "last_contact_at": "{{now}}",
    "chase_step": "{{switch(ifempty(3.status; \"new\"); \"new\"; 0; \"contacted\"; 0; 3.chase_step)}}",
    "next_action_at": "{{switch(ifempty(3.status; \"new\"); \"new\"; addHours(now; 24); \"contacted\"; addHours(now; 24); 3.next_action_at)}}",
    "conversation": LOG_AI,
    "consent_marketing": keep("consent_marketing"),
    "referred_by": "{{ifempty(3.referred_by; 1.referred_by)}}",
    "source_detail": "{{ifempty(3.source_detail; 1.source_detail)}}",
    "referrer_host": "{{ifempty(3.referrer_host; 1.referrer_host)}}",
    "heard_from": "{{ifempty(3.heard_from; 1.heard_from)}}",
    "ai_day": "{{%s}}" % TODAY,
    "ai_count": "{{if(3.ai_day = %s; ifempty(3.ai_count; 0) + 1; 1)}}" % TODAY,
}, "Upsert lead in CRM")

reply, reply_email = to_patient(PATIENT_CH, "{{%d.reply_sms}}" % A, "Reply to patient (<60s)", from_=FROM_CH)

staff_alert = sms(STAFF,
    "{{if(%d.needs_human; \"⚠️ NEEDS A HUMAN - AI paused\"; \"🔥 HOT LEAD - call within 5 min\")}}\n" % A +
    "{{ifempty(1.name; ifempty(3.name; %d.patient_name))}} +{{2.phone}}\n" % A +
    "{{%d.treatment}} | score {{%d.score}} | finance: {{if(%d.finance_interest; \"yes\"; \"no\")}}\n" % (A, A, A) +
    "{{%d.patient_brief}}\n\n" % A +
    "Call brief: " + INBOX_APP + "/?lead={{2.phone}}&brief=1\nMark called: " + CALLED_LINK + "\nTake over chat: " + TAKEOVER_LINK,
    flt={"name": "Hot (newly) or needs human", "conditions": [
        [cond("{{%d.tier}}" % A, "text:equal", "hot"), cond("{{3.tier}}", "text:notequal", "hot")],
        [cond("{{%d.needs_human}}" % A, "boolean:equal", "true")],
    ]},
    label="Alert clinic staff")

def fan(*ms):
    return {"id": nid(), "module": "builtin:BasicRouter", "version": 1, "mapper": None,
            "metadata": {"designer": {"x": 0, "y": 0}}, "routes": [{"flow": [m]} for m in ms]}

MIRROR_HOOK = "https://hook.eu2.make.com/ugxthdanwudbb1228v8y3k457575w4dy"
def mirror():
    """Copy the (just-updated) lead into Supabase via the Mirror scenario. Fire-and-forget."""
    return {"id": nid(), "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
            "mapper": {"url": MIRROR_HOOK, "method": "post", "contentType": "urlEncoded",
                       "urlEncodedBodyContent": [{"name": "key", "value": "{{2.phone}}"}],
                       "parseResponse": False, "stopOnHttpError": False,
                       "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
            "metadata": {"designer": {"x": 0, "y": 0, "name": "Mirror to Supabase"}},
            "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]}

gap_log = {"id": nid(), "module": "http:MakeRequest", "version": 4,
           "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
           "mapper": {"url": INBOX_APP + "/api/public/knowledge-gap", "method": "post", "contentType": "json",
                      "inputMethod": "jsonString",
                      "jsonStringBodyContent": "{\"clinic_id\":\"{{6.clinic_id}}\",\"lead_key\":\"{{2.phone}}\",\"question\":\"{{replace(%d.knowledge_gap; \"/[\\x22\\\\\\n\\r\\t]/g\"; \"'\")}}\"}" % A,
                      "parseResponse": False, "stopOnHttpError": False,
                      "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
           "filter": {"name": "bot could not answer", "conditions": [[cond("{{%d.knowledge_gap}}" % A, "exist")]]},
           "metadata": {"designer": {"x": 0, "y": 0, "name": "Log unanswered question"}},
           "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]}
# ---------------------------------------------------------------- safety net: Claude failed / gave no reply
STOP_RE = "^\\s*(stop|stopall|unsubscribe|cancel|end|quit|opt ?out)\\W*$"
INBOX_LINK = INBOX_APP + "/?lead={{2.phone}}"
IS_STOP = 'contains(split("stop,stopall,unsubscribe,cancel,end,quit,optout,opt out"; ","); lower(trim(ifempty(2.message; emptystring))))'
def failsafe(why):
    """Patient still gets an answer, staff take the chat, CRM + inbox updated. Never for reactivation sends."""
    log = update({
        "clinic_id": keep("clinic_id"), "clinic_name": keep("clinic_name"),
        "clinic_alert_phone": keep("clinic_alert_phone"), "booking_link": keep("booking_link"),
        "price_from": keep("price_from"),
        "name": "{{ifempty(1.name; ifempty(3.name; 1.ProfileName))}}",
        "phone": PHONE_FIELD, "email": keep("email"), **EMAIL_FIELDS,
        "source": ai_update["mapper"]["data"]["source"], "channel": "{{6.channel}}",
        "click_id": "{{ifempty(1.click_id; ifempty(1.ReferralCtwaClid; 3.click_id))}}",
        "treatment": "{{ifempty(1.treatment; 3.treatment)}}",
        "first_message": "{{ifempty(3.first_message; 2.message)}}",
        "status": "{{ifempty(3.status; \"new\")}}",
        "takeover": "{{true}}",
        "created_at": "{{ifempty(3.created_at; now)}}",
        "callback_due_at": "{{ifempty(3.callback_due_at; addMinutes(now; 15))}}",
        "last_contact_at": "{{now}}",
        "ai_failed_at": "{{now}}",
        "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] PATIENT ({{2.event}}): {{ifempty(2.message; \"-\")}}\n["
                        + STAMP + "] SYSTEM: AI could not reply (" + why + ") - staff alerted, chat handed to staff{{if(" + IS_STOP + "; \" (patient opted out - no holding message)\"; \"; holding message sent\")}}",
        "consent_marketing": keep("consent_marketing"),
        "referred_by": "{{ifempty(3.referred_by; 1.referred_by)}}",
        "source_detail": "{{ifempty(3.source_detail; 1.source_detail)}}",
        "referrer_host": "{{ifempty(3.referrer_host; 1.referrer_host)}}",
        "heard_from": "{{ifempty(3.heard_from; 1.heard_from)}}",
    }, "Safety net: log + hand to staff", flt={"name": "not a reactivation send", "conditions": [[
        cond("{{2.event}}", "text:notequal", "reactivate")]]})
    hold_body = ("{{if(2.event = \"missed_call\"; \"Sorry we missed your call\"; \"Thanks for your message\")}}"
                 + "{{if(ifempty(1.name; 3.name); \", \" + first(split(trim(ifempty(1.name; 3.name)); \" \")); emptystring)}}. " + CLINIC + " has it and a member of the team will "
                 + "get back to you shortly. If you have a dental emergency, please call NHS 111.")
    no_stop = {"name": "not an opt-out", "conditions": [[cond("{{ifempty(2.message; emptystring)}}", "text:notpattern:ci", STOP_RE)]]}
    hs, he = to_patient(PATIENT_CH, hold_body, "Safety net: holding reply", flt=no_stop, from_=FROM_CH)
    ping = sms(STAFF, "⚠️ AI COULD NOT REPLY - please reply yourself\n{{ifempty(1.name; ifempty(3.name; \"Patient\"))}} +{{2.phone}} ({{6.channel}})\n"
               "\"{{ifempty(2.message; \"(missed call)\")}}\"\nA holding message was sent. Chat is with you.\nOpen: " + INBOX_LINK
               + "\nHand back to AI: " + HOOK_URL + "?event=takeover&takeover=false&phone={{2.phone}}" + SIG,
               label="Safety net: alert clinic staff")
    router = fan(mirror(), hs, he, ping)
    router["routes"].append({"flow": ascend_alert(why)})
    return [log, router]

SETTINGS_DS = 215486   # Settings store; key ascend_alert_phone = Ascend's own phone for platform alerts
def ascend_alert(why):
    """Tell Ascend (not just the clinic) whenever the safety net fires. Number lives in the Settings store."""
    get = {"id": nid(), "module": "datastore:GetRecord", "version": 1,
           "parameters": {"datastore": SETTINGS_DS}, "mapper": {"key": "ascend_alert_phone", "returnWrapped": False},
           "metadata": {"designer": {"x": 0, "y": 0, "name": "Ascend alert phone"}},
           "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]}
    ping = sms("{{%d.value}}" % get["id"],
               "⚠️ Dental Hub: AI failed (" + why + ") for {{ifempty(6.clinic_name; \"unknown clinic\")}}\n"
               "+{{2.phone}} ({{6.channel}}, {{2.event}})\n\"{{ifempty(2.message; \"-\")}}\"\n"
               "Clinic alerted, chat handed to staff.\nOpen: " + INBOX_LINK,
               flt={"name": "Ascend phone set", "conditions": [[cond("{{%d.value}}" % get["id"], "exist")]]},
               label="Safety net: alert Ascend")
    return [get, ping]

ai["onerror"] = failsafe("error")
ok_route = {"flow": [ai_update, fan(mirror(), reply, reply_email, staff_alert, gap_log)]}
ok_route["flow"][0]["filter"] = {"name": "AI wrote a reply", "conditions": [[cond("{{%d.reply_sms}}" % A, "exist")]]}
empty_route = {"flow": failsafe("empty reply")}
empty_route["flow"][0]["filter"] = {"name": "AI gave no reply / not a reactivation send", "conditions": [[
    cond("{{%d.reply_sms}}" % A, "notexist"), cond("{{2.event}}", "text:notequal", "reactivate")]]}
route_ai = {"flow": [ctx, ai, {"id": nid(), "module": "builtin:BasicRouter", "version": 1, "mapper": None,
                               "metadata": {"designer": {"x": 0, "y": 0}}, "routes": [ok_route, empty_route]}]}
route_ai["flow"][0]["filter"] = {"name": "AI handles (not taken over / opted out)", "conditions": [[
    cond("{{2.event}}", "text:pattern", "^(new_enquiry|inbound_message|missed_call|reactivate)$"),
    cond("{{3.takeover}}", "boolean:notequal", "true"),
    cond("{{3.status}}", "text:notequal", "opted_out"),
    cond(USED, "number:less", str(AI_DAILY_CAP)),
]]}

# ---------------------------------------------------------------- human has the chat
human_log = update({
    "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] PATIENT (AI paused): {{2.message}}",
    "last_contact_at": "{{now}}",
    **EMAIL_FIELDS,
}, "Log message (AI paused)", flt={"name": "Taken over + patient wrote", "conditions": [[
    cond("{{2.event}}", "text:equal", "inbound_message"),
    cond("{{3.takeover}}", "boolean:equal", "true"),
]]})
human_ping = sms(STAFF, "💬 {{ifempty(3.name; \"Patient\")}} +{{2.phone}} replied (you have the chat):\n\"{{2.message}}\"\nHand back to AI: "
                 + HOOK_URL + "?event=takeover&takeover=false&phone={{2.phone}}" + SIG, label="Forward to staff")
route_human = {"flow": [human_log, fan(mirror(), human_ping)]}

# ---------------------------------------------------------------- one-tap takeover
route_takeover = {"flow": [update({
    "takeover": "{{if(1.takeover = \"false\"; false; true)}}",
    "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] SYSTEM: {{if(1.takeover = \"false\"; \"AI resumed\"; \"Staff took over - AI paused\")}}",
}, "Toggle takeover", flt={"name": "event = takeover", "conditions": [[cond("{{2.event}}", "text:equal", "takeover")]]}), mirror()]}

# ---------------------------------------------------------------- staff reply from the inbox
staff_log = update({
    "takeover": True,
    "last_contact_at": "{{now}}",
    "called_back_at": "{{ifempty(3.called_back_at; now)}}",
    "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] STAFF: {{2.message}}",
}, "Log staff reply (AI paused)", flt={"name": "event = staff_reply", "conditions": [[
    cond("{{2.event}}", "text:equal", "staff_reply"), cond("{{2.message}}", "exist")]]})
staff_sms, staff_email = to_patient(PATIENT_CH, "{{2.message}}", "Send staff reply", from_=FROM_CH)
route_staff = {"flow": [staff_log, fan(mirror(), staff_sms, staff_email)]}

# ---------------------------------------------------------------- status updates from clinic
S = "{{ifempty(1.status; 3.status)}}"
PATIENT_APP = "https://dental-hub-patient.lovable.app"
TOK_ID = nid()
booking_tok = {"id": TOK_ID, "module": "util:SetVariable2", "version": 1, "parameters": {},
               "mapper": {"name": "btoken", "scope": "roundtrip",
                          "value": "{{if(1.status = \"booked\"; ifempty(3.booking_token; uuid); 3.booking_token)}}"},
               "filter": {"name": "event = status_update", "conditions": [[cond("{{2.event}}", "text:equal", "status_update")]]},
               "metadata": {"designer": {"x": 0, "y": 0, "name": "Manage-booking code (new bookings)"}}}
TOK = "{{%d.btoken}}" % TOK_ID
MANAGE = PATIENT_APP + "/booking/" + TOK
WHEN_OLD = "{{formatDate(3.consult_at; \"ddd D MMM [at] HH:mm\"; \"Europe/London\")}}"
NEXT = ("{{switch(ifempty(1.status; 3.status); "
        "\"cancelled\"; if(1.wants_rebook = \"yes\"; addDays(now; 2); addDays(now; 3650)); "
        "\"booked\"; addHours(parseDate(ifempty(1.consult_at; 3.consult_at)); -24); "
        "\"attended\"; addDays(now; 2); "
        "\"plan_sent\"; addDays(now; 2); "
        "\"started\"; addDays(now; 14); "
        "3.next_action_at)}}")
status_update = update({
    "status": S,
    "name": keep("name"), "clinic_id": keep("clinic_id"), "clinic_name": keep("clinic_name"),
    "clinic_alert_phone": keep("clinic_alert_phone"), "booking_link": keep("booking_link"),
    "plan_link": keep("plan_link"), "phone": PHONE_FIELD, "takeover": "{{if(3.takeover; true; false)}}",
    "consult_at": keep("consult_at"),
    "plan_value": keep("plan_value"),
    "called_back_at": "{{if(1.called_back; ifempty(3.called_back_at; now); 3.called_back_at)}}",
    "plan_sent_at": "{{if(1.status = \"plan_sent\"; now; 3.plan_sent_at)}}",
    "started_at": "{{if(1.status = \"started\"; now; 3.started_at)}}",
    "chase_step": "{{if(1.status; 0; 3.chase_step)}}",
    "next_action_at": NEXT,
    "booking_token": TOK,
    "cancelled_at": "{{if(1.status = \"cancelled\"; now; 3.cancelled_at)}}",
    "cancel_reason": "{{if(1.status = \"cancelled\"; 1.cancel_reason; 3.cancel_reason)}}",
    "wants_rebook": "{{if(1.status = \"cancelled\"; 1.wants_rebook; 3.wants_rebook)}}",
    "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] SYSTEM: {{if(1.called_back; \"Called back. \"; emptystring)}}"
                    "{{if(1.change = \"rescheduled\"; \"Consultation moved to \"; if(1.status; \"Status -> \"; emptystring))}}"
                    "{{if(1.change = \"rescheduled\"; formatDate(1.consult_at; \"ddd D MMM HH:mm\"; \"Europe/London\"); 1.status)}}"
                    "{{if(1.changed_by; \" (by \"; emptystring)}}{{1.changed_by}}{{if(1.changed_by; \")\"; emptystring)}}"
                    "{{if(1.cancel_reason; \" - reason: \"; emptystring)}}{{1.cancel_reason}}",
}, "Apply clinic update")

booked_patient, booked_email = to_patient(PATIENT,
    "Hi " + NAME + ", {{if(1.change = \"rescheduled\"; \"your consultation at \"; \"you're booked in for your consultation at \")}}" + CLINIC +
    "{{if(1.change = \"rescheduled\"; \" has been moved to \"; \" on \")}}{{formatDate(1.consult_at; \"ddd D MMM [at] HH:mm\"; \"Europe/London\")}}. "
    "We'll send a reminder the day before. Need to change or cancel? " + MANAGE + " Reply here with any questions.",
    "Booking confirmation", flt={"name": "Just booked", "conditions": [[cond("{{1.status}}", "text:equal", "booked")]]})
booked_brief = sms(STAFF,
    "{{if(1.change = \"rescheduled\"; \"🔁 RESCHEDULED (was \"; emptystring)}}{{if(1.change = \"rescheduled\"; formatDate(3.consult_at; \"ddd D MMM HH:mm\"; \"Europe/London\"); emptystring)}}{{if(1.change = \"rescheduled\"; \")\"; emptystring)}}\n"
    "📋 Patient brief - {{ifempty(3.name; \"patient\")}} +{{2.phone}}\nConsult: {{formatDate(1.consult_at; \"ddd D MMM HH:mm\"; \"Europe/London\")}}\n"
    "Source: {{3.source}} | score {{3.score}} | finance: {{if(3.finance_interest; \"yes\"; \"no\")}}\n{{3.ai_summary}}",
    flt={"name": "Just booked", "conditions": [[cond("{{1.status}}", "text:equal", "booked")]]}, label="Patient brief to clinic")
plan_patient, plan_email = to_patient(PATIENT,
    "Hi " + NAME + ", here's your personalised treatment plan from " + CLINIC +
    ": {{1.plan_link}}\nYou can sign, pay your deposit or apply for monthly payments (subject to status) on that page. Any questions, just reply.",
    "Send treatment-plan page",
    flt={"name": "Plan sent", "conditions": [[cond("{{1.status}}", "text:equal", "plan_sent"), cond("{{1.plan_link}}", "exist")]]})
IS_CANCEL = cond("{{1.status}}", "text:equal", "cancelled")
cancel_patient, cancel_email = to_patient(PATIENT,
    "Hi " + NAME + ", your consultation at " + CLINIC + " on " + WHEN_OLD + " has been cancelled. "
    "{{if(1.wants_rebook = \"yes\"; \"We'll be in touch in a couple of days to find a new time.\"; \"If you'd like a new time, just reply or book here: \")}}"
    "{{if(1.wants_rebook = \"yes\"; emptystring; ifempty(3.booking_link; emptystring))}}",
    "Cancellation confirmed", flt={"name": "Just cancelled", "conditions": [[IS_CANCEL]]})
cancel_staff = sms(STAFF,
    "❌ Consultation cancelled{{if(1.changed_by = \"patient\"; \" by the patient\"; emptystring)}}: {{ifempty(3.name; \"patient\")}} +{{2.phone}}\n"
    "Was: " + WHEN_OLD + "{{if(1.late = \"yes\"; \" (LATE - inside the change cut-off)\"; emptystring)}}\n"
    "Reason: {{ifempty(1.cancel_reason; \"not given\")}}\nWants a new time: {{if(1.wants_rebook = \"yes\"; \"yes - we'll nudge in 2 days\"; \"no\")}}",
    flt={"name": "Just cancelled", "conditions": [[IS_CANCEL]]}, label="Tell clinic: cancelled")
route_status = {"flow": [booking_tok, status_update, fan(mirror(), booked_patient, booked_email, booked_brief, plan_patient, plan_email,
                                                       cancel_patient, cancel_email, cancel_staff)]}

# ---------------------------------------------------------------- daily AI cap reached -> hand to staff
cap_log = update({
    "takeover": True,
    "last_contact_at": "{{now}}",
    "conversation": "{{ifempty(3.conversation; emptystring)}}\n[" + STAMP + "] PATIENT ({{2.event}}): {{ifempty(2.message; \"-\")}}\n["
                    + STAMP + "] SYSTEM: Daily AI reply limit reached - chat handed to staff",
    **EMAIL_FIELDS,
}, "Log + hand to staff (AI daily limit)", flt={"name": "AI daily limit reached", "conditions": [[
    cond("{{2.event}}", "text:pattern", "^(new_enquiry|inbound_message|missed_call|reactivate)$"),
    cond("{{3.takeover}}", "boolean:notequal", "true"),
    cond("{{3.status}}", "text:notequal", "opted_out"),
    cond(USED, "number:greaterorequal", str(AI_DAILY_CAP)),
]]})
cap_ping = sms(STAFF, "⚠️ AI daily reply limit reached for {{ifempty(3.name; \"a patient\")}} +{{2.phone}} - the chat is now with you.\n"
               "Last message: \"{{2.message}}\"\nHand back to AI tomorrow: " + HOOK_URL
               + "?event=takeover&takeover=false&phone={{2.phone}}" + SIG, label="Tell staff (AI limit)")
route_cap = {"flow": [cap_log, fan(mirror(), cap_ping)]}

# ---------------------------------------------------------------- assemble
flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1,
     "parameters": {"hook": HOOK, "maxResults": 1}, "mapper": {},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Event bus (all channels)"}}},
    {"id": 2, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "phone", "value": "{{if(contains(ifempty(1.phone; emptystring); \"em-\"); 1.phone; replace(replace(ifempty(1.phone; 1.From); \"/[^0-9]/g\"; emptystring); \"/^0/\"; \"44\"))}}"},
         {"name": "event", "value": "{{ifempty(1.event; if(1.CallStatus; \"missed_call\"; \"inbound_message\"))}}"},
         {"name": "message", "value": "{{ifempty(1.message; 1.Body)}}"},
     ]},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Normalise phone / event / message"}}},
    {"id": 3, "module": "datastore:GetRecord", "version": 1,
     "parameters": {"datastore": DS}, "mapper": {"key": "{{2.phone}}", "returnWrapped": False},
     # Security gate: valid lead key AND (shared bus key from a Make scenario / Twilio URL, OR a valid per-lead
     # signature on a staff one-tap link, which may only toggle takeover or mark called back).
     "filter": {"name": "authorised + has a lead key", "conditions": [
         [{"a": "{{2.phone}}", "o": "text:pattern", "b": "^(em-[a-z0-9-]+|[0-9]{8,15})$"},
          {"a": "{{1.bus_key}}", "o": "text:equal", "b": BUS_KEY}],
         [{"a": "{{2.phone}}", "o": "text:pattern", "b": "^(em-[a-z0-9-]+|[0-9]{8,15})$"},
          {"a": "{{1.sig}}", "o": "exist"},
          {"a": "{{1.sig}}", "o": "text:equal", "b": "{{%s}}" % SIG_EXPR},
          {"a": "{{2.event}}", "o": "text:pattern", "b": "^(takeover|status_update)$"},
          {"a": "{{ifempty(1.status; emptystring)}}", "o": "text:equal", "b": ""}]]},
     "metadata": {"designer": {"x": 600, "y": 0, "name": "Find existing lead"}}},
    {"id": 5, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": CLINICS, "limit": 1, "continueWhenNoRes": True},
     "mapper": {"filter": [[{"a": "twilio_number", "o": "text:equal",
                             "b": "{{ifempty(replace(1.To; \"whatsapp:\"; emptystring); \"none\")}}"}]]},
     "metadata": {"designer": {"x": 900, "y": 0, "name": "Clinic by number dialled / messaged"}}},
    {"id": 6, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "clinic_id", "value": "{{ifempty(1~.clinic_id; ifempty(3~.clinic_id; 5.key))}}"},
         {"name": "clinic_name", "value": "{{ifempty(1~.clinic_name; ifempty(3~.clinic_name; 5.data.clinic_name))}}"},
         {"name": "clinic_alert_phone", "value": "{{ifempty(1~.clinic_alert_phone; ifempty(3~.clinic_alert_phone; 5.data.alert_phone))}}"},
         {"name": "booking_link", "value": "{{ifempty(1~.booking_link; ifempty(3~.booking_link; 5.data.booking_link))}}"},
         {"name": "price_from", "value": "{{ifempty(1~.price_from; ifempty(3~.price_from; 5.data.price_from))}}"},
         {"name": "channel", "value": "{{if(1.From; if(contains(1.From; \"whatsapp:\"); \"whatsapp\"; \"sms\"); ifempty(1.channel; ifempty(3.channel; \"sms\")))}}"},
     ]},
     "metadata": {"designer": {"x": 1200, "y": 0, "name": "Resolve clinic + channel"}}},
    {"id": 4, "module": "builtin:BasicRouter", "version": 1, "mapper": None,
     "metadata": {"designer": {"x": 1500, "y": 0}},
     "routes": [route_ai, route_cap, route_human, route_takeover, route_staff, route_status]},
]

# lay modules out left-to-right per route
for r_i, r in enumerate(flow[-1]["routes"]):
    for m_i, m in enumerate(r["flow"]):
        m["metadata"]["designer"].update({"x": 1800 + 300 * m_i, "y": -900 + 600 * r_i})
        for k, sub in enumerate(m.get("routes", [])):
            sub["flow"][0]["metadata"]["designer"].update({"x": 2100 + 300 * m_i, "y": -900 + 600 * r_i + 200 * k})

bp = {"name": "Dental Hub · 1 · Enquiry Desk (event bus)", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
import re
txt = json.dumps(bp, indent=1, ensure_ascii=False)
txt = re.sub(r'(?<![\w.])%d\.(?!jsonResponse\.)(%s)\b' % (AI_ID, "|".join(FIELDS)), r'%d.jsonResponse.\1' % AI_ID, txt)
CF = "clinic_id|clinic_name|clinic_alert_phone|booking_link|price_from"
def _clinic(v):
    v = re.sub(r'ifempty\(1\.(%s); 3\.\1\)' % CF, r'6.\1', v)
    v = re.sub(r'ifempty\(1\.(%s); ifempty\(3\.\1; ("[^"]*"|[\w.]+)\)\)' % CF, r'ifempty(6.\1; \2)', v)
    return v
def _walk(o):
    if isinstance(o, dict): return {k: _walk(v) for k, v in o.items()}
    if isinstance(o, list): return [_walk(v) for v in o]
    return _clinic(o) if isinstance(o, str) else o
txt = json.dumps(_walk(json.loads(txt)), indent=1, ensure_ascii=False)
txt = txt.replace("1~.", "1.").replace("3~.", "3.")   # restore shielded refs in module 6
if CLAUDE_CONN is None:
    txt = txt.replace('"__IMTCONN__": null', '"__IMTCONN__": 0')
open(sys.argv[1], "w").write(txt)
print("modules:", sum(1 + sum(len(r["flow"]) for r in m.get("routes", [])) for m in flow))
