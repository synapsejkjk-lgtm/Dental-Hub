"""Generates 'Dental Hub · 11 · AI visibility check' (AEO).

POST https://hook.eu2.make.com/o93feyc6pj72c2lywhvldyn1923e605t
     clinic_id=<id>&bus_key=<BUS_KEY>[&run_id=<id>]

For each question (the clinic's own `aeo_queries`, one per line, or the default list for `aeo_town`):
  1. Claude answers it with live web search, like a patient asking an AI assistant.
  2. Gemini answers it with Google Search grounding (only once a Gemini connection exists).
  3. Claude (no search) reads both answers and records: was the clinic named, where, recommended or not,
     which other clinics/competitors were named, whether the clinic's website was cited.
  4. The result is upserted into the inbox (POST /api/public/aeo-ingest, Make sync secret).
No patient data is involved: only clinic facts and public search results.

Usage: python3 build_aeo_check.py out.json [gemini_connection_id gemini_model]
"""
import json, sys
from bot_prompt import MODEL, FALLBACKS
from secrets_local import BUS_KEY

HOOK = 4556588
CLINICS = 215184
CLAUDE_CONN = 14763147
SYNC_CONN = 14764631
INGEST = "https://dental-hub-inbox.lovable.app/api/public/aeo-ingest"
PROFILE_URL = "https://dental-hub-inbox.lovable.app/api/public/seo-profile"
SUMMARY_INGEST = "https://dental-hub-inbox.lovable.app/api/public/aeo-summary"
GEMINI_CONN = int(sys.argv[2]) if len(sys.argv) > 2 else None
GEMINI_MODEL = sys.argv[3] if len(sys.argv) > 3 else None
MAX_QUERIES = 20
# Cost control: answering on Sonnet (close to consumer assistants), scoring on Haiku (simple extraction),
# only the analyst summary on Opus. Test runs: pass max_questions=2..3 to the webhook.
ANSWER_MODEL = "claude-sonnet-5-5"
SCORE_MODEL = "claude-haiku-5-5"
LIMIT = 'min(' + str(MAX_QUERIES) + '; max(1; parseNumber(ifempty(1.max_questions; "' + str(MAX_QUERIES) + '"))))'

DEFAULT_QUERIES = [
    "best dental implant clinic in TOWN",
    "who are the most recommended implant dentists in TOWN",
    "full arch dental implants TOWN",
    "how much do dental implants cost in TOWN",
    "All-on-4 dental implants TOWN price",
    "teeth in a day TOWN",
    "fixed teeth to replace dentures TOWN",
    "single tooth implant TOWN",
    "implant retained dentures TOWN",
    "dental implants on finance TOWN",
    "dental implants for nervous patients with sedation in TOWN",
    "private dentist in TOWN with good reviews for implants",
    "dental implant consultation TOWN",
    "alternatives to dentures TOWN",
    "dental implant specialist TOWN",
    "are dental implants worth it and where should I go in TOWN",
]
TOWN = '3.town'
DEFAULT = "|".join(DEFAULT_QUERIES)
QUERIES = ('{{slice(split(ifempty(3.questions; '
           'replace("' + DEFAULT + '"; "TOWN"; ' + TOWN + ')); "|"); 0; ' + LIMIT + ')}}')
Q = 'replace(trim(4.value); "/[\\x22\\x5c]/g"; emptystring)'  # question, safe inside a JSON string

SEARCH_BODY = (
    '{"model":"' + ANSWER_MODEL + '","max_tokens":4000,"output_config":{"effort":"low"},'
    '"system":"You are a helpful AI assistant. The person asking lives in the UK. Search the web and give a direct, '
    'practical answer. If they are looking for a clinic or dentist, name specific ones.",'
    '"tools":[{"type":"web_search_20260209","name":"web_search","max_uses":3,'
    '"user_location":{"type":"approximate","city":"{{' + TOWN + '}}","country":"GB","timezone":"Europe/London"}}],'
    '"messages":[{"role":"user","content":"{{' + Q + '}}"}]}'
)
CLAUDE_ANSWER = '{{join(map(5.body.content; "text"; "type"; "text"); emptystring)}}'
CLAUDE_SOURCES = '{{join(map(flatten(map(5.body.content; "content"; "type"; "web_search_tool_result")); "url"); " ")}}'
GEMINI_ANSWER = '{{join(map(6.candidates[1].content.parts; "text"); emptystring)}}' if GEMINI_CONN else ""
GEMINI_SOURCES = '{{join(map(6.candidates[1].groundingMetadata.groundingChunks; "web.title"); " ")}}' if GEMINI_CONN else ""

CLASSIFY_SYSTEM = """You audit AI-assistant answers for a UK dental clinic's "AI visibility" report.
You are given one patient-style question, the answers two AI assistants gave, and the clinic's details.
For each engine that answered, record facts only from the answer text (and its source list):
- clinic_mentioned: the clinic is named (match its name loosely: "Smile Studio" = "Smile Studio Leeds"; its website domain also counts).
- clinic_position: 1-based position of the clinic among the clinics/practices named, in order of first mention; 0 if not named.
- clinic_recommended: the answer actively recommends or highlights the clinic (not merely lists it).
- clinics_named: every dental clinic/practice/dentist named, in order, exactly as written (max 10).
- competitors_named: the subset of clinics_named that are on the clinic's competitor list (match loosely).
- clinic_site_cited: the clinic's website domain appears in the sources or the answer.
- sentiment: how the answer describes the clinic: positive, neutral, negative, or none if not named.
- sources: the website domains the answer relied on (from its SOURCES list and any links in the text), lower-case,
  without "www." (e.g. "nhs.uk", "google.com", "whatclinic.com", "smilestudioleeds.co.uk"), max 10, most important first.
- excerpt: up to 300 characters of the answer around the clinic's mention, or the start of the answer if not named.
If an engine's answer is empty, set answered=false and leave the rest empty/false/0.
Never invent facts that are not in the answer."""

CLASSIFY_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["results"],
    "properties": {"results": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["engine", "answered", "clinic_mentioned", "clinic_position", "clinic_recommended",
                     "clinics_named", "competitors_named", "clinic_site_cited", "sentiment", "sources", "excerpt"],
        "properties": {
            "engine": {"type": "string", "enum": ["claude", "gemini"]},
            "answered": {"type": "boolean"},
            "clinic_mentioned": {"type": "boolean"},
            "clinic_position": {"type": "integer"},
            "clinic_recommended": {"type": "boolean"},
            "clinics_named": {"type": "array", "items": {"type": "string"}},
            "competitors_named": {"type": "array", "items": {"type": "string"}},
            "clinic_site_cited": {"type": "boolean"},
            "sentiment": {"type": "string", "enum": ["positive", "neutral", "negative", "none"]},
            "sources": {"type": "array", "items": {"type": "string"}},
            "excerpt": {"type": "string"},
        }}}},
}
ENGINES = "claude and gemini" if GEMINI_CONN else "claude only (gemini is not connected yet - return just the claude result)"
CLASSIFY_USER = (
    "CLINIC: {{2.data.clinic_name}}\nWEBSITE: {{3.website}}\n"
    "TOWN: {{3.town}}\n"
    "COMPETITORS: {{3.competitors}}\n\n"
    "QUESTION: {{4.value}}\n\nENGINES TO REPORT: " + ENGINES + "\n\n"
    "=== CLAUDE ANSWER ===\n" + CLAUDE_ANSWER + "\nSOURCES: " + CLAUDE_SOURCES + "\n\n"
    "=== GEMINI ANSWER ===\n" + (GEMINI_ANSWER or "(not run)") + "\nSOURCES: " + GEMINI_SOURCES
)

def m(i, module, name, mapper, parameters=None, version=1, **kw):
    d = {"id": i, "module": module, "version": version, "parameters": parameters or {}, "mapper": mapper,
         "metadata": {"designer": {"x": 0, "y": 0, "name": name}}}
    d.update(kw)
    return d

IGNORE = lambda i: [{"id": i, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}]

flow = [
    m(1, "gateway:CustomWebHook", "Run check for a clinic", {}, {"hook": HOOK, "maxResults": 1}),
    m(2, "datastore:GetRecord", "Clinic", {"key": "{{1.clinic_id}}", "returnWrapped": True}, {"datastore": CLINICS},
      filter={"name": "authorised + clinic id", "conditions": [[
          {"a": "{{1.bus_key}}", "o": "text:equal", "b": BUS_KEY},
          {"a": "{{1.clinic_id}}", "o": "text:pattern", "b": "^[a-z0-9-]{2,60}$"}]]}),
    # Clinic SEO profile from the inbox (Profile & setup page); falls back to the Make clinic record when empty.
    m(15, "http:MakeRequest", "SEO profile (inbox)",
      {"url": PROFILE_URL + "?clinic_id={{1.clinic_id}}", "method": "get", "parseResponse": True,
       "stopOnHttpError": False, "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
      {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN}, version=4),
    m(3, "util:SetVariables", "Run id + settings", {"scope": "roundtrip", "variables": [
        {"name": "run_id", "value": "{{if(1.run_id; 1.run_id; if(1.max_questions; \"test-\"; emptystring))}}{{if(1.run_id; emptystring; formatDate(now; \"YYYYMMDD-HHmmss\"))}}"},
        {"name": "town", "value": "{{replace(ifempty(15.data.town; ifempty(2.data.aeo_town; \"London\")); \"/[\\x22\\x5c]/g\"; emptystring)}}"},
        {"name": "competitors", "value": "{{ifempty(join(15.data.competitors; \", \"); ifempty(2.data.aeo_competitors; \"none listed\"))}}"},
        {"name": "website", "value": "{{ifempty(15.data.website_url; ifempty(2.data.website; \"unknown\"))}}"},
        {"name": "questions", "value": "{{ifempty(join(15.data.custom_questions; \"|\"); replace(trim(ifempty(2.data.aeo_queries; emptystring)); newline; \"|\"))}}"}]},
      filter={"name": "clinic exists", "conditions": [[{"a": "{{2.data.clinic_name}}", "o": "exist"}]]}),
    m(4, "builtin:BasicFeeder", "Each question", {"array": QUERIES}),
    m(5, "anthropic-claude:makeAnApiCall", "Claude answers (web search)",
      {"url": "/v1/messages", "method": "POST",
       "headers": [{"key": "content-type", "value": "application/json"}], "qs": [], "body": SEARCH_BODY},
      {"__IMTCONN__": CLAUDE_CONN},
      filter={"name": "not blank", "conditions": [[{"a": "{{trim(4.value)}}", "o": "text:notequal", "b": ""}]]},
      onerror=IGNORE(105)),
]
if GEMINI_CONN:
    flow.append(m(6, "gemini-ai:createACompletionGeminiPro", "Gemini answers (Google Search)",
                  {"model": GEMINI_MODEL, "google_search_context": True,
                   "contents": [{"role": "user", "parts": [{"type": "text", "text": "{{trim(4.value)}}"}]}],
                   "system_instruction": {"parts": [{"text": "The person asking lives in the UK. Give a direct, practical "
                                                     "answer. If they are looking for a clinic or dentist, name specific ones."}]}},
                  {"__IMTCONN__": GEMINI_CONN}, onerror=IGNORE(106)))
flow += [
    m(7, "anthropic-claude:createAMessage", "Claude: score the answers",
      {"model": SCORE_MODEL, "effort": "low", "max_tokens": 12000, "system": CLASSIFY_SYSTEM,
       "messages": [{"role": "user", "inputType": "single", "content": CLASSIFY_USER}],
       "outputFormat": {"type": "json_schema", "schema": CLASSIFY_SCHEMA}},
      {"__IMTCONN__": CLAUDE_CONN}, onerror=IGNORE(107)),
    m(8, "json:TransformToJSON", "Results to JSON", {"object": "{{7.jsonResponse.results}}"}, {"space": ""}),
    m(9, "util:SetVariables", "Question to JSON", {"scope": "roundtrip", "variables": [
        {"name": "q", "value": "{{" + Q + "}}"}]}),
    m(10, "http:MakeRequest", "Save to inbox",
      {"url": INGEST, "method": "post", "contentType": "json", "inputMethod": "jsonString",
       "jsonStringBodyContent": "{\"clinic_id\":\"{{1.clinic_id}}\",\"run_id\":\"{{3.run_id}}\",\"query\":\"{{9.q}}\","
                                "\"engines\":\"" + ("claude,gemini" if GEMINI_CONN else "claude") + "\",\"results\":{{8.json}}}",
       "parseResponse": True, "stopOnHttpError": False,
       "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
      {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN}, version=4, onerror=IGNORE(110)),
]
SUMMARY_SYSTEM = """You are an SEO and AEO (answer engine optimisation) analyst at Ascend Clinic Growth, writing the
summary of a monthly "AI visibility" check for a UK dental implant clinic. You get every question asked and, per AI
engine, whether the clinic was named, its position, the clinics named and the source websites the AI relied on.
Write for a busy clinic owner: plain UK English, specific, no jargon, no hype.
- Base every statement on the data given. Count, don't guess. Never invent clinics, sources or numbers.
- score: 0-100 AI visibility score = round(100 x (0.5 x share of answers naming the clinic + 0.3 x share recommending
  it + 0.2 x share citing its website)) across all engine answers.
- actions: 3-5 concrete things Ascend will do next month to get the clinic named more often, tied to the evidence
  (e.g. the source sites AI trusts that the clinic is missing from, questions where competitors win, missing pages such
  as a clear price or finance FAQ, review volume). Each action must comply with GDC, ASA/CAP and FCA rules: no fake
  reviews, no review gating, no outcome promises, "from" prices only.
- Never claim results are guaranteed. AI answers vary from run to run; say so if the sample is small.
- town: the TOWN given. clinic_domain: the WEBSITE's domain, lower-case, without https:// or www. (empty if unknown)."""
SUMMARY_SCHEMA = {"type": "object", "additionalProperties": False,
    "required": ["town", "clinic_domain", "score", "headline", "key_findings", "competitor_insight", "top_sources", "actions"],
    "properties": {
        "town": {"type": "string"},
        "clinic_domain": {"type": "string"},
        "score": {"type": "integer"},
        "headline": {"type": "string"},
        "key_findings": {"type": "array", "items": {"type": "string"}},
        "competitor_insight": {"type": "string"},
        "top_sources": {"type": "array", "items": {"type": "string"}},
        "actions": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["title", "why", "effort"],
                    "properties": {"title": {"type": "string"}, "why": {"type": "string"},
                                   "effort": {"type": "string", "enum": ["quick win", "medium", "ongoing"]}}}}}}
SUMMARY_BODY = json.dumps({"model": MODEL, "max_tokens": 16000,
    "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": SUMMARY_SCHEMA}},
    "system": SUMMARY_SYSTEM, "messages": [{"role": "user", "content": "__PROMPT__"}]}).replace('"__PROMPT__"', "{{13.json}}")
assert "{{" not in SUMMARY_BODY.replace("{{13.json}}", "")
SUMMARY_TEXT = 'join(map(12.body.content; "text"; "type"; "text"); emptystring)'
flow += [
    m(11, "util:TextAggregator", "All results", {"value": "Q: {{9.q}}\nRESULTS: {{8.json}}"},
      {"feeder": 4, "rowSeparator": "other", "otherRowSeparator": "\n----\n"}),
    # Summary via the raw Messages API so the exact JSON text is passed through (Make's parsed jsonResponse came
    # back partial). The prompt is JSON-escaped first by TransformToJSON (a text in -> a quoted JSON string out).
    m(13, "json:TransformToJSON", "Summary prompt (escaped)", {"object":
        "CLINIC: {{2.data.clinic_name}}\nWEBSITE: {{3.website}}\nTOWN: {{3.town}}\n"
        "COMPETITORS: {{3.competitors}}\n\nRESULTS\n{{11.text}}"}, {"space": ""}),
    m(12, "anthropic-claude:makeAnApiCall", "Claude: analyst summary",
      {"url": "/v1/messages", "method": "POST", "headers": [{"key": "content-type", "value": "application/json"}], "qs": [],
       "body": SUMMARY_BODY},
      {"__IMTCONN__": CLAUDE_CONN}, onerror=IGNORE(112)),
    m(14, "http:MakeRequest", "Save summary to inbox",
      {"url": SUMMARY_INGEST, "method": "post", "contentType": "json", "inputMethod": "jsonString",
       "jsonStringBodyContent": "{\"clinic_id\":\"{{1.clinic_id}}\",\"run_id\":\"{{3.run_id}}\",\"summary\":{{" + SUMMARY_TEXT + "}}}",
       "parseResponse": True, "stopOnHttpError": False,
       "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
      {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN}, version=4, onerror=IGNORE(114),
      filter={"name": "complete summary", "conditions": [[
          {"a": "{{12.body.stop_reason}}", "o": "text:equal", "b": "end_turn"}]]}),
]
for i, mod in enumerate(flow):
    mod["metadata"]["designer"].update({"x": 300 * i, "y": 0})

bp = {"name": "Dental Hub · 11 · AI visibility check", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": True, "confidential": False, "dataloss": False, "dlq": False,
                                "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
