#!/usr/bin/env python3
"""Summarize raw benchmark CSV (median times, shared per-N sequential reference)."""
import argparse
import csv
import pathlib
import statistics as st
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--input', default=str(ROOT / 'results' / 'week3_raw_benchmarks.csv'))
ap.add_argument('--output', default=str(ROOT / 'results' / 'week3_summary.csv'))
args = ap.parse_args()
with open(args.input, newline='') as f:
    data = list(csv.DictReader(f))
if not data:
    raise SystemExit('No results found')
by_key, by_n = defaultdict(list), defaultdict(list)
for row in data:
    if row['correct'] != '1':
        raise SystemExit('FAIL row present; refusing to summarize')
    n = int(row['n'])
    by_n[n].append(float(row['sequential_s']))
    by_key[(n, row['algorithm'], int(row['processes']))].append(row)
fields = ['n', 'algorithm', 'processes', 'trials', 'sequential_baseline_median_s',
          'mpi_total_median_s', 'speedup', 'efficiency_percent', 'max_distribution_median_s',
          'max_broadcast_median_s', 'max_compute_median_s', 'max_collection_median_s',
          'max_communicator_setup_median_s', 'mpi_total_min_s', 'mpi_total_max_s']
out = pathlib.Path(args.output)
out.parent.mkdir(parents=True, exist_ok=True)
with out.open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for (n, algorithm, p), rows in sorted(by_key.items()):
        baseline = st.median(by_n[n])
        total = st.median(float(x['total_s']) for x in rows)
        speedup = baseline/total if total else 0
        summary = dict(n=n, algorithm=algorithm, processes=p, trials=len(rows),
                       sequential_baseline_median_s=f'{baseline:.9f}',
                       mpi_total_median_s=f'{total:.9f}', speedup=f'{speedup:.4f}',
                       efficiency_percent=f'{100*speedup/p:.2f}',
                       mpi_total_min_s=f"{min(float(r['total_s']) for r in rows):.9f}",
                       mpi_total_max_s=f"{max(float(r['total_s']) for r in rows):.9f}")
        for phase in ('distribution','broadcast','compute','collection','communicator_setup'):
            summary[f'max_{phase}_median_s'] = f"{st.median(float(x[f'max_{phase}_s']) for x in rows):.9f}"
        writer.writerow(summary)
        print(f'{n:5} {algorithm:5} p={p:2}: median={total:.6f}s speedup={speedup:.2f}x efficiency={100*speedup/p:.1f}%')
print('Saved', out)
print('CAUTION: phase-wise maxima do not add up to total; may be from different ranks.')
