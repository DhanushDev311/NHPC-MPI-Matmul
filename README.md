# Performance Analysis of Parallel Matrix Multiplication Using MPI
**Dhanush Repalle | BT2024155 | NWC 883 – Network-based Computing for HPC and AI | IIIT-Bangalore**

## Start here (consolidated technical package, 4 December 2026)
1. Read `START_HERE.txt`, `docs/CLUSTER_VERIFIED_RESULTS.md` and `docs/OFFICIAL_COSMA_RESULTS.md`.
2. `Final_Report.pdf` is the two-page project report. The technical package is complete.
3. Extract the ZIP in WSL, open this inner folder in VS Code. Install Open MPI, a C++17 compiler, Python 3 (`sudo apt install build-essential openmpi-bin libopenmpi-dev python3` if needed).

```bash
bash scripts/build.sh
bash scripts/test_correctness.sh
bash scripts/test_layered.sh
bash scripts/test_grid.sh
python3 scripts/analyze_final.py
```
The first two suites reproduce previously passed WSL tests. The new Week 5 MPI grid code passed all four real WSL MPI tests on 4 December 2026. On a machine with fewer than four available slots, `bash scripts/test_grid.sh --oversubscribe` is a correctness-only fallback. `test_layered.sh` uses Open MPI oversubscription for local eight-rank tests only. All 60 Week 5 recorded trials are included, correct with zero numerical error.

## Week 5: controlled experiment
```bash
python3 scripts/benchmark_grid.py --output results/week5/local_fixed_p4.csv
```
The included CSV already contains the 60 recorded runs. To repeat, change the output filename. This performs 60 recorded runs (4 shapes × 3 grids × 5 trials), plus 12 warmups, all with P=4. It randomizes case order per trial using a fixed seed. If repeating, give a new output filename; the runner refuses to overwrite. Keep the same panel width and launch flags. If 8 physical cores are available in an allocation, use:
```bash
python3 scripts/benchmark_grid.py --grids 2x4x1,4x2x1,2x2x2 --output results/week5/fixed_p8.csv
```
Do not mix kernel timings with earlier root-distributed end-to-end timings. Week 5 uses on-demand deterministic panels and distributed output; gather and full reference are outside timed region. See `week5/README.md`.

## Cluster and official paper experiment
The student completed PBS job 35244 (210 custom trials) and PBS job 35247 (80 official-library timings). See `docs/CLUSTER_VERIFIED_RESULTS.md`, `docs/OFFICIAL_COSMA_RESULTS.md` and `docs/CLUSTER_AND_COSMA.md`. Run `python3 scripts/analyze_cluster.py` and `python3 scripts/analyze_cosma.py` to independently verify and regenerate the summaries without new MPI runs.

## Five-week contents and evidence
| Week | Work | Evidence |
|---|---|---|
| 1 | Sequential C++ | reference function |
| 2 | Row-wise MPI, uneven rows | prior WSL tests, CSV |
| 3 | 2D SUMMA-style, phase timers, scaling | 75 actual recorded trials |
| 4 | Layered educational approach | 30 actual recorded trials, 5 correctness tests |
| 5 | Fixed-P rectangular layered grid, logical payload model, reproducible analysis, recording package | 60 actual local trials, four MPI tests, analytical predictions and offline checks |

`results/local/` contains untouched input copies and derived summaries. `results/week5/local_fixed_p4.csv` is the untouched Week 5 input; `local_fixed_p4_summary.csv` is derived by the analysis script. All 165 recorded local trials passed. The shape convention is (M,N,K), with A=M×K and B=K×N. `results/week5/analytical_predictions.csv` contains **predictions**, not measured performance. `results/cluster/` contains 210 custom cluster measurements; `results/paper/` contains 80 official-library measurements. Total: 455, excluding historical observations, warmups, correctness runs and model predictions. Earlier Week 2 and Week 3 observation CSVs are retained as historical evidence, not pooled with newer trials.

Reference: [SC'19 extended paper](https://arxiv.org/pdf/1908.09606), DOI 10.1145/3295500.3356181. The custom code is a paper-inspired study, not a reimplementation of COSMA. A separate small-scale experiment uses the upstream COSMA v2.5.1 release with a documented one-line startup patch.

### Memory-aware analytical selector (no MPI required)
```bash
python3 scripts/plan_grid.py 1024 1024 1024 8
python3 scripts/plan_grid.py 1024 1024 1024 8 --max-buffer-mib 3
```
Compare the selected decompositions under different explicit-buffer budgets and rectangular shapes. This is a simplified grid-search model, not COSMA's algorithm. The actual model outputs are included in `results/week5/planner_*.csv`.
