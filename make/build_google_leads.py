"""Generates 'Dental Hub · 9 · Google Ads Lead Form Intake'.

Google Ads lead form asset -> Lead delivery -> Webhook integration:
  URL:  https://hook.eu2.make.com/3w9jq6pquwgsjswfimu6yyd8o8cqedui?clinic=<clinic_id>
  Key:  any secret the clinic/admin chooses; the same value is stored in the private Settings data store
        under  google_lead_key__<clinic_id>  (never in the public Clinics record, never in this blueprint).

Google POSTs JSON: {lead_id, user_column_data:[{column_id, column_name, string_value}], google_key, gcl_id,
campaign_id, adgroup_id, form_id, is_test, ...} and needs a 200 quickly.
Valid key -> 200, then the lead goes to the Enquiry Desk as new_enquiry (source google_lead_form, gclid kept for
offline conversion upload). Wrong key -> 401, nothing processed.
"""
import json, sys

HOOK = 4551291
CLINICS, SETTINGS = 215184, 215486
from secrets_local import EVENT_BUS  # includes ?bus_key=
COL = lambda cid: 'get(map(1.user_column_data; "string_value"; "column_id"; "%s"); 1)' % cid
JSONH = [{"key": "Content-Type", "value": "application/json"}]

def respond(i, status, body, name):
    return {"id": i, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
            "mapper": {"status": status, "body": body, "headers": JSONH},
            "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}

KEY_OK = [{"a": "{{3.value}}", "o": "exist"}, {"a": "{{1.google_key}}", "o": "text:equal", "b": "{{3.value}}"},
          {"a": "{{2.data.active}}", "o": "boolean:equal", "b": "true"}]

valid = [
    dict(respond(5, 200, "{}", "OK to Google"), filter={"name": "valid key + active clinic", "conditions": [KEY_OK]}),
    {"id": 6, "module": "builtin:BasicFeeder", "version": 1, "parameters": {},
     "mapper": {"array": "{{1.user_column_data}}"},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Each form answer"}}},
    {"id": 7, "module": "util:TextAggregator", "version": 1,
     "parameters": {"feeder": 6, "rowSeparator": "\n"},
     "mapper": {"value": "• {{replace(6.column_name; \"/([^?:])$/\"; \"$1:\")}} {{6.string_value}}"},
     "filter": {"name": "questions only", "conditions": [[
         {"a": "{{6.column_id}}", "o": "text:notpattern", "b": "^(FULL_NAME|FIRST_NAME|LAST_NAME|PHONE_NUMBER|EMAIL|WORK_EMAIL|WORK_PHONE)$"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Answers as text"}}},
    {"id": 8, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "full_name", "value": "{{trim(%s)}}" % COL("FULL_NAME")},
         {"name": "first_last", "value": "{{%s}} {{%s}}" % (COL("FIRST_NAME"), COL("LAST_NAME"))},
         {"name": "phone", "value": "{{replace(ifempty(%s; emptystring); \"/[^0-9+]/g\"; emptystring)}}" % COL("PHONE_NUMBER")},
         {"name": "email", "value": "{{lower(trim(ifempty(%s; emptystring)))}}" % COL("EMAIL")},
         {"name": "em_key", "value": "em-{{replace(lower(trim(ifempty(%s; emptystring))); \"/[^a-z0-9]/g\"; \"-\")}}" % COL("EMAIL")},
     ]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Name / phone / email"}}},
    {"id": 9, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": k, "value": v} for k, v in [
                    ("event", "new_enquiry"),
                    ("phone", "{{ifempty(8.phone; 8.em_key)}}"),
                    ("name", "{{ifempty(8.full_name; trim(8.first_last))}}"),
                    ("email", "{{8.email}}"),
                    ("message", "Lead form submitted via Google Ads{{if(1.is_test; \" (TEST LEAD)\"; emptystring)}} (no message written yet)\n{{ifempty(7.text; \"(no extra questions on the form)\")}}"),
                    ("source", "{{if(1.is_test; \"google_lead_form_test\"; \"google_lead_form\")}}"),
                    ("channel", "{{if(8.phone; \"sms\"; \"email\")}}"),
                    ("click_id", "{{1.gcl_id}}"),
                    ("consent_marketing", "false"),
                    ("clinic_id", "{{2.key}}"),
                    ("clinic_name", "{{2.data.clinic_name}}"),
                    ("clinic_alert_phone", "{{2.data.alert_phone}}"),
                    ("booking_link", "{{2.data.booking_link}}"),
                    ("email_subject", "Your enquiry with {{2.data.clinic_name}}"),
                    ("email_reply_to", "{{trim(first(split(ifempty(2.data.enquiry_email; emptystring); \",\")))}}"),
                ]],
                "parseResponse": False, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "filter": {"name": "has phone or email", "conditions": [
         [{"a": "{{8.phone}}", "o": "exist"}], [{"a": "{{8.email}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Enquiry Desk: new_enquiry"}}},
]
invalid = [dict(respond(10, 401, "{\"error\":\"invalid key\"}", "Wrong key / unknown clinic"),
                filter={"name": "bad key or inactive clinic", "conditions": [
                    [{"a": "{{3.value}}", "o": "notexist"}],
                    [{"a": "{{1.google_key}}", "o": "text:notequal", "b": "{{3.value}}"}],
                    [{"a": "{{2.data.active}}", "o": "boolean:notequal", "b": "true"}]]})]

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Google Ads lead"}}},
    {"id": 2, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(1.clinic; \"none\")}}", "returnWrapped": True},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Clinic (from ?clinic=)"}}},
    {"id": 3, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": SETTINGS},
     "mapper": {"key": "google_lead_key__{{ifempty(1.clinic; \"none\")}}", "returnWrapped": False},
     "metadata": {"designer": {"x": 600, "y": 0, "name": "Clinic's Google lead key (private)"}}},
    {"id": 4, "module": "builtin:BasicRouter", "version": 1, "mapper": None,
     "metadata": {"designer": {"x": 900, "y": 0}}, "routes": [{"flow": valid}, {"flow": invalid}]},
]
for r_i, r in enumerate(flow[3]["routes"]):
    for m_i, m in enumerate(r["flow"]):
        m["metadata"]["designer"].update({"x": 1200 + 300 * m_i, "y": -150 + 300 * r_i})
bp = {"name": "Dental Hub · 9 · Google Ads Lead Form Intake", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
