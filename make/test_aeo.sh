#!/usr/bin/env bash
# Cheap AI visibility test: asks only N questions (default 3), run id "test-...". ~10-20p per run.
# Usage: ./test_aeo.sh [clinic_id] [questions]
# Delete test rows afterwards (inbox DB): delete from aeo_results where run_id like 'test-%';
#                                        delete from aeo_summaries where run_id like 'test-%';
set -euo pipefail
cd "$(dirname "$0")"
curl -s -X POST https://hook.eu2.make.com/o93feyc6pj72c2lywhvldyn1923e605t \
  --data-urlencode clinic_id="${1:-demo-smile-studio}" \
  --data-urlencode bus_key="$(cat .secrets/bus_key)" \
  --data-urlencode max_questions="${2:-3}"
echo
