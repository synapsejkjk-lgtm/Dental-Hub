"""Generates 'Dental Hub · 10 · Win-back Sender'.

Hourly, Mon-Sat 09:00-19:00: ask the inbox app for queued win-back contacts (respecting each campaign's daily
limit), hand each to the Enquiry Desk as a `reactivate` event (the AI writes a personal check-in that references the
earlier enquiry, on SMS/WhatsApp or email), then mark it sent. If the hand-off fails the contact stays queued and
is retried next hour.

Usage: python3 build_reactivation.py <items_path> out.json   (items_path: how the due-list response exposes the
array, e.g. "data" for a top-level array or "data.items" for {"items": [...]})
"""
import json, sys

ITEMS = sys.argv[1]
INBOX = "https://dental-hub-inbox.lovable.app"
SYNC_CONN = 14764631
CLINICS = 215184
from secrets_local import EVENT_BUS  # includes ?bus_key=

def http(i, url, method, name, body=None, conn=True, parse=True):
    m = {"id": i, "module": "http:MakeRequest", "version": 4,
         "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN} if conn else {"authenticationType": "noAuth"},
         "mapper": {"url": url, "method": method, "parseResponse": parse, "stopOnHttpError": True,
                    "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
         "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
    if body is not None:
        m["mapper"].update(body)
    return m

MSG = ("[Imported record - this is NOT a message from the patient] Win-back campaign. "
       "Type: {{3.kind}}. Earlier interest: {{ifempty(3.treatment; \"not recorded\")}}. "
       "Last contact: {{ifempty(3.last_contact_date; \"unknown\")}}."
       "{{if(3.plan_value; \" Unsigned plan value: £\"; emptystring)}}{{3.plan_value}}"
       "{{if(3.notes; \" Clinic notes: \"; emptystring)}}{{3.notes}} "
       "Write a short, friendly, no-pressure check-in that references their earlier enquiry, offers a consultation "
       "and includes 'Reply STOP to opt out'.")

flow = [
    http(1, INBOX + "/api/public/reactivation-due?limit=20", "get", "Queued win-back contacts"),
    {"id": 2, "module": "builtin:BasicFeeder", "version": 1, "parameters": {},
     "mapper": {"array": "{{1.%s}}" % ITEMS}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Each contact"}}},
    {"id": 3, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [{"name": k, "value": "{{2.%s}}" % k} for k in
                ["id", "clinic_id", "name", "phone_e164", "email", "lead_key", "kind", "treatment", "last_contact_date",
                 "plan_value", "notes", "consent_marketing"]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Contact fields"}}},
    {"id": 4, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(3.clinic_id; \"none\")}}", "returnWrapped": True},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic"}}},
    dict(http(5, EVENT_BUS, "post", "Enquiry Desk: reactivate", conn=False, parse=False, body={
        "contentType": "urlEncoded",
        "urlEncodedBodyContent": [{"name": k, "value": v} for k, v in [
            ("event", "reactivate"), ("phone", "{{3.lead_key}}"), ("name", "{{3.name}}"), ("email", "{{3.email}}"),
            ("message", MSG), ("source", "reactivation"), ("treatment", "{{3.treatment}}"),
            ("channel", "{{if(3.phone_e164; \"sms\"; \"email\")}}"),
            ("consent_marketing", "{{if(3.consent_marketing; \"true\"; \"false\")}}"),
            ("clinic_id", "{{4.key}}"), ("clinic_name", "{{4.data.clinic_name}}"),
            ("clinic_alert_phone", "{{4.data.alert_phone}}"), ("booking_link", "{{4.data.booking_link}}"),
            ("email_subject", "Your enquiry with {{4.data.clinic_name}}"),
            ("email_reply_to", "{{trim(first(split(ifempty(4.data.enquiry_email; emptystring); \",\")))}}"),
        ]]}),
        filter={"name": "active clinic + key", "conditions": [[
            {"a": "{{4.data.active}}", "o": "boolean:equal", "b": "true"},
            {"a": "{{3.lead_key}}", "o": "text:pattern", "b": "^(em-[a-z0-9-]+|[0-9]{8,15})$"}]]},
        onerror=[{"id": 105, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]),
    http(6, INBOX + "/api/public/reactivation-mark", "post", "Mark sent", parse=False, body={
        "contentType": "json", "inputMethod": "jsonString",
        "jsonStringBodyContent": "{\"id\":{{3.id}},\"status\":\"sent\"}"}),
]
for i, m in enumerate(flow):
    m["metadata"]["designer"].update({"x": 300 * i, "y": 0})
bp = {"name": "Dental Hub · 10 · Win-back Sender", "flow": flow,
      "metadata": {"version": 1, "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                   "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[2], "w").write(json.dumps(bp, ensure_ascii=False))
