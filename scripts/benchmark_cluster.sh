#!/usr/bin/env bash
# Run ONLY inside an interactive compute-node allocation or authorized batch job.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x week3/week3_matmul ]]; then bash scripts/build.sh; fi
python3 scripts/benchmark_csv.py --sizes 512,1024,2048 --row-procs 1,2,4,8 --block-procs 1,4,9,16 --trials 5 --warmups 1 --output results/cluster_raw.csv "$@"
python3 scripts/summarize_csv.py --input results/cluster_raw.csv --output results/cluster_summary.csv
