#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen OVITO_THREAD_COUNT=1

analyze_case() {
  local radius="$1" work="results/r$1"
  if [[ ! -f "$work/complete.json" ]]; then
    # Finalize a completed LAMMPS run before analysis.
    python simulation/run.py "$radius"
  fi
  python simulation/analyze.py "$radius"
  if [[ -f "$work/tension.lammpstrj" ]]; then
    gzip -n "$work/tension.lammpstrj"
  fi
  gzip -t "$work/tension.lammpstrj.gz"
  test "$(stat -c '%s' "$work/tension.lammpstrj.gz")" -lt 100000000
}
export -f analyze_case
printf '%s\n' 1 3 5 7 | xargs -P 4 -n 1 bash -euo pipefail -c 'analyze_case "$1"' analysis
python simulation/analyze.py summary
python simulation/export.py
python simulation/report.py
if [[ "${1:-}" == "--data-only" ]]; then exit 0; fi
(
  cd report
  xelatex -interaction=nonstopmode -halt-on-error main.tex
  xelatex -interaction=nonstopmode -halt-on-error main.tex
)
