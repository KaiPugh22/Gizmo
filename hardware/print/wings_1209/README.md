# Crown wings, printed parts (re-sliced 2026-12-10, 19:10, after Kai's wing list)

> **2026-12-11:** the sectors and 24T pinions on this plate are the old 1:1 gears. The wing now turns out parallel to the
> eye on 25T on 23T: print those from `../wings_parallel_1211` instead. The other parts here are unchanged.

Every printed part of both wings (`../../cad/wings/stl`, rebuilt 19:03 on 2026-12-10), on **one** A1 plate.
- **Material and printer:** PLA Basic, 0.4 nozzle, textured PEI (65 °C), no ironing.
- **Slicing:** headless with OrcaSlicer 2.4.1, on the flattened profiles in `profiles/`.
- **Status:** nothing has been printed or sent to the printer.

**Print the `_bbs` file.** It holds the same G-code, repacked by `../bambu_repack.py` the way Bambu Studio
02.05.00.66 writes an A1 plate (the `bambu-a1-printing` skill). The repack isn't confirmed on the printer yet.

| file | layer | time | PLA | parts |
| --- | --- | --- | --- | --- |
| **`Wings_precision_A1_PLA_bbs.gcode.3mf`** | 0.12 (first 0.2) | **2 h 58 m** | **29.8 g** | 2 sectors, 2 cassette spacers, 2 cassette clamps, 2 pinion24, 2 pinion16, 2 spacer sets, 2 leaves, 4 assembly shims |

**Follower sleeves (Kai's M2 follower, 2026-12-10): `Wings_sleeves_A1_PETG_bbs.gcode.3mf`, PETG, 12 min, 0.4 g.**
- Eight sleeves, 3.0 OD × 2.1 bore × 2.95: six for the two wings and two spares. Each is upright on a 5 mm brim, with
  2 walls and no supports.
- Brass tube 3.0 × 0.45 runs better, if he buys it (`../../cad/wings/README.md`, Drive). Ream each printed bore with a
  2.1 drill by hand, so it spins freely on the M2 screw.
- The PETG filament profile is the headband's (`profiles/filament_petg.json`), with the wings' 0.12 process.

**What changed from the 02:51 plates (Kai's wing list, 2026-12-10):**
- **No base frames:** the base is aluminium now (the base plate and the mount's hanger). With only the leaves and the
  shims left from the old frames plate, they joined the precision plate, so there is one plate.
- **Pinion16:** straight again, 7 thick. The rack is cut with T4, so the draft that matched the tapered ball is gone.
- **Cassette spacer:** two Ø4.0 × 4.0 holes in its top for M3 heat-set inserts (the stack bolts no longer thread
  into cam plate 0).
- **Shims:** 2.36 as sliced at 0.12 (they were 2.40 at 0.20): still a slide-out fork.
- **Old files:** `superseded/*.PRE-1910.*`; the retired frames plate is `superseded/RETIRED-1910_*`.

**Sources:** right wing `stl/<name>.stl`, left wing `stl/left/<name>_L.stl`. The spacers and shims are symmetric,
so both wings use right-hand copies.

**Brims:** 5 mm on the outside only, and never inside a gap.
- **Orca's own brim:** the spacer sets.
- **A modelled ring:** every other part. `place_parts.py` adds a one-layer ring 0.1 off the convex hull of the
  first layer. It spans tooth spaces, slots and notches without entering them. The shims get 3 mm.

**Meshes:** at most 7,200 triangles per part (11,500 with the ring). Nothing needed simplifying, and the `_bbs`
files carry no meshes.

## Precision plate

![precision plate](Wings_precision_preview.png)

| part | pose | supports |
| --- | --- | --- |
| `sector`, `_L` | **Flat on its underside, teeth and arm on the bed** (649 mm²), 12.5 tall, as `wings.json` says. Its two horizontal insert holes and one small slot bridge. 4 walls, 40 % gyroid. | none |
| `cassette_spacer`, `_L` | Flat, 5.0 tall, insert holes up. **As sliced, 5.00** (0.2 + 40 × 0.12). | none |
| `cassette_clamp`, `_L` | Flat, **countersinks up**, 3.0 tall (2.96 as sliced). | none |
| `pinion24`, `_L` | Gear face down, hub up. | none |
| `pinion16`, `_L` (straight) | Flipped, so the spline socket opens upward. | none |
| `leaf`, `_L` | Flat, countersinks up, 3.6 tall. 4 walls, 40 % gyroid. | none |
| `assembly_shim_1..4` | Flat, 2.36 as sliced. | none |
| `spacers`, `spacers_2` | Upright, Ø9 feet down; five Ø6.15/Ø3.3 tubes per set. | none |

**Spacer lengths as sliced**, both sets (`spacer_heights.py`):

| design | 3.45 | 3.90 | 3.90 | 1.00 | 21.55 | the two feet |
| --- | --- | --- | --- | --- | --- | --- |
| **as sliced** | 3.44 | 3.92 | 3.92 | 1.04 | 21.56 | 1.04 |

All are within ±0.05.

## What Kai must check

1. **Gears:** the ring touches the tooth tips of the sectors and pinions. Snap it off and trim any nubs from the
   tips only, never from a flank. The sector's teeth are on the bed, so take any first-layer squish off their bed
   edge before meshing.
2. **Cassette spacer:** measure it. It must be 5.0 ±0.05 (`wings.json`). Press its two M3 inserts in from the top,
   square; the wall beside the rear one is 1.0, so go gently.
3. **Spacers:**
   - Measure the five lengths against the table above.
   - Deburr each bed end: the Ø6.15 OD has only 0.125 a side in the 6.4 guide slots.
4. **Bed warning:** the plate warns `bed_temperature_too_high_than_filament`. That's normal for the 65 °C textured
   PEI setting. Copy the `_bbs` file to the card's root.

## Checks run (19:10)

- **`bed_grip.py`:** every part is held. Every part's first layer is its whole bed face. Layer-1 areas: sectors
  1,377, spacers 160 (plus 797 of brim), cassette parts 649, pinion24 968, pinion16 573, leaves 1,229, shims 461.
  Picture: `Wings_precision_layer1.png`.
- **Supports:** none on the plate.
- **G-code headers:** textured PEI, no ironing, 0.12 layers, 5 mm brims. Zip and md5 are OK. The `_bbs` copy has
  byte-identical G-code.
- **Spacer lengths** (`spacer_heights.py`): as the table above, all within ±0.05.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
python3 -I make_profiles.py
$PY -I place_parts.py            # poses every part (or only the names given), adds the hull rings
$PY -I make_layout.py            # positions, per-part settings, blockers, spacing check
for p in precision; do
  THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/wings_$p.3mf $PWD/layout_$p.json
  mv layout.json plate_boxes_$p.json
done
./slice.sh wings_precision process_wings_0.12
T=~/Downloads/ThirdEye_v6_STL/claude_code/tools
for p in precision; do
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
