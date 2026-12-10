#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x week1_2/matmul || ! -x week3/week3_matmul ]]; then bash scripts/build.sh; fi
mpirun -np 3 ./week1_2/matmul 7
mpirun -np 4 ./week1_2/matmul 512
mpirun -np 3 ./week3/week3_matmul row 7
mpirun -np 4 ./week3/week3_matmul block 8
mpirun -np 4 ./week3/week3_matmul row 512
mpirun -np 4 ./week3/week3_matmul block 512
# Additional 3x3 process grid for the SUMMA-style variant (run only where 9 slots are available):
# mpirun -np 9 ./week3/week3_matmul block 9
