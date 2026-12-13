# Pink stone cradle on its own (2026-12-11)

Kai, 2026-12-11: "can you just send a sliced file of the pink cradle that I can run?"

## Print this

**`Cradle_pink_A1_PLA_bbs.gcode.3mf`**: the pink stone's cradle alone, **36 min, 3.2 g PLA**, 0.12 mm layers (first layer
0.2), textured PEI, no ironing. On the card folder it is `../card_1210/CRADLE_PINK.gcode.3mf` (the same file).
Not yet printed.

- **The part:** `../crown_bits_1209/build/c2/print/parts/cradle_pink.stl`, the lightened pink cradle (21.5k
  triangles, 23.4 x 30.0 x 19.5 mm), checked finite before use. `../stones/stl/cradle_pink.stl` is damaged
  (`../stones/README.md`) and was not used.
- **Settings:** the yellow cradle reprint's, unchanged (`../overnight_1210/README.md`, "Yellow cradle reprint"):
  5 mm outer brim, tree supports under the cup rim that start 5.2 mm out on the first layer so the brim is full
  width, 3 walls, at (105, 100) on the bed.
- **Profile:** the bed-grip one from `../overnight_1211` (first layer 30 mm/s and 225 degC, three slow layers, fan off
  for the first three, bed 65 degC).
- **Packed** by `../bambu_repack.py`, like every A1 file.

Read back from the G-code: one object, 162 layers to z 19.52, no ironing lines, flow cap 21 mm3/s, brim on the first
layer out to r 14.2 round the part's centre (the spigot is r 9.8), support present, everything inside x 90-121, y 81-118.

## Rebuild

```bash
PY=~/.local/share/crown-cad/bin/python
$PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/cradle_pink.3mf $PWD/layout_cradle_pink.json
mv -n layout.json plate_boxes_cradle_pink.json; ./slice.sh cradle_pink process_overnight_0.12_grip filament_pla_grip
python3 -I ../bambu_repack.py cradle_pink_sliced.3mf Cradle_pink_A1_PLA_bbs.gcode.3mf
```
