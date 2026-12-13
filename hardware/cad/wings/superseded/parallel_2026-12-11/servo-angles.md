# Wing servo angles and limits, from the model (2026-12-11)

For the firmware: `software/firmware/bc_eye/src/config.h`, which the planning session edits. This page only states what the model says.

Kai, 2026-12-11: "Based on the Fusion model now, can you program the wing servos in for what they should be and like what their limits should be, or wire them up so they return to their rest position before doing assembling the wing part."

Angles are in servo degrees, 0 to 180, written {right, left}. The left wing is the mirror image of the right, so each of its angles is the right's mirrored about 90.

## The four servos

| servo | drives | ratio | folded end | other end | nominal span |
|---|---|---|---|---|---|
| right swing | her 24T on her half gear (the turntable) | 1:1 | **11** (turntable 15.0°) | **169**, in across the eye (turntable 172.5°) | 157.5° (158 in whole degrees) |
| left swing | the same, mirrored | 1:1 | **169** | **11** | 157.5° |
| right fan | her 16T m1 on the rack in the cam stack | 85.94° = 12 mm of rack | **47**, fan folded (travel 12) | **133**, spread (travel 0) | 85.94° |
| left fan | the same, mirrored | | **133** | **47** | 85.94° |

These match `WING_SWING_*` and `WING_FAN_*` in config.h as they stand, so no numbers change for the geometry built tonight. The swing figures come from `BETA_IN`, `SWING` and `beta_of` in `wings.py`; the fan figures from `TRAVEL` and `RACK_DEG`.

## Assembly pose (the "return to rest before assembling")

- **24T:** press it onto the swing servo's spline with **the servo at its folded end** (right 11, left 169) and the wing folded at the side. Mesh it with the sector there (README "Assembly", step "Mesh the sector with the wing folded").
- **16T:** press it on with **the fan servo at its folded end** (right 47, left 133) and the fan folded, so the cassette sits at travel 12 (README step 6).

So the assembly pose is **all four at their folded ends: {11, 169} swing, {47, 133} fan.** That is also the rest pose. Folded needs no holding: the turntable's 16° lean puts the folded wing near its lowest point.

The firmware command drives all four there and holds them: fan first, then swing. Folding is the reverse of opening: the fan folds before the wing swings out.

## Hard limits: never pass these

### Swing, past the folded end: at most 3°
`check.json` → `overshoot` gives each swinging part's least distance to the crown, and the block's to the 24T, per degree past folded:

| past folded | swinging parts to the crown | oak block to the 24T |
|---|---|---|
| 0° | 4.22 (the green stone) | 3.66 |
| 3° | 4.63 | 2.79 |
| 6° | 5.05 | 1.76 |
| 10° | 4.87 (the headband) | 0.67 |

The sector keeps 15° of teeth beyond the folded end, so the gear doesn't leave mesh before the block reaches the 24T.

### Swing, past the in end: never past it; the teeth run out at 7.5°
The half gear keeps only 7.5° of teeth beyond the in end. Past that the 24T runs off the teeth and the wing is free. Nothing is hit before that (`whatif/past_in.json`):
- the right wing moves away from the left as it goes past in: 5.02 → 11.7 at 7.5° with the fan folded;
- with the fan spread, the first contact with the crown would be 13.8 from the eye's front, at 7.5°.

Treat the in end as a stop at nominal. If a wing is trimmed on the bench, trim it short of nominal, never past.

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
