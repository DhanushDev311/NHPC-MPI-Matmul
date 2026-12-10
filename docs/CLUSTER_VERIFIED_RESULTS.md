# Verified technical results — 4 December 2026

Student roll: BT2024155.

## Evidence

- PBS smoke job 35242: nine checks passed on compute00.local, four allocated slots; empty stderr. The archived `pbs_status.txt` is empty because PBS purged its active record before the copy. The student supplied the earlier detailed status showing Exit_status=0. The actual smoke log is preserved.
- PBS job 35243: eight-rank grid correctness passed; benchmark Python runner failed because `python3` was absent on the compute node. No recorded timings from that failed run are included.
- PBS job 35244: shell-only runner succeeded, eight allocated slots on one node; all 210 trials completed, zero exit marker and empty stderr. The 4 exported CSVs exactly match the original log. Each trial reports correctness=1; each group contains trials 1 through 5. All 105 fixed-grid cluster rows have zero error, and payload and maximum numeric-buffer model values agree with the planner. The 165 existing local records also passed the same checks. 375 total records, 75 configurations across both environments, excluding warmups/smoke tests.
- Compute node: two Intel Xeon E5-2630 v4 sockets, 20 physical cores, 40 logical CPUs, 125 GiB RAM reported by free; Intel MPI 2018 Update 2. Master-node hardware differs. The default Intel MPI pinning log shows CPU sets rather than demonstrated one physical core per rank. No oversubscription flag was used. PBS job uses student3 via the course wrapper. All observed rank placements are within compute00.local. These are not multi-node or interconnect benchmarks.

## Reproduce analysis

From project root: `python3 scripts/analyze_cluster.py` (Python 3.6+, standard library). It validates raw records and log consistency and writes four summary CSVs and a readable text summary under `results/cluster/analysis/`. The summaries contain medians, min/max, mean, sample standard deviation, coefficient of variation, phase medians, local/cluster runtime ratios for matched configurations and baseline MPI strong-scaling speedup/efficiency (same algorithm, same N, one-rank MPI median divided by P-rank MPI median). Modeled payload and buffers are not measured network bytes or peak process RSS. Phase maximum values are not additive.

## Selected findings

- 1024 square row P=4: local 356.682 ms, cluster 204.308 ms. Block P=4: local 340.690 ms, cluster 189.614 ms. Cluster one-to-four MPI strong scaling: row 3.037x, block 3.370x. Different environments do not isolate hardware or MPI effects. Some one-rank and two-rank local cases are faster than cluster cases.
- 1024 square layered P=4 versus P=8: cluster 176.325 vs 102.293 ms. Both layer count and P change; not an isolated layer effect.
- Fixed P=8, 1024 square, grid 2x4x1: 147.590 ms (range 131.527–149.473), 32 MiB modeled payload, 2.375 MiB max numeric buffers. Grid 4x2x1: 133.309 ms (130.900–150.432), same model. Grid 2x2x2: 131.060 ms (123.837–150.920), 24 MiB payload, 4.500 MiB buffers. 25% lower payload, 89.5% more buffers; about 1.7% lower median than best single-layer configuration, overlapping ranges. No claim of statistical significance or causal proof. Under 3 MiB modeled buffer cap the planner selects 2x4x1 (tie with 4x2x1), without imposing an actual runtime memory limit.
- At fixed P=4 on the cluster, the lowest-payload rectangular grid was not the fastest median for either tested rectangular shape; on the laptop it was. At P=8, 2x2x2 had the smallest payload and smallest median among the three tested grids for each shape. Differences are small, and model is not a runtime predictor. Five repeats characterize variability but do not establish significance.
- The separate upstream COSMA study subsequently completed in job 35247 (see OFFICIAL_COSMA_RESULTS.md). None of the 210 custom cluster results above are COSMA measurements. Educational algorithms use their own timing boundaries and are not directly comparable with library timings.

## Files

`results/cluster/final_35244/` is unaltered uploaded evidence. `scripts/pbs_final_no_python.pbs` duplicates the exact executed job script. `scripts/nhpc_cluster_compat.py` is the compatibility patch used on the master; original project sources and scripts are retained (apply patch before cluster compilation). No final report or video updates were made in this technical bundle.
