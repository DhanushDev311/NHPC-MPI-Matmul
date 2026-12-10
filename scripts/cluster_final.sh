#!/usr/bin/env bash
# Execute ONLY within an allocated compute job with at least 4 ranks available.
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
launcher=${MPI_LAUNCHER:-mpirun}; export MPI_LAUNCHER="$launcher"
run="results/cluster/run_$(date -u +%Y%m%dT%H%M%SZ)"; mkdir "$run"
{ date -u; hostname; uname -a; lscpu; mpic++ --version; "$launcher" --version; env | grep -E '^SLURM_' || true; } > "$run/environment.txt" 2>&1
bash scripts/build.sh | tee "$run/build.log"
bash scripts/test_grid.sh | tee "$run/grid_tests.log"
python3 scripts/benchmark_csv.py --launcher "$launcher" --sizes 256,512,1024 --row-procs 1,2,4 --block-procs 1,4 --output "$run/baselines.csv" | tee "$run/baselines.log"
python3 scripts/summarize_csv.py --input "$run/baselines.csv" --output "$run/baselines_summary.csv"
python3 scripts/benchmark_grid.py --launcher "$launcher" --output "$run/fixed_p4.csv" | tee "$run/fixed_p4.log"
echo "Cluster results saved to $run"
