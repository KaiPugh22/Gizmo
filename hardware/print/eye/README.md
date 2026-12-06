# Eye mechanism print, 2026-12-04

Kai, 2026-12-04: "can you print off a new version of the eye mechanism, please? Whatever the latest
version is." He added: "make sure that you've got a good brim around everything", and said the version
in Fusion is fine as it stands, with no more checking needed.

## Print this one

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
