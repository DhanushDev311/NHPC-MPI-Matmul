#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
launcher=${MPI_LAUNCHER:-mpirun}
case "$launcher" in mpirun) flag=-np;; srun) flag=-n;; *) exit 2;; esac
# Pass optional launcher arguments (e.g. --oversubscribe) for correctness only.
"$launcher" "$@" "$flag" 1 ./week5/grid_matmul 8 12 16 1 1 1 4
"$launcher" "$@" "$flag" 4 ./week5/grid_matmul 8 12 16 2 2 1 4
"$launcher" "$@" "$flag" 4 ./week5/grid_matmul 8 12 16 1 2 2 4
"$launcher" "$@" "$flag" 4 ./week5/grid_matmul 8 12 16 2 1 2 4
echo 'All fixed-P grid correctness tests completed.'
