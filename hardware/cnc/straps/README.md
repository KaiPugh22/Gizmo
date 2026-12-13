# Strap cross version 2 in 2.0 6061 (2026-12-11)

> **Hold:** the strap cross v2 CAD is new and Kai has not looked at it yet (his 2026-12-10 rule, "Don't get started on
> Cam until I've looked at the CAD properly"). It was programmed tonight because he asked to "prepare all of the cam".
> Look at `hardware/cad/straps/strap_cross_v2.png` before cutting. The program's header says the same.

Kai, 2026-12-11: "add it to master and make sure that it's all good. It's like on a 2mm plate is the strap ... the
cross thing for the strap", and "maybe there should be at least room for another eye on the cross part, where the
strap intercepts ... so that I can feed the wires for the pendant through that eye". Also: "prepare all of the cam,
get it all ready".

**Reading.** The part is `hardware/cad/straps/strap_cross_v2.step`: version 1's cross with a lobe below the elastic
for a second fishing eye, two M3 holes countersunk on the head side (design, checks and placement:
`hardware/cad/straps/README.md`, "Version 2"). This folder makes it: one setup, head side up, so the chamfer bit cuts
the countersinks in the same setup as everything else.

![the simulation](sim_strap_cross_v2.png)

**Program: `nc/strap_cross_v2_blank64x74_T3_T1.cnc`.** About 6.6 min plus 2 tool changes (Carvera's own figure will be
longer).

- **Blank:** 64 × 74 × 2.0, long side along Y. The part (54.5 × 64.5) sits 4.75 in from every edge. The cutter's edge
  goes 3.3 out from the part, so every cut stays 1.4 inside the blank. That leaves the waste as one frame round the
  part, joined all the way round, so nothing comes loose but the part.
- **Zero:** XY0 at the blank's front-left corner, Z0 on top. The top is the **head side**. **Touch Z0 carefully:**
  there is no probe, and every 0.1 the zero is low makes each countersink 0.2 wider and leaves 0.1 less of its 0.45
  straight land. (0.2 low still holds an M3 head: rim 6.9, land 0.25.)
- **Holding:** tape under the whole blank, plus a clamp on each top corner, beside the upright: X 0–11 and X 53–64, at
  Y 50–74 (orange in the picture). The cutter's edge stays 2.3 or more from those zones. The bottom of the blank has no
  room for a clamp: the lobe fills it, and the tape holds it there. No tabs: the outline is cut last and the part comes
  free onto the tape.
- **On a bigger plate:** the 64 × 74 rectangle is the program's whole footprint. Put XY0 at its front-left corner.
  Every cut is 1.4 inside it, so a neighbour cut right up to its edge is safe. Clamp anywhere outside it, or in the
  same two corner zones.
- **Order:**
  1. **T3, the 90° chamfer bit:** each countersink. It goes in on a helix (one turn from Z0 down to 0.2), then cuts
     8 climb circles, the tip stepping down and in along the cone 0.2 a circle to 1.55, at F600, 12000 rpm (the
     library's aluminium chamfer preset). The countersinks come first, while the hole is still solid: the tip's last
     circle runs inside where the hole will be.
  2. **T1, the 3.175 single flute:** the two Ø3.4 holes, bored on a helix (r 0.11, 0.1 a turn, F300); the four slots,
     nearest first, each a ramp round its loop to 2.15 deep in 5 laps of 0.45 at F500, a flat lap, then one climb lap
     at F1200; then the **outline last**: 0.5 a lap to 1.5, then 0.25 a lap to 2.0, then 2.15, then one finishing lap at
     F1200, 10000 rpm. Every cut goes 0.15 into the tape.
- **After:** deburr every edge, especially the head side: it sits on the head.

**Depth per lap.** One rule for the whole job: a full-width lap takes up to 0.5 (the slots 0.45, the outline 0.5). That
is on purpose more than the library's 0.2 for this bit in aluminium. The wing blades, cut in the same 2.0 6061 with the
same 0.5 laps (`wing_blades/blades_nc.py`), ran fine on 2026-12-09, and Kai wants cutting aggressive. The one
exception is the outline's last 0.5: it goes 0.25 a lap, because there the part is coming loose and only the tape
holds it. That is how `blades_nc.py` and `led_backs_nc.py` free their parts too.

**The countersinks.** The tip at depth z runs a circle of radius 3.25 + z − 0.05 (3.25 is the countersink's top
radius, 0.05 the tip's flat). So the cone of the bit lies on the cone of the countersink. The last circle (tip at 1.55)
reaches the bottom; the circles above it cut the rim. T3's flutes are 1.54 long: 6.5 across is the widest countersink
it cuts without its shank touching the rim.

## Checks (`check_strap_cross_v2.json`)

The program is cut, move by move, into a 0.1 mm height map of the blank with `hardware/cnc/block1/nc_sim.py`, then
compared with the part.

| check | result |
| --- | --- |
| overcut into the flat of the part | 0.000 |
| cut through in every slot, both holes, and right round the outline | yes |
| countersinks against the design | within 0.06 (what a 0.1 grid reads on a 45° cone); rim Ø6.51 as cut |
| T3's shank against metal | never |
| rapids that cut | none |
| the same with the zero 0.5 low | no rapid cuts |
| what is left on the tape | 2 pieces: the part (2183 mm²) and one frame (1402 mm²) that reaches all four edges. Narrowest web of the frame 1.5 |
| clamp zones | the cutter's edge stays 2.3 or more from X 0–11 and X 53–64, Y 50–74 |
| travel | the bit's centre stays within X 3.01 to 60.99, Y 3.01 to 70.99; its edge within 1.42 to 62.58 and 1.42 to 72.58, inside the blank (`holes_nc.write_program` also checks the travel) |

## Which 2.0 offcut

None of the recorded offcuts takes it. The program needs 64 × 74. (The least it could ever be cut from is about
62.2 × 72.2, every cut 0.5 inside, but then the waste frame is only 0.5 wide and no clamp fits: 64 × 74 was chosen
instead.)

| offcut (X × Y) | what is on it | fits? |
| --- | --- | --- |
| 50 × 88 | strap cross v1 (`led_backs/nc/offcuts/offcut_50x88_cross.cnc`) | no: 50 is narrower than 64 |
| 55 × 105 | LED backs and a ring, up to Y 91 | no: too narrow |
| 45 × 70 | one ring | no: too narrow |
| 24 × 85 | two rings | no |
| 90 × 50 | three rings, at the left (to X 52.5) | no: 50 is less than 64, either way round |
| 88.6 × 180 | the left cam plates, cuts to X 47.7, Y 127.7 | no: the strip at X 51+ is 37.6 wide, the end past Y 131 is 49 deep |
| 160 × 70 | the right cam plates, cuts to X 127.6, Y 47.7 | no: the spare L is 32 and 22 wide |
| 88.8 × 180 | spare, unless the left cams were cut from it rather than the 88.6 | **yes**, anywhere on it |

So it goes on the 88.8 × 180 spare if that is still whole, or on any fresh 2.0 plate.

## On a 60 wide strip (2026-12-11)

Kai, 2026-12-11: "Is there any way to fit the strap cross on stock that's only has a width of 60 mil?" Yes, without
changing the part. **Program: `nc/strap_cross_v2_strip60_T3_T1.cnc`**, strip **60 × 87 × 2.0** (the shortest that
works), long side along Y, the part centred across the 60. Same cuts and order as the 64 × 74 program, moved onto the
strip, plus one short pass on each long edge beside the lobe before the outline. About 7.4 min plus 2 tool changes.
Checks: `check_strap_cross_v2_strip60.json`.

![the strip simulation](sim_strap_cross_v2_strip60.png)

**Why it fits.** The part is 54.5 wide only across the eye lobe at the bottom. The bar above it is 42 wide and the
upright 31. On a 60 strip the lobe is 2.75 from each long edge, but the outline channel is 3.3 wide. So beside the lobe
the channel runs out through both long edges, and the waste ends as two pieces instead of one frame: the **frame**
round the upright and bar, and the **front end** below the lobe. Each one has its own clamp.

```
      X0                              X60
Y87   +------+------------------+------+  back corners: X 0-8 and X 52-60, Y 62.75-87
      |CLAMP |                  |CLAMP |
      |      |     upright      |      |
Y63   +------+                  +------+
      |              bar               |  the frame: one piece, held by both back clamps
Y35   |- - - - - - - - - - - - - - - - |  keep both long edges clear from Y 12 to Y 35:
      |  edge pass on each long edge,  |  no fence, no L bracket leg, no clamp
      |  Y 16.5-31 (the cutter 1.59    |  (the edge pass runs 1.59 outside them,
      |  outside); the channel runs    |   the channel 0.58)
      |  out through both, Y 18.7-29.1 |
Y12   |- - - - - - - - - - - - - - - - |
Y11   |. . . . . . . . . . . . . . . . |  (clamp edge; the front end is one piece up to the channel)
      |  CLAMP across the front end    |  front end: Y 0-11, one clamp (a bar across, or one per corner)
Y0    +--------------------------------+  XY0 = front-left corner
```

- **Zero:** XY0 at the strip's front-left corner (X0 on the left long edge), Z0 on top, the head side. Same Z0 warning
  as above: touch it carefully for the countersinks.
- **Clamps:** tape under the whole strip, plus three clamps: X 0–8 and X 52–60 at Y 62.75–87 (the back corners,
  beside the upright), and one across the front end, X 0–60 at Y 0–11. Keep the toes inside those zones. The cutter's
  edge stays 3.3 from all three as drawn, and at least 2.3 in every case in the table below (2.0 is the rule). The
  zones were 9 wide and 12 deep at first; they were cut back after the review so the 2.0 rule still holds with the
  zero 1.0 out (the frame beside the upright is 11.2 wide, so 8 is still a full clamp).
- **The edge pass.** Before the outline, the cutter runs once along each long edge beside the lobe with its centre on
  the edge, Y 16.5 to 31, at the outline's depths (0.5, 1.0, 1.5, then 1.75, 2.0, 2.15), each level a ramp down one
  way and a climb lap back, F500. It is there because of a zero or a strip width that is off. Without it the channel
  only passes 0.575 outside the edge: a strip edge 0.6 to 0.9 further out than drawn (a 60.7 strip, or the X zero 0.7
  out) would leave a foil of waste 0 to 0.3 thick, 2 mm tall and 11.7 long standing between the channel and the edge,
  which could tear loose during the last laps and be re-cut (found in review, confirmed in simulation). The pass
  clears everything within 1.59 of each edge there, so no wall can stand for a strip edge up to 1.59 out, and it
  stays 1.16 from the part. Its Y span is where the channel's outer edge comes within 1.0 of a long edge, rounded out
  to 0.5. It costs about 0.8 min.
- **Keep the long edges clear from Y 12 to Y 35.** The edge pass puts the cutter 1.59 outside each long edge over
  Y 14.9 to 32.6, and the channel runs out through the edges over Y 18.7 to 29.1 (0.575 outside on the roughing laps,
  0.425 on the finishing lap). The simulation of the posted file reads the same (1.587, Y 14.91 to 32.59). The 2 mm
  either side is spare for a zero that is off: every case below stays inside Y 12–35.
- **Points on the waste.** The old 23° feathers where the channel crossed the edge are gone: the pass's round ends
  meet the long edge square, and meet the channel in a blunt corner. The thinnest bit of waste left beside the edges
  (under 0.5 thick) is 0.36 long, at that corner (X 1.6, Y 16.1 as drawn), 3.25 from the part, in every good case.
  The strip comes apart into its final three pieces during the last freeing lap (to 2.15), and nothing after that
  takes any metal from either waste piece (0 cells, simulated section by section).
- **Bottom strip length:** 11 of clamp, then the edge pass's round end (to Y 14.9) and the channel below the lobe:
  the part's origin is 42.0 above the front end. Above the part, 4.75 as on the 64 × 74, so the frame stays joined over
  the upright by a 1.4 web. 42 + 40 + 4.75 = 86.75, rounded up to 87. A longer strip is fine (`--stock 60 L`): the
  extra goes at the back. Only a 60 width is accepted: the tolerances, clamps and edge pass are worked out for it.

**How far off the zero or the strip can be.** The posted file simulated on the strip as it might really be. "Thin
waste" is the longest bit of waste under 0.5 thick beside the long edges; over 1.0 fails.

| case | part to the strip edge | cutter to nearest clamp | waste | thin waste | verdict |
| --- | --- | --- | --- | --- | --- |
| 60 strip, zero right | 2.75 | 3.3 | 2 pieces, both clamped | 0.36 | good |
| 59.5 / 59.0 strip, zeroed on its left edge | 2.25 / 1.75 | 2.8 / 2.3 | 2 pieces | 0.36 | good |
| 60.5 / 60.7 / 61.0 strip, zeroed on its left edge | 2.75 | 3.3 | 2 pieces | 0.36 | good |
| X zero 0.5 out (either way) | 2.25 | 2.8 | 2 pieces | 0.36 | good |
| X zero 0.7 out (either way) | 2.05 | 2.6 | 2 pieces | 0.36 | good |
| X zero 1.0 out (either way) | 1.75 | 2.3 | 2 pieces | 0.36 | good |
| Y zero 0.5 out (either way) | 2.75 | 2.8 | 2 pieces | 0.36 | good |
| 59.5 strip and X zero 0.5 toward its narrow side | 1.75 | 2.3 | 2 pieces | 0.36 | good |
| 60.5 strip and X zero 0.5 toward its wide side | 2.25 | 2.8 | 2 pieces | 0.36 | good |
| 62.0 strip | 2.75 | 3.3 | 1 piece | 15.6 | spoiled: a 0.4 wall stands along the edge |
| X zero 2.5 out | 0.25 | 0.8 | 1 piece | 0.45 | spoiled: the cutter 0.8 from a back clamp zone |
| 56 strip | -1.25 | 0.0 | | | spoiled: the lobe runs off the strip |

So: a strip 59.0 to 61.0 wide, zeroed on its left edge, with the X zero within 1.0; or any mix, as long as each long
edge ends up within 1.0 of where the program puts it. A strip edge 1.6 to 2.1 further out leaves a thin wall standing
along it; past 2.75 in, the lobe runs off the strip. In every good case: no overcut, through all round, no rapid in
metal, the part free, nothing loose that is not under a clamp, the clamps 2.0 or more clear.

**Checks** (`check_strap_cross_v2_strip60.json`, the same height-map simulation of the posted file): overcut 0.000;
through in every slot, both holes and right round the outline; countersinks within 0.06 of the design; T3's shank
never meets metal; no rapid cuts, nor with the Z0 0.5 low; 3 pieces at the end: the part, the frame (both back clamps)
and the front end (the front clamp). Not test-cut: the open channel, the edge pass and the two waste pieces are
checked only in simulation.

**Which strip.** None of the recorded offcuts has a free 60 × 87 either (see the table above): the 88.8 × 180 spare,
or any fresh 2.0 plate cut to 60 wide.

```bash
~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py --stock 60       # or --stock 60 L for a longer strip
```

The generator change left the 64 × 74 program, its check json and its picture byte-identical. The files from before
the strip option are in `superseded/before_strip60_2026-12-11/`; the first strip version (no edge pass, 9 × 12 clamp
zones) is in `superseded/before_edge_pass_2026-12-11/`.

## Screws

For the second fishing eye: 2 × M3 countersunk (ISO 10642), the eye's foot thickness + 5.4 long (M3 × 8 for a foot up
to 2.6, M3 × 10 up to 4.6), 2 × M3 nuts, 2 × M3 washers under the nuts. The heads go in from the head side.

## Not done

- Nothing has been run or sent to the mill. On hold until Kai has looked at the CAD (top of this file).
- The 60 wide strip program is on the same hold. It was not test-cut: the open channel beside the lobe and the two
  waste pieces are checked only in the simulation.
- The eye was never measured: its holes are drawn at the recorded 42.5 pitch. Measure them before cutting.

## Changes after the review (2026-12-11)

- The blank went from 56 × 66 to 64 × 74. On 56 × 66 the part sat only 0.75 from each edge, so the outline's channel
  ran out through the edges: two strips of waste (about 11 × 51 each) came loose beside the upright during the last
  freeing lap, and the script wrongly said the waste stayed a frame. It also left no room for a clamp, and on a plate
  the cuts reached 2.6 past the stated patch. Now the script counts the pieces left after the job and checks the clamp
  zones, and refuses if the waste does not stay one frame.
- T3 now goes into each countersink on a helix instead of a straight 0.2 plunge.
- The outline now roughs 0.5 a lap to 1.5 (it was 0.25 a lap from 1.0): one depth rule for the job, about 0.4 min
  less.
- The header now says to touch Z0 carefully (countersink depth) and that the program is on hold for Kai's look.
- The old program and files are in `superseded/review_2026-12-11/`.

```bash
~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py
```
