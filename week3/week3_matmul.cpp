#include <mpi.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

using Matrix = std::vector<double>;

void multiply(const Matrix& A, const Matrix& B, Matrix& C, int rows, int n) {
    for (int i = 0; i < rows; ++i)
        for (int k = 0; k < n; ++k) {
            const double a = A[(size_t)i * n + k];
            for (int j = 0; j < n; ++j)
                C[(size_t)i * n + j] += a * B[(size_t)k * n + j];
        }
}
void blockMultiply(const Matrix& A, const Matrix& B, Matrix& C, int b) {
    for (int i = 0; i < b; ++i)
        for (int k = 0; k < b; ++k) {
            const double a = A[(size_t)i * b + k];
            for (int j = 0; j < b; ++j)
                C[(size_t)i * b + j] += a * B[(size_t)k * b + j];
        }
}
void extractBlock(const Matrix& M, Matrix& block, int n, int b, int r, int c) {
    for (int i = 0; i < b; ++i)
        std::copy_n(M.begin() + (size_t)(r*b+i)*n+c*b, b, block.begin()+(size_t)i*b);
}
void insertBlock(Matrix& M, const Matrix& block, int n, int b, int r, int c) {
    for (int i = 0; i < b; ++i)
        std::copy_n(block.begin()+(size_t)i*b, b, M.begin()+(size_t)(r*b+i)*n+c*b);
}

enum Phase { DISTRIBUTE, BROADCAST, COMPUTE, COLLECT, COMM_SETUP, PHASES };
const char* phaseName[PHASES] = {"distribution", "broadcast", "compute", "collection", "communicator_setup"};

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int rank = 0, p = 0;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &p);
    if (argc != 3) {
        if (rank == 0) std::cerr << "Usage: mpirun -np P ./week3_matmul <row|block> <N>\n";
        MPI_Finalize(); return 1;
    }
    const std::string mode(argv[1]);
    char* end = nullptr;
    long nlong = std::strtol(argv[2], &end, 10);
    int n = (end != argv[2] && *end == '\0' && nlong > 0 && nlong <= 10000) ? (int)nlong : 0;
    const int q = (int)std::sqrt((double)p);
    const bool valid = n > 0 && (mode == "row" || mode == "block") &&
        (mode != "block" || (q*q == p && n % q == 0));
    if (!valid) {
        if (rank == 0) std::cerr << "Invalid arguments. Block mode requires P=1,4,9,16,... and N divisible by sqrt(P).\n";
        MPI_Finalize(); return 1;
    }
    const size_t nn = (size_t)n*n;
    Matrix A, B, reference, result;
    double seqTime = 0.0;
    if (rank == 0) {
        A.resize(nn); B.resize(nn); reference.assign(nn, 0.0); result.resize(nn);
        std::mt19937 gen(42);
        std::uniform_int_distribution<int> dist(0, 9);
        for (auto& x : A) x = dist(gen);
        for (auto& x : B) x = dist(gen);
        double start = MPI_Wtime();
        multiply(A, B, reference, n, n);
        seqTime = MPI_Wtime() - start;
    }
    double phase[PHASES] = {};
    // Input generation and sequential reference calculation are excluded.
    // The MPI total timer DOES include MPI communication, communicator creation,
    // local allocations, packing, and any waiting/synchronization during calls.
    MPI_Barrier(MPI_COMM_WORLD);
    const double start = MPI_Wtime();
    if (mode == "row") {
        std::vector<int> counts(p), displs(p);
        int offset = 0;
        for (int r = 0; r < p; ++r) {
            const int rows = n/p + (r < n%p);
            counts[r] = rows*n; displs[r] = offset; offset += counts[r];
        }
        int localRows = counts[rank]/n;
        Matrix localA(counts[rank]), localC(counts[rank], 0.0);
        if (rank != 0) B.resize(nn);
        double t = MPI_Wtime();
        MPI_Scatterv(rank==0?A.data():nullptr, counts.data(), displs.data(), MPI_DOUBLE,
                     localA.data(), counts[rank], MPI_DOUBLE, 0, MPI_COMM_WORLD);
        phase[DISTRIBUTE] += MPI_Wtime()-t;
        t = MPI_Wtime();
        MPI_Bcast(B.data(), n*n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
        phase[BROADCAST] += MPI_Wtime()-t;
        t = MPI_Wtime();
        multiply(localA, B, localC, localRows, n);
        phase[COMPUTE] += MPI_Wtime()-t;
        t = MPI_Wtime();
        MPI_Gatherv(localC.data(), counts[rank], MPI_DOUBLE,
                    rank==0?result.data():nullptr, counts.data(), displs.data(), MPI_DOUBLE,
                    0, MPI_COMM_WORLD);
        phase[COLLECT] += MPI_Wtime()-t;
    } else {
        const int b=n/q, row=rank/q, col=rank%q;
        const int elems=b*b;
        Matrix localA(elems), localB(elems), localC(elems,0.0);
        Matrix sendA(elems), sendB(elems);
        double t = MPI_Wtime();
        // Root packs and sends A(i,j), B(i,j) to the rank owning C(i,j).
        if (rank == 0) {
            for (int r = 0; r < p; ++r) {
                const int i=r/q, j=r%q;
                extractBlock(A,sendA,n,b,i,j);
                extractBlock(B,sendB,n,b,i,j);
                if (r==0) {localA=sendA; localB=sendB;}
                else {
                    MPI_Send(sendA.data(), elems, MPI_DOUBLE, r, 10, MPI_COMM_WORLD);
                    MPI_Send(sendB.data(), elems, MPI_DOUBLE, r, 11, MPI_COMM_WORLD);
                }
            }
        } else {
            MPI_Recv(localA.data(),elems,MPI_DOUBLE,0,10,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
            MPI_Recv(localB.data(),elems,MPI_DOUBLE,0,11,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
        }
        phase[DISTRIBUTE] += MPI_Wtime()-t;
        t = MPI_Wtime();
        MPI_Comm rowComm, colComm;
        MPI_Comm_split(MPI_COMM_WORLD,row,col,&rowComm); // ranks in rowComm ordered by column
        MPI_Comm_split(MPI_COMM_WORLD,col,row,&colComm); // ranks in colComm ordered by row
        phase[COMM_SETUP] += MPI_Wtime()-t;
        Matrix panelA(elems), panelB(elems);
        // SUMMA-style: broadcast A(row,k) along the row, B(k,col) down the column.
        for (int k=0;k<q;++k) {
            if(col==k) panelA=localA;
            t=MPI_Wtime();
            MPI_Bcast(panelA.data(),elems,MPI_DOUBLE,k,rowComm);
            phase[BROADCAST] += MPI_Wtime()-t;
            if(row==k) panelB=localB;
            t=MPI_Wtime();
            MPI_Bcast(panelB.data(),elems,MPI_DOUBLE,k,colComm);
            phase[BROADCAST] += MPI_Wtime()-t;
            t=MPI_Wtime();
            blockMultiply(panelA,panelB,localC,b);
            phase[COMPUTE] += MPI_Wtime()-t;
        }
        t=MPI_Wtime();
        MPI_Comm_free(&rowComm);
        MPI_Comm_free(&colComm);
        phase[COMM_SETUP] += MPI_Wtime()-t;
        t=MPI_Wtime();
        if (rank == 0) {
            insertBlock(result,localC,n,b,0,0);
            Matrix received(elems);
            for(int r=1;r<p;++r) {
                MPI_Recv(received.data(),elems,MPI_DOUBLE,r,12,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
                insertBlock(result,received,n,b,r/q,r%q);
            }
        } else {
            MPI_Send(localC.data(),elems,MPI_DOUBLE,0,12,MPI_COMM_WORLD);
        }
        phase[COLLECT] += MPI_Wtime()-t;
    }
    const double elapsed=MPI_Wtime()-start;
    double maxTime=0.0, maxPhase[PHASES] = {}, sumPhase[PHASES] = {};
    MPI_Reduce(&elapsed,&maxTime,1,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    MPI_Reduce(phase,maxPhase,PHASES,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    MPI_Reduce(phase,sumPhase,PHASES,MPI_DOUBLE,MPI_SUM,0,MPI_COMM_WORLD);
    int pass=1;
    if(rank==0) {
        for(size_t i=0;i<nn;++i)
            if (std::abs(result[i]-reference[i])>1e-9) {pass=0;break;}
        std::cout << std::fixed << std::setprecision(9)
            <<"Algorithm: "<<mode<<"\nMatrix: "<<n<<" x "<<n
            <<"\nProcesses: "<<p<<"\nCorrectness: "<<(pass?"PASS":"FAIL")
            <<"\nSequential time (s): "<<seqTime
            <<"\nMPI total time (s): "<<maxTime
            <<"\nMax local compute time (s): "<<maxPhase[COMPUTE]
            <<"\nSpeedup (single-run estimate): "<<(maxTime>0?seqTime/maxTime:0)
            <<"\nEfficiency % (single-run estimate): "<<(maxTime>0?100*seqTime/(p*maxTime):0)<<"\n";
        for(int i=0;i<PHASES;++i)
            std::cout << "Phase " << phaseName[i] << " max (s): " << maxPhase[i]
                      << "; mean-rank (s): " << sumPhase[i]/p << "\n";
        // Single machine-readable line parsed by the runner. MAX of each phase is
        // not additive: a different rank may dominate each phase.
        std::cout << "METRIC_CSV," << mode << ',' << n << ',' << p << ',' << pass
                  << ',' << seqTime << ',' << maxTime;
        for(double v: maxPhase) std::cout << ',' << v;
        for(double v: sumPhase) std::cout << ',' << v/p;
        std::cout << "\n";
    }
    MPI_Bcast(&pass,1,MPI_INT,0,MPI_COMM_WORLD);
    MPI_Finalize();
    return pass?0:2;
}
