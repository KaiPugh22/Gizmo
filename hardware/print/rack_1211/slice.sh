#!/bin/bash
# Slice a plate with OrcaSlicer, headless. Usage: ./slice.sh <plate> <process-profile-name> <filament-profile-name>
# profiles/ are fully flattened. Per-part brim/support/infill settings live inside the project 3MF.
set -e
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; P="$D/profiles"; name=$1; proc=$2; fil=$3
work=$(mktemp -d "${TMPDIR:-/tmp}/nightslice.XXXXXX"); mkdir -p "$work/out" "$work/data"
for attempt in 1 2 3; do
  if ( cd "$work" && /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer \
        --datadir "$work/data" --slice 0 --outputdir "$work/out" --export-3mf "${name}_sliced.3mf" \
        --load-settings "$P/machine_a1.json;$P/$proc.json" \
        --load-filaments "$P/$fil.json" \
        --curr-bed-type "Textured PEI Plate" --allow-newer-file --arrange 0 \
        "$D/$name.3mf" >"$work/log" 2>&1 ) && [ -s "$work/out/${name}_sliced.3mf" ]; then
    cp "$work/out/${name}_sliced.3mf" "$D/${name}_sliced.3mf"; echo "$name sliced (attempt $attempt)"; exit 0
  fi
done
echo "$name: FAILED"; tail -5 "$work/log"; exit 1
