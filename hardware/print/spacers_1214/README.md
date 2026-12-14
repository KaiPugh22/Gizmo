# Wing post spacers with more clearance (2026-12-14)

Kai, 2026-12-14: the printed spacers were "very snug" in the cam plates' guide slots, "hard to actually move"; "print
the spacers with like better clearance, so I don't have to like actually file them down."

The cam plates slide 12 mm on these spacers every time the fan folds, so a tight one stalls the fan servo.
- **Change:** the sliding diameter only. Modelled **6.05** (was `SPACER_OD` 6.15 in `cad/wings/wings.py`, which printed
  tight in the 6.4 slots). Expected as printed: about 6.2-6.3, so 0.05-0.1 a side.
- **Why not looser:** the first version of this plate (5.90, in `superseded/od590/`) would have left about 0.17 a side.
  The two posts are only 8 apart along the slide, so each plate could then rock about 2.5 deg and its bolt holes swing
  about 1 mm off the others (`../../cad/wings/docs/assembly/lego/hole_alignment.md`). 0.05-0.1 a side keeps the rock
  to about 0.7-1.4 deg. If one is still tight, sand it until the plate just slides; if a plate rattles, use the old one
  sanded instead.
- **Unchanged:** the lengths (3.45 with its Ø9 foot, 3.9, 3.9, 1.0, 21.55 with its Ø9 foot) and the 3.3 bore.
  The feet stay Ø9: they are the cam plates' lower stop.
- The CAD keeps 6.15 (checks, master); this is a print allowance, like `base_lower_print`'s.

## Print this
- **SD card:** `Wing_spacers_A1_PLA_bbs.gcode.3mf` (also `../card_1210/SPACERS.gcode.3mf`). **40 m 55 s, about 3.3 g PLA**,
  15 spacers: three sets (both wings and a spare set), each upright, foot down.
- **Bambu Studio:** `Wing_spacers_1214_for_Bambu_Studio.3mf`, unsliced.
- `check_plate.py`: OK. Per object: 0.12 layers (lengths come out as drawn), 4 walls, 100 %, Orca 5 mm outer brim.

## After printing
Deburr each bed end, then try every spacer in a cam plate slot: the plate should drop down over it under its own weight.
If they still bind, the slots may be cut small: measure a slot (should be 6.4) before going smaller.

## Rebuild
```bash
CAD=~/.local/share/crown-cad/bin/python
$CAD -I make_spacers.py                      # posed STLs + layout_spacers.json
cd build/c2/print/parts && for n in spacer_3_45 spacer_3_9 spacer_3_9b spacer_1 spacer_21_55; do for k in 1 2 3; do cp -n $n.stl ${n}__$k.stl; done; done; cd -
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $CAD -I build_plate_blockers.py $PWD/spacers.3mf $PWD/layout_spacers.json
mv -n layout.json plate_boxes_spacers.json
./slice.sh spacers
python3 -I ../bambu_repack.py spacers_sliced.3mf Wing_spacers_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Wing_spacers_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```
