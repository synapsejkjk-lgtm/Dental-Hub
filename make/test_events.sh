#!/usr/bin/env bash
# Fire sample events at the Dental Hub event bus. Each run uses Make operations (Free plan: 1,000/month).
# Usage: ./test_events.sh enquiry|reply|missed|takeover|handback|booked|attended|plan|started
set -euo pipefail
# The event bus drops requests without the bus key (make/.secrets/bus_key, never commit it).
BUS_KEY="$(cat "$(dirname "$0")/.secrets/bus_key")"
HOOK="https://hook.eu2.make.com/w9acmhn1yrjwxfeox9q9b7573ccqedfq?bus_key=$BUS_KEY"
PHONE="${PHONE:-07700 900123}"        # Ofcom drama-range test number
CLINIC='"clinic_id":"demo-smile-studio","clinic_name":"Smile Studio Leeds","clinic_alert_phone":"+447700900001","booking_link":"https://example.com/book"'
post() { curl -s -X POST "$HOOK" -H 'Content-Type: application/json' -d "$1"; echo; }

case "${1:-}" in
  enquiry)  post "{\"event\":\"new_enquiry\",$CLINIC,\"price_from\":\"Full arch from £11,995\",\"name\":\"Sarah\",\"phone\":\"$PHONE\",\"source\":\"meta_lead\",\"click_id\":\"fb.TEST\",\"treatment\":\"Full arch\",\"message\":\"My top denture keeps slipping, looking at fixed teeth. How much?\",\"consent_marketing\":true}" ;;
  reply)    post "{\"event\":\"inbound_message\",\"phone\":\"$PHONE\",\"message\":\"${2:-Within the next couple of months ideally, would need to spread the cost}\"}" ;;
  missed)   curl -s -X POST "$HOOK" --data-urlencode "From=+447700900789" --data-urlencode "CallStatus=no-answer"; echo ;;
  takeover) curl -s "$HOOK&event=takeover&takeover=true&phone=${PHONE// /}"; echo ;;
  handback) curl -s "$HOOK&event=takeover&takeover=false&phone=${PHONE// /}"; echo ;;
  booked)   post "{\"event\":\"status_update\",\"phone\":\"$PHONE\",\"status\":\"booked\",\"consult_at\":\"${2:-2026-12-03T10:30:00Z}\",\"called_back\":true}" ;;
  attended) post "{\"event\":\"status_update\",\"phone\":\"$PHONE\",\"status\":\"attended\"}" ;;
  plan)     post "{\"event\":\"status_update\",\"phone\":\"$PHONE\",\"status\":\"plan_sent\",\"plan_value\":13995,\"plan_link\":\"https://example.com/plan/abc\"}" ;;
  started)  post "{\"event\":\"status_update\",\"phone\":\"$PHONE\",\"status\":\"started\"}" ;;
  *) echo "usage: $0 enquiry|reply|missed|takeover|handback|booked|attended|plan|started"; exit 1 ;;
esac
