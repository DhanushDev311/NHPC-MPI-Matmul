#!/usr/bin/env bash
#SBATCH --job-name=nhpc-matmul
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=1
#SBATCH --time=00:30:00
#SBATCH --output=nhpc-%j.log
set -euo pipefail
# Add site-specific account/partition/modules and MPI launch flags if required.
# Submit from project root, after consulting the cluster documentation.
export MPI_LAUNCHER=srun
bash scripts/cluster_final.sh
