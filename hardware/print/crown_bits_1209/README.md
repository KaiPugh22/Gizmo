# Crown bits, 2026-12-09

Kai, 2026-12-09: "a plate with just the latest gimbal, and nothing else, and then another file which is pendant back
for milled shell, 4 stone cradles, but none of my friend's stuff. And yeah, any the other little bits that I need, but
none of my friend's stuff."

## The two files

1. **The gimbal alone:** `../eye_fix/Gimbal_master_brim_A1_PLA.gcode.3mf`, **39 min, 5.3 g**.
   - **Brim:** a modelled 5 mm brim on the outside only, never in the print-in-place gap. Orca's own brim rings the
     inner yaw member.
   - **Cooling:** the slow-down filament, so the fork's small top layers cool (`../eye_fix/README.md`).
   - It is the core the crown master names (`fusion_master.py`, `GIMBAL_PRINT` → `../eye_fix/build_master/core_native.stl`):
     the M3 bolt through the left stub, v63's shorter pitch side, and a 0.40 print-in-place gap.
   - No brim, no supports. The mesh is unchanged since 2026-12-08.
2. **This plate:** `CrownBits_A1_PLA.gcode.3mf`, **3 h 56 m, 46.5 g PLA**, 0.12 mm, textured PEI, no ironing.
   **Brims:** 5 mm outer, 3 on the pins. Kai, 2026-12-09: "The A1's having bed adhesion issues ... update the crown
   bits to have a brim". The no-brim slice is `superseded/CrownBits_A1_PLA.NO-BRIM.gcode.3mf`.
   **Light cradle meshes** since the A1 hung on the first file (below). That file, 10.8 MB, is
   `superseded/CrownBits_A1_PLA.HEAVY-HUNG.gcode.3mf`. This one is 6.3 MB.

![this plate](CrownBits_preview.png)

| part | from | supports |
| --- | --- | --- |
| `pendant_back` | `../../cad/pendant/stl/pendant_back_machinable.stl`, the back for the milled shell, outer face down | none |
| `cradle_green/yellow/gray/pink` | `../stones/stl/` (insert holes, 0.25 jaw steps, LED press bore). The master's cups now build the same seats | tree, under the cup rims |
| `led_cap_1..4` | `../stones/stl/led_cap.stl` | none |
| `pitch_seat` ×2 | `../../cad/master/eye_back_split/print/eye_pitch_seat.stl` (one spare) | tree, critical only |
| `saddle` | the master's saddle, top face down | tree, with **blockers over its two band-bolt holes**; 40 % gyroid, 4 walls |
| `eyeball_pin_1..4` | `../eye_fix/build/c2/print/parts/`, the stepped glue pins, which fit the master gimbal's slots | none |

The parts are the posed STLs from `../mixed_1209/build`, with the cradles lightened by `lighten_cradles.py`. None
of the friend's parts are here: one of each is on `../friend_1209`.

## The A1 hung on the first file (2026-12-09)

Kai: "It won't start properly. It will just hang."
- **What matched:** the file matched the v3 eye plate, which printed, in everything the printer reads. That covers
  the G-code header, printer profile, bed type, G-code checksum, package layout, thumbnails and object list.
- **The difference:** the four cradle meshes inside it. Each was 105–131k triangles, 40 MB of model in all. The
  heaviest part on the v3 plate was 13.7k.
- **The fix:** `lighten_cradles.py` simplifies each cradle within 0.005 mm using manifold3d. The cradles come out
  at 17–25k triangles. The worst deviation, sampled both ways, is 0.011 mm, below the slicer's own 0.012 resolution.
  The meshes are still watertight, and volumes match to 0.15 mm³.
- **The new file:** 6.6 MB of model and 26.6 MB unpacked (v3: 40.5 MB). The G-code is the same plate: the same
  bed grip figures, the same first-layer support clearance, and print time within 16 s.
- **Not confirmed:** that the A1 starts it. If it still hangs, the next thing to try is the 18 MB G-code.

**Fixes after an independent check of the first slice:**
- **Saddle:** its two band-bolt holes lie horizontal in this pose, and tree branches grew right through them. Now
  two support blockers cover the holes and their countersinks (`BLOCKERS` in `make_layout.py`, read by
  `build_plate_blockers.py`, a copy of the eye tool that takes boxes in each part's posed coordinates). The G-code
  has no support left in them.
- **Cradles and saddle:** the tree support's first layer was a solid pad ringing each spigot 0.2 mm off, in effect a
  brim welded to the spigot's bed edge. The spigot fits its ring bore with only 0.2 clearance. Now
  `support_object_first_layer_gap` is 1.2 per object (with the tree auto-brim off and XY distance 0.5 on the
  cradles), and the nearest first-layer support is 1.22 mm from every spigot and 1.27 from the saddle.
  **Re-measured 2026-12-09, following the G2/G3 arcs:** the support lines' centres are 0.91–0.93 mm from the
  spigots' outer-wall centrelines, about 0.5 mm edge to edge. That is the 0.5 XY distance. The figure is the same on
  the heavy and the light slices. The 1.22 above was measured some other way.
- **Glue pins:** four eyeball pins added. Four from the last plate may now be glued into the wrong gimbal, and the
  new gimbal needs four.

**Checks:**
- `bed_grip`: **every part is held**, the pitch seats included now that they have brims (280 mm² each).
- The cradles' brims are small, 66 mm² each. Their tree supports' bases fill the ring round the spigot, about
  0.5 mm off it. If a brim leaves a lip on a spigot's bottom edge, take it off: the spigot has only 0.2 mm in its bore.
- `through_features`: no support in any through-feature.

**Left off:**
- **The ear caps and the pendant bead:** Kai removed both from the master on 2026-12-09 ("remove the A caps for
  now ... You can get rid of the pendant bead", `../../cad/master/docs/handoff.md`).
- **The eyeball:** Kai has a good one.
- **The new long band:** different process, its own plate.

## Rebuild

The posed parts come from `../mixed_1209/build/c2/print/parts` (run its `place_parts.py`) and, for the pins,
`../eye_fix/build/c2/print/parts`. Copy them into `build/c2/print/parts`, then:

```bash
<python with trimesh + manifold3d> -I lighten_cradles.py   # reads ../stones/stl, writes the light cradles
<python with trimesh> -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 python3 build_plate_blockers.py $PWD/crown_bits.3mf $PWD/layout_bits.json
mv layout.json plate_boxes_bits.json
./slice.sh crown_bits process_thirdeye_smooth_0.12_noiron
```

Then pack the plate with `pack_ready.py` and check it with `bed_grip.py` (gaze venv).

## Bambu-style copy (2026-12-09, evening)
`CrownBits_A1_PLA_bbs.gcode.3mf` is the file to print. It has the same G-code as `CrownBits_A1_PLA.gcode.3mf`,
repacked by `../bambu_repack.py` the way Bambu Studio 02.05.00.66 writes a sliced A1 plate:
- version 02.05.00.66 instead of 02.06.00.51;
- `printer_model_id` N2S;
- no meshes inside.

Why it was tried, and what to check if it still hangs: the `bambu-a1-printing` skill. Not confirmed on the printer yet.
