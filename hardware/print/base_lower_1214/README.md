# Wing lower base layers (2026-12-14)

Kai, 2026-12-14: "We haven't printed the lower layers. Is that going to be a big issue? Can you now for a quick print?"

The printed lower layer of each wing's base plate, `base_lower_print` and `base_lower_print_L` (design:
`../../cad/wings/README.md`, "Base plate stack", "The printed lower layer"). It goes under the 3.0 aluminium top,
epoxied, and fills the 3.95 between the top and the oak servo cap.

**Why it can't be left out:** the swing servo's tabs are clamped under the base plate, so the servo's height is set
from the plate's underside. Without the 3.95 layer the servo, its spline and the 25T pinion all sit 3.95 higher. The
25T's teeth are 4.0 thick, so it would overlap the sector's 23T by about 0.05 and slip, and the hub would rise out of
the leaf's window.

## Print this
- **SD card:** `Wing_base_lower_A1_PLA_bbs.gcode.3mf` (also `../card_1210/BASE_LOWER.gcode.3mf`). **41 m 54 s with the
  start, 14.76 g PLA**, 20 layers at 0.20, 3.95 tall (precise Z).
- **Bambu Studio:** `Wing_base_lower_1214_for_Bambu_Studio.3mf`, unsliced: open, Slice, Print.
- `check_plate.py`: OK (no ironing, G29, Textured PEI, flow cap 21, grip first layer). No sparse infill in the G-code:
  the parts are all walls and solid infill.

## Settings
`../profiles_a1` 0.20 grip process and PLA grip filament. Per object: 100 % rectilinear, 4 walls, no supports, Orca
5 mm outer brim (it stays out of the holes and the window), and the functional-part wall speed-up (outer wall 150,
acceleration 5000). Parts are the posed STLs from `../wings_parallel_1211` (the same volumes as today's
`cad/wings/stl`: 5114.0 and 6381.6 mm³), flat, 5.8 apart brim to brim.

## Rebuild
```bash
CAD=~/.local/share/crown-cad/bin/python
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $CAD -I build_plate_blockers.py $PWD/base_lower.3mf $PWD/layout_base_lower.json
mv -n layout.json plate_boxes_base_lower.json
./slice.sh base_lower
python3 -I ../bambu_repack.py base_lower_sliced.3mf Wing_base_lower_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Wing_base_lower_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```
Tools copied from `../wing_pla_1213` (builder, Studio project writer) and `../profiles_a1`.
