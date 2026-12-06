#!/bin/bash
# BC-EYE: front silk, alignment dots and DNP flags, on a copy of the board.
#
#   [OVERWRITE=1] build_silk.sh IN.kicad_pcb OUT.kicad_pcb [PARTS.csv]
#
# IN is the board after step_zones.py: its vias are obstacles for silk, so silk placed before the
# zones can land on them. Order matters: dots come after the silk because text is an obstacle for
# them, flags after that, and line widths last, so every silk line placed here gets raised to JLC's
# 0.15 mm. Copies IN and its .kicad_pro and .kicad_dru to OUT, works only on OUT, and
# never touches IN or opens a KiCad window. Prints the silk DRC counts before and after. Refuses
# an OUT that exists unless OVERWRITE=1, because s1 and s2 belong to other steps. Never removes
# anything. Exits non-zero if a step refuses or leaves a problem for a person.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli

IN="$1"; OUT="$2"; PARTS="${3:-$HERE/inputs/hw/parts.csv}"
[ -f "$IN" ] || { echo "REFUSED: no such board: $IN" >&2; exit 2; }
[ ! -e "$OUT" ] || [ "${OVERWRITE:-}" = 1 ] || { echo "REFUSED: $OUT exists. Pick a new name, or OVERWRITE=1" >&2; exit 2; }
BASE="${OUT%.kicad_pcb}"
mkdir -p "$(dirname "$OUT")"
cp "$IN" "$OUT"
for ext in kicad_pro kicad_dru; do cp "${IN%.kicad_pcb}.$ext" "$BASE.$ext"; done
[ -f "$(dirname "$IN")/fp-lib-table" ] && cp "$(dirname "$IN")/fp-lib-table" "$(dirname "$OUT")/" 2>/dev/null

quiet() { grep -v 'Debug: Adding\|create wxApp\|GetWidth called'; }
counts() {
    "$KC" pcb drc --format json --severity-all --all-track-errors -o "$1" "$2" > /dev/null
    python3 - "$1" <<'PY'
import collections, json, sys
d = json.load(open(sys.argv[1]))
c = collections.Counter(v["type"] for v in d["violations"])
silk = {k: v for k, v in sorted(c.items()) if k.startswith("silk")}
print("  silk", silk, "total", sum(silk.values()), "| rest",
      {k: v for k, v in sorted(c.items()) if not k.startswith("silk")},
      "unconnected", len(d.get("unconnected_items", [])))
PY
}

status=0
echo "before:"; counts "$BASE.drc-before.json" "$OUT"
"$PY" "$HERE/step_front_silk.py" "$OUT" --no-backup 2>&1 | quiet; rc=${PIPESTATUS[0]}
[ "$rc" -le 1 ] || exit "$rc"; [ "$rc" -eq 0 ] || status=$rc
"$PY" "$HERE/step_dots.py" "$OUT" --no-backup 2>&1 | quiet | grep -E '"state": "(dot added|no room|mark weak)"|changes|refus|failed'; rc=${PIPESTATUS[0]}
[ "$rc" -le 1 ] || exit "$rc"; [ "$rc" -eq 0 ] || status=$rc
"$PY" "$HERE/step_dnp.py" "$OUT" "$PARTS" --no-backup 2>&1 | quiet; rc=${PIPESTATUS[0]}
[ "$rc" -eq 0 ] || exit "$rc"
# Through a second name, because step_silk_width.py will not write over its own source.
"$PY" "$HERE/step_silk_width.py" "$OUT" --out "$BASE.width.kicad_pcb" 2>&1 | quiet; rc=${PIPESTATUS[0]}
[ "$rc" -eq 0 ] || exit "$rc"
mv -f "$BASE.width.kicad_pcb" "$OUT"
echo "after:"; counts "$BASE.drc-after.json" "$OUT"
shasum -a 256 "$OUT" | cut -c1-12
exit "$status"
