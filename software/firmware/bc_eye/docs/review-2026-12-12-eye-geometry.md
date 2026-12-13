# Review, 2026-12-12: the eye's geometry and directions behind the sideways-eye firmware

**Verdict: pass, no blockers or majors.** Every direction, limit and coverage number the firmware rests on came out
the same from my own code. There are six minor points, listed at the end.

This review re-derived the geometry under `docs/eye-orientation.md` and the eye block of `src/config.h` (with
`src/actuators.cpp`'s limit and pose code). I used my own scripts on the eye's true solids and on the master's meshes,
and reused none of the fact-finder's scripts. Nothing was flashed, no serial port was opened, and nothing in the repo
was changed apart from this file.

## What was checked, and how

The scripts are in `/private/tmp/claude-501/s/983004606397/scratchpad/eye_sideways/review_geometry/` (`r1`..`r10`):
- `r1`, `r2`, `r6`: list the 35 solids of Fusion "Eye Mechanism Small" v66 (`lidcheck/eye_small_latest.step`). They
  read every pivot from the B-rep, as cylinder axes, sphere centres and cone axes, not from meshes or constants.
- `r4`: the lid shells' angular extent.
- `r5`, `r10`: my own ray-cast of iris and pupil visibility.
- `r7`: an RSSR (rod with a ball joint at each end) solve of the yaw linkage.
- `r9a`, `r9b`: a sweep of the master's placed aluminium lid drives (`hardware/cad/master/eye_links/eye_drive_alu.step`)
  against the oak front as built (`hardware/cad/master/ref/eye_front_built.mesh.json`), opening past rest.
- The firmware's own host check (`test/host/eye_check`), rebuilt and run from a scratch copy.

### 1. The worn frame: +x up, +y the wearer's right, +z forward, with no mirror

- The design source says the world frame is X = viewer's right, Y = up, Z out of the forehead. Its 2026-11-20 "Small"
  note then says the eye is mounted vertically with "+x is up when worn".
- Turning a right-handed frame so that +X goes up, with Z still forward, sends +Y to the viewer's left. That is the
  wearer's right. No other proper rotation does both.
- The master pins this down. `class Eye` in `hardware/cad/master/fusion_master.py` maps native +x to the band's
  (0, -sin t, cos t) = up (EYE_TILT is 0), native +y to the band's +x, and native +z to the band's +y. The band frame's
  header says x + is "the wearer's right", y is "forward" and z is "up". That mapping is a cyclic permutation, so a
  rotation, not a mirror.
- `hardware/cad/master/docs/front-relief.md` says the same independently: "+y is the wearer's right".
- All four servo bodies sit above the eye in v66: pitch x 41.6..63.1, upper lid 32.2..53.7, lower lid 41.4..63.0, yaw
  27.7..48.2. That matches "motors at the top".

### 2. Which servo does what, measured from the B-rep

| design name | pivot (B-rep) | horn side | drive | worn role |
|---|---|---|---|---|
| pitch | shaft r 1.53 along x at (y 0, z 0). Coaxial with the gimbal ring's stub axis (r 2.20 along x at y 0, z 0) | horn x 40.0..44.1, body 41.6..63.1, so the horn face points **-x** (down) | horn sits in the ring's integral boss: 1:1 | eye **left/right** |
| yaw | shaft along z at (36.0, -12.0) | horn z -12.4..-8.3, body -10.9..10.7, so the face points **-z** (back) | crank r 9.20, ball at (36.32, -2.81), phase 88.0 deg. Rod to the lever ball at (0, 0, -9.2). The yaw member pivots on cones along **y** (apexes y +-17.45) | eye **up/down** |
| upper lid | shaft along x at (y 14.5, z 0) | horn x 30.7..34.7, body 32.2..53.7: face **-x** | socket pin at (14.5, 9.0), link holes at (0, 9.0) and (14.5, 9.0), lid crank hole at (0, 9.0). Equal cranks, both +z at rest, so a **parallelogram**: the lid turns 1:1 with the horn | lid on the **wearer's right** |
| lower lid | shaft along x at (y 23.0, z 0) | horn x 39.9..44.0, body 41.4..63.0: face **-x** | socket pin (23.0, 9.0), link (0, 9.0) to (23.0, 9.0), lid crank (0, 9.0): **parallelogram**, 1:1 | lid on the **wearer's left** |

The lid shells, measured about x from +z toward +y, cover these angles:
- upper lid: r 24.32..25.90, **43.0..111.0 deg** (the wearer's right);
- lower lid: r 22.51..24.10, **-95.0..-43.0 deg** (the wearer's left).

v66 (the printed shape) and the master's v63 bodies agree to 0.1 deg. Both lids pivot on x through the eye centre (lid
bores r 5.2 / 3.85 and r 4.0 / 2.55 along x at y 0, z 0).

### 3. Which way a bigger number turns each servo, under HANDOFF section 8's convention

HANDOFF's convention: a lower number turns the horn clockwise, seen from the horn face. So a higher number is a
positive rotation about the face's outward normal n.
- For pitch and both lids, n = -x, so a higher number is a rotation of **-(s - 90) about +x**.
- For yaw, n = -z, so a higher number is **-(s - 90) about +z** on the crank.

| servo | derivation | a higher number |
|---|---|---|
| pitch | R_x(-a) takes the gaze (0, 0, 1) to (0, sin a, cos a) | turns the eye to the **wearer's right** |
| yaw | the crank phase falls from 88, so the ball moves +x (up). The rod pushes the lever ball (0, 0, -9.2) up, the yaw member turns negative about +y, and the gaze tips toward -x | eye looks **down**. RSSR solve, master's bolted rod (L 36.496): 62 is 27.1 up, 76 is 13.8 up, 104 is 14.2 down, 118 is 29.2 down |
| upper lid | the edge at +43 closes toward 0 by +rotation about +x, and a higher number is -rotation | **opens**. 48 = shut 42 |
| lower lid | the edge at -43 closes toward 0 by -rotation about +x | **closes**. 132 = shut 42 |

This matches `EYE_SIGN = {+1, -1, +1, -1}` with config.h's definition (+1 means look right, tilt up, lid opens). It also
matches the doc's table.

**The lower-lid correction to HANDOFF section 8 stands.** The design source says so itself, independently of any
servo convention:
- `LIDS = {'upper lid': (-5.0, 50.0), 'lower lid': (-50.0, 5.0)}`: the crank rotation about +x, "45 + 45 to shut". The
  two lids shut in opposite senses.
- `SERVOS` gives all three x-shaft servos the same shaft direction (-1, 0, 0).
- The comment at `UP_HORN_Y, LO_HORN_Y` reads "the outer socket sweeps 10.9 up as its lid shuts ... the inner socket
  sweeps 10.9 down". The two sockets go opposite ways while shutting.

Same-facing servos with parallelogram drives and opposite shut senses mean the two lid servos run opposite ways.
"Lower lid 48-93, same as the upper lid" cannot be right in this line. The lower lid is 87..132, with 132 shut.

### 4. The limits in config.h

`actuators_eye_limits()` works each limit out as centre + sign x worn, and orders the two ends. As shipped:
- look 68..112
- tilt 62..118
- right lid 48..93
- left lid 87..132

The rebuilt `eye_check` printed exactly these, and "eye_check: all passed".

Against HANDOFF section 8:
- pitch and yaw are identical;
- the upper lid is identical;
- the lower lid is HANDOFF's own "mirror about 90" (87-132).

Against the oak build:
- **Lid opening past rest, my sweep (`r9b`).** Upper lid: the aluminium link is 0.350 mm from the oak front at rest,
  0.362 at 3 past open, 0.384 at 5, 0.399 at 6, 0.288 at 7, 0.132 at 8, and 0.003 at **9** (contact). Its socket stays
  0.43..0.54, its horn 1.2..2.1, and its pin 1.09..1.12. LOWER_RESULT
- So the clamp's 3 past open has about 6 deg of margin on the upper lid. The master's own `eye_links/check.json` already
  covers crank -5..50 (upper) and -50..5 (lower), with 0.35 mm minimum to the oak front. So the clamp sits inside a
  range that was checked before this change.
- **Shut (42).** Inside `check.json`'s -50..50 sweep. Nearest: the lower link to the upper-lid servo, 0.04 at -50, which
  is 8 deg beyond the clamp.
- **Look +-22.** Inside the +-25 checked in `eye-back-split.md` and `yaw_rod_bolted_check.json`.
- **Tilt +-28.** Inside `yaw_rod_bolted_check.json`'s 62..118 sweep for the bolted rod; parts touch at 54 / 126. But see
  minor point 2 for which rod is fitted.

### 5. Lid coverage of the iris and pupil

My ray-cast (`r5`):
- Iris: the r 20 eyeball cap inside r 7.5, half-angle 22.0 deg, 6000 equal-area samples. Pupil: r 3.2, 3000 samples.
  Both are weighted by apparent area.
- Occluders: the v66 lid meshes, turned about x, and the oak front as built.
- Views: orthographic, from the front and from 30 deg to the wearer's right and left.
- A sample is hidden if an occluder triangle covers its projection nearer the viewer. Barycentric test in the view
  plane, not the fact-finder's Moller-Trumbore.

| case | iris hidden | pupil hidden |
|---|---|---|
| lids at rest (90 / 90), gaze -22..+22, every view | **0.00%** | **0.00%** |
| oak front alone, gaze -25..+25, every view | 0.00% | 0.00% |
| lids at rest, gaze -23 / -24 / -25, viewer 30 deg on the wearer's left | 0.13 / 0.85 / **2.07%** | 0 |
| lids at rest, gaze +25, viewer 30 deg on the wearer's right | **0.67%** | 0 |
| lids 2 or 3 past open, gaze +-25, every view | 0.00% | 0.00% |
| gaze -22 including the yaw linkage's 2.99 deg dip, every view | 0.00% | 0.00% |
| both lids shut 42, gaze 0, front | 93.1% | 84.0% |
| both lids at 45, gaze 0, front | 100% | 100% |
| v63 lids instead of v66, gaze -25 / +25 worst view | 2.07 / 0.65% | - |

Closing one lid at gaze +-22 (front view, with the worse side view in brackets):
- right lid at gaze +22:
  - 8 closed: 0.0 [12.7]
  - 10 closed: 1.8 [18.7]
  - 12 closed: 5.3 [25.0]
  - the pupil stays clear to 12 in every view (8.4 at 14)
- left lid at gaze -22:
  - 4 closed: 0.0 [4.5]
  - 6 closed: 0.6 [8.7]
  - 12 closed: 11.5 [25.2]
  - the pupil stays clear to 12 (7.9 at 14)

These agree with the doc's numbers to within sampling:
- 0.00% at +-22;
- 0.61 / 2.03 at +-25 (mine 0.67 / 2.07);
- "the right lid may close up to 8 deg and the left up to 4" straight on;
- the pupil clear to 12;
- 2 past open clears +-25;
- shut 93.1 / 83.4 (mine 93.1 / 84.0).

**Gaze-open = rest (90 / 90) does what Kai asked**: across the whole +-22 range the lids cover none of the iris.

### 6. Up/down coupling and the gaze sign

- **Coupling.** RSSR solve with tilt held at 90, master bolted rod:
  - left 22: 2.99 deg down; left 25: 3.59 down; left 10: 1.04 down;
  - right 10: 0.49 up; right 15: 0.53 up; right 22: 0.35 up.
  - The tilt servo that keeps the eye level is 87.02 at left 22, 88.96 at left 10, 90.49 at right 10 and 90.35 at
    right 22.
  - With v66's printed rod (L 36.429): 2.76 down at left 22, 0.64 up at most.
  - So the doc's "3.0 down at full left, at most 0.53 up" and config.h's "3 does it" (servo 87) are right.
- **Gaze sign.** README "GAZE DETECTED" (2026-12-02): CH7 left mean -507.4 uV, right mean +540.1 uV. So x > 0 means the
  wearer looks right. `actuators_eye_look(+1)` gives pitch 112, which turns the eye to the wearer's right. The third
  eye copies the wearer, as intended.

### 7. Poses as shipped (from `eye_check`, rebuilt in scratch)

| pose | look | tilt | right lid | left lid |
|---|---|---|---|---|
| rest | 90 | 90 | 90 | 90 |
| reveal | 90 | 90 | 90 | 90 |
| look -1 | 68 | 90 | 90 | 90 |
| look +1 | 112 | 90 | 90 | 90 |
| look -0.5 | 79 | 90 | 90 | 90 |
| shut | - | - | 48 | 132 |

All of these are inside the limits. Every look keeps the lids at rest, which by section 5 hides 0.00% of the iris and
pupil. The lids start a frame before look and tilt (two starts a frame).

### 8. The doc and config.h

`docs/eye-orientation.md` and the eye block of `src/config.h` state the geometry correctly:
- the frame;
- which servo is which, and where each sits;
- which lid is on which side, and which way it closes;
- the assumed senses and the lid-sign rule;
- the HANDOFF correction;
- the limits and their basis;
- the coverage numbers;
- the friction-coupling direction. Looking right drags the stubs by -rotation about x, which opens the right lid and
  closes the left one, the one the iris is moving away from. So the lid the iris approaches is dragged open, as stated.

The picture `eye-worn-orientation.png` is drawn correctly:
- seen from the front, the upper (red) lid is on the viewer's left, which is the wearer's right;
- the lower-lid servo is drawn outboard of the upper-lid servo on that side, and the yaw servo on the other side;
- at gaze left the iris moves to the viewer's right.

## Minor points

1. **The 0.00% has no margin at +-22 from the side.** It holds only if each lid sits exactly at its fitted rest. A lid
   2 / 3 / 5 deg more closed than nominal hides this much of the iris from 30 deg off-axis at +-22:
   - right lid: 0.25 / 1.43 / 5.1%;
   - left lid: 1.15 / 2.65 / 6.5%.

   The front view and the pupil stay at 0 in every case. Sources of such an error: servo deadband, the pulse the horns
   were fitted at, and HANDOFF 9's friction drag on the lid the iris moves away from.

   Setting `EYE_LID_GAZE_OPEN_DEG` to 2 or 3 costs nothing: the link is 0.362 mm from the oak front at 3 past open
   against 0.350 at rest, and the clamp allows 3. It clears +-25 from every view, and absorbs a 2-3 deg centring error
   at +-22. This is a suggestion, not a defect: "fairly open" is already met.

2. **The tilt-limit basis cites a rod that is not fitted.** The doc's tilt row and config.h's "the rod's parts touch at
   36" come from the **bolted** rod. `hardware/cad/master/docs/yaw-rod-bolted.md` says of that rod: "Nothing printed,
   fitted or tried."

   The fitted printed v3 rod is in the same check (`eye_links/yaw_rod_bolted_check.json`, "original v3 (baseline),
   servo 62-118"):
   - rod body to the aluminium yaw crank: 0.002 mm at [98, -5];
   - rod body to the oak back: 0.066 at [90, -25].

   That is a graze, not an interference, and gaze use never moves tilt. Still, the doc should say which rod the 62..118
   clearance belongs to.

3. **The un-trimmed centre shifts every limit with it.** The doc says a 1500 us fitting pulse puts the firmware's 90
   (1450 us) "about 5 deg off the fitted rest. That is inside every clearance above". That is true of the rest pose
   itself. But until `EYE_CENTRE_DEG` is trimmed, each clamp end moves the same 4.7 deg (at the firmware's 10.6 us/deg)
   relative to the real rest. Under HANDOFF's convention:
   - pitch 68 would be 26.7 deg left, past the +-25 checked;
   - the right lid's 48 would be 46.7 deg shut, past the 45 travel and HANDOFF's 42 stop.

   Bench step 1 (trim first) and the order "step 4 only after 1-3" already cover this. The sentence should say the
   clamp ends move too.

   The same applies to "Steps 1 to 3 ... inside every servo's clearance whichever way it turns". A 5 deg nudge on top of
   a 5 deg pulse offset, the opening way, reaches the right lid's link contact (9 deg past open, `r9b`). The two-step
   88-then-85 procedure is what protects it, and it does.

4. **The bench sweep build is safe only with the default plug order.** `bc_eye_servo_sweep` drives `EYE_1` between 68
   and 112 from boot. If `EYE_1` is really a lid, that drives the lid 22 deg past open into the oak front; contact is at
   about 9 (right) or about 12 (left). This existed before the change (30 / 150) and is now smaller. The doc already
   says to run the bench check before this build. Noted only because the clamp cannot catch it.

5. **The master's hardware doc still has the HANDOFF slip.** `hardware/cad/master/docs/eye-links-alu.md` (line ~133)
   says the lower lid's "servo clamp (eye HANDOFF.md section 8, 48-93) stops the lid at -42". In this line that clamp is
   87..132. The firmware doc points this out; the hardware doc itself is unchanged. That is outside the firmware, and
   worth a one-line note there.

6. **HANDOFF section 9's coupling numbers are from another linkage.** HANDOFF quotes "-0.7 at pitch -25, +3.2 at +25".
   That is the same shape as this solve: the large side is design pitch +, which is the wearer's left. The magnitudes
   differ, because HANDOFF's numbers predate the bolted / RSSR rod. Nothing to change; noted so nobody "fixes"
   `EYE_LOOK_LEVEL_LEFT_DEG` from HANDOFF.

## Not checked

- Anything on the real eye. Every "a higher number" above rests on HANDOFF section 8's unverified servo convention, as
  the doc says. The geometry fixes only the relative senses: pitch, yaw and both lids flip together, and the two lids
  always run opposite.
- The plug order.
- The pulse each horn was fitted at.
- Coverage on the painted iris, as opposed to the paint guide.
- Coverage from views tilted up or down. Only views turned about the vertical axis were cast.
- The lid-shell-to-back clearances. I relied on the master's existing sweeps for those.
- Firmware behaviour beyond the eye limit and pose code. That is the code review's job:
  `docs/review-2026-12-12-eye-code.md`.
