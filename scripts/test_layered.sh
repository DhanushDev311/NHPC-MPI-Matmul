#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ ! -x week4/layered_matmul ]]; then
    echo "Missing executable. Run bash scripts/build.sh first." >&2
    exit 1
fi

# Small correctness tests
mpirun -np 1 ./week4/layered_matmul 8 1 1
mpirun -np 4 ./week4/layered_matmul 8 2 1
mpirun --oversubscribe -np 8 ./week4/layered_matmul 8 2 2

# Larger correctness tests
mpirun -np 4 ./week4/layered_matmul 256 2 1
mpirun --oversubscribe -np 8 ./week4/layered_matmul 256 2 2

echo "All layered MPI correctness tests completed."
