#include <mpi.h>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>

void multiplyRows(const std::vector<double>& A,
                  const std::vector<double>& B,
                  std::vector<double>& C,
                  int rows, int n) {
    for (int i = 0; i < rows; ++i) {
        for (int k = 0; k < n; ++k) {
            const double a = A[i * n + k];
            for (int j = 0; j < n; ++j) {
                C[i * n + j] += a * B[k * n + j];
            }
        }
    }
}

int main(int argc, char* argv[]) {
    MPI_Init(&argc, &argv);
    int rank, processes;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &processes);

    int n = 0;
    if (rank == 0 && argc == 2) {
        char* end = nullptr;
        const long value = std::strtol(argv[1], &end, 10);
        if (end != argv[1] && *end == '\0' &&
            value > 0 && value <= 46340) {
            n = static_cast<int>(value);
        }
    }
    MPI_Bcast(&n, 1, MPI_INT, 0, MPI_COMM_WORLD);
    if (n == 0) {
        if (rank == 0) {
            std::cerr << "Usage: mpirun -np <processes> ./matmul <N>\n"
                      << "N must be between 1 and 46340.\n";
        }
        MPI_Finalize();
        return 1;
    }

    std::vector<int> counts(processes), offsets(processes);
    int offset = 0;
    for (int p = 0; p < processes; ++p) {
        const int rows = n / processes + (p < n % processes ? 1 : 0);
        counts[p] = rows * n;
        offsets[p] = offset;
        offset += counts[p];
    }

    const int localRows = counts[rank] / n;
    std::vector<double> A, B(n * n), sequential, parallel;
    std::vector<double> localA(counts[rank]);
    std::vector<double> localC(counts[rank], 0.0);

    double sequentialTime = 0.0;
    if (rank == 0) {
        A.resize(n * n);
        sequential.resize(n * n, 0.0);
        parallel.resize(n * n);
        std::mt19937 rng(42);
        std::uniform_int_distribution<int> values(0, 9);
        for (double& x : A) x = values(rng);
        for (double& x : B) x = values(rng);

        const double start = MPI_Wtime();
        multiplyRows(A, B, sequential, n, n);
        sequentialTime = MPI_Wtime() - start;
    }

    MPI_Barrier(MPI_COMM_WORLD);
    const double start = MPI_Wtime();
    MPI_Scatterv(A.data(), counts.data(), offsets.data(), MPI_DOUBLE,
                 localA.data(), counts[rank], MPI_DOUBLE,
                 0, MPI_COMM_WORLD);
    MPI_Bcast(B.data(), n * n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    multiplyRows(localA, B, localC, localRows, n);
    MPI_Gatherv(localC.data(), counts[rank], MPI_DOUBLE,
                parallel.data(), counts.data(), offsets.data(), MPI_DOUBLE,
                0, MPI_COMM_WORLD);

    const double elapsed = MPI_Wtime() - start;
    double parallelTime = 0.0;
    MPI_Reduce(&elapsed, &parallelTime, 1, MPI_DOUBLE, MPI_MAX,
               0, MPI_COMM_WORLD);

    int correct = 0;
    if (rank == 0) {
        correct = (sequential == parallel);
        std::cout << "Matrix size: " << n << " x " << n
                  << "\nMPI processes: " << processes
                  << "\nResult check: " << (correct ? "PASS" : "FAIL")
                  << std::fixed << std::setprecision(6)
                  << "\nSequential time: " << sequentialTime << " s"
                  << "\nParallel time:   " << parallelTime << " s\n";
        if (correct && parallelTime > 0.0) {
            const double speedup = sequentialTime / parallelTime;
            std::cout << "Speedup: " << speedup << "x\n"
                      << "Efficiency: " << 100.0 * speedup / processes
                      << "%\n";
        }
    }
    MPI_Bcast(&correct, 1, MPI_INT, 0, MPI_COMM_WORLD);
    MPI_Finalize();
    return correct ? 0 : 1;
}
