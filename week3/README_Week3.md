> Historical week-specific notes. For current validation and run instructions, use the main README and docs/VALIDATION_STATUS.md.

# Week 3: MPI matrix multiplication — row-wise vs 2D-block

A teaching implementation to compare an MPI row partition with a basic 2D SUMMA-style block algorithm. **Not an implementation of COSMA** or a reproduction of the paper's published performance results.

## Compile (Ubuntu / WSL with Open MPI)

```bash
sudo apt update && sudo apt install -y build-essential openmpi-bin libopenmpi-dev
mpic++ -O2 -std=c++17 week3_matmul.cpp -o week3_matmul
```

## Correctness tests

```bash
mpirun -np 3 ./week3_matmul row 7
mpirun -np 4 ./week3_matmul block 8
mpirun -np 4 ./week3_matmul row 512
mpirun -np 4 ./week3_matmul block 512
```

A 2D grid needs a square number of MPI processes (1, 4, 9, 16, ...) and a matrix size divisible by the grid dimension. `block 8` with four ranks uses a 2x2 rank grid, and each rank owns a 4x4 block.

## Trial runs

```bash
mpirun -np 1 ./week3_matmul row 512
mpirun -np 4 ./week3_matmul row 512
mpirun -np 4 ./week3_matmul block 512
mpirun -np 4 ./week3_matmul row 1024
mpirun -np 4 ./week3_matmul block 1024
```

Compare **matching process counts** when contrasting algorithms. Repeat runs at least five times with the same MPI allocation, report medians, and use a common sequential baseline. The measured MPI time includes distribution, collective broadcasts, computation, and gathering. `Max local compute time` is a diagnostic, **not a full communication-time measurement**: MPI waiting and timings across ranks do not form an additive breakdown.

## What it does

- `row`: scatters uneven row groups of A, broadcasts all of B, multiplies locally, gathers result rows.
- `block`: root distributes square tiles of A and B. Each step broadcasts A(i,k) within process row i and B(k,j) within process column j, and accumulates C(i,j) += A(i,k)*B(k,j). Root gathers tiles.
- Rank 0 computes a sequential reference and compares every element with the MPI result.
- Both versions use the same seed (42) and the same multiplication loop ordering (i,k,j).

## Research connection

Kwasniewski et al., *Red-blue pebbling revisited: near optimal parallel matrix-matrix multiplication* (SC 2019 extended paper): https://arxiv.org/abs/1908.09606 . The paper introduces COSMA, a communication-optimized algorithm; this exercise only builds **simpler baselines** to motivate and inspect data distribution and communication overhead.

## Limitations

- A single trial does not establish scaling results.
- No IIITB cluster performance claims can be made until it is run there.
- Root distributes/gathers 2D tiles using straightforward blocking sends/receives; this is educational rather than optimized.
- No overlap of computation and communication; no GPU, threading, or optimized BLAS.
