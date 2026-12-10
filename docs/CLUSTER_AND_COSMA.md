# Reproducing the completed course-cluster and official-library experiments

The student has already completed both benchmark jobs. These commands are for reproducibility, not required for submission. Use only authorized course resources and never benchmark on the login node.

## Custom code
See CLUSTER_VERIFIED_RESULTS.md and the preserved `scripts/nhpc_cluster_compat.py` and `scripts/pbs_final_no_python.pbs`. The PBS script is the exact job runner for 35244; it assumes the course-specific personal project path. Apply the compatibility script to a copy before building on the old cluster toolchain, as described in the earlier evidence. Do not overwrite raw results.

## Official code — exact release and patch
Upstream: https://github.com/eth-cscs/COSMA ; reference https://arxiv.org/abs/1908.09606. Clone to a permitted personal workspace on the course cluster, not over the existing successful checkout. Use the saved commit and submodule manifest to verify the exact revisions. The existing job assumes `/home/student4/BT2024155/COSMA_v2.5.1`; adapt this path for a fresh checkout or a different authorized user. No credentials are included.

On the course cluster with the existing site modules and Intel MPI/MKL environment active, in a fresh checkout:
```bash
git clone --branch v2.5.1 --recursive https://github.com/eth-cscs/COSMA.git COSMA_v2.5.1
cd COSMA_v2.5.1
git rev-parse HEAD
git submodule status --recursive
source /opt/rh/devtoolset-9/enable
module load cmake-3.19.4
export I_MPI_CC="$(command -v gcc)"
export I_MPI_CXX="$(command -v g++)"
export MKLROOT=/opt/apps/intel/compilers_and_libraries_2018.2.199/linux/mkl
# Replace this path with the absolute path to the archived source_patch.diff
# Apply once to the matching unmodified checkout only.
git apply --check /absolute/path/to/source_patch.diff
git apply /absolute/path/to/source_patch.diff
cmake -S . -B build_gcc9 \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER="$(command -v gcc)" \
  -DCMAKE_CXX_COMPILER="$(command -v g++)" \
  -DMPI_C_COMPILER="$(command -v mpicc)" \
  -DMPI_CXX_COMPILER="$(command -v mpicxx)" \
  -DMKL_ROOT="$MKLROOT" \
  -DCOSMA_BLAS=MKL -DCOSMA_SCALAPACK=MKL -DSCALAPACK_BLAS=MKL \
  -DCOSMA_WITH_TESTS=OFF -DCOSMA_WITH_APPS=ON \
  -DCOSMA_WITH_BENCHMARKS=OFF -DCOSMA_WITH_PROFILING=OFF
cmake --build build_gcc9 --target cosma_miniapp pxgemm_miniapp --parallel 2
```
Build only if login-node compilation is permitted. The exact original run built first and then applied the patch/rebuilt; applying before build yields the intended source state. Check that both `--help` startup tests work, and use `ldd` to inspect dynamic dependencies. Copy/adapt `results/paper/final_35247/pbs_cosma_final.pbs` into the COSMA workspace. It sets the environment and runs correctness checks and all eight comparisons inside a PBS allocation. On this site `qsub pbs_cosma_final.pbs` uses the authorized course wrapper. Preserve stdout/stderr and fresh CSVs; do not reuse old results as new measurements. No Python dependency on compute node. The successful log is already included. `scripts/run_cosma.sh` and the generic Slurm example are earlier alternative workflows, not the procedure used for 35247.

Refer to OFFICIAL_COSMA_RESULTS.md for the full scope, limitations and verified findings. The upstream checkout itself is not bundled, and the saved original executables are pre-patch evidence only.
