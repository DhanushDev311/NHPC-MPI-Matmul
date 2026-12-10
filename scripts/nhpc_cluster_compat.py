#!/usr/bin/env python3
"""Apply Python 3.6 and configurable Intel MPI wrapper compatibility to the verified NHPC project.
Run from the NHPC_MPI_Final project directory. No system changes or benchmark execution.
"""
from pathlib import Path
import sys

root = Path.cwd()
if not (root / 'week5' / 'grid_matmul.cpp').is_file():
    sys.exit('Run from the NHPC_MPI_Final directory.')

changes = {
    'scripts/build.sh': [
        ('mpic++ -O2 -std=c++17', '"${MPI_CXX:-mpic++}" -O2 -std="${CXX_STD:-c++17}"'),
    ],
    'scripts/cluster_final.sh': [
        ('mpic++ --version;', '"${MPI_CXX:-mpic++}" --version;'),
    ],
    'scripts/benchmark_csv.py': [
        ('from math import isqrt\n                    q = isqrt(p)', 'from math import sqrt\n                    q = int(sqrt(p))'),
        ('{algorithm=} {n=} {p=}', 'algorithm={algorithm} n={n} p={p}'),
        ('text=True, capture_output=True', 'universal_newlines=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE'),
    ],
    'scripts/benchmark_grid.py': [
        ('text=True,capture_output=True', 'universal_newlines=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE'),
    ],
    'scripts/benchmark_layered.py': [
        ('capture_output=True,\n                    text=True', 'stdout=subprocess.PIPE,\n                    stderr=subprocess.PIPE,\n                    universal_newlines=True'),
    ],
}
# Prepare all changes before writing any files; accept repeat invocations.
updates = []
for name, replacements in changes.items():
    path = root / name
    old_text = path.read_text(encoding='utf-8')
    new_text = old_text
    for old, new in replacements:
        if old in new_text:
            new_text = new_text.replace(old, new)
        elif new not in new_text:
            sys.exit('Unexpected script contents in {}. No changes applied.'.format(name))
    if name.endswith('.py'):
        compile(new_text, name, 'exec')
    updates.append((path, old_text, new_text))
for path, old, new in updates:
    if old != new:
        backup = path.with_name(path.name + '.pre_cluster')
        if not backup.exists():
            backup.write_text(old, encoding='utf-8')
        path.write_text(new, encoding='utf-8')
        print('Updated:', path.relative_to(root))
    else:
        print('Already compatible:', path.relative_to(root))
print('Done. Source algorithms and existing results were not changed.')
