#!/bin/bash
# Prove that the checks can fail: repeat 1% of the loans and expect the published-totals test to break.
set -uo pipefail
cd "$(dirname "$0")/.."
python - <<'P'
import duckdb
t = "read_parquet('data/part*.parquet')"
duckdb.connect().execute(f"copy (from {t} union all from {t} where hash(lender_id, approval_date, gross_approval) % 100 = 0) to 'data/broken.parquet' (compression zstd)")
P
dbt test --profiles-dir . --select published_totals --vars '{loans_path: data/broken.parquet}'
status=$?
rm -f data/broken.parquet
if [ $status -eq 0 ]; then echo "PROBLEM: the test passed on broken data"; exit 1; fi
echo "OK: the test fails on broken data, as it should"
