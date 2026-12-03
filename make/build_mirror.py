"""Generates 'Dental Hub · 7 · Mirror lead to Supabase'.

Every scenario that changes a lead POSTs `key=<lead key>` to this scenario's webhook (fire-and-forget).
It reads the fresh record from the Make data store and upserts it into the inbox database (Lovable Cloud /
Supabase) through the inbox app's server route /api/public/ingest-lead. The x-sync-secret header comes from
the Make HTTP API-key connection (never stored in the blueprint).

Usage: python3 build_mirror.py <http_apikey_connection_id> out.json
"""
import json, sys

HOOK = 4548318
LEADS = 215105
INGEST = "https://dental-hub-inbox.lovable.app/api/public/ingest-lead"
CONN = int(sys.argv[1])

flow = [
    {"id": 1, "module": "gateway:CustomWebHook", "version": 1, "parameters": {"hook": HOOK, "maxResults": 1},
     "mapper": {}, "metadata": {"designer": {"x": 0, "y": 0, "name": "Lead changed (key)"}}},
    {"id": 2, "module": "datastore:GetRecord", "version": 1, "parameters": {"datastore": LEADS},
     "mapper": {"key": "{{1.key}}", "returnWrapped": True},
     "filter": {"name": "has key", "conditions": [[{"a": "{{1.key}}", "o": "exist"}]]},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Fresh lead record"}}},
    {"id": 3, "module": "json:TransformToJSON", "version": 1, "parameters": {"space": ""},
     "mapper": {"object": "{{2.data}}"}, "metadata": {"designer": {"x": 600, "y": 0, "name": "Lead to JSON"}}},
    {"id": 4, "module": "http:MakeRequest", "version": 4,
     "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": CONN},
     "mapper": {"url": INGEST, "method": "post", "contentType": "json", "inputMethod": "jsonString",
                "jsonStringBodyContent": "{\"key\":\"{{1.key}}\",\"data\":{{3.json}}}",
                "parseResponse": True, "stopOnHttpError": True,
                "allowRedirects": True, "shareCookies": False, "requestCompressedContent": True},
     "filter": {"name": "record exists", "conditions": [[{"a": "{{3.json}}", "o": "exist"}, {"a": "{{3.json}}", "o": "text:notequal", "b": "null"}]]},
     "metadata": {"designer": {"x": 900, "y": 0, "name": "Upsert into inbox database"}}},
]
bp = {"name": "Dental Hub · 7 · Mirror lead to Supabase", "flow": flow,
      "metadata": {"version": 1, "instant": True,
                   "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                                "sequential": False, "confidential": False, "dataloss": False, "dlq": False, "freshVariables": False}}}
open(sys.argv[2], "w").write(json.dumps(bp, ensure_ascii=False))
