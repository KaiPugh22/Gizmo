# Wing PLA plate: swing pinions + wing blocks (2026-12-13)

Kai, 2026-12-13: "the back caps of the wing spread servo? Add that to the print plate as well" / "the oak back, but I
have it so it's printable instead".

One PLA plate that carries everything on `../pinion_hub_1213` plus the two printed wing blocks prepared in
`../wing_block_print_1213`. Nothing's geometry changed: the STLs in `build/c2/print/parts` are byte copies of those
two folders' posed parts.

## Print this

- **SD card:** `Wing_pla_1213_A1_PLA_bbs.gcode.3mf` (in the card folder as `../card_1210/WING_PLA.gcode.3mf`,
  md5 `fb8a2ac7…`, matches).
  **2 h 20 m 36 s with the start (2 h 14 m 22 s of printing), 33.73 g PLA** (26.77 cm³, 11.13 m), 205 G-code
  layers, 20.0 tall.
  Separately the two plates were 1 h 07 m 37 s + 1 h 19 m 43 s and 11.25 g + 22.54 g, so sharing the plate saves
  about 7 minutes.
- **Bambu Studio:** `Wing_pla_1213_for_Bambu_Studio.3mf`, unsliced: open, Slice, Print. Studio 02.05 crashes when it
  re-reads our Orca G-code (`../lids_1210/README.md`), so it slices this itself.
- `PINION_HUB` on the card is the pinions alone. Print one or the other, not both: this plate has the same four
  pinions.

## What is on it

| object | what | qty | settings (per object) |
| --- | --- | --- | --- |
| `pinion24_R_1`, `pinion24_R_2` | the right wing's 25T swing pinion (bigger hub), and a spare | 2 | 0.12 layers, 100 % rectilinear, 5 walls, no supports, `no_brim` |
| `pinion24_L_1`, `pinion24_L_2` | the left wing's, and a spare | 2 | as above |
| `pinion24_*_ring` | each pinion's modelled 5 mm ring, one 0.2 layer, its own object | 4 | `no_brim`, no supports |
| `block_R` | the right wing block (the spread servo's "back cap" part), PLA instead of oak | 1 | 0.20 layers, 4 walls, 40 % gyroid, Orca 5 mm outer brim, normal supports with 7 blockers, seam back, no ironing |
| `block_L` | the left wing block | 1 | as above |

- **Pinions:** pose, rings, positions and strength settings are `../pinion_hub_1213`'s, unchanged (its README:
  gear face down, ring as its own object at gap 0, 100 % and 5 walls because one snapped).
- **Blocks:** pose, blockers and every per-object key are `../wing_block_print_1213/wing_block_parts.json`'s `ovr`,
  unchanged (front face on the bed, back cap up; supports only in the servo pocket). The reading that the "back cap"
  is the wing block, and its open questions, are in that README ("Reading", "Open questions").
- **Layout** (`make_layout.py`): the pinions' 2 x 2 grid on the left, exactly as on the pinion plate, and the two
  blocks in a column on the right, long side along x. 5 mm between rings and brims. With rings and brims the plate
  is 152.3 x 92.0, centred on the bed.
- **No block spares.** The default was one each, spares only if the time stayed reasonable. A scratch slice with a
  spare of each block came out at **3 h 27 m 11 s and 56.20 g** (+1 h 07 m, +22.5 g). The block is a new part
  whose fit is untested, and it is still open whether it is the part Kai means, so the spares wait for the first
  pair. `make_layout.py --spares` writes `layout_wing_pla_spares.json` (it needs `block_R_2.stl` and `block_L_2.stl`
  copies in the parts folder).

## Process: 0.20 grip, the pinions at 0.12 per object

The plate's process is `process_a1_0.20_grip` (functional), and each pinion carries `layer_height` 0.12 as a
per-object override. That is the pattern `../profiles_a1/README.md` gives for functional PLA plates ("keep at 0.12,
by per-object override").
- **Why not 0.12 for all:** the blocks were tested at 0.20. At 0.12 the two 20 mm blocks would take 166 layers
  instead of 100, a large part of the plate's time, for no gain on a part that is all clearance holes and pilots.
- **Why the pinions still get 0.12:** their spline socket should print exactly as on the pinion that fitted, which
  is why the pinion plate used 0.12.
- **The pinions print the same as on the pinion plate.** The two processes differ only in layer height, the
  support Z gaps and the bottom shells (3 layers + 0.6 mm vs 5 layers). The pinions have no supports, and at 0.12,
  0.6 mm is 5 layers. Read back: each pinion has 64 layers from 0.20 to 7.80 (first 0.20, then 0.12; the one 0.128
  step is precise Z), and its extrusion per feature is identical to the pinion plate's to 0.1 mm of filament
  (4795 mm for pinions and rings on both plates).

## Read back from the G-code

- `../profiles_a1/check_plate.py`: OK. No ironing (0 blocks), G29 levelling, the A1's own start, Textured PEI,
  256 x 256, flow cap 21.
- Settings in the G-code: `print_settings_id` "A1 0.20 grip (functional)", layer 0.2, first layer 0.2,
  `curr_bed_type` Textured PEI Plate, `ironing_type` no ironing, `brim_type` outer_only 5, the grip start (225 °C
  first layer then 220, bed 65, fan off for 3 layers, first layer at 30 mm/s), precise Z on, elephant foot 0.075,
  21 mm³/s.
- Per object (`tools/read_back.py`, arcs followed):
  - blocks: 100 layers each, 0.20 to 20.00 at 0.20;
  - pinions: 64 layers each, as above; rings one layer at 0.20;
  - **support only inside the two servo pockets** (100 % of the support and interface paths inside each pocket's
    13.2 x 23.8 mouth), from the bed to 15.80, under the bridged ceiling at 16.2 (0.2 gap). No support in any hole
    or the follower-head groove, none on the pinions;
  - the Orca brim only round the blocks (x 138.7–206.0, y 85.2–175.8 path centres), clear of the pinion rings by
    5.4 mm; no skirt;
  - layer 1, ring to teeth: **0.147** edge to edge on all four pinions, as on the pinion plate.
- **One difference from the blocks' test slice:** the support inside the pockets prints at about 0.28 layers (57 of
  them), not 0.20. With two layer heights on one plate, Orca's `independent_support_layer_height` (on in the A1
  profile) gives the support its own layer heights. It is a print-wide setting: a per-object override was tried in
  scratch and ignored. The top gap under the pocket ceiling is still 0.2, and the support still pulls out through
  the pocket's mouth.
- Packed by `../bambu_repack.py`: zip tests clean, G-code byte-identical, md5 matches. On the card folder by
  `cp -n`.

## What Kai checks after printing

- **Pinions:** `../pinion_hub_1213/README.md`, "What Kai checks after printing" (snap the rings off, try each hub
  in the leaf's 12.4 window, press onto the spline, horn screw, turn the wing through its swing).
- **Blocks:** `../wing_block_print_1213/README.md`, "Hand work": snap the brim off, deburr the bed face and the
  pocket mouth, pull the support out of the pocket, 1.6 drill down both tab pilots to 6.0, check an M3 passes all
  four holes, trim the first-layer lip at the arm countersinks, and check the servo's tabs sit flat (the bridged
  pocket floor may sag up to 0.3).

## Rebuild

```bash
CAD=~/.local/share/crown-cad/bin/python
$CAD -I make_layout.py                       # layout_wing_pla.json: pinion grid + block column, settings, blockers
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $CAD -I build_plate_blockers.py $PWD/wing_pla.3mf $PWD/layout_wing_pla.json
mv -n layout.json plate_boxes_wing_pla.json  # the builder writes layout.json beside its output: keep it apart
./slice.sh wing_pla
python3 -I ../bambu_repack.py wing_pla_sliced.3mf Wing_pla_1213_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Wing_pla_1213_A1_PLA_bbs.gcode.3mf
$CAD -I tools/read_back.py Wing_pla_1213_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```

Where things come from:
- `build/c2/print/parts`: `pinion24_*` from `../pinion_hub_1213/build/c2/print/parts`, `block_R`/`block_L` from
  `../wing_block_print_1213/parts` (md5s as in `wing_block_parts.json`). Every part is under 30k triangles
  (12516, 7744, 6784).
- `build_plate_blockers.py`, `project_settings.config`, `studio_settings_base.json`: byte copies from
  `../pinion_hub_1213`. The builder names the blockers "blocker 1..7" in the order of `wing_block_parts.json`'s
  `blocker_names` (tab pilots, column holes, arm holes, groove).
- `slice.sh`, `make_studio_project.py`: from `../pinion_hub_1213`, switched to the 0.20 grip process and this
  plate's names.
- `profiles/`: byte copies of `../profiles_a1` (`machine_a1`, `process_a1_0.20_grip`, `filament_a1_pla_grip`).
