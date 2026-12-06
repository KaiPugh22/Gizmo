# verify:headband

Agent report, copied as it was returned (dictated-list). Not edited.

**Verdict: defects found**

## Defects

### major: The new wood_plate1 cover no longer fits band_v3_short. Its now-continuous top flange runs into the short band's elastic anchor boss. Neither agent checked any cover against band_v3_short.

- **Evidence:** verify-headband/overlap.py: on band_v3_short, new wood_plate1_R overlaps 26.461 mm3 and wood_plate1_L 26.467 mm3; the old covers overlapped 0 mm3. ov2.py puts the overlap at theta ~69.6 and z 10.2 (the flange zone), about 3.9 x 4.8 x 3.0 mm. On the short band wood_covers(False) ends plate1 at theta 68.15 (anchor_lo), but main() exports only the long-band covers (ending at 70.55). The old cover got away with this because its short flange runs were cut off; the new continuous flange reaches the 28.5 mm-tall anchor. The short band is still a live route (handoff: TP9/TP10 decides short vs long; the README still sells band_v3_short_pla_a1).
- **Fix:** Export a short-band plate1 cover from wood_covers(False) (t1 = 68.15), or stop the top flange at anchor_lo when the cover overlaps the short band's anchor. Add a cover-against-band_v3_long/short overlap check to cover_check.py.

### major: At the fixed centre station, the generator's bolt table and the doc give the pad-cap bolt as M3 x 12 with the tip 0.1 mm short of the skin. That is wrong for pod_bias, which no longer has a boss.

- **Evidence:** main() computes the pad-cap reach as PAD_CAP_T + PIVOT_BOSS_T + BAND_T - recess = 4.3 + 4 + 4 - 0.2 = 12.1 for every station. pod_bias now stands only PAD_T 3.0 (rays: z 0 to 3.0), so its reach is 11.1 and an M3 x 12 stands 0.9 mm proud on the skin side. 'Built 2026-11-27' b still says the cap 'takes the same M3 x 12', and build_pad_cap's docstring says 'seven identical'. Only the later 'Not done' note mentions it. No spacer or 5.3 cap was built.
- **Fix:** Print a separate centre row (M3 x 10, tip 1.1 short) or build a 5.3 cap or a 1.0 spacer for the CENTRE_FIXED station. Correct section b and the docstring.

### minor: Numbers in 'Built 2026-11-27' went stale when the centre mount changed the keystone floor from 8.0 to 7.0, and were not updated.

- **Evidence:** The doc says 2.80 under the cone on the keystone (code now 3.80), the keystone notch floor 'reaches 9.2 out at the notch walls', the groove steps 'from the boss plane at 8.0', 1.33 of wood behind the groove on the keystone (now 2.313 by my sampling) and 1.10 behind the kerf (now 2.083). Agent 1's open list repeats the 1.10.
- **Fix:** Update sections a, c, e and f for the keystone: floor 7.0, 3.80 under the cone, 2.31 behind the groove, 2.08 behind the kerf.

### minor: On plate1 the thinnest wood behind the groove and the kerf is at the ridge between the two overlapping notches, not at the notch walls, and it is slightly thinner than the doc says.

- **Evidence:** fine.py, sampled every 0.05 mm: plate1 has 1.635 behind the groove and 1.449 behind the kerf, both at s 81.55. The doc gives 1.67 / 1.78 and 1.46 / 1.57.
- **Fix:** Quote 1.63 and 1.45 for plate1 and say where they occur.

### minor: plate1's second bolt leans 5.9 deg, not the 6.0 the doc and report give, and the doc says five files changed while listing six.

- **Evidence:** COVER_REPORT gives 5.918 deg for theta 62 and my own computation gives 5.92. 'What did not change' says 'Only five files changed' and then lists pad_cap, wood_keystone, wood_plate1_L/R and wood_plate2_L/R, which is six STLs.
- **Fix:** Say 6.7 / 5.9 deg and six files.

### minor: Nobody checked whether a tool can reach the lead groove's top wall. It needs at least 9.7 mm of flute on a 2.0 cutter, and T16 has only 0.3 mm to spare.

- **Evidence:** reach.py: along -d, the groove floor lies up to 9.69 (plate1) beyond the top flange's inner face. The groove's top wall at z 8.7 is coplanar with the flange underside, so a 3.175 shank over a 2.0 cutter rubs the flange unless the flute covers that depth. T9's flute is 10.5, T15's 12, T16's 10.
- **Fix:** Name T9 or T15 for the groove in section e, or note T16's 0.3 mm margin.

## What was checked

- Regression (verify-headband/build_all.py + compare.py): I imported the frozen and current headband.py without main(), built all 36 parts in memory and compared volume, bounding box, the sorted B-rep vertex set and the boolean XOR volume. 30 parts are identical: XOR 0.000, same vertices, same bbox. They are band, band_v3_long/short, every pod_forehead/arm_rim/arm_mastoid L/R in petg/pla/petg_dry, cable_clip, yoke_bracket, y_connector, end_fitting L/R and test_fit. Six differ, and the briefs allow all six: pod_bias_petg/pla/petg_dry (-116.51 mm3, top z 4.0 to 3.0), pad_cap (560.88 to 806.16), wood_keystone (6481.7 to 6658.2), and wood_plate1 and wood_plate2 L/R. arm_rim_R/L_petg is_valid=False both before and after, so it predates this work.
- pod_bias change: outside r 8.6 the old and new arm have XOR 0. The removed region is r <= 6.98, z 3 to 4 (the boss, 119.3 mm3). The 2.8 mm3 added back is the old countersink that went into the pad. A ray at r 2 to 7.5 gives z 0 to 3.0, and the Ø3.2 hole is still there.
- Contact force, old vs new module, slot back / nominal / forward: petg 1.5394/1.2516/1.0313, pla 1.4846/1.2516/1.0649, petg_dry 2.8158/2.1902/1.7370. All identical. petg geometry printed in PLA gives 2.1902. head_position is (0, 103.0, 8.0) before and after, and the other three arms also come out the same.
- Centre stack: the keystone floor is at w 7.0 (probe crossings at 7.0), so the wood over the pad is 5.3 and 3.80 is left under the cone (COVER_REPORT 3.7999). The face is at 12.3. The bisected DIN 7991 head top sits 0.200 under it, so an M3 x 12 ends 0.1 short of the skin face. The arithmetic yf0 99+4+3+2 = 108.0 against 111.3 holds. The band is identical (XOR 0), so nothing about its strength changed.
- Each cover is one valid solid. The z range is -8.70 to 11.70 on all three, so nothing hangs below the band's bottom edge. At w 2.5 the top flange is present at 241 of 241 stations along every cover, which makes the capped top continuous over every arm. Rays at z -8.6 to 6.3 never find wood inside w 4.0, so the channel is open at the bottom.
- Bolts: a Ø3.0 shank on the true band-normal axis, from w -0.5 to 14, puts 0.0000 mm3 in the wood at all four stations. Lean against the chord milling axis: keystone 0.00, plate1 6.70 and 5.92, plate2 0.55 deg. plate1's holes are 3.6, the others 3.4. Head seat, bisected with a 3D cone: keystone -0.200..-0.139, plate2 -0.153..-0.119, plate1 θ48 +0.359..+0.401 proud, θ62 +0.299..+0.336 proud. These match the doc's table.
- Pad cap: one valid solid, Ø16 x 4.3. Rays show the cone at r 1.75 meets z 2.85 and r 3.25 meets the face 4.3. That is a 6.4 countersink on a 3.4 hole with 2.8 left under it.
- Notch: the clear width along the arm tangent is 26.00 at w 4.2 and 6.0 on the keystone, 26.47 and 26.44 at w 7.8 on plate1, and 26.04 on plate2. The floor along the arm normal is a flat 7.0 (keystone) or 8.0 at v = 0, ±7 and ±12.9.
- Arm turn, my own placement (Plane on the band normal, Rot about the bolt axis), 3D booleans, all three filaments: overlap 0.0000 at -20, 0 and +20 deg for every arm. Free to: pod_bias ±23.5, pod_forehead +25.7 / beyond 45, arm_rim +38.8 to 39.4 / beyond 45, arm_mastoid +23.3 / beyond 45. This agrees with the report's 23.6 / 25.8 / 38.8 / 23.4 to within the 0.1 resolution.
- Tuck rebate: at 1.0 and 3.5 mm from each end the roof underside is at w 4.60 and the flange underside at z 9.3. At 4.5 mm in they are back to 4.0 and 8.7. So it is 0.6 x 4.0 at both ends of all three covers.
- Groove: at z 6.3 the wood starts at w 5.8 along the band face (1.8 deep) and steps out over the notches. Minimum wood behind it, sampled every 0.05 mm: keystone 2.313, plate1 1.635 (at s 81.55, the ridge between its two overlapping notches), plate2 1.865.
- Kerf: at z -6.2 there is a single run ending at w 10.30 (2.0 deep) on plate1 and plate2. The keystone's only exception is a 0.11 mm rebate-wall wedge near its ends, which comes from my radial probe, not a defect. The lip runs from -8.7 to -6.7. Minimum wood from the kerf to the notch floor: keystone 2.083, plate1 1.449, plate2 1.655.
- Undercut, with a different method from cover_check: I tessellated each cover, rasterised the triangles on a 0.1 mm grid normal to the milling axis and counted wood runs per column. Keystone 105 371 columns, plate1 108 994, plate2 68 984: 0 real multi-run columns. One 0.03 to 0.05 mm artefact sits on the bottom edge round, and the one plate2 flag disappeared when I probed the B-rep directly. I also used my own minimum-depth axis, which agrees with cover_axes to within 0.05 deg. Stock along the axis: 15.30 / 14.25 / 12.29, by 52.19 / 54.47 / 34.27 along the chord, 20.40 tall.
- Tool reach: the kerf floor is 2.00 to 2.13 below the face beside it along d, against T5's 7.0 flute. The deepest outer-side surface is 6.6 below the outer stock face and the deepest inner-side surface 12.6 above the inner one; both are under the 20 mm stick-out. The groove floor lies up to 9.69 beyond the top flange's inner face along -d. A 2.0 flat with a 3.175 shank therefore needs at least 9.7 of flute at the groove's top wall: T9 (10.5) and T15 (12) are fine, T16 (10) has 0.3 to spare.
- v4_params.json: HEAD_A 78, HEAD_B 99, BAND_T 4, BAND_H 17, PIVOT_BOSS_T 4, WOOD_GAP 0.2, WOOD_FLANGE_T 3, WOOD_FLANGE_D 3 and WOOD_NOTCH 20 are equal to the frozen module, the new module and the json. Of the frozen exported keys only WOOD_T changed (7.0 to 8.3). All 18 new upper-case constants are exported, every json value equals the module value, and the covers, plates and arm_theta lists for long and short equal the frozen ones.
- Overlap of each cover with each band. Old covers overlapped the v1 band (keystone 1.27, plate2 0.70 mm3); the new ones do not. That probably explains the old assembly_preview leaving the covers out (old preview 37 573 is about band + arms 37 596). Against band_v3_long the new covers give 0 / 0 / 0.005 to 0.012 mm3. Against band_v3_short, see the defect.
