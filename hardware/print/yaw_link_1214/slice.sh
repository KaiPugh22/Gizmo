#!/bin/bash
# Slice the bolted yaw link plate with OrcaSlicer, headless, in PLA. Usage: ./slice.sh
# profiles/: hardware/print/profiles_a1 (machine, 0.12 grip process, PLA grip small-cool).
set -e
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; P="$D/profiles"; name=yaw_link
work=$(mktemp -d "${TMPDIR:-/tmp}/yawlinkslice.XXXXXX"); mkdir -p "$work/out" "$work/data"
for attempt in 1 2 3; do
  if ( cd "$work" && /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer \
        --datadir "$work/data" --slice 0 --outputdir "$work/out" --export-3mf "${name}_sliced.3mf" \
        --load-settings "$P/machine_a1.json;$P/process_a1_0.12_grip.json" \
        --load-filaments "$P/filament_a1_pla_grip_smallcool.json" \
        --curr-bed-type "Textured PEI Plate" --allow-newer-file --arrange 0 \
        "$D/$name.3mf" >"$work/log" 2>&1 ) && [ -s "$work/out/${name}_sliced.3mf" ]; then
    cp "$work/out/${name}_sliced.3mf" "$D/${name}_sliced.3mf"; echo "$name sliced (attempt $attempt)"; exit 0
  fi
done
echo "$name: FAILED"; tail -5 "$work/log"; exit 1
