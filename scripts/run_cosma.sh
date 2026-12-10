#!/usr/bin/env bash
# Optional genuine upstream experiment. Run inside authorized compute allocation.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${COSMA_BIN:?Set COSMA_BIN to the absolute path of the upstream pxgemm_miniapp (ScaLAPACK enabled)}"
: "${COSMA_SOURCE:?Set COSMA_SOURCE to the upstream git checkout}"
[[ -x "$COSMA_BIN" ]] || { echo 'COSMA_BIN not executable' >&2; exit 2; }
launcher=${MPI_LAUNCHER:-mpirun}
case "$launcher" in mpirun) flag=-np;; srun) flag=-n;; *) exit 2;; esac
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
export COSMA_MIN_LOCAL_DIMENSION=200
out="results/paper/run_$(date -u +%Y%m%dT%H%M%SZ)"; mkdir "$out"
git -C "$COSMA_SOURCE" rev-parse HEAD > "$out/revision.txt"
git -C "$COSMA_SOURCE" status --short > "$out/git_status.txt"
{ date -u; hostname; uname -a; "$launcher" --version; env | grep -E '^(COSMA_|OMP_NUM_THREADS|MKL_NUM_THREADS|OPENBLAS_NUM_THREADS|SLURM_)' || true; } > "$out/environment.txt" 2>&1
"$launcher" "$flag" 4 "$COSMA_BIN" --help > "$out/help.txt" 2>&1
# Both upstream algorithms on the same ScaLAPACK layout, same P, same shape, same threads.
for shape in '1024 1024 1024' '2048 512 1024' '512 2048 1024'; do
  read -r m n k <<< "$shape"
  cmd=("$launcher" "$flag" 4 "$COSMA_BIN" -m "$m" -n "$n" -k "$k" --block_a=128,128 --block_b=128,128 --block_c=128,128 --p_grid=2,2 --transpose=NN --type=double --algorithm=both --test -r 5)
  printf '%q ' "${cmd[@]}" >> "$out/commands.txt"; printf '\n' >> "$out/commands.txt"
  "${cmd[@]}" 2>&1 | tee "$out/${m}x${n}x${k}.log"
done
printf 'Logs saved in %s; inspect upstream correctness and timings before reporting.\n' "$out"
