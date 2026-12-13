# Strap cross version 2 in 2.0 6061 (2026-12-11)

Kai, 2026-12-11: "add it to master and make sure that it's all good. It's like on a 2mm plate is the strap ... the
cross thing for the strap", and "maybe there should be at least room for another eye on the cross part, where the
strap intercepts ... so that I can feed the wires for the pendant through that eye". Also: "prepare all of the cam,
get it all ready".

**Reading.** The part is `hardware/cad/straps/strap_cross_v2.step`: version 1's cross with a lobe below the elastic
for a second fishing eye, two M3 holes countersunk on the head side (design, checks and placement:
`hardware/cad/straps/README.md`, "Version 2"). This folder makes it: one setup, head side up, so the chamfer bit cuts
the countersinks in the same setup as everything else.

![the simulation](sim_strap_cross_v2.png)

**Program: `nc/strap_cross_v2_blank56x66_T3_T1.cnc`.** About 7.0 min plus 2 tool changes (Carvera's own figure will be
longer).

- **Blank:** 56 × 66 × 2.0, the smallest that holds the part (54.5 × 64.5) with 0.75 all round. Long side along Y.
- **Zero:** XY0 at the blank's front-left corner, Z0 on top. The top is the **head side**.
- **Holding:** tape under the whole blank. The cutter's edge runs up to 2.6 past the blank's edges into the tape (as on the
  version 1 offcut). On a bigger plate, set XY0 at the corner of a clean 56 × 66 patch and clamp 6 mm or more outside
  it. No tabs: the outline is cut last and the part comes free onto the tape.
- **Order:**
  1. **T3, the 90° chamfer bit:** each countersink as 8 climb circles, the tip stepping down 0.2 a circle to 1.55, at
     F600, 12000 rpm (the library's aluminium chamfer preset). The countersinks come first, while the hole is still
     solid: the tip's last circle runs inside where the hole will be.
  2. **T1, the 3.175 single flute:** the two Ø3.4 holes, bored on a helix (r 0.11, 0.1 a turn, F300); the four slots,
     nearest first, each a ramp round its loop to 2.15 deep in 5 laps at F500, then one climb lap at F1200; then the
     **outline last**: roughed to 1.0, stepped down 0.25 a lap to free it, then one finishing lap at F1200,
     10000 rpm. Every cut goes 0.15 into the tape.
- **After:** deburr every edge, especially the head side: it sits on the head.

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
| travel | the bit's centre stays within X −0.99 to 56.99, Y −0.99 to 66.99 (`holes_nc.write_program` refuses a file that goes further than 2.5 past in X, 4.5 in Y) |

## Which 2.0 offcut

None of the recorded offcuts takes it. It needs 55.5 × 65.5 at the least (56 × 66 as programmed).

| offcut (X × Y) | what is on it | fits? |
| --- | --- | --- |
| 50 × 88 | strap cross v1 (`led_backs/nc/offcuts/offcut_50x88_cross.cnc`) | no: 50 is narrower than 55.5 |
| 55 × 105 | LED backs and a ring, up to Y 91 | no: 14 left at the top |
| 45 × 70 | one ring | no: too narrow |
| 24 × 85 | two rings | no |
| 90 × 50 | three rings, at the left (to X 52.5) | no: 50 is less than 65.5, either way round |
| 88.6 × 180 | the left cam plates, cuts to X 47.7, Y 127.7 | no: the strip at X 51+ is 37.6 wide, the end past Y 131 is 49 deep |
| 160 × 70 | the right cam plates, cuts to X 127.6, Y 47.7 | no: the spare L is 32 and 22 wide |
| 88.8 × 180 | spare, unless the left cams were cut from it rather than the 88.6 | **yes**, anywhere on it |

So it goes on the 88.8 × 180 spare if that is still whole, or on any fresh 2.0 plate.

## Screws

For the second fishing eye: 2 × M3 countersunk (ISO 10642), the eye's foot thickness + 5.4 long (M3 × 8 for a foot up
to 2.6, M3 × 10 up to 4.6), 2 × M3 nuts, 2 × M3 washers under the nuts. The heads go in from the head side.

## Not done

- Nothing has been run or sent to the mill.
- The eye was never measured: its holes are drawn at the recorded 42.5 pitch. Measure them before cutting.

```bash
~/.local/share/crown-cad/bin/python -I -B strap_cross_v2_nc.py
```
