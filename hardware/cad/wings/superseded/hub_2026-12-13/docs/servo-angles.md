# Wing servo angles and limits, from the model (2026-12-11, updated for the out pose)

For the firmware: `software/firmware/bc_eye/src/config.h`, which the planning session edits. This page only states what the model says.

Kai, 2026-12-11: "Based on the Fusion model now, can you program the wing servos in for what they should be and like what their limits should be, or wire them up so they return to their rest position before doing assembling the wing part."

Angles are in servo degrees, 0 to 180, written {right, left}. The left wing is the mirror image of the right, so each of its angles is the right's mirrored about 90.

## Since 2026-12-11 evening: the wing also turns out (Kai: "parallel to eye", "Redesign for parallel")

The swing now has three named positions, and the swing gears are 25T on 23T, so **every swing number changed**. The
fan's did not. README "Spinning the other way" says why.

## The four servos

| servo | drives | ratio | out (parallel to the eye) | folded (rest) | in (across the eye) |
|---|---|---|---|---|---|
| right swing | the 25T pinion on the 23T half gear (the turntable) | turntable = 25/23 of servo | **7** (turntable −7.5°) | **28** (turntable 15°) | **173** (turntable 172.5°) |
| left swing | the same, mirrored | | **173** | **152** | **7** |

| servo | drives | ratio | folded end | other end | nominal span |
|---|---|---|---|---|---|
| right fan | her 16T m1 on the rack in the cam stack | 85.94° = 12 mm of rack | **47**, fan folded (travel 12) | **133**, spread (travel 0) | 85.94° |
| left fan | the same, mirrored | | **133** | **47** | 85.94° |

To one decimal: right swing 7.2 / 27.9 / 172.8, left 172.8 / 152.1 / 7.2. Out to in is 165.6° of servo, with 7.2°
spare at each end. The right swing servo is 7.2 + (turntable + 7.5) × 23/25 (`swing_servo_deg` in `wings.py`; also
`wings.json` → `placement.swing_servo_deg`). The fan figures are unchanged (`TRAVEL`, `RACK_DEG`).

**For config.h:** `WING_SWING_*` was {11, 169} for folded and in. Folded becomes {28, 152}, in {173, 7}, and a new out
position is {7, 173}. The fan's `WING_FAN_*` stay {47, 133}.

## Assembly pose (the "return to rest before assembling")

- **Swing pinion (25T):** press it onto the swing servo's spline with **the servo at folded** (right 28, left 152) and
  the wing folded at the side. Mesh it with the half gear there (README "Assembly", step "Mesh the sector with the wing
  folded").
- **16T:** press it on with **the fan servo at its folded end** (right 47, left 133) and the fan folded, so the cassette
  sits at travel 12 (README step 6).

So the assembly pose is **swing at folded {28, 152}, fan folded {47, 133}.** That is also the rest pose. Folded needs no
holding: the turntable's 16° lean puts the folded wing near its lowest point.

The firmware command drives all four there and holds them: fan first, then swing.

## Moves

- **In:** fan folded, swing folded → in, then spread (the order rule below applies over the eye).
- **Out:** fan folded, swing folded → out, then spread. The wings are at their own sides, so they can move together in
  any order. Never spread while swinging, and fold the fan before swinging back.
- From in to out, or back, go through folded with the fan folded.

## Hard limits: never pass these

### Swing, past the out end: keep to out; the servo's own end is 7.8° past it
`check.json` → `overshoot`, per degree past out (fan folded and spread):

| past out | swinging parts to the crown | to the base (the oak block to the pinion) |
|---|---|---|
| 0° | 3.20 (the green cradle) | 3.29 |
| 3° | 3.21 | 2.32 |
| 6° | 2.46 (the green LED cover) | 1.30 |
| 8° | 1.71 | 0.57 |
| 10° | 1.13 | touching |

At servo 0 (right) or 180 (left) the turntable is 7.8° past out, with 0.6 left at the pinion. Trim the out end on the
bench short of nominal, never past.

### Swing, past the in end: at most the servo's 7.8°; the teeth run 12° past
The half gear's teeth now run 12° past in, more than the servo can drive (7.8°). Nothing on the base comes nearer than
2.43 out to 27.5° past in, and the right wing moves away from the left as it goes past in (`whatif/past_in.json`, from
before the redesign; the swinging parts across the eye did not move). Treat in as a stop at nominal all the same.

### The order rule (two wings over the eye)
- **The right (back) wing leads in, or moves with the left. The left never arrives ahead of it.** Folding is the reverse.
- Together the pair keeps 5.02, and right-first 7.16. If the left is 0.1 ahead of the right, the gap drops to 0.03; left first, it is 0.2 (`check.json` → `left.orders_point_cloud`).

### Fan: within 1° past each end
The cam slot ends stop each follower 0.14–0.30 mm past each end of the travel, which is 1.0–2.1° of servo. Each slot end is a hard stop, so a command past an end only stalls the servo against it. Keep the fan's ends at nominal or short of it.

### Fan, spread end with the printed PETG sleeve (Kai's follower, line 4)
The leading blade is the one that can stall short of full spread, because a sliding contact locks near spread above slot μ 0.119. The middle and lower blades reach full spread.

| slot μ (greased PETG; README "Drive") | the fan stops at travel | leading blade | right fan servo | left fan servo |
|---|---|---|---|---|
| ≤ 0.119 (brass; or PETG on a polished screw with PTFE grease, estimated) | 0 | 33.6°, full | 133 | 47 |
| 0.13 | 0.28 mm short | 32.5° | 131.0 | 49.0 |
| 0.15 | 0.80 mm short | 30.4° | 127.3 | 52.7 |
| 0.17 | 1.30 mm short | 28.4° | 123.7 | 56.3 |
| 0.23 (dry) | 2.80 mm short | 22.5° | 112.9 | 67.1 |

**For the firmware:** drive the fan slowly over its last 10°. On the bench, set the spread end to where the fan actually stops (listen for buzzing), so the servo never sits stalled against a locked blade. A greased printed sleeve should land between 124 and 131 on the right, and between 49 and 56 on the left.

## How sure these are
- The angles are geometry and gear ratios from the model.
- The servo degrees assume an MG90S that turns 1° per degree commanded and was meshed at the folded end. Real servos are off by a few degrees, which is why both swing ends get trimmed on the bench (config.h, `BENCH`).
- The μ values in the stall table are estimates, from the 2026-12-09 cam-plate check.
