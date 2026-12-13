#!/bin/bash
# Slice this PETG plate with OrcaSlicer, headless. Usage: ./slice.sh <plate>   (copied from ../click_pins_1211, name added)
# profiles/: the wings' flattened A1 machine and 0.12 process, and the headband's PETG filament (README.md).
set -e
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; P="$D/profiles"; name=$1
work=$(mktemp -d "${TMPDIR:-/tmp}/petgslice.XXXXXX"); mkdir -p "$work/out" "$work/data"
for attempt in 1 2 3; do
  if ( cd "$work" && /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer \
        --datadir "$work/data" --slice 0 --outputdir "$work/out" --export-3mf "${name}_sliced.3mf" \
        --load-settings "$P/machine_a1.json;$P/process_wings_0.12.json" \
        --load-filaments "$P/filament_petg.json" \
        --curr-bed-type "Textured PEI Plate" --allow-newer-file --arrange 0 \
        "$D/$name.3mf" >"$work/log" 2>&1 ) && [ -s "$work/out/${name}_sliced.3mf" ]; then
    cp "$work/out/${name}_sliced.3mf" "$D/${name}_sliced.3mf"; echo "$name sliced (attempt $attempt)"; exit 0
  fi
done
echo "$name: FAILED"; tail -5 "$work/log"; exit 1
