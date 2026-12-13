# The yaw rod, bolted (2026-12-12)

Kai, 2026-12-12: "Can you make a version of the on the gimbal, the long link, which makes it look across? Can you make
a version of that which that uses bolts instead of snap pins?"

**How that was read.** "The long link which makes it look across" is the eye's **yaw rod**: the printed rod between the
yaw servo's aluminium crank and the gimbal's yaw lever. Today it has a printed ball pin with a split snap head at each
end. This version keeps each ball, the part that bears in the hole, and replaces each snap head with an **M2 cap screw
and washer** that thread into an **M2 nut pressed into the rod**. Nothing else changes: the aluminium crank and the
printed gimbal (`Gimbal_master`) are used exactly as they are.

Built by `tools/yaw_rod_bolted.py`, checked by `tools/yaw_rod_bolted_check.py`. Files in `eye_links/`:
`yaw_rod_bolted.step` (the rod with its screws, washers and nuts, in the eye's frame),
`yaw_rod_bolted.stl` (the rod alone) and `yaw_rod_bolted_print.stl` (the rod as it prints). The print is
`hardware/print/yaw_rod_1212/`. In the master as `stage('yawrod')` (not saved).

## What changes on the rod

| | printed rod (v3) | bolted rod |
| --- | --- | --- |
| crank end | ball pin pointing −z, solid neck r 1.0, split head | **hollow ball pin**: ball Ø3.24 at the crank's mid-plane (z −11.4), neck r 1.4, Ø2.1 bore; tip 0.7 under the crank |
| lever end | ball pin pointing +y, ball Ø3.14, split head | **hollow ball pin**: the same Ø3.14 ball at y 0, neck r 1.4, Ø2.1 bore; tip 0.7 past the lever (y 1.5) |
| crank-end disc | z −9.4..−7.8 | z −9.4..**−6.7**, with a hex pocket for the M2 nut from the top; cut flat 2.6 from the ball's centre on the +y side |
| lever-end disc | y −3.7..−2.1 | y **−4.8**..−2.1, with a hex pocket for the M2 nut on its far (−y) face; flat on top at z −6.7 |
| bar | 1.6 × 3.6 | the same, filled up to z −6.7; cut back to the disc's underside within r 5.5 of the crank ball |
| weight | | 0.42 g PLA |

Both pins are hollow so the screw runs through them. Each joint is a stack along the pin's axis, in this order:
- the screw head;
- the washer, bearing on the pin's tip;
- the crank (or the lever), riding on the ball;
- the rod's disc;
- the nut, in its pocket.

The screw and the pin are clamped together into one rigid piece with the rod. The crank and the lever are only
captured between the rod's disc and the washer, so they still turn and tilt on the ball.

**Why the joints must still tilt.** The rod's two pins are at right angles (the crank's turns about z, the lever's
about y). When the gimbal pitches, the lever's pin tilts with it, so the rod has to twist between its two ends:
**28°** in all at pitch ±25 and servo 62 or 118 (`yaw_rod_bolted_check.py`, "pin tilt needed": 14.0° at each pin
when shared evenly). A plain bolt in a hole allows a few degrees, so each joint keeps the v3 ball. The neck was r 1.0;
it is r 1.4 now, because it has to carry the screw. With that neck, the tilt each pin takes before something
touches:

| joint | neck against the hole's edge | washer against the plate | rod disc against the plate | so |
| --- | --- | --- | --- | --- |
| crank | 19.1° | 18.1° | 17.6° | **17.6°** |
| lever | 21.4° | 18.1° | 23.2° | **18.1°** |

That is 35.7° between them, against the 28° needed. The rod is free to roll about its own length, so it can share the
twist unevenly and still fit.

**Why the crank disc grew upward and was cut flat.** The nut pocket needs 2.1 of depth over a 0.6 floor, so the disc
now reaches z −6.7. The oak plate's channel wall is at y 1.3, and the old disc already came within 0.07 of it at full
twist. A taller disc that rolls 14° swings its top corner into that wall, so the disc is cut flat at 2.6 from the
ball's centre on that side. That leaves 0.58 of wall beside the nut.

**Why the bar was cut back over the crank.** The v3 bar's underside reaches z −10.4 at the crank end, which is the
2 mm aluminium crank's top face. The check found the old rod touching the crank (0.002). The bolted rod has no bar
below the disc within r 5.5 of the crank ball.

**Why one flat top.** The crank disc, the lever disc and the bar all end at z −6.7, so the rod prints upside down,
flat on the bed, with the crank pin pointing up: a vertical hollow pin is the strongest way to print it. Only the
lever pin and the round part of the lever disc need support (`hardware/print/yaw_rod_1212/README.md`). The v3 rod
needed tree supports all over (`hardware/print/eye/NEXT.md`, point 11).

**What the old rod does in the aluminium crank** (found while checking this one): its crank pin's snap head (r 1.77)
ends at z −12.1, which is inside the 2 mm crank (z −12.4..−10.4). So it never clicks out under the plate. It holds
only by being squeezed in the Ø3.3 hole. The master's interference check saw this as the 0.14 mm³
(`eye-links-alu.md`, "Checks").

## Fasteners

| what | where | notes |
| --- | --- | --- |
| **M2 × 6 cap screw** (ISO 4762) | crank end, from behind (−z) | its head ends at z −15.4, 0.43 over the BC-EYE parts envelope. Its tip stops inside the nut (1.4 of the nut's 1.6 engaged) |
| **M2 × 8 cap screw** | lever end, from the +y side (the upper lid's side) | its tip ends 1.4 past the lever disc's far face. Nothing is within 20 mm there |
| **2 × M2 nut** (ISO 4032, 4.0 AF × 1.6) | pressed into the rod's hex pockets (4.05 AF) | the screw pulls each nut onto its pocket's floor |
| **2 × M2 washer** (DIN 433, 4.5 OD × 0.3; DIN 125, 5.0 OD, also fits) | under each head | it bears on the pin's tip and stops the plate coming off. It must be wider than the hole (3.3 / 3.19) |

An **M2 × 8 at the crank end is too long**: it stands 1.3 out of the rod's top and passes 0.09 from the pitch horn.
**An M2 × 6 at the lever end is too short**: it only reaches 0.4 into the nut. All four types are on the to-buy list
or on hand (M2 caps are on hand, lengths not recorded). BUILD-PLAN section 9 lists 12 × M2 × 6; the M2 × 8, the nuts
and the washers have to be checked or bought.

**Snug, not tight.** The screw clamps the washer onto the pin's tip, and that tip is a PLA tube with 0.35 walls
around the screw. Turn the screw until the washer touches the tip, then a quarter turn more, and stop. The crank (or
lever) must still turn freely on the ball and rock a little. If the screw works loose, put a dab of nail varnish on
the nut side. No threadlocker: it can craze PLA.

## Assembly

This follows `eye-assembly-screws.md` ("The steps"). Only the yaw rod's part changes.

**On the bench, before anything else:**
1. Print the rod (`hardware/print/yaw_rod_1212`, 17 min).
2. Pull the support off the lever end. Clear the support base off the bar's side.
3. Press the two M2 nuts into their hex pockets:
   - crank end: from the rod's flat top;
   - lever end: from the lever disc's far face, the side away from the ball.

   If a nut won't go in by hand, warm it on the soldering iron's tip and press it in like a heat-set insert. Each nut
   sits flat on its pocket's floor.
4. Try each ball in its hole:
   - crank end: the Ø3.24 ball in the aluminium crank's Ø3.3 hole;
   - lever end: the Ø3.14 ball in the gimbal lever's Ø3.19 hole.

   Each should slide in and turn without play you can feel.
5. Run an M2 screw through each pin's bore. If it binds, open the bore with a Ø2.0 drill turned by hand. Not a 2.2:
   the walls are 0.35.

**Step 5 (motors into the plate), with the plate's back still open (before the cup):**
1. Fit the yaw servo at 90. Put the crank and horn on its spline, and drive the horn screw from behind.
2. Lay the rod in its channel, with its flat top toward the front. Push the crank pin into the crank's hole from the
   front (+z). The rod's lever end points at the eye hole.
3. From behind: put an M2 washer on an **M2 × 6**. Drive it up through the crank's hole into the rod's nut, with a
   1.5 hex key. Stop when the washer touches the pin's tip, plus a quarter turn.
4. Check that the rod swings freely about the crank pin and rocks a little.
5. Then step 6, plate onto cup, as before. The crank-end screw is not reachable after that.

**Step 7 (core in), before the back plate:**
1. Swing the rod's lever end about 3 mm toward −y (the lower lid's side), so its pin is clear of the lever.
2. Drop the core in.
3. From behind, through the eye hole: push the rod's lever end +y, so the ball goes into the lever's hole and the
   pin's tip comes out 0.7 past the lever's +y face.
4. Put an M2 washer on an **M2 × 8** and drive it along −y into the rod's nut with a 1.5 hex key: the short leg along
   y, the long leg out of the back.
   - There are 24 mm clear on the +y side of the lever at that height (to the upper lid's shell at y 24) and nothing
     behind it.
   - Turn the gimbal by hand to give the key room.
5. Snug, the same as the crank end.
6. Sweep the servos by hand (yaw 62–118, pitch both ways) and feel for binding. Then fit the back plate (step 8).

**To take it apart:**
- lever end: take the back plate off, then this screw;
- crank end: only with the plate off the cup.

## Checks (`tools/yaw_rod_bolted_check.py`)

The rod, with its screws, washers and nuts, swept over yaw servo 62–118 (step 4) and pitch −25..25 (step 5), 165
poses. The yaw angle at each pose is solved from the rod's length between its two joint centres. The rod's roll is set
so both pins tilt the same. The lids run their whole ranges.

It is checked against:
- the oak front, the oak plate and cup, the pitch seat and the aluminium back plate;
- the four servos;
- the yaw horn and the aluminium crank;
- the pitch horn;
- the print gimbal's ring and yaw member;
- the eyeball and both lids;
- the BC-EYE board with a 4.5 parts envelope.

Surfaces are point samples (0.05 on the rod, 0.08 elsewhere), so anything under about 0.1 counts as touching. The
printed v3 rod runs through the same poses as a baseline. The two holes the pins run in are checked as tilt (the table
above), not as distance.

Nearest approaches, servo 62–118 (mm):

| pair | bolted | v3 rod |
| --- | --- | --- |
| crank washer to the crank, at 62 / pitch 25 | 0.11 | — |
| lever washer to the lever, at 62 / pitch 25 | 0.13 | — |
| rod to the aluminium crank | 0.15 | **0.002** (bar on the crank's top face) |
| rod to the oak plate (channel wall, y 1.3) | 0.31 | **0.066** |
| rod to the pitch servo | 0.35 | ≥ 1 |
| screws to the crank's hole wall (at full tilt) | 0.36 | — |
| crank-end screw head to the BC-EYE parts envelope | 0.43 | — |
| rod to the yaw member | 0.45 | 0.45 |
| crank-end screw head to the oak cup | 0.47 | — |
| rod to the pitch horn | 0.84 | ≥ 1 |

At servo 54 and 126 (the range v63's cover was cut for, past the 62–118 used), these touch, as the v3 rod already
does:
- the rod against the oak plate and the pitch servo (0.003 and 0.004; v3 0.002 and 0.006);
- the crank-end head against the cup at 126 / pitch −25 (0.005).

In the Fusion master, an interference check of the seven bodies against every visible solid finds only each screw
inside its own nut, which is the thread.

## Not done

- Nothing printed, fitted or tried. The ball fits (0.03 a side at the crank, 0.025 at the lever) are as designed, not
  as printed.
- The Fusion master has the rod (`stage('yawrod')`, v63's "Yaw link" hidden), saved in master v26 (2026-12-12,
  02:03, Kai: "Save it now").
- The eye project's `third_eye_compact.py` still draws the snap-pin rod.
- Whether a 1.5 hex key's short leg turns comfortably beside the lever was measured on the meshes, not tried.
- The rod's roll was taken as sharing the twist evenly between the pins. Any split up to 17.6 / 18.1 fits the joints,
  but the clearances in the table were measured at the even split.
