# Swing pinions with the bigger hub (2026-12-13)

Kai, 2026-12-13: "the big gears that clip onto the servo, I just had one that snapped. So we've got quite a big radius
around the aluminium bit that sits just below it. So you can make the bit that surrounds the servo bit a lot bigger."

The gear is the swing pinion: the 25T that presses onto the swing servo's spline under the leaf (files still named
`pinion24`). Its hub round the spline was her r 3.2 over a bore that reaches r 2.5, so 0.7 of wall. It now fills the
leaf's 12.4 window: r 5.3, with an R 0.5 fillet into the gear. The design is in `../../cad/wings/README.md`, "Swing pinion
hub", and the section picture is `../../cad/wings/docs/pinion-hub-2026-12-13.png`. Teeth, spline socket and horn screw
hole are unchanged.

## Print this

- **SD card:** `Swing_pinions_hub_A1_PLA_bbs.gcode.3mf` (in the card folder as `../card_1210/PINION_HUB.gcode.3mf`).
  **1 h 7 m 37 s with the start (1 h 1 m of printing), 11.25 g PLA**, 64 layers (first 0.20, then 0.12), 7.80 tall.
  Re-sliced 2026-12-13 03:30 with the rings as their own objects ("Brim"); the first slice (1 h 7 m 25 s, rings in
  the parts) is in `superseded/ring_gap_2026-12-13/` and `../card_1210/superseded/PINION_HUB_ring_gap_1213.gcode.3mf`.
- **Bambu Studio:** `Swing_pinions_hub_1213_for_Bambu_Studio.3mf`, unsliced: open, Slice, Print. Studio 02.05 crashes
  when it re-reads our Orca G-code (`../lids_1210/README.md`), so it slices this itself.

## What is on it

| object | what | qty |
| --- | --- | --- |
| `pinion24_R_1`, `pinion24_R_2` | the right wing's swing pinion, and a spare | 2 |
| `pinion24_L_1`, `pinion24_L_2` | the left wing's (its mirror image), and a spare | 2 |
| `pinion24_*_ring` | each pinion's 5 mm brim ring, one 0.2 layer, its own object on the part ("Brim") | 4 |

Each is 26.8 across the teeth and 7.8 tall; with its ring, 36.8 × 36.9.

**Pose:** the gear face down (the face the horn screw's head sits on), the hub up. It's the same pose as the earlier
pinions (`../wings_parallel_1211`, `../plate_1212b`): the teeth stand on the bed, so their involutes are drawn in each
layer, and the new hub builds straight up on the gear with its fillet underneath it. No supports.

**Brim:** a modelled 5 mm ring (`place_parts.py`, from `../wings_parallel_1211`): one 0.2 layer round the convex hull
of the first layer, so it spans the tooth spaces and never enters one. Orca's brim is off.
- The earlier pinions had the ring inside the part's STL, 0.1 off the hull. On layer 1 Orca's elephant-foot
  compensation (0.075) shrinks the part and grows the ring's hole, so the first slice of this plate left **0.24 of
  air** between the tooth tips and the ring (nearest paths, edge to edge, 0.5 lines): the ring didn't hold the teeth.
  That is the known issue in `../profiles_a1/README.md`, and the 2026-12-13 review's finding 2.
- Now the ring is its own object (`<part>_ring.stl`), drawn **on** the hull (gap 0), with `no_brim` on part and ring,
  which is that README's verified fix. Two objects aren't merged, so Orca keeps them apart by its own compensation
  only: layer 1 now has **0.147** between tooth tips and ring on all four (as on pinion16), about Orca's own brim gap
  (0.13). It's a brim that's as close as Orca's, not a fused one.
- Each gear face is still about Ø26.8 of solid first layer on textured PEI, which is what mainly holds the part.

**Settings for strength** (per object, in `layout_pinion.json`): PLA, **100 % infill** (rectilinear) and **5 walls**.
The earlier pinions printed with the profile's 3 walls and 15 %. In the hub the walls from the outside and from the
bore meet, so the hub is all perimeters. The G-code has no sparse infill at all, only walls and solid infill. The
filament used, 8.93 cm³, is within 1 % of the four parts' and rings' modelled volume. Everything else is
`../profiles_a1`: the 0.12 grip process (first layer 0.20, precise Z), the PLA grip filament, Textured PEI, no
ironing. The process is 0.12 rather than the 0.20 functional one so the spline socket prints exactly as on the
pinion that fitted.

**Layers and the load:** the layers lie across the spline axis.
- The servo's torque goes from the spline into the hub, then up the hub into the gear. The hub carries it as shear
  across the layer bonds, PLA's weak direction. That's why the hub's section matters, and why it's printed solid.
- The bursting load from the spline teeth acts within each layer, and so does the tooth load on the gear.
- Turning the part on its side would put the bond lines across the teeth and the spline socket, and the teeth would
  print as stair steps.

## Read back from the G-code

- `../profiles_a1/check_plate.py`: OK. No ironing (0 blocks), G29 levelling, the A1's own start, Textured PEI,
  256 × 256, flow cap 21, the grip start.
- Features: outer and inner walls, internal solid infill, top and bottom surfaces, and the start code. There's no
  sparse infill, no support and no Orca brim. 8 objects (4 pinions, 4 rings); the pinions keep `no_brim`, 5 walls,
  100 % rectilinear; the rings `no_brim`, no supports. Filament 8.93 cm³.
- Layer 1, ring to teeth: 0.147 edge to edge on all four (was 0.241), read from the G-code with arcs followed.
- Packed by `../bambu_repack.py`: zip tests clean, G-code byte-identical, md5 matches. On the card folder by
  `cp -n` (md5 5e76f479…, matches; the old card file was moved to `../card_1210/superseded/` first).

## What Kai checks after printing

1. Snap the rings off. Trim any nub from the tooth tips only, never from a flank.
2. Try each hub in the leaf's 12.4 window: it should drop in with about 0.9 all round. If first-layer squish or a
   blob on the hub's top edge catches, take it off the hub with a knife.
   - The **left** leaf is still the printed PLA stand-in from `PLATE_1212B`. Its window printed with no hole
     compensation, so it may be a little under 12.4. If the hub catches there, ease the stand-in's window instead.
   - Don't open the **aluminium** leaf's window.
3. Press it onto the spline as before. The socket is the same 4.7 one, so it should feel the same as the old pinion.
4. Horn screw in, as before (the same M2 that came with the servo, the same hole).
5. Turn the wing by hand through its whole swing, out to in. The hub mustn't rub on the servo's top (the model has
   0.5 over a plain Ø11.8 bump; a real MG90S may have a collar there) or on the leaf's window. If it rubs on the
   servo, take a little off the hub's underside.
6. The old pinions with the thin hub are still on `PLATE_1212B` (and `wings_parallel_1211`). Don't fit those any more.

## Rebuild

```bash
PY=~/.local/share/crown-gaze-venv/bin/python
$PY -I place_parts.py                 # pose both pinions from ../../cad/wings/stl, two copies each, modelled rings
$PY -I make_layout.py                 # layout_pinion.json: 2 x 2, 5 apart, the strength settings
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/pinion.3mf $PWD/layout_pinion.json
mv layout.json plate_boxes_pinion.json; ./slice.sh pinion
python3 -I ../bambu_repack.py pinion_sliced.3mf Swing_pinions_hub_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Swing_pinions_hub_A1_PLA_bbs.gcode.3mf
$PY -I make_studio_project.py
```

Where the tools come from:
- `place_parts.py`: from `../wings_parallel_1211`, cut down to the two pinions, writing two copies of each, and
  (since the review) each ring as its own STL at gap 0. `make_layout.py` places each ring with its part.
- `build_plate_blockers.py`, `project_settings.config`, `studio_settings_base.json` and `slice.sh`: from
  `../sleeves_1213`, with the filament switched to PLA grip.
- `make_studio_project.py`: from `../sleeves_1213`, with the names changed and the PLA preset.
- `profiles/`: byte copies of `../profiles_a1` (`machine_a1`, `process_a1_0.12_grip`, `filament_a1_pla_grip`).
