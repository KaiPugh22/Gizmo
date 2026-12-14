# The third eye as worn: roles, directions, limits, poses and the look API

Written 2026-12-12, from what Kai said that day:

> "I was also thinking that we are likely going to have to adapt the software for the fact that the eyes now flips
> the other way. And also, I need to have it so that the eye is fairly open for the gaze stuff to still work, because
> the gaze only works like left and right, not up and down. So I can't have the eyelid covering like lots of the eye.
> It needs to be fairly... yeah."

> "The I is now not the orientated the way that I's normally go." ("I" = eye.)

**How it was read.**
- The eye sits on the crown turned 90 deg from the frame it was designed in, with the motors at the top. So the
  servo the design calls "pitch" turns it left/right, "yaw" turns it up/down, and the "upper" and "lower" lids close
  from the wearer's right and left, not from above and below.
- The gaze channel (CH7) sees only left/right, so only the left/right servo should follow gaze. Up/down has no input
  and stays centred.
- The lids close from the same sides the iris moves toward. So whenever the eye may look sideways they are held well
  open: the iris must stay in view across the whole left/right range.

Nothing here has been run on the eye. It compiles, and the host check passes (see the end of this page). The
directions are reasoned from the geometry and are **not measured**: do the bench check below before anything else.

![The third eye as worn, three gazes](eye-worn-orientation.png)

`eye-worn-orientation.png` (beside this page) is the eye as worn, seen by someone facing the wearer, at full left,
rest and full right.

## The eye is mounted turned 90 deg

The eye's own frame is the worn frame, with no mirroring: **+x up, +y the wearer's right, +z forward** out of the
forehead.
- The design source (`~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py`) draws it with X = viewer's right,
  Y = up. Then, from 2026-11-20 ("Small"), Kai mounts it vertically with the motors at the top, "so +x is up when
  worn". Turning viewer's-right to up sends the old up (+Y) to the viewer's left, which is the wearer's right.
- The crown master places it that way (`class Eye` in `hardware/cad/master/fusion_master.py`): the eye's +x goes to
  the band's up, its +y to the band's right side, its +z forward.
- All four servo bodies sit at x 27.7 to 63.1, above the eye: motors at the top.

## What each servo does, worn

| role (firmware) | the design calls it | where it sits | what it moves, worn | a bigger number (assumed) |
|---|---|---|---|---|
| `EYE_LOOK` | pitch | above the eye on the centreline, shaft along x, horn facing down | the gimbal ring, 1:1: the eye turns **left/right** | eye turns toward the **wearer's right** |
| `EYE_TILT` | yaw | above the eye on the wearer's left (x 36, y -12), shaft along z, horn facing back | crank, rod, lever, yaw member: the eye tips **up/down** | eye looks **down** |
| `EYE_LID_R` | upper lid | above the eye on the wearer's right (y 14.5), horn facing down | the lid on the **wearer's right**, 1:1 through a parallelogram link; it closes sideways toward the wearer's left | the lid **opens** |
| `EYE_LID_L` | lower lid | above the eye on the wearer's right, outboard (y 23.0), horn facing down | the lid on the **wearer's left**, 1:1; it closes toward the wearer's right | the lid **closes** |

Both lids turn about the same axis as the left/right look. So the lid the iris moves toward is always one of these
two: the right lid when the eye looks right, the left lid when it looks left.

## Roles and plugs

The four eye channels are `EYE_1` to `EYE_4` on U22 (`src/actuators.h`):

| plug | U22 channel | J22 pin | default role |
|---|---|---|---|
| `EYE_1` | LED0 | 7 | `EYE_LOOK` |
| `EYE_2` | LED1 | 8 | `EYE_TILT` |
| `EYE_3` | LED2 | 10 | `EYE_LID_R` |
| `EYE_4` | LED9 | 12 | `EYE_LID_L` |

**Wired by Kai, 2026-12-14** (jumper colours, each servo's signal to its J22 pin; one shared +5 V / GND pair,
spliced, about 5 cm of 28 AWG):

| plug | jumper colour | servo, as mounted | role |
|---|---|---|---|
| `EYE_1` (J22.7) | **brown** | centre servo above the eye | look left/right |
| `EYE_2` (J22.8) | **blue** | servo on the wearer's left | tilt up/down |
| `EYE_3` (J22.10) | **orange** | the lower of the two lid servos, nearer the eye (design "upper lid", face x 35.03) | lid on the wearer's right |
| `EYE_4` (J22.12) | **purple** | the topmost lid servo, further out (design "lower lid", face x 44.28) | lid on the wearer's left |
| +5 V (J22.9) | **red** | all four reds spliced | |
| GND (J22.11) | **black** | all four browns spliced | |

The lid servos cross: both sit on the wearer's right, and the topmost one drives the left lid. The jumper brown on
`EYE_1` is a signal; on the servo leads brown is ground. This matches the default `EYE_ROLE_PLUG`; the bench check
below still confirms each direction.

*Before 2026-12-14:* no document recorded which servo was on which pin; the 2026-12-10 audit only said to make a 2x3
adaptor and "label the order".

To change it, edit one line in `src/config.h`:

```cpp
constexpr uint8_t EYE_ROLE_PLUG[4] = {1, 2, 3, 4};   // {look, tilt, right lid, left lid}: which EYE_n each is on
```

The static check refuses a table that puts two roles on one plug. `eye roles` on the console prints the table as the
firmware has it.

## Which way each servo turns: reasoned, not measured

The eye HANDOFF (`~/Downloads/ThirdEye_v6_STL/HANDOFF.md`, section 8) assumes that a **lower number turns the horn
clockwise, seen from the horn face**. So a bigger number turns it counter-clockwise. That is the same assumption the
wings make for the MG90S (`docs/wings-assembly.md`). Nobody has checked it on the eye's servos, which are DM-S0020s.

Under that assumption, the geometry gives each servo's sense (the table above). `src/config.h` holds it as one sign
per servo, in worn terms: **+1 if a bigger number turns it the worn way** (look to the wearer's right, tilt up, lid
opens), -1 if the other way.

```cpp
constexpr int8_t EYE_SIGN[4] = {+1, -1, +1, -1};   // {look, tilt, right lid, left lid}
```

- **The two lids run opposite ways, for certain.** Both lid servos face down, both drives are parallelograms, and the
  two lids close in opposite senses about the same axis. This does not depend on the servo assumption. The host check
  fails if the two lid signs are ever the same.
- **All four are the same servo model.** If the bench shows one servo running the other way, expect all four to. The
  other consistent set is `{-1, +1, -1, +1}`.
- **A correction to the eye HANDOFF.** Its table gives the lower lid "48-93, same as the upper lid". That line comes
  from the v11 design, where the lower-lid servo sat on the far side and faced the other way. In the compact line on
  the crown, both lid servos sit at the top on the wearer's right, facing down, so the lower (left) lid's range is the
  upper's **mirrored about 90: 87 to 132**, with 132 shut. Commanding it to 48 would drive it 42 deg the **open** way,
  into the oak front. `hardware/cad/master/docs/eye-links-alu.md` repeats the slip ("the servo clamp 48-93 stops the
  lid at -42").

**Why the clamp cannot catch a wrong sign.** Each servo's limits are worked out from its sign. With a wrong sign, a
command that should shut a lid is inside the limits in command degrees, but it turns the lid the open way, straight
into the oak front. So the lid signs must be seen on the bench **before** `eye shut` is ever used (step 3 below).
Nothing automatic depends on a sign: boot and the reveal put every servo at its centre.

## Limits

`src/config.h` holds the limits in worn degrees from each servo's centre. `src/actuators.cpp` turns them into command
degrees through the centre and the sign, and clamps every eye move to them in one place, the same place that clamps
the wings. That covers the raw `eye` command, `eye look`, `eye centre`, `eye open`, `eye shut`, boot, the reveal and
the bench sweep build. A clamped command still moves, but stops at the limit, and the console says so (`eye LED0 asked
120, held to its limit 112`). The old reveal pose {120, 60, 120, 60} was outside every range; the bench sweep build's
30 / 150 on `EYE_1` now becomes 68 / 112, the whole look range at full speed.

| role | worn limits | command limits (as shipped) | basis |
|---|---|---|---|
| look | +-22 (`EYE_LOOK_MAX_DEG`) | **68 to 112** | HANDOFF 8. The crown's oak build is checked clear to +-25: `eye-back-split.md` swept look +-25 x tilt +-30 against the oak back, cup, pitch seat and aluminium plate with nothing touching (nearest, the gimbal ring to the seat, 0.13 mm); `yaw-rod-bolted.md` nearest 0.11 mm; `eye_links_check.py` lower link to the pitch horn 0.68 mm. So 22 leaves 3 deg of margin. |
| tilt | +-28 (`EYE_TILT_MAX_DEG`) | **62 to 118** | HANDOFF 8. `yaw-rod-bolted.md`: the bolted rod swept over 62 to 118 x look +-25 is clear (nearest 0.11 mm, a washer); its parts touch at 54 / 126. The aluminium yaw crank is clear over +-36 (`eye-links-alu.md`). |
| right lid | shut 42 (`EYE_LID_SHUT_DEG`) to 3 past open (`EYE_LID_PAST_OPEN_MAX_DEG`) | **48 (shut) to 93** | Shut: 42 of the 45-deg travel, so the lids do not squeeze and stall (HANDOFF 8); `eye_links_check.py` is clear over -5 to 50. Open: the aluminium link meets the oak front's link cavity about **8.9 deg** past open (0.35 mm at rest, 0.40 at 6 past, 0.13 at 8, touching near 9). The design's own open end is 5 past (0.38 mm). 3 past keeps about 6 deg of margin. |
| left lid | the same | **87 to 132 (shut)** | The right lid's range mirrored about 90 (see above). Its link meets the oak front about **12 deg** past open, so 3 past keeps about 9. |

The lid shells themselves never limit opening; the links do.

**Command degrees are not shaft degrees.** The firmware maps 0 to 180 onto 500 to 2400 us (the MG90S numbers it
started with), so 90 is 1450 us. Each horn was fitted "with its servo at 90" (HANDOFF 8), but what pulse that 90 was is
not recorded. If it was a servo tester's 1500 us, the firmware's 90 sits about 5 deg off the fitted rest. That is
inside every clearance above, but trim it: each servo's centre is its own number,

```cpp
constexpr int16_t EYE_CENTRE_DEG[4] = {90, 90, 90, 90};   // {look, tilt, right lid, left lid}
```

and its limits move with it. Trim a centre by watching (bench step 1): the eye looking straight ahead, and each lid at
its open rest.

## Poses, and why the lids stay at rest

Every pose is in worn degrees (`EyePose` in `src/actuators.h`) and goes through the same clamp. Each one moves the lids
first and the look and tilt servos a frame later (two starts a frame, `EYE_MAX_SIMULTANEOUS_STARTS`), then the eye
goes limp, like every eye move.

| pose | look | tilt | lids | used by |
|---|---|---|---|---|
| rest | 0 (ahead) | 0 | gaze-open | boot, after the wings; `eye centre` |
| reveal | `EYE_REVEAL_LOOK_DEG` (0) | 0 | gaze-open | the reveal, after the wings and fans |
| look(x) | x times `EYE_LOOK_GAZE_DEG` (22), x from -1 to +1 | 0 | gaze-open | `eye look <x>`; the hook for gaze |
| open | (not moved) | (not moved) | gaze-open | `eye open` |
| shut | (not moved) | (not moved) | shut, 42 | `eye shut` only |

**The lids' gaze-open angle is rest (`EYE_LID_GAZE_OPEN_DEG = 0`, so 90 / 90).** Kai asked for the eye "fairly open"
so the lids do not cover "lots of the eye" while it looks left and right. Rest already does that completely. A
ray-cast of the iris (the paint guide's r 7.5) and pupil (r 3.2) against the printed lids and the oak front, as built,
gives:
- At rest, over the whole gaze range of +-22 deg, the lids hide **0.00%** of the iris and of the pupil, seen from the
  front and from 30 deg to either side. The oak front hides 0.00% too, even at +-25.
- Opening the lids further hides nothing less (it is already nothing). It only moves the aluminium links toward the
  oak front.
- There is not much room the other way. From all three views the iris is clear out to 22 deg only with both lids at
  rest. Straight on, the right lid may close up to 8 deg and the left up to 4 before the iris edge goes under. The
  pupil stays clear from all three views with each lid closed up to 12.
- At +-25 the iris would lose 0.61% (right lid) and 2.03% (left lid) when seen 30 deg off to the side. Setting
  `EYE_LID_GAZE_OPEN_DEG` to 2 (servos 92 / 88) clears that, and is still inside the clamp.

So the lids sit at rest whenever the eye may look sideways, and boot puts them there.

**Shut** is 42 deg from rest. Straight on, with the eye centred, both lids shut hide 93.1% of the iris and 83.4% of
the pupil (full cover would be 45). Nothing blinks yet, so only the console's `eye shut` uses it.

**The reveal looks straight ahead.** Nothing tells the eye where to look at the reveal: the gaze detector is not on the
board. A sideways glance would be a made-up gesture, so it is centred. A gentle glance is safe if wanted:
`EYE_REVEAL_LOOK_DEG` takes any value within +-22 (the static check refuses more), and the lids stay at rest, which
hides none of the iris anywhere in that range.

**Up/down is held centred.** Nothing measures vertical gaze on the crown. But the yaw linkage tips the eye a little as
it looks left and right, with the tilt servo held at 90: **3.0 deg down at full left**, and at most 0.53 deg up to the
right (solved from the bolted rod's joint centres, an ideal rod). `EYE_LOOK_LEVEL_LEFT_DEG` tilts it back up in
proportion to how far left it looks; **3** cancels the dip (the tilt servo goes to 87 at full left). It ships at 0,
which holds up/down exactly centred, because the dip is small, the rod's ball play will blur it, and a level of 0
moves one servo fewer.

**The lids are powered while the eye turns.** The lids ride on the gimbal's stubs, so turning the eye drags them a
little (HANDOFF section 9). With their servos holding, that only takes up slop, about 1 to 2 deg, and always in the
harmless direction: the lid the iris moves toward is dragged open. With their pulses off, a lid could be carried open
until its link meets the oak front, and would then jump on the next command. So every look moves the lids too, and
they start first.

## The look API, for gaze

```cpp
bool actuators_eye_look(float x, Phase phase);   // x from -1 (the wearer's left) to +1 (the wearer's right)
```

- `x` maps linearly onto +-`EYE_LOOK_GAZE_DEG`, rounded to whole degrees, through the look servo's sign. As shipped:
  -1 is servo 68, 0 is 90, +1 is 112. Past +-1 is held to +-1.
- The tilt stays centred (or levelled, above), and both lids go to gaze-open in the same move.
- It obeys every rule a move does: wings and eye never move together, two starts a frame, no actuator in a measuring
  phase, the clamp.

**Which way.** The third eye faces forward from the forehead like the wearer's own eyes, so it copies them: the wearer
looks to their left, the third eye turns to the wearer's left. CH7 is LOR_R minus LOR_L, and on BC-EYE it read
**+540 uV looking right and -507 uV looking left** (2026-12-02, README "GAZE DETECTED"). So positive CH7 means the
wearer looks right, which is positive `x`. The laptop simulator's gaze value (`tools/sim.py`, `gaze.x`, -1 to +1,
positive right) can be passed straight in.

**Not wired.** The worn build never calls `actuators_eye_look()`. Two reasons:
- the gaze detector is not validated (`glance.py` 18/20 in sample, 12/19 frozen; the BC-EYE integrator in `sim.py`
  runs on the laptop only);
- no phase streams CH7 while the eye may move. Actuators run only in `PHASE_IDLE` and `PHASE_REVEAL` (`src/phase.h`),
  and the reading stops the ADS stream before the reveal. Following gaze needs an idle-type state with the actuator
  rail up and the ADS streaming, and a measurement of how much the servo current on GND_MAIN disturbs CH7.

## Console

| command | what it does |
|---|---|
| `eye roles` | Prints each role's plug, U22 channel, J22 pin, centre, sign and limits, then the look ends, the lid angles and the boot and reveal looks. |
| `eye <a> [<b> <c> <d>]` | Raw angles in **plug order**, `EYE_1` first. Only the servos given an angle move, so to move `EYE_3` give `EYE_1` and `EYE_2` their current angles. Clamped to each plug's role limits. |
| `eye look <x>` | x from -1 (the wearer's left) to +1 (right). Lids to gaze-open, up/down centred. |
| `eye centre` | The rest pose: ahead, up/down centred, lids gaze-open. `eye rest` and `eye center` work too. |
| `eye open` | Both lids to gaze-open. Look and tilt are not moved. |
| `eye shut` | Both lids shut. Look and tilt are not moved. **Only after bench step 3.** |

Every one but `eye roles` needs `act on`, and is refused while the wings move or are held (`wings release` first),
and in a measuring phase.

## Bench check at first power, with the eye assembled

Do this before any `eye look`, `eye shut`, the `bc_eye_servo_sweep` build or `tools/sweep.py` on the eye. Until it is
done, the plug order and the lid signs are guesses. A wrong plug puts one servo under another's limits, and a wrong lid
sign turns "shut" into "open past the oak front". Boot and the reveal are safe meanwhile: they put every servo at 90.
Steps 1 to 3 move one servo at most 5 deg from 90. That is inside every servo's clearance whichever way it turns
and whichever plug it is on: look +-25 is checked clear, tilt +-28, and each lid opens about 9 or 12 deg before its link
touches.

1. Power the board, open the console (`pio device monitor`), `act on`, then `eye centre`. Every servo goes to 90.
   - The eye should look **straight ahead**, and each lid should sit at its **open rest**, its edge well clear of the
     iris on its own side.
   - If a lid looks visibly closed, or pressed open against the front, or the eye looks off to one side, the "90" the
     horns were fitted at was a different pulse. `oe off`, and trim that servo's `EYE_CENTRE_DEG` before going on
     (build, flash per `docs/flashing.md`, `eye centre` again).
2. `eye roles`, and check the table is the one above.
3. **Nudge one plug at a time**, from 90, and write down what moves and which way. Watch from the front, facing the
   wearer: the wearer's right is on **your left**.

   | command | moves | expected, if the plug order and signs are as shipped | if not |
   |---|---|---|---|
   | `eye 95` | `EYE_1` | the **eye** turns toward the **wearer's right** (your left) | it turns the other way: `EYE_SIGN[0]` to -1 |
   | `eye 90 95` | `EYE_2` | the **eye** tips **down** | it tips up: `EYE_SIGN[1]` to +1 |
   | `eye 90 90 88`, then `eye 90 90 85` | `EYE_3` | the lid on the **wearer's right** starts to **close**, toward the middle | it opens at 88: stop there (`eye centre`, do not go on to 85), and `EYE_SIGN[2]` to -1 |
   | `eye 90 90 90 92`, then `eye 90 90 90 95` | `EYE_4` | the lid on the **wearer's left** starts to **close** | it opens at 92: stop there, and `EYE_SIGN[3]` to +1 |

   Go back to `eye centre` after each. The lids go in two small steps because a lid that turns the wrong way opens
   toward the oak front: the right lid's link touches about 9 deg past open, less if its 90 is already off (step 1).
   - **Something else moved** (say `eye 95` moved a lid): the plug order differs. From your notes, set
     `EYE_ROLE_PLUG` to `{plug of the look servo, plug of the tilt servo, plug of the right lid, plug of the left lid}`,
     build, flash and do this step again. Until then each plug is clamped to the limits of the role it is assumed
     to have, not of the servo really on it. The nudges are inside every servo's clearance either way, but nothing
     bigger is.
   - **One sign wrong:** expect all four to be, since they are one servo model. The two lid signs must stay opposite
     (the host check fails otherwise). The consistent flip is `{-1, +1, -1, +1}`.
   - After any edit: build, run the host check (below), flash, `eye roles`, and do this step again.
4. Only now, in worn terms:
   - `eye look -1`: the eye turns to the **wearer's left** (your right). The whole iris stays in view; no lid touches it.
   - `eye look 1`: the same to the wearer's right. Then `eye look -0.5`, `eye look 0.5`, `eye centre`.
   - `eye shut`: both lids close toward the middle and nearly meet (42 of 45 deg). Stop at once if either one heads
     the other way, hums, or presses on something: `oe off`.
   - `eye open`: both back to rest.

## What to edit, and where

All in `src/config.h`, in the eye block under the wings. Each edit is one number; the static checks refuse
impossible values. After an edit: host check, build, flash on the bench (`docs/flashing.md`), `eye roles`.

| to change | edit |
|---|---|
| which plug a servo is on | `EYE_ROLE_PLUG` |
| a servo that turns the other way | its `EYE_SIGN` |
| where a servo's 90 really is | its `EYE_CENTRE_DEG`; its limits move with it |
| how far gaze turns the eye | `EYE_LOOK_GAZE_DEG` (not above `EYE_LOOK_MAX_DEG`) |
| how open the lids stay while gazing | `EYE_LID_GAZE_OPEN_DEG` (0 = rest; 2 = clear to +-25 from the side) |
| where the reveal looks | `EYE_REVEAL_LOOK_DEG` (0 = ahead) |
| cancel the dip when looking left | `EYE_LOOK_LEVEL_LEFT_DEG` (3) |

## What was checked

- **Host check:** `test/host/eye_check.cpp`, run with `make eye_check && ./eye_check` in `test/host` (and part of
  `make check`). It builds the shipped `src/actuators.cpp` and `src/config.h` with a recorded PCA9685, as the wing
  check does. It checks:
  - the role table: four roles on four plugs, one each, and back;
  - the two lid signs are opposite; it prints a note if the four are not one of the two consistent sets;
  - each servo's limits against config.h, and inside the geometry's envelope (look 25, tilt 35, lid 8 past open and
    45 shut); with the numbers as shipped, the HANDOFF's ranges with the left lid mirrored (68..112, 62..118, 48..93,
    87..132);
  - `look(x)` from -1.2 to 1.2: inside the gaze range, rounding to the nearest degree, rising with x, the wearer's
    left below centre, tilt centred (or levelled), lids at gaze-open; -1 is 68 and +1 is 112 as shipped;
  - rest, reveal and looks land unclamped and inside the limits, the lids start a frame before look and tilt, and
    everything goes limp afterwards; `open` and `shut` move only the lids;
  - the clamp, through every path: raw moves (including the old reveal {120, 60, 120, 60} and the old bench sweep's
    30 / 150), single channels, a wild pose, wild lid angles, and look past +-1;
  - the eye waits for the wings and the wings for the eye, no eye move while the wings are held, every measuring
    phase and the fault phase refuse, the reveal phase may move it, a wing channel in an eye move is refused, and the
    outputs off refuse.
  - Changing config.h was tried on a scratch copy: lids with the same sign, look limit 30 and lid past-open 10 each
    fail the check; two roles on one plug and a reveal look of 30 fail to compile; all four flipped, the plugs
    swapped, a level of 3, a gaze range of 15, a gaze-open of 2 and centres trimmed all pass; only the look sign
    flipped passes with the note.
- **The wing check** (`wings_check`) still passes: the wings' clamp is the same code, now shared.
- **All three builds compile:** `bc_eye`, `bc_eye_worn` and `bc_eye_servo_sweep`.
- **Not checked:** anything on the real eye. The plug order, the signs, the pulse each horn was fitted at, and the
  lid coverage on the painted iris are bench work. The coverage is a ray-cast against the v66 lid meshes and the oak
  front as built, with orthographic views turned about the vertical axis only, the paint guide as the iris, and a
  2-deg lid grid, so its thresholds are good to about 1 deg. The link-to-oak-front contact angles come from a 2-deg
  sweep. All of it was worked out on 2026-12-12 from the eye's v66 solids, the master's v63 bodies and its oak front as
  built (`hardware/cad/master/ref/`), reusing `hardware/cad/master/tools/eye_links_check.py` read-only; the picture
  beside this page comes from the same work.
