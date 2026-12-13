# Crown wings, printed parts, 2026-12-09

Every printed part of both wings (`../../cad/wings/`, v3), on two A1 plates. PLA Basic, 0.4 nozzle, textured PEI
(65 °C), no ironing. Sliced headless with OrcaSlicer 2.4.1. **Nothing has been printed or sent to the printer.**

**Print the `_bbs` files.** Each one has the same G-code as the file without `_bbs`, repacked by `../bambu_repack.py`
the way Bambu Studio 02.05.00.66 writes an A1 plate (the `bambu-a1-printing` skill). That repack isn't confirmed on
the printer yet.

| file | layer | time | PLA | parts |
| --- | --- | --- | --- | --- |
| **`Wings_precision_A1_PLA_bbs.gcode.3mf`** | 0.12 (first 0.2) | **2 h 42 m** | **25.1 g** | 2 carriages, 2 sectors, 2 pinion24, 2 pinion16, 2 spacer sets |
| **`Wings_frames_A1_PLA_bbs.gcode.3mf`** | 0.20 | **2 h 09 m** | **35.1 g** | 2 base frames, 2 pad plates, 2 leaves, 4 assembly shims |

**Why two plates:** all 20 parts would fit on one bed, but the spacers need 0.12 layers to land their lengths. The
frames at 0.12 would take 3 h 16 m instead of 2 h 09 m. Two plates also mean one loose part can't ruin everything.

**The parts:**
- **Right wing:** `../../cad/wings/stl/<name>.stl`.
- **Left wing:** `stl/left/<name>_L.stl`, the mirror images. The left base frame and pad plate are the left's own
  shapes.
- **Spacers and shims:** both wings take right-hand copies, because those parts are symmetric.
- **Rebuild of 18:42:** the precision plate's carriages and spacers come from it, and the checks below were run on
  those files.
  - **Carriage:** teeth along the whole rack edge, and a 0.5 × 45° lead-in on the floor and roof of each comb slot
    at both ends.
  - **Spacers:** all five are Ø6.15 (were 6.0), with Ø9 × 1.0 feet on the 3.45 and the 21.55.
- **Rebuild of 22:33:** the pad plates come from it. Each is now the "rail block": 23.5 × 8.85 × 17 (was
  21 × 8 × 17), 1,886.8 mm³.
  - **Inserts:** two Ø4.0 × 7.0 heat-set insert holes in its back face (the low-y end), and no vertical screw bores.
  - **Re-slice:** the frames plate was re-sliced for it. Its base frames, leaves and shims are unchanged: the same
    vertices as the earlier slice, and the same support.

**Brims:** 5 mm on the outside only, and never in a gap. There are two kinds:
- **Orca's own brim:** on the sectors, base frames and spacers. Their first layer has no slot or notch for it to
  fill.
- **A modelled "hull" brim:** on every other part. Orca's brim would fill the carriage's comb slots, the gears' tooth
  spaces, the shims' fork slot and the pad plate's dovetail undercuts. So `place_parts.py` adds a one-layer ring
  (0.2 thick), as `../eye_fix/outer_brim.py` does for the gimbal. It runs round the convex hull of the part's first
  layer, starting 0.1 off it. So it spans the mouth of every slot and tooth space and never goes in. It touches the
  part only at the hull's corners, for example each tooth tip and each finger end. The shims get 3 mm.

**Meshes** are 276 to 7,000 triangles per part (11,000 with a hull ring), far under the 30k limit. Nothing was
simplified, and the `_bbs` files carry no meshes at all.

## Precision plate: `Wings_precision_A1_PLA_bbs.gcode.3mf`

![precision plate](Wings_precision_preview.png)

| part | pose (how it sits on the bed) | brim | supports | settings |
| --- | --- | --- | --- | --- |
| `carriage`, `carriage_L` | **On the comb's finger ends**, 12 tall. The comb slots are vertical gaps open at the bed, so their 2.1 widths are printed in the plane with no supports. The rack teeth point **up**. Their flanks are within 20° of vertical, so they have no overhang. The two bolt holes and countersinks lie horizontal. The slot lead-ins chamfer the finger corners at each slot mouth, and the ring stays outside them: it crosses each mouth 0.1 or more beyond the part (checked against the 18:42 mesh). | hull 5 | none | profile (3 walls, 15 %) |
| `sector`, `sector_L` | **The riser's back face down** (456 mm²). Her half gear is on top with its **axis vertical (teeth upright)**, and the hub's M3 bore is vertical. The flange's two insert holes lie horizontal. | Orca 5 | tree, under the half gear. Blockers keep it out of the two insert holes (branches grew into them). | 4 walls, 40 % gyroid |
| `pinion24`, `pinion24_L` | Gear face down, hub up: **teeth upright**, no overhang | hull 5 | none | profile |
| `pinion16`, `pinion16_L` | **Flipped**, so the spline socket opens upward with clean walls. The horn screw's Ø4.2 counterbore is on the bed and bridged. | hull 5 | none | profile |
| `spacers`, `spacers_2` | Upright, **feet down**, as exported. Each set is five tubes, Ø6.15/Ø3.3, two with Ø9 feet. | Orca 5 (one merged pad) | none | profile |

**Spacer lengths, as sliced** (top of the last layer, read from the 18:42 slice's G-code by `spacer_heights.py`;
both sets agree, and the move to Ø6.15 changed none of them):

| spacer | design | as sliced | error |
| --- | --- | --- | --- |
| pivot, bottom (foot) | 3.45 | **3.44** | −0.01 |
| pivot, middle | 3.90 | **3.92** | +0.02 |
| pivot, middle | 3.90 | **3.92** | +0.02 |
| top spacer | 1.00 | **1.04** | +0.04 |
| rear column (foot) | 21.55 | **21.56** | +0.01 |
| the two feet | 1.00 | 1.04 | +0.04 |

The layer tops fall at 0.2 + 0.12 n, and Orca keeps a layer when its mid-height is inside the part. That makes 0.12
the coarsest standard height that lands all five within ±0.05. At 0.20, the 3.9s would miss by 0.1.

## Frames plate: `Wings_frames_A1_PLA_bbs.gcode.3mf`

![frames plate](Wings_frames_preview.png)

| part | pose | brim | supports | settings |
| --- | --- | --- | --- | --- |
| `base_frame`, `base_frame_L` | **The block's underside down** (1,033 mm², the face on the servo tabs). The fin stands up, leaning 16°, and the part is 32.4 tall. The dovetail groove's flanks are then 7° and 27° off vertical, so they need no support. | Orca 5 | tree, under the fin head, which overhangs its stem at 16°. Blockers on the servo pocket and bore, the front tab-screw hole, and (right) the column over the bore; see below. | 4 walls, 40 % gyroid |
| `pad_plate`, `pad_plate_L` (the rail block, 23.5 × 8.85 × 17) | **Standing on its end, front face (high y) down** (241 mm²), 8.85 tall (8.80 as sliced). The curved top and the dovetail lie in the layer plane. The **back face, with the two Ø4.0 × 7.0 heat-set insert holes, faces up**, so the inserts go in square and no elephant's foot narrows the hole mouths. As sliced the holes are 7.00 deep. The rail's lock-insert hole lies horizontal, and its ceiling bridges. The ring spans the dovetail undercuts and the curved top. | hull 5 | none | 4 walls, 40 % gyroid |
| `leaf`, `leaf_L` | Flat, countersinks up, 3.6 tall. The sleeve bore is vertical. | hull 5 | none | 4 walls, 40 % gyroid |
| `assembly_shim_1..4` | Flat. At 0.20 they come out exactly **2.40** (at 0.12 they would be 2.36). | hull 3 | none | profile |

**The load path** (pad → frame → leaf → sector riser) has 4 walls and 40 % gyroid, as the crown bits' saddle does.

**The base frames' support:**
- **The servo pocket:** it opens onto the bed, and at first it filled with tree support. A blocker over it now
  leaves its ceiling to bridge round the bump bore.
- **The left frame's front tab-screw hole:** a 6 mm² sliver at z 5.5 drew a support column up the Ø2.2 hole. A
  blocker stops it.
- **The right frame's fin head:** it sits partly over the bump bore, so **one or two tree trunks still rise from the
  bed inside the servo pocket, up through the Ø12.6 bore, to the fin head.**
  - Blockers can't stop this: they only stop Orca from supporting an overhang, not from routing a branch.
  - Allowing support on the model made things worse: support then stood on the part itself, including in the
    fin's side holes, and the trunks stayed.
  - Standing the frame on end avoids it, but gives 167 mm² of bed contact instead of 1,033, and makes the left frame
    56 mm tall.
  - So the trunks stay. They stand 0.35 off the bore walls, and their base pads sit 1.2 off the pocket walls.

## What Kai must check

1. **Right base frame:** break the tree off the fin head, then pull the trunk(s) out downward through the bump bore
   and the servo pocket. Check that the pocket and bore are clear before fitting the servo. The left frame has nothing
   inside.
2. **Base frames:**
   - Clean the tree support off the fin head's underside.
   - The right frame's fin-head tip, right over the bore, is left unsupported on purpose. Expect slight droop there.
     It's cosmetic.
   - The servo pocket's ceiling is bridged: check the edge of the bump hole for droop before the servo goes in.
3. **Sectors:**
   - Clean the tree support off the half gear's underside. The teeth flanks have none.
   - Check the flange's two insert holes are clear before heating the inserts in.
4. **Gears and carriages:** the hull ring touches each tooth tip and each comb finger end. Snap it off, then trim any
   nub from the tips and finger ends, never from a flank.
5. **Carriage comb:**
   - Test-fit a 2.0 plate tab in each slot. The slots open at the bed, so if one is tight at its bed end, take the
     first-layer squish off that edge.
   - Mesh-check the rack with a pinion16.
6. **Spacers:**
   - Measure the five lengths against the table above. The 1.0 top spacer comes out 1.04.
   - Deburr each tube's bed end. The Ø6.15 OD has only 0.125 a side in the 6.4 guide slots, so first-layer squish
     matters. An M3 also has to pass the Ø3.3 bore.
7. **Pad plates (rail blocks):**
   - Press each of the two heat-set inserts in from the back face (the top as printed) until it sits **0.1–0.2 below
     the back face**.
   - The ring meets the rail's bed end (the front face). Deburr it before sliding the base frame on.
8. **Bed and files:**
   - Both plates warn `bed_temperature_too_high_than_filament`, as the crown bits plate does. It's the 65 °C
     textured-PEI setting with PLA.
   - Copy the `_bbs` file to the card's root, not into a folder.

## Checks run

- **`bed_grip.py`:** every part is held on both plates.
  - Each part's layer 1 is its whole bed face, so nothing tall starts in the air. Read per object from the G-code,
    following G2/G3 arcs: base frames 1,128 mm², sectors 492–496, spacers 160 (plus 797 of brim), carriages 852
    (with the ring), leaves 1,229, pad plates 736, pinion24 968, pinion16 573, shims 461.
  - First-layer pictures: `Wings_precision_layer1.png`, `Wings_frames_layer1.png` (`layer1_png.py`).
- **`through_features.py`** (pointed at `build/c2/print/parts`):
  - **Precision plate:** clean.
  - **Frames plate:** it flags both base frames. On the right that is the bore trunk above. The rest of what it
    flags, and everything on the left, is free-air branches leaning over the block's top from in front: over the
    part in plan, with nothing directly above them. Counted against each hole's outline, no support is in the left
    frame's pocket, bore or holes, or in the right frame's holes, apart from the bore trunk.
- **G-code headers:** `curr_bed_type` Textured PEI Plate, `ironing_type` no ironing (0 ironing blocks), max
  volumetric speed 21, `bridge_line_width` 0 (so Bambu Studio can open the files). Per-object walls, infill and
  blockers are confirmed in each sliced 3MF's `model_settings.config`.
- **`pack_ready.py`:** zip and md5 OK. **`bambu_repack.py`:** G-code byte-identical, client 02.05.00.66, model N2S.

## Profiles

`profiles/` holds the eye project's flattened `machine_a1.json` and `filament_pla_basic.json` (copies), plus two
processes written by `make_profiles.py` from `../eye/profiles/process_thirdeye_smooth_0.12_noiron.json`:
- **`process_wings_0.12.json`:** that profile with `bridge_line_width` "0".
- **`process_wings_0.20.json`:** the same, with the layer height, the support z gaps (0.2) and the minimum top skin
  (1.0) moved to 0.20. The speeds and walls are unchanged.

## Rebuild

trimesh, shapely and manifold3d aren't installed, so the scripts here use numpy and scipy only (the gaze venv).

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
python3 -I make_profiles.py
$PY -I place_parts.py            # poses every part (or only the names given), adds the hull rings -> build/c2/print/parts
$PY -I make_layout.py            # positions, per-part settings, blockers, spacing check -> layout_*.json
for p in precision frames; do
  THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/wings_$p.3mf $PWD/layout_$p.json
  mv layout.json plate_boxes_$p.json
done
./slice.sh wings_precision process_wings_0.12
./slice.sh wings_frames process_wings_0.20
T=~/Downloads/ThirdEye_v6_STL/claude_code/tools
for p in precision frames; do
  $PY -I $T/pack_ready.py wings_${p}_sliced.3mf Wings_${p}_A1_PLA.gcode.3mf
  $PY -I $T/audit/bed_grip.py Wings_${p}_A1_PLA.gcode.3mf
  $PY -I $T/render_plate.py Wings_${p}_A1_PLA.gcode.3mf Wings_${p}_preview.png plate_boxes_$p.json
  $PY -I layer1_png.py Wings_${p}_A1_PLA.gcode.3mf Wings_${p}_layer1.png plate_boxes_$p.json
  python3 -I ../bambu_repack.py Wings_${p}_A1_PLA.gcode.3mf Wings_${p}_A1_PLA_bbs.gcode.3mf
done
python3 -I spacer_heights.py Wings_precision_A1_PLA.gcode.3mf plate_boxes_precision.json
```

`build_plate_blockers.py`, `project_settings.config` and `slice.sh` are copies of `../crown_bits_1209/`'s.
`slice.sh` now takes the process name as a required argument.

**`superseded/`:**
- `Wings_precision_A1_PLA.SUPPORT-IN-INSERT-HOLES.gcode.3mf`: the first precision slice, before the sector
  blockers.
- `*.PRE-1842.*`: the precision plate and its posed carriages and spacers from the 18:09 parts. That covers the
  `.gcode.3mf`, the `_bbs` copy, the pictures, the project 3MFs and the layouts. It is 2 h 42 m and 25.0 g, with the
  same spacer heights.
- `*.PRE-2240.*`: the frames plate with the old 21 × 8 × 17 pad plates, printed back face down. That covers the
  `.gcode.3mf`, the `_bbs` copy, the pictures, the project 3MFs, the layouts and the posed pad plates. It is 2 h 04 m
  and 33.6 g.
- An unused copy of the eye process profile.
