# Strong eyelids on their side (2026-12-13)

Kai, 2026-12-13: "i dont trust the lids to print cleanly in that orientation [pivot axis up]. can you have them printed
more normally". So this plate uses the strong lids from `../lids_strong_1213` in plate_1212's on-their-side pose, the
pose whose lids came out fine. The axis-up plate (`../lids_strong_plate_1213`) is not to be used.

- **Pose:** `pose_side_strong.py` fits each strong lid onto the v66 side STL (`../plate_1212/lids_side`). It tries the
  24 axis turns, then refines with ICP, giving a median gap of 0.16 mm. The support blockers over the bores carry over
  from that plate's `settings.json`.
- **Trimmed flat:** the thicker clips hung about 1 mm under the old bed line. Without the trim, the lids touched the bed
  only at points: 0 mm² of their own first layer for the upper lid and 2.5 mm² for the lower (`reseat.py`; tilting
  only recovered 7 and 3). `trim_flat.py` cuts that material off at the old bed line. That takes 26 mm³ off the upper
  lid and 10 off the lower, out of the 112 / 240 mm³ added. Only the bed side of a clip is cut there, and never below
  what v66 had.
  - First layer now: 59 mm² (upper) and 28 mm² (lower) of their own. The v66 lids had 8 and 6.
- **Settings:** plate_1212's side settings (normal snug supports, build plate only, 25°, 5 mm outer brim, blockers),
  plus 4 walls and 60% infill. The process is the calm 0.12 profile with no ironing; the filament is PLA grip.
- **Print:** `Lids_strong_side_A1_PLA_bbs.gcode.3mf` (card copy `../card_1210/LIDS_STRONG_SIDE.gcode.3mf`). It is
  1 h 07 min and 6.2 g. **Unsliced:** `Lids_strong_side_1213_for_Bambu_Studio.3mf`.
- **Checked:** `check_plate.py` passed; first layer in `layer1.png`. Not printed, and not in Fusion.
