#!/bin/bash
# BC-EYE, first half of the integrated board: netlist, moves, 0402 swap, U12 out and H3 in,
# U11 fan-out, back.
#
#   build_1.sh [SNAP_DIR] [HW_DIR] [OUT_DIR]
#
# SNAP_DIR holds the owner's saved board as "EEG 1.kicad_pcb" with its .kicad_pro, .kicad_dru
# and fp-lib-table. HW_DIR holds the GPIO reassignment (netlist.txt, parts.csv and the pipeline).
# Both default to the scratch copies, then to inputs/ beside this script. Works on copies in
# OUT_DIR, writes s1.kicad_pcb, .kicad_pro and .kicad_dru there, and never touches the live
# board or opens a KiCad window. Repeatable: overwrites, never removes.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PAR=/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/dd442bbe-c033-4546-9ae5-6013be786a78/scratchpad/parallel
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
VENV="$HOME/.local/share/crown-venv/bin/python"

SNAP="${1:-$PAR/placement/snap2}"; [ -d "$SNAP" ] || SNAP="$HERE/inputs/snap2"
HW="${2:-$PAR/bc2/hw}";            [ -d "$HW" ]   || HW="$HERE/inputs/hw"
INT="${3:-$PAR/bc2/int}"
WORK="$INT/work"

mkdir -p "$INT" "$WORK" "$INT/drc"
SHA="$(shasum -a 256 "$SNAP/EEG 1.kicad_pcb" | cut -c1-8)"
[ "$SHA" = 0ce3078d ] || { echo "REFUSED: $SNAP is not the 0ce3078d snapshot ($SHA)" >&2; exit 2; }

# 1. Merged netlist: the GPIO reassignment, the four part changes, and U12 out with H3 in.
mkdir -p "$INT/hw"
cp -R "$HW/." "$INT/hw/"
python3 "$HERE/apply_parts.py" "$INT/hw"
python3 "$HERE/apply_no_flash_hw.py" "$INT/hw"
(
    cd "$INT/hw"
    "$VENV" netlist_parse.py netlist.txt -o . > "$WORK/parse1.log"
    "$VENV" kicad_pinmap.py --netlist netlist.json -o pinmap.json > "$WORK/pinmap.log"
    "$VENV" netlist_parse.py netlist.txt -o . --pinmap pinmap.json > "$WORK/parse2.log"
    "$VENV" netlist_check.py | tee "$WORK/check.log" | tail -1
)
echo "crown.net diff from $HW:"
diff "$HW/crown.net" "$INT/hw/crown.net" | grep '^>' | sed 's/^> *//' || true

# Working set. Rules start from the snapshot with hole clearance 0.2, as base.kicad_dru does.
cp "$SNAP/EEG 1.kicad_pcb" "$WORK/0_snap.kicad_pcb"
cp "$SNAP/fp-lib-table" "$WORK/fp-lib-table"
for s in 0_snap 1_moves 2_parts 2b_no_flash 3_vias 4_back; do cp "$SNAP/EEG 1.kicad_pro" "$WORK/$s.kicad_pro"; done
sed 's/(constraint hole_clearance (min 0\.175mm))/(constraint hole_clearance (min 0.2mm))/' \
    "$SNAP/EEG 1.kicad_dru" > "$WORK/1_moves.kicad_dru"
for s in 2_parts 2b_no_flash 3_vias 4_back; do cp "$WORK/1_moves.kicad_dru" "$WORK/$s.kicad_dru"; done
cp "$SNAP/EEG 1.kicad_dru" "$WORK/0_snap.kicad_dru"

quiet() { grep -v 'Debug: Adding\|create wxApp'; }

# 2. Moves.
"$PY" "$HERE/apply_moves.py" "$WORK/0_snap.kicad_pcb" --j6-west --out "$WORK/1_moves.kicad_pcb" --no-backup 2>&1 | quiet | tail -2

# 3. R76/R77 to 0402, new values on the four parts.
"$PY" "$HERE/apply_power_parts.py" "$WORK/1_moves.kicad_pcb" --out "$WORK/2_parts.kicad_pcb" 2>&1 | quiet

# 3b. U12 and R81 off, H3 on. After apply_moves, which guards on U12; before apply_vias, which
# checks the board against the new crown.net.
"$PY" "$HERE/apply_no_flash.py" "$WORK/2_parts.kicad_pcb" --out "$WORK/2b_no_flash.kicad_pcb" 2>&1 | quiet

# 4. U11 fan-out on the merged netlist.
cp "$WORK/2b_no_flash.kicad_pcb" "$WORK/3_vias.kicad_pcb"
"$PY" "$HERE/apply_vias.py" "$WORK/3_vias.kicad_pcb" --set-nets "$INT/hw/crown.net" --no-backup 2>&1 | quiet | tail -3

# 5. Back: test pad row and labels.
cp "$WORK/3_vias.kicad_pcb" "$WORK/4_back.kicad_pcb"
"$PY" "$HERE/apply_back.py" "$WORK/4_back.kicad_pcb" --no-backup 2>&1 | quiet | grep -v "^  " | tail -5

# Result.
cp "$WORK/4_back.kicad_pcb" "$INT/s1.kicad_pcb"
cp "$SNAP/EEG 1.kicad_pro"  "$INT/s1.kicad_pro"
cp "$WORK/4_back.kicad_dru" "$INT/s1.kicad_dru"
cp "$SNAP/fp-lib-table"     "$INT/fp-lib-table"

"$KC" pcb drc --format json --severity-all --all-track-errors -o "$INT/drc/before.json" "$WORK/0_snap.kicad_pcb" | tail -1
"$KC" pcb drc --format json --severity-all --all-track-errors -o "$INT/drc/after.json" "$INT/s1.kicad_pcb" | tail -1
"$PY" "$HERE/report_1.py" "$INT/s1.kicad_pcb" "$INT/hw/crown.net" "$INT/drc/before.json" "$INT/drc/after.json" 2>&1 | quiet
shasum -a 256 "$INT/s1.kicad_pcb" | cut -c1-12
