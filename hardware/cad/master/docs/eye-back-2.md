# Bringing the eye back, a second look

Kai, 2026-11-29: "is there also no way for the eye assembly to be pushed a bit
further back".

**Yes.** The master alone can bring the eye **2.4 mm** further back, or 2.9 mm
if the gimbal never leaves its servo-safe range. Nothing on the band, the
electrodes or the eye changes for that. With the master alone it can go to
about **4.5 mm**, if `pod_bias`'s pad is held on its lower half only. Every
millimetre back costs **0.94 mm of the gap behind the board hatch**. That gap is
7.5 mm now. It would be 5.2 mm at 2.4 back and 3.3 mm at 4.5. Past about 4.5,
three things meet at once: the cover's rim meets `pod_bias`'s arm, the yaw link
meets the pad and the gimbal meets the band bolts. Past 5.0, only moving
`pod_bias` off the midline helps, and Kai has said that electrode is probably
fixed.

Nothing here is built. This is a study. The picture is
[`../eye-back-2.png`](../eye-back-2.png). The earlier study is
[`eye-back.md`](eye-back.md), and the seventh pass's build is
[`pass7/BUILT.md`](pass7/BUILT.md).

## The stack now

At the midline, in the band frame (x across, y forward, z up, z = 0 on the
band's centreline):

| | y, mm |
|---|---|
| forehead at band height | 99.0 |
| band, 4.0 | 103.0 |
| `pod_bias`'s pad, 3.0 (fixed, no boss) | 106.0 |
| saddle roof, 2.0: the mount plane, `Eye.yf0` | 108.0 |
| back plate, 3.0: the cover's crest | 111.0 |
| eye centre | 123.89 |
| eyeball apex (v63 mesh) | 143.89 |

That table hides two things this study found.

**The roof does not face the cover. It faces the gimbal.** The cover is open
behind the eye inside a radius of 26.5 mm (`EYE_WINDOW_R`). At the midline,
that window runs from band z −18.5 to +34.5, so the whole saddle sits behind
it. What is between the roof and the eye there is the plate's 1.5 mm membrane
and a 1.5 mm relief. The cover's solid ring (radius 26.5 to 33.7) meets the
plate only below band z −18.5 at the midline and out in the saddle's lobes.

**The 1.5 mm relief is for the yaw member, not only the yaw link.** At rest,
the yaw link is 0.39 mm in front of the crest. That is the README's "0.4 mm
inside". At a gaze diagonal, the gimbal ring turns about native x and the yaw
member turns inside it, about native y. Its ring then swings behind the crest
at about x ±12, band z 0:

- 0.59 mm behind the crest at the servo-safe range, ±22° and ±28° (eye
  handoff §8);
- 1.45 mm behind at the range the eye project checked, ±25° and ±30°.

So the membrane clears the gimbal by 0.91 mm at the servo-safe range and by
0.05 mm at the checked range.

**Below the saddle, `pod_bias`'s arm is behind the plate.** The pla geometry is
the one on the dry-spring plate. Flat as printed, it has:

- the pad, 3.0 thick, down to z −13.0;
- the bend zone, 1.6 thick, to z −18.9;
- the rib, 3.0 thick, to z −21.9, with its outer face at y 106.0;
- the 0.8 spring below that.

The plate's rear face is at 108.0, which is 2.0 off the rib. That is the same
2.0 as the roof, so today the roof over the pad and the plate over the rib run
out together.

## How it was measured

- **The eye's rear.** Every body in `ref/eye_v63_bodies.mesh.json` was
  rasterised at 0.25 mm, which gives the rearmost surface over every (x, z).
  The moving parts were swept over 9 × 9 poses: the gimbal ring about native x,
  the yaw member and eyeball about native y inside it, and the lids about
  native x over their crank ranges. The axes and ranges come from the eye's
  `HANDOFF.md`, §4 and §8.
- **What is fixed to the band.**
  - The band's face.
  - `pod_bias`'s pad (top at 106.0) and its arm, flat as printed.
  - The band bolts' countersunk heads. The top face is 4.0 off the band on the
    bolt's axis. Its highest point is y 105.66, at x ±13.9.
- **What the saddle must keep.**
  - The roof over the 17.4 notch.
  - The key's walls, 1.5 wide beside the notch, at roof height.
  - 2.0 of saddle over the band everywhere else.
  - The countersink round each bolt, up to the head's top.
- **Clearances.** 0.4 to moving parts, the same as the front asks of its lids.
  0.5 to fixed ones. The plate bears on the saddle with no gap, as it does now.
- **The gap to the head.** The cover, hatch, board, yaw crank and yaw link were
  sampled at 0.5 mm on every triangle. The distance was taken to the master's
  head model.
  - This gives **7.49 mm** now, at the hatch's foot on the midline (band z
    34.3).
  - `eye-back.md` read 7.94, from the vertices of the older `c2/shell` STLs.
    The two meshes differ by about 0.45 there.
  - The change per millimetre back is the same in both: 0.94.
  - Below the band no eye part comes nearer than that. In every case the
    nearest point is the hatch.

The scripts are listed at the foot.

## Every lever

The gain is how far the eye's centre comes back, in mm. With no tilt, the apex
comes back the same distance. The gap is to the nearest eye part, always the
hatch's foot. "≈" marks a gap read off the 0.94 slope rather than computed.

"Changes" says where each lever would have to be made:

- **master**: `fusion_master.py` and the master's docs.
- **headband**: `headband.py`, its STLs and its Fusion document.
- **eye**: the eye project's own files. The master does not edit these.

Bracketed gains are for the eye's full checked range, ±25° and ±30°.

| # | lever | gain, mm | nearest eye part to the head, mm | what binds then | changes |
|---|---|---|---|---|---|
| 0 | today | 0 | 7.49 | the roof over the pad and the plate over `pod_bias`'s rib, both 2.0 | |
| 1 | thinner roof, 2.0 → 1.2, nothing else | 0.8 | 6.74 | the roof itself. 1.2 of PLA over the 17.4 notch bends about 4.6 times as much as 2.0 (a hand estimate) | master |
| 2 | thinner back plate, 3.0 → 2.0 (membrane 1.0, relief 1.0) | 1.0 (0.15) | ≈6.55 | the swept yaw member, 0.4 off the membrane. The M2.5 countersinks, 1.35 deep, leave 0.65 under the head | master |
| 1+2 | both | 1.8 | ≈5.80 | as 1 and 2 | master |
| 3 | merge the roof and the back plate into one part | 2.9 (2.4), the same as 4 | 4.76 (5.23) | the same parts as 4. Merging moves none of them. It does make assembly worse (below) | master, plus the plate's cover pilots moved below the band (already an open eye request) |
| 4a | **pocket**: the saddle's centre stands into the eye's window, and the plate's membrane is opened there and over `pod_bias`'s arm | 1.5 | 6.08 | the plate's ring meets `pod_bias`'s rib | master |
| 4 | **pocket**, as 4a, and the ring's rear face relieved 1.5 deep where the rib passes behind it | **2.9 (2.4)** | 4.76 (5.23) | the yaw link, 0.5 off the roof at x −3.2, z 8. At the checked range: the swept yaw member, 0.4 off the key's wall at x 10, z 1 | master |
| 5 | 4 and the roof at 1.2 | 3.7 (3.2) | 4.01 | the yaw link, against the thinner roof. The inner ear pilot is 0.45 off the band relief and has to be shortened | master |
| 6 | **`pod_bias` through the saddle**: 4, with the roof kept only over the pad's lower half (below z 0) and the closed top kept as a 0.5 lip over the pad's edge | 4.47 (4.02) | 3.28 | three at once: the cover's ring 0.5 off the rib, the yaw link 0.5 off the lip, the swept yaw member 0.4 off a bolt head. The ear pilots must be shortened | master |
| 7 | the band 1.0 thinner under the pad only (the pad let 1.0 into the band) | alone 1.0; with 4, 3.9; with 6, 4.54 | ≈6.55 / ≈3.82 / ≈3.22 | with 6: the bolt heads | headband and master |
| 8 | band bolts with button heads (top about 105.2, from 105.66) | 0 while the pad is there; with 9, +0.46 | | | master (the bolt), headband if the bolts move |
| 9 | `pod_bias` off the midline | with 4, 4.54; with button heads, 5.0 | ≈3.22 / 2.79 | the swept yaw member over a bolt head | headband. It moves the bias electrode |
| 10 | `EYE_Z0` | 0 at the stack. 4 gives 2.90 to 2.93 at every height from 4 to 12 | see "Using the curvature" | | master |
| 11 | `EYE_TILT` | see "Using the curvature" | | | master; the saddle is not tilt-aware |
| 12 | the cover's wedge | 0 at the stack. It is what wins the gap back (below) | | | eye |

### The levers one by one

1. **A thinner roof** is the plain way, and it buys little. The roof clamps the
   pad. The band bolts at ±16 pull the saddle down, and the pad takes the load.
   At 2.0 the earlier hand estimate was 0.1 mm of flex at 50 N. At 1.2 that is
   about 0.46 mm, so the bolts would only be snugged.
   - The plate's lower part is then 1.2 off the rib (0.5 asked). A roof under
     0.5 would put the plate on the rib.
   - The ramp relief already thins the roof over the top of the pad, to 1.47
     today. With a 1.2 roof it would leave 0.67. It should stop short of the
     notch, because the cover is not there.

2. **A thinner plate** only works if the gimbal is never driven past its
   servo-safe range. At the checked range it buys 0.15. The plate's ears are
   only spacers in the ear bolts' stack, so 2.0 is enough there. The four M2.5
   countersinks are the thin place.

3. **Merging the roof and the plate** gives exactly what lever 4 gives,
   because what binds in 4 is the eye's own parts against the roof, and merging
   moves neither. It also costs the assembly.
   - Today the saddle bolts to the band from the front, the plate screws to the
     eye off the head, and the two meet at the ears (README, "Why two parts and
     ears").
   - Merged, the band bolts are under the eye.
   - The plate's upper two M2.5 at (−12.81, ±27.46) would be behind the band.
     All four would have to move below the band and be driven from behind
     before the band goes on.

   Not recommended over 4.

4. **The pocket** is the main finding.
   - The saddle's centre, over the notch, stays where it is. That is x ±10.2,
     the saddle's full height, with its front at 108.0 and the 2.0 roof
     unchanged.
   - Everything else in the eye's frame comes back. The eye then sits round
     that block.
   - The block fits inside the window. Its corner is 22.2 mm from the eye's
     axis, and the window's radius is 26.5.
   - The plate's membrane is opened over the block and over `pod_bias`'s arm,
     down to the ring. The ring stays whole.
   - Without a relief in the ring, the ring's rear face meets the rib at 1.5
     back (4a).
   - With a relief 1.5 deep and 19 wide (x ±9.5) at the bottom of the ring,
     what binds is the yaw link over the top of the pad at 2.9. This leaves
     1.5 of plate there, which is what the membrane is today.
   - At the checked range, the yaw member's swept ring binds first, over the
     key's right-hand wall at 2.4.
   - `EYE_Z0` does not change this: the pocket gives 2.90 at 4, 6, 8 and 10,
     and 2.93 at 12.

5. **The pocket and a 1.2 roof** add the 0.8 of lever 1, for the same reason
   and at the same cost.

6. **`pod_bias` through the saddle.** When the electrode presses the skin, the
   arm tries to lift the pad's lower edge off the band and pushes its top edge
   into it. So the roof over the pad's lower half does the clamping. The roof
   over the upper half can be opened, keeping the closed top as a lip over the
   pad's edge so the pad cannot ride up. Then the yaw link faces the pad's own
   face. This is master-only and gains 1.6 over lever 4.
   - It meets three limits within 0.1 of each other: the cover's ring and the
     rib, the yaw link and the lip, and the gimbal and a bolt head.
   - The inner ear pilot, 11 deep, would break into the lobe's band relief at
     about 4.2 back. The M3 × 12 hidden bolt needs only about 6 of it, so the
     pilot can be shortened.
   - How the saddle grips the pad is not modelled now, and would be less so
     with half a roof. This is a judgement.

7. **A thinner band under the eye.** Letting the pad 1.0 into the band, or
   thinning the keystone plate to 3.0, gives 1.0 wherever the pad is the limit.
   The bolt heads stay where they are, so after lever 6 they bind at 4.54.
   - The nut lane is 1.8 deep in the skin face, which leaves 1.2 of band over
     the nut.
   - The keystone plate would be about 0.4 times as stiff at 3.0.
   - The arm's skin face moves 1.0 closer to the forehead. Its bend zone is
     formed to the wearer by hand, so the electrode's force is set there, not
     by the band.
   - This is a headband change.

8. **The bolts.** The bolts sit at the rail's end (16 of 18.25), so they cannot
   go further out along it. Getting them out of the window would take a longer
   keystone plate, which is a headband change. Button heads (ISO 7380, 1.65
   tall) lower the top by about 0.46, which only counts once the pad is out of
   the way.

9. **`pod_bias` off the midline** gives 4.54, or 5.0 with button heads, and
   then the gimbal meets the bolt heads. It moves the bias electrode, which
   Kai said is probably fixed, so it is listed and not proposed.

10. **`EYE_Z0`** moves the eye straight down or up (`eye-back.md`). At the stack
    it changes nothing. It is the master-side way to buy back gap, at 0.36 mm
    of gap for every millimetre up (v63 meshes).

11. **`EYE_TILT`**: see the next section. Only 0° is built. The saddle's
    facets, tab recesses and now the pocket all assume it.

12. **The wedge.** The hatch's foot on the midline is the nearest thing to the
    head in every case. If the eye project took material off there, the gap
    would come back without touching the stack. "What becomes the limit" says
    how much.

## Recommended

**Lever 4, the pocket, at 2.4 mm.**

| | |
|---|---|
| `Eye.yf0` | 105.6, a new setting. It no longer equals band + pad + roof: the eye sinks 2.4 round the saddle's centre |
| saddle | front face at 105.6, except a block over the notch, x ±10.2 and z ±11.7, whose front stays at 108.0 (the 2.0 roof over the pad, unchanged). The ramp relief must not cut that block; the cover is not there. The band bolts' heads end 0.06 proud of the new front, inside the window, more than 2.5 from any eye part |
| back plate | the membrane opened over the block and the two bolt heads, and over `pod_bias`'s arm down to the ring. The ring stays whole. Its rear face is relieved 1.5 deep and 19 wide (x ±9.5) at the bottom, where the rib passes behind it |
| everything else | follows `Eye()` as it does now: hub covers, arms, stones, front, crest |

What it gives:

- **The eye 2.4 mm further back**: centre y 123.89 to 121.49, apex 143.89 to
  141.49. The apex stands 43.5 mm proud of the forehead behind it, down from
  45.9. That is **5.7 mm** since before the seventh pass (centre 127.19).
- Margins, against what was asked:
  - the yaw link 1.0 off the roof (0.5 asked);
  - the yaw member, swept, 1.8 off the key's wall at the servo-safe range and
    0.39 at the checked range (0.4 asked);
  - the plate 1.1 off the rib (0.5 asked);
  - the gimbal 2.5 off the bolt heads;
  - the inner ear pilot 1.75 off the band relief (it was 4.15);
  - the hub covers' back at y 100.85, from 103.25. That is out at x 34.7 and
    beyond, where the head is at about 88.7.
- No change to the band, the electrodes, their springs or force, or the eye.

**It needs nothing from the headband or the eye project.** In the master it
would change:

- `fusion_master.py`: the `Eye` class, `saddle_body` (the block, and the ramp
  relief kept off it) and `backplate_bodies` (the opening and the ring's
  relief).
- The README's "Where the eye sits" and "The back plate".
- `docs/handoff.md`.
- A pointer from `docs/eye-back.md`.

`check` in Fusion sees only static parts. The swept gimbal has to be checked
offline again whenever the eye changes.

**Why 2.4 and not 2.9.** At 2.9 the yaw member, swept over the eye's full
checked range, would cut 0.11 mm into the key's wall. Inside the servo-safe
range it clears it. The eye's handoff says every command must be clamped to
that range, so 2.9 is defensible, and it is one number. 2.4 is the
recommendation because it clears the gimbal however it is driven.

## What it costs

- **The gap behind the hatch goes from 7.49 to 5.23 mm** on the v63 meshes, or
  from about 7.9 to about 5.7 on the older scale. The electrode loom passes
  through there, and so does the crown strap if it comes back. Kai's open
  question was whether about 8 mm is enough; this asks it at about 5.
- **The membrane behind the window goes** over the saddle's centre. The block
  closes it there instead. Above the saddle the window is open to the forehead,
  as it is today.
- **The plate becomes a ring with ears.** It is screwed to the cover at four
  points either way. Whether the ring alone is stiff enough has not been
  checked; I judge it enough.
- **A printed block stands 2.4 mm into the window.** The saddle prints front
  face down, so the block's front is the first layer.
- **An offline check whenever the eye changes**, as said above.

## What becomes the limit

**The gap behind the hatch, first.** In the stack, the next limit is the yaw
link against the roof at 2.9, then lever 6 to about 4.5, where three limits
meet.

To keep today's 7.49 mm after moving back, the eye's back would have to lose
material round the hatch's foot. The table shows how much, from the
rasterised rear surface:

| back | deepest cut | area | where, band frame | where, eye's native x |
|---|---|---|---|---|
| 2.4 | 2.26 | 320 mm² | z 29 to 45, x ±17 | 21 to 37 |
| 2.9 | 2.73 | 410 mm² | z 27.5 to 47, x ±19 | 19.5 to 39 |
| 4.47 | 4.21 | 790 mm² | z 23 to 62, x ±23.5 | 15 to 54 |

**The hatch alone cannot give that.** In v63 the hatch is a 2.0 mm placeholder
plate, and it lies 0.06 mm behind the board's 4.5 mm top-side envelope. Along
the midline at 2.4 back, the cut needed is:

- 2.2 at native x 27, the hatch's foot. The board does not reach there, so the
  foot can simply be chamfered.
- 1.9 at x 29, where the board begins (its edge is at 28.4).
- 1.3 at x 32.
- 0.4 at x 36.

So over the board's lower 8 mm, the board bay itself has to change. For
example, with a 1.2 mm hatch the parts on that strip of the board would have to
stay under about 3.4 mm, against the 4.5 envelope. The alternative is to move
the board or tilt its bay. That is judged from the meshes, and it is the eye
project's call. The eye project is already reworking the eye "thinner, a strap
loop on the hatch". **This is an eye-project change.**

On the master side, raising `EYE_Z0` buys the gap back at 0.36 mm per mm.
Winning back 2.26 mm would take about 6.3 mm up, which puts the rim about
28.6 mm above the canthus line instead of 22.3. Leaning the top forward buys
it faster, but nothing here is built or checked for tilt (next section).

## Using the curvature: EYE_Z0 and EYE_TILT

From `gaprun.py`, v63 meshes, with the eye moved back by the amount in the
first column. The stack gain from the pocket does not depend on `EYE_Z0`
(lever 10).

| back | `EYE_Z0` | tilt | eye centre y | apex y | apex proud of the forehead | rim above the canthus line | nearest eye part to the head |
|---|---|---|---|---|---|---|---|
| −3.3 (before pass 7) | 8 | 0 | 127.19 | 147.19 | 49.2 | 22.3 | 10.62 |
| 0 (today) | 8 | 0 | 123.89 | 143.89 | 45.9 | 22.3 | 7.49 |
| 2.9 | 4 | 0 | 120.99 | 140.99 | 42.5 | 18.3 | 3.48 |
| 2.9 | 8 | 0 | 120.99 | 140.99 | 43.0 | 22.3 | 4.76 |
| 2.9 | 10 | 0 | 120.99 | 140.99 | 43.4 | 24.3 | 5.45 |
| 2.9 | 12 | 0 | 120.99 | 140.99 | 43.7 | 26.3 | 6.18 |
| 2.9 | 14 | 0 | 120.99 | 140.99 | 44.1 | 28.3 | 6.93 |
| 2.9 | 16 | 0 | 120.99 | 140.99 | 44.5 | 30.3 | 7.71 |
| 2.9 | 8 | +3 (top back) | 120.59 | 140.57 | 42.5 | 21.7 | 2.68 |
| 2.9 | 8 | −2 (top forward) | 121.28 | 141.27 | 43.2 | | 6.19 |
| 2.9 | 8 | −4 (top forward) | 121.59 | 141.58 | 43.7 | | 5.77, now below the band |

- **Raising the eye buys gap: 0.36 mm for every millimetre up** on these
  meshes. To keep today's 7.49 at 2.9 back takes `EYE_Z0` 16, which puts the
  rim 30 mm above the canthus line instead of 22. At 2.4 back it takes about
  14.3. The apex does not move. It stands a little prouder of the forehead
  only because the forehead behind it falls away higher up.
- **Leaning the top back** (+3°) brings the apex 0.42 further back and takes
  2.1 off the gap, which is the same trade `eye-back.md` found.
- **Leaning the top forward** buys gap faster than raising: −2° gives 1.43 for
  0.28 of apex. At −4° the eye's lower part becomes the nearest thing to the
  head, below the band. The pocket's margins at the bottom (the cover's ring
  and `pod_bias`'s rib) were worked out for 0° only and would shrink. The
  saddle is not tilt-aware. Any tilt is a further study.

## Measured and judged

**Measured**, by computing from the meshes and the code's own numbers:

- the stack heights;
- the eye's rear surface and the gimbal's sweep (v63 meshes, 0.25 mm grid,
  9 × 9 poses);
- every gain in the table, and where it binds;
- the gaps;
- the thinning table;
- the lobe walls (`stack2.py`): tab-recess floor 5.68, facet 10.4, inner ear
  pilot 1.75 at 2.4 back.

**Judged**:

- the clearances, 0.4 moving and 0.5 fixed;
- the key's walls at 1.5;
- 2.0 of saddle over the band;
- the roof's strength at 1.2;
- that the pad is held well enough on its lower half (lever 6);
- that the ring alone is a stiff enough plate;
- how low the board's parts near its lower edge could be kept, if the hatch
  were cut back.

**Not checked**:

- The rotation axes. They are read from the eye's handoff (the gimbal ring
  about native x, the yaw member about native y), not from its source.
- The 9 × 9 pose sampling, which could miss a slightly deeper pose between
  samples, by a few hundredths.
- The yaw link was taken as static. In every pose its lower end moves forward,
  so this is judged to be on the safe side.
- `pod_bias` was taken flat as printed. Formed to the wearer, its rib moves
  back about 1 mm (a hand estimate), so there would be more room.
- The petg and petg_dry geometries give the same gains as pla.
- Nothing was built in Fusion or printed.

## Where the working is

Scratch folder `p8/eye-back-2/`, run with
`~/.local/share/crown-cad/bin/python -I`:

| | |
|---|---|
| `envelope.py` → `envelope.npz` | the eye's rearmost surface, static and swept |
| `levers.py`, `scenarios.py`, `regions.py` → `scenarios.json`, `regions.json` | each lever's gain and what binds, region by region |
| `z0runs.py` | the pocket's gain at each `EYE_Z0` |
| `headgap.py`, `gaprun.py` → `gap_runs.json` | the gap to the head and the apex, for each placement |
| `wedge.py` → `wedge.json` | what the eye's back would have to lose to keep today's gap |
| `stack2.py` | `eye-back.md`'s `stack.py` at the new mount planes: the lobes' walls |
| `figure.py` | `../eye-back-2.png`, run with the gaze venv's Python |
