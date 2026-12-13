# Wing swing gears, parallel to the eye, and the printed lower base layers (2026-12-11)

The "Redesign for parallel" (Kai, 2026-12-11; `../../cad/wings/docs/handoff.md`) reshaped two printed parts per wing:
- **The sector:** the half gear with its arm, now 23T-equivalent, with the arm redrawn.
- **The swing pinion:** now 25 teeth. Its files are still named `pinion24`.

This plate is those four parts, both wings, from the STLs rebuilt at 15:22. It also holds the **printed lower base
layer** for each wing (Kai, while cutting the 3 mm tops: "Can we print part of the base layers?"). Each is one PLA
part in place of `base_plate_mid2` + `base_plate_bot2`, under the aluminium top; the two 2 mm layers stay the metal
route. Since Kai's "Can we print them, and then if I've got time later, maybe I'll cut them, and stock as well. We're a bit low on material." the printed layers are the plan. Every other printed wing part is the same shape as before. The leaf only moved in the assembly, and the stand-in racks have their own plate (`../rack_1211`).
- **Status:** nothing has been printed or sent to the printer.

## Print this

**`Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf`**: **2 h 32 m, 31.7 g PLA**. The earlier version without the base
layers (1 h 40 m) is in `superseded/`.
- **Settings:** 0.12 layers (first layer 0.2), textured PEI, no ironing, 104 layers. It is repacked by
  `../bambu_repack.py`; copy it to the card's root.
- **What it replaces:** the sector and the 24T pinion from the old plates. These are on the card's `SHORT_A`/`SHORT_B`
  (right wing only) and `NIGHT_A`/`NIGHT_B` (both wings), and on `../wings_1209/Wings_precision_A1_PLA_bbs.gcode.3mf`.
  All three were sliced on 2026-12-10, before the redesign. Don't fit those sectors or pinions, because they don't mesh
  at the new ratio. Everything else on those plates (pinion16, spacers, cassette parts, leaves, shims) is still right.

![first layer](Parallel_layer1.png)

| part | pose | settings | supports |
| --- | --- | --- | --- |
| `sector`, `sector_L` | Flat on its underside, teeth and arm on the bed (725 mm² of face), 12.5 tall (12.56 as sliced). | 4 walls, 40 % gyroid | none |
| `pinion24`, `pinion24_L` (25T) | Gear face down, hub up, 7.8 tall. | profile default (3 walls, 15 %) | none |
| `base_lower_print`, `_L` | Flat, underside down as drawn, 3.95 (**3.92 as sliced**). | 100 % rectilinear, 4 walls, Orca 5 mm outer brim | none |

The gears' poses and settings are the 2026-12-10 precision plate's (`../wings_1209/README.md`).

**Brims:** the base layers have Orca's 5 mm outer brim, which stays out of their holes and window. Every other part has a modelled 5 mm ring (`place_parts.py`). It sits 0.1 off the convex hull of the first layer,
so it spans the tooth spaces without entering them. Nothing prints inside a gap.

## What Kai must check

1. **Teeth:** the ring touches the tooth tips. Snap it off and trim any nubs from the tips only, never from a flank. The
   sector's teeth are on the bed, so take any first-layer squish off their bed edge before meshing.
2. **The sector's three blind holes** are M3 heat-set insert seats (4.0), as before.
3. **The base layers** (`../../cad/wings/README.md`, "Base plate stack", the printed lower layer):
   - Stand each one under its aluminium top on the five M3 screws. The printed holes are modelled 3.6, so they should
     slip on; if one binds, run a 3.5 drill through it by hand.
   - Glue it like the metal layers. Scuff the PLA first, and use epoxy, not CA.
   - Put a washer under each of the hanger's two bolt heads. The heads are 6.0 apart, so use two small M3 washers
     (6 OD, DIN 433) or one strip with two holes. The bolts still pass their nuts by 1.2 or more with 0.5 under them.
   - Tighten snug, about 0.4 N·m (a firm twist on the short arm of the 2.5 key), not hard: past that the heads sink
     into the PLA. Re-tighten all five screws after a day.
   - The servo-tab holes print 2.4 clear: drill only the aluminium top, 2.2 at its spots.

## Checks run

- **Supports, brims and ironing:** the G-code has no support or ironing features; its only Orca brims are the two
  base layers'.
- **First layer:** about 1500 mm² per sector and 1030 per pinion, ring included; 1412 and 1761 for the base layers
  (`Parallel_layer1.png`).
- **Meshes:** at most 12,076 triangles per part with the ring. The `_bbs` file carries no meshes.
- **Packaging:** `../bambu_repack.py` checked the zip, the byte-identical G-code and the md5.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
$PY -I place_parts.py
$PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/parallel.3mf $PWD/layout_parallel.json
mv layout.json plate_boxes_parallel.json
./slice.sh parallel process_overnight_0.12_grip filament_pla_grip
python3 -I ../bambu_repack.py parallel_sliced.3mf Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf
$PY -I layer1_png.py Wings_swing_gears_parallel_A1_PLA_bbs.gcode.3mf Parallel_layer1.png plate_boxes_parallel.json
```

**Where the tools came from:** they are copied from `../rack_1211`, which took them from `../wings_1209` and
`../overnight_1211`.
- `slice.sh` and `profiles/` are the wings' 0.12 process with the overnight plate's bed-grip start. That means a slower
  first layer at 225 °C, with the fan off for 3 layers.
- `place_parts.py` and `make_layout.py` are cut down to these six parts.
