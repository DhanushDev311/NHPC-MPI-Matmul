# Current technical verification — 4 December 2026

- Local WSL: 75 Week 3 + 30 Week 4 + 60 Week 5 = 165 recorded trials. Earlier correctness and historical records retained; all recorded rows correct.
- Course cluster PBS 35244: 75 baseline + 30 layered + 60 fixed-P4 + 45 fixed-P8 = 210 trials. All correct; CSVs exactly match stdout, stderr empty. Fixed-grid errors zero and modeled payload and buffer values independently checked against planner.
- PBS 35247: 40 COSMA + 40 MKL ScaLAPACK timings, all 80 exactly match the original log. Eight configurations, ten correctness messages, zero job exit marker and empty stderr. Native tests selected one internal processor despite launching P=4/P=8. Eight wrapper comparisons passed.
- Total: 455 performance records across 91 algorithm/configuration/environment groups of five. Correctness runs, warmups, earlier historical observations and analytical predictions excluded. No new MPI runs performed during packaging.
- The official library study uses v2.5.1 with a one-line startup patch; both earlier failed jobs and the original build logs are archived. See OFFICIAL_COSMA_RESULTS.md.
- All course cluster runs were single-node. Library and custom timing boundaries differ.
