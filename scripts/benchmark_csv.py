#!/usr/bin/env python3
"""Repeated MPI experiment runner; saves raw per-trial timings to CSV.

Uses mpirun by default; set MPI_LAUNCHER=srun or pass --launcher srun on SLURM.
Runs sequential-reference calculations inside every invocation; compute one
shared baseline for reporting from the medians of these reference timings.
"""
import argparse
import csv
import datetime as dt
import os
import pathlib
import platform
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PHASES = ["distribution", "broadcast", "compute", "collection", "communicator_setup"]
FIELDS = ["utc_timestamp", "host", "algorithm", "n", "processes", "trial", "correct",
          "sequential_s", "total_s"] + [f"max_{s}_s" for s in PHASES] + [f"mean_{s}_s" for s in PHASES]


def parse_ints(value):
    return [int(x.strip()) for x in value.split(',') if x.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sizes', default='256,512,1024')
    ap.add_argument('--row-procs', default='1,2,4')
    ap.add_argument('--block-procs', default='1,4')
    ap.add_argument('--trials', type=int, default=5)
    ap.add_argument('--warmups', type=int, default=1)
    ap.add_argument('--launcher', choices=['mpirun', 'srun'], default=os.environ.get('MPI_LAUNCHER', 'mpirun'))
    ap.add_argument('--output', default=str(ROOT / 'results' / 'week3_raw_benchmarks.csv'))
    args = ap.parse_args()
    sizes, rprocs, bprocs = map(parse_ints, (args.sizes, args.row_procs, args.block_procs))
    if args.trials < 1 or args.warmups < 0 or not sizes or not rprocs or not bprocs:
        ap.error('Use positive trials, nonnegative warmups, and nonempty sizes/process counts')
    binary = ROOT / 'week3' / 'week3_matmul'
    if not binary.is_file():
        sys.exit('Binary not found: run bash scripts/build.sh first')
    configurations = []
    for n in sizes:
        for algorithm, processes in [('row', rprocs), ('block', bprocs)]:
            for p in processes:
                if p < 1 or n < 1:
                    ap.error('N and process counts must be positive')
                if algorithm == 'block':
                    from math import isqrt
                    q = isqrt(p)
                    if q*q != p or n % q:
                        print(f'SKIP invalid block configuration n={n}, p={p}', file=sys.stderr)
                        continue
                configurations.append((algorithm, n, p))
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=FIELDS)
        writer.writeheader()
        for algorithm, n, p in configurations:
            for iteration in range(-args.warmups, args.trials):
                trial = iteration + 1
                launcher = [args.launcher, '-np' if args.launcher == 'mpirun' else '-n', str(p)]
                command = launcher + [str(binary), algorithm, str(n)]
                print(f"{algorithm=} {n=} {p=} {'warmup' if iteration < 0 else f'trial={trial}'}", flush=True)
                run = subprocess.run(command, text=True, capture_output=True)
                if run.returncode:
                    print(run.stdout, file=sys.stderr)
                    print(run.stderr, file=sys.stderr)
                    sys.exit(f'FAILED: {" ".join(command)} (exit {run.returncode})')
                metrics = [line for line in run.stdout.splitlines() if line.startswith('METRIC_CSV,')]
                if len(metrics) != 1:
                    sys.exit(f'No unique METRIC_CSV line in output:\n{run.stdout}')
                values = metrics[0].split(',')[1:]
                if len(values) != 6 + 2 * len(PHASES):
                    sys.exit(f'Unexpected number of metric fields: {len(values)}')
                if values[3] != '1':
                    sys.exit(f'Correctness failure for {algorithm=} {n=} {p=}')
                if iteration >= 0:
                    row = dict(zip(FIELDS[2:5] + ['correct', 'sequential_s', 'total_s'] +
                                   [f'max_{s}_s' for s in PHASES] + [f'mean_{s}_s' for s in PHASES], values))
                    row.update(utc_timestamp=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
                               host=platform.node(), trial=trial)
                    writer.writerow(row)
                    fp.flush()
    print(f'Done. Results: {output}')
    print('Summary: python3 scripts/summarize_csv.py --input', output)

if __name__ == '__main__':
    main()
