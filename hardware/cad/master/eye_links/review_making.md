# Review: the bolted yaw link, making and assembling it (2026-12-12)

This reviews `yaw_link_bolted.stl`, `yaw_link_bolted_button*.stl`, `yaw_link_bolted.json`,
`../tools/eye_yaw_link_bolted.py` and `../docs/eye-yaw-link-bolted.md`. Every number below was measured by the
reviewer's own scripts. They read the STLs and an OrcaSlicer G-code the reviewer sliced itself (eye profiles, 0.12
no-iron, supports off, 100 % infill, smallcool PLA, Textured PEI). Scripts and G-code are in
`/private/tmp/claude-501/s/983004606397/scratchpad/plate1212/yawlink_review_make/`.

**Verdict: fix.** There are two major findings, both cheap to fix, and several minor ones. Nothing was printed or tried.

## Major

### 1. The bar meets the crank boss through a 2.53 mm² notch, so it is weaker than the present rod there

The bar's outline (`BAR`) ends at eye x 33.80. The crank boss starts at x 33.72 with an R1.2 fillet on its top
x-edges, and the crank tilt cone cuts its underside. So the two overlap for only 0.08 mm, and just past the bar's end
the link is a sliver. Cross-sections of the STL, perpendicular to the link:

| eye x | section mm² | depth in eye z | width in eye y |
| --- | --- | --- | --- |
| 33.78 | 8.88 | −9.74..−6.60 | 4.10 |
| **33.80** | **2.53** | **−9.74..−9.07 (0.67)** | 4.10 |
| 34.00 | 4.07 | 0.67 → 1.05 | 4.10 |
| 34.20 | 5.00 | 1.28 | 4.10 |
| 36.30 (beside the crank screw's hole) | 2.35 | 1.69 | two ligaments, 0.8 and about 0.64 |

The report's "thinnest bar section 7.38 mm² (+28 %)" only covers sections from x 4 to 33.5. The real thinnest
section is 2.53 mm², at a sharp re-entrant corner. That is below the present rod's bar (5.76) and below its pin neck
(3.14). The link's force line passes about 1.9 mm below the web's centroid there, so the web is also bent across its
0.67 depth: section modulus about 0.31 mm³. With about 2 N from the DM-S0020 at stall, that is about 13–14 MPa at the
notch, a fatigue-level stress at a stress raiser.

**Fix** (in `eye_yaw_link_bolted.py`):
- Carry the bar into the boss. Make the bar's last outline point x 34.3, not 33.8; the crank screw's head starts at
  x 34.42.
- Drop the R1.2 fillet on the boss's −x top edge only, or limit the fillet to the +x end.
- Re-run the section check over the whole length, x −2.8 to 38.9, not 4 to 33.5. Then report the true minimum, the
  hole ligaments (2.35) included.

### 2. The lever end: the ball's neck carries the thread-cutting torque, and the screw has no reliable stop or lock

- **In the slice,** the ball's neck (r 1.05 round the Ø1.6 pilot) is one Arachne bead, 0.366 wide, for two layers
  (G-code z 3.44 and 3.56, bead centre r 0.914–0.925). The printed pilot there is about Ø1.46.
- **When the M2 cuts its thread, the neck takes the torque,** across a layer interface, which is the weakest plane in
  a print. This happens on the bench pre-cut that the doc asks for, and again in place:
  - the thread cut in the ball's shell is reacted through the neck;
  - the M2's thread then cuts the neck itself to about r 1.0, leaving about 0.1 mm of a two-layer ring;
  - a two-layer 0.37 ring at about 15–20 MPa interlayer shear holds roughly 25–40 N·mm before it is cut and about
    10 N·mm after. That is of the order of M2 thread-forming torque in PLA.
- **"Run it in and back it out" (bench step 1)** makes this worse: backing out twists the ball against the neck again.
- **If the neck goes,** the ball is a threaded bead on a screw that clamps nothing. The lever turns about that same
  axis, so its drag works directly on the bead and the screw. The screw is held only by the friction of its own
  self-cut thread (2.81 of PLA boss, 1.4 D, under the 2 D asked).
- **The depth stop is a 0.44–0.5 mm floor,** three layers in the G-code (z 0.2, 0.32, 0.44; the pilot starts at z
  0.54). "Turn until it stops" on a hand-turned 1.5 key can punch through it. If it does, the head stops on the ball
  instead, at about y 1.12–1.21, which is 0.54–0.63 lower than designed. The lever's tilt allowance at the head then
  falls to about 9° (0.8 cos t + (1.9 + 0.8 sin t) tan t = 1.12 − 0.15). The worst pose needs 17.8° at balanced roll,
  and never less than 9.55, so the joint would bind.

**Fix:**
1. **Delete the bench pre-cut for the lever screw.** Drive it once, in place, slowly.
2. **Before driving it, coat the screw's thread with a thin film of two-part epoxy.** Keep it off the head and off
   the ball's surface. Epoxy is on BUILD-PLAN §9 and was used on the horns. It bonds ball, neck, screw and boss into
   one piece whatever the neck does, and it locks the floating screw. The joint is then not taken apart; the two
   spare links cover that.
3. **Thicken the floor under the pilot from 0.46 to at least 0.9.** Keep the head at y 1.75 by moving the pilot's
   blind end to y −3.8 and Y_BED to −4.71 as now, so the screw reaches 0.45 less deep. Then state the stop as "the
   head 0.9–1.0 above the lever's far face, checked with a 0.8 feeler or a drill shank", not "until it stops".
4. **Alternatively, open the pilot to Ø1.7 for y > −1.44** (ball and neck). Keep Ø1.6 in the boss, so the cutting
   torque is taken in the boss. Check that the neck bead still slices.

## Minor

3. **Crank button necks.** Each neck (r 1.25 round the pilot) is one 0.42 bead for 4 layers (G-code z 1.04–1.40 and
   3.44–3.80). Holding the flange while the M2 × 5 cuts its thread puts the cutting torque of the band and upper neck
   through the lower neck: about 0.21 of PLA left after threading. Thread engagement is 3.3 mm (1.65 D, under 2 D).
   - Tell Kai to thread it by driving the M2 × 5 through the link with the button's top pressed against the link, so
     friction at the top face takes the torque.
   - Stop at "head seated, plus at most a quarter turn".
   - Print the three spares the plate already has.
4. **The crank screw's head seats right on the print's bed edge.** Its r 1.9 reaches eye y −4.706 and the bed face is
   at −4.71, so the bearing annulus ends on the first layer's elephant foot and the brim stub. Trim the brim stub there
   with a blade, or move the crank screw's axis 0.2 toward +y (it already has 0.4 to spare toward the teardrop's
   roof).
5. **Brim.** With the eye process's `brim_type = auto_brim`, Orca put **no brim** on either part. The plate builder
   must set `brim_type = outer_only`, `brim_width = 5`, per object. Neither part's holes are fouled by an outer brim.
6. **The ball fit is asserted, not shown.** The doc says the Ø3.14 ball fits the lever's Ø3.2 hole "exactly as the
   present rod does". The present rod's ball was printed in another orientation, and the doc itself expects the lever
   hole about 0.1 small (3.1), which is smaller than the ball. Add a bench step: try the ball in the lever hole, and if
   it is tight, ease the hole with a Ø3.2 drill by hand (not the ball: it is a 0.77 shell over the screw).
7. **The doc's assembly text.**
   - Its "Step 4 (servos and their drive parts)" clashes with `eye-assembly-screws.md`, where Step 4 is the board on
     the cup's posts. Say "linkage item 4, before screws Step 5".
   - It doesn't say how to start the lever screw blind on the short leg of an L-key. Add: set the screw into the
     ball's pilot with tweezers first, then engage the key.
   - Putting the yaw servo in with crank, button and link already attached was not checked: in particular whether the
     crank screw's head (z −8.3..−6.3) clears the pitch horn, 0.89 away, if the pitch servo is already in its pocket.
     State the order: yaw unit before the pitch servo, or check it.
   - `eye-assembly-screws.md` still gives the superseded bolted rod: the table row on line 93, linkage item 5, and the
     M2 × 6 / M2 × 8 / nuts / washers in the fastener table (lines 293–294). It needs a pointer to this design.
8. **Screws on hand.** BUILD-PLAN §9 lists M2 × 5 (for the followers and board post H2) and M2 × 6 (LED backs,
   pendant) under "to buy or find". One of each is needed here; say which stock they come from.

## What holds up

- **Print pose and overhangs.** Link: 41.72 x 5.60 x 6.06; first layer 130.4 mm² in one loop. Button: 4.6 x 4.6 x
  3.76; first layer 9.9 mm². No downward face on the link overhangs past 45° (4.38 mm² between 40° and 45°, at the
  teardrop's roof). The button has 2.10 mm² at 45–50°, the faceted 0.45 chamfer at the bed, and nothing past 50°. No
  bridges.
- **Holes as printed (G-code).** The vertical pilots come out about Ø1.46–1.58, which is right for an M2 self-tapping
  into PLA. The horizontal Ø2.2 teardrop will probably come out about 2.05–2.1. The doc's "drill Ø2.2 by hand if it
  binds" covers that.
- **Wall under the teardrop hole:** 0.80, which is two lines.
- **No countersunk heads.** Both screws are ISO 4762 cap screws. The crank head seats on a flat; the lever head floats
  by design.
- **The crank joint stays free when tight.** The screw clamps link to button, never the crank: 0.49 each way, and the
  check gives 0.147 at the worst pose.
- **Layer direction.** The bar and both screw bosses carry their push and pull along the layers. The bar's thinnest
  section from x 4 to 33.6 is 7.30 mm² (the reviewer's slice, at x 32.3), which agrees with the report's 7.38.
- **Meshes.** 5616, 3228 and 3348 triangles, all under 30k. Brim 5 mm outer, never in a gap: neither part has a
  print-in-place gap.
