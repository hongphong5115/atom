#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source /workspace/materials-tools/activate.sh
python -m pip install matplotlib==3.11.2 openpyxl==3.1.5
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen OVITO_THREAD_COUNT=1

# Create the reference FCC lattice when it is missing.
if [[ ! -f simulation/nickel.lmp ]]; then
    atomsk --create fcc 3.520 Ni -duplicate 16 16 16 simulation/nickel.lmp
fi

# run.py reuses cases with complete.json. Move a result directory to rerun that case.
printf '%s\n' 1 3 5 7 | xargs -P 4 -n 1 python simulation/run.py

# Analyze and compress trajectories before preparing GUI views.
bash simulation/finish.sh --data-only
python simulation/gui_views.py results/ovito-views
blender -b -t 4 --python-exit-code 1 --python simulation/render_views.py -- results/ovito-views report/figures/ovito-render

# Build the front matter and cross-references from the generated results.
(cd report && for pass in 1 2 3; do
    xelatex -halt-on-error -interaction=nonstopmode main.tex
done)

# Equivalent direct LAMMPS command for an independent run of r=1.
# out_dir=$(mktemp -d)
# lmp -in simulation/in.cuni -var case r1 -var out "$out_dir" -log "$out_dir/balance.log"
