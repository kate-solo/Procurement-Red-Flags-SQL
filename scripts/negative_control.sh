#!/bin/bash
# Breaks the data in three ways and expects a different dbt test to catch each one.
set -uo pipefail
cd "$(dirname "$0")/.."; mkdir -p logs; status=0
try() {  # name, test that must fail, python that edits `rows`
  mkdir -p data/broken; cp data/raw/contract_list.json data/broken/
  python - "$3" <<'PY'
import json, sys
rows = [json.loads(line) for line in open("data/raw/records.jsonl")]
exec(sys.argv[1])
open("data/broken/records.jsonl", "w").writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
PY
  TENDER_DB=broken.duckdb dbt build --profiles-dir . --vars '{data_dir: data/broken}' > logs/negative_control.log 2>&1
  if grep -E "Failed test" logs/negative_control.log | grep -q "$2"; then echo "GOOD: $1 -> caught by $2"; else echo "BAD: $1 was not caught by $2"; status=1; fi
  rm -rf data/broken broken.duckdb
}
try "one record in ten lost" every_listed_contract_received 'rows = [r for i, r in enumerate(rows) if i % 10]'
try "bids lost from half of the tenders" competitive_tenders_have_bidders 'for r in rows[::2]: r["tender"] and r["tender"].update(bids=[])'
try "unknown legal reason" every_reason_translated 'for r in rows[:200]: r["tender"] and r["tender"].update(cause_code="somethingNew")'
exit $status
