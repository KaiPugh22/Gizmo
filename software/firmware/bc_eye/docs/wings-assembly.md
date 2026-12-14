# Wings: servo angles, limits, and the assembly pose

Written 2026-12-11, from Kai's list that night (line 14 of
`hardware/cad/master/docs/kai-dictated-2026-12-11.md`):

> "Based on the Fusion model now, can you program the wing servos in for what they should be and like what their
> limits should be, or wire them up so they return to their rest position before doing assembling the wing part."

And line 10: "I'm not going to use bearings for the guide ... an M2 bolt with a printed thing on".

**How it was read.** Three things.
- Each of the four wing servos gets its end angles and hard limits from the wing model as it is now. No command can
  drive a servo past its limit.
- A command drives all four to the pose the wing is assembled in, and holds them powered there. Then the horns, the
  24T and the 16T can go on at a known angle.
- The fan's spread end is set for the printed (PETG) follower sleeve, which reaches less far than brass.

**Where the numbers come from.** Every number comes from the wing model:
- `hardware/cad/wings/wings.py`: `SWING`, `BETA_IN`, `beta_of`, `RACK_DEG`, `TRAVEL`, `RIB_OPEN`, `RIB_SPAN`, and
  `pinion24_mat` / `pinion16_mat` for which way each pinion turns;
- `check.json`: `overshoot` and `mech.drive`;
- the wings README: "How it moves", "Drive", "Assembly", "Checks";
- `hardware/cad/wings/docs/servo-angles.md`, the wing session's servo table. It appeared at 02:58 on 2026-12-11,
  after the first version of this page. Its end angles and margins agree with this page, with **one difference**:
  it gives the right swing's folded end as 11. This page gives 169, because the swing and the fan must turn opposite
  ways (next section). The table does not say which way each servo turns. The hub reconciles the two.

Nothing here has been run on a board. It compiles, and the host check passes (see the end of this page).

## Wiring (what the firmware expects)

The swings are on U22 (the PCA9685); the fans are on two nRF pins at `J18` (since 2026-12-14). Every servo takes its
power from `J22` (VACT and GND_MAIN), like the eye servos.

| servo | driven by | firmware id | how it gets there |
|---|---|---|---|
| right swing (turntable) | U22 LED4 | `SERVO_WING_R` = 4 | `J22.2` |
| left swing | U22 LED3 | `SERVO_WING_L` = 3 | `J22.1` |
| right fan (cam stack) | nRF `P0.02` | `SERVO_WING_R_FAN` = 16 | `J18.9`, grey jumper, signal only |
| left fan | nRF `P0.03` | `SERVO_WING_L_FAN` = 17 | `J18.10`, green jumper, signal only |

**Changed by Kai, 2026-12-14: the fans go on J18 instead of hand-soldered wires to U22's LED10/LED11.** Only each fan's
signal goes to J18. Its red and brown are spliced into the same wing's swing lead, so its power comes from J22. A servo brown
never goes on J18: pins 2 and 6 there are `GND_EEG`. Jumper colours (as dictated; "P0.02 green ... P0.02 grey" was
read as grey for P0.02, green for P0.03):

| fan | port | J18 pin | jumper |
|---|---|---|---|
| right fan | `P0.02` (AIN0) | 9 | **grey** |
| left fan | `P0.03` (AIN1) | 10 | **green** |

**Firmware, 2026-12-14:** the fans are pulsed by `lib/pin_servo`: each fan has its own nRF PWM module (the core's
HardwarePWM), 50 Hz in 1 us steps, the same 500 to 2400 us map as U22. A fan that goes limp after a move finishes its
last pulse and then holds low, so no pulse is cut short. Their ids are 16 and 17, past U22's sixteen
channels, so a slip cannot send a fan pulse to a U22 output. The PCA9685's OE kill does not reach these pins, so
the firmware does it:
- a fan pin that is not pulsing is driven **low**, from `actuators_begin()` on (before that, after reset, it floats
  with the servo's rail still off);
- `actuators_outputs_disable()` (the hard kill, and the sag guard's kill hook) and a brownout reinit stop both fans
  at once;
- if U22 does not come up, a reinit fails, or a U22 write fails mid-session, nothing moves until a good reinit, the
  fans included, so they cannot spread with the swings dead;
- a fan is pulsed only while U22's outputs are enabled **and** `VACT` is up (`actuators_set_rail_query`), and
  `actuators_tick()` stops a pulsing fan the moment `VACT` reads down.

`wings limits` prints the fans as `P0.02 J18.9` and `P0.03 J18.10`. The bench page is
`hardware/cad/wings/docs/assembly/lego/servo_wiring_board.png`. The same table is in
`hardware/electronics/gpio-allocation.md`.

*Before 2026-12-14:* the fans were U22's LED10 and LED11, which rev1 does not bring out to a pad, so each needed a
wire soldered to U22 pin 17 or 18 (TSSOP-28).

## Which way each servo turns

On each wing, the swing servo and the fan servo must turn **opposite ways**. Seen from the spline end (looking down
at the gear):
- **swing: clockwise** going from folded to in (`pinion24_mat` in `wings.py`: the 24T turns by minus the turntable
  angle, and the turntable angle rises from folded to in);
- **fan: counter-clockwise** going from folded to spread (`pinion16_mat`: the 16T turns by minus 85.94 deg per 12 mm,
  and the travel falls from 12 to 0 from folded to spread).

The left wing is the mirror, so on the left both are the other way round: swing counter-clockwise to in, fan
clockwise to spread.

Both are MG90S. An MG90S always turns the same way for a bigger number. TowerPro's SG90 and MG90S sheets show the longer pulse
(the bigger number) turning it counter-clockwise, seen from the horn. That is the assumption in `config.h`. So on
the right wing the fan's number goes **up** to spread (47 to 123) and the swing's goes **down** to in (169 to 11).
On the left wing, the opposite.

**This is an assumption, not a measurement.** Meshing the gears at the assembly pose fixes where folded is. It does
**not** fix which way the next move turns. A servo that turns the wrong way drives straight into a stop: a swing
past folded into the 24T, a fan into its cam slot ends. The clamp cannot catch it, because the wrong-way move is
inside the limits in command degrees. So the bench steps check each bare spline's direction **before** any gear goes
on (step 4).

## Angles and limits

Each servo has an angle for each end of its travel. The **hard limit** is how far past an end any command may go.
`src/config.h` holds the numbers. `src/actuators.cpp` clamps every wing move to the limits, in one place. That covers
the stages, the console's raw `wing` command, boot homing, the reveal and the bench sweep. A clamped command still
moves, but stops at the limit, and the console says so (`wing LED4 asked 180, held to its limit 172`).

The left wing's numbers are the right's mirrored about 90.

| servo | folded | other end | hard limits | the reason for each number |
|---|---|---|---|---|
| right swing, LED4 | **169** | in **11** | **11 to 172** | 157.5 deg from folded to in, 1:1 through her 24T and sector. 158 whole degrees centred on 90, so each end is 0.25 past the model. 3 past folded (172), none past in. |
| left swing, LED3 | **11** | in **169** | **8 to 169** | The mirror. |
| right fan (`P0.02`) | **47** | spread **123** (printed sleeve); full **133** (brass) | **47 to 133** | 85.94 deg of servo is the 12 mm of rack, centred on 90. The spread stage goes 76 from folded (see below). The limits are the ends of the **full** travel. |
| left fan (`P0.03`) | **133** | spread **57**; full **47** | **47 to 133** | The mirror. |

**All the angles and margins are in command degrees.** The firmware maps 0 to 180 onto 500 to 2400 us. Whether one
command degree is one degree of shaft depends on the servo, and nobody has measured these. A servo with 10 percent
less range would leave a swing 16 deg short of in. That is why each end is trimmed on the bench by watching it.

**Why each limit is where it is**
- **Swing, 3 past folded.** Past the folded end, the head's oak block swings toward the 24T pinion. From
  `check.json` → `overshoot`: 3.66 mm at the end, 2.79 at 3 deg past, 1.76 at 6, 0.67 at 10. The crown itself gets no
  closer (the green stone's cradle stays 4.2 mm or more away). 3 deg is the margin the wing README already set.
- **Swing, none past in.** Her sector has only 7.5 deg of teeth beyond the in end; past that the 24T runs off the
  teeth and the wing is free. The wing session's table says to treat the in end as a stop at nominal, so the limit
  is the in end itself. (The first version of this page allowed 2 deg past; changed to match the table.)
- **Fan, none past either end.** The cam plates' slot ends are hard stops. The leading follower reaches its slot end
  0.14 mm past each end of the 12 mm, which is 1.0 deg of servo (wings README, "Checks", End stops). The whole-degree
  ends (47, 133) are already 0.03 deg past the model's (47.03, 132.97). A limit 1 deg further out would put the
  servo at or into the stop, so it would let a stall through and buy no useful travel. A stalled fan servo can put
  60 to 570 N on one M2 follower, and an M2 bends at about 150 to 236 N. So the limit is the end.
- **Fan spread target, 76 from folded.** The follower is an M2 screw with a sleeve that rolls in the slot, and no
  bearing (Kai's pick). Near full spread the slot drives the leading follower at a shallow angle. If friction is too
  high there, the follower locks and the whole cam stack stops. From the wings README's "Drive" table and `mech.drive`:

  | sleeve | friction at the slot | leading blade stops at | rack short of full | servo short of full |
  |---|---|---|---|---|
  | brass, greased | 0.08 to 0.10 | 33.6 deg (full spread) | 0 | 0 |
  | **printed PETG, greased** | 0.13 to 0.17 | **32.5 to 28.4 deg** | 0.27 to 1.30 mm | 1.9 to 9.3 deg |
  | either, dry | about 0.23 | 22.5 deg | | |

  The blade angle is linear in the rack's travel (`rib_angle` in `wings.py`: 33.554 deg less 47.55 deg per 12 mm). The
  servo turns 85.94 deg per 12 mm. So the worst greased PETG case locks 1.30 mm, or 9.3 deg of servo, short of full.
  Rounded down, that leaves 86 - 10 = **76**. At 76 the fan stops at 28.0 deg, just short of where a stiff PETG sleeve
  would lock. Asked to go further, the servo only presses on a locked follower and buzzes.
  - **Brass sleeve:** set `WING_FAN_SPREAD_REACH_DEG` to **86**. The comment beside it says so.
  - **A well-greased PETG sleeve** may run further. Trim it up on the bench, as below.

## The assembly pose

The wings README's assembly meshes both pinions **with the servo at its folded end**: step 6 for the 16T ("fan
folded, servo at its folded end"), step 9 for the 24T ("the servo at its folded end ... Mesh the sector with the wing
folded"). So the assembly pose is every servo at its folded end, which is also the rest pose:

| | right | left |
|---|---|---|
| swing | 169 | 11 |
| fan | 47 | 133 |

Rest needs no holding once the wing is built: the turntable's 16 deg lean puts the folded wing near its lowest point.
During assembly, though, the servos are held, so that pushing a horn or gear onto the spline cannot turn the shaft.

## Console commands

| command | what it does |
|---|---|
| `wings assemble` | Fans fold, then the swings go out (left first), the same safe order as boot homing. Then **all four stay powered** at the folded ends. They stay held until `wings release`, any other wing command, `act off`, or a phase change into a reading. |
| `wings release` | Ends the hold. The servos go limp. |
| `wings rest` | The same moves as `wings assemble`, then limp. |
| `wings limits` | Prints each servo's ends, the fan's spread target and the hard limits, as the firmware has them. |
| `wings in` / `spread` / `fold` / `out` | One stage, unchanged. Spread now goes to the printed-sleeve target. |
| `wing <rs> <ls> [<rf> <lf>]` | Raw angles, for trimming. Clamped to the limits. |

While the wings are held:
- **The eye will not move.** An eye move would have to cut the wings' pulses, so it is refused with a message until
  `wings release`.
- **The supply is judged as if the wings were moving.** A held servo that is pushed draws current while nothing has
  been commanded. The idle check would call a 150 mV drop a fault and latch the rail off. So `loop()` passes "moving"
  to `power_tick()` while a hold is on, and the debounced sag guard watches instead.
- **`oe off` still cuts every pulse** (the hard kill). `oe on` brings the held pulses back.
- **If the sag guard cuts the pulses** (the 5 V rail dipped), the servos go limp but the hold stays on, as with
  `oe off`. While the pulses are off, the supply is judged as idle again. `oe on` brings the held pulses back;
  `wings release` ends the hold.

## Bench steps

1. Wire the four servos as in the table above. Leave the horns, the 24T and the 16T **off**.
2. Power the board, open the console (`pio device monitor`), then `act on`.
3. `wings limits`: check that the numbers are the ones in the table above.
4. **Check each servo's direction, gears off.** Push a bare horn onto each spline as a pointer (it comes off again).
   Then creep each servo a few degrees from its folded end with the raw `wing` command and watch which way the horn
   turns, seen from the spline end. `wing` takes the angles in the order right swing, left swing, right fan, left fan,
   and moves only the servos given an angle, so to move a later one, repeat the earlier ones at their folded angles:

   | servo | commands (folded first, then a small step toward in / spread) | should turn, seen from the spline |
   |---|---|---|
   | right swing | `wing 169`, then `wing 160` | clockwise |
   | left swing | `wing 169 11`, then `wing 169 20` | counter-clockwise |
   | right fan | `wing 169 11 47`, then `wing 169 11 56` | counter-clockwise |
   | left fan | `wing 169 11 47 133`, then `wing 169 11 47 124` | clockwise |

   If one turns the wrong way, swap that servo's two numbers in `config.h` (folded with in, or folded with full),
   build, flash (`docs/flashing.md`), and do this step again. Do not go on until all four turn the right way.
   Swapping after a gear is on means taking the gear off and meshing it again. Take the pointer horns off.
5. `wings assemble`. The servos turn to their folded ends and stay stiff. The console prints the pose.
6. With the servos held:
   - **Each fan:** follow the wings README's Assembly step 6. Push the cam stack to the folded ends of its slots.
     Press the 16T onto the fan servo's spline, in mesh with the rack. The spline (18 deg a tooth) and the rack
     (22.5 deg of pinion a tooth) only line up every 4.5 deg, so pick the spline position that leaves the stack
     **just off the slot ends, on the spread side**, never pressed into them. Fit the horn screw. If the held servo
     hums, the stack is pressed on the slot end: pull the gear off and move it one spline tooth toward spread.
   - **Each swing:** follow Assembly step 9. Fit the 24T onto the swing servo's spline, then mesh the turntable's
     sector with the wing folded. **Folded is the 24T in mesh one tooth in from the sector's last tooth at the
     folded end** (the sector keeps 15 deg of teeth past folded, and on a 1:1 24T that is exactly one tooth). Never
     mesh on the last tooth. The spline (18 deg) and the gear teeth (15 deg) give about 3 deg steps; pick the
     position closest to folded on the **in** side, never past folded (toward the 24T).
7. `wings release`. The servos go limp.
8. **Creep through each end with the raw `wing` command first**, 5 to 10 degrees a step, and watch. For example, the
   right swing from folded to in: `wing 160`, `wing 150`, ... `wing 11`. The left swing: `wing 169 20`,
   `wing 169 30`, ... `wing 169 169`. The fans the same way, with the swings repeated at their folded angles. Stop at
   once if anything binds, hums, or heads for the wrong end. The stage commands (`wings in`, `spread`, `fold`,
   `out`) move both wings at full servo speed, so run them only after every servo's direction and ends have been
   seen at creeping speed.

## Trimming an end on the bench

The ends in `config.h` assume a perfect mesh and a servo that turns one degree per command degree. Neither is
certain. Trim **each end on its own, by watching it**, by editing its number. Each limit is worked out from its end,
so the limit moves with it. Do not keep the two ends a fixed distance apart: a servo's real travel per command
degree is not known.

- **Swing, folded end.** Creep toward folded with `wing`. Note the angle at which the wing is exactly folded. Put
  it in `WING_SWING_FOLDED_DEG` for that side. Aim **at folded or short of it**, never past (the 3 deg limit is a
  margin, not a target).
- **Swing, in end.** The same, creeping toward in, into `WING_SWING_IN_DEG`. Stop at nominal in or short of it; the
  limit is the end itself, so to look further, edit the number first.
- **Fan, folded end.** At `wings fold`, the cam stack should reach the folded end of its slots without the servo
  humming. If it hums, move `WING_FAN_FOLDED_DEG` for that side 1 deg toward spread. If you change the folded end,
  look again at full spread with a brass sleeve before trusting `WING_FAN_FULL_DEG`.
- **Fan, spread end.** At `wings spread`, watch the leading blade. If the servo hums, the follower has locked: lower
  `WING_FAN_SPREAD_REACH_DEG` by 2 to 3. If it stops cleanly and the slot still has travel, raise it by 2 at a time,
  until the servo starts to hum, then back off by 2. Never above 86 (the static check refuses past full). One number
  serves both wings, so trim it for the stiffer one. The wing session's table gives 124 to 131 on the right (49 to
  56 on the left) as where a greased printed sleeve should land.
- **A servo turns the wrong way:** swap that servo's two numbers (folded and in, or folded and full), and mesh its
  gear again (bench step 4).

After an edit: build, flash on the bench (`docs/flashing.md`), then `wings limits` to confirm.

## What was checked

- **All three builds compile:** `bc_eye`, `bc_eye_worn` and `bc_eye_servo_sweep`.
- **The build guards.** The build used to stop because `config.yaml` and `deck.json` had changed since
  their headers were generated. Each header was regenerated into a scratch folder and compared with the old one.
  Only the checksum line differed, in each of the three: `dsp_params.h`, `dsp_deck_tables.h` and `deck_map.h`
  (`dsp_params.cpp` came out the same). So the thresholds and the deck the board uses did not change. The three
  headers were refreshed in place. The old copies were in `superseded/` folders, removed on 2026-12-14; git history has them.
- **The directions** were worked out from `pinion24_mat` and `pinion16_mat` in `wings.py`, with each servo's spline
  axis from `swing_servo_mat` and `spread_servo_mat` (both point the spline along the same axis the pinion turns
  about). Read only; `wings.py` was not run.
- **Host check:** `test/host/wings_check.cpp`, run with `make wings_check && ./wings_check` in `test/host`. It builds
  the shipped `src/actuators.cpp` and `src/config.h` with a recorded PCA9685 instead of the real one. It checks:
  - on each wing the swing's and the fan's numbers run opposite ways, and the left mirrors the right about 90;
  - each servo's limits against config.h, whichever way it runs; the fan limits are its ends, and the swing's in
    limit is its in end;
  - the fan targets (R 123, L 57);
  - every stage lands inside the limits and goes limp afterwards;
  - wild raw angles (0, 180, 250, -40) are clamped, through both move calls;
  - `assemble` holds all four at the folded ends through a minute;
  - an eye move is refused while the wings are held;
  - release, a plain stage, a raw wing move, `release_all` and a reinit each end the hold;
  - a measuring phase refuses a move and leaves the hold as it was.
- **Not host-checked:** the change in `main.cpp` that judges the supply as idle while held wings have their pulses
  off. It compiles; it is one condition.
- **Not checked:** anything on real servos. The directions, the mesh offsets, the degrees per command degree and the
  PETG reach are bench work.
- **Review, 2026-12-11.** An independent review found the swing and fan turning the same way, the fan limit sitting
  on the slot stop, and gaps in the bench steps. All fixed as above. The first version of this page is in git
  history (the `docs/superseded/` copy was removed on 2026-12-14).
