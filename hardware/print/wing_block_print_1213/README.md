# Wing blocks printed in PLA (input for the 1213 PLA plate)

Kai, 2026-12-13: "can you add the the back caps of the wing spread servo? Add that to the print plate as well."
Asked which part: "the oak back, but I have it so it's printable instead."

This folder holds the parts list for that request. It is not a plate. The plate job (the 25T pinion plate,
`../pinion_hub_1213/`) merges these parts in. Nothing in the design changed: each STL here is the design STL turned
over and moved to the origin.

## Reading

- **The part is the wing block,** `block` / `block_L` (58.6 × 33.5 × 20). It is the oak part that holds the fan
  (spread) servo in a pocket cut from the front. Its back, the servo boss's floor, is what the wings README calls the
  "back cap": "the back cap (the oak block's back, its boss's floor)" (README, "Kai's wing list", item 4). You print it
  in PLA instead of milling it in oak, one per wing, plus a spare of each if the plate has room.
- **BUILD-PLAN says "wing blocks are done in Metal" (2026-12-12).** Nothing in the design supports that for this part.
  `wings.py` has no metal block: `block` is oak only (`wings.json`: "oak, milled (Z1), 20 thick"). The part that is
  aluminium is the base plate, `base_frame`, and the README still calls it "the old printed block; keeps the name".
  The full quote in `cnc/wing_oak/README.md` goes on: "So now I'm looking at the servo blocks". The likeliest reading
  is that the metal remark was about the base plates, and the fan servo's oak block was never made. That fits
  today's request to print it.
- **The other part it could be:** the oak **servo cap**, `cap_servo` (37.3 × 35 × 19.5). It sits under the *swing*
  servo, not the spread servo, and is still on the oak list (`cnc/wing_oak/nc/servo_caps`). It is not built here.
  If Kai meant that part, it needs its own pose: its ramp and the leaf pilots go up.

## Files

| file | what |
|---|---|
| `parts/block_R.stl`, `parts/block_L.stl` | print pose, 6784 triangles each |
| `wing_block_parts.json` | one row per part: source, md5s and dates, quantity and spare, footprint, height, mesh health, Orca overrides (`ovr`), support blockers, hand work, the test slice |
| `pose.png` | both blocks as posed, with the blockers and the pocket; the first layer with the brim box |
| `tools/prep.py` | makes the STLs and the json from `cad/wings/stl` (crown-cad python, about 5 s) |
| `tools/picture.py` | `pose.png` (crown-gaze-venv python) |
| `tools/prep_report.json` | the overhang areas, the bed-face loops and every feature's box in the posed frame |

## Source: the current design

- **Sources:** `cad/wings/stl/block.stl` (md5 `b3d58ca4…`) and `stl/left/block_L.stl` (`62125c3e…`), both written
  2026-12-11 15:22, the same time as `step/block.step` and `step/left/block_L.step`.
- **Unchanged since the overnight list:** `block.stl` is byte-identical to the copies in
  `superseded/overnight_2026-12-11/` and `superseded/parallel_2026-12-11/`.
- **Checked against the code:** `wings.py` was edited at 17:06, after that export. So `block_part()` was rebuilt from
  today's `wings.py` in scratch and exported the same way. Both sides came out with the same 6784 triangles, 0.0 mm
  from the design STLs at every vertex, and a volume of 11046.6 mm³, matching `wings.json`.
- **The STL is the current block.**

## Pose

**Turned over about x: the front face on the bed and the back cap on top.** The front face carries the servo tabs,
the arm's countersinks and the tab pilots. In the design STL it is z 20. The design is unchanged; this is a
rotation only.

- **Why this way up:** the front face is the full 58.6 × 33.5 outline and dead flat (1108 mm² on the bed). In this
  pose everything else needs no support:
  - the 6 mm plate is on the bed;
  - the boss rises from the plate and tapers to its floor (the flare and the 45° bevel lean inward going up);
  - every hole is vertical;
  - the column countersinks open upward, on the plate's back face at z 6;
  - the lead slot opens upward through the back cap;
  - the 1.2 tab-end chamfer faces up.
- **The other way up:** with the back cap down, the boss floor (about 10 × 22) would be all that touches the bed,
  and the whole 6 mm plate would overhang 14 mm up. That pose is not usable.
- **What sits on the bed face:** the servo pocket's mouth, the two Ø1.6 tab pilots, the four M3 holes (the arm pair
  with its Ø6.3 countersinks) and the follower-head groove (1.0 deep). Each is a closed hole inside the outline: the
  bed face has one outer loop and eight inner loops. So the outer brim can't run into any of them.
- **The back cap is the top surface.** The design has no engraving on it (the three stars are only in the oak CAM,
  `cad/wings/engraving/cap_back.json`).

## Supports

**Supports are needed in one place: inside each servo pocket.** The pocket's floor as designed is a 13.2 × 23.8
ceiling 15.9 up.

- **What the test slice did:** Orca bridged most of the ceiling across the 13.2. It put one support patch, about
  5.5 × 10.7, at the lead-slot end, where the slot breaks the bridge's anchor. The patch runs from the bed up to
  z 15.8, under three interface layers.
- **Removal:** the pocket is open at the bed, so the support pulls out through its mouth.
- **Settings:** `normal(auto)`, snug, on the build plate only, threshold 25°, top/bottom z gap 0.2. These are
  plate_1212's lid settings with the gap set to the 0.20 layer.
- **Support blockers** (as `plate_1212` used them) cover each hole and the groove, never the pocket:

  | blocker | covers |
  |---|---|
  | `tab_pilot_1`, `tab_pilot_2` | the Ø1.6 blind pilots, open at the bed, ceiling at 6 |
  | `arm_hole_1`, `arm_hole_2` | the M3 holes and countersinks the block screws down through |
  | `column_hole_1`, `column_hole_2` | the M3 × 30 column holes |
  | `head_relief_groove` | the follower head's groove on the bed face |

  They are boxes in each part's posed-STL coordinates, `[x0, x1, y0, y1, z0, z1]`. That is the format
  `plate_1212/build_plate_blockers.py` reads from a layout's `BLOCKERS`. **Without the blockers, Orca fills the
  groove** (test slice: support at z 0.2–0.8 there). The pilots and holes are blocked so they stay clean if the plate
  changes the support settings.
- **One small ledge is left unsupported, as it should be:** 9.5 mm² at z 7, 0.7 wide, where the tab-end chamfer cut
  clips the boss. It hangs over the block itself (a wedge gap of 0.6 at most), so build-plate-only gives it no support.
  It prints as a short overhang.

## Settings (per object, `ovr` in the json)

- **Material and process:** PLA, `process_a1_0.20_grip` (functional), `filament_a1_pla_grip`, from `../profiles_a1/`.
- **Walls and infill:** 4 walls, 40 % gyroid.
- **Brim:** Orca `outer_only` 5 mm, gap 0. This part has no print-in-place gap and no bed-face opening that reaches
  the outline.
- **Supports:** as above.
- **Ironing and seam:** `ironing_type` "no ironing", so the plate's profile can't turn ironing back on. Seam at the
  back.

## Test slice (scratch only, not a plate)

- **What was sliced:** both blocks alone, with these overrides and blockers. Built with plate_1212's builder and
  sliced with OrcaSlicer 2.4.1 on the CLI using the profiles_a1 set.
- **Result:** 1 h 19 m 43 s and 22.5 g for the pair (1 h 13 m of model time). `check_plate.py`: OK (no ironing, G29,
  Textured PEI, flow cap 21).
- **Every support extrusion was inside the two pockets.**
- **Estimate for four blocks:** about 2 h 30 m and 45 g on top of the plate.

**Note for the plate builder:** `build_plate_blockers.py` writes its own `layout.json` next to the 3MF it makes. If
your layout file sits in the same folder under that name, it gets overwritten.

## Footprint

| part | qty | x × y × h | with the 5 mm brim |
|---|---|---|---|
| `block_R` | 1 (+1 spare) | 58.6 × 33.5 × 20.0 | 68.6 × 43.5 |
| `block_L` | 1 (+1 spare) | 58.6 × 33.5 × 20.0 | 68.6 × 43.5 |

- **Area:** 2984 mm² per block with its brim. That is 5968 mm² for the pair and 11937 mm² with both spares, on the
  65536 mm² bed.
- **Height:** 20.0, the tallest PLA functional part on the plate (the sectors are 12.5).
- **If space runs short,** drop the spares first. They are tier 2 in the json.

## Hand work (what Kai drills or fits)

None of the block's holes needs a printed-part size change:
- the M3 holes are clearances;
- the M2s self-tap into 1.6 pilots, the project's M2 pilot size in PLA as well as oak (`print/stones`);
- the M3 inserts that hold the block are in the sector's arm, and the column nuts are in the front cap.

An M2 insert in the tab pilot would leave 0.9 of wall at the tab end, so the pilots stay pilots.

1. **Brim and edges:** snap the brim off. Deburr the bed-face edges, the pocket's mouth (the first layer lips into
   the servo's 0.5 side clearance) and the groove's edges (0.3 clearance to the follower head).
2. **Support:** pull the support patch out of the servo pocket.
3. **Tab pilots:** run a **1.6 drill** down both to **6.0** (printed holes come out under size). The pilot nearer
   the end face, at y 2.5 as posed, has 1.7 of wall; four walls make that solid PLA. Drive the M2 × 8 gently.
4. **M3 holes (Ø3.4 drawn):** no drilling. Check that an M3 passes all four. There is no 3.4 drill on the list; a 3.0
   cleans out a burr.
5. **Countersinks** are printed as drawn (90°, Ø6.3).
   - The arm pair is on the bed face: trim the first-layer lip so the M3 × 10 heads sit flush.
   - The column pair is on the plate's back face at z 6: the layers step it, and the M3 × 30 heads seat on the steps.
6. **Servo seat:** the pocket's floor is bridged, and a bridge can sag up to about 0.3. The pocket is drawn 15.9
   deep for a 15.6 body, but at 0.20 layers the bridge prints as the 16.0 to 16.2 layer (the 16.0 layer is walls
   only; read back on `../wing_pla_1213`, its README "Read back from the G-code"). So the servo has 0.4 under the
   bridge's underside: a 0.3 sag still leaves 0.1. Drop the servo in: if the tabs don't sit flat on the face,
   scrape or sand the floor.

## Open questions

1. Is the wing block the part Kai means? The other candidate is the swing servo's oak cap, `cap_servo`, which is still
   on the oak list. And is any metal block actually made (BUILD-PLAN, 2026-12-12)?
2. Should the back cap carry the three stars (`cad/wings/engraving/cap_back.json`, 0.45 deep) as a printed deboss?
   It is the top surface in this pose, so it would print cleanly. It is not in the STEP/STL and was not added.
3. Are the spares wanted if the pinion plate is tight?
