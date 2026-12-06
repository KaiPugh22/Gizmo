# verify:ear-dock

Agent report, copied as it was returned (dictated-list). Not edited.

**Verdict: defects found**

## Defects

### major: The dock hits the mastoid arm inside the pivot range the covers now allow. The brief said to check the arm. The report and README have no arm check at all.

- **Evidence:** The live headband.py now has WOOD_PIVOT_NOTCH 26 (next-pass 3b), which allows ±20 deg of turn and ±4.5 mm of nut slide. I placed the flat arm_mastoid with build_arm and place_on_band on the right side, against build_dock(). Results: nominal station, -20 deg: clear by 0.27 mm. Nominal, -25 deg: 0.87 mm3 overlap. Slide +1.5, -20 deg: 1.10 mm3. Slide +4.5, -7 deg: 1.83 mm3; at 0 deg it clears by 0.17 mm. On a bare band with no cover, the bolt can travel to the rail end. Slide +7.5 at 0 deg gives 19 mm3, and slide +9 gives 45 mm3. A 59.3 cm head puts the bolt at s 166.6, which is in that range. Every hit is on the LOWER front finger: local u -7.9 to -6.3, w -11.9 to -13.1, v 4.0 to 7.2. My arm is flat, not bent, so treat this as an approximation.
- **Fix:** Pull the lower front finger out of the arm's swept envelope: shorten it, move it up or rearward, or drop it and let the rear fingers and lips locate the dock. Then add an arm sweep to the checks (slides 0 to ±4.5, turns ±20 deg, plus the bare-band rail end) and report it.

### major: The lips reach the scalp. The brief required that the dock 'does not touch skin or hair when worn', and the report presents that as met.

- **Evidence:** Both lips run down to v 0.40, which is 0.40 mm from the band's skin face, at the band's top and bottom edges, right where hair is. I rebuilt the master's head model (superellipse N 3, wider below the band). There the lower lip's tip (z -15.75) has 12 vertices inside the head, up to about 0.59 mm deep. The head surface sits about 0.97 mm outboard of the band ellipse at that height. The anchor's own skin face is also inside the head model there, so the lower lip is at skin level. The detent bump sits in the anchor's skin-side round, so hair along the band edge can get caught in the 0.10 mm gap between lip and anchor. The agent did not check against the head model.
- **Fix:** End the lower lip well outboard, at v >= about 2 to 3, and find the catch somewhere else. The upper lip clears the head model by about 2 mm. The two lips then differ, so say whether one part still fits both ends. At minimum, report the head-model result and the hair contact plainly instead of 'nothing touches skin'.

### major: The pocket's hold depends on the jaws closing parallel, which the agent never checked. Under its own 'hinged at the tail' assumption, the hold does not work.

- **Evidence:** The tongue is a uniform 3.0 mm slab under the pocket, reaching electrode y 18.25 (tongue tip at pocket crown +20; electrode crown at pocket crown +1.75). A hinged clip closing on it bears at the tongue tip, not at the head. Hinge at the tail (y 28.7): the gap at the head-neck shoulder (y 14.7) is 3*(28.7-14.7)/(28.7-18.25) = 4.02 mm against the 3.0 floor, so 1.02 mm open, more than the 0.8 mm pocket. Hinge at y 24.7, where the wire leaves: 4.65 mm. Hinge at 35: 3.64. Hinge at 50: 3.34. So 'it has to open 0.8 mm to come off' holds only with a hinge far behind the electrode. Otherwise the only hold is friction at the tongue tip. If the clip's hinge or spring sits anywhere between y 18.25 and the tail, the tongue runs into it and the clip cannot dock at all.
- **Fix:** Before freezing the tongue, get from Kai where the clip's hinge is and how the jaws close. Shape the tongue so the jaws bear at the head: end it near the head-neck shoulder (TONGUE_REACH about 16.5) and/or taper it to the jaws' closing angle. Add this kinematic assumption to 'Not checked' as the deciding one. It matters more than FLOOR_T.

### major: The 1.08 % lip strain is stated without the print direction. In the chosen orientation it pulls across the layer lines, at a sharp inside corner.

- **Evidence:** Printed outer face down, each lip stands vertical (print Z = v). Snapping on bends the lip in w, so the bending tension runs along Z, across the layers. The lip's inside face meets the block's underside at (v 6.8, w 14.35), a square corner with no fillet in build_dock. 1.08 % is the nominal beam strain; the corner raises it locally. PLA printed across layers often breaks around 1 to 2 % elongation. That last figure is my estimate, not a measurement.
- **Fix:** Round the lip-to-block corner (r >= 1), lengthen the lip or cut BUMP to lower the strain, and say in the README that the strain crosses the layers. Better still, print one test lip before the whole part.

### minor: The README's clearance from the tongue tip to the wire is wrong (it errs on the safe side).

- **Evidence:** README: 'the tongue stops 5.1 mm short of the wire's centre and 3.3 mm short of the cap's wire notch'. WIRE_Y 24.7 is measured from the electrode's crown, not the cap's. The tongue tip is at electrode y 18.25, so the wire centre is 6.45 mm beyond it and the notch starts 4.6 mm beyond it.
- **Fix:** Change the README to 6.45 mm and 4.6 mm, or compute both from WIRE_Y in code.

### minor: The claim that the anchor is 'the band point nearest the earlobe' is false.

- **Evidence:** From EAR_POS (78, -6, -72), the band centreline at theta 93.5 is 72.0 mm away. The long-band anchor is 78.6 mm away, the short-band anchor 81.0.
- **Fix:** Say instead that it is the nearest bare, unclaimed spot on the band.

### minor: The README's docked-electrode clearance comes from the rebuilt band end, not the full band.

- **Evidence:** The full build_band_v3() gives 4.83 mm nearest; the README and report say 4.87.
- **Fix:** Quote 4.83, or name which band the 4.87 was measured on.

### minor: The bump's printability is described wrongly.

- **Evidence:** README: 'the 0.3 mm bump is about one and a half layers at 0.2 mm'. The lip prints vertical, so the 0.30 bump height lies in the print's XY plane, under one 0.42 mm line width. Its flank spans 0.55 mm of Z, about 2.75 layers. What will make it come out coarse is XY accuracy, not layer height.
- **Fix:** Reword the note. Tell Kai to check that the slicer actually keeps the bump.

## What was checked

- Ran ear_dock.py's own main() from a clean -I shell, with the frozen headband through HEADBAND_PY and the STLs sent to my scratch folder (the shipped STLs were not touched). It builds in about 4 s, gives one valid solid of 6152.5 mm3, and its printout matches the README. Both STLs came out byte-identical to the shipped ones (cmp).
- Ran it again against the live headband.py, which now has WOOD_T 8.3 and WOOD_PIVOT_NOTCH 26. It still builds, the numbers are unchanged, and the dock meets the cover at WOOD_T 8.3 and 10.3 with 0 mm3 of overlap.
- Read the shipped ear_dock.stl with my own numpy code. Size 38.34 x 31.50 x 15.19 mm. Volume by divergence 6152.9 mm3, so 7.63 g of PLA. Bed area 969.1 mm2. No down-facing face past 45 deg; the steepest is 36.88 deg from vertical, on the bump's flank. No horizontal down-facing face above the bed.
- Wall thickness: cast an inward ray from every STL face. The only spots under 1.2 mm are 0.47 to 0.69 across the corner of the detent bump, which is a feature, not a wall. The lip is 1.4 to 1.5 mm, the fingers 1.2, the pocket rim 1.6 and the tongue under the pocket 3.0.
- Against the full build_band_v3(): long band 0 mm3 of overlap, nearest 0.03 mm. Short band 0.0065 mm3. Docked capped electrode against the band 0 mm3, nearest 4.83 mm (the README says 4.87, measured on its rebuilt band end).
- Detent: pulled the seated dock outward along the anchor's normal. 0.1 mm gives 0.084 mm3 of overlap with the band and 0.3 mm gives 0.567 mm3, as the report says. Recomputed the lip numbers: cantilever 6.25 mm, deflection 0.20 mm, strain 3*1.4*0.2/(2*6.25^2) = 1.08 %.
- Anchor geometry, from the frozen headband: END_BOSS_H 28.5, swept_bar thickness BAND_T-0.4 = 3.6, END_BOSS_ARC 12, slot 20.5 x 4. Long band: S_B0 171.08, end_s 183.08, theta 108.40 to 115.55. Short band: end_s 114.09. The anchor centres at (72.3, -37.0) on the long band and (74.1, 31.0) on the short one; distances from the master's EAR_POS are 78.6 and 81.0 mm.
- Pocket in plan: capped head 16.3+2*1.35 = 19.0, pocket head 19.8, pocket neck 11+2*1.75 = 14.5. The ref STEP is the bare electrode only (16.3 x 28.7 x 5.0), and the cap STEP is 19.0 x 31.4 x 5.95. That matches capped_t() = 5.95.
- Mastoid arm: built arm_mastoid with build_arm and placed it with place_on_band, flat and unbent (an approximation). Its nominal station is s 156.75, 14.33 mm ahead of the anchor's front face. Swept it through slides of 0 / 1.5 / 4.5 / 7.5 / 9 mm and turns of 0 / ±7 / ±20 / ±30 deg. Pad cap at Ø16 and 3.0 / 4.3 / 6.0 thick: clear at a slide of 4.5, 2.4 to 3.0 mm3 at 7.5.
- Head model: rebuilt the master's head as fusion_master.stage_head builds it (superellipse N 3, cones between levels 6 mm apart, scaled to the band at BAND_Z 48). Tested every dock vertex, in band frame, against it. Also measured the distance from every vertex to the skin ellipse with a 160k-point KD-tree: minimum 0.40 mm, as reported.
- Clip kinematics, by hand: assumed jaws that close parallel and pivot at the tail, as the agent itself assumes. Then computed the jaw gap along a uniform 3.0 mm slab whose tip sits at electrode y 18.25.
- Nothing outside hardware/cad/ear_dock refers to the dock. ear_cap/__pycache__ is still dated Nov 24. Other recent changes elsewhere (headband.py, engravings/) belong to other agents. ear_dock/__pycache__ exists, as the agent disclosed.
