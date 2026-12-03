"""Generates 'Dental Hub · 4 · Website Form Intake'.

Public endpoint the clinic's website form posts to (application/x-www-form-urlencoded, no custom headers
-> no CORS preflight). It validates the submission, looks up the clinic's private settings, and forwards a
`new_enquiry` to the Event Bus. Clinic alert numbers / prices never appear in the public web page.

Form fields: clinic_id, name, phone, email, treatment, message, consent_contact=yes, consent_marketing=true|"",
company_website (honeypot - must be empty), elapsed_ms (time on form), utm_source, utm_medium, utm_campaign,
gclid, fbclid, page_url, ref (referral code), referrer (first-touch referrer host or URL),
heard_from (optional self-report: google | ai_assistant | social | friend | other).
"""
import json, sys

HOOK = 4546565
CLINICS = 215184
from secrets_local import EVENT_BUS  # includes ?bus_key=
CORS = [{"key": "Access-Control-Allow-Origin", "value": "*"},
        {"key": "Content-Type", "value": "application/json"}]
DIGITS = '{{replace(1.phone; "/[^0-9]/g"; emptystring)}}'
UK_PHONE = r"^(0|44)[1-9][0-9]{8,9}$"

def c(a, o, b=None):
    d = {"a": a, "o": o}
    if b is not None: d["b"] = b
    return d

VALID = [
    c("{{1.company_website}}", "notexist"),                     # honeypot empty
    c(DIGITS, "text:pattern", UK_PHONE),                         # plausible UK number
    c("{{1.consent_contact}}", "text:equal:ci", "yes"),          # consent to be contacted
    c("{{ifempty(1.elapsed_ms; 0)}}", "number:greater", "2500"), # bots submit instantly
    c("{{2.active}}", "boolean:equal", "true"),                  # known, active clinic
]
INVALID_GROUPS = [[c("{{1.company_website}}", "exist")],
                  [c(DIGITS, "text:notpattern", UK_PHONE)],
                  [c("{{1.consent_contact}}", "text:notequal:ci", "yes")],
                  [c("{{ifempty(1.elapsed_ms; 0)}}", "number:lessorequal", "2500")],
                  [c("{{2.active}}", "boolean:notequal", "true")]]

# Referral code from a patient's personal share link (/r/<clinic>/<code> -> landing page ?ref=<code>): 8 hex chars
REF = 'replace(lower(ifempty(1.ref; emptystring)); "/[^a-f0-9]/g"; emptystring)'
# ---- Where the visitor came from (AI assistants and organic search) -------------------------------------------
# ONE list to maintain. To add the next big LLM: add a line (key, label, [domains]). The inbox shows unknown keys
# as-is, so nothing else needs changing. Detection uses the first-touch referrer host and utm_source (ChatGPT adds
# utm_source=chatgpt.com to links it cites). AI assistants are checked before search engines (gemini.google.com).
AI_ASSISTANTS = [
    ("chatgpt",    "ChatGPT",           ["chatgpt.com", "chat.openai.com"]),
    ("gemini",     "Google Gemini",     ["gemini.google.com", "bard.google.com"]),
    ("claude",     "Claude",            ["claude.ai"]),
    ("grok",       "Grok",              ["grok.com"]),
    ("perplexity", "Perplexity",        ["perplexity.ai"]),
    ("copilot",    "Microsoft Copilot", ["copilot.microsoft.com", "copilot.cloud.microsoft"]),
    ("meta_ai",    "Meta AI",           ["meta.ai"]),
    ("deepseek",   "DeepSeek",          ["deepseek.com"]),
    ("mistral",    "Mistral Le Chat",   ["chat.mistral.ai"]),
    ("you",        "You.com",           ["you.com"]),
    ("phind",      "Phind",             ["phind.com"]),
]
SEARCH_ENGINES = [
    ("google",     "Google",     ["google."]),
    ("bing",       "Bing",       ["bing.com"]),
    ("duckduckgo", "DuckDuckGo", ["duckduckgo.com"]),
    ("yahoo",      "Yahoo",      ["yahoo."]),
    ("ecosia",     "Ecosia",     ["ecosia.org"]),
    ("brave",      "Brave Search", ["search.brave.com"]),
]
# Flat checks (one shallow if() per domain, written side by side, stored in module 4's variables). Make rejected
# deeply nested if() chains (~30 levels), so keep this flat. Overlapping domains of the SAME key would repeat the
# key ("chatgptchatgpt"), so list only domains that can't contain each other.
R = 'lower(ifempty(1.referrer; emptystring))'
U = 'lower(ifempty(1.utm_source; emptystring))'
def _flat(table):
    return "".join('{{if(contains(%s; "%s"); "%s"; if(contains(%s; "%s"); "%s"; emptystring))}}' % (R, d, key, U, d, key)
                   for key, _label, domains in table for d in domains)
HOST = ('replace(first(split(replace(replace(lower(ifempty(1.referrer; emptystring)); "https://"; emptystring); '
        '"http://"; emptystring); "/")); "www."; emptystring)')
# (no if() inside an if() condition: Make rejects that)
# Make rejects if() nested more than ~3 deep, so: module 4 works out "paid" (referral / Google Ads / Meta ad),
# "ai" and "search"; the fields below only combine them with shallow ifempty()/if().
PAID = '{{if(' + REF + '; "referral"; if(1.gclid; "google_ads"; if(1.fbclid; "meta_ad"; emptystring)))}}'
SOURCE = ('{{ifempty(4.paid; ifempty(if(4.ai; "ai_assistant"; emptystring); ifempty(if(4.search; "organic_search"; '
          'emptystring); ifempty(1.utm_source; "website_form"))))}}')
SOURCE_DETAIL = '{{if(4.paid; emptystring; ifempty(4.ai; 4.search))}}'
HEARD_FROM = '{{substring(replace(lower(ifempty(1.heard_from; emptystring)); "/[^a-z_]/g"; emptystring); 0; 30)}}'
MESSAGE = '{{ifempty(1.message; "(Website form, no message - see treatment selected)")}}'
FWD = {
    "event": "new_enquiry",
    "clinic_id": "{{1.clinic_id}}",
    "clinic_name": "{{2.clinic_name}}",
    "clinic_alert_phone": "{{2.alert_phone}}",
    "booking_link": "{{2.booking_link}}",
    "price_from": "{{2.price_from}}",
    "name": "{{trim(1.name)}}",
    "phone": "{{1.phone}}",
    "email": "{{trim(1.email)}}",
    "treatment": "{{1.treatment}}",
    "message": MESSAGE,
    "source": SOURCE,
    "click_id": "{{ifempty(1.gclid; 1.fbclid)}}",
    "consent_marketing": '{{if(1.consent_marketing = "true"; "true"; "false")}}',
    "referred_by": '{{substring(' + REF + '; 0; 8)}}',
    "source_detail": SOURCE_DETAIL,
    "referrer_host": '{{substring(4.host; 0; 100)}}',
    "heard_from": HEARD_FROM,
}

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Website form"}}},
    {"id": 2, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(1.clinic_id; \"unknown\")}}", "returnWrapped": False},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Clinic settings"}}},
    {"id": 4, "module": "util:SetVariables", "version": 1, "parameters": {},
     "mapper": {"scope": "roundtrip", "variables": [
         {"name": "paid", "value": PAID},
         {"name": "host", "value": "{{" + HOST + "}}"},
         {"name": "ai", "value": _flat(AI_ASSISTANTS)},
         {"name": "search", "value": _flat(SEARCH_ENGINES)}]},
     "metadata": {"designer": {"x": 450, "y": 0, "name": "Referrer: AI assistant / search engine"}}},
    {"id": 3, "module": "builtin:BasicRouter", "version": 1, "mapper": None,
     "metadata": {"designer": {"x": 600, "y": 0}}, "routes": [
        {"flow": [
            {"id": 10, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
             "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                        "urlEncodedBodyContent": [{"name": k, "value": v} for k, v in FWD.items()],
                        "parseResponse": False, "stopOnHttpError": True,
                        "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
             "filter": {"name": "Valid submission", "conditions": [VALID]},
             "metadata": {"designer": {"x": 900, "y": -150, "name": "Send to Enquiry Desk"}}},
            {"id": 11, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
             "mapper": {"status": 200, "body": "{\"ok\":true}", "headers": CORS},
             "metadata": {"designer": {"x": 1200, "y": -150, "name": "Thank you"}}},
        ]},
        {"flow": [
            {"id": 20, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
             "mapper": {"status": 400, "body": "{\"ok\":false,\"error\":\"Please check your details and try again.\"}", "headers": CORS},
             "filter": {"name": "Invalid / spam / unknown clinic", "conditions": INVALID_GROUPS},
             "metadata": {"designer": {"x": 900, "y": 150, "name": "Reject"}}},
        ]},
    ]},
]
if len(sys.argv) > 2:   # test copy: same logic, but echo the computed fields instead of creating a lead
    flow = [dict(flow[0], parameters={"hook": int(sys.argv[2]), "maxResults": 1}), flow[2],
            {"id": 11, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
             "mapper": {"status": 200, "headers": CORS, "body": "{" + ",".join(
                 '\"%s\":\"%s\"' % (k, FWD[k]) for k in ("source", "source_detail", "referrer_host", "heard_from", "referred_by")) + "}"},
             "metadata": {"designer": {"x": 300, "y": 0, "name": "Echo"}}}]
bp = {"name": "Dental Hub · 4 · Website Form Intake" + (" (TEST COPY - delete)" if len(sys.argv) > 2 else ""), "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
