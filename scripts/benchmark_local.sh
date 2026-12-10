#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x week3/week3_matmul ]]; then bash scripts/build.sh; fi
for n in 256 512 1024; do
  for iteration in 1 2 3 4 5; do
    echo "==== n=$n p=4 algorithm=row trial=$iteration ===="
    mpirun -np 4 ./week3/week3_matmul row "$n"
    echo "==== n=$n p=4 algorithm=block trial=$iteration ===="
    mpirun -np 4 ./week3/week3_matmul block "$n"
  done
done
