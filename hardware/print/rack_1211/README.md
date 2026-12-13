# Wing racks, printed stand-ins (2026-12-11)

On 2026-12-11 the T4 corn cob snapped twice in the aluminium rack's gaps. These printed racks drop in where the 5.0
aluminium rack plate goes, so the fans can run until the metal rack is cut on its side with T2. The design is in
`../../cad/wings/README.md`, "Rack".

## Print this

**`Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf`**: **26 min, 3.2 g PLA**, 100 % infill (Kai, 2026-12-11: "we'll just
print it at 100% infill"), 0.12 mm (first layer 0.2), textured PEI, no ironing, no supports. Copy it to the card's
root. The first slice (40 % gyroid) is in `superseded/`; don't print that one.

![first layer](Racks_layer1.png)

| part | pose | brim | settings |
| --- | --- | --- | --- |
| `rack_print` × 2 | Flat, 5.00 tall as sliced (0.2 + 40 × 0.12). Either face can go down, because the rack is a straight prism. | A modelled 5 mm ring, 0.1 off the convex hull of the first layer. It spans the tooth spaces and slots without entering them. | 4 walls, 100 % infill (solid) |

- **One part for both wings:** the left rack is the right one turned over, so both copies are the same STL,
  `../../cad/wings/stl/rack_print.stl`.
- **The rack:** her teeth with each flank thinned 0.05, the old plate's 12 × 24 × 5 outline, and Ø3.4 slots that
  let it slide 0.4 toward the 16T and 0.25 away.
- **Mesh with the printed 16T:** 0.196 at the nominal position, and in mesh over the whole 12 mm.

## What Kai must do

1. **Clean up each rack:**
   - Snap the ring off, and trim nubs from the tooth tips only, never from a flank.
   - Scrape the first-layer squish off the bed edge of the teeth.
   - Measure the thickness. It should be 5.0 ±0.05, the gap between cam plates 1 and 2.
2. **Fit it** where the aluminium rack plate goes, teeth toward the fan servo.
3. **Set the mesh:**
   - Put a strip of printer paper between the rack and the 16T.
   - Push the rack toward the pinion and tighten the two stack bolts (0.1–0.2 N·m).
   - Pull the paper out.
4. **Run the fan** through its travel. If it binds, set it again with two layers of paper.

## Checks run

- **G-code:**
  - 41 layers, 5.00 at the top, textured PEI at 65 °C, nozzle 225 °C on the first layer.
  - No ironing, no supports, no Orca brim (the ring is part of each object).
  - Volumetric flow capped at 21 mm³/s.
- **First layer:** 710 mm² for each object, ring included (`Racks_layer1.png`).
- **Packaging:** `../bambu_repack.py` checked the zip, the byte-identical G-code and the md5.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
$PY -I place_parts.py
$PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/racks.3mf $PWD/layout_racks.json
mv layout.json plate_boxes_racks.json
./slice.sh racks process_overnight_0.12_grip filament_pla_grip
python3 -I ../bambu_repack.py racks_sliced.3mf Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf
$PY -I layer1_png.py Racks_stand_in_100pct_A1_PLA_bbs.gcode.3mf Racks_layer1.png plate_boxes_racks.json
```

**Where the tools came from:**
- `place_parts.py`, `make_layout.py`, `build_plate_blockers.py`, `layer1_png.py` and `project_settings.config` are
  copied from `../wings_1209`, with the part list cut to the racks.
- `slice.sh` and `profiles/` are copied from `../overnight_1211`: the wings' 0.12 process with the bed-grip changes.
