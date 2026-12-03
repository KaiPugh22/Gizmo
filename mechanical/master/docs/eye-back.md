# Bringing the eye back

Kai, 2026-11-26: "Is there a way to bring the eye back a little bit? ... that
electrode's probably fixed ... you can probably lower some height and just use
the curvature a little bit more on the head."

**Built 2026-11-29.** The master half is in the model, unsaved, with
`Eye.yf0` 108.0. What the build gave and found is in
[`pass7/BUILT.md`](pass7/BUILT.md). The headband's Fusion document is still
version 8, so its linked `pod_bias` still has the 1.0 mm boss.

Read as an instruction: `pod_bias` (the DRL return on the midline) is never
re-aimed, so the parts that let it pivot and slide can go, and the eye can sit
closer to the forehead.

Sources: `headband.py` (frozen copy of 2026-11-27), `fusion_master.py`, the
eye's `c2/shell/*.stl` (2026-11-24). Scripts in the scratch folder
`w7/eye-back/`: `stack.py` (saddle stack), `gap.py` (eye to head, every case
below), `force.py` (spring numbers).

## What makes pod_bias adjustable today

| part | where | what it does |
|---|---|---|
| one M3 bolt at the pad's centre | `build_arm`: Ø3.2 hole, countersink `CSK_T` 1.8 from the top | the pivot: slack it and the arm turns and slides |
| the boss | `build_arm`: Ø14 (r `PIVOT_R` − 1.5), up to `PIVOT_BOSS_T` 4.0 from the skin face, so 1.0 above the 3.0 pad | gives the countersink 2.2 under the head |
| the rail and nut lane | `build_band_v3`: Ø3.2 rail on the centreline, nut lane 1.8 deep in the skin face, keystone runs 0 to 18.25 mm of arc | the fore-and-aft slide |
| the saddle's notch | `saddle_body`: `WOOD_NOTCH` 20 wide, full height, floor at y 107 | lets the pad (17 wide) slide ±1.5 under the saddle |
| the saddle's centre bolt | `saddle_body`: "pod_bias bolt" and "pod_bias countersink" | clamps saddle, boss, band and nut in one line |

The snap slot at the tip (3.75 mm of travel in the `_petg` geometry) is not
in the stack and does not cost depth. It stays: it sets where the contact
lands above the brow.

## The fixed mount

Keep the arm exactly as it is and take off only the boss and the countersink.
The skin face of the pad stays on the band's face (y 103.0), `pts`, `halfw`
and `sched` do not change, so the electrode lands where it does now
(`head_position`: 0, 103.0, 8.0) and the spring is the same. `spring_force`
reads only the spring length, `halfw[-1]` and `PLATE_T`: 1.25 N at 3 mm in
the `_petg` and `_pla` sets, and 2.19 N for the `_petg` geometry printed in
PLA, the same as today.

The saddle holds the pad instead of a bolt:

- **Notch 17.4 wide** (the 17.0 pad plus 0.2 a side). The pad is a disc on
  top of a 17-wide strip, so it cannot turn or slide in that.
- **Top closed** at z = +8.7, the band channel's own edge. The top flange
  now runs straight across the midline and the pad cannot ride up.
- **Floor on the pad**, at y 106.0 (band face 103.0 + pad 3.0), flat. The
  pad's edges stand 0.55 off the band at x = ±8.5, as they do now.
- **No centre bolt.** The two band bolts pull the saddle down onto the pad.
  The seat in the channel is 0.1 off the band, so the pad takes the clamp, as
  the boss does now.
- **A lead groove** 3.0 wide and 1.0 deep in the floor, below the band only
  (z under −8.7). The pad's lead-through hole sits at u = 10.8, under the
  roof. Today it has 1.0 of air over it because the floor is 1.0 above the
  pad.
- **The pad keeps a plain Ø3.2 hole.** It costs nothing, and the headband can
  still be dressed on its own with the wooden keystone.

An arm already printed can have its 1.0 mm boss filed off. That makes it the
same part, plus a harmless countersink.

## How far back the eye comes

The stack at the midline, y in the band frame:

| | today | fixed, cap-head bolts | **fixed, countersunk bolts** |
|---|---|---|---|
| band face | 103.0 | 103.0 | 103.0 |
| pod_bias | pad + boss, 107.0 | pad, 106.0 | pad, 106.0 |
| saddle roof | 4.3, 111.3 | 3.0, 109.0 | **2.0, 108.0** |
| back plate 3.0, eye cover crest | 114.3 | 112.0 | 111.0 |
| eye centre | 127.19 | 124.89 | **123.89** |
| eyeball apex (`eyeball.stl`) | 147.16 | 144.86 | **143.86** |

The roof is no longer set by the centre bolt. It is set by the two band bolts
16 mm either side. Their axes lean 14.0° and their heads reach toward the
mount plane (`stack.py`):

- An M3 cap head with 4.0 under it reaches y 108.51. A roof of 3.0 clears it
  by 0.49, so 109.0 is as far as cap heads allow.
- An M3 × 8 countersunk, with its top face 4.0 off the band, reaches y
  105.66. The pad top at 106.0 is then the limit. A 2.0 roof gives 108.0 and
  2.34 over the head. That is the arms' own joint, 2.2 of plastic under a
  countersink.

The back plate stays at 3.0. Behind the window it is already only 1.5 thick,
because it is relieved 1.5 for the yaw link, and its M2.5 countersinks are
1.35 deep. It has nothing to give.

**Before the seventh pass, the bolts were 1.8 mm too long. This paragraph is kept as history; the master README and `headband/docs/next-pass.md` are now corrected, and the build removed the centre bolt.** The nut lane is cut into the band's
skin face (`ring_face(..., dout=-(BAND_T - NUT_T))`), so the nut sits inside
the band's 4.0. The headband's own stack (boss 4 + band 4 = 8, M3 × 8) counts
it that way. The master README adds the nut on top:

- "4 + 4 + 1.8 = 9.8 → M3 × 10" puts the M3 × 10 band bolts 2.0 proud of the
  skin face.
- "4.3 + 4 + 4 + 1.8 = 14.1 → M3 × 14" puts the M3 × 14 centre bolt 1.7 proud.

In the new stack both band bolts are **M3 × 8**, flush with the skin face, and
the centre bolt is gone. `headband/docs/next-pass.md` §3a made the same slip
for the wood covers. At `WOOD_T` 8.3 the stack is 4.3 + 4 + 4 = 12.3, so an
M3 × 12 stops 0.3 short and an M3 × 14 stands 1.7 proud.

The saddle's other walls at 108.0 (`stack.py`, worst case, ahead of the lobe
relief):

| | 111.3 | 108.0 |
|---|---|---|
| upper facet | 16.1 | 12.8 |
| tab-recess floor | 11.4 | 8.1 |
| bottom of the ear pilot at x 36.5 / 43.5 | 7.5 / 12.3 | 4.2 / 9.0 |

The eye cover below the saddle stands 4.9 off the bias arm's 3.0 pad, and 7.1
off its 0.8 spring, with the arm as printed. Today those are 8.2 and 10.4.

## Using the curvature: EYE_Z0 and EYE_TILT

The head model has the forehead at y (band frame, x = 0) as
HEAD_B · s(z + 48) / s(48), where s(z) = (1 − (z/HEAD_C)^HEAD_N)^(1/HEAD_N):

| z, band frame | −26 | −16 | −8 | 0 | 8 | 16 | 24 | 40 | 60 |
|---|---|---|---|---|---|---|---|---|---|
| forehead y | 100.6 | 100.2 | 99.7 | 99.0 | 98.0 | 96.5 | 94.7 | 89.0 | 75.8 |

Below the band the forehead comes forward less than 2 mm. Above it, it falls
away fast. The module's back is a wedge that deepens toward the hatch, so the
tight spot is the back cover near the foot of the hatch.

`gap.py` measures the smallest 3D distance from any vertex of the back cover,
hatch or front frame above the band's top edge to the head surface, and finds
the apex from `eyeball.stl`. It reads 11.04 where the README says 11.4, and it
disagrees with the README's tilt figures too (6.7 at 6°, 0.8 at 10°). The
README's numbers probably include the strap loop, which the 2026-11-24 meshes
may not have. So read the *changes* below; they hold either way.

| y at the mount (yf0) | EYE_Z0 | tilt | eye to head above the band | rim above the canthus line | apex y | apex proud of the forehead at its height |
|---|---|---|---|---|---|---|
| 111.3 (today) | 8 | 0 | 11.04 | 22.3 | 147.16 | 49.06 |
| 108.0 | 0 | 0 | 5.59 | 14.3 | 143.86 | 44.76 |
| 108.0 | 4 | 0 | 6.70 | 18.3 | 143.86 | 45.22 |
| **108.0** | **8** | **0** | **7.94** | **22.3** | **143.86** | **45.76** |
| 108.0 | 12 | 0 | 9.30 | 26.3 | 143.86 | 46.39 |
| 108.0 | 8 | 3 | 5.89 | 21.7 | 143.49 | 45.54 |
| 108.0 | 8 | 6 | 3.94 | 21.1 | 143.14 | 45.20 |
| 109.0 | 8 | 0 | 8.88 | 22.3 | 144.86 | 46.76 |

- **Lowering does not bring the eye back.** The mount plane is vertical at
  y = yf0, so EYE_Z0 moves the eye straight down. The apex stays at 143.86.
  Lowering 8 mm makes the eye stand 1.0 mm less proud of the forehead behind
  it, puts the rim over the brows (14.3 above the canthus line), and costs
  2.35 of gap at the hatch.
- **Leaning back buys little and costs the gap.** At 3° the apex comes back
  0.37 and the hatch gap loses 2.05. At 6°: 0.72 back, 4.0 lost. The saddle's
  roof also thins at its top edge by 11.7 · tan(tilt), 0.6 at 3°. Only 0° is
  built: the facets, tab recesses and hub covers assume it.
- **The depth is in the stack.** Every millimetre the mount comes back takes
  about 0.94 from the hatch gap (3.10 for 3.3).

## In the master, parameter by parameter

- `Eye.yf0` becomes HEAD_B + BAND_T + `CENTRE_PAD_T` + `SADDLE_ROOF`, which
  is 99 + 4 + 3 + 2 = 108.0. Everything built in the eye's frame moves with it
  through `Eye()`: place, saddle front and ramp relief, facets, tab recesses,
  pilots, back plate, arms, stones, hub covers, front plate, crest, eyeshown.
- `SADDLE_ROOF` goes from 4.3 to 2.0. It is now the saddle over the pad, with
  no hole through it.
- `PIVOT_BOSS_T` is still read and still 4.0. It is the boss on the other
  stations. The saddle stops using it.
- The `BOLT_` constants. `BOLT_S` stays at 16.0, the rail's end. `BOLT_UNDER`
  stays at 4.0, but it now means the countersunk head's top face above the
  band: M3 × 8 countersunk, flush with the skin. An earlier draft added a
  `BOLT_CSK` constant for the head's size. It was not needed and is not in the
  code.
- **The band bolts' countersink (edit B7, corrected).** It is a cone from
  radius 1.7 at 1.56 below the head's top to radius 3.0 at the top, which is
  4.0 off the band, with a cylinder above it for head room (the code's `3.2`
  argument). The cone has the head's own slope, 1.5 over 1.8. A nominal 6.0
  head therefore lands with its top at 4.0 off the band, and an M3 × 8 ends
  flush with the skin.
  - **The first version was wrong.** It cut the cone 3.41 wide at 4.01 off the
    band. That sank the head 0.40 too deep, and the bolt would have stood
    0.40 proud on the forehead. The agent that built the centre mount
    found this and corrected it. The corrected text is in
    [`pass7/dictated-list--build-centre-mount.md`](pass7/dictated-list--build-centre-mount.md),
    "For the main session". The design report still carries the first version,
    as it was returned.
  - **Where it is in the code:** `saddle_body` in `fusion_master.py`, in the
    band-bolt loop, as "band bolt countersink" and "band bolt head room".
  - This file never had an item labelled B7. The numbered edits B1 to B8 are
    in [`pass7/dictated-list--design-eye-back.md`](pass7/dictated-list--design-eye-back.md).
    This bullet is where the corrected B7 is written down here.
- The notch is `CENTRE_NOTCH_W` 17.4, closed at z = +8.7, floor at 106.0,
  with the lead groove. `WOOD_NOTCH` is no longer used by the saddle, so the
  covers' notch can go to 26 (next-pass §3b) without touching it.
- The back plate does not change (`PLATE_T` 3.0).
- `HUB_T` does not change for this. It is the wood on the eye's own arc, so
  the hub covers move back with the eye. Going from 7.0 to 8.3 is
  independent: the outer bolt's stack becomes 5.1 + 3 + 4 = 12.1, and an
  M3 × 16 still has 3.9 in the saddle. The covers' back reaches yf0 − 4.75,
  which is 103.25. Only `check` and `meshcheck` have looked at what is behind
  it.
- The gap behind the hatch, where the electrode loom and the crown strap pass,
  goes from 11.04 to 7.94 by `gap.py`. On the README's scale that is 11.4 to
  about 8.3. The crown strap is parked (`CROWN_LUG` False).

**Rebuild order.** The headband goes first: the old `pod_bias` mesh's boss
reaches 107.0, and `meshcheck` would flag it against a floor at 106.0.

*As it happened on 2026-11-29:* the master was rebuilt without the headband
step, because saving the headband's document needs Kai's word. `meshcheck`
then reported 4032 vertices of the linked `pod_bias` inside the new saddle,
as predicted. It clears once the headband's document carries the new pod and
is saved.

1. Run `headband.py`, which rewrites the `pod_bias_*` STLs and `v4_params.json`.
2. Re-import the `pod_bias` mesh in "EEG Headband v1".
3. Rebuild the master, one stage per call: `place`, `saddle`, `backplate`,
   `arms`, `stones`, `hubcovers`, `frontplate` (copy, pads, crest, pockets,
   screws), `crest`, `eyeshown`, `looks`, `check`, `meshcheck`, `views`,
   `finish`.

## Recommendation

Build:

| | |
|---|---|
| `pod_bias` | fixed, pad 3.0, no boss, no countersink |
| saddle | notch 17.4, roof 2.0 |
| band bolts | two M3 × 8 countersunk |
| back plate | 3.0 |
| `EYE_Z0` | 8 |
| `EYE_TILT` | 0 |

What it brings:

- The eye comes back **3.3 mm**: centre y 127.19 to 123.89, apex 147.16 to
  143.86.
- The apex stands 45.8 mm proud of the forehead behind it, down from 49.1.
- The electrode, its spring and its force do not change.
- The gap behind the hatch drops to about **7.9 mm**, 8.3 on the README's
  scale.

If countersinks in the saddle are not wanted, keep M3 × 8 cap heads with a
3.0 roof. That gives yf0 109.0, 2.3 mm back, and an 8.9 mm gap.

Not checked:

- Whether about 8 mm behind the hatch takes the whole loom, and the strap if
  it comes back. **Kai's call.**
- The strap loop on the reworked hatch.
- The roof's strength at 2.0. This is a hand estimate only: a 23.4 × 2.0 PLA
  beam over the 17.4 notch flexes 0.1 at about 50 N, at about 14 MPa.
- Print tolerance of the 0.2 key, and the pad's grip under the clamp.
- The countersinks in the saddle print front face down without support.
- **Real head sizes.** Real M3 countersunk heads run 5.54 to 6.0 across. The
  cone is drawn for 6.0. A 5.54 head would sit about 0.28 deeper and stand
  about 0.28 proud of the skin. If that matters, `BOLT_UNDER` 4.3 would move
  the head top to about y 105.95, still behind the 108 face. That is an
  estimate. It was not built.
- Where the `pod_bias` lead goes after the groove.
- **Done in Fusion, 2026-11-29:** `check` on every part this pass rebuilt, no
  interference; `meshcheck`, as above. The saddle came out as one lump,
  19.948 cm³.
- **Still not looked at:** how the saddle grips the pad, and the twist the
  17.4 notch allows (about 1 degree, a hand estimate); the strap lug if
  `CROWN_LUG` comes back, which would rise through a notch that is now closed
  at the top.
