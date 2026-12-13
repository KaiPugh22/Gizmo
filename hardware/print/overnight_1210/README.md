# Overnight plate, 2026-12-10

Kai, 2026-12-10: "What parts need to be re-3D printed from before? ... the band has changed a bit ... maybe the eye
saddle ... the Yellowstone cradle needs reprinting ... if anything needs printing, put it on overnight."

## Print this

**`Overnight_band_saddle_yellow_A1_PLA_bbs.gcode.3mf`**: **4 h 44 m, 53.4 g PLA**, 0.12 mm, textured PEI, no ironing,
tree supports. Repacked by `../bambu_repack.py`, the same way as the crown bits file that printed.

![the plate](Overnight_preview.png)

| part | why it's on | from | brim | supports |
| --- | --- | --- | --- | --- |
| `band_v3_long` | The third under-eye set (2026-12-09) made plate1 longer, 57–128 mm of arc, with a third M3 bolt at θ 74°. Any band printed before then has no holes for the under-eye arms. | `../../cad/headband/stl/band_v3_long.stl`, lightened 565k → 64k triangles within 0.015 mm (`lighten_band.py`), on edge as exported | 12 mm (the band's own) | tree, on the part too (slots); the band profile's walls 5, crosshatch 15 %, aligned seam |
| `saddle` | Master v19/v20 rebuilt it after the crown bits slice: a 1.0 land under the 2.0 aluminium eye back plate, M2.5 button-head pockets, the wing side-plate recess, tab recesses for the 2 mm arms. The printed one is the Dec 6–7 shape. | exported from the open master v20 (`eye_saddle (PLA)`, 16.47 cm³) on 2026-12-10, posed top face down by `pose_saddle.py` to the crown bits pose | 5 mm | tree, with the two band-bolt-hole blockers; 4 walls, 40 % gyroid |
| `cradle_yellow` | Kai asked for it. Unchanged design: Ø4.0 × 5.5 insert holes at y ±6.8, like his other three. | `../crown_bits_1209/build/c2/print/parts/cradle_yellow.stl`, the light mesh he printed (17k triangles) | 5 mm | tree under the cup rim, clear of the spigot |

The new saddle has the same outside and the same band-bolt holes as the old one: rays along X through both hit
identically, and the blocker boxes are 31–32 % solid in both. So the crown bits blockers carry over as they are.

The band runs at 0.12 here, not its own 0.20, so all three share one slice. That costs time, not strength, and
there's the whole night for it. The band profile's first-four-layers fan-off is a filament key and is not carried.

## Not on this plate

- **Under-eye arms (PETG):** `../../cad/headband/print/v4_undereye_pair_petg_a1_bbs.gcode.3mf`, 50 min. PETG
  can't share a PLA plate. Print it after this if it hasn't been printed; it fits only the new band.
- **Wing plates:** both `../wings_1209` files are stale since the 2026-12-10 polish (sector, pinion16, base frame
  changed; carriage and rail blocks gone; cassette spacer and clamp new). They need a re-slice and are first prints.
- **Gimbal:** `../eye_fix/Gimbal_master_brim_A1_PLA_bbs.gcode.3mf` only if the last one didn't come out.
- **LED caps:** replaced by the aluminium LED backs.

## Rebuild

```bash
PY=<python with trimesh + manifold3d>
$PY -I lighten_band.py; $PY -I pose_saddle.py      # saddle_master_world.stl comes from Fusion (master v20)
cp build/parts/*.stl build/c2/print/parts/; $PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 build_plate_blockers.py $PWD/overnight.3mf $PWD/layout_overnight.json
mv layout.json plate_boxes_overnight.json; ./slice.sh overnight process_thirdeye_smooth_0.12_noiron
python3 -I ../bambu_repack.py overnight_sliced.3mf Overnight_band_saddle_yellow_A1_PLA_bbs.gcode.3mf
```

## Eye-only plate (the same night, without the band)

Kai, 2026-12-10: "build the plate without the headband ... just the eye, the stone holder."

**`Eye_saddle_yellow_A1_PLA_bbs.gcode.3mf`**: **2 h 9 m, 21.7 g PLA**. `saddle` and `cradle_yellow` only, with the
same meshes, per-part settings, blockers and 0.12 profile as above. Not yet printed.

![the eye-only plate](Eye_preview.png)

Checked in the G-code: no ironing, `filament_max_volumetric_speed` 21, textured PEI, brim and tree supports on both
parts, no support inside the two band-bolt-hole blockers (each hole lies inside its box). The cradle's brim is only
about 1.2 mm wide, the gap between the part and the support's first layer; the overnight plate sliced it identically.

```bash
PY=~/.local/share/crown-cad/bin/python   # numpy is all it needs; the posed parts are already in build/c2/print/parts
$PY -I make_layout_eye.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/eye_only.3mf $PWD/layout_eye.json
mv layout.json plate_boxes_eye.json; ./slice.sh eye_only process_thirdeye_smooth_0.12_noiron
python3 -I ../bambu_repack.py eye_only_sliced.3mf Eye_saddle_yellow_A1_PLA_bbs.gcode.3mf
```

## Yellow cradle reprint

Kai, 2026-12-10: the cradle did not stick on the eye-only plate; the saddle was fine.

**`Cradle_yellow_A1_PLA_bbs.gcode.3mf`**: **34 m, 3.1 g PLA**. Cradle only, at (105, 100) where the saddle held,
instead of (150, 128). The support now starts 5.2 mm out on the first layer (was 1.2), so the brim is the full 5 mm
and not 1.2 mm. The support under the cup rim is unchanged. Not yet printed.

```bash
PY=~/.local/share/crown-cad/bin/python
$PY -I make_layout_cradle.py    # "AT" sets where on the bed; build_plate_blockers.py defaults to the middle
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/cradle_only.3mf $PWD/layout_cradle.json
mv layout.json plate_boxes_cradle.json; ./slice.sh cradle_only process_thirdeye_smooth_0.12_noiron
python3 -I ../bambu_repack.py cradle_only_sliced.3mf Cradle_yellow_A1_PLA_bbs.gcode.3mf
```
