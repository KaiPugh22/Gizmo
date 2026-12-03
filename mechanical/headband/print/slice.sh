#!/bin/bash
# Slice a plate with OrcaSlicer.
#
# BambuStudio's headless CLI segfaults on EVERY slice on this machine, and
# the bambu-printer MCP cannot work round it - see README.md, "Slicing".
#
# The profiles in print/profiles/ are PRE-FLATTENED. The CLI does not resolve
# `inherits`: hand it a stock Bambu leaf and it silently takes its own
# defaults for every key the leaf does not state, including
# filament_max_volumetric_speed 2 instead of 21, which is a flow cap that
# made these plates run 2.5-3.6x too long. Do not substitute stock profiles.
#
#   ./slice.sh <plate-name> <process> <pla|petg> <clones|""> <stl> [stl...]
#
# <process> is a1_process_band (12 mm brim, for the tall thin band) or
# a1_process_flat (5 mm brim). <clones> is a comma list, one count per STL,
# e.g. "1,1,1,1,1,1,1,8"; leave "" for one of each.
#
#   ./slice.sh band_v3_long_pla_a1  a1_process_band pla "" band_v3_long.stl
#   ./slice.sh clips_x8_pla_a1      a1_process_flat pla "8" cable_clip.stl
#
# Output lands in print/<plate-name>.{3mf,gcode}. The 3MF opens in
# BambuStudio because the process profiles pin bridge_line_width to "0".
set -e
HB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
P="$HB/print/profiles"
name=$1; process=$2; filament=$3; clones=$4; shift 4
work=$(mktemp -d "${TMPDIR:-/tmp}/slice.XXXXXX")
mkdir -p "$work/out" "$work/data"
models=(); for s in "$@"; do models+=("$HB/stl/$s"); done
args=(--slice 0 --datadir "$work/data" --outputdir "$work/out"
      --export-3mf "$name.3mf"
      --load-settings "$P/a1_machine.json;$P/$process.json"
      --load-filaments "$P/a1_filament_$filament.json"
      --curr-bed-type "Textured PEI Plate" --arrange 1 --ensure-on-bed
      --allow-newer-file)
[ -n "$clones" ] && args+=(--clone-objects "$clones")
# The CLI intermittently fails to arrange and then reports only "Project
# export ... failed", exit 253/254 - the same arguments succeed on a retry.
# Seen with 9+ models; it is not a space problem (a set that failed five
# times running had succeeded minutes earlier, unchanged).
ok=0
for attempt in 1 2 3 4 5; do
  if ( cd "$work" && /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer \
         "${args[@]}" "${models[@]}" >"$work/log" 2>&1 ) \
     && [ -s "$work/out/plate_1.gcode" ]; then
    ok=$attempt; break
  fi
  rm -rf "$work/out"; mkdir -p "$work/out"
done
if [ "$ok" = 0 ]; then
  echo "$name: FAILED after 5 attempts" >&2
  tail -5 "$work/log" >&2
  exit 1
fi
[ "$ok" -gt 1 ] && echo "($name needed $ok attempts)"
cp "$work/out/$name.3mf"     "$HB/print/$name.3mf"
cp "$work/out/plate_1.gcode" "$HB/print/$name.gcode"
g="$HB/print/$name.gcode"
echo "$name: $(grep -oE 'total estimated time: [^;]*' "$g" | head -1), \
$(grep -oE '^; filament used \[cm3\] = .*' "$g" | awk '{print $NF}') cm3, \
flow $(grep -E '^; filament_max_volumetric_speed' "$g" | awk '{print $NF}'), \
$(grep -c '^; FEATURE: Brim' "$g") brim, \
$(grep -c 'FEATURE: Support' "$g") support"
