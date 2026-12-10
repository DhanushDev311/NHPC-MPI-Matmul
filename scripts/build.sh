#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mpic++ -O2 -std=c++17 -Wall -Wextra -DOMPI_SKIP_MPICXX week1_2/matmul.cpp -o week1_2/matmul
mpic++ -O2 -std=c++17 -Wall -Wextra -DOMPI_SKIP_MPICXX week3/week3_matmul.cpp -o week3/week3_matmul
mpic++ -O2 -std=c++17 -Wall -Wextra -DOMPI_SKIP_MPICXX week4/layered_matmul.cpp -o week4/layered_matmul
echo "Built week1_2/matmul, week3/week3_matmul, and week4/layered_matmul"
mpic++ -O2 -std=c++17 -Wall -Wextra -DOMPI_SKIP_MPICXX week5/grid_matmul.cpp -o week5/grid_matmul
echo 'Built week5/grid_matmul'
