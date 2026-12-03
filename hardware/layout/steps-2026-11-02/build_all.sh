#!/bin/bash
# BC-EYE: the whole integrated board, from the owner's saved snapshot to a board ready to route.
#
#   build_all.sh [SNAP_DIR] [HW_DIR] [OUT_DIR]
#
# SNAP_DIR holds the saved board as "EEG 1.kicad_pcb" with its .kicad_pro, .kicad_dru and
# fp-lib-table; build_1.sh refuses anything but the 0ce3078d snapshot. HW_DIR holds the GPIO
# reassignment. Both default to the scratch copies, then to inputs/ beside this script. OUT_DIR
# gets "EEG 1.kicad_pcb", .kicad_pro, .kicad_dru and fp-lib-table, and the steps in OUT_DIR/stage.
#
# Order:
#   1. build_1.sh       netlist, moves, 0402 swap, U12 out and H3 in, U11 fan-out, back
#   2. step_zones.py    split, pours, stitch vias, straps, rules
#   3. build_silk.sh    front silk, dots, DNP flags, silk line widths. After zones: its vias are
#                       obstacles for silk
#   4. step_zones.py    again on the result, so the refill is the last thing done to the board
#
# Works only on copies in OUT_DIR, so s1 and s2 beside it stay as their own steps left them. Never
# opens a KiCad window, never removes anything, and refuses an OUT_DIR in the owner's PCB folder
# (compared as text; that folder is never opened). A rerun overwrites OUT_DIR/stage and the result.
#
# Exit code: 0 fine, 1 built but a silk step left something for a person, anything else stopped.
#
# To audit a build, run DRC on the result, then check_all.py against the snapshot and crown.net.
# compare_builds.py tells whether two builds are the same geometry; ids and item order always differ.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PAR=/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/parallel
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
LIVE=/Users/kai/Documents/SideProjects/Gizmo/PCB

SNAP="${1:-$PAR/placement/snap2}"; [ -d "$SNAP" ] || SNAP="$HERE/inputs/snap2"
HW="${2:-$PAR/bc2/hw}";            [ -d "$HW" ]   || HW="$HERE/inputs/hw"
OUT="${3:-$PAR/bc2/int/out}"

case "$OUT/" in "$LIVE"/*) echo "REFUSED: $OUT is the live PCB folder" >&2; exit 2 ;; esac

# Files under ~/Documents can be evicted to iCloud, and Python then hangs without a word.
if command -v brctl > /dev/null; then
    for f in "$HERE"/*.py "$HERE"/*.sh; do brctl download "$f" 2> /dev/null || true; done
fi

STAGE="$OUT/stage"
RESULT="$OUT/EEG 1.kicad_pcb"
mkdir -p "$STAGE"
quiet() { grep -v 'Debug: Adding\|create wxApp\|GetWidth called'; }

echo "== 1 build_1"
"$HERE/build_1.sh" "$SNAP" "$HW" "$STAGE"

echo "== 2 zones"
"$PY" "$HERE/step_zones.py" "$STAGE/s1.kicad_pcb" --out "$STAGE/s2.kicad_pcb" \
    --rules "$STAGE/rules.kicad_dru" 2>&1 | quiet

echo "== 3 front silk, dots, DNP"
status=0
OVERWRITE=1 "$HERE/build_silk.sh" "$STAGE/s2.kicad_pcb" "$STAGE/s3.kicad_pcb" "$STAGE/hw/parts.csv" || status=$?
[ "$status" -le 1 ] || exit "$status"

echo "== 4 zones again, refill last"
"$PY" "$HERE/step_zones.py" "$STAGE/s3.kicad_pcb" --out "$RESULT" \
    --rules "$STAGE/rules.kicad_dru" 2>&1 | quiet
cp "$SNAP/fp-lib-table" "$OUT/fp-lib-table"

shasum -a 256 "$RESULT" "${RESULT%.kicad_pcb}.kicad_dru"
exit "$status"
