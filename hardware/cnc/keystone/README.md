# NOT NEEDED (Kai, 2026-12-12: the keystone "has already been done")

These programs were built before Kai said so. Do not run them.

# The keystone cover on the Z1 (built 2026-12-12, fixed after review 23:20)

> **Not in this build. Don't cut it unless Kai asks for a second one.** `hardware/BUILD-PLAN.md` §1 lists "the oak
> keystone cover with its star" as already made (Kai, 2026-12-12: "that's already been done"). The master retired the
> part: `eye_saddle` "replaces `wood_keystone`" (`hardware/cad/master/README.md`). The oak still to cut is the band
> covers on the 72.6 board and the seven pad caps (`../pad_caps`). Every program here starts with the same warning.
> The programs stay in case a second keystone is wanted.

The oak cover across the brow, `wood_keystone`, read from the engraved STEP
(`hardware/cad/headband/step/engraved/wood_keystone.step`): 54.4 long, 25.6 tall, 16.4 deep (band frame), an L section
8.3 thick with the top flange, the 26 notch, one M3 bolt hole (3.4, countersunk 6.4 on the outer face) and the star
chart on the outer face.

Kai, 2026-12-12: "I'm ready for the next set of wood parts. What size stock do I need?" The hub's list had the keystone
on it, so this folder was built. The review (`review_2026-12-12.md`, finding 1) found it was already made, so the
stock answer is the pad caps' alone (`../pad_caps/README.md`).

**Nothing here has been run on the machine.** Every program is proven only in the simulation below.

## The stock

| | Built for | Smallest possible | How exact |
|---|---|---|---|
| **Width, X** | **37.0** | 36.7 | **to 0.1.** Turning the blank over mirrors X about the width the programs were built for. Any other width: rebuild with the measured one (below) |
| **Length, Y** | **66** | 65.5 | 66 to 71. Longer than 71 leaves a raw strip at the back that side 1's facing misses; the turned blank would then rock on it. Saw it, or rebuild |
| **Thickness** | **21.5** | 17.4 (16.4 + 0.5 off each face) | to 0.2 of what it was built for. Any of Kai's usual 20.5 to 21.5 oak works: measure it and rebuild if it is not 21.5 |

So: **one oak blank 37.0 × 66 × 21.5, the long side along Y (grain along Y), the width ripped to 37.0 ± 0.1.**

- The smallest blank is the part (25.6 × 54.4 in the milling frame) plus a one-bit slot (1.95 + 1.59) and 2.0 of wood
  outside it on every side. 37 × 66 rounds that up by 0.3 and 0.5. The blank carries nothing else, and has no spare
  room worth anything: the 2.0 margin is the rule since the 2026-12-06 crash, and the clamps sit beside the blank.
- Spare thickness all comes off side 2 (the outer face): side 1 is faced 0.5 and the part's top (the flange) is that
  faced face. On 21.5 the outer face's crown is 4.57 under the raw underside; 0.5 of it is the facing, the rest is cut
  inside the outline.

![sheet](keystone_sheet.png)

## How it lies, and the two setups

As the master nest has it (`hardware/cad/master/nest/nest.json`, "keystone": inside up), and as the plate1 covers
were cut (`../block1/caps_72.py`, `../band_plate1/`):

- **X across the blank** = the cover's height (band z, 25.6, the flange on the left at low X, the band's bottom edge
  on the right).
- **Y along the blank** = the cover's length (band x, 54.4). Kai's long axis.
- **Z** = the cover's depth (band y): **side 1 is the inside** (the channel the band sits in, the notch, the flange,
  the lead groove), **side 2 is the outer face** (the star chart and the countersink).

| # | File | Setup | Tools | Time |
|---|---|---|---|---|
| 1 | `nc/keystone_1_TOP_inside_up.cnc` | the raw blank; XY0 front-left corner; Z0 on the raw top at X18.5 Y33.0 | T20 (1 load) | 21.1 min |
| — | **the filler, then turn the blank over like a page**: lay the printed filler (`nc/keystone_filler_print_before_the_turn.stl`, below) shaped face down in the channel, with tape on both its faces. Turn the blank: the front edge stays at the front, the right edge goes to the left, against the bracket. Fresh tape under the whole faced inside | | | |
| 2 | `nc/keystone_2_BOTTOM_face_up_with_star_chart.cnc` | XY0 front-left as it now sits; Z0 on the raw underside, now up, at X18.5 Y33.0 | T20, T3, T2, T20 (4 loads) | 31.8 min |
| 2 | **or** `nc/keystone_2_BOTTOM_face_up_no_star_chart.cnc` | the same | T20, T3, T20 (3 loads) | 18.5 min |

One program per side (skill, 2026-12-11). The star chart is the only optional pass, so side 2 comes twice, each a
complete file; `check.py` proves the two are the same code line for line except the T2 block. Times are
`block1/nc_time.py`'s (rapids at 1200, Z at 600), plus about a minute a tool load; the Carvera's own figure runs
longer. In all: about 53 min plus 5 tool loads with the chart, 40 min plus 4 without. The edge rounds (review finding
2) added about 3.7 min to each side.

## Zero and holding

- **Zero:** XY0 the blank's front-left corner, both sides (skill, 2026-12-11: never the front-right, X never negative).
  Z0 on the stock top both sides (2026-12-06): side 1 the raw top, side 2 the raw underside after the turn. Touch off
  at X18.5 Y33.0, the middle of the blank; it is raw wood both times, before each side's facing.
- **Holding:** X-Fasten tape under the whole blank on a flat board, plus **low edge clamps** on the right and back
  faces (the sheet). No tabs (since 2026-12-09). Each side starts by facing the whole top 0.5, from 3.7 past the left
  and right faces and 5.6 past the front and back, so nothing may sit on the top, and the bracket and any clamp within
  7 mm of the blank must stand lower than 20.5 over the bed on side 1 and 20.0 on side 2. The skill's
  `fixture_check.py` passes all three programs with the blank in the bracket's corner and clamps 1.0 below the top on
  the right and back faces (the bracket height is its assumed 12).
- **Measure first:** the width to 0.1, the thickness to 0.2 (and again after side 1: side 2 is built for 21.00).

## What each side does

Built on block1's pipeline as `../band_plate1/plate1_nc.py` built the plate1 covers (the same L section, curved face,
countersink and chart), with `ring_nc.aggressive()` as the newest oak jobs (`../wing_oak/oak_nc.py`).

The levels and floors below are the ones the programs post. `keystone_nc.py` reads them back from the finished
programs into the ORDER lines, after `drop_air` has taken out the passes that cut only air.

**Side 1, the inside up, T20 only:**
1. face 0.5;
2. the inside, inside the outline, in levels 3.11 / 5.71 / 8.32 / 10.92 below Z0 (a 13.53 level was planned but lies
   under the deepest place, the lead groove in the notch at 13.43, so it cuts only air and is dropped);
3. the notch floor at its exact height, 11.64 (`eye_back_nc.floors`, inside the outline only). The lead groove's
   floor, 13.45, is narrower than T20, so it has no pass;
4. the 3D finish (OpenCAMLib contours on the walls, rows on the slopes, `block1/ocl_finish.py`). Its 0.25 contours take
   the channel's last 2.51, from 10.92 down to 13.43, at 0.73 mm³ a turn at most. Where a row steps off a wall top, it
   goes across at the wall's height first and then down; it no longer cuts one diagonal through the wall's top edge
   (review finding 3, `no_gouge_links`). 203 links were split;
5. the bolt hole, bored on a helix from the notch floor down to 1 mm past its middle (0.3 a turn, F300; skill
   2026-12-09: holes 3.4 and up are T20's);
6. the outline, one bit wide, 9.71 deep: 1 past the part's middle;
7. the edge rounds (review finding 2, `edge_pass`): 14 contours of the silhouette, 0.25 apart. They run from 3.35
   inside it out to the bit's centre at the silhouette + 1.49, inside the slot the outline just cut. Each point sits at
   its drop-cutter height over the model and over the wood the outline left, so the pass never goes below the slot
   floor. This cuts the flange's R1.5 inside top edge. Side 1 never frees the part.

**Side 2, the outer face up:**
1. T20: face 0.5; the outer face inside the outline in levels 2.38 / 4.26 / 6.14 / 8.02 (2.0 apart at most, because
   the face is the show face; the planned 9.90 and 11.79 cut only air and are dropped); its 3D finish, to 9.08; the
   bolt hole's other half, bored up to meet side 1's;
2. T3: the countersink, three circles whose 45° flank lies on the cone, 0.5, 1.0 and 1.5 below the face. The last
   reaches the cone's narrow end; T3's 1.54 of flute still stands 0.04 past the face there, so no wood is ever above
   its flutes (skill, 2026-12-06). The face round the hole is flat (the cover's crown);
3. T2, **optional**: the star chart (below);
4. T20: the outline down to 7.87, which leaves 2.0 of wood under side 1's cuts all round (the skin, skill 2026-12-06;
   measured from side 1's deepest cut beside the outline, the notch floor where the notch runs out through the edge);
5. T20, still in: the edge rounds, the same pass as side 1's step 7. The part is still held by the 2.0 skin. This cuts
   the outer face's R3 top edge and R1.5 bottom edge: their feet, 7.57 and 6.07, lie above the slot floor (7.87). The
   two ends' rounds run deeper than the slot, so what is past it stays (Hand work);
6. the free cut, the very last: 8.77, 9.68, 10.58, 11.48, then 12.48: 1 mm steps (or less) through the skin. The part
   stays joined to the frame by 0.3 of wood until the last level, which goes 0.7 past side 1's slot. It comes free
   partway round that level: 195 more moves follow (186 in the reviewer's replay), all in waste. Without the filler
   the part would rest on its two arch tips while they run (review finding 5).

**The filler** (`nc/keystone_filler_print_before_the_turn.stl`, written by `keystone_nc.py`): the shape of side 1's
cavity, 0.3 short of the part's inside (for the tape on its two faces) and 0.5 inside the outline (clear of the free
cut). It is 12.6 tall at most, has a footprint of 1149 mm², and has 29,114 triangles. It is drawn in the side-2 frame.
Print it flat face down, in PLA. Then turn it over like a page and lay it shaped face down in the channel before the
blank is turned. It is not sliced or on a plate yet; slice it as `print/` does for the A1. Without it, stand by from
the free cut's last level (12.48), with the feed hold to hand. Both side-2 headers say so.

## The star chart

- From `graphics/engravings/band_stars_strokes.json`, cover "keystone": the strokes the STEP's grooves were cut from
  (`band_stars_cad.py`). They become T2 moves the way `block1/engrave_block1.py` made them (its `Face` and
  `cover_paths` are imported): each point on the face, at its depth along the face's normal, the bit upright.
- **0.3 deeper than drawn**, as the last two jobs on this chart (`caps_72.py`, `band_plate1`; skill 2026-12-04,
  "engrave deeper"): the STEP's grooves are 0.25 deep in the middle (0.62 at most); cut, 0.58 (0.95 at most). The V
  comes out 0.16 wider. `prep.py --deeper 0` cuts the STEP's depth exactly.
- 679 paths, 7180 points, F800, plunges F300, S12000. Lifts stop 0.3 over the face's crown; below the faced face every
  link is a feed (the Z1 rules, below), which is most of its 13.3 minutes.
- It runs before the outline, with the part held all round (skill, 2026-12-04: once the outline was cut the parts
  pushed down and the chart didn't cut).

## The model T20 carves (and why not the headband's own STL)

- The engraved STEP is the part. T20 carves the same cover without the star chart, built fresh from
  `hardware/cad/headband/headband.py` (`wood_covers` / `build_wood_cover`, the keystone) and meshed to 0.005 and
  0.025 rad, with the bolt hole and countersink plugged (they are bored and countersunk after).
- `prep.py` checks it against the STEP in the blank's frame: the same silhouette (no cell differs off the hole), the
  inside within 0.003, the outer face within 0.03 except where the STEP's grooves are (139 mm², up to 0.62 deep).
- **Not `hardware/cad/headband/stl/wood_keystone.stl`**: that mesh (regenerated 2026-12-12 00:40) was written at
  build123d's usual 0.1 rad, and its chords lie up to 0.22 inside the curved outer face. Carving from it would cut the
  face 0.22 too deep in bands round the figures. Worth knowing for anything else cut from the headband's STLs.

## The Z1 rules, as applied (keystone_nc.py)

After block1's chain (air passes dropped, links at local clearance, safe entries, `feed_by_load.py` at 0.8 mm³ of
wood per spindle turn), every program goes through:

- **after every M6 nothing moves in Z before the first XY move**: the spindle is parked over the tool setter, so the
  first move is the XY rapid and it carries the height (Z15);
- **no rapid within 0.3 of the wood**: every rapid below 0.3 over the faced face, other than a straight lift, is a
  feed (straight down F360, otherwise F1200 or slower so Z stays under 600). Above that height the only wood is the
  flat faced face, so this holds by construction; the grid finds the least rapid clearance 0.35 on side 1 and 0.80 on
  side 2;
- **the first move down in every tool block is a feed**;
- **Z feeds at most 600, XY at most 1200** (arcs included);
- **the zero-off audit**: any rapid that would meet wood with the zero 0.5 off in X or Y, 0.5 low in Z, or XY and Z
  together, becomes a feed. None needed it;
- **every comment one plain (...) at the end of its line**, no bracket and no ';' inside.

## Checks (`check.py`, `nc/keystone_check.json`, `nc/keystone_sim.png`): no problems

Side 1, then the blank turned like a page and side 2 (each version), in block1's 0.1 mm height map, against the
engraved STEP placed in the blank:

- **Matches the STEP, no overcut, to one cell (±0.1).** Since review finding 3 the tolerance is one cell. Before, it
  was two cells (±0.2), which hid a 0.18 gouge into the flange's inner wall. Side 1: 0 cells cut past the STEP. Side 2,
  no chart: 0. Side 2 with the chart: 2 cells, 0.09 at worst, beside a groove on the steep end of the face. The chart's
  allowance there is its planned 0.3 along the face's normal, which is deeper upright on a tilt.
- **The reviewer's own replay**, on a 0.05 grid, measures how far sideways the 3D finish cuts into the walls:
  - before: 0.2 at most, 2,252 cells more than 0.1 sideways and 4,637 more than 0.05;
  - now: 0.1 at most, which is two cells of that grid; 0 cells more than 0.1 and 79 more than 0.05.
  - Side 2, near the edges: one cell (0.05) at most.
- **Left on the faces** (the flat core, as before): inside p50 0.02, p95 0.22; outer face p50 0.03, p95 0.19. Over
  0.3: see Hand work.
- **Left on the edges** (new, review finding 2), within 2.0 of the outline, against the STEP's rounds:
  - inside (side 1): 6.9 mm² over 0.3, 0.62 at worst. That is the tuck rebates' corners (Hand work). Before: 33.6 mm²,
    1.22 at worst.
  - outer face (side 2), where the edge pass reaches: 2.1 mm² over 0.3, 0.54 at worst. That is a hair at the R3's
    foot, X5.8 Y33.
  - outer face, past side 2's slot floor: 57.7 mm², 48 mm³, at the two ends (Hand work).
  - Before the fix, the outer face had 118 mm² over 0.3 and 104 mm³ (replaying the old programs on the reviewer's
    0.05 grid). At 0.3 inside the outline, 98 % of it had more than 0.3 left (the review counted 88 %).
  - At Y33 the R3 is now cut: X5.75 has 0.29 left (was 2.37), X6.05 has 0 (was 1.37), X31.0 has 0 (was 0.57). The
    flange's R1.5 at X5.75 has 0.20 left (was 1.25).
- **The star chart:** 99.6 % of the STEP's groove cells cut at least the STEP's depth; 96.8 % within 0.1 of the plan
  (the STEP + 0.3); never more than 0.05 past it; 3 cells cut off the chart. The plain file cuts none of it.
- **Bolt hole** open right through (100 %), the two bores overlapping 1.0. **Countersink** within -0.03 to +0.06 of
  its cone (the grid alone is 0.07 on a 45° wall).
- **Outline** cut through all round, no bridge; nothing cut through inside the part.
- **Held until the last cut:** before the free cut the part is joined to the frame, with at least 2.0 of skin under
  side 1's slot (3.0 typical); the edge pass never cuts it. It comes free in the free cut's last level (12.48), not
  before: line 39018 with the chart, 30011 without, with 195 lines after it. Nothing is loose. (Bisection over the free
  section in the height map, both versions; the reviewer's replay agrees, with 186 moves after it, all in waste.)
- **Rapids:** none into wood; none within 0.3 of the wood as cut at that moment; none below 0.3 over the faced face
  but straight lifts.
- **Zero off** by 0.5 in X+, X−, Y+, Y−, Z low, and X or Y with Z low: no rapid meets wood, no T3 rub.
- **Cone bits:** T2 and T3 never have wood above their flutes within their circle plus 0.3.
- **Z1 rules:** comments, F ≤ 1200, Z ≤ 600, nothing in Z after a tool change before XY, the first move down in each
  tool block a feed, no sliver arcs, travel inside the blank and its facing margin, only T2, T3, T20.
- **Collet nut** never below Z+5.2 (side 1's bore is the deepest, Z−14.78).
- **fixture_check.py** (the skill's): no issues on any of the three.

## Hand work

- **The hood kerf**, the 1.0 wide groove low on the outer face, 29 mm², 2.6 deep. It is at X 7.7 to 8.7 as the blank
  sits for side 2 (X 28.3 to 29.3 in side 1's frame, where `check.py` reports it as X28.7). Only T4 is narrow enough
  for it, and every cover before left it (`band_plate1`). T4 (the 0.8 corn) could cut it as one more tool load; that
  is not built.
- **The two ends of the outer face's round** (review finding 2). The rounded ends run deeper than side 2's slot floor
  (7.87), and no pass may go below the floor while the skin holds the part. So about 29 mm² is left along each end edge, within 2 of
  it:
  - the front end, near Y6: up to 1.5 thick;
  - the back end, near Y60: up to 2.7.
  That is 48 mm³ in all. Sand them to the round. Everywhere else the rounds are cut.
- **The tuck rebates' inner corners** (side 1, the two ends, X 22–28 at Y 13 and Y 53): the rebate steps 0.53 down
  onto the rising channel floor, and the flat bit leaves up to 0.56 for the first 1.6 mm, about 11 mm² each. Pare it
  if the fabric needs the room.
- After the free cut: lift the part off the filler, sand the seam line round the outline, break the edges lightly.

## Rebuild

Python: `~/.local/share/crown-cad/bin/python -I -B` (the sheet: `~/.local/share/crown-gaze-venv/bin/python -I -B`).

```
prep.py --stock W L T          # the blank as measured: X across, Y long, thickness; --deeper D for the chart
keystone_nc.py                 # the programs (about 25 min the first time: OpenCAMLib; 1 min with job/ocl_cache)
check.py                       # the proof: exits 1 on any problem (crown-cad Python, about 1 min)
sheet.py                       # keystone_sheet.png
```

`keystone_nc.py` writes into a scratch folder (`KEYSTONE_SCRATCH`) and moves the programs into `nc/` only at the end;
a different older file there is copied to `nc/superseded/` first. `nc/superseded/` holds this evening's earlier builds. None is to be run:
- 22:16: the free cut freed the part two levels before its last, and side 1 had no exact floors;
- 22:27: floor passes on side 2's curved crown too, 5 min of nothing;
- 22:29: the build the review read. Square edges, the wall-top gouge, and headers listing passes it did not post. It is
  also copied whole in `2026-12-12_2229_before_review_fixes/`;
- 23:08: a first fix whose edge pass cut nothing;
- 23:16: the fix, before the filler line went into side 1's header.

`*.bak-2026-12-12` beside the scripts are the builder, check, README and sheet from before the review's fixes.

## The review, 2026-12-12, and what was done

`review_2026-12-12.md`. Each finding was reproduced first, then fixed as follows:

1. **The part is retired (wrong part).** Reproduced: `BUILD-PLAN.md` §1 and the master README say so. Fixed: the
   banner at the top of this README and the first line of every program. Kai's stock answer leaves the keystone out.
   The programs stay, in case he wants a second one.
2. **Square edges where the STEP has rounds.** Reproduced: at Y33, X5.75 had 2.37 left on the outer face and 1.25 on
   the flange. Fixed with `edge_pass` on both sides, after each outline. `check.py` now measures the edges too. What
   stays is past side 2's slot floor, at the two ends (Hand work).
3. **The 3D finish cut wall tops by up to 0.2.** Reproduced: line 7377. Fixed with `no_gouge_links`: up, across, down.
   It split 203 links on side 1 and 9 in the edge pass. `check.py`'s overcut tolerance is now one cell.
4. **Headers listing passes that were not posted.** Reproduced. Fixed: the ORDER lines and this README are read back
   from the posted programs, and the empty 13.45 floor's comment is gone. The hood kerf's X is now given in both frames.
5. **The freed part rests on two points.** Reproduced: 184 moves after it frees, in waste. Fixed: the filler STL, plus
   a stand-by line in both side-2 headers and at the end of side 1's ORDER line.
