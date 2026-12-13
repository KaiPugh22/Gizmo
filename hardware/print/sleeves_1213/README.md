# PETG plate: printed stand-ins for the wings' 4 × 0.45 brass tube (2026-12-13)

Kai has no brass tube, so these printed PETG tubes take its place in both wings. They are the 4.0 OD × 3.1 bore tube
of `../../cad/wings/wings.py` (`BEARING_D`, the 3.1 bore in `pivot column`), standing upright.

## Print this

- **SD card:** `Tube_sleeves_A1_PETG_bbs.gcode.3mf` (in the card folder as `../card_1210/TUBES_PETG.gcode.3mf`;
  `SLEEVES_PETG` there is the older follower-sleeve plate).
  **16 min 24 s with the start (10 min of printing, 6 min 22 s of it the first layer and brims), 0.59 g PETG**, 38 layers
  up to 4.10.
- **Bambu Studio:** `Tube_sleeves_1213_for_Bambu_Studio.3mf`. Open it, Slice, Print. It's unsliced because Studio 02.05
  crashes when it re-reads our Orca G-code (`../lids_1210/README.md`, "Bambu Studio"). The filament preset is named
  Bambu PETG Basic, and this plate's PETG values are put back over it.

## What is on it

| part | qty | where it goes | as sliced |
| --- | --- | --- | --- |
| bearing tube, 4.0 × 3.1 × **2.1** | 8 (6 + 2 spare) | one per blade, three per wing: the blade turns on it, between two DIN 433 washers on the pivot column's M3 (`../../cad/wings/README.md`, "Three holes") | 2.10 tall, 21 layers |
| turntable sleeve, 4.0 × 3.1 × **4.1** | 4 (2 + 2 spare) | one per wing, through the leaf's 4.1 bore, clamped between the sector's hub and the M3 washer under the leaf (README, "turntable axle") | 4.10 tall, 38 layers |

Every tube stands upright on an **Orca 5 mm outer brim** with no supports, the same as the follower sleeves
(`../petg_1212`, `../wings_1209`). The brim goes round the outside only, so nothing goes into the bore.

**Why PETG:** it is the bearing surface, and the material is the mechanism (memory: PETG only where the material is
the mechanism).

## How the 0.45 wall prints solid

The wall is 0.45, roughly one nozzle width. Two ordinary perimeters can't fit in it, and with the classic wall
generator Orca failed the slice altogether (test slice, "slicing error for partplate 1"). So each tube is set to:

- **`wall_generator` arachne**, with **`outer_wall_line_width` / `inner_wall_line_width` / `initial_layer_line_width`
  0.45**: Arachne fills the wall with **one bead**, centred on its mid-radius (r 1.775). It doesn't lay two thin beads
  with a gap between them. Two beads would be 0.22 each, below Arachne's minimum bead (85 % of the nozzle), so it
  never splits the wall. `wall_loops` 2 is only an upper limit here.
- **`elefant_foot_compensation` 0** on the tubes: the profile's 0.075 would have shrunk the first layer to about a 0.30
  wall, thinner than that one bead.

Everything else comes from `../profiles_a1`: the 0.12 grip process, with the first layer at 0.2 and precise Z, and the
PETG filament, all byte copies in `profiles/`.

## Read back from the G-code

- OrcaSlicer 2.4.1, PETG 245 / 245 °C, bed 70 °C, Textured PEI Plate, flow cap 13 mm³/s, flow ratio 0.94.
- Fan off for the first 3 layers, then 50 % (M106 S125–127) to the end. Layers are slowed to at least 12 s each (down to 10 mm/s).
- Layers: the first is 0.20, then 0.12. Precise Z ends the bearing tubes at **2.10** (last layers 0.116) and the
  sleeves at **4.10** (last layer 0.132).
- **One wall bead per tube per layer**, centreline at r 1.756–1.774 on every layer, first layer included.
  - Orca's width for it reads 0.42 (0.40–0.45 round the loop). Its rounded edges reach about 3.97 OD and 3.13 bore,
    before PETG's usual spread.
  - The volume laid per 0.12 layer equals a 0.37-wide flat wall: one full bead, no gap, no infill.
- The plate's features are Brim, Outer wall and Custom (the start code) only: **no ironing (0 blocks), no support,
  no infill, no inner wall**. The profile's scarf seam is on, so each loop starts on a 10 mm ramp and leaves no seam
  blob.
- Brims: each tube's brim starts about 0.13 off the tube and reaches r 6.4.
- `../profiles_a1/check_plate.py`: OK. G29 levelling, the A1's own start, Textured PEI, 256 × 256, flow cap 13 and
  the grip start. Packed by `../bambu_repack.py`: zip tests clean, G-code byte-identical, md5 matches.

## Hand-finishing

1. Snap each brim off, then trim the stub round the tube's bed end with a knife and roll the tube on 400 grit. The OD
   has only about 0.07 a side in the blade's and the leaf's 4.1 bores (0.07–0.09 as sliced: about 3.93–3.97 OD), so
   any brim nub or first-layer flare will bind.
2. Check that each tube slides freely through a 4.1 bore. If it's tight, roll it on the grit again; don't open the
   aluminium.
3. **Bore:** if a tube binds on the M3, ream it by hand with a **3.1 or 3.2 drill** in a pin vise, turning slowly.
   PETG grabs at speed. A 3.2 leaves a 0.40 wall.
4. **Length:** measure each bearing tube against its blade. It must be the blade's thickness plus 0.05–0.15 (2.10
   against a 2.0 blade), or the column clamps the blade. Sand a long one flat on grit. Swap in a spare if one is short.
5. Grease the OD and the bore, as for the follower sleeves.
6. **Tighten the columns only snug.** At the wings README's "light 0.3 N·m" the tube's end carries 100–125 MPa. That's
   fine for brass, but well past PETG's yield of about 50 MPa: the tube would squash until the washers clamp the blade.
   Even "just past finger-tight" on a 2.0 key reaches about 0.15 N·m, about 50 MPa, so go by feel, not by a number:
   - **Pivot column:** tighten its M3 until the stack stops rattling, then swing each blade by hand. If any blade
     stiffens, its tube is crushing: back off until it swings freely again. Loctite 243 holds the nut, not the torque.
   - **Turntable:** the same with its M3 × 16: snug, then turn the wing through its swing; if it stiffens, back off.
     This sleeve's top end bears straight on the printed PLA sector hub (no washer fits there without eating the leaf's
     end play), which is one more reason to keep it snug.
   - PETG creeps under a steady load, so the preload relaxes over weeks. That's fine: the spacers set the blades' end
     float, and the Loctite keeps the nut on. If the blades still stiffen at the lightest snug, the brass tube is the fix.

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I make_layout.py            # tube meshes + layout_sleeves.json
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/sleeves.3mf $PWD/layout_sleeves.json
mv -n layout.json plate_boxes_sleeves.json; ./slice.sh sleeves
python3 -I ../bambu_repack.py sleeves_sliced.3mf Tube_sleeves_A1_PETG_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Tube_sleeves_A1_PETG_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```

Where the tools come from: `build_plate_blockers.py`, `project_settings.config`, `studio_settings_base.json` and
`make_studio_project.py` (names and profile set changed) from `../petg_1212`; `slice.sh` is the same, pointed at
`profiles/`; `profiles/` is `../profiles_a1` (machine, `process_a1_0.12_grip`, `filament_a1_petg`). The tube mesh is
written by `make_layout.py`, 128 facets round (1,024 triangles).
