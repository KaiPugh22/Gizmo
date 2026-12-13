# Review, 2026-12-13: the wing PLA plate (pinions + wing blocks)

I tried to show that `Wing_pla_1213_A1_PLA_bbs.gcode.3mf` is wrong or won't print. I couldn't. Every object is
there, with the current meshes and the right settings, and the G-code does what the README says. The findings
below are wording and notes only; none needs a re-slice. I edited nothing except this file. My scripts and unzipped
copies are in the session scratchpad, not in the repo.

## What I checked, and how

**Files and copies**
- `Wing_pla_1213_A1_PLA_bbs.gcode.3mf` and `../card_1210/WING_PLA.gcode.3mf`: md5 `fb8a2ac7…` on both.
  `PINION_HUB` on the card is still the pinion plate's file (md5 `5e76f479…`, the same as `../pinion_hub_1213`).
- `profiles/`: all three files are byte-identical to `../profiles_a1` (`cmp`).
- `build_plate_blockers.py`, `project_settings.config`, `studio_settings_base.json`: byte-identical to
  `../pinion_hub_1213`. `slice.sh` and `make_studio_project.py` differ from it only in names and the switch from the
  0.12 to the 0.20 process.
- There's no stray `layout.json` in the folder.

**Meshes: correct and current**
- The STLs in `build/c2/print/parts` have the same md5 as their sources: `../pinion_hub_1213/build/c2/print/parts`
  (pinions, rings) and `../wing_block_print_1213/parts` (blocks, `408d102c…` R, `c8f2c5ef…` L, as in
  `wing_block_parts.json`).
- **Current:**
  - The pinions were posed at 03:29 from `cad/wings/stl/pinion24.stl` and `left/pinion24_L.stl` (02:45, the bigger hub).
  - The block sources are `block.stl` and `left/block_L.stl` (`b3d58ca4…` and `62125c3e…`, 2026-12-11 15:22).
    `wings.py` changed again at 02:45 today. The wings review says that diff touches only the pinion hub, so the blocks
    are still current.
- **Inside the files:** I matched every mesh in `wing_pla.3mf`, `wing_pla_sliced.3mf` and the Studio project against
  its STL, vertex for vertex (to 1e-5).
  - Triangle counts are 12516, 7744 and 6784. Volumes are 2148.38 (pinion), 100.00 (ring) and 11046.84 (block).
  - R and L aren't swapped anywhere. The L pinion is 1.14 off the R mesh and 0.00001 off its own.

**What's on the plate** (G-code labels and `slice_info.config`, 10 objects, all skippable):
- `pinion24_R_1`, `_R_2`, `_L_1`, `_L_2`, each with its `_ring`;
- `block_R` and `block_L`.

That's 4 pinions, 4 rings and 2 blocks. No block spares, as the README says.

**Per-object settings** (Orca's `model_settings.config` in `wing_pla_sliced.3mf`; the Studio project carries the
same keys):
- **Pinions:** `no_brim`, supports off, 5 walls, 100 % rectilinear, `layer_height` 0.12.
- **Rings:** `no_brim`, supports off.
- **Blocks:** outer_only brim 5 mm with gap 0, normal(auto) snug support on the build plate only, threshold 25°,
  top/bottom gap 0.2, 3 interface layers, 4 walls, 40 % gyroid, seam at the back, no ironing.
- **Blockers:** each block has 7. Their transforms land on the right features: blocker 1 sits at block-local
  (8.6, 30.3), which is the tab pilot. The Studio project puts them in the same place.

**Read back from the G-code** (my own walk, arcs followed, plus `tools/read_back.py` and `check_plate.py`; both
OK on the plate file and on the card copy):
- **Time and weight:**
  - 2 h 20 m 36 s total, 2 h 14 m 22 s model;
  - 33.73 g, 26.77 cm³, 11128.75 mm of filament;
  - 205 layers, max z 20.00;
  - first layer about 6 m 14 s.
- **Settings:** `print_settings_id` "A1 0.20 grip (functional)". Layer 0.2, first layer 0.2. Textured PEI Plate.
  `ironing_type` no ironing, and there's no Ironing feature anywhere. brim outer_only 5, skirt 0, no prime tower.
  Flow cap 21. precise_z_height 1, elephant foot 0.075.
- **Temperatures:**
  - 225 °C on layer 1, then `M104 S220` at the start of layer 2;
  - bed `M140`/`M190 S65`;
  - `G29 A1 X52.343 Y82.5 I155.885 J95.5708`, which covers the print area.
- **Fan:** each object gets its own first three layers with the fan off. For the pinions that is 0.20, 0.32 and 0.44;
  for the blocks it is 0.20, 0.40 and 0.60 (an `M106 S0` just before the 0.60 layer). The fan comes on at 0.44.
- **Layers:**
  - Blocks: 100 layers, 0.2 to 20.0.
  - Pinions: 64 layers, 0.20 to 7.80 (0.12 steps, one 0.128).
  - Rings: one 0.2 layer.
  - Support: 57 layers of about 0.279 (`independent_support_layer_height`, as the README says). That is inside the
    machine's 0.28 maximum.
- **Pinions are the pinion plate's:** the same segment count per feature per object, to within one segment, and
  the same extrusion per object (881.6 / 881.7 mm per pinion, 41.0 per ring). Features are walls, internal solid,
  top and bottom only: no sparse infill and no support.
- **Layer 1:**
  - Every object starts at z 0.2.
  - The blocks print bottom surface, inner and outer walls, plus the support's first layer inside the pocket.
  - The brim is fused to each block's outer wall (gap 0, as set).
  - Ring to teeth is 0.147 edge to edge on all four pinions.
  - The nearest neighbours: brim to ring 5.98 centre to centre, ring to ring 5.65–5.70.
- **Brim:** 0.5 lines, x 138.7–206.0, y 85.2–175.8, round the blocks only.
  - About 11.5k sample points of brim fall inside each block's bounding box. Every one is outside the block's outline
    (the bed face isn't a rectangle: 1556 mm² outer loop in a 58.6 × 33.5 box). None is in the pocket mouth, a pilot,
    an M3 hole or the groove. I checked with the bed-face section of the STL.
- **Support:**
  - Every support and interface path is inside the two pocket mouths (100 %).
  - Support runs from 0.20 to 15.52, and the interface from 14.96 to 15.80.
  - The pocket's layer at print z 16.0 is walls only. The bridge is the layer from 16.0 to 16.2, so the gap is 0.2.
  - There's no support in any hole or the groove, and none on a pinion.
- **Repack:**
  - Of the 14 entries, `slice_info.config`, `model_settings.config` and `3dmodel.model` match the PINION_HUB card file
    apart from object names, times, weight, the layer range and `first_layer_time`. Ours has 0.000000, the same as
    `GEARS_BASE_PLA`, `CRADLE_PINK` and `PLATE_1212B`, which all printed.
  - `printer_model_id` N2S, client 02.05.00.66.
  - `unzip -t` is clean. The G-code is byte-identical to Orca's, and the stored md5 matches it.
- **Studio project:** the XML parses. It has 10 build items, all on plate 1, with the right meshes, positions and
  per-object keys, and 0.20 grip, PLA, Textured PEI and no ironing.
  - The blocks sit at item z −0.2, with the part and the blockers at +10.2 / +3.4. That puts the block at 0–20 and
    the blockers at −0.2 to 6.6, as in the layout.

## Findings (none blocks the print)

1. **"First layer at 30 mm/s" is only the walls.** On layer 1 the walls run at F1800 (30 mm/s). The bottom surface
   and the brim run at F3000 (50 mm/s, `initial_layer_infill_speed`). That's the profiles_a1 grip process as on every
   plate, so nothing to change, but the README's grip-start line overstates it.
2. **The pocket ceiling prints at 16.0, not the drawn 15.9.** The layer at print z 16.0 is still open, and the bridge
   is 16.0–16.2. The README's "bridged ceiling at z 16.2" means the top of that layer; its underside is 16.0. The
   servo (15.6) gets 0.4 under the bridge rather than 0.3, so the block README's sag warning (hand work 6) has
   0.1 more margin. The support gap of 0.2 is right.
3. **"Centred on the bed" is about 2.3 mm off.** The print's bounding box (rings and brim) is x 54.3–206.2 and
   y 84.5–176.1, so its centre is (130.3, 130.3), not (128, 128). That's harmless on a 256 bed.
4. **Two card files carry the same pinions.** `PINION_HUB` and `WING_PLA` are both in `card_1210`. The README says to
   print one or the other. If the staging folder is copied to the card wholesale, both go on it, so pick `WING_PLA`.
5. **Not a defect, noted so nobody chases it:** in `wing_pla_sliced.3mf`'s `model_settings.config`, the blocks' part
   and blocker `matrix` values are double their real positions (e.g. 344.714 for x 172.357). The component transforms
   in `3dmodel.model` and the G-code are right, and the `_bbs` file doesn't carry that file's content.

## Verdict

The plate is right and should print. It has 4 × 25T pinions (bigger hub) at 0.12, solid, on their own 0.2 rings,
and `block_R` and `block_L` at 0.20 with a 5 mm brim and support only in the servo pockets. It takes
2 h 20 m 36 s and 33.73 g of PLA on Textured PEI. Nothing in it breaks an A1 rule.
