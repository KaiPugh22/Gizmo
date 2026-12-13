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

## Screws

For the second fishing eye: 2 × M3 countersunk (ISO 10642), the eye's foot thickness + 5.4 long (M3 × 8 for a foot up
to 2.6, M3 × 10 up to 4.6), 2 × M3 nuts, 2 × M3 washers under the nuts. The heads go in from the head side.

## Not done

- Nothing has been run or sent to the mill. On hold until Kai has looked at the CAD (top of this file).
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
