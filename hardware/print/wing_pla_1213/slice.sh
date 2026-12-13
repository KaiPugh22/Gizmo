#!/bin/bash
# Slice this PLA plate with OrcaSlicer, headless. Usage: ./slice.sh <plate>   (from ../pinion_hub_1213/slice.sh)
# profiles/: the A1 set from ../profiles_a1 (machine, 0.20 grip process, PLA grip filament), byte copies; the pinions
# keep 0.12 by per-object layer_height in layout_wing_pla.json (README.md, "Process").
set -e
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; P="$D/profiles"; name=$1
work=$(mktemp -d "${TMPDIR:-/tmp}/wingplaslice.XXXXXX"); mkdir -p "$work/out" "$work/data"
for attempt in 1 2 3; do
  if ( cd "$work" && /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer \
        --datadir "$work/data" --slice 0 --outputdir "$work/out" --export-3mf "${name}_sliced.3mf" \
        --load-settings "$P/machine_a1.json;$P/process_a1_0.20_grip.json" \
        --load-filaments "$P/filament_a1_pla_grip.json" \
        --curr-bed-type "Textured PEI Plate" --allow-newer-file --arrange 0 \
        "$D/$name.3mf" >"$work/log" 2>&1 ) && [ -s "$work/out/${name}_sliced.3mf" ]; then
    cp "$work/out/${name}_sliced.3mf" "$D/${name}_sliced.3mf"; echo "$name sliced (attempt $attempt)"; exit 0
  fi
done
echo "$name: FAILED"; tail -5 "$work/log"; exit 1
