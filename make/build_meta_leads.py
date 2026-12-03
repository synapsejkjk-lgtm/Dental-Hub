"""Generates 'Dental Hub · 5 · Meta Lead Ads Intake'.

Accepts a Meta lead in Graph API shape (exactly what Make's Facebook Lead Ads 'New Lead' trigger outputs):
  { id, created_time, page_id, form_id, ad_id, ad_name, adset_name, campaign_name, platform ("fb"|"ig"),
    is_organic, field_data: [{name, values:[...]}], custom_disclaimer_responses: [{checkbox_key, is_checked}] }

TEST MODE: module 1 is a custom webhook so sample leads can be posted.
GO LIVE:   swap module 1 for `facebook-lead-ads:NewLeadMultiple` (same field names) once the Facebook
           Page is connected - no other module changes needed.
"""
import json, sys

HOOK = 4546610
CLINICS = 215184
from secrets_local import EVENT_BUS  # includes ?bus_key=

def fd(name):  # value of a standard Meta form field
    return 'first(first(map(1.field_data; "values"; "name"; "%s")))' % name

NAME = '{{ifempty(%s; %s)}}' % (fd("full_name"), fd("first_name"))   # no string concat in Make expressions
PHONE = '{{%s}}' % fd("phone_number")
EMAIL = '{{%s}}' % fd("email")
CONSENT = '{{if(contains(join(map(ifempty(1.custom_disclaimer_responses; emptyarray); "is_checked"); ","); "1"); "true"; if(contains(join(map(ifempty(1.custom_disclaimer_responses; emptyarray); "is_checked"); ","); "true"); "true"; "false"))}}'

STD = "^(full_name|first_name|last_name|phone_number|email|phone|e-mail)$"
Q = 'replace(capitalize(replace(5.name; "_"; " ")); "/([^?:])$/"; "$1:")'
A = 'capitalize(trim(replace(join(5.values; ", "); "_"; " ")))'
MESSAGE = ("Lead form submitted via {{if(1.platform = \"ig\"; \"Instagram\"; \"Facebook\")}} (no message written yet)\n"
           "Ad: {{ifempty(1.ad_name; \"unknown\")}}{{if(1.campaign_name; \" · Campaign: \"; emptystring)}}{{1.campaign_name}}\n"
           "{{6.text}}")

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Meta lead (test webhook - swap for Facebook Lead Ads trigger)"}}},
    {"id": 3, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": CLINICS, "limit": 1, "continueWhenNoRes": True},
     "mapper": {"filter": [[{"a": "meta_page_id", "o": "text:equal", "b": "{{ifempty(1.page_id; \"none\")}}"}]]},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Clinic by Facebook Page"}}},
    {"id": 5, "module": "builtin:BasicFeeder", "version": 1, "parameters": {},
     "mapper": {"array": "{{1.field_data}}"}, "metadata": {"designer": {"x": 600, "y": 0, "name": "Each form answer"}}},
    {"id": 6, "module": "util:TextAggregator", "version": 1, "parameters": {"feeder": 5, "rowSeparator": "\n"},
     "mapper": {"value": "• {{%s}} {{%s}}" % (Q, A)},
     "filter": {"name": "questions only (name/phone/email have their own fields)", "conditions": [[
         {"a": "{{lower(5.name)}}", "o": "text:notpattern", "b": STD}]]},
     "metadata": {"designer": {"x": 900, "y": 0, "name": "Readable answers"}}},
    {"id": 4, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": k, "value": v} for k, v in {
                    "event": "new_enquiry",
                    "clinic_id": "{{3.key}}",
                    "clinic_name": "{{3.data.clinic_name}}",
                    "clinic_alert_phone": "{{3.data.alert_phone}}",
                    "booking_link": "{{3.data.booking_link}}",
                    "price_from": "{{3.data.price_from}}",
                    "name": NAME,
                    "phone": PHONE,
                    "email": EMAIL,
                    "source": '{{if(1.platform = "ig"; "instagram_lead_ad"; "meta_lead_ad")}}',
                    "click_id": "{{1.id}}",
                    "consent_marketing": CONSENT,
                    "message": MESSAGE,
                }.items()],
                "parseResponse": False, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "filter": {"name": "Has phone + known active clinic", "conditions": [[
         {"a": PHONE, "o": "exist"},
         {"a": "{{3.data.active}}", "o": "boolean:equal", "b": "true"}]]},
     "metadata": {"designer": {"x": 1200, "y": 0, "name": "Send to Enquiry Desk"}}},
]
bp = {"name": "Dental Hub · 5 · Meta Lead Ads Intake", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
