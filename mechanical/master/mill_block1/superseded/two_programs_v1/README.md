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
| `nc/block1_TOP.cnc` | as it comes, on tape, L bracket on the front and left edges, clamp on the right | front-left corner, Z on the top | T20, T12, T9 | about 3 h 45 |
| `nc/block1_BOTTOM.cnc` | **turned over left to right like a page**, fresh tape under the whole face, pushed back into the bracket (the front edge stays at the front) | front-left corner again, Z on the new top | T20, T12, T5, T3, T2, T20 | about 2 h 05 |

The controller stops at every tool change for the swap and measures the new bit itself.

**Top side:** faces 0.5 off the top, **running 2.5 mm past every edge, Y included** (the cutter's edge
reaches 4.1 past), cuts a ring round each part 12 deep, roughs and finishes the parts' backs, then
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
  the 3.2 to 3.6 holes, T9 (2.0) for the front's 2.1 holes, T5 (1.0) for plate2's 1.0 holes. Each hole
  is drilled from whichever side it opens on, to its own floor, no deeper than the bit's flutes allow;
  a hole open on both sides is drilled from both. Five holes open on neither side (in the front and
  plate1's two 1.0 holes) are left; `holes_nc.json` lists them.
- **Countersinks**, all six (plate1 four, plate2 two): T3, 90°, three circles stepped down to 1.45 so
  the cone is 6.4 across at the face.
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

The parts sit **9.6 mm in from the front, left and right edges**, so no cut below the facing comes
past those edges: the bracket and the clamp are safe if they sit at least 4 mm below the top, as for
the pendant. The back edge has no fixture; the ring may run up to 2 mm past it.

**Y travel:** the facing needs 180 + 2 × 4.1 = 188.2 mm of Y, so the block's front edge must sit within
about 11 mm of the machine's Y zero (the 198 mm block tripped the Y soft limit on 2026-11-26).

## Limits

- **Deepest cut 17.0 from either side** (`INSIDE_MAX`).
- **Two feed plunges** on the bottom side (T20, at F300) go into 2.4 and 3.3 mm of wood: Fusion had
  them as rapids, and `holes_nc.py` turns any rapid that would meet wood into a feed move.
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
