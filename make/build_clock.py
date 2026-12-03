"""Generates 'Dental Hub · 2 · Follow-up Clock'.

Runs on a schedule, finds every lead whose next_action_at has passed (and AI is not paused),
and does the next step for its stage:
  contacted  -> enquiry nudges at 24h, +2d, +4d; then monthly nurture (only with marketing consent) up to 12 months
  booked     -> consult reminder the day before; if consult passed and not marked attended -> no-show rebook
  attended   -> nudge clinic to send the treatment plan (x3)
  plan_sent  -> plan chasing day 2, 7, 14; then monthly nurture (consent) for 12 months
  started    -> review + referral request at day 14
"""
import json, sys

DS = 215105
TWILIO = 13527408
FROM = "+447588744649"
_id = [200]
def nid():
    _id[0] += 1
    return _id[0]

def cond(a, o, b=None):
    c = {"a": a, "o": o}
    if b is not None: c["b"] = b
    return c

def sms(to, body, label, flt=None):
    m = {"id": nid(), "module": "twilio:SendSMS", "version": 2, "parameters": {"__IMTCONN__": TWILIO},
         "mapper": {"fromType": "phone", "from": FROM, "to": to, "messageBody": "body", "body": body},
         "metadata": {"designer": {"x": 0, "y": 0, "name": label}},
         "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]}
    if flt: m["filter"] = flt
    return m

GMAIL = 12895544
def email(body, label, flt=None):
    conds = (flt or {}).get("conditions") or [[]]
    m = {"id": nid(), "module": "google-email:sendAnEmail", "version": 4, "parameters": {"__IMTCONN__": GMAIL},
         "mapper": {"to": ["{{1.email}}"],
                    "subject": "Re: {{replace(ifempty(1.email_subject; \"Your enquiry\"); \"/^(re:\\s*)+/i\"; emptystring)}}",
                    "bodyType": "rawHtml",
                    "content": "<div style=\"font-family:Arial,sans-serif;font-size:15px;line-height:1.5;white-space:pre-line\">" + body + "</div>",
                    "emailHeaders": [{"key": "Reply-To", "value": "{{1.email_reply_to}}"},
                                     {"key": "In-Reply-To", "value": "{{1.email_message_id}}"},
                                     {"key": "References", "value": "{{1.email_message_id}}"}]},
         "metadata": {"designer": {"x": 0, "y": 0, "name": label + " (email)"}},
         "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
         "filter": {"name": ((flt or {}).get("name", "") + " / channel = email").strip(" /"),
                    "conditions": [g + [cond("{{1.channel}}", "text:equal", "email")] for g in conds]}}
    return m

def patient(body, label, flt=None):
    """Patient message on their channel: email leads get email, everyone else SMS/WhatsApp."""
    conds = (flt or {}).get("conditions") or [[]]
    s_ = sms(PAT, body, label + " (SMS)")
    s_["filter"] = {"name": ((flt or {}).get("name", "") + " / channel not email").strip(" /"),
                    "conditions": [g + [cond("{{1.channel}}", "text:notequal", "email")] for g in conds]}
    return [s_, email(body, label, flt)]

STAMP = "{{formatDate(now; \"DD/MM HH:mm\"; \"Europe/London\")}}"
def update(data, label, log):
    data = dict(data)
    data["conversation"] = "{{ifempty(1.conversation; emptystring)}}\n[" + STAMP + "] AUTO: " + log
    data["last_contact_at"] = "{{now}}"
    return {"id": nid(), "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": DS},
            "mapper": {"key": "{{1.key}}", "upsert": False, "overwriteArrays": False, "data": data},
            "metadata": {"designer": {"x": 0, "y": 0, "name": label}}}

N = "{{ifempty(1.name; \"there\")}}"
C = "{{ifempty(1.clinic_name; \"the clinic\")}}"
T = "{{ifempty(1.treatment; \"treatment\")}}"
B = "{{ifempty(1.booking_link; \"just reply to this message\")}}"
PL = "{{ifempty(1.plan_link; \"(link in our last message)\")}}"
STEP = "ifempty(1.chase_step; 0)"
PAT = "{{1.phone}}"
STAFF = "{{1.clinic_alert_phone}}"
NURTURE = C + ": still thinking about " + T + "? We have consultation slots this month: " + B + " Reply STOP to opt out."
can_send = {"name": "Early steps, or has marketing consent", "conditions": [
    [cond("{{" + STEP + "}}", "number:less", "3")],
    [cond("{{1.consent_marketing}}", "boolean:equal", "true")]]}
# after this send: stop at step 14, or at step 2 without consent
LOST = "{{if(%s >= 14; \"lost\"; if(%s >= 2; if(1.consent_marketing; \"{S}\"; \"lost\"); \"{S}\"))}}" % (STEP, STEP)

def first(route_flow, name, conds):
    """route_flow is written as [sms..., update]; deploy as [update, router(sms each on own branch)]."""
    smss = [m for m in route_flow if m["module"] in ("twilio:SendSMS", "google-email:sendAnEmail")]
    upd = [m for m in route_flow if m["module"] == "datastore:UpdateRecord"][0]
    upd["filter"] = {"name": name + " (due, AI not paused)", "conditions": [conds + [cond("{{1.takeover}}", "boolean:notequal", "true"), cond("{{1.next_action_at}}", "date:lessorequal", "{{now}}")]]}
    flow = [upd, {"id": nid(), "module": "builtin:BasicRouter", "version": 1, "mapper": None,
                  "metadata": {"designer": {"x": 0, "y": 0}}, "routes": [{"flow": [m]} for m in [mirror()] + smss]}]
    return {"flow": flow}

MIRROR_HOOK = "https://hook.eu2.make.com/ugxthdanwudbb1228v8y3k457575w4dy"
def mirror():
    return {"id": nid(), "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
            "mapper": {"url": MIRROR_HOOK, "method": "post", "contentType": "urlEncoded",
                       "urlEncodedBodyContent": [{"name": "key", "value": "{{1.key}}"}],
                       "parseResponse": False, "stopOnHttpError": False,
                       "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
            "metadata": {"designer": {"x": 0, "y": 0, "name": "Mirror to Supabase"}},
            "onerror": [{"id": nid(), "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]}

# 1) enquiry nudges + nurture
contacted_body = ("Hi " + N + ", {{switch(" + STEP + "; "
    "0; \"it's us again - did you see my last message? Happy to answer any questions, or you can book a consultation here:\"; "
    "1; \"lots of patients feel a bit nervous at first. The consultation is a no-obligation chat with the dentist. Shall I find you a time? Or book here:\"; "
    "2; \"I'll stop messaging after this one! If you'd still like to explore treatment, reply YES and we'll call you, or book here:\"; "
    "\"still thinking about implants? We have consultation slots this month:\")}} " + B + " - " + C +
    "{{if(" + STEP + " >= 3; \" Reply STOP to opt out.\"; emptystring)}}")
r_contacted = first([
    *patient(contacted_body, "Enquiry nudge / nurture", can_send),
    update({"chase_step": "{{" + STEP + " + 1}}",
            "next_action_at": "{{switch(" + STEP + "; 0; addDays(now; 2); 1; addDays(now; 4); addDays(now; 30))}}",
            "status": LOST.replace("{S}", "contacted")}, "Advance nudge step", "enquiry nudge step {{" + STEP + "}}"),
], "status = contacted", [cond("{{1.status}}", "text:equal", "contacted")])

# 2) consult reminder (day before)
r_remind = first([
    *patient("Hi " + N + ", a reminder of your consultation at " + C + " tomorrow, {{formatDate(1.consult_at; \"ddd D MMM [at] HH:mm\"; \"Europe/London\")}}. "
        "Reply YES to confirm{{if(1.booking_token; \", or change or cancel here: https://dental-hub-patient.lovable.app/booking/\"; \" or let us know if you need to move it.\")}}{{1.booking_token}}", "Consult reminder"),
    update({"next_action_at": "{{addHours(parseDate(1.consult_at); 3)}}"}, "Schedule no-show check", "consult reminder sent"),
], "booked, consult still ahead", [cond("{{1.status}}", "text:equal", "booked"), cond("{{1.consult_at}}", "date:greater", "{{now}}")])

# 3) no-show -> rebook
r_noshow = first([
    *patient("Hi " + N + ", we missed you at your consultation today - hope everything's ok. Would you like to rebook? " + B, "No-show rebook"),
    sms(STAFF, "❗ No-show: {{1.name}} {{1.phone}} (consult {{formatDate(1.consult_at; \"ddd D MMM HH:mm\"; \"Europe/London\")}}). Rebook text sent. If they did attend, mark attended.", "Tell clinic"),
    update({"status": "contacted", "chase_step": 0, "next_action_at": "{{addDays(now; 2)}}"}, "Back into nudges", "no-show - rebook sent"),
], "booked, consult passed, not marked attended", [cond("{{1.status}}", "text:equal", "booked"), cond("{{1.consult_at}}", "date:lessorequal", "{{now}}")])

# 4) attended but no plan sent -> nudge clinic
r_attended = first([
    sms(STAFF, "📝 {{1.name}} attended their consult but no treatment plan has been sent yet. Send it so we can start chasing.", "Nudge clinic: send plan"),
    update({"chase_step": "{{" + STEP + " + 1}}", "next_action_at": "{{if(" + STEP + " >= 2; addDays(now; 365); addDays(now; 2))}}"},
           "Next clinic nudge", "clinic nudged to send plan"),
], "status = attended", [cond("{{1.status}}", "text:equal", "attended")])

# 5) treatment-plan chase day 2 / 7 / 14 then 12 months nurture
plan_body = ("Hi " + N + ", {{switch(" + STEP + "; "
    "0; \"just checking you've had a chance to look through your treatment plan. Any questions at all, just reply. Your plan:\"; "
    "1; \"your plan is ready whenever you are - you can sign and pay your deposit online. Would a quick call with the team help? Plan:\"; "
    "2; \"if cost is the main thing holding you back, monthly payments may be available, subject to status, through our FCA-authorised broker partner. Reply FINANCE or apply here:\"; "
    "\"still thinking about your treatment? Your plan is here when you're ready:\")}} " + PL + " - " + C +
    "{{if(" + STEP + " >= 3; \" Reply STOP to opt out.\"; emptystring)}}")
r_plan = first([
    *patient(plan_body, "Plan chase / nurture", can_send),
    update({"chase_step": "{{" + STEP + " + 1}}",
            "next_action_at": "{{switch(" + STEP + "; 0; addDays(now; 5); 1; addDays(now; 7); addDays(now; 30))}}",
            "status": LOST.replace("{S}", "plan_sent")}, "Advance plan chase", "plan chase step {{" + STEP + "}}"),
], "status = plan_sent", [cond("{{1.status}}", "text:equal", "plan_sent")])

# 6) started -> review (all patients - no review gating, per Google policy) + personal referral link
REF_SALT = open(__import__("os").path.join(__import__("os").path.dirname(__file__), ".secrets", "ref_salt")).read().strip()
REF_CODE = "ifempty(1.referral_code; substring(sha256(1.key; \"hex\"; \"%s\"); 0; 8))" % REF_SALT
REVIEW_CLINIC = 260
REF_LINK = "https://dental-hub-patient.lovable.app/r/{{1.clinic_id}}/{{" + REF_CODE + "}}"
RV = "{{%d.data.reviews_url}}" % REVIEW_CLINIC
r_started = first([
    *patient("Hi " + N + ", it's " + C + ". We hope you're getting on well! If you have a minute, a Google review would really help "
        "other people find us{{if(%d.data.reviews_url; \": \"; \".\")}}" % REVIEW_CLINIC + RV + " "
        "And if a friend or family member is thinking about treatment, here's your personal link to share with them: " + REF_LINK +
        " - we'd love to look after them too.", "Review + referral ask"),
    update({"chase_step": 1, "next_action_at": "{{addDays(now; 3650)}}", "referral_code": "{{" + REF_CODE + "}}",
            "review_requested_at": "{{now}}"}, "Done", "review + referral link sent"),
], "status = started", [cond("{{1.status}}", "text:equal", "started")])
r_started["flow"].insert(1, {"id": REVIEW_CLINIC, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": 215184},
    "mapper": {"key": "{{ifempty(1.clinic_id; \"none\")}}", "returnWrapped": True},
    "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic (Google reviews link)"}}})

# 7) cancelled but asked us to help find a new time -> one rebook nudge after 2 days
r_cancelled = first([
    *patient("Hi " + N + ", it's " + C + ". You asked us to help find a new time for your consultation - here are our latest slots: " + B +
        " Or just reply with a day that suits and we'll sort it.", "Rebook after cancellation"),
    update({"chase_step": 1, "next_action_at": "{{addDays(now; 3650)}}"}, "Done", "rebook nudge after cancellation"),
], "cancelled, wants a new time", [cond("{{1.status}}", "text:equal", "cancelled"), cond("{{1.wants_rebook}}", "text:equal", "yes"),
                                    cond("{{" + STEP + "}}", "number:equal", "0")])

due = lambda st: [cond("status", "text:equal", st)]
flow = [
    {"id": 1, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": DS, "limit": 50},
     "mapper": {"filter": [due(s) for s in ["contacted", "booked", "attended", "plan_sent", "started", "cancelled"]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Leads due an action"}}},
    {"id": 2, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 300, "y": 0}},
     "routes": [r_contacted, r_remind, r_noshow, r_attended, r_plan, r_started, r_cancelled]},
]
for r_i, r in enumerate(flow[1]["routes"]):
    for m_i, m in enumerate(r["flow"]):
        m["metadata"]["designer"].update({"x": 600 + 300 * m_i, "y": -900 + 350 * r_i})
        for k, sub in enumerate(m.get("routes", [])):
            sub["flow"][0]["metadata"]["designer"].update({"x": 900 + 300 * m_i, "y": -900 + 350 * r_i + 175 * k})

bp = {"name": "Dental Hub · 2 · Follow-up Clock", "flow": flow,
      "metadata": {"version": 1, "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                   "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
# Search records outputs {key, data:{...}} -> map 1.<field> to 1.data.<field> (except 1.key)
import re
txt = json.dumps(bp, ensure_ascii=False)
txt = re.sub(r'(?<![\w.])1\.(?!key\b|data\.)([a-z_]+)', r'1.data.\1', txt)
open(sys.argv[1], "w").write(txt)
