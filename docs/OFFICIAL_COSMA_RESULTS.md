# Official COSMA comparison — verified technical results

BT2024155 | 4 December 2026 | PBS job 35247.master.local

## Scope and environment
The separate upstream-library experiment uses COSMA v2.5.1 (commit `ff73093d2f6c83710f0473724c436d3a8c0d70be`) with one documented startup compatibility fix. It evaluates the comparison idea from Kwasniewski et al., *Red-Blue Pebbling Revisited: Near Optimal Parallel Matrix-Matrix Multiplication* (SC19, https://arxiv.org/abs/1908.09606), not the entire paper or its historical supercomputer runs. The five-week educational code is a distinct paper-inspired implementation, not COSMA.

The job ran on compute00.local, one node, two Intel Xeon E5-2630 v4 sockets, 20 physical cores/40 logical CPUs, 125 GiB reported memory. PBS requested eight slots; all eight hostname checks returned compute00.local. GCC 9.3.1, CMake 3.19.4, Intel MPI 2018 Update 2, Intel MKL 2018.2 libraries and GNU OpenMP backend. The job set OMP_NUM_THREADS and MKL_NUM_THREADS to one and disabled dynamic thread adjustment; exact per-rank affinity and exclusive-node use were not established. No multi-node network performance claim.

The official PxGEMM miniapp compares double-precision PDGEMM on square matrices, alpha=1, beta=0, no transpose, 128x128 block-cyclic input/output blocks, 2x2 grid at four ranks and 2x4 at eight. Each configuration ran a separate correctness comparison and a five-repetition performance run for both algorithms. No separately discarded warmup or randomized algorithm order. The reported timing lists are descending, not trial chronology; no paired-by-index test is appropriate.

## Verified results
| N | Launched MPI ranks | COSMA median (ms) | ScaLAPACK median (ms) | ScaLAPACK/COSMA |
|---:|---:|---:|---:|---:|
|512|4|4|4|1.000|
|1024|4|25|23|0.920|
|2048|4|148|131|0.885|
|4096|4|991|979|0.988|
|512|8|3|2|0.667|
|1024|8|19|18|0.947|
|2048|8|97|89|0.918|
|4096|8|574|580|1.010|

ScaLAPACK had a lower median in six cases, one tied, COSMA lower in one. At N=4096, P=8 COSMA's median was 1.03% lower (574 vs 580 ms), but ranges overlapped (571–646 vs 578–584 ms). No statistically significant advantage established. COSMA P4-to-P8 speedup there was 991/574=1.73x, versus 979/580=1.69x for ScaLAPACK. This changes rank count and grid; neither is a speedup relative to one rank. Large problems narrow the observed relative gap in these tests, but the trend need not be monotonic. Millisecond granularity makes small-case ratios especially uncertain. Nominal GFLOP/s in summary uses 2*N^3/seconds, not hardware-counter measurements.

## Correctness and provenance
Both native tests at 256x256 returned `Result is CORRECT!`; the printed internal strategy used **one processor** in both runs, although four and eight ranks were launched. These are not evidence of multi-rank native strategy execution. All eight separate PxGEMM wrapper comparisons returned `Result is CORRECT!`. The wrapper timing logs establish launched ranks and external grid, not the internal COSMA strategy rank count for every case. All 80 reported performance records independently match the raw log, excluding correctness timings. Exit marker 0 and zero-byte stderr verified. These are checks of supplied evidence, not independent live MPI reruns.

## Startup compatibility and failures
- Intel 18 compile: old toolchain lacked `std::is_trivially_copyable` and rejected an OpenMP clause in COSTA; saved logs.
- GCC 9 build succeeded. Job 35245 crashed on the first native test. Diagnostic job 35246 showed both executables crashed even on `--help`; each individual test failed even though the diagnostic script finished with status 0.
- Student's GDB transcript located a SIGSEGV before main at `std::basic_string` copy, `cosma::get_min_local_dimension`, and `_GLOBAL__sub_I__ZN5cosma8Strategy12min_dim_sizeE`. This is consistent with static initialization order. Replace the global string reference with the identical literal `"COSMA_MIN_LOCAL_DIMENSION"`; default remains untouched. Both help invocations then succeeded and job 35247 completed. No numerical or communication algorithm edits in the recorded source diff. The GDB transcript was supplied in chat; the uploaded archive has the source patch and runtime diagnostics but not a standalone debugger log.

## Reproduce the analysis
`python3 scripts/analyze_cosma.py` validates the exact CSV/log correspondence, checks the patch copies and completion markers, then writes per-algorithm summary statistics and comparisons to `results/paper/analysis/`. Original archive files are preserved under `results/paper/final_35247/`. See CLUSTER_AND_COSMA.md for the pinned build procedure. The bundled original binaries are pre-patch failed evidence, not runnable deliverables; the patched executable and upstream checkout are not bundled. No need to rerun the benchmarks for the current project scope.

Custom educational code and library timings use different kernels, layouts and timing boundaries; don't treat them as a controlled direct performance comparison.
