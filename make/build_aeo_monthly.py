"""Generates 'Dental Hub · 12 · AI visibility monthly' - on the 1st of each month, for every clinic with
aeo_enabled = true: starts Scenario 11 (AI visibility) and runs the inbox site audit (/api/public/seo-audit-run). Usage: python3 build_aeo_monthly.py out.json"""
import json, sys
from secrets_local import BUS_KEY
CLINICS = 215184
SYNC_CONN = 14764631
AUDIT_URL = "https://dental-hub-inbox.lovable.app/api/public/seo-audit-run"
AEO_HOOK = "https://hook.eu2.make.com/o93feyc6pj72c2lywhvldyn1923e605t"
flow = [
    {"id": 1, "module": "datastore:SearchRecord", "version": 1, "parameters": {"datastore": CLINICS, "limit": 200},
     "mapper": {"filter": [[{"a": "aeo_enabled", "o": "boolean:equal", "b": "true"}]]},
     "metadata": {"designer": {"x": 0, "y": 0, "name": "Clinics with AI visibility on"}}},
    {"id": 2, "module": "http:MakeRequest", "version": 4, "parameters": {"authenticationType": "noAuth"},
     "mapper": {"url": AEO_HOOK, "method": "post", "contentType": "urlEncoded",
                "urlEncodedBodyContent": [{"name": "clinic_id", "value": "{{1.key}}"},
                                          {"name": "bus_key", "value": BUS_KEY},
                                          {"name": "run_id", "value": "{{formatDate(now; \"YYYY-MM\")}}-monthly"}],
                "parseResponse": False, "stopOnHttpError": False, "allowRedirects": True, "shareCookies": False,
                "requestCompressedContent": True},
     "metadata": {"designer": {"x": 300, "y": 0, "name": "Start check"}}},
    # Site audit: the inbox crawls the clinic's website (deterministic checks, no AI cost). A clinic without a
    # website address just returns an error, which is ignored so the other clinics still run.
    {"id": 3, "module": "http:MakeRequest", "version": 4,
     "parameters": {"authenticationType": "apiKeyConnection", "apiKeyAccount": SYNC_CONN},
     "mapper": {"url": AUDIT_URL, "method": "post", "contentType": "json", "inputMethod": "jsonString",
                "jsonStringBodyContent": "{\"clinic_id\":\"{{1.key}}\"}", "timeout": 180,
                "parseResponse": True, "stopOnHttpError": False, "allowRedirects": True, "shareCookies": False,
                "requestCompressedContent": True},
     "onerror": [{"id": 103, "module": "builtin:Ignore", "version": 1, "metadata": {"designer": {"x": 0, "y": 0}}}],
     "metadata": {"designer": {"x": 600, "y": 0, "name": "Run site audit"}}},
]
bp = {"name": "Dental Hub · 12 · AI visibility monthly", "flow": flow,
      "metadata": {"version": 1, "scenario": {"roundtrips": 1, "maxErrors": 3, "autoCommit": True,
                   "autoCommitTriggerLast": True, "sequential": False, "confidential": False, "dataloss": False,
                   "dlq": False, "freshVariables": False}}}
open(sys.argv[1], "w").write(json.dumps(bp, ensure_ascii=False))
