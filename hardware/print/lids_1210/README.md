# Eyelids, clean reprint (2026-12-10)

Kai, 2026-12-10: "My current printed versions of the eyelid are a bit rough because of where the supports were. Can
you make a version that can be reprinted that's much cleaner?"

## Print this

**`Lids_clean_A1_PLA_bbs.gcode.3mf`**: both lids, **1 h 34 m, 11.7 g PLA**, 0.08 mm layers (first layer 0.2),
textured PEI, no ironing, the grip start from `../overnight_1211` (slow, 225 °C, fan off for 3 layers). Not yet printed.

![pose and support contact](Lids_supports.png)

## The meshes: the same lids as now

They are the v3 lids from `../eye/build_v3/c2/print/parts` (`upper_lid.stl` 2026-12-06 12:40, `lower_lid.stl` 12:37).
Those lids were on `ThirdEye_all_v3`, and Kai's 2026-12-08 notes about the lids were written after he printed that
plate (`../eye/NEXT.md`). `../eye_wood` and `../eye_back` carry the same two meshes (only the STL header differs, 0.000 mm
apart). So does the eye export `~/Downloads/ThirdEye_v6_STL/c2/v2/world`, which is the copy used here because it is in
the eye's own frame. The Oct 20 lids at the top of `ThirdEye_v6_STL` are the older v63 shape and were not used.
The posed lids are a rigid move of those meshes (0.00000 mm error), so the geometry is unchanged.

## What changed

| | v3 plate (what he has) | this plate |
| --- | --- | --- |
| pose | upper lid upright on one ear (pivot axis vertical), lower lid tilted | both lying with the pivot axis level and the dome up |
| outer face | the lower half faced down, so tree supports landed on it | every part of it faces up, so nothing can land on it |
| supports | tree, anywhere | normal "snug", build plate only, only under the inner face and the clips; 40 blocker boxes along each lid's two edges |
| layers | 0.12 | 0.08 (less stepping on the dome), outer wall and top skin 60 mm/s |
| bed | 5 mm Orca brim on the ear | a modelled one-layer pad under each ear (the brim) |

**The pose.** Each lid is a band of a sphere (r 24.4–25.9 upper, 22.6–24.1 lower) that pivots on the x axis. Lying
dome-up with the axis level, every point of the outer face is above the sphere's centre, so it faces upward. The lid is
turned so its leading edge leans 40° (upper) or 38° (lower) from vertical:
- The inner face beside the leading edge slopes more than the 30° support threshold, so supports stop short of the edge.
- The edge face overhangs only 50–52° from horizontal and prints without support.
- The trailing edge takes the rest of the turn: 28° upper, 14° lower. It faces +Y, where the seam goes.

**Why normal supports, not tree:** with tree supports, branches ran up just under the leading edge and touched its
inner corner, even with blockers (17–46 contact points per lid in three tries). Normal snug columns stand straight
under the inner face and touched no edge.

## Where support touches (from the G-code, `check_gcode.py`)

| | outer face | leading edge | trailing edge | inner face | ears and clips |
| --- | --- | --- | --- | --- | --- |
| upper lid | 0 | 0 (closest 0.50 mm, not touching) | 0 | 1541 points, a patch about 20 mm across at the crown | 30 |
| lower lid | 0 | 0 (closest 0.39 mm) | 0 | 1154 points, a patch at the crown | 197, under the crank-end clip |

"Touching" means a support line with the lid's face less than 0.27 mm above it (the 0.16 Z gap plus one layer).
- The outer face has no overhang wall and no bridge. All of its paths are outer wall, plus a little top skin at the crest.
- Inner-face faces under 30° from flat are fully supported (100 % upper, 98–99 % lower). From 35° on they print
  unsupported, as 40–55° overhangs. That is a little rougher, on a hidden face.

**Seam:** set to the back. Most layers start on the trailing edge, but two short stretches land on show faces, softened by the
profile's scarf seam:
- a line on the leading edge near its top, about 2 mm tall (z 21–24), where the two sides of the dome join;
- a line at the back of the crest, in the top 6 mm.

## After printing

1. **Pads.** Bend each green pad off the bed with the part. They hold the lid by one tip of each ear's clip. The clip's
   other tip hangs 0.7 mm (upper) or 0.8 mm (lower) above the bed, over the pad, and may sag onto it. Cut them off at the clip tips with flush cutters, then file the tips back to the arc.
   Nothing else touches a pad.
2. **Support block.** Pull it straight down out of the dome: everything under the dome is open from below. Then pull
   the small supports from under the lower lid's crank-end clip (the C at the far end of the sleeve) and from the clip
   undersides.
3. **Inner face patch.** Sand the support patch at the crown smooth (400 grit, or scrape it with a deburring blade). This
   matters most on the **upper** lid: its inner face runs 0.30 mm over the lower lid's outer face (24.4 vs 24.1).
   The eyeball (r 20.0) is 2.6 mm inside the lower lid. Check by sliding the two lids over each other by hand
   before fitting.

## Reusing the parts on another plate

`build/c2/print/parts/upper_lid.stl` and `lower_lid.stl` are posed exactly as they print, pad included, with their
min corner at 0. Use them with these per-object settings (the `OVR` in `layout_lids.json`), with the 40 blocker
boxes per lid from its `BLOCKERS` (in each part's own coordinates), and with a 0.08 process:

```json
{"enable_support": "1", "support_type": "normal(auto)", "support_style": "snug", "support_on_build_plate_only": "1",
 "support_threshold_angle": "30", "brim_type": "no_brim", "support_top_z_distance": "0.16",
 "support_interface_top_layers": "3", "support_interface_spacing": "0.2", "support_interface_pattern": "rectilinear",
 "support_object_xy_distance": "0.5", "seam_position": "back"}
```

`build/bare_*.stl` are the same placement without the pad.

## Rebuild

```bash
PY=~/.local/share/crown-cad/bin/python
$PY -I pose_lids.py; $PY -I make_foot.py; $PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/lids.3mf $PWD/layout_lids.json
mv layout.json plate_boxes_lids.json; ./slice.sh lids process_lids_0.08_grip filament_pla_grip
$PY -I check_gcode.py lids_sliced.3mf lids.3mf          # contact report -> build/contacts.npz
~/.local/share/crown-gaze-venv/bin/python -I make_picture.py
python3 -I ../bambu_repack.py lids_sliced.3mf Lids_clean_A1_PLA_bbs.gcode.3mf
```

`profiles/process_lids_0.08_grip.json` is `../overnight_1211`'s grip profile with these changes:
- 0.08 layers;
- outer wall and top surface at 60 mm/s;
- support Z gap 0.16, 3 interface layers at 0.2 spacing, XY gap 0.5;
- seam at the back.

`build/trials` holds the tree-support and seam trials.

## Check (2026-12-10, independent) and the one change after it

A second reviewer measured the sliced file: no support under either outer face; the upper lid's leading edge clear by
0.44 mm; geometry a rigid move of the source plus the two pads. It found the flanks of 2-3 interface lines 0.17-0.24 mm
under the inner corner of the **lower** lid's leading edge. Wider edge blockers (1.6 mm, tried) did not move them, so the
lower lid's support Z gap went from 0.16 to 0.24 (`make_layout.py`): the nearest line centre is now 0.44 mm below that
edge, and the lower lid's inner face is held less tightly, so its support comes away more easily. The file above is the
re-sliced one; the first is `superseded/Lids_clean_A1_PLA_bbs.PRE-LOWER-LEAD-FIX.gcode.3mf`.

Still true, and untested on the printer: each lid is joined to its pads only through one clip tip per ear, and rests on
its support block until the shell starts at about 6 mm up. On the card: `LIDS_A.gcode.3mf` (`../card_1210`).

## Bambu Studio (2026-12-11)

- **What happened:** Studio 02.05 crashed twice opening the sliced plate. It segfaulted re-reading our Orca G-code (see
  the bambu-a1-printing skill).
- **The fix:** `lids_studio.3mf` is the same plate unsliced, written in Studio's own layout by `make_studio_project.py`.
  Open it in Studio, slice, and print over the network.
  - Meshes, positions, per-object settings and the 80 blockers are unchanged from `lids.3mf`.
  - The settings start from Studio's own saved copy (`studio_settings_base.json`). Where Studio changed this plate's
    values, the profile's are put back. Among them: 225 °C first layer and the fan off for 3 layers.
  - Not yet opened in Studio by me: Kai is the first to try it.
  - **The pink stone's cradle rides along** (Kai, 2026-12-11), at x 200, y 128 beside the lids.
    - Its mesh is the stone cups plate's own (`../stones`, the STL there is damaged).
    - Its settings are the stones plate's: tree supports from the bed under the rim, plus a 5 mm brim.
    - It prints at the lids' 0.08 layers, so slower and smoother than its first print at 0.12.
- **Builder bug found on the way:** `build_plate_blockers.py` numbers each object's blocker sub-objects from 200 + 10 × n.
  So the upper lid's 200–239 and the lower lid's 210–249 overlap, 30 ids in common.
  - Orca finds them by file, so its slices are right.
  - Studio finds them by id, and its re-save of `lids_sliced.3mf` left the lower lid's blockers 75 mm from the lid.
  - `make_studio_project.py` numbers every part uniquely. The builder itself is not fixed yet; it is copied into
    other print folders.
