# Eye mechanism print, 2026-12-04

Kai, 2026-12-04: "can you print off a new version of the eye mechanism, please? Whatever the latest
version is." He added: "make sure that you've got a good brim around everything", and said the version
in Fusion is fine as it stands, with no more checking needed.

**For the CNC oak front** (no printed front frame): `../eye_wood/README.md`, 2026-12-06.

## Newest: v3, the shape changes (2026-12-06; saved in Fusion as Eye Mechanism Small v66 on 2026-12-09, with the 8 Dec fixes)

Kai, 2026-12-06: "Go ahead" on the shape-change plan in `NEXT.md`. The design source is
`~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py` (edited in place, uncommitted in that repo). It is built
into the open "Eye Mechanism Small" v64 tab, unsaved. The master still links v63.

| file | parts | time | filament |
| --- | --- | --- | --- |
| **`ThirdEye_all_v3_A1_PLA.gcode.3mf`** | all of it: front frame, back cover, hatch, core, eyeball + 4 glue pins, yaw rod, yaw crank, both sockets, both links, **both lids** | 8 h 6 m | 99.6 g |

What changed, each behind a switch that rebuilds the old geometry when off:

- `BRD_FLAT`: the board is flat again at the floor the tilt pivoted on. The outside, the hatch's outer face and the
  loop don't move. Room under the hatch is 4.5 mm at the eye end, growing toward the USB end.
- `HATCH_DRAFTED`: the hatch tapers with the pad's 0.4 draft, so it matches its opening. Its screws re-centre at y
  ±26.37.
- `WIRE_SIDE_SLOTS`: two 3.5 mm slots a side (x 30–42 and 49–61) instead of the dia-4 holes.
- `SCREW_M3`: the four frame-to-cover screws are M3 countersunk into dia 4.0 × 6.5 heat-set insert holes:
  - (59, ±32) take M3 × 16;
  - (22, ±30) take M3 × 20;
  - the hatch's two M3 screws go into inserts too.

  The pitch axle stays M3 self-tapping, because a nut trap would leave 0.4–0.8 mm walls.
- **Stronger joints:**
  - the pitch-bearing patch is applied (`apply_pitch_bearing.py`: pitch servo +2 mm, bearing land 1.2 → 3.2 mm);
  - the `PIV_CLR` double assignment is fixed (the M3 axle bore is dia 3.2 again);
  - the lower lid's sleeve is r 3.2 → 3.5 with the upper lid's ears r 4.9 → 5.2, and the frame's ear cavity grew
    to match.
- `EYE_PRINT_FLAT`:
  - the core's ring, yaw arcs and yoke reach the boss's plane (z +4.5), so the flipped core stands on 560 mm² with
    no support (it was 2.6 mm²);
  - the eyeball's rim moved to z 4.5, so it prints rim-down on 160 mm² with no support;
  - its 0.7 mm tabs are now four separate glue pins (1.2 × 4.0 × 9.9) in sockets inside the rim;
  - a 45° funnel inside the dome carries the ceiling.
- Checks after the build, all in Fusion on v64:
  - `clash_c2`: the 5 known baselines only;
  - `verify_c2`: lids 12/12 clear; gaze 9 poses, ball seats only; clearance, 0 running gaps under 0.30 mm over 21 poses;
  - `asm_c2`: 21/21 drop in;
  - all six sketches fully constrained.

  Then `columns.py` (front frame: one new grid-artifact column at each new counterbore) and `walls.py` (no new
  thin skin; the back cover improved).
- Plate checks: `bed_grip` **every part is held**. `through_features`: clean except **one small support stack in
  each lid** (2.4 and 2.9 mm) inside an opening, to trim out after printing.

**Still needs support:** the two lids (domes; no pose gives more than about 45 mm² of rim) and the yaw rod (its
two joints sit at right angles, so no pose is flat). They print on tree supports. The back cover keeps its tree
supports in the cavities. The core, eyeball, hatch, pins and the rest print with none.

Files: `c2/v2/world`, `c2/v2/shell` in the eye repo (the v2 export; `c2/world`, `c2/shell` are still v63);
`build_v3/c2/print/parts` (posed: the hatch at x180 + y 11.5, the upper lid y +90, the lower lid x 120 + y −25,
the pins written flat); `layout_one_v3.json`; `./slice.sh eye_one_v3 process_thirdeye_smooth_0.12_noiron`. The
plate renderer's labels ("raft", "tabs down", "front ironed") are fixed text in its code, not this plate.

## v2, 2026-12-06 (print settings only, v63 geometry)

Kai's notes after printing the brim plate (`NEXT.md`, the print-settings points), applied to the same
v63/v64 geometry:

| file | parts | time | filament |
| --- | --- | --- | --- |
| **`ThirdEye_all_v2_A1_PLA.gcode.3mf`** | all 11, as on the brim plate | 7 h 14 m | 92.5 g |

- **Battery cover (`board_hatch`) printed flat:** rotated 11.4° (the v58 board tilt) so the whole plate lies
  on the bed, 2733 mm² of contact. No support; only the strap loop's slot roof bridges, about 20 mm.
- **Back cover:** 25 % gyroid and 8 top layers, was 5 % lightning and 5. Kai's PCB floor was caving in.
- **Tree supports** on the core, eyeball and yaw rod (the core and eyeball were grid). The back cover keeps its
  trees. No brim rings round supports.
- **Normal brims:** 5 mm on the shells, hatch, core, eyeball and yaw rod; 3 mm on the links, crank and sockets.
- **No ironing:** `profiles/process_thirdeye_smooth_0.12_noiron.json`, and every `ironing_*` override dropped.
  The gcode has 0 ironing moves. The renderer's "front ironed" label is fixed text.
- Checks: `pack_ready` ok, `bed_grip` **every part is held**, `through_features` **no support in any
  through-feature**. Previews: `ThirdEye_all_v2_preview.png`, `ThirdEye_all_v2_layer1.png`.
- Rebuild: `build_v2/c2/print/parts` (the eye's parts with the hatch re-posed), `layout_one_v2.json`, then
  `build_plate.py` with `THIRDEYE_ROOT=build_v2`, then `./slice.sh eye_one_v2 process_thirdeye_smooth_0.12_noiron`.

The shape changes in `NEXT.md` (wire slot, M3 inserts, tapered hatch, flat board, stronger joints, no supports
anywhere) are design changes to the eye's source and are not in this plate.

## The brim plate, 2026-12-04

Kai, 2026-12-04, after seeing the two plates: "Can you not put like all of it onto one plate?" It fits:

| file | parts | time | filament |
| --- | --- | --- | --- |
| **`ThirdEye_all_brim_A1_PLA.gcode.3mf`** | all 11: front frame, back cover, board hatch, print-in-place core, eyeball, yaw rod, yaw crank, both horn sockets, both links | 6 h 42 m | 82.9 g |

A1, Textured PEI Plate, Bambu PLA Basic, 0.12 mm. The shells sit as a row along the back, and the mech
parts take the same layout and the same brims as on their own plate. Brims stay at least 3 mm apart
and at least 4 mm from the bed edge. Same checks, all clean. Previews: `ThirdEye_all_brim_preview.png`, `ThirdEye_all_brim_layer1.png`.
The cost the eye project weighed on 25 Nov still holds: one loose part can ruin the whole 6¾ h run
rather than a 2 h plate. The brims are there to stop that happening.

## Or the same parts as two plates

A1, Textured PEI Plate, Bambu PLA Basic, 0.12 mm. Either order.

| file | parts | time | filament |
| --- | --- | --- | --- |
| **`ThirdEye_shells_brim_A1_PLA.gcode.3mf`** | front frame, back cover | 4 h 38 m | 56.3 g |
| **`ThirdEye_mech_brim_A1_PLA.gcode.3mf`** | board hatch, print-in-place core, eyeball, yaw rod, yaw crank, both horn sockets, both links | 2 h 12 m | 26.7 g |

Previews: `*_preview.png` (labelled top view) and `*_layer1.png` (the first layer by feature).

**Not on either plate: the two lids.** Neither has a usable first layer in any orientation (the upper
lid stands on a 52.8 × 0.19 mm knife edge), so a brim has nothing to hold. That needs a design
decision in the eye project, not a slicer setting: `~/Downloads/ThirdEye_v6_STL/HANDOFF.md` §8b,
`claude_code/COMPACT_LAYOUT_STUDY.md` §83.

## Which version

`Eye Mechanism Small` (the compact line). The master links v63; v64 (2026-11-26, "User Saved") is a
re-save with no design change (`../master/docs/handoff.md`). The design source,
`~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py`, and its exported parts
(`c2/print/parts/`) have not changed since v63. The parts here are those STLs, in the
eye project's settled print poses. Nothing in the eye project or in Fusion was changed or saved.

Starting point: the eye project's `ThirdEyeSmall_SHELLS_v69` + `MECH_v69` split, the plates made after
the 25 Nov failure (`c2/print/README.md`). Every per-part setting carries over: lightning infill and
ironing on the shells, grid support cradles under the core and hatch. The global settings in the
gcode headers are identical to the v69 slices. What changed:

## The brims

- **Every part has an outer brim**: 10 mm on the two shells; 8 mm on the hatch, core, eyeball and
  yaw rod; 5 mm on the links, crank and sockets. In v69 the links had none and the crank and
  sockets had 3 mm. The mech plate is re-spaced into two rows so that no brims merge (at least 3 mm
  apart, and at least 4 mm from the bed edge).
- **Brim on the cradles.** Four parts stand mostly on support, not on their own first layer: the
  core (4 mm² of its own), the hatch, the eyeball and the yaw rod. A brim only wraps a part's own
  first layer, and Orca never brims normal supports, so the cradles had no brim at all.
  `support_brim.py` traces each cradle's first-layer outline from a slice and writes a one-layer
  (0.2 mm), up-to-8 mm ring (`brim_<part>`) whose inner edge is that outline. Its first wall fuses to
  the cradle, so it peels off with the support. Measured on the final gcode: each ring runs within
  0.6 mm of 86–100 % of its cradle's outline (the eyeball's ring is cut back where it would meet the
  core's), and no two objects' lines overlap.
- **The eyeball and yaw rod are on grid supports**, as the core and hatch already were, not
  the profile's tree supports. Two reasons: Orca's tree-support brim settings are ignored here
  (`tree_support_brim_width` 8 changed nothing), and any extra object near a tree support makes this
  OrcaSlicer CLI crash (exit 155), even an open ring 1 mm away. With `support_critical_regions_only`
  kept, the grid version uses less support under the eyeball than the trees did (6511 against 9635
  points). It passes `through_features.py`: no support grows up a bore.

Checks run on both packed files: `pack_ready.py` (zip, gcode md5, thumbnails),
`audit/bed_grip.py` (**every part is held**) and `audit/through_features.py` (**no support in any
through-feature**), all from `~/Downloads/ThirdEye_v6_STL/claude_code/tools/`. They need numpy, scipy
and matplotlib: `~/.local/share/crown-gaze-venv/bin/python -I` has all three; crown-cad lacks matplotlib.

## Rebuilding

The profiles in `profiles/` are fully flattened: the exact files the eye project's MCP slice made
for v69 (flow 21, not the 2 mm³/s fallback). `slice.sh <plate>` runs the OrcaSlicer CLI on them with
`--curr-bed-type "Textured PEI Plate"`.

1. Shells: `build_plate.py eye_shells.3mf layout_shells.json`, with `THIRDEYE_VER=c2`, then `./slice.sh eye_shells`.
2. Mech, pass 1 (no rings): `build_plate.py` on `layout_mech_normal.json` (writes `layout.json`; renamed
   `plate_boxes_mech_normal.json`), then `./slice.sh eye_mech_normal`.
3. `support_brim.py eye_mech_normal_sliced.3mf layout_mech_normal.json plate_boxes_mech_normal.json build_final/c2/print/parts`
   writes the rings and a POS/OVR fragment. Merge it into the layout → `layout_mech_final.json`.
4. `THIRDEYE_ROOT=build_final THIRDEYE_VER=c2 build_plate.py eye_mech_final.3mf layout_mech_final.json`,
   then `./slice.sh eye_mech_final`.
5. `pack_ready.py`, `bed_grip.py`, `through_features.py` on the packed file.

The one plate is the same procedure with the shells added: `layout_one_normal.json` (mech POS plus the
shells at y 222.5) → `eye_one_normal` → `support_brim.py ... build_one/rings only=board_hatch,core_pip,eyeball,yaw_rod`
(the `only` keeps the back cover out: its support is inside its own walls and brim, so it needs no ring, and
it is on tree supports) → `layout_one_final.json` → `eye_one_final`, with `THIRDEYE_ROOT=build_one`.

Adding the rings widens the layout, so `build_plate.py`'s recentring moves every object by the same
small amount. The cradles move with their parts, which is why the rings still meet them, and why
step 5 is measured on the final gcode rather than taken from step 3.

`superseded/` holds the steps on the way: the plate with brims on the parts only, the tree-support
attempts, and the tree-brim profile that had no effect.

## Stone holders, checked 2026-12-06

Kai, 2026-12-06: "can you prepare the stone holders for printing".
**`~/Downloads/ThirdEye_v6_STL/stones/print/ThirdEyeStones_v12_A1_PLA.gcode.3mf`** is ready as it stands. It holds all
eight holders (four bezels, four prong carriages) and takes 1 h 52 m 32 s, 14.10 g PLA, 0.12 mm, textured PEI. It already
matches Kai's print settings: no ironing (0 ironing moves), tree supports, 3 mm outer brims, flow 21.
- `bed_grip`: every part is held.
- `through_features` (pointed at `stones/print/parts`): six clean. `bezel_moon_white` and `carriage_green` have tree
  branches under their rings with nothing directly above them, which is cosmetic: expect a few support marks under those two rings.
- The frame's mounting ring (12 M2 threads on r 30.25, dia 5 pads) is unchanged by the 2026-12-06 frame edits.
- Still Kai's calls (`claude_code/stones/MEASURING.md` §6, §8): which four holders go on at once (only four fit), and
  whether to re-photograph the star stone so its last arm can be traced.
