#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x week3/week3_matmul ]]; then bash scripts/build.sh; fi
output="results/week3_rerun_$(date -u +%Y%m%dT%H%M%SZ).csv"
python3 scripts/benchmark_csv.py --sizes 256,512,1024 --row-procs 1,2,4 --block-procs 1,4 --trials 5 --warmups 1 --output "$output"
python3 scripts/summarize_csv.py --input "$output" --output "${output%.csv}_summary.csv"
