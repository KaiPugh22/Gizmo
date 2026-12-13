# PETG plate 2026-12-13: the wing tubes plus a new pair of forehead arms

Kai: "if you're printing out of PETG anyway, can you print a new set of the forehead electrodes?" So this plate is
`../sleeves_1213` unchanged, plus `pod_forehead_L` and `pod_forehead_R` in their `_petg_dry` shapes (memory: Kai prints
the arms in PETG, as `_petg_dry`).

## Print this

- **SD card:** `PETG_1213_tubes_forehead_A1_PETG_bbs.gcode.3mf` (in the card folder as `../card_1210/PETG_1213B.gcode.3mf`,
  md5 `bc80e493…`; resliced after the review, the G-code differs from the first slice only in its timestamp line, and the
  first copy is in `../card_1210/superseded/PETG_1213.gcode.3mf`). **30 min 6 s with the start (23 min 44 s of printing, 6 min 22 s of it the first layer), 4.23 g
  PETG (3.39 cm³)**, 52 layers up to 4.10.
- **Bambu Studio:** `PETG_1213_for_Bambu_Studio.3mf`. Open it, Slice, Print. It's unsliced for the same reason as
  the tube plate's (Studio 02.05 crashes re-reading our Orca G-code).
- This replaces `TUBES_PETG` on the card: print one or the other, not both. `TUBES_PETG` now sits in
  `../card_1210/superseded/`, so the card-copy loop won't put both on the card.

## What is on it

| part | qty | settings | as sliced |
| --- | --- | --- | --- |
| bearing tube, 4.0 × 3.1 × 2.1 | 8 | as `../sleeves_1213`: Arachne, 0.45 line widths (one bead), elephant foot 0, 5 mm outer brim, no support | 17 layers to 2.10 |
| turntable sleeve, 4.0 × 3.1 × 4.1 | 4 | the same | 33 layers to 4.10 |
| `pod_forehead_L_petg_dry` | 1 | as `../../cad/headband/print/v4_arms_dry_petg_a1` (2026-12-10): 0.20 layers, 5 classic walls, 15 % crosshatch, 3 bottom / 1.0 top, **no brim**, no support | 20 layers to 4.00 |
| `pod_forehead_R_petg_dry` | 1 | the same | 20 layers to 4.00 |

- **Tubes:** the meshes are written by the same code as `../sleeves_1213/make_layout.py`; the STLs are byte-identical
  to that plate's, with the same per-object settings, in the same grid.
- **Arms:** byte copies of `../../cad/headband/stl/pod_forehead_{L,R}_petg_dry.stl` (md5 checked by `make_layout.py`),
  16,384 triangles each. They lie flat as drawn, skin face on the bed, the same pose as on the last arm plate. They
  carry the 2026-12-10 Ø2.0 sewing holes (three per forehead arm).
- **The arms' settings:** the plate runs on `../profiles_a1` (0.12 grip process, `filament_a1_petg`), as the tube
  plate does. Each arm carries the per-object values of the old arm plate's process (`a1_process_arms_nobrim`): layer,
  walls, shells, infill pattern, seam, speeds and the no-brim. The filament profiles are identical (same 245 / 70 °C,
  13 mm³/s, 0.94 flow, fan 30–50 %).
- **What the arms take from the plate, not from their own settings** (Orca applies these keys plate-wide only, so the
  arms' per-object values are ignored; review 2026-12-13):
  - **First layer:** 30 mm/s walls and 50 mm/s bottom surface, the `profiles_a1` grip start (check_plate enforces
    30 or slower), where `ARMS_PETG` ran 20 / 40. The arms' `initial_layer_speed` 20 and `initial_layer_infill_speed`
    40 sit in the project but do nothing.
  - **`slow_down_layers` 3** (0 on `ARMS_PETG`): the arms' second layer (z 0.4) runs its inner wall at 120 mm/s and
    outer wall at 87, against 170 / 183.
  - **Fan:** with only two arms the layers are short, so the PETG profile's layer-time rule runs the fan at its 50 %
    ceiling (M106 S125–S127) from z 0.6 to 4.0, and 90 % (S229) on the bridges at z 2.2. `ARMS_PETG`, with nine parts,
    ran 30 % (S76) up to z 3.0. It comes on at the same layer, z 0.6. Fan can't be set per object; the extra cooling
    may cost a little layer bonding in the springs. So the arms print to the same paths and peak speeds as last time,
    but not with the same first layer or fan.

## Read back from the G-code

- OrcaSlicer 2.4.1. PETG at 245 / 245 °C, bed 70 °C, Textured PEI Plate, flow cap 13 mm³/s, flow ratio 0.94. Machine
  limits M201 X/Y 12000. The old arm plate ran with 6000, the CLI's fallback for STL input; the arms' own outer-wall
  acceleration is 5000 either way.
- **Layers:** the first layer is 0.20 for everything. After that the arms print at 0.20 (z 0.2 … 4.0, 20 layers) and
  the tubes at 0.12 (precise Z: 2.10 and 4.10), interleaved. The tubes' Z list is identical to `sleeves_1213`'s, and
  the arms' to `v4_arms_dry_petg_a1`'s.
- **Arms match their last print:** extrusion per arm 716.6 / 714.4 mm of filament, against 716.9 / 709.6 on
  `v4_arms_dry_petg_a1`. The split is the same too: about 133 outer wall, 384 inner wall and 100 solid infill.
- **Tubes:** one wall bead per tube per layer, centreline r 1.755–1.773, no inner wall or infill (the same as
  `sleeves_1213`). They match `sleeves_1213` except on the layers they share with an arm: there the layer-time
  slowdown no longer applies and the outer wall runs at 90 mm/s instead of 26–30 (bearing tubes at z 0.8 and 1.4;
  sleeves at z 0.8, 1.4, 2.0, 2.6 and 3.2, 77 mm/s at 3.2). That's 4.9 mm³/s, under the 13 cap, and each tube cools
  during the arm's layer. At worst a faint band on those layers; if a bore or wall looks uneven there, use a spare
  (2 + 2).
- **Brims:** 12, one per tube (5 mm outer), none on the arms. No ironing (0 blocks); no support anywhere.
- **Fan:** off for the first three print layers (z 0.2, 0.32, 0.4), then 32–50 % by layer time, and 90 % on the arms'
  internal bridges at z 2.2. Orca also turns it off for the tubes' layer at z 0.56, a quirk of the interleaved layer
  heights; that's harmless on PETG.
- `../profiles_a1/check_plate.py`: OK. It checks G29 levelling (`G29 A1` over the first-layer area), the A1's own
  start, Textured PEI, the 256 × 256 bed, the flow cap 13 and the grip start. Packed by `../bambu_repack.py`: zip tests
  clean, G-code byte-identical, md5 matches.

## Not on this plate

- **The bias pod** (`pod_bias_petg`, Fpz, centre forehead). Kai asked for "a new set of the forehead electrodes"; this
  plate reads that as the AF7 / AF8 pair, because the bias pod was reprinted on 2026-12-11 in
  `v4_undereye_bias_petg_a1`. If he meant all three, add `pod_bias_petg.stl` (byte copy, the arm overrides, no brim) in
  the free space at x > 205 and reslice.

## Hand-finishing

- **Tubes:** as `../sleeves_1213/README.md`, "Hand-finishing": snap the brims off, check the 4.1 bores and the length,
  and tighten the columns snug only.
- **Arms:** as `../../cad/headband/docs/build-guide.md` from section 4. Mark L and R before anything else. There's no
  brim to cut. Then the slot, bolt hole and sewing-hole checks, the scale test, and one warm fold on the 45 mm can.

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I make_layout.py           # tube meshes + arm copies + layout_petg_1213.json
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/petg_1213.3mf $PWD/layout_petg_1213.json
mv -n layout.json plate_boxes_petg_1213.json; ./slice.sh petg_1213
python3 -I ../bambu_repack.py petg_1213_sliced.3mf PETG_1213_tubes_forehead_A1_PETG_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py PETG_1213_tubes_forehead_A1_PETG_bbs.gcode.3mf
~/.local/share/crown-cad/bin/python -I make_studio_project.py
```

Where the tools come from (all copied with `cp -n` from `../sleeves_1213`):

- `slice.sh`, `build_plate_blockers.py`, `project_settings.config` and `studio_settings_base.json` are unchanged,
  apart from one comment line in `slice.sh`.
- `profiles/` are byte copies of `../profiles_a1`.
- `make_layout.py` adds the arm pair and its settings.
- `make_studio_project.py` changes the names, and runs under crown-cad (2026-12-13; it ran under crown-gaze-venv
  before, and the rebuilt project differs from that one only in its random object UUIDs). It also turns the arms' `only_one_wall_top` 0 into Studio's
  `top_one_wall_type` "not apply", and drops four keys Studio 02.05 doesn't have: `staggered_inner_seams`,
  `overhang_reverse`, `overhang_reverse_internal_only` and `slowdown_for_curled_perimeters`.
