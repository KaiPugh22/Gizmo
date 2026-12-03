# repair:headband

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I fixed all six defects in headband.py and regenerated stl/. I agreed with every one of them, so nothing was rejected and no earlier change had to come out. The "Built 2026-11-27" section of next-pass.md now matches the new numbers. It also has a new last subsection, "Fixes, 2026-11-28".

1. Short band (major). The long band's plate1 cover runs to theta 70.55, but on band_v3_short the elastic anchor starts at theta 68.15. Run against the short band, the long plate1 cover overlaps it by 26.461 mm3, as the checker found. wood_covers(False) already ended plate1 at 68.15; main() just never exported it. main() now exports every short-band cover that differs from the long band's. The new files are wood_plate1_short_R/L, 4408.2 mm3 each; the keystone is shared.
   - On band_v3_short the new cover overlaps by 0.013 / 0.019 mm3.
   - Its bolts lean 5.6 and 7.0 deg, and its heads stand 0.27 to 0.41 proud.
   - The arms turn freely: pod_forehead 25.7 / over 45 deg, arm_rim 38.8 / over 45 deg, with 0.000 mm3 at 0 and +-20 deg in _petg and _pla.
   - The undercut check finds 0 hidden points.
   - cover_check.py now tests every cover against its own band. On the long band: keystone 0.000, plate1 0.000, plate2 0.005 / 0.012. Those few thousandths, on plate2 and plate1_short, are where the cover's end face lies exactly on the anchor's face. That zero clearance was in the design before either job; it is noted, not changed.

2. Centre pad-cap bolt (major). New constant PAD_CAP_CENTRE_T = PAD_CAP_T + PIVOT_BOSS_T - CENTRE_PAD_T = 5.3, exported. build_pad_cap() now takes a thickness. main() writes pad_cap_centre.stl (997.7 mm3) while CENTRE_FIXED is True. Its face is at 12.3 like every other station, so the same M3 x 12 ends 0.1 short of the skin, with 3.80 of wood under the cone. I did not take the M3 x 10 route the defect offered: it ends 1.1 short, which leaves only 0.7 mm of thread in the 1.8 mm nut. The bolt table in main() now prints the centre rows (cover and cap: 5.3 of wood, M3 x 12, tip 0.1 short). The docstring and the constant comment now say six caps at 4.3 and one at 5.3.

3. Stale keystone numbers (minor), updated in the doc from the cover_check.py run. Wood under the keystone's cone is 3.80. Its floor is 7.0, and 8.22 out at the notch walls. The flat floor at the walls is 8.84 / 8.73 on plate1 and 8.65 on plate2. The groove over the keystone's notch runs from 7.0 to 8.8. Wood behind it is 2.31 on the keystone, and wood behind the kerf is 2.08. cover_check.py was still using the boss plane for the keystone; it now uses _floor_w.

4. plate1's ridge (minor). I added sampling every 0.05 mm of arc to cover_check.py. The thinnest wood on plate1 is 1.64 behind the groove and 1.45 behind the kerf. Both are at s 81.55, the ridge between its two overlapping notches; the outer walls give 1.67 / 1.78 and 1.46 / 1.57. The other covers: plate2 1.86 / 1.66, plate1_short 1.66 / 1.46.

5. Bolt lean and file count (minor). plate1's second bolt leans 5.9 deg (the generator prints 5.9). The cover job changed six STLs, not five.

6. Groove tool (minor). cover_check.py now measures the flute a 2.0 cutter needs: 9.69 on plate1, 9.65 on plate1_short, 9.49 on plate2 and 9.15 on the keystone. The doc now names T15 (2.0 x 12, 2.3 mm to spare). T9 has 0.8 to spare, and T16 has only 0.3, so it is ruled out.

STL diff against a record taken just before the fixes: 37 STLs have the same volume and bounding box, and 3 are new (pad_cap_centre, wood_plate1_short_R/L). v4_params.json gains only PAD_CAP_CENTRE_T 5.3. The `bands` and `covers` lists and every key the master reads are unchanged.

## Numbers

| what | value |
|---|---|
| Long plate1 on band_v3_short (the defect) / new plate1_short | 26.461 / 0.013-0.019 mm3 |
| Short-band plate1 cover ends at | theta 68.15 (long: 70.55) |
| wood_plate1_short_R/L volume | 4408.2 mm3 |
| PAD_CAP_CENTRE_T, wood under cone, bolt | 5.3 mm, 3.80, M3 x 12 tip 0.1 short |
| Keystone floor / at notch walls / under cone | 7.0 / 8.22 / 3.80 mm |
| Wood behind groove (min) | plate1 1.64 at s 81.55, plate2 1.86, keystone 2.31, plate1_short 1.66 |
| Wood behind kerf (min) | plate1 1.45 at s 81.55, plate2 1.66, keystone 2.08, plate1_short 1.46 |
| plate1 bolt lean | 6.7 / 5.9 deg |
| Flute needed for groove | 9.69 mm max (T15 12, T9 10.5, T16 10) |
| STLs unchanged / new | 37 / 3 |

## For the main session

In Fusion, nothing new is strictly needed for the master: no key it reads changed, and the long-band covers are byte-for-byte the same parts as after the two earlier jobs. Do the earlier jobs' re-imports (pad_cap, wood_keystone, wood_plate1_R, wood_plate2_R, pod_bias) as their reports said.

Optional, in the EEG Headband v1 document:
- If that document carries a short-band layout, import wood_plate1_short_R.stl in place of wood_plate1_R there.
- If it shows pad caps, import pad_cap_centre.stl at the pod_bias station.

Edits for files I was not allowed to touch:

- fusion_headband.py, mesh list (around lines 71-74):
  - add ("pad_cap_centre", "pad_cap_centre.stl", False);
  - if the short band is ported, add ("wood_plate1_short_R", "wood_plate1_short_R.stl", False);
  - its descriptions should say the centre station takes the 5.3 cap.

- headband README, "The covers, as built":
  - Replace "Three on the long band, two on the short" with: "Three on the long band, two on the short: wood_keystone is shared, but the short band takes wood_plate1_short_L/R, which stops at its elastic anchor (theta 68.15); the long plate1 cover hits that anchor."
  - In "Dressing the band": "six pad caps at 4.3 and one pad_cap_centre at 5.3 for the fixed pod_bias station, all on M3 x 12 countersunk".

- headband docs/handoff.md:
  - Add the same short-band cover line and the centre cap to the parts list.
  - Open item: the last cover's end face sits on the anchor face with zero clearance, on both bands.
  - The groove is cut with T15, not T16.

- print/: no print plate is affected (covers and caps are wood).

- master: no change from these fixes.

## Open

- Zero clearance at the elastic anchor: the last cover's end face (plate2 on the long band, plate1_short on the short band) lies exactly on the anchor face, and the booleans show 0.005 to 0.019 mm3 there. This was already so before both jobs. I left it because changing it would move the exported covers lists. If Kai wants a slip gap, about 0.3 mm off anchor_lo in wood_covers would do it, but that is not built or checked.
- wood_plate1_short_R/L are new parts. They were checked only in cover_check.py, not in Fusion, and nothing in fusion_headband.py or print/ knows about them yet.
- pad_cap_centre (5.3) is not yet in fusion_headband.py. A test pad cap is still to be milled first.
- Carried over, still open: the lead diameter is unmeasured (WIRE_LEAD_D 1.5 is a guess); plate1's heads stand 0.27 to 0.41 proud (a wider countersink or wedged stock is Kai's call); the cord and fabric for the 1.0 kerf were not chosen; the arm was not checked against the band itself or the neighbouring cover.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/headband.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/pad_cap_centre.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate1_short_R.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/wood_plate1_short_L.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/stl/v4_params.json`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/headband/docs/next-pass/cover_check.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/before_fix.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/after_fix.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/gen_fix2.log`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/check_fix.log`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/headband_before_fix.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/headband-impl/cover_check_before_fix.py`
