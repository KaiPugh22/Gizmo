# Why the rack-stack bolt holes don't line up (right wing, 2026-12-14)

Kai: "why do those bolt holes align on that aluminium plate? Because they don't seem to be aligning super well."

**Short answer:** the cuts are right. Every hole the Z1 cut is where the CAD puts it, to 0.003. The holes only line up
when all three cam plates sit at the same point of their 12 mm slide *and* square on their posts: each plate can
slide 12 and rock a little, and nothing but the bolts ties the three together. Push every plate to the fan-folded
stop (both posts in the round ends of their slots) and the holes come into line. Once they do, the one tight spot is
cam plate 0's hand-drilled 3.0 holes, which leave the M3 shank almost no room.

**Pictures:** `page_10.png` ("Why the holes miss", panels A–D) and `page_11.png` ("Still tight? Check these",
panels E–H) in this folder, both tinted check pages of `lego_manual.pdf`. Steps 23 and 30 of the manual carry the
same push-to-the-stop inset, and steps 22 and 35 show which way round the spacer and clamp go.

## What actually ran (from MakeraStudio's own logs and its cached copies of the files)

| part | program (as sent) | when | notes from the log |
|---|---|---|---|
| right cam plates 0, 1, 2 | `wing_blades/nc/plate70x160_right_cams_corner/…_ALL_IN_ONE_marks_slots_outlines_T2_T1.cnc` (cached copy byte-identical) | 2026-12-09 18:01, 18:17, 18:18 | 2 aborts, then a full run from the top; origin the same each time (`M495 X3.1375 Y3.1391`), only Z re-touched |
| cassette clamp (3 mm) | `wing_alu5/nc/clamp_3mm_one/…ONE_FILE…T1_T3_T1.cnc` | 2026-12-13 16:17, 16:21, 16:23 | Calibrate fail, then an abort, then a full run; no XY re-zero logged |
| cassette clamp (3 mm) | `wing_alu5/nc/clamp_3mm_one_zero_on_part/clamp_ZERO_ON_PART_front_left_T1_T3_T1.cnc` | 2026-12-13 17:34 | clean run |
| right front cap (5 mm) | `wing_alu5_nest` `1_SETUP1_UNDERSIDE_UP_cap_pockets_T1.cnc`, then `2R3_FINISH_cap_leaf_clamp_…` | 2026-12-11 (files in the cache; that day's log stops at 09:16) | also cut a 5 mm "right clamp" |
| printed spacer, racks | `print/plate_1212b` (the reprint; `plate_1212` had layer shifts) | 2026-12-12 | `cassette_spacer_R/L`, `rack_print_1/2` |

## What the cut files say (G-code parsed, holes moved into the cassette frame using the guide slots)

| part | bolt holes, cassette frame (CAD: (-26,-3), (-26,15)) | spacing (CAD 18.000) | off by |
|---|---|---|---|
| cam plate 0 (leading), T2 marks | (-26.000,-3.000), (-26.000,15.000) | 18.000 | 0.000 |
| cam plate 1 (middle), 3.4 bores | (-26.000,-3.001), (-26.000,14.999) | 18.000 | 0.001 |
| cam plate 2 (lower), 3.4 bores, cut turned 180° | (-26.000,15.000), (-26.000,-3.000) | 18.000 | 0.000 |
| clamp `clamp_3mm_one` | bores and countersinks concentric | 18.000 | 0.000 |
| clamp `ZERO_ON_PART` | (6.25,3.0), (6.25,21.0) on the part | 18.000 | 0.000 |
| 5 mm right clamp (12-11) | countersinks | 18.000 | 0.000 |
| printed spacer R (STL) | 6.25 / 3.0 from the edges, inserts 4.0 | 18.000 | 0.000 |
| printed rack (STL) | slots 3.4 wide, x -26.25…-25.60 | 18.000 | 0.000 |

All six guide slots fit 6.400 wide with 12.0 of travel; the slot fit residual is 0.003. Front cap blind holes:
21.077 apart, the same as the column posts (19.5, 8) and the oak block's column holes (21.077 on both faces).
**Nothing is over 0.1 mm off.** That rules out a CAM or setup error.

**Slack each part gives an M3 (shank 2.87–2.98):** the clamp countersink has none (it centres the head). Plates 1
and 2 (3.4) have about 0.2 a side, the rack slot about 0.15 (printed), and the insert has none. **Plate 0 (3.0) has
only 0.01–0.06.** Across the slide each post holds its plate to ±0.05 (spacer about 6.3 as printed in the 6.4
slot), but the two posts sit only 8 mm apart along the slide, so that ±0.05 at each lets a plate **rock about ±0.7°**
on them. The two bolt holes are 18 apart along the slide, so a rocked plate's holes move across the slide by up to
0.24, and the two holes move by different amounts (they differ by about 0.22), so no slide position lines both up.
Along the slide the posts don't hold the plates at all. Each plate also rides on its own printed pivot-post spacer
(3.45, 3.9, 3.9, each a 3.3 bore on the M3), so each can sit a little off-centre on its own.

## Causes, most likely first

**1. The plates are at different points of their slide, and each is rocked a little on its posts.** The guide slots
are 6.4 x 18.4: every plate can sit anywhere along 12 mm of Y and rock about ±0.7°, and only the bolts tie the three
together. With the close spacers (6.3 in 6.4) a plate stays wherever it was pushed. With the blades in, each blade's
follower also sets its own plate's position.
- *Bench check (30 s):* push each plate toward the **fan-folded** end until both posts stop in the round ends of its
  slots (the fan folds as you do it). The round slot ends centre both posts, which takes out the rock as well as the
  slide. Keep the stack pressed there and look down a bolt hole. If the holes line up now, this was the cause.
- *Fix (no tools):* assemble with every plate held at that stop: drop a bare M3 through all of them while you keep
  them pressed there, then fit the rest. The folded end is the one to use because it is where the stack is bolted
  anyway (the servo at its folded 47 and the 16T meshed with the rack, README steps 5–6), so nothing has to move
  after the bolts go in. (Either end works for a dry check; bolt at the folded one.)
- *If a plate won't slide freely:* sand its spacer until it is 0.05–0.1 under the measured slot (README, "The head"
  item 5). **Don't fit the Ø5.90 spacers from `print/spacers_1214` to fix alignment:** about 6.05 as printed, they
  leave about 0.17 a side, so each plate rocks about ±2.5° before bolting (bolt holes up to 0.8 out across the
  slide, past plates 1 and 2's 0.2 of slack), and once bolted the whole cassette yaws about ±2.5° on its guides and
  turns every blade with it. That is the fault the Ø6.15 spacers were made to cure. If you do fit them, expect the
  fan to yaw.

**2. Cam plate 0's hand-drilled holes: no clearance, and maybe drilled small.** The bolts pass the clamp, plate 2, the
rack and plate 1, then have to find a 3.0 hole in plate 0. With 0.01 to 0.06 of room, a drill that walks 0.1 stops
the bolt. The program that ran still labels those marks "for a 2.5 hand drill" (from the old tap-pilot plan), so a
2.5 drill is possible. (Page 11, panel E.)
- *Bench check (30 s):* push a bare, unground M3 through each plate 0 hole on its own. Then use calipers:
  inner edges 15.0 apart and outer edges 21.0 (plates 1 and 2: 14.6 and 21.4). The web from the rear bolt hole to
  the rear guide slot is 1.80 on plate 0 and 1.60 on plates 1 and 2. If one is more than 0.1 off, the hole has
  wandered.
- *Fix:* open both holes to **3.2** with a hand drill or a round needle file, or 3.3 if they wandered about 0.15.
  Go to 3.4 only if they're worse: plate 0 then rattles about ±0.25 along the slide, roughly 2 % of the leading
  blade's swing.

**3. A heat-set insert went in crooked or off-centre.** Each insert has only 1.0 of PLA between it and the edge that
faces the rear post. Inserts drift and tilt toward a thin wall. A 2° tilt puts the bolt tip 0.17 off at plate 0's
underside, more than plate 0's 0.06 of room. It also puts the head 0.5 off at the clamp's countersink. (Page 11,
panel F.)
- *Bench check (30 s):* screw a bolt into each insert of the loose spacer. Both should stand square. Across the
  outsides of the two shanks, the reading should be about 20.9 at the top and at the bottom. Assembled, the heads
  should sit centred in the countersinks.
- *Fix:* with no bolt in it, reheat the insert with the soldering iron and press it flush with a flat tip (or the
  flat face of a steel block), square to the spacer's top face, and hold it there until the PLA sets. If the thin
  wall has split or bulged toward the rear post, print a new spacer.

**4. The spacer or clamp is turned 180°.** Both parts fit either way round. The holes sit 6.25 from one long edge and
3.0 from the other.
Correctly fitted, the 3.0 edge is 0.43 from the rear post's spacer. Turned round, it would overlap that spacer by
2.8, so the post pushes the part and its holes sideways. (Page 11, panel G; steps 22 and 35.)
- *Bench check (10 s):* the wide side (6.25) faces outboard, away from the rear post, with a visible gap to the post.
- *Fix:* turn it round. (The L and R spacers are the same part turned 180°, so mixing them doesn't matter.)

**5. Burrs on the ground bolt tips.** Grinding 1.0 off leaves a flared, unchamfered end. It catches in the insert's
first thread and won't start into plate 0's 3.0 hole. (Page 11, panel H; step 3.)
- *Bench check (10 s):* look at the tip and drag a fingernail over it. Then try the tip alone in plate 0's hole.
- *Fix:* file a small chamfer on the tip, then run a nut on and off to clean the first thread.

**6. Printed holes a little small.** The slicer had no hole compensation, and elephant-foot compensation was 0.075 on
one layer. The 3.4 holes and slots print about 3.2–3.3, which still clears an M3. That makes it unlikely to be the
cause.
- *Bench check (10 s):* push a bare M3 through the spacer's bottom and through each rack slot.
- *Fix:* turn a 3.4 drill by hand in the hole. If the spacer is from `plate_1212` (the layer-shifted print), use the
  `plate_1212b` one.

**Ruled out:**
- **A real CAM or position error:** the table above shows nothing over 0.003, and the logs show no XY re-zero in any
  restart.
- **Left and right parts mixed:** a left cam plate face up won't go onto the right posts. Turned face down it has
  exactly the right plate's shape. The clamps and spacers are one part for both sides. Worth a look all the same,
  because the left set exists (see the aside).
- **The 5 mm clamp from 2026-12-11:** its holes are also 18.000 apart. But it raises the stack 2 mm, so the
  19 mm bolts stop at plate 0's top and the stack hits the cap (19.55). Use a 3 mm clamp.
- Aside: the left lower cam plate's program (`left_lower_cam_CORNER_any_stock`) aborted three times on 12-13
  (plays at 18:21, 18:29 and 18:31), then ran to the end on the fourth play, 18:32–18:37 (tool change confirmed at
  18:32:38, `G28` clearance at 18:37:18; MakeraStudio `log_2026-12-13-10-50-20.txt`). With the left leading and
  middle plates from `plate60x100` (finished 18:09:48 the same day), the left set of three exists.
