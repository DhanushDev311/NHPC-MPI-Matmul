# Results index
- `local/week3_raw_benchmarks.csv` (75) and `local/week4_layered_raw.csv` (30): canonical student-supplied local inputs; `week5/local_fixed_p4.csv` (60): canonical Week 5 local input.
- `cluster/final_35244/`: 210 recorded custom cluster trials and original PBS evidence; `cluster/analysis/`: derived summaries and plots.
- `paper/final_35247/`: original official library archive contents, including 80 recorded timings, successful log, failed attempts, source patch, original pre-patch executables and build logs. `paper/analysis/`: derived statistics and figures.
- Historical observation files and `week4/layered_raw.csv` duplicate are not additional counted trials. Planner outputs are analytical predictions, not measured performance. Do not pool different timing boundaries or overwrite raw evidence.
- Offline analysis: `python3 scripts/analyze_final.py`, `python3 scripts/analyze_cluster.py`, `python3 scripts/analyze_cosma.py`.
