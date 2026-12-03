"""Generates 'Dental Hub · 8 · Email Intake'.

Patients email the clinic -> the clinic's enquiry inbox forwards to the Make mailhook (instant, no polling ops).
For the demo, the mailhook address itself is the clinic's enquiry address (Clinics.enquiry_email).

  1  mailhook (from, to, cc, subject, text, html, headers)
  2  tidy: sender, first recipients, body without quoted history/signature noise, UK mobile found in the body
  3  clinic = Clinics record whose enquiry_email contains one of the recipients
  4  existing lead with this email (so a form/SMS lead who later emails stays one record)
  5  lead key: phone found in email > existing lead > em-<email>
  6  -> Enquiry Desk as inbound_message / new_enquiry with channel=email and the thread details

Ignored: auto-replies, bulk/list mail, no-reply senders, mail from a Make mailhook (loop guard), unknown clinic, empty body.
"""
import json, sys

HOOK = 4551203
CLINICS = 215184
LEADS = 215105
from secrets_local import EVENT_BUS  # includes ?bus_key=

H = "1.headers"
TO1 = "lower(get(map(1.to; \"address\"); 1))"
TO2 = "lower(get(map(1.to; \"address\"); 2))"
CC1 = "lower(get(map(1.cc; \"address\"); 1))"
# drop quoted history ("On ... wrote:", Outlook headers, "-----Original Message-----", lines starting with >)
BODY = ("trim(substring(replace(replace(ifempty(1.text; stripHTML(1.html)); "
        "\"/\\n(On .{0,200}wrote:|-{2,} ?Original Message ?-{2,}|From: .{0,200}\\nSent: |_{5,})[\\s\\S]*$/i\"; emptystring); "
        "\"/^>.*$/gm\"; emptystring); 0; 4000))")
PHONE_RAW = ("replace(replace(ifempty(1.text; stripHTML(1.html)); \"/[\\s().-]/g\"; emptystring); "
             "\"/^[\\s\\S]*?((?:\\+44|0044|0)7\\d{9})[\\s\\S]*$/\"; \"$1\")")

flow = [
    {"id": 1, "module": "gateway:CustomMailHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Email to clinic enquiry address"}}},
    {"id": 2, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "from_email", "value": "{{lower(trim(1.from.address))}}"},
         {"name": "from_name", "value": "{{trim(replace(ifempty(1.from.name; emptystring); \"/[\\x22<>]/g\"; emptystring))}}"},
         {"name": "to1", "value": "{{ifempty(%s; \"none\")}}" % TO1},
         {"name": "to2", "value": "{{ifempty(%s; \"none\")}}" % TO2},
         {"name": "cc1", "value": "{{ifempty(%s; \"none\")}}" % CC1},
         {"name": "body", "value": "{{%s}}" % BODY},
         {"name": "phone_raw", "value": "{{%s}}" % PHONE_RAW},
         {"name": "message_id", "value": "{{ifempty(get(%s; \"message-id\"); get(%s; \"Message-ID\"))}}" % (H, H)},
         {"name": "auto", "value": "{{if(contains(lower(ifempty(get(%s; \"auto-submitted\"); \"no\")); \"auto\"); \"yes\"; "
                                    "if(contains(\"bulk,list,junk,auto_reply\"; lower(ifempty(get(%s; \"precedence\"); \"x\"))); \"yes\"; "
                                    "if(get(%s; \"list-unsubscribe\"); \"yes\"; \"no\")))}}" % (H, H, H)},
         {"name": "em_key", "value": "em-{{replace(lower(trim(1.from.address)); \"/[^a-z0-9]/g\"; \"-\")}}"},
     ]},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Tidy email"}}},
    {"id": 3, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": CLINICS, "limit": 1, "continueWhenNoRes": True},
     "mapper": {"filter": [
         [{"a": "enquiry_email", "o": "text:contain:ci", "b": "{{2.to1}}"}],
         [{"a": "enquiry_email", "o": "text:contain:ci", "b": "{{2.to2}}"}],
         [{"a": "enquiry_email", "o": "text:contain:ci", "b": "{{2.cc1}}"}]]},
     "filter": {"name": "real enquiry (not auto/bulk/no-reply/own)", "conditions": [[
         {"a": "{{2.auto}}", "o": "text:equal", "b": "no"},
         {"a": "{{2.from_email}}", "o": "text:notpattern", "b": "(no-?reply|mailer-daemon|postmaster|bounce|notifications?@)"},
         {"a": "{{2.from_email}}", "o": "text:notpattern", "b": "@hook\\.[a-z0-9]+\\.make\\.com$"},
         {"a": "{{2.body}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 600, "y": 0, "name": "Which clinic?"}}},
    {"id": 4, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": LEADS, "limit": 1, "continueWhenNoRes": True},
     "mapper": {"filter": [[{"a": "email", "o": "text:equal:ci", "b": "{{2.from_email}}"}]]},
     "filter": {"name": "active clinic found", "conditions": [[
         {"a": "{{3.key}}", "o": "exist"}, {"a": "{{3.data.active}}", "o": "boolean:equal", "b": "true"}]]},
     "metadata": {"designer": {"x": 900, "y": 0, "name": "Existing lead with this email?"}}},
    {"id": 5, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "phone", "value": "{{replace(replace(replace(2.phone_raw; \"/^(?!(?:\\+44|0044|0)7\\d{9}$)[\\s\\S]*$/\"; emptystring); \"/^(\\+44|0044)/\"; \"0\"); \"/^0/\"; \"44\")}}"},
     ]},
     "metadata": {"designer": {"x": 1200, "y": 0, "name": "Mobile number in the email?"}}},
    {"id": 6, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [
                    {"name": "event", "value": "{{if(4.key; \"inbound_message\"; \"new_enquiry\")}}"},
                    {"name": "phone", "value": "{{ifempty(4.key; ifempty(5.phone; 2.em_key))}}"},
                    {"name": "message", "value": "{{if(1.subject; \"Subject: \"; emptystring)}}{{1.subject}}{{if(1.subject; newline; emptystring)}}{{2.body}}"},
                    {"name": "name", "value": "{{2.from_name}}"},
                    {"name": "email", "value": "{{2.from_email}}"},
                    {"name": "source", "value": "email"},
                    {"name": "channel", "value": "email"},
                    {"name": "clinic_id", "value": "{{3.key}}"},
                    {"name": "clinic_name", "value": "{{3.data.clinic_name}}"},
                    {"name": "clinic_alert_phone", "value": "{{3.data.alert_phone}}"},
                    {"name": "booking_link", "value": "{{3.data.booking_link}}"},
                    {"name": "email_subject", "value": "{{ifempty(1.subject; \"Your enquiry\")}}"},
                    {"name": "email_message_id", "value": "{{2.message_id}}"},
                    {"name": "email_reply_to", "value": "{{trim(first(split(3.data.enquiry_email; \",\")))}}"},
                ],
                "parseResponse": False, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "metadata": {"designer": {"x": 1500, "y": 0, "name": "Enquiry Desk (channel = email)"}}},
]
bp = {"name": "Dental Hub · 8 · Email Intake", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
