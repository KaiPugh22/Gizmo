# Wing parts nested on the L-shaped 5 mm plate (2026-12-11)

Kai's words: "I've got stock that is, it's 100 by 100 plate, but only the first 70 mil is free of its 5mm stock. Can you
nest as much as you can into that? There's also a small bit at the top. It's like a bit of an L shape. So you've also got
more stock. It's so basically it's 100 by 100, but then on the right side, 32 mil is taken, and then it's and then 76 is
like taken out and cut out. Can you nest as much as you can into that?"

**Nothing here has run on the machine.** Every file was simulated from the posted G-code, in order across both setups,
and checked against the STEPs (`check.json`, no problems).

## The plate as I read it

- 6061, 100 × 100 × 5.00, with a rectangle **32 wide × 76 long cut out of one corner**. What is left is an L:
  - the **leg**, 68 wide, along the plate's long straight face, the full 100 long ("the first 70" is the round figure);
  - the **foot**, 32 × 24, across the back ("a small bit at the top").
- As Kai looks at it (and as setup 1 sees it) the notch is at the **front right**. After the turn it is at the front left.
- The notch edges may be rough saw cuts, so every cut, the facing included, stays **2.5 from them**, and every cut but
  the facing's run-out stays **2.0 from the outer edges**.
- The facing runs out through the back edge and plunges with the bit's edge **3.0 past it**, because 100 is a round
  figure. So the plate may be up to **102.5 front to back**; measure it.
- Every number is a parameter: `nest.py --plate 100 100 5.00 --notch 32 76`. The sheet pictures draw the plate as read,
  so check them against the real plate before anything else.

## What fits, and what does not

| Part | Cut here | Turn |
|---|---|---|
| right front cap (`cap.step`) | yes, two setups | 270° |
| right rack (`rack_plate.step`) | yes | 270°, teeth facing +Y |
| left rack (`left/rack_plate_L.step`) | yes | 180°, teeth facing +X |
| right leaf (`leaf_alu.step`) | yes, faced to 3.6 | as drawn |
| right clamp (`cassette_clamp.step`) | yes, faced to 3.0 | 90° |
| **left cap** | **no** | |
| **left leaf** | **no** | |
| **left clamp** | **no** | |

- **Only one cap fits.** Two never do, even with the channel cut to one bit wide (both tried exhaustively, every turn).
  With its channel, a cap needs 42.7 × 67.8:
  - along X it needs 67.8, and the leg gives 63.5 between its margins;
  - the foot strip is only 19.5 deep;
  - two side by side along Y need 80.9.
  - The right and left caps are mirror images, so their sloped edges can't run head to tail (only two of the same hand
    could interlock).
- **Both racks fit**, then **one leaf and one clamp**. The search found layouts with a second clamp too, but each one left a
  sliver, an island of waste, or no three clamp spots round the plate.
- **Smallest extra blanks for what is left:**
  - the left cap: **46.7 × 83.8 × 5**. That is `wing_alu5`'s own `cap_L` job, already built and checked
    (`hardware/cnc/wing_alu5/nc/cap_L/`).
  - the left leaf and the left clamp together: **50.4 × 67.2 × 5** by `wing_alu5`'s layout rules. It has no job for just
    that pair. Its `leaves` job (57.2 × 67.2) and `clamps` job (43.7 × 50.2) would each cut a spare right one as well.

## The layout

`sheet_setup1.png` and `sheet_setup2.png` show the plate as it sits in each setup, the parts, the zero, the facing zones
and the only clamp spots. Positions are in `layout.json` (setup 2's frame before X is moved: u 0..100 from the left).

- The cap stands in the middle of the leg, its narrow end to the front.
- The right rack is in front of it, at the front right; the left rack is beside it, on the right.
- Across the back, the leaf is on the right and the clamp in the foot.
- **One move by hand after the search:** the clamp went 0.5 toward the back (layout offset Y 115.5 to 116.0). The
  review found its facing came 2.0 from the notch's top edge. The search now keeps every facing zone 2.5 from the notch,
  unless the facing runs out through that edge. `nest.py --recheck --move "right clamp" 0 0.5` re-judged the moved layout
  by every rule the search uses, and `layout.json` records the move. The rule can only take layouts away, so the counts
  can't go up by re-running the search; the moved layout shows they don't go down.
- **Clamp spots** (setup 2 X, Y; setup 1 is X mirrored, so the long face is at X3 and on the left there):
  - the long face at X−3 Y31;
  - the back edge at X−90 Y97 (the foot);
  - the notch's side edge at X−65 Y7.
- **Clamp toes** go at most 6 in from the edge and **no taller than 12 over the plate**: the racks' collet nut comes down
  to 14.7 over it. Every cut stays at least **2.0** off each spot. The back spot is the tight one, exactly 2.0, from the
  clamp's facing. With the X zero 0.5 off it is 1.5. The others are 3.4 and 2.7.

## Setups, and why

**Setup 1: the cap underside up.** Only the cap is cut: its two nut pockets with their blind 3.4 holes, then the 2.0
lightening pocket. Nothing goes through.

- **Zero:** XY0 is where the long straight face meets the front edge (the front-left corner). Mark the face that is up
  "U" and the long face "X0".

**The turn:** like a page, about the long face. The front edge stays at the front, and the long face goes from the left
to the right.

**Setup 2: the top up.** Fresh tape under the whole plate. XY0 is the same physical corner, now front-right, so every X is
negative. Everything else is cut here, and every part is freed here.

Why this way round:
- **The two zeros are on the same face.** The cap's turn registers off the long straight face and the front edge, both
  times, which is the reviewed cap program's convention. The plate's width (and the notch) never enter. That face is the
  only long straight edge the L has.
- **Nothing comes loose before its last cut.** The one-sided parts (racks, leaf, clamp) are cut entirely in setup 2, so
  setup 1 cuts nothing through. The plate is still one solid piece when it is turned.
- **The freeing cut comes last over every part.** That only works if every part is freed in the same setup.
- **Setup 2 sits flat.** The only things on its underside are the cap's pockets, which are blind and inside the cap. The
  three clamp spots stay full-thickness waste to the end.
- **The faced tops are on the setup 2 side.** The leaf and clamp are faced from that side, as the brief asks ("from the
  top").

What the turn tolerates:
- The nearest underside feature is 2.98 from the cap's outline.
- With the zero 0.5 off between the setups, 2.48 is left. The reviewed cap's figures hold: up to 1.0 off still leaves a
  2.0 rim. For looks, keep it under 0.3.

## One file per side (2026-12-11, 13:19)

Kai: "Why are there so many setups? Why can't we just do a top and bottom?" There are two setups, underside up and
top up; setup 2 had been posted as one file per tool. It is now also one file:

| run | file | tools | time |
|---|---|---|---|
| side 1, underside up | `nc/1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc` | T1 | 24 min |
| turn the plate like a page | | | |
| side 2, top up | `nc/2_SETUP2_TOP_UP_ALL_IN_ONE.cnc` | T1, T4, T3, T2, T1 | about 3 h 50 |
| or, without the cap engraving | `nc/2_SETUP2_TOP_UP_ALL_IN_ONE_no_engraving.cnc` | T1, T4, T3, T1 | about 3 h 50 |

- `join_setup2.py` writes both from the single files 2a to 2e, in order, less the G28 and M30 that ended each file but
  the last. It refuses to write unless the joined code is exactly the single files' code in order, and unless every
  comment is one plain bracket. So the review of the single files covers these.
- The machine stops at each tool change for the swap. At the first one (T1 out, T4 in) do the sleeve test on the leaf
  bore; if it is tight, stop there, run `2a2`, then run the single files from `2b` on. Check Z0 beside the racks before
  the T4 section. Never re-zero XY at a tool change.
- The single files stay for that, and for picking up after a stop.

## Setup 2 zeroed at the front-left (2026-12-11, 13:50)

Kai, at the machine after setup 1: "on setup 2 origins in wrong place". The reviewed setup-2 files zero on the corner
where the long straight face (on the right after the turn) meets the front edge, with every X negative. He zeroes at
the front-left on every other job.

- **Use `nc/2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc`** (or `..._no_engraving_ORIGIN_FRONT_LEFT.cnc`, and
  `2a2_..._ORIGIN_FRONT_LEFT.cnc` if the leaf bore is tight). Picture: `sheet_setup2_origin_front_left.png`.
- **Where the zero is:** X0 on the plate's left-most edge as it lies in setup 2, which is the end of the foot at the
  back left; Y0 on the front edge of the leg. The corner itself is in the notch, so there is no metal at X0 Y0.
- **Clamp spots in these coordinates:** long face (right edge) X97 Y31; back edge X10 Y97; notch side edge X35 Y7.
- **The plate's width now matters.** The files assume 100.0 across (foot end to long face). From 99.5 to 100.5 they run
  as they are: the cap's underside pockets then sit within 0.5 of where the outline expects them, and 2.98 is spare.
  Outside that, `origin_front_left.py --width <measured>` rebuilds them.
- **How they were made:** `origin_front_left.py` adds the width to every X word of the reviewed files and changes
  nothing else; it checks that line by line and refuses to write otherwise.
- Don't run the front-right files with a front-left zero, or the other way round: everything lands 100 mm off.

## After the broken bit (2026-12-11, about 15:00)

Kai, running `2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc`: "bit snapped already at 10%". By lines and by bytes
10% of that file is the right rack's gap 2 of 7, about level 7 of 12 (Z -3.1). Gap 1 had gone to the full -5.3, so the
depth, the flute and Z0 were not the cause. The likely cause is the bit loading up with aluminium: the reviewed path
keeps the bit down in the slot for a whole gap, about ten minutes, with no chance to clear chips or add lubricant.
Nobody had test-cut this path; the 3-tooth test in scrap (`../wing_rack/nc/test/`) was skipped.

- `resume_teeth.py --from R2` writes `nc/2R1_RESUME_rack_teeth_from_R2_T4_ORIGIN_FRONT_LEFT.cnc`: the reviewed teeth
  moves from that gap on, line for line, plus two things in air: a lift to Z2 out of the slot before every level, and
  before every gap a lift to Z20 with a slow 10 s move marked PAUSE (feed hold, brush the bit, a drop of lubricant,
  blow the chips out). `--from L3` and so on restarts at any gap.
- `nc/2R2_REST_after_the_teeth[_no_engraving]_ORIGIN_FRONT_LEFT.cnc` is everything after the teeth. Its last section
  frees every part, the racks too, so it runs only once the teeth are done or given up.
- Find the broken tip before starting: left in the gap, it snaps the next bit at once.
- **A second bit broke (about 15:30), with lubricant in the gap.** Kai: "it's broken off again. I don't think this is
  going to work." The teeth are stopped. `finish_without_racks.py` writes
  `nc/2R3_FINISH_cap_leaf_clamp_RACKS_LEFT_IN[_no_engraving]_ORIGIN_FRONT_LEFT.cnc`: the sections after the teeth with
  every rack block taken out (both racks' outline channels and finishing laps, and the racks' freeing laps: 18 blocks).
  It checks that only whole rack blocks went, that every block left starts from the same safe height, spindle speed
  and mode as in the reviewed file, and that its first feed move carries its own feed. No cut comes nearer than 0.57
  to a rack. The cap, leaf and clamp are freed; the racks stay in the plate with their tip channels and holes cut.
- The 0.8 corn cob does not cut these teeth in 6061: two bits, two breaks, in gaps 1 to 2. Don't post this path
  again. The wing session has been asked for a printed stand-in rack and for a metal rack that the tools on hand can
  really cut (or which one bit to buy).

## The order of files

All the files are in `nc/`.

| # | File | Tool | Time (estimator) |
|---|---|---|---|
| 1 | `1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc` | T1 | 23.5 min |
| | **turn the plate like a page; fresh tape** | | |
| 2a | `2a_SETUP2_facing_tip_channels_holes_bores_T1.cnc`: faces the leaf (1.4 off) and the clamp (2.0 off), cuts both rack tip channels through, then the leaf's sleeve bore, window and holes, the clamp's holes and the rack holes | T1 | 21.0 min |
| | **try a 4 × 0.45 brass sleeve in the leaf bore** | | |
| 2a2 | `2a2_SETUP2_OPTIONAL_open_leaf_bores_to_4.14_T1.cnc`: only if the sleeve doesn't turn freely | T1 | 0.6 min |
| | **check Z0 on the raw top beside the racks: right to 0.1** | | |
| 2b | `2b_SETUP2_rack_teeth_T4.cnc`: the 14 gaps | T4 | 147.2 min |
| 2c | `2c_SETUP2_chamfer_countersinks_T3.cnc`: the cap's top chamfer, then the countersinks | T3 | 3.3 min |
| 2d | `2d_SETUP2_OPTIONAL_cap_engraving_T2.cnc`: the fan, borderless; skip it freely | T2 | 2.3 min |
| 2e | `2e_SETUP2_outlines_then_freeing_LAST_T1.cnc`: every outline channel to 1.0 over the bed with its wall finished, then the freeing laps level by level over all the parts | T1 | 56.9 min |

- **In all:** about 255 min of moves (4.3 h) plus 7 tool loads. The Carvera's own estimate runs longer. T4 is most of it,
  at about 10.5 min a gap, as in the rack program.
- **The freeing order in 2e:**
  - laps at Z−4.2, −4.4, −4.6 and −4.8 go round every part;
  - the racks take Z−5.0;
  - the cap, leaf and clamp come free at Z−5.15;
  - the racks come free on their ramped Z−5.2 lap (the reviewed rack program's own laps), then a Z−5.3 lap.
  - The simulation checked that every part was held until then, and that the clamped frame stayed in one piece.

## Tools and feeds

These are the reviewed generators' own numbers; nothing was retuned.

- **T1** (3.175 single flute):
  - pockets and channels 0.2 a level at F500;
  - pecked helix holes at F300;
  - finishing laps F1200 at 10000 rpm;
  - facing at the aluminium adaptive (F690, depth × step held at 1.9 × 0.32);
  - freeing laps 0.2 a step.
- **T4** (0.8 corn cob): the rack program's climb loops, 12 levels of 0.44 to 5.3 deep, 0.08 wide at F260, slower in the
  root corners.
- **T3:** chamfer and countersinks, 0.2 a step at F600.
- **T2:** the fan, 0.2 a level at F500.
- Lubricant is brushed on, with the air blast on (M7). Before T4, a drop in each tip channel at every gap.

## Measure first

1. **The plate's thickness.** The racks need 4.97 to 5.03; the build refuses anything else. The faced tops (3.6, 3.0) are
   set from it. If it isn't 5.00, rebuild: `nest.py --plate W L T` then `nest_check.py`.
2. **The real L:** the width (100), the length front to back (100), the leg width (68), the notch (32 × 76), and how
   rough the notch edges are. The cuts keep 2.5 from the notch edges. If the notch edges are worse than about 2 mm out
   of line, re-run with a bigger notch. The length may be 99.5 to 102.5 as built: the facing plunges 3.0 past the back
   edge, and the back margin is 2.0. Outside that, rebuild with `nest.py --plate W L T`. The long face and the front edge
   must be straight and square: both setups zero on them.
3. **T4's flute:** at least **5.5**. The teeth go 5.3 deep, and the shank must stay 0.2 over the raw top. Otherwise run
   `nest_nc.py --t4-flute <mm>`; the build refuses a flute under 5.5.
4. **Z0 before 2b, to 0.1.** At Z−5.3 T4's shank is only 0.2 over the raw top (with a 5.5 flute). A Z0 touched more
   than 0.2 low puts the 3.175 shank on the rack tops. Check Z0 on the raw top beside the racks before 2b.
5. **The clamps:** no taller than 12 over the plate, toes at most 6 in, only on the three spots.

## Hand work

- Between 2a and 2b: try a brass sleeve in the leaf bore.
- After 2e:
  - deburr every edge;
  - set the cap's square nuts with Loctite 638;
  - offer a printed 16T to each rack;
  - file each rack's end partial root (up to 0.045 is left there, as in the rack program);
  - break the knife edges where countersinks meet an edge;
  - the leaf's countersinks are 0.1 short at the bottom (T3's cone is 1.54, they are 1.7 deep). If a screw head 0.1
    proud matters, open them with a hand countersink.

## The nest (`nest.py`)

- **The grid:** the parts are rasterised at 0.25 mm. Each part's cut zone is everything its cutters sweep: the 4.4
  channel (4.575 from the outline) plus one grid cell; for a rack, also its tip channel.
- **The rules every placement keeps:**
  - cut zones stay 2.0 from the outer edges and 2.5 from the notch edges;
  - no cut zone comes within 0.15 of another part (its finishing stock). Two channels either coincide (one shared
    channel) or leave waste between them.
  - **Thin waste:** what a 1.5 opening removes may reach at most 1.5 from the thick waste. That allows the blunt cusps
    where two channels part, but no sliver.
  - **Waste:** it stays in one piece.
  - **Facing:** a faced part (leaf, clamp) needs a run-out. Its rows run out through a straight plate edge, starting in
    air, and never cross a part that stays thicker. The zone keeps 2.5 from the notch's cut edges, unless it runs out
    through that edge (added after the review).
- **The search:** a beam search over the parts in priority order (caps, racks, leaves, clamps).
  - Each part is either placed, in any of the four turns, at the extreme feasible positions in eight directions, or
    skipped.
  - Each new layout is completed greedily in four directions, and ranked by the best completion's counts, caps first.
  - The finished layouts are judged in full, and then need three clamp spots round the plate's middle (below).
- **Clamp spots:** it runs once with nothing kept free, then with one clamp toe kept free at four places along the front
  edge and two along the long face. The best result wins.
  - A clamp spot is a 10 × 6 toe at an outer edge, every cutter edge 2.0 off it.
  - Three spots must surround the plate's centroid and be at least 25 apart.
- **Mirrors:** only through the left/right STEPs; a turn keeps a part's hand.
- **Run time:** about 25 min on 9 cores.

## The racks

- Their toolpaths are `rack_nc`'s own: the tip channel, T4's gaps, the plunged holes, the outline and its freeing laps.
  Each is made in the rack's own frame, then turned and moved by arithmetic (X Y and I J turned, G2/G3 kept, so climb
  stays climb).
- `nest_check.py` proves the posted 2b is exactly the reviewed path, turned and moved. Then it runs the rack check's own
  fine T4 simulation (0.005, every gap) on it.
- **One change from the rack program:**
  - Its channels enter at Z0. alu5's review requires every raw-top entry from 0.5 over, so each "G1 Z0" entry here
    starts at Z0.5. It takes one extra lap of the same loop in air, ramping to Z0, then the rack's own path follows,
    unchanged (`nest_nc.raise_entries`).
  - Not changed: the rack holes are pecked plunges with T1, 0.5 a peck at F100, as the brief asks. With the zero touched
    0.5 low, the first peck takes 1.0.
- The freeing laps of all parts are merged by depth (alu parts at 0.2 steps to Z−5.15, racks to Z−5.3).
- **T4's shank.** The teeth go to Z−5.3 (the plate plus the rack program's 0.3 under), and T4's flute is 5.5, so its
  3.175 shank passes 0.2 over the raw top at the deepest level, beside every gap. The rack program's own gate accepts a
  flute 0.1 longer than the depth. Here the build refuses a flute under depth + 0.2 (`nest_nc.T4_SHANK_CLEAR`), and 2b's
  header asks for Z0 right to 0.1. The path itself is the reviewed one, unchanged.

## Facing

- alu5's facing plunges with the bit's edge 0.85 past the open face, which is right for a blank it has measured. Here
  the open face is the back edge, and 100 is Kai's round figure (his "70" was really 68). So the facing plunges **3.0**
  past it (`nest.FACE_PLUNGE_CLEAR`). `nest_nc.facing` sets alu5's constant for the call only; alu5's file is unchanged.
  The first row then comes in from the side, taking one row's step, as before.
- Rows that also run off a side edge keep alu5's run-out past it (`nest.FACE_ROW_RUN`).
- The travel check allows Y up to 6.1 past the back for that plunge (block1's default is 4.5); nothing else moves there.

## Checks (`check.json`)

- **Setup 1** is simulated and turned into setup 2's frame. Then setup 2 runs in order: 2a, 2a2, 2b, 2c, then 2e. 2e runs
  up to its freeing laps, then lap by lap. 2d is simulated apart and merged, as the reviewed check does. All on a 0.05
  height map.
- **Against the STEPs:**
  - overcut: 0 cells on every part;
  - every outline and opening is through;
  - the cap's blind holes reach 2.99;
  - the faced tops simulate at exactly 3.6 and 3.0;
  - the leaf bore simulates 4.159;
  - the engraving leaves 2.45 over the lightening pocket. Over the blind holes it leaves 1.56 and 1.725, the same as the
    reviewed cap.
- **No rapid in metal:** no XY rapid below Z2, none ending below Z1. alu5's zero-offset audit (zero off ±0.5 in X and Y,
  −0.5 in Z, and none) finds:
  - no rapid reaches metal;
  - no T1, T3 or T4 feed plunges into metal, except the rack holes' designed pecks;
  - T3's shank stays clear.
  - That audit models T4 as a flat 0.8 with no shank. So `nest_check.t4_shank` checks the shank apart: 3.175 above
    the 5.5 flute, against the plate as it is before 2b. It is **0.2** over metal at the deepest level, at nominal. So
    Z0 may be at most 0.2 low for 2b; touched 0.5 low, the shank would run 0.3 into the rack tops at every gap's last
    level. The earlier claim that the audit cleared T4 at Z −0.5 was wrong on that point.
- **Held:**
  - every part is held until its last lap;
  - no loose waste at any lap;
  - the clamped frame is one piece to the end;
  - no cut enters a clamp spot (2.0 at least, exactly 2.0 at the back spot);
  - the deep cuts stay 2.25 from the outer edges and 2.7 from the notch;
  - **every** cut, the facing included, stays 2.5 from the notch (2.53 at the least, beside the notch's inner corner).
- **T4, per rack (14 gaps):**
  - width 0.0695 at most away from the root corners;
  - width × feed 0.076, removal × feed 0.074, against the rack program's 0.08;
  - no conventional cutting;
  - 0.44 a level;
  - Z−5.3 against the 5.5 flute.
  - The R0.4 root corners read up to 0.37 wide at F52 to 95, as the rack README explains.
- **Reach** (deepest, against the bit):

  | Bit | Deepest | Limit |
  |---|---|---|
  | T1 | 5.3 | 12 flute; the collet nut 14.7 over the plate |
  | T4 | 5.3 | 5.5 flute; the shank 0.2 over the raw top |
  | T3 | 1.45 under its own face | 1.54 cone; the shank kept 0.09 clear |
  | T2 | 0.55 | 5.4 cone |

## The 2026-12-11 review, and what changed

| Finding | Real? | Done |
|---|---|---|
| The facing plunges only 0.85 past a back edge that was never measured | yes | plunges 3.0 past it; the length front to back is on the measure list and in every setup 2 header |
| The clamp's facing came 2.0 from the notch's top edge, against the 2.5 rule | yes | clamp moved 0.5 back; `facing_zones` now enforces 2.5 from the notch; `nest_check` checks every cut, not just deep ones |
| Setup 1's header called the long face "right" | yes | edge names written for each setup (`nest_nc.EDGE_NAME`) |
| The facing comments named the wrong axis and edge after the swap | yes | `swap_xy` rewrites them: "Y 72.0 to 100.0 ... from the back edge" |
| T4's shank reaches the raw top with Z0 0.5 low; the audit missed it | yes | shank check added (0.2 at nominal); flute gate raised to 5.5; Z0 to 0.1 for 2b in its header |
| The README said 2.05 to the clamp spots; it is 2.0 | yes | corrected, with the 1.5 it drops to when the X zero is 0.5 off |

- The reviewer found no denser layout; nor did I.
- After the changes, the reviewer's own simulator (`review/run_review.py`, run from a copy) agrees on the new files:
  no rapid into metal, no feed plunge but the designed rack-hole pecks, every cut at least 2.525 from the notch (cell
  centres), the clamp spots 3.4, 2.0 and 2.69 from any cut, one clamped frame at the end.

## Files

- `nest.py`: the search, which writes `layout.json`.
- `nest_nc.py`: the programs, which go to `nc/`.
- `nest_check.py`: the proof, which writes `check.json` and the sheets.

To rebuild for a measured plate:

```
~/.local/share/crown-cad/bin/python -I nest.py --plate 100 100 5.00 --notch 32 76
~/.local/share/crown-cad/bin/python -I nest_check.py            # builds nc/ from layout.json and checks it
```

They import `wing_alu5/alu5_lib.py`, `wing_rack/rack_nc.py`, `rack_geom.py`, `rack_t4.py` and `rack_check.py`, and change
none of them. `nest_check.py` teaches alu5's simulator T4 (a flat 0.8) at run time.

## Not done

- Nothing has run, been sent, or been sliced. The times are the estimator's.
- The left cap, left leaf and left clamp need another blank (above).
- The rack root corners still exceed 0.08, as in the rack program; only a CAD change removes that.
