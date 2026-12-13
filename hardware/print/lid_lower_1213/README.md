# Lower eyelid alone, on its side (2026-12-13)

Kai, 2026-12-13: "just the eyelids, sorry, actually just ... the one with the little shaft on it ... make a PLA file of
them, but can we go back to the supports that were actually working where it was printing on its side rather than up?"

Reading: "the one with the little shaft" is the **lower lid**, the one with the sleeve along its pivot that the upper
lid's ears ride on. "On its side" is the plate_1212 pose, the one whose lids came out fine (`../plate_1212b/README.md`).

- **Print:** `Lid_lower_side_A1_PLA_bbs.gcode.3mf` (card copy `../card_1210/LID_LOWER_SIDE.gcode.3mf`): one lower lid,
  **37 min, 2.7 g PLA**, 0.12 layers, the calm 0.12 process from `../plate_1212b` (against layer shift).
- **Unsliced:** `Lid_lower_1213_for_Bambu_Studio.3mf`.
- **Mesh, pose, supports, blockers and brim:** exactly `../plate_1212/lids_side/` (`lower_lid_side.stl`, its `OVR` and two
  `BLOCKERS` from `settings.json`): normal snug supports, build plate only, 25° threshold, 5 mm outer brim. Its README has
  the first-layer watch list and the clean-up (scrape the support from under the sleeve, sand the two r3.5 lands).
- Checked only by `../profiles_a1/check_plate.py` (OK) and that support lines are in the G-code, as Kai asked for speed.

Rebuild: `make_layout` is the inline json in this folder's `layout_plate.json`; then as `../plate_1212b/README.md`,
"Rebuild", with `Lid_lower_side_A1_PLA_bbs.gcode.3mf` as the output name.
