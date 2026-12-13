# Strong eyelids, pivot axis up (2026-12-13)

This is the print plate for `../lids_strong_1213`. That folder thickened the clip hoops where they join the gimbal; its
README covers what was added and why.

- **Pose:** each lid stands on its pivot axis, so every clip hoop lies flat in the layers. A snap then bends the C
  along its layers instead of peeling them apart. `../lids_strong_1213/layers.json` measures how far each hoop runs
  across the layers: 78–79° in the old on-its-side pose, 0° in this one. The end with more bed contact goes down
  (`pose.json`): 40 mm² for the upper lid, 54 mm² for the lower.
- **Settings:** normal snug supports from the build plate only, 25° threshold, 5 mm outer brim. Each lid also gets
  4 walls and 60% infill, for strength. The process is the calm 0.12 profile with no ironing; the filament is PLA grip.
- **Print:** `Lids_strong_axis_up_A1_PLA_bbs.gcode.3mf` (card copy `../card_1210/LIDS_STRONG.gcode.3mf`). It is
  1 h 37 min and 6.4 g. The towers stand 53 mm (upper) and 63 mm (lower) tall.
- **Unsliced:** `Lids_strong_1213_for_Bambu_Studio.3mf`.
- **Checks:** `check_plate.py` passed, and the G-code has support and brim in it. The independent review stage of the
  design workflow was stopped before it ran. The clearance sweep (`../lids_strong_1213/clearances.md`) found the new
  lids no tighter than v66 at any neighbouring part. The M2 screw overlap it lists was there in v66 too.
- **Not in Fusion:** `Eye Mechanism Small` still has the v66 lids.

Rebuild: `pose_axis_up.py`, then `build_plate_blockers.py` with `layout_plate.json`, as in `../lid_lower_1213`.
