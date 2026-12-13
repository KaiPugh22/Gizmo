# Headband pad caps on the Z1 (built 2026-12-12)

The seven wooden pad caps from `hardware/cad/headband/headband.py` (`build_pad_cap`): six 4.3 caps and the 5.3
centre cap for the fixed `pod_bias` station. Each is a Ø16 disc, 0.6 round on the top rim, a Ø3.4 hole and a 90°
countersink 6.4 across at the top face, for an M3 × 12 (headband README, "Pad caps"). `pad_caps.py` exports them
fresh on every build to `step/pad_cap.step` and `step/pad_cap_centre.step` (with STLs for the check) and asserts
the numbers it builds for: 16, 4.3, 5.3, R0.6, Ø3.4, Ø6.4.

**Nothing here has been run on the machine.** Every program is proven only in the simulation below. Not delivered
to the Makera folder yet. Last rebuilt 2026-12-13 for the four findings of `review_124x86_2026-12-12.md` (see
"The review's fixes, 2026-12-13" at the end).

## Stock

| Job | Blank, W × L × T | Width | Length | Thickness |
|---|---|---|---|---|
| `set`, all seven, thin oak | **28 × 151 × 8** | 28.0 to 0.1 | 151 to 1 | 6.8 at least; anything else than 8: rebuild |
| `set` from his 20.5 oak | **28 × 151 × 20.5** | 28.0 to 0.1 | 151 to 1 | 20.5 to 21.5, rebuild for the measured one |
| `test`, one 4.3 cap | 28 × 28 × the same T | 28.0 to 0.1 | 28 to 1 | as above |
| `set` on his square piece, **in a hex in the front-left corner** | **124.5 × 86 × 21.5** | 124.5 to 0.1 | 86 to 1 | about 21.5: measure, rebuild for it |

The square piece has its own section below: "On a wide blank".

- **Width:** the second side is turned like a page and mirrors X about the width the programs were built for. Each
  0.1 off leaves a 0.1 step round the lower edge of every cap (0.5 off was simulated: a 0.49 step, the caps still
  free). Not 28.0: measure it and rebuild with `--stock W L T` (27.4 is the least that fits).
- **Thickness:** side 2 is built for the thickness after side 1's 0.5 facing (7.5 on 8 stock). Measure after side 1;
  if it is off by more than 0.1, rebuild side 2 with `--faced`. A cap that comes out thin leaves the M3 × 12 proud at
  the skin (it ends 0.1 short of it at 4.3).
- One thin board of about 28 × 182 makes the test cap and the set (28 + 151 + a saw cut).
- **Where it goes on the bed: NOT in the L-bracket corner.** Both sides face past every edge (3.7 past the left and
  right faces, 5.6 past the front and back), so with the blank pushed into the bracket corner (Anchor 1, bed 15,15,
  the house default) the facing feeds straight into both arms: the very first feed down on each side, line 26, goes
  to Z2 at X-2.09 Y-4.00. The blank's front-left corner goes at **bed X22 Y22**, 7 clear of both arms, and **a 7 mm
  spacer bar along each arm** puts it there: push the blank against both bars, on both sides (the page turn keeps
  the front-left corner in the same spot). The facing still passes only 1.41 from the front arm's inside edge (5.6 past
  the front face, the arm 7 away), so a blank placed by eye 1.4 forward with a tall bracket gets the bit; the bars
  stop that, and on the square piece they also give the low edge clamps C and E something to push against. Each bar
  must be lower than the lowest cut that passes over it, less 1.5 (a zero 0.5 low and 1.0 more): **under 2.5 over the
  bed for the column jobs** (side 2's 4.3 pocket runs past the front and left faces 4.3 over the tape), **under 18.5
  on the square piece**. With the bars in, the bracket may stand up to 22 over the bed (the collet nut passes over it
  on side 2). Without them, the bracket lower than the bar height, or off once the blank is zeroed. Measure the
  bracket and rebuild with `--bracket-height H` to check the real one. The bars are given to `fixture_check.py` as
  clamps on both sides and drawn on the sheets (brown, S).

Times (block1's `nc_time.py`, rapids at 1200, Z at 600; the Carvera's own figure runs longer, take that as the real one):

| Job | Side 1 (T20, T3, T20) | Side 2 (T20) | In all, with about 1 min a tool load |
|---|---|---|---|
| `set`, 8 thick | 18.9 min | 22.6 min | about 45.5 min |
| `set`, 20.5 thick | 18.9 min | 67.6 min | about 90.5 min: **+45 min**, nearly all of it facing 14.7 off side 2 in 15 quiet levels |
| `test`, 8 thick | 2.9 min | 4.7 min | about 11.6 min |
| `test`, 20.5 thick | 2.9 min | 15.2 min | about 22 min |
| `set` on the square piece, 124.5 × 86 × 21.5 | 21.2 min | **51.2 min** | about 76.4 min |

These are after tonight's quieter settings (levels of 1.0 at most, light facing 0.6, slots F600, bores 0.2 a turn,
free cut 0.4 a turn), which made every job slower than the first build.

## On a wide blank: the square piece, 124.5 × 86 × 21.5 (2026-12-12)

Kai: "Can you put them all on a square piece instead? ... the 124.5 mil, and then a depth of 86 inch, and a thickness
of 21.5 ish." So the blank is 124.5 across X, 86 along Y and about 21.5 thick.

    ~/.local/share/crown-cad/bin/python -I pad_caps.py --job set --stock 124.5 86 21.5
    ... --job set --stock 124.5 86 21.5 --faced T1      side 2 rebuilt for the thickness measured after side 1

Programs: `nc/set_124.5x86_T21.5/pad_caps_set_1_TOP.cnc` and `pad_caps_set_2_BOTTOM.cnc`; the sheet is
`set_sheet.png` beside them.

**When it is used.** A `set` blank too short for the column (151) or 20 or more wider than the column needs gets this
layout on its own. Adding it left the 28 × 151 and test jobs byte for byte as they were; the review fixes of
2026-12-13 then changed every job alike (the bores, the free cut and the headers, at the end of this file).

**The layout.** The seven caps sit in a hex, every cap 20 from each neighbour, in two rows along X: 4 at the front, 3
behind, the centre cap (7) at the back left. `corner_layout()` tries every hex of rows along X or Y that fits. It
keeps the one that leaves side 2 the most clamp strips, then the one with the least to skim. Cap centres, side 1
up: 1-4 at Y17.68, X17.68 / 37.68 / 57.68 / 77.68; 5, 6, 7 at Y35.00, X67.68 / 47.68 / 27.68. Every ring and pocket
stays 6 inside the front and left faces (`CORNER_EDGE`). The column's 2.0 would leave a wall 2 thick and 20 tall
between side 2's pockets and those faces. The caps take 95.4 × 52.7 of the corner; the rest of the block is only
faced 0.5 on side 1.

**The page turn** mirrors X about 124.5. The caps sit 17.7 from the left face on side 1 and 17.7 from the right face
on side 2. Each 0.1 the blank differs from 124.5 shifts side 2 by 0.1 against side 1, so measure it to 0.1 and
rebuild if it is not 124.5. The zero stays at the front-left on both sides (skill, 2026-12-11).

**Side 1** (21.2 min, plus 3 tool loads) is the column's side 1 with the caps where they now are. It is **faced 0.5
all over**, past every edge, because after the turn it is the face the blank and the caps rest on. Any raw patch
left on it would hold the caps off the tape. This is the same reason `wing_oak/oak_prep.py` gives for the servo-cap
rebuild. Then come the bores, countersinks and rings as before, in snake order, row by row.

**Side 2: about 15.7 of oak comes off under the caps** (16.7 under the 4.3 caps). Two ways were built and timed with
`nc_time.py`. The second is timed only, and its figure is in `set.json`:

| Side 2 | Time |
|---|---|
| **skim 0.6 round the caps, then each cap pocketed to its own underside (built)** | **51.2 min** |
| face the whole area round the caps down to the centre cap's underside, then the 4.3 caps 1.0 deeper | 77.6 min |

The pockets win because they remove only the wood the caps and their free rings need: π × 11.675² per cap, minus the
overlaps. Facing removes the whole rectangle the collet nut needs. Both hold to tonight's quiet settings: levels of
1.0 at most, a 1.2 stepover, F600 helices at 0.4 a turn at most, the free cut included. On side 2, in order:
1. **Skim 0.6** (one light level, 1.9 min) from past the front and right faces to X27.8 and Y54.0 (the cutter edge):
   everything within 19 of a cap. The free cut goes 19.4 below Z0, 2.4 past the T20's 17 of flute. With 20 of stick-out,
   its collet nut (r8) passes only 0.6 over the raw face. The skim makes that 1.2 (the check wants 1.0).
2. **Each cap's pocket**, one at a time to full depth: 23.35 across, down to the cap's underside (Z-16.70 in 17 levels
   for the 4.3 caps, Z-15.70 in 16 for the centre cap). Each level is a helix in on r1.2 at 0.4 a turn, one flat lap,
   then climb laps stepping out 1.11 to r10.09, all at 12000. About 5.6 min a cap. The pocket reaches 0.5 past the
   free ring, so the shank has room there. Two pockets 20 apart overlap, so no fin is left between them. The middle
   of three caps (11.55 out) is inside all three pockets, so no pillar is left. A 4.3 cap's pocket stays 0.33 off the
   centre cap's underside.
3. **Five picks.** The free rings reach 11.175, and the middle of three caps is 11.547 out. Without the picks, a
   speck of skin about 1.5 across and 2 tall would come loose at each middle with the caps. A helix of r0.3 at 0.2 a
   turn clears each one first. That follows the skill's rule: clear waste inside the part before the free cut.
4. **The free cut, last**, as on the column: every cap ring up from its underside to 0.6, 1.2, then 2.7, level by
   level over every cap, each level ramped at 0.4 a turn at most (2 turns of 0.3, 2 of 0.3, 4 of 0.375) and then one
   flat lap. Rapids go at Z+2 over the raw face.

**Zero and touch-off.** XY0 is the front-left corner of the blank as it lies, on both sides. Z0 is the raw face that is
up.
- Side 1: touch off at X17.7 Y17.7, cap 1's centre. It is faced off afterwards.
- Side 2: touch off at **X76.2 Y59.5**, 5.5 behind the skimmed area. That wood is raw and this side never cuts it,
  so it is a zero you can find again.

**Clamp zones.** X Y are each side's own, as the blank lies. They are in the headers, on the sheet (green: top under
Z+9; blue: under Z-2), and they are given to `fixture_check.py` as clamps, with the zero as set and 0.5 low. Both
sides are clear.

| Side | Zone | Where | Top |
|---|---|---|---|
| 1 | C | X124.5-131.5, Y0-86: on the bed against the right face | under Z-2.0, 19.5 over the bed |
| 1 | D | X131.5-144.5, Y0-86: on the bed, further right | under Z+9 |
| 1 | E | X0-124.5, Y86-95: on the bed against the back face | under Z-2.0, 19.5 over the bed |
| 1 | F | X0-144.5, Y95-106: on the bed, further back | under Z+9 |
| 2 | A | X0-15.8, Y0-86: **on the raw face**, the left strip | under Z+9 |
| 2 | B | X0-124.5, Y66-86: **on the raw face**, the back strip | under Z+9 |
| both | S | X-7-78, Y-7-0 and X-7-0, Y0-78: the spacer bars along the bracket arms | under 18.5 over the bed |

- **Side 1:** nothing goes on the top. The facing runs 3.7 past the sides and 5.6 past the ends at Z-0.5. C and E sit
  under it: their tops under Z-2.0 leave 1.5, and still 1.0 with the zero touched off 0.5 low (with Z-1.0 they had
  0.5, and 0.0 then). Anything else within 6 mm of the blank under 19.5 over the bed on side 1, under 18.9 on side 2
  (the skim at Z-0.6 on 21.0).
- **Side 2:** the clamps go on the raw wood, at least 12 from the skimmed area. That leaves room for the cutter and
  the collet nut's 8 plus fixture_check's 2 mm margin. So side 2 is tape plus clamps, not the column's tape only.
- **The L-bracket:** the same as the column. The blank's corner goes at bed X22 Y22 against the two 7 mm spacer bars,
  each under 18.5 over the bed; they also back C and E, which had nothing to push against on the left and front.
  With the bars the bracket must be lower than 22; without them lower than 18.5, or off after zeroing.
  `fixture_check.py` is clear there with the bracket at its assumed 12, at 22, and with each side's zero 0.5 low.

**Thickness.** Side 2 is built for 21.0 after side 1's 0.5. Measure the blank after side 1. If it is off by more
than 0.1, rebuild with `--faced`. The nut clearance and the 1.6 left over the tape both follow the measured
thickness.

**Checked.** `pad_caps_check.py` passes, the same checks as the column:
- the caps against the STEP;
- each cap joined until the last free level, free after it, nothing else loose;
- rapids, load, shank and collet nut, the tape;
- the Z1 text rules and travel;
- the zero-off audit, both sides 0.5 off each way in X and Y and 0.5 low and high in Z, plus side 2 with the blank
  0.1 thin (zero low) or thick (zero as set, and high): the caps free on the last level only and every hole open.

Its numbers are in `set_check.json`. The posted moves carry 4 decimals in this job: its centres and radii end in a 5,
and at 3 decimals an arc's two ends rounded 0.002 apart. The column jobs keep 3.

## On the oak blocks' blank, after the blocks (2026-12-13)

Kai, running the full-depth wing blocks: "Are there any other plates that could be added after the fact to the piece
of stock that I'm running now? Because only half of it's actually being used. I'm not going to cut it down ... could
we just add more stuff to that?" The only oak still to cut is these pad caps: the band covers (`block1/nc/caps_72`)
and the servo caps (`wing_oak/nc/servo_caps`) were both played on the machine per the MakeraStudio logs, and
BUILD-PLAN and the master handoff list nothing else in oak. So **all seven pad caps go on the free part of the blocks
blank** (151.3 × 86 × 21.5), run right after `blocks_BOTTOM_outline.cnc` (or the ALL_IN_ONE file).

    ~/.local/share/crown-cad/bin/python -I pad_caps.py --region oak_blocks
    ... --region oak_blocks --faced T1      side 2 rebuilt for the thickness measured after side 1

Programs: `nc/set_on_oak_blocks/pad_caps_set_1_TOP.cnc` and `pad_caps_set_2_BOTTOM.cnc`, one file per side (each is
already the whole side, so no combined file); sheet `set_sheet.png`, check `set_check.json`, bed check
`set_fixture.json`, the blank as the blocks leave it `base.npz`.

**The free region, from the blocks' own simulation** (`wing_oak/nc/blocks/blocks_sim.npz`, every piece but the frame
lifted out, `region_base()`): in the blocks' side 2 X Y (the blank as it lies at the end of that job) the old block
holes run X66.45 to 149.05, Y10.45 to 75.55; left of them X0 to 66.45 is whole wood, 21.0 thick (side 1's 0.5 facing
covers the whole blank, past every edge). Its top is raw up to X61.69 and faced 1.0 from there on (the blocks' side 2
facing, cutter edge). The underside is the blocks' faced fronts, flat.

**Which way up: as it lies, no turn first.** The blank is still taped, so side 1 runs at once with the same XY0 and the
**same Z0** as the blocks' side 2 (X56.2 Y43.0 on the raw face): keep it if nothing was re-zeroed, else touch off there
again. Side 1 faces **1.0**, not 0.5: from past the left face to X62.69 (1.0 past the blocks' facing), down to the
blocks' own facing, so after it the whole face is one flat at 20.0 for side 2 to rest on. Turning first instead would
put the caps' show face on the blocks' faced fronts but leave side 2 resting on a face with a 1.0 step in it.
Side 2 is the page turn back: the blocks' fronts up again, faced flat by the blocks' side 1; X goes to 151.3 − X, the
caps sit at the right end. Its Z0 is that faced face, at **X79.4 Y5.0** on the front strip, full thickness under it,
never cut.

**The layout:** all seven in a hex, rows of 2, 2, 2, 1 along X, every cap 20 from its neighbours, the centre cap (7)
at the back. Cap centres, side 1: 1 X16.925 Y16.925, 2 X36.925 Y16.925, 3 X46.925 Y34.2455, 4 X26.925 Y34.2455,
5 X16.925 Y51.566, 6 X36.925 Y51.566, 7 X26.925 Y68.8865. `region_layout()` slides every hex corner_layout would try
over a 0.25 grid and keeps the one with the widest least margin. **The margins:** 7.9 from each ring or pocket to the
old holes, 5.25 to the front face, 5.4 to the back, 5.25 to the left. That is 0.75 under the square piece's 6.0
(`CORNER_EDGE`) at the front and back: 86 is 1.4 short of a seven-cap hex with 6.0 all round. A 5.25 wall 15.7 tall
(side 2's pockets) was taken over leaving a cap off; `REGION_FACE_EDGE` (5.0) is the floor, and with it at 6.0 the
build drops one 4.3 cap and says to make it with the `test` job.

**Clamps, on wood that stays, never over a cut** (X Y as each side lies; on the sheet):

| Side | Zone | Where | Top |
|---|---|---|---|
| 1 | G | X74.69-151.3, Y0-9.9: the front strip by the old holes, on the blocks' faced backs | under Z+9 |
| 1 | H | X74.69-151.3, Y76.1-86: the back strip | under Z+9 |
| 2 | J | X0-73.38, Y0-9.9: the front strip, on the blocks' faced fronts | under Z+9 |
| 2 | K | X0-73.38, Y76.1-86: the back strip | under Z+9 |

Side 1: **take the blocks' zone A clamps off** (the left strip, where the caps now are). G and H sit 12 from the
facing's cutter edge, each strip 0.5 inside the wood round the holes, checked cell by cell on the simulated wood.
Side 2: J and K sit 12 from the skim (X85.38, cutter edge). Within 6 mm of a face the facing or skim passes, anything
lower than 18.5 over the bed on side 1, 17.9 on side 2.

**Side 1** (T20, T3, T20; 21.0 min): face 1.0 in one level at the deep stepover, then bores, countersinks and rings as
on the square piece. **Side 2** (T20; 49.1 min): skim 0.6 round the caps, each cap pocketed to its underside (Z-15.70,
Z-14.70 for the centre cap), five picks, the free cut last. The quiet settings are unchanged: FREE_STEP 0.4,
LEVEL_MAX 1.0, LIGHT_MAX 0.6, BORE_PITCH 0.2, F_SLOT 600. About 74 min in all with the tool loads.

**The check** starts from the blank as the blocks leave it (`base.npz`, the holes empty, the raw and faced tops as
they are), not a fresh block. `pad_caps.py --region oak_blocks` passed with no problems on 2026-12-13: the caps
against the STEP as on the square piece (overcut 0.0009, rim 0.025), all seven joined until the last free level and
free at the end, nothing else loose, rapids at least 3.0 / 2.6 over the wood, 0.25 mm³ a turn at most, the collet nut
2.2 over the wood on side 2, the free cut 1.6 over the tape. The zero-off audit (both sides 0.5 off in X+, X−, Y+, Y−,
Z low and high, side 2 also with the blank 0.1 thin or thick): 15 cases, every rapid 2.6 clear or more, the caps free on
the last level only, every hole open, nothing into the tape; an XY error leaves a 0.5 step round the caps.
`fixture_check.py` is clear at bed 22,22, with the bracket at 22, with each zero 0.5 low, and in the bracket corner.
**Not checked: where the blocks blank really sits on the bed** (the blocks job gives no spot); side 1 runs wherever it
is, and the facing stays at 20.0 over the bed, 3.7 past the left face and 5.6 past the front and back.
Nothing here has run on the machine.

## The files

- `pad_caps.py`: the builder. `~/.local/share/crown-cad/bin/python -I pad_caps.py` builds the five default jobs (the four column jobs and the 124.5 × 86 × 21.5 square piece) and
  checks them. `--job set --stock W L T` builds one; add `--faced T1` to rebuild side 2 for the thickness measured
  after side 1. Then it runs the check, then `fixture_check.py` (below), and exits 1 on any problem. `--corner BX,BY`
  if the blank goes somewhere other than bed 22,22, `--bracket-height H` once the bracket is measured.
- `pad_caps_check.py`: the check (below). `... -I pad_caps_check.py nc/set_T8`.
- `nc/<job>_T<T>/pad_caps_<job>_1_TOP.cnc` and `..._2_BOTTOM.cnc`: one file per side, the tool changes inside.
- `nc/<job>_T<T>/<job>.json` what the build did, `<job>_check.json` the check, `<job>_sheet.png` the sheet: both
  sides, XY0, the touch-off spot, the 6 mm band round the blank and how low things there must be, the simulated wood.
- `nc/<job>_T<T>/<job>_fixture.json` and `<job>_1_TOP_bed.svg` / `<job>_2_BOTTOM_bed.svg`: the bed check, and the
  bed map with the blank at 22,22 and each side's moves on it.
- `review_2026-12-12.md`: the independent review of the column jobs, and what was done about each finding (at its end).
- `review_124x86_2026-12-12.md`: the review of the square piece, and what was done about each finding (at its end).
- `*.bak-2026-12-12`: the builder, check and README before the first review's fixes.
- `superseded/`: earlier builders, checks, READMEs and programs, each named for what came after it
  (`*_before_review_fixes_2026-12-13*` is the state the square-piece review looked at).
- `step/`: the caps as exported from `headband.py`.

The sheet is drawn with PIL: matplotlib is not installed in the crown-cad Python and nothing was installed.

## How it is cut

Single row along Y (the long axis), cap centres on X = W/2, 20 apart, the centre cap at the back 23.5 behind the
sixth so the second side's 4.3 pocket stays off its ring. Every slot is at least 2 inside every face.

**The test cap first.** The headband notes say a test cap is the first Z1 job, to see how the countersink comes out
in his oak. `test` is one 4.3 cap on its own 28 × 28 blank, made exactly as in the set. Fit an M3 × 12 in it before
running the set: the head should sit 0.2 under the face. If it is good, it is a spare.

**Also look at the test cap's hole for scorching.** The 3.4 bore is T20 on a helix, as the 2026-12-09 rule says for
holes of 3.4 and up. Its orbit is only 0.11, though, and the 2026-12-06 note calls an orbit under 0.6 "nearly a
plunge". It goes 4.8 deep (5.8 on the centre cap) from one side, which keeps the compression bit cutting straight
through. If the hole comes out burnt, bore it half from each side, or lift once halfway, before running the set.

**Side 1, the show face up** (XY0 front-left, Z0 the raw top, touched off at the red ring on the sheet):
1. T20: face 0.5 all over, passes along Y, 3.7 past the sides and 5.6 past the ends.
2. T20: each 3.4 hole bored on a helix (0.2 a turn, F300, S12000), through the cap and 0.7 into the waste under it
   (less over the centre cap if the blank is thin: it always stops 0.8 over the tape). 0.7 matches the free cut's
   overlap, so a side 2 zero 0.5 high with the blank 0.1 thick still opens every hole.
3. T3: each countersink in three laps at 0.6, 1.1 and 1.5 (tip depth), going down in the bored hole first and out
   to the lap; the last lap cuts the whole 90° cone, 6.4 at the face. Never deeper than its 1.54 of cone.
4. T20: each cap's ring, one cap at a time: a helix down to 2.3 (3.3 for the centre cap) on a lap 0.5 out, then the
   0.6 rim round as 18 waterline laps (every 5°, leaves steps of 0.025 at most), then the wall at full depth. 2.0 of
   skin is left under the ring. This is last on side 1; it frees nothing.

**Side 2, turned like a page** (left and right swap, the front stays at the front; XY0 the front-left as it now
lies, Z0 the raw face now up), T20 only:
1. Face all over down to the centre cap's underside (2.2 in three levels on 8 stock; 14.7 in 15 levels of 0.98 on
   20.5).
2. The six 4.3 caps pocketed 1.0 deeper, from the front face to Y125.33.
3. **The free cut, last:** each cap's ring up from its underside to 0.6, then 1.2, then 2.7 (0.7 past side 1's
   ring floor), level by level over every cap, each level a ramp of 0.4 a turn at most and then a flat lap. The level
   before the last stays 0.8 short of side 1's ring. The worst the side-2 header lets through without a rebuild is the
   blank 0.1 thin after side 1 with side 2's zero 0.5 low: 0.6 in all, so 0.2 of skin is still there when the last
   level starts and the caps come free on it only. The other way, a zero 0.5 high (a paper touch-off) with the blank
   0.1 thick, the last level still goes 0.1 past the ring (with 0.5 of overlap it stopped 0.1 short and left all the
   caps on a film). They come free on the tape, face down. Both zeros 0.5 low (1.0 in all) would free them a level
   early, but then the blank measures 7.0 after side 1 instead of 7.5 and the `--faced` rebuild puts it right.

**Holding:** X-Fasten tape under the whole blank on a flat sacrificial board, no tabs, the blank clear of the
L-bracket (above, the spacer bars). Clamps or stops only beside the blank, never on it: both sides are faced past
every edge. Within 6 mm of the blank anything must be lower than T − 2.0 above the bed on side 1 (6.0 on 8 stock) and
lower than 2.8 on side 2: 1.5 under the lowest cut there, so a zero touched off 0.5 low still leaves 1.0. On side 2
the facing runs past every face at Z-2.20 (Z-14.70 on 20.5 stock), down to 5.3 over the bed. The 4.3 pocket runs
past the front, left and right faces 1.0 deeper, down to 4.3.

**Side 2 is tape only: no clamp fits.** That breaks the tape-plus-clamps rule, and both side-2 headers say so. Only
a low end stop (under 2.8) against the front and back faces can help: it takes the push of the passes, which run
along Y. The front spacer bar is one. On 8 stock that is 2.2 of facing in three levels. On the 20.5 job it is 14.7
of facing in 15 levels on tape alone. Use fresh tape over the whole face, pressed down hard, and prefer the thin 8 stock. A clamp land was looked at
and not built. The centre cap's ring reaches Y148.9 of 151 and every ring comes within 2.8 of the side faces, so a
land needs a bigger blank. The collet nut (r8) also needs about 10 mm of room round any clamp, which makes it roughly
20 longer.

**The Z1 rules, in the programs:** after every M6 the first move is an XY rapid at the parked height, then a feed
down to Z15 (no Z move before it, and the first move down is a feed); every move down is a G1 (F600 in air, F360 the
last 0.3 onto wood); rapids only across at Z+2 over the side's top wood (the faced face on side 2's free cut) or
straight up; F at most 1200, Z at most 600; every comment one plain (...) at the end of its line.

## The check (`pad_caps_check.py`)

Both posted programs in order, in a 0.05 height map of the blank (the top of the wood and its underside, side 2 cut
from below after the page turn), a flat bit's sweep exact at each cell, T3 as a 90° cone with a 0.1 tip. All five
jobs pass. On every cap:

- against the STEP: overcut 0.001 at most (the tessellation), no wood left on the face or the underside, the
  countersink within 0.004, the rim round within 0.025 measured square to the surface (0.042 measured straight down
  on its steep part), thickness 4.300 / 5.300, the countersink 6.38 across at the face on the 0.05 grid, the hole open
  through, nothing left round the edge;
- every cap joined to the frame at the start of each free level, all seven free at the end, nothing else loose;
- no rapid within 0.3 of the wood other than straight lifts (least clearance 2.0), no rapid that cuts;
- no wood above T3's cone or T20's flutes, the collet nut never near wood;
- at most 0.29 mm³ of wood a spindle turn on any move since the quiet settings (block1's cap is 0.8). That is the
  worked-out figure for the column's 4.3 pocket on side 2: a 2.381 stepover × 1.0 deep × 0.12 mm a turn (F1200,
  S10000); the simulation reads 0.27 on its 0.05 grid, 0.25 on the square piece. `<job>.json` has the worked-out
  figure for every facing (`facing_load_worked_out`);
- the text: comments, F, Z rate, no rapid down, after M6, travel over the blank and its facing margin;
- **the zero-off audit**, each side again with its zero 0.5 off in +X, −X, +Y, −Y, 0.5 low and 0.5 high: no rapid
  meets wood (least 2.0), nothing cuts into the tape, the caps still free only on the last level, every hole open
  through, nothing loose. Side 2 is also run with the blank 0.1 thin and its zero 0.5 low, and with the blank 0.1
  thick, its zero as set and 0.5 high: 0.1 is the most its header lets through without a rebuild. The cost: an XY
  error leaves a 0.49 step round the caps' wall where the two sides meet; Z 0.5 low makes the caps 0.5 thinner, Z
  0.5 high 0.5 thicker.

## The bed check (`fixture_check.py`)

After its own check, `pad_caps.py` runs the opencamlib-cam skill's `carvera-z1/tools/fixture_check.py` on both
sides. It checks the bed, the L-bracket, the tool setter, the collet nut and the travel, with the blank's corner at
bed 22,22 (`--corner`), the tape 0.2 and the bracket at its assumed 12 (`--bracket-height` once it is measured). The
spacer bars, and on the square piece the clamp zones, go in as clamps. It runs three times: as placed, with the
bracket at 22 (the most the headers allow with the bars in), and with each side's zero 0.5 low (the stock and every
clamp top shifted 0.5 in work Z), because fixture_check checks a clamp's height only by the tip being under its top.
Any issue in any of the three fails the build. The same run in the bracket corner is kept in `<job>_fixture.json` for the record. There it
gives 3 to 5 bracket issues a job, all from the facing, and that is why the headers forbid that corner. The square piece gives none there, because its facings stay above a 12 bracket, but its headers keep the same rule until the bracket is measured. All five jobs are clear at 22,22 in all three runs. At 23 the nut comes within the 2 mm margin on side 2.

## The review's fixes, 2026-12-13

`review_124x86_2026-12-12.md` found four minor things on the square piece. Each was reproduced first, then fixed in
the shared code, so the column and test jobs changed with it. Side 1's moves are the same in every job except the
bores, 0.2 deeper; side 2 changes only in the free cut. The builder, check, README and programs before this are in
`superseded/*_before_review_fixes_2026-12-13*`.

1. **C and E were 0.5 under the facing, 0.0 with the zero 0.5 low.** Reproduced: `fixture_check.py` with side 1's
   zero 0.6 low gave 2 clamp issues (lines 29 and 133). Now `CLAMP_LOW` is 2.0: C and E under Z-2.0, 19.5 over the
   bed. Every "lower than ... over the bed" figure is 1.5 under the lowest cut over it (`LOW_GAP`), the column's too
   (T − 2.0 on side 1, 2.8 on side 2). `pad_caps.py` now also runs `fixture_check.py` with each zero 0.5 low; clear.
2. **The facing passed 1.41 from the bracket's front arm, and C and E had nothing to push against.** Reproduced: the
   blank 1.5 forward of 22,22 with a 21 bracket gave a bracket hit on side 2 (line 71). Now the headers, sheets and
   README call for a 7 mm spacer bar along each arm (under 18.5 on the square piece, under 2.5 for the column jobs),
   the bracket up to 22 with them, and under the bar height or off without them. The bars are checked as clamps,
   and every job is also checked with the bracket at 22.
3. **The free cut took 0.6 and 1.3 a turn, not 0.4.** Reproduced in side 2 (lines 4254-4255, 4366-4367). Now each
   free level ramps at `FREE_STEP` a turn at most, evenly, then one flat lap, in both side-2 programs (`free_cut()`).
   It costs 3.5 min on each 7-cap side 2 (47.7 to 51.2 on the square piece) and 0.5 on a test cap, more than the
   review's estimate of 1 min, because level 3 is now 1.5 deep (fix 4) in 4 turns.
4. **No high zero in the audit; side 2's zero 0.5 high with the blank 0.1 thick left the caps on a 0.1 film and the
   holes shut.** Reproduced in `pad_caps_check.simulate`: all seven joined at the end. Now `OVERLAP` is 0.7 (the free
   cut to 2.7) and `BORE_PAST` 0.7, and the audit runs "Z 0.5 high" on both sides and "Z 0.5 high, blank 0.1 thick"
   on side 2, and fails on any hole not open through. All pass; the square piece's free cut is 1.6 over the tape and
   its collet nut 1.2 over the skim (the check wants 1.0). The review's own replay agrees: free on the last level
   only and the holes open in that case, and nominal unchanged but for the 1.2.

The quiet settings are as they were: FREE_STEP 0.4, LEVEL_MAX 1.0, LIGHT_MAX 0.6, BORE_PITCH 0.2, F_SLOT 600.
