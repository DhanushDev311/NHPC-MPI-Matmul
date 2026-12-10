#!/usr/bin/env python3
"""Run repeated benchmarks for educational layered matrix multiplication.

Example:
python3 scripts/benchmark_layered.py --sizes 256,512,1024 --trials 5

This is NOT a COSMA benchmark or equivalent-process-count comparison.
"""

import argparse
import csv
import datetime as dt
import os
from pathlib import Path
import statistics
import subprocess
import sys

root = Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--sizes', default='256,512,1024')
ap.add_argument('--configs', default='2x1,2x2',
                help='qxc configurations (e.g. 2x1,2x2)')
ap.add_argument('--trials', type=int, default=5)
ap.add_argument('--warmups', type=int, default=1)
ap.add_argument('--launcher', choices=['mpirun', 'srun'],
                default=os.environ.get('MPI_LAUNCHER', 'mpirun'))
ap.add_argument('--oversubscribe', action='store_true', help='Local Open MPI exploratory runs only')
ap.add_argument('--output',
                default=str(root / 'results' / 'week4' / 'layered_rerun.csv'))

args = ap.parse_args()

sizes = [int(x) for x in args.sizes.split(',')]

configs = []
for part in args.configs.split(','):
    q, c = map(int, part.split('x'))

    if q < 1 or c < 1 or q % c or c > q:
        ap.error('Need 1 <= c <= q and q % c == 0')

    configs.append((q, c))

if not sizes or min(sizes) < 1 or args.trials < 1 or args.warmups < 0:
    ap.error('Invalid sizes/trials/warmups')

binary = root / 'week4' / 'layered_matmul'

if not binary.exists():
    sys.exit('Build first: bash scripts/build.sh')

fields = [
    'utc_timestamp',
    'n',
    'q',
    'layers',
    'processes',
    'trial',
    'correct',
    'sequential_s',
    'mpi_total_s',
    'max_distribution_s',
    'max_panel_broadcasts_s',
    'max_compute_s',
    'max_interlayer_reduce_s',
    'max_collection_s',
    'max_communicator_setup_s'
]

out = Path(args.output)
out.parent.mkdir(parents=True, exist_ok=True)

with out.open('x', newline='') as fp:
    writer = csv.DictWriter(fp, fieldnames=fields)
    writer.writeheader()

    for n in sizes:
        for q, c in configs:

            if n % q:
                print(f'SKIP n={n}, q={q}: n not divisible by q')
                continue

            p = q * q * c

            for trial in range(-args.warmups, args.trials):

                # MPI launcher with oversubscription support
                if args.launcher == 'mpirun':
                    command = [
                        'mpirun',
                        *(['--oversubscribe'] if args.oversubscribe else []),
                        '-np',
                        str(p),
                        str(binary),
                        str(n),
                        str(q),
                        str(c)
                    ]
                else:
                    command = [
                        'srun',
                        '-n',
                        str(p),
                        str(binary),
                        str(n),
                        str(q),
                        str(c)
                    ]

                status = 'warmup' if trial < 0 else f'trial={trial + 1}'

                print(
                    f'n={n} q={q} layers={c} p={p} {status}',
                    flush=True
                )

                proc = subprocess.run(
                    command,
                    capture_output=True,
                    text=True
                )

                if proc.returncode != 0:
                    print(proc.stdout, file=sys.stderr)
                    print(proc.stderr, file=sys.stderr)
                    sys.exit(f'FAILED: {command}')

                lines = [
                    line for line in proc.stdout.splitlines()
                    if line.startswith('LAYERED_CSV,')
                ]

                if len(lines) != 1:
                    sys.exit(f'Missing unique LAYERED_CSV:\n{proc.stdout}')

                fields_data = lines[0].split(',')[1:]

                if len(fields_data) != 13:
                    sys.exit(
                        f'Unexpected field count: {len(fields_data)}'
                    )

                if fields_data[4] != '1':
                    sys.exit('Correctness failed')

                if trial >= 0:
                    row = dict(
                        zip(
                            fields[1:5] + fields[6:],
                            fields_data[:4] + fields_data[4:]
                        )
                    )

                    row['utc_timestamp'] = (
                        dt.datetime.now(dt.timezone.utc)
                        .isoformat(timespec='seconds')
                    )
                    row['trial'] = trial + 1

                    writer.writerow(row)
                    fp.flush()

print('Saved', out)

with out.open(newline='') as fp:
    rows = list(csv.DictReader(fp))

for n in sizes:
    for q, c in configs:
        cases = [
            float(r['mpi_total_s'])
            for r in rows
            if int(r['n']) == n
            and int(r['q']) == q
            and int(r['layers']) == c
        ]

        if cases:
            print(
                f'n={n} q={q} layers={c} p={q*q*c}: '
                f'median MPI={statistics.median(cases):.6f}s'
            )

print(
    'Caution: qxc configurations may use different process counts; '
    'do not describe differences as direct algorithm speedups at fixed P.'
)

print(
    'Caution: oversubscribed local runs may distort timing. '
    'Use allocated compute resources for final performance results.'
)
