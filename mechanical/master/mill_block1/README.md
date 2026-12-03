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

Oak **151.7 × 180 × 21.5**. Kai, 2026-12-03, new stock: "151.7 is the exact width ... roughly the same on the
y-axis ... thickness is about the same, 21.5". The first block was 152.5 × 220, sawn to 180. Grain along
the 180. **Length: anything from about 178.5 to 185.5 works.** The parts and their rings reach 178.3 from
the front edge. The facing reaches 185.8, and it must cover the whole top, since the faced top goes down on
the tape after the flip. So a block still near 220 long has to be sawn to about 180 first.

![layout](layout.png)

## The two programs

| Program | Block | Zero | Bits, in order | Time |
|---|---|---|---|---|
| `nc/block1_TOP.cnc` | as it comes, on tape, L bracket on the front and left edges, clamp on the right | front-left corner, Z on the top | T20, T12, T9 | 3 h 45 by Fusion's times, up to 5 h 30 counting every move at its programmed feed |
| `nc/block1_BOTTOM.cnc` | **turned over left to right like a page**, fresh tape under the whole face, pushed back into the bracket (the front edge stays at the front) | front-left corner again, Z on the new top | T20, T12, T5, T3, T2, T20 | 2 h by Fusion's times, up to 3 h the same way |

The controller stops at every tool change for the swap and measures the new bit itself.

**Top side:** faces 0.5 off the top with passes that **run along Y, past the front and back edges**
(and past the left and right edges too: figures under "Holding"), cuts a ring round each part 12 deep, roughs and finishes the parts' backs, then
drills the pilot holes that open on the back. The eye's bore is pocketed straight after the facing (below).

**Bottom side:** first pockets the eye's bore from below to meet the top side's pocket, then thins the block over the parts' faces and roughs and finishes them; drills the pilot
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

The parts sit **9.6 mm in from the front edge and about 9.25 from the left and right**, and the ring round them is 4 mm, so
below 4 mm deep the cutter keeps **at least 1.97 mm of wood** (2.2 at the front) between itself and those edges, on both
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

## Block width

The parts were nested, and Fusion's toolpaths made, on the first block, 152.5 wide. For the 151.7 block,
`block1_parts.py` keeps that nest and moves it 0.25 to the left (`NEST_W`, `SHIFT_X`), so the cut keeps
the same wood to the left and right edges (1.97 and 1.98). Every part moves by the same amount, so
Fusion's moves only need shifting in X: `holes_nc.py` moves the top side's by -0.25, and the bottom
side's, which are mirrored about the block's width, by -0.55 (0.8 narrower, less the 0.25). The star
chart, the pilot holes, the countersinks and the eye's bore are written from the layout, so they follow
it. The Fusion document is still the 152.5 one; `layout.png` too (0.25 is not visible at its scale).
Checked: the shifted cuts match the old ones cell for cell, and `nc_sim.py` gives the same results. The
152.5 files are in `superseded/w152_5/`.

## The eye's bore

Kai, 2026-12-03: "just create like a single operation new file with just like the pocketing of that
eye on the top side". Fusion's ops treat the front's 48 mm bore as outside the part. They cut a ring
round its edge from both sides and never touch the middle, so the two programs alone free a 37 mm
plug, 21 mm tall (1456 mm²). That plug is held only by the tape, mid-way through the bottom side.
Then: "Can you just put it in the main setup?" `eye_pocket.py` writes one pocket per side, and
`holes_nc.py` puts them into the two programs. Both use T20 in concentric climb circles from a helix in
the middle, centre 51.80 / 40.95 on the 151.7 block, tool centre out to r 22.26 (0.25 left on the bore's wall):

- **Top side, section "1b Eye bore"**, straight after the facing: 17 deep in three 5.67 levels.
- **Bottom side, section "0 Eye bore"**, first, before any ring cut: 5 deep, which meets the top
  pocket 0.5 over its floor. Without it, a 4.5 mm disc would be left at the bore's bottom, and the
  ring cuts would free it.

About 5 minutes on the top side and 2 on the bottom. Checked in `nc_sim.py` (unchanged results: no
gouges beyond the 0.17 at the 1.0 holes, no rapids into wood, every part free and on the tape), and
by a connectivity check of what is left: no loose waste anywhere (the plug was the only piece), the
bore clear through inside r 22. The separate eye programs from earlier the same day are in
`superseded/before_eye_bore/`.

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
