# Crown wings, printed parts (re-sliced 2026-12-10 after the wing polish)

Every printed part of both wings (`../../cad/wings/stl`, rebuilt 02:51 on 2026-12-10), on two A1 plates.
- **Material and printer:** PLA Basic, 0.4 nozzle, textured PEI (65 °C), no ironing.
- **Slicing:** headless with OrcaSlicer 2.4.1, on the flattened profiles in `profiles/`.
- **Status:** nothing has been printed or sent to the printer.

**Print the `_bbs` files.** They hold the same G-code, repacked by `../bambu_repack.py` the way Bambu Studio
02.05.00.66 writes an A1 plate (the `bambu-a1-printing` skill). The repack isn't confirmed on the printer yet.

| file | layer | time | PLA | parts |
| --- | --- | --- | --- | --- |
| **`Wings_precision_A1_PLA_bbs.gcode.3mf`** | 0.12 (first 0.2) | **2 h 31 m** | **23.6 g** | 2 sectors, 2 cassette spacers, 2 cassette clamps, 2 pinion24, 2 pinion16, 2 spacer sets |
| **`Wings_frames_A1_PLA_bbs.gcode.3mf`** | 0.20 | **1 h 49 m** | **30.1 g** | 2 base frames, 2 leaves, 4 assembly shims |

**What changed from the 2026-12-09 plates:**
- **Cassette:** the cassette spacer and cassette clamp replace the carriages. The rack plate is now aluminium.
- **Sector:** new; it prints on its underside.
- **Pinion16:** now drafted.
- **Base frames:** now blended.
- **Rail blocks and side plates:** gone from the print. The rail block (the old pad plate) is aluminium now, as is
  the `mount`.
- **Old files:** the earlier plates, layouts, scripts and posed parts are in `superseded/`, as `*.PRE-1210.*` and
  `parts_PRE-1210/`.

**Sources:** right wing `stl/<name>.stl`, left wing `stl/left/<name>_L.stl`. The spacers and shims are symmetric,
so both wings use right-hand copies.

**Brims:** 5 mm on the outside only, and never inside a gap.
- **Orca's own brim:** the spacer sets and base frames.
- **A modelled ring:** every other part. `place_parts.py` adds a one-layer ring 0.1 off the convex hull of the
  first layer. It spans tooth spaces, slots and notches without entering them. The shims get 3 mm.

**Meshes:** at most 7,200 triangles per part (11,500 with the ring). Nothing needed simplifying, and the `_bbs`
files carry no meshes.

## Precision plate

![precision plate](Wings_precision_preview.png)

| part | pose | supports |
| --- | --- | --- |
| `sector`, `_L` | **Flat on its underside, teeth and arm on the bed** (649 mm²), 12.5 tall, as `wings.json` says. Its two horizontal insert holes and one small slot bridge. 4 walls, 40 % gyroid. | none |
| `cassette_spacer`, `_L` | Flat, 5.0 tall. **As sliced, 5.00** (0.2 + 40 × 0.12). | none |
| `cassette_clamp`, `_L` | Flat, **countersinks up**, 3.0 tall (2.96 as sliced). | none |
| `pinion24`, `_L` | Gear face down, hub up. | none |
| `pinion16`, `_L` (drafted) | Flipped, so the spline socket opens upward. | none |
| `spacers`, `spacers_2` | Upright, Ø9 feet down; five Ø6.15/Ø3.3 tubes per set. | none |

**Spacer lengths as sliced**, both sets (`spacer_heights.py`):

| design | 3.45 | 3.90 | 3.90 | 1.00 | 21.55 | the two feet |
| --- | --- | --- | --- | --- | --- | --- |
| **as sliced** | 3.44 | 3.92 | 3.92 | 1.04 | 21.56 | 1.04 |

All are within ±0.05.

## Frames plate

![frames plate](Wings_frames_preview.png)

| part | pose | supports |
| --- | --- | --- |
| `base_frame`, `_L` (blended) | The block's underside down (1,060 mm²); the fin leans 16°; 31.7 tall. 4 walls, 40 % gyroid. | tree, under the fin head. Blockers sit on the servo pocket and bore, on the front tab-screw hole and (right frame only) on the column over the bore. |
| `leaf`, `_L` | Flat, countersinks up, 3.6 tall. 4 walls, 40 % gyroid. | none |
| `assembly_shim_1..4` | Flat, 2.40 exactly at 0.20. | none |

The right frame's fin head is partly over the Ø12.6 servo bump bore. So **a tree trunk still rises from the bed
inside the servo pocket, up through the bore**: 251 support moves below the block top. Blockers can't stop Orca
routing a branch there. The left frame has no support in its pocket or holes.

## What Kai must check

1. **Right base frame:**
   - Break the tree off the fin head.
   - Pull the trunk out downward through the bump bore and the servo pocket.
   - Check that both are clear before fitting the servo.
2. **Base frames:** clean the fin-head underside. The pocket's ceiling bridges, so check the edge of the bump hole
   for droop.
3. **Gears:** the ring touches the tooth tips of the sectors and pinions. Snap it off and trim any nubs from the
   tips only, never from a flank. The sector's teeth are on the bed, so take any first-layer squish off their bed
   edge before meshing.
4. **Cassette spacer:** measure it. It must be 5.0 ±0.05 (`wings.json`).
5. **Spacers:**
   - Measure the five lengths against the table above.
   - Deburr each bed end: the Ø6.15 OD has only 0.125 a side in the 6.4 guide slots.
6. **Bed warning:** both plates warn `bed_temperature_too_high_than_filament`. That's normal for the 65 °C textured
   PEI setting. Copy the `_bbs` file to the card's root.

## Checks run

- **`bed_grip.py`:** every part is held on both plates.
  - Every part's first layer is its whole bed face, read per object from the G-code with G2/G3 arcs followed.
  - Layer-1 areas: sectors 1,377, base frames 1,157 (plus brim), spacers 160 (plus 797 of brim), cassette parts 649,
    pinion24 968, pinion16 604, leaves 1,229, shims 461.
  - Pictures: `Wings_precision_layer1.png`, `Wings_frames_layer1.png`.
- **`through_features.py`:**
  - **Precision plate:** no support anywhere.
  - **Frames plate:** it flags both base frames: the right frame's bore trunk, and branches in free air over the
    block. A strict count against each hole's outline finds support only in the right frame's pocket and bore.
- **G-code headers:** textured PEI, no ironing, max volumetric speed 21. Zip and md5 are OK. The `_bbs` copies have
  byte-identical G-code.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
python3 -I make_profiles.py
$PY -I place_parts.py            # poses every part (or only the names given), adds the hull rings
$PY -I make_layout.py            # positions, per-part settings, blockers, spacing check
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

**Where the tools come from:**
- **Copied from `../crown_bits_1209/`:** `build_plate_blockers.py`, `project_settings.config` and `slice.sh`.
- **Profiles:** `make_profiles.py` derives `process_wings_0.12` and `process_wings_0.20` from the eye project's
  flattened no-ironing process.
