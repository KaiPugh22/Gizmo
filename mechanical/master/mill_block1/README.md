# Block 1: the wooden crown parts on one oak block (Makera Z1)

Kai, 2026-12-02: "dont worry about the pendant its already cut just do everything else", "Yes,
toolpaths", "the covers dont have engravings though", then: "just have a top side and a bottom side",
"are you using the compression bits", "do the countersinks around the bolt holes", "the PCB bits ...
use them as drill bits ... for at least some kind of pilot hole", "don't have tabs. I'll tape it down",
"does the facing pass ... go, especially in the y direction, slightly over".

**On the block:** the eye's wooden front, the four band covers (plate1 R/L, plate2 R/L, with the star
chart), and both hub covers. **Not on it:** the pendant (already cut), the four LED covers (below), the
keystone and short-band covers (not in the current build), the aluminium arms, the beads.

**Status:** two programs, checked in a height-map simulation (`nc_sim.py`) and by two independent
checkers; not cut, not run through Fusion's own stock simulation. The Fusion document is new and
**unsaved**.

## The block

Oak **152.5 × 180 × 21.5**: Kai's 152.5 × 220, sawn to 180. Grain along the 180. The parts need 177.8.

![layout](layout.png)

## The two programs

| Program | Block | Zero | Bits, in order | Time |
|---|---|---|---|---|
| `nc/block1_TOP.cnc` | as it comes, on tape, L bracket on the front and left edges, clamp on the right | front-left corner, Z on the top | T20, T12, T9 | 3 h 45 by Fusion's times, up to 5 h 30 counting every move at its programmed feed |
| `nc/block1_BOTTOM.cnc` | **turned over left to right like a page**, fresh tape under the whole face, pushed back into the bracket (the front edge stays at the front) | front-left corner again, Z on the new top | T20, T12, T5, T3, T2, T20 | 2 h by Fusion's times, up to 3 h the same way |

The controller stops at every tool change for the swap and measures the new bit itself.

**Top side:** faces 0.5 off the top with passes that **run along Y, past the front and back edges**
(and past the left and right edges too: figures under "Holding"), cuts a ring round each part 12 deep, roughs and finishes the parts' backs, then
drills the pilot holes that open on the back.

**Bottom side:** thins the block over the parts' faces and roughs and finishes them; drills the pilot
holes that open on the face; cuts the **countersinks**; cuts the **star chart** into the four band
covers; then, last, cuts round every part's edge down to 17, which meets the top side's ring and frees
the parts **with no tabs**: the tape holds them.

Pictures of every cutting move, one colour per bit: `program_TOP.png`, `program_BOTTOM.png` (the star
chart in red, the countersinks in orange) and `program_BOTTOM_covers.png`.

## Bits

- **T20, the compression bit**, does all the shaping (Kai, 2026-12-02). Roughing uses the library's
  "Hardwood - adaptive, deep" preset (10 mm steps), and the wall finishing steps 5 mm, since the bit
  wants no pass shallower than 5.
- **Pilot holes** with the PCB corn-cob bits used as drills, 0.5 mm pecks at **F60**: T12 (3.0) for
  the 3.2 to 3.6 holes, T9 (2.0) for the front's 2.1 holes, T5 (1.0) for the four 1.0 holes in the
  band covers (the same size as the hole, so those are final). Each hole is drilled from whichever side
  it opens on, to its own floor, no deeper than the bit's flutes allow; a hole open on both sides is
  drilled from both. Every hole of 3.6 or less is drilled. The covers' 1.0 holes are slightly tilted, so
  the upright bit goes up to 0.17 past their sloped floor on one side, inside the hole.
- **Countersinks**, all six (plate1 four, plate2 two): T3, 90°, three circles stepped down to 1.45,
  6.3 across at the face. T20 has already cut most of plate1's; their cones lean with the curved face,
  so up to 0.35 is left on one side of each plate1 cone (ease by hand if a head sits proud). plate2's
  are exact.
- **The star chart**, T2, written by `engrave_block1.py` from `../../engravings/band_stars_strokes.json`
  (each stroke's floor points mapped onto the placed cover, the tip on them with the bit upright).
  The parts in Fusion are the plain covers, so **Fusion's view does not show the engraving: it is the
  T2 section of the bottom program**. The simulation measures what T2 takes off: 95 mm² on each
  plate1, 65 on each plate2, median depth 0.30 to 0.35, deepest 0.70.

## Why the parts sit flush with the top

Every part's back is at the same height, 0.5 under the block's top, and only a ring is cut round
each part, so the faced top stays one flat face. Turned over, all of it lies on the tape, every part's
back included, so nothing is loose when the last pass frees it. The LED covers could not come: flush
at the top, their faces sit 12 mm down on the bottom side and their features reach 19.5, past the 17
the bit can go (20 mm stick-out, 2 mm clear under the collet). They are stand-ins anyway.

## Holding

The parts sit **9.6 mm in from the front, left and right edges**, and the ring round them is 4 mm, so
below 4 mm deep the cutter keeps **at least 2.2 mm of wood** between itself and those edges, on both
sides: the bracket and the clamp are safe if they sit at least 4 mm below the top, as for the pendant,
and a hand-set zero can be a couple of millimetres out. The back edge has no fixture; the ring round
plate1 reaches it (a 0.5 mm web is left there).

**Y travel:** see the facing figures in `nc_sim.json` (`xy_range_prog1`); the block's front edge must sit
close to the machine's Y zero, since the facing needs about 192 mm of the 200 (the 198 mm block tripped
the Y soft limit on 2026-11-26).

**The four band covers' backs are curved.** After the turn-over they touch the tape only along a ridge
(about 1.3 mm² within 0.1 mm of the face), unlike the front and the hub covers. Kai, 2026-12-03: "Cut
free, I'll tape": the last pass cuts them fully free and he tapes or supports them himself.

## Limits

- **Deepest cut 17.0 from either side** (`INSIDE_MAX`).
- **No rapid meets wood, and no plunge is fast or deep.** `holes_nc.py` cuts each joined program into a
  plain block as it runs and reads the highest wood under the whole bit before every move down. Any
  move that would go more than 0.5 mm into wood, or a rapid that would stop within 0.5 mm of it (a
  re-measured bit may be that far out), becomes a rapid to 0.5 over the wood and then 1 mm pecks at
  F250, lifting back between pecks (470 on the top side, 193 on the bottom; the deepest is 8.9 mm, where
  Fusion starts a finishing pass on the web between two rings). Steep moves down that are not quite
  vertical (most in the top side's floor finishing) and go more than 0.5 mm into wood keep their path
  but run at F250 (474 top, 26 bottom). No rapid carries a feed word. Running the same check on the
  output finds nothing left.
- **Finishing passes that slot.** In a few places (the front's back near Y 104) a wall-finishing pass
  runs full width up to 2.9 mm deep at F940, because roughing left the floor there. That is within the
  library's "slot & profile" preset for this bit, but it is the loudest part of the job.
- **Left for hand work**: inside corners and anything narrower than 3.2 (the hub covers' crescent and
  star, a groove about 1 mm wide along one edge of each band cover's face, narrow reliefs on the
  front's back), and the pilot holes opened to size. `nc_sim.json` lists every place more than 0.5 mm
  is left.

## Checking the programs

`nc_sim.py` cuts both programs into a 0.1 mm height map of the block from both sides, with each bit's
real profile (flat or V), and compares the result with the parts: gouges (a cell is a gouge only if
the cut goes below every part surface within 0.2 mm, because a tool that only touches a wall clips the
grid cells on its edge), rapids that would meet wood, wood left, every part cut free, every part's
back on the tape, the deepest cut, the cutter past the block's edges, and what the star chart takes
off. Last run: no gouges (0.08 at the 1.0 holes is the grid), no rapids into wood, every part free,
every back on the tape, 17.0 deep at most, nothing past the front, left or right edges.

## Run order

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/block1_parts.py
```

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/engrave_block1.py
```

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/holes.py
```

then `fusion_block1.py` through the Fusion MCP, one stage per call: `new`, `setups`, `ops('1')`,
`ops('2')`, generate, and post into `nc/parts/`: `post(S1, parts)`,
`post(S2, parts, 'block1_2_turned', [1, 2, 3, 4])`, `post(S2, parts, 'block1_4_edges_free', [5, 6])`;
then join and check:

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/holes_nc.py
```

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/nc_sim.py
```

```bash
~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/plot_programs.py
```

The hub covers and the front come from the saved master (v11), exported as STEP; the band covers from
`headband.py`'s `wood_cover_parts()` (the blanks; the star chart is the T2 section). Earlier versions
(four programs, T1, centred parts, an 8 mm frame) are in `superseded/`.
