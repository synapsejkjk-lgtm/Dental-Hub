"""Generates 'Dental Hub · 3 · Inbox API' - the backend for the staff inbox app.

  GET  ?action=list&token=...                 -> JSON array of leads [{key, data:{...}}]
  POST action=<event>&token=...&phone=...     -> forwarded to the Event Bus, returns {"ok":true}
       events: staff_reply (message), takeover (takeover=true|false),
  POST action=privacy_erase&token=...&phone=<lead key>  -> deletes the lead (+ diary entry) from Make, {"ok":true}
  POST action=aeo_run&token=...&clinic_id=<id>    -> starts the AI visibility check (Scenario 11), {"ok":true}
  POST action=draft_page&token=...&clinic_id&content_id&page_type&topic&target_query&town&website&existing_paths&notes&revision_notes
               -> {"ok":true}; Claude drafts, result POSTed to /api/public/seo-content-ingest
  POST action=ad_check&token=...&ad_id&check_id&content_json=<Claude user content array>
               -> {"ok":true}; Claude compliance-checks the ad, result POSTed to /api/public/ad-check-ingest
  POST action=clinic_upsert&token=...&clinic_id&<every Clinics data store field>  -> saves the clinic record, {"ok":true}
  POST action=clinic_google_key&token=...&clinic_id&key  -> saves google_lead_key__<clinic_id> (Settings store), {"ok":true}
               status_update (status, consult_at, plan_value, plan_link, called_back)
Send POSTs as application/x-www-form-urlencoded so browsers don't need a CORS preflight.
"""
import json, sys, pathlib
from bot_prompt import FLOOR, SCHEMA, MODEL, FALLBACKS
CLAUDE_CONN = 14763147

TOKEN = pathlib.Path(__file__).resolve().parent.parent.joinpath("secrets/inbox_token.txt").read_text().strip()
HOOK = 4546477
DS = 215105
PATIENT_APP = pathlib.Path(__file__).with_name("patient_app_url.txt").read_text().strip()
from secrets_local import EVENT_BUS  # includes ?bus_key=
CORS = [{"key": "Access-Control-Allow-Origin", "value": "*"},
        {"key": "Access-Control-Allow-Headers", "value": "Content-Type"},
        {"key": "Content-Type", "value": "application/json"}]
TOKEN_OK = {"a": "{{1.token}}", "o": "text:equal", "b": TOKEN}

def respond(i, body, status=200, name="Respond"):
    return {"id": i, "module": "gateway:WebhookRespond", "version": 1, "parameters": {},
            "mapper": {"status": status, "body": body, "headers": CORS},
            "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}

route_list = {"flow": [
    {"id": 10, "module": "datastore:SearchRecord", "version": 1,
     "parameters": {"datastore": DS, "limit": 500, "continueWhenNoRes": True},
     "mapper": {"filter": [[{"a": "status", "o": "exist"}], [{"a": "phone", "o": "exist"}]]},
     "filter": {"name": "action = list (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "list"}, TOKEN_OK]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "All leads"}}},
    {"id": 11, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
     "mapper": {"object": "{{10.data}}"},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Lead to JSON"}}},
    {"id": 12, "module": "util:TextAggregator", "version": 1,
     "parameters": {"feeder": 10, "rowSeparator": "other", "otherRowSeparator": ","},
     "mapper": {"value": "{\"key\":\"{{10.key}}\",\"data\":{{ifempty(11.json; \"{}\")}}}"},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Join"}}},
    respond(13, "[{{12.text}}]", name="Return leads"),
]}

FWD = ["event", "phone", "message", "status", "consult_at", "plan_value", "plan_link", "takeover", "called_back"]
route_action = {"flow": [
    {"id": 20, "module": "http:MakeRequest", "version": 4,
     "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": "event", "value": "{{1.action}}"}] +
                    [{"name": f, "value": "{{1.%s}}" % f} for f in FWD[1:]],
                "parseResponse": False, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "filter": {"name": "staff action (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:pattern", "b": "^(staff_reply|takeover|status_update)$"}, TOKEN_OK]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Forward to Enquiry Desk"}}},
    respond(21, "{\"ok\":true}", name="OK"),
]}

route_plan = {"flow": [
    {"id": 40, "module": "util:SetVariable2", "version": 1, "parameters": {},
     "mapper": {"name": "plan_token", "scope": "roundtrip", "value": "{{uuid}}"},
     "filter": {"name": "create_plan (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "create_plan"}, TOKEN_OK,
         {"a": "{{1.plan_items}}", "o": "exist"}, {"a": "{{1.phone}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "New private plan code"}}},
    {"id": 41, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": DS},
     "mapper": {"key": "{{1.phone}}", "upsert": False, "overwriteArrays": False, "data": {
         "plan_token": "{{40.plan_token}}", "plan_title": "{{ifempty(1.plan_title; \"Your treatment plan\")}}",
         "plan_items": "{{1.plan_items}}", "plan_value": "{{1.plan_value}}",
         "plan_deposit": "{{ifempty(1.plan_deposit; 0)}}"}},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Save plan"}}},
    {"id": 42, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": EVENT_BUS, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": "event", "value": "status_update"}, {"name": "phone", "value": "{{1.phone}}"},
                                          {"name": "status", "value": "plan_sent"}, {"name": "plan_value", "value": "{{1.plan_value}}"},
                                          {"name": "plan_link", "value": PATIENT_APP + "/plan/{{40.plan_token}}"}],
                "parseResponse": False, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Enquiry Desk: plan_sent (text link, start chase)"}}},
    respond(43, "{\"ok\":true,\"plan_link\":\"" + PATIENT_APP + "/plan/{{40.plan_token}}\"}", name="Plan link"),
]}

PREVIEW_RAW = (
    "CLINIC: {{ifempty(1.clinic_name; \"the clinic\")}}\n"
    "BOOKING LINK: {{ifempty(1.booking_link; \"not provided - offer a callback instead\")}}\n"
    "EVENT: {{ifempty(1.event; \"inbound_message\")}}\nCHANNEL: sms\nSOURCE: test panel\n"
    "KNOWN NAME: \nTREATMENT SELECTED ON FORM: \nPREVIOUS SCORE: \n"
    "CONVERSATION SO FAR:\n{{ifempty(1.conversation; \"(none - this is first contact)\")}}\n\n"
    "NEW MESSAGE FROM PATIENT:\n{{ifempty(1.message; \"(no text)\")}}")
route_preview = {"flow": [
    {"id": 50, "module": "anthropic-claude:createAMessage", "version": 1, "parameters": {"__IMTCONN__": CLAUDE_CONN},
     "mapper": {"model": MODEL, "effort": "medium", "fallbacks": FALLBACKS, "max_tokens": 16000,
                "system": FLOOR + "\n\n{{1.context}}",
                "messages": [{"role": "user", "inputType": "single", "content": PREVIEW_RAW}],
                "outputFormat": {"type": "json_schema", "schema": SCHEMA}},
     "filter": {"name": "bot_preview (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "bot_preview"}, TOKEN_OK,
         {"a": "{{1.context}}", "o": "exist"}, {"a": "{{1.message}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Claude (same prompt as live)"}}},
    {"id": 51, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
     "mapper": {"object": "{{50.jsonResponse}}"}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Result to JSON"}}},
    respond(52, "{{51.json}}", name="Preview result"),
]}

# ---- call_brief: pre-call "sales" brief for clinic staff, from the clinic's own data only
from call_brief_prompt import BRIEF_SYSTEM, BRIEF_SCHEMA, BRIEF_USER
SYNC_CONN = 14764631
route_brief = {"flow": [
    {"id": 70, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": DS},
     "mapper": {"key": "{{1.phone}}", "returnWrapped": False},
     "filter": {"name": "call_brief (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "call_brief"}, TOKEN_OK,
         {"a": "{{1.phone}}", "o": "text:pattern", "b": "^(em-[a-z0-9-]+|[0-9]{8,15})$"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Lead"}}},
    {"id": 71, "module": "http:MakeRequest", "version": 4,
     "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
     "mapper": {"url": "https://dental-hub-inbox.lovable.app/api/public/bot-context?clinic_id={{encodeURL(ifempty(70.clinic_id; \"none\"))}}",
                "method": "get", "parseResponse": True, "stopOnHttpError": False,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "filter": {"name": "lead exists", "conditions": [[{"a": "{{70.status}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic knowledge"}}},
    {"id": 72, "module": "anthropic-claude:createAMessage", "version": 1, "parameters": {"__IMTCONN__": CLAUDE_CONN},
     "mapper": {"model": MODEL, "effort": "medium", "fallbacks": FALLBACKS, "max_tokens": 8000,
                "system": BRIEF_SYSTEM + "\n\n{{ifempty(71.data.system; \"CLINIC KNOWLEDGE unavailable - do not state any clinic facts.\")}}",
                "messages": [{"role": "user", "inputType": "single", "content": BRIEF_USER}],
                "outputFormat": {"type": "json_schema", "schema": BRIEF_SCHEMA}},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Claude: call brief"}}},
    {"id": 73, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
     "mapper": {"object": "{{72.jsonResponse}}"}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Brief to JSON"}}},
    respond(74, "{\"ok\":true,\"brief\":{{73.json}}}", name="Brief"),
]}

# ---- privacy_erase: right to erasure / retention. Deletes the lead from the Make data store (the master copy) and
# its consultation from the clinic's Google Calendar. The inbox app anonymises its own copy and keeps the audit trail.
CLINICS = 215184
GCAL = 12893938
KEY_RE = "^(em-[a-z0-9-]+|[0-9]{8,15})$"
route_erase = {"flow": [
    {"id": 60, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": DS},
     "mapper": {"key": "{{1.phone}}", "returnWrapped": False},
     "filter": {"name": "privacy_erase (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "privacy_erase"}, TOKEN_OK,
         {"a": "{{1.phone}}", "o": "text:pattern", "b": KEY_RE}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Lead to erase"}}},
    {"id": 61, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{ifempty(60.clinic_id; \"none\")}}", "returnWrapped": True},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic (calendar)"}}},
    {"id": 65, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 0, "y": 0}},
     "routes": [{"flow": [
    {"id": 62, "module": "google-calendar:makeApiCall", "version": 5, "parameters": {"__IMTCONN__": GCAL},
     "mapper": {"url": "/v3/calendars/{{61.data.calendar_id}}/events/{{60.calendar_event_id}}", "method": "DELETE",
                "headers": [], "qs": []},
     "filter": {"name": "has a diary entry", "conditions": [[
         {"a": "{{60.calendar_event_id}}", "o": "exist"}, {"a": "{{61.data.calendar_id}}", "o": "exist"}]]},
     "onerror": [{"id": 162, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Remove consultation from diary"}}},
     ]}, {"flow": [
    {"id": 63, "module": "datastore:DeleteRecord", "version": 1, "parameters": {"datastore": DS},
     "mapper": {"key": "{{1.phone}}"},
     "onerror": [{"id": 163, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Delete lead (Make master copy)"}}},
    respond(64, "{\"ok\":true,\"erased\":\"{{1.phone}}\"}", name="Erased"),
     ]}]},
]}

# ---- aeo_run: start the AI visibility check for one clinic (Scenario 11). The inbox limits this to admins, once a day.
AEO_HOOK = "https://hook.eu2.make.com/o93feyc6pj72c2lywhvldyn1923e605t"
from secrets_local import BUS_KEY
route_aeo = {"flow": [
    {"id": 80, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": AEO_HOOK, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": "clinic_id", "value": "{{1.clinic_id}}"},
                                          {"name": "bus_key", "value": BUS_KEY}],
                "parseResponse": False, "stopOnHttpError": False, "allowRedirects": True, "shareCookies": False,
                "requestCompressedContent": True},
     "filter": {"name": "aeo_run (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "aeo_run"}, TOKEN_OK,
         {"a": "{{1.clinic_id}}", "o": "text:pattern", "b": "^[a-z0-9-]{2,60}$"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Start AI visibility check"}}},
    respond(81, "{\"ok\":true,\"started\":\"{{1.clinic_id}}\"}", name="Started"),
]}


# ---- draft_page: SEO/AEO page draft (SEO & AI > Content). Replies at once; Claude drafts with the clinic knowledge
# and UK advertising rules, then the draft (or an error) is posted back to the inbox, which tracks approval.
from content_prompt import DRAFT_MODEL, DRAFT_SYSTEM, DRAFT_SCHEMA, DRAFT_USER
CONTENT_INGEST = "https://dental-hub-inbox.lovable.app/api/public/seo-content-ingest"
DRAFT_BODY = json.dumps({"model": DRAFT_MODEL, "max_tokens": 16000,
    "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": DRAFT_SCHEMA}},
    "system": DRAFT_SYSTEM, "messages": [{"role": "user", "content": "__PROMPT__"}]}).replace('"__PROMPT__"', "{{93.json}}")
assert "{{" not in DRAFT_BODY.replace("{{93.json}}", "")
DRAFT_TEXT = 'join(map(92.body.content; "text"; "type"; "text"); emptystring)'
UUID_RE = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
def ingest(i, body, cond, name, url=CONTENT_INGEST):
    return {"id": i, "module": "http:MakeRequest", "version": 4,
            "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
            "mapper": {"url": url, "method": "post", "contentType": "json", "inputMethod": "jsonString",
                       "jsonStringBodyContent": body, "parseResponse": True, "stopOnHttpError": False,
                       "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
            "filter": {"name": name, "conditions": [[cond]]},
            "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
route_draft = {"flow": [
    dict(respond(91, "{\"ok\":true,\"drafting\":\"{{1.content_id}}\"}", name="Drafting started"),
         filter={"name": "draft_page (valid token)", "conditions": [[
             {"a": "{{1.action}}", "o": "text:equal", "b": "draft_page"}, TOKEN_OK,
             {"a": "{{1.clinic_id}}", "o": "text:pattern", "b": "^[a-z0-9-]{2,60}$"},
             {"a": "{{1.content_id}}", "o": "text:pattern", "b": UUID_RE}]]}),
    {"id": 90, "module": "http:MakeRequest", "version": 4,
     "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
     "mapper": {"url": "https://dental-hub-inbox.lovable.app/api/public/bot-context?clinic_id={{encodeURL(1.clinic_id)}}",
                "method": "get", "parseResponse": True, "stopOnHttpError": False,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinic knowledge"}}},
    {"id": 93, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
     "mapper": {"object": DRAFT_USER}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Draft request (escaped)"}}},
    {"id": 92, "module": "anthropic-claude:makeAnApiCall", "version": 1, "parameters": {"__IMTCONN__": CLAUDE_CONN},
     "mapper": {"url": "/v1/messages", "method": "POST", "headers": [{"key": "content-type", "value": "application/json"}],
                "qs": [], "body": DRAFT_BODY},
     "onerror": [{"id": 192, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Claude: draft page"}}},
    {"id": 96, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 0, "y": 0}},
     "routes": [{"flow": [ingest(94,
        "{\"content_id\":\"{{1.content_id}}\",\"clinic_id\":\"{{1.clinic_id}}\",\"model\":\"" + DRAFT_MODEL + "\",\"draft\":{{" + DRAFT_TEXT + "}}}",
        {"a": "{{92.body.stop_reason}}", "o": "text:equal", "b": "end_turn"}, "Save draft to inbox")]},
                {"flow": [ingest(95,
        "{\"content_id\":\"{{1.content_id}}\",\"clinic_id\":\"{{1.clinic_id}}\",\"error\":\"incomplete draft ({{replace(ifempty(92.body.stop_reason; \"api_error\"); \"/[^a-z_]/g\"; emptystring)}})\"}",
        {"a": "{{92.body.stop_reason}}", "o": "text:notequal", "b": "end_turn"}, "Report draft failure")]}]},
]}

# ---- ad_check: Ad Studio compliance check (Ascend only). The inbox builds the full Claude content array (ad copy,
# creative images by signed URL, landing page text, clinic knowledge); Claude reviews it against UK rules
# (ASA/CAP, GDC, MHRA, FCA, CQC, platform policies) and the verdict is posted back to /api/public/ad-check-ingest.
from adcheck_prompt import ADCHECK_MODEL, ADCHECK_SYSTEM, ADCHECK_SCHEMA
ADCHECK_INGEST = "https://dental-hub-inbox.lovable.app/api/public/ad-check-ingest"
ADCHECK_BODY = json.dumps({"model": ADCHECK_MODEL, "max_tokens": 16000, "fallbacks": "default",
    "output_config": {"effort": "high", "format": {"type": "json_schema", "schema": ADCHECK_SCHEMA}},
    "system": ADCHECK_SYSTEM, "messages": [{"role": "user", "content": "__CONTENT__"}]}).replace('"__CONTENT__"', "{{1.content_json}}")
assert "{{" not in ADCHECK_BODY.replace("{{1.content_json}}", "")
ADCHECK_TEXT = 'join(map(103.body.content; "text"; "type"; "text"); emptystring)'
route_adcheck = {"flow": [
    dict(respond(101, "{\"ok\":true,\"checking\":\"{{1.check_id}}\"}", name="Check started"),
         filter={"name": "ad_check (valid token)", "conditions": [[
             {"a": "{{1.action}}", "o": "text:equal", "b": "ad_check"}, TOKEN_OK,
             {"a": "{{1.ad_id}}", "o": "text:pattern", "b": UUID_RE},
             {"a": "{{1.check_id}}", "o": "text:pattern", "b": UUID_RE},
             {"a": "{{1.content_json}}", "o": "text:pattern", "b": "^\\s*\\["}]]}),
    {"id": 103, "module": "anthropic-claude:makeAnApiCall", "version": 1, "parameters": {"__IMTCONN__": CLAUDE_CONN},
     "mapper": {"url": "/v1/messages", "method": "POST",
                "headers": [{"key": "content-type", "value": "application/json"},
                            {"key": "anthropic-beta", "value": "server-side-fallback-2026-07-01"}],
                "qs": [], "body": ADCHECK_BODY},
     "onerror": [{"id": 203, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Claude: compliance check"}}},
    {"id": 104, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 0, "y": 0}},
     "routes": [{"flow": [ingest(105,
        "{\"check_id\":\"{{1.check_id}}\",\"ad_id\":\"{{1.ad_id}}\",\"model\":\"{{ifempty(103.body.model; \"" + ADCHECK_MODEL + "\")}}\",\"result\":{{" + ADCHECK_TEXT + "}}}",
        {"a": "{{103.body.stop_reason}}", "o": "text:equal", "b": "end_turn"}, "Save check result", ADCHECK_INGEST)]},
                {"flow": [ingest(106,
        "{\"check_id\":\"{{1.check_id}}\",\"ad_id\":\"{{1.ad_id}}\",\"error\":\"check incomplete ({{replace(ifempty(103.body.stop_reason; \"api_error\"); \"/[^a-z_]/g\"; emptystring)}})\"}",
        {"a": "{{103.body.stop_reason}}", "o": "text:notequal", "b": "end_turn"}, "Report check failure", ADCHECK_INGEST)]}]},
]}

# ---- clinic_upsert / clinic_google_key: Ascend "Clinics" page in the CRM (source of truth = Supabase clinic_settings).
# The app sends every setting on each save; Make stores them in the Clinics data store the scenarios read.
CLINIC_FIELDS = {  # name -> type in data structure 667141
    "clinic_name": "text", "alert_phone": "text", "booking_link": "text", "price_from": "text", "website": "text",
    "twilio_number": "text", "meta_page_id": "text", "address": "text", "consult_days": "text", "consult_times": "text",
    "consult_minutes": "number", "consult_deposit": "number", "deposit_terms": "text", "finance_link": "text",
    "finance_wording": "text", "calendar_id": "text", "active": "boolean", "enquiry_email": "text",
    "public_prices": "text", "team_public": "text", "google_rating": "text", "review_count": "number",
    "reviews_url": "text", "phone_public": "text", "opening_hours": "text", "privacy_url": "text",
    "change_cutoff_hours": "number", "aeo_enabled": "boolean", "aeo_town": "text", "aeo_competitors": "text",
    "aeo_queries": "text"}
SETTINGS_DS = 215486

def clinic_value(k):
    """Store real booleans / numbers (intake filters and the AEO search compare typed values); empty number -> null."""
    t = CLINIC_FIELDS[k]
    if t == "boolean":
        return '{{if(1.%s = "true"; true; false)}}' % k
    if t == "number":
        return "{{if(1.%s; parseNumber(1.%s; \".\"); null)}}" % (k, k)
    return "{{1.%s}}" % k

CLINIC_ID_OK = {"a": "{{1.clinic_id}}", "o": "text:pattern", "b": "^[a-z0-9-]{2,60}$"}
route_clinic = {"flow": [
    {"id": 110, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": CLINICS},
     "mapper": {"key": "{{1.clinic_id}}", "upsert": True, "overwriteArrays": False,
                "data": {k: clinic_value(k) for k in CLINIC_FIELDS}},
     "filter": {"name": "clinic_upsert (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "clinic_upsert"}, TOKEN_OK, CLINIC_ID_OK]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Save clinic settings"}}},
    respond(111, "{\"ok\":true,\"clinic\":\"{{1.clinic_id}}\"}", name="Clinic saved"),
]}
route_gkey = {"flow": [
    {"id": 112, "module": "datastore:UpdateRecord", "version": 1, "parameters": {"datastore": SETTINGS_DS},
     "mapper": {"key": "google_lead_key__{{1.clinic_id}}", "upsert": True, "overwriteArrays": False,
                "data": {"value": "{{1.key}}"}},
     "filter": {"name": "clinic_google_key (valid token)", "conditions": [[
         {"a": "{{1.action}}", "o": "text:equal", "b": "clinic_google_key"}, TOKEN_OK, CLINIC_ID_OK,
         {"a": "{{1.key}}", "o": "text:pattern", "b": "^[A-Za-z0-9]{32,64}$"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Save Google lead form key"}}},
    respond(113, "{\"ok\":true}", name="Key saved"),
]}

route_deny = {"flow": [respond(30, "{\"error\":\"unauthorised\"}", 401, "Unauthorised")]}
route_deny["flow"][0]["filter"] = {"name": "bad token", "conditions": [[
    {"a": "{{1.token}}", "o": "text:notequal", "b": TOKEN}]]}

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Inbox API"}}},
    {"id": 2, "module": "builtin:BasicRouter", "version": 1, "mapper": None, "metadata": {"designer": {"x": 300, "y": 0}},
     "routes": [route_list, route_action, route_plan, route_preview, route_erase, route_brief, route_aeo, route_draft, route_adcheck, route_clinic, route_gkey, route_deny]},
]
for r_i, r in enumerate(flow[1]["routes"]):
    for m_i, m in enumerate(r["flow"]):
        m["metadata"]["designer"].update({"x": 600 + 300 * m_i, "y": -300 + 300 * r_i})

bp = {"name": "Dental Hub · 3 · Inbox API", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
