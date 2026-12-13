# BC-EYE pendant case — prototype 1

A printed case for the 2.9 inch four-colour e-ink module, worn on the chest on
a cord that doubles as the cable back up to the crown. Built from Kai's sketch
of 2026-11-24: a rounded slab, a window with its corners cut at 45°, a band
line under the top, a pill at the bottom, and two wire bundles leaving the top
through beads.

![the face](preview-front.svg)
![shell, module, back plate](preview-iso.svg)

| | |
| --- | --- |
| Outside | 42.3 × 105.0 × 10.0 mm |
| Window | 29.9 × 67.7 mm, 6 mm corner cuts |
| Parts | `pendant_front`, `pendant_back`, `pendant_bead` ×2 |
| Fasteners | 4 × M2 × 6 socket cap (ISO 4762 / DIN 912) + 4 × M2 hex nut (DIN 934) |
| Material | PLA. Nothing here is a spring — see the project's PETG rule |

## The module, and how far to trust these numbers

> **The dimensions in `pendant.py` are provisional. Measure the real module
> before printing anything you intend to keep.**

The netlist and firmware had the module's *electrical* identity but nothing
mechanical at all — no outline, no hole pattern, no thickness. What is in
`pendant.py` came from two places that agree with each other, which is not the
same as being right.

**What it is.** A WeAct Studio-style 2.9 inch module: 128 × 296, four colour,
JD7966x controller, sold as "SSD1680Z", panel on an FPC-7519 flex that folds
under the board. Eight-pin header silkscreened `GND VCC SCL SDA RES DC CS
BUSY` — note that is *not* the `J5` order in `hardware/electronics/netlist.txt`, which runs
`VCC GND DIN CLK CS DC RST BUSY`. Four mounting holes, one per corner.
Published board size for that module is **91.8 × 37.5 mm**.

**How the photo was used.** The bench photograph was taken at a steep angle —
the near end of the module images about 25% larger than the far end — so
nothing could be scaled off it directly. The firmware's own test pattern
solved it: `software/firmware/crown_test/src/main.cpp` draws
`drawRect(0, 0, width(), height())` under `setRotation(1)`, so the outer
rectangle on screen *is* the active area, 296 × 128 pixels of known pitch. Its
four corners were found by fitting lines to the thin dark runs, and the
homography through them rectifies the photograph into millimetres.

Measured in that frame, the board came out 35.3 × 87.7 mm — about 5.5% under
the published figure, consistently on both axes. The 2.54 mm header pitch,
measured in the same rectified frame, came out 2.40 mm: the same 5.75% short.
Two independent features missing by the same proportion means the *scale* is
wrong, not the shape, and the most likely cause is that the panel's active area
is not quite the 66.896 × 29.056 mm that the generic 2.9 inch datasheets give.
Correcting by the header pitch puts the board at **37.3 × 92.7 mm**, within 1%
of the published 37.5 × 91.8. That agreement is why those numbers are in the
file — but it is corroboration between two uncertain sources, not a
measurement.

**The five numbers worth a caliper**, in rough order of how much damage a wrong
one does:

1. `PCB_L`, `PCB_W` — board outline.
2. `MHOLE_INSET`, `MHOLE_D` — hole centres in from each edge, and their
   diameter. These locate the module; everything else is clearance.
3. `PCB_T` + `GLASS_T` — total stack, and whether the glass stands proud.
4. `ACTIVE_FROM_TOP`, `GLASS_FROM_TOP` — board top edge down to the top of the
   image, and to the top of the glass. These aim the window.
5. `FRONT_CLEAR` — how tall the tallest thing on the board's front face stands
   proud of it. Measured 2.0–2.5 on 2026-11-24 and set to 2.5; it is a
   component on the exposed strip, not the bent header and not the glass.

**WeAct publish an outline drawing**, found 2026-11-26:
`Hardware/WeAct-EpaperModule-2.9-4C Board Shape 外形.pdf` in
<https://github.com/WeActStudio/WeActStudio.EpaperModule>. It agrees on the
board, 91.80 × 37.50 with R1.5 corners, and disagrees on the holes: centres
86.20 × 31.90 apart, which is **2.80 mm in from each edge where this file has
2.6**, and a 3.11 mm dimension at each hole that reads as its diameter **where
this file has 2.2**. It does not dimension the glass. The drawing is titled
168 × 384, a different panel from the 128 × 296 on the bench, so it is a
pointer to what to measure, not a measurement. The same folder has a STEP model
of the board, not downloaded.

Edit them in `pendant.py`, re-run, reprint. Mirror any change into
`fusion_pendant.py`'s `PARAMS` block; `pendant.py` re-reads that block on every
run and refuses to build if the two have drifted.

## Why it is built this way

**The pocket's inner corner radius is set on its own, not derived from the
outer one.** `POCKET_R` is 1.2 mm. A rounded pocket corner cuts material
*inward*, so a pocket rounder than the board fouls the board's corners before
it seats — and revision 1 derived `POCKET_R` from `CORNER_R - WALL`, which
gave 4.2 and left a square board corner **0.89 mm proud of the arc**. That is
what stopped the screen sitting down on the first print. `check_geometry()`
now runs the worst case (a perfectly square board corner) on every build and
refuses to export if it does not fall inside the arc.

**The bolts go right through, and nothing threads into plastic.** The head
sits in a counterbore in the back, the shank passes through the standoff, the
board's own mounting hole and the boss, and lands in a hex nut trapped in the
front shell. Take it apart as often as you like.

**M2 is not a preference — it is the only size that fits.** The module's own
mounting holes are 2.2 mm, so nothing bigger passes through the board, and
there is no room beside the board for a bolt that misses it: an M3 clearance
hole is 3.4 mm against a side wall of 1.8 mm printed, 3.5 mm milled. Drilling
the board's holes out would leave about 1 mm of edge and risk its traces.

**The counterbore is deliberately deeper than the plate.** A 2 mm cap head
will not sink into a 1.5 mm plate, so the 2.2 mm counterbore carries on into
the standoff behind it, where the material is. That is what keeps the case
10.0 mm thick instead of 11.5.

**The nut pocket is 0.2 mm deeper than the nut.** That matters: it means the
*boss*, not the nut, is what the board seats against, and the nut is simply
pulled up against the roof of its pocket. The pocket opens downward onto the
PCB face, so the nut drops in from inside and the board then holds it
captive — nothing to glue, nothing to fall out.

**Above the nut there is 0.5 mm of relief.** A bolt that runs a touch long
ends in air instead of bottoming on the pocket roof and never clamping
anything. The relief stops at z 8.60, below the inner face at 8.80, so it
never shows on the front. `check_geometry()` asserts that.

**The module hangs on its own mounting holes, not in a tight pocket.** Four
the four bolts pass through the board's own corner holes, so they locate it,
and the back plate pulls up against the same four points. The perimeter pocket is 0.6 mm per side
clear and carries no load. This is the whole answer to the dimensional
uncertainty above: if `PCB_L` is 1.5 mm out, a pocket-fit case is scrap, while
this one still holds the screen square behind the window. The holes sit outside
the glass footprint at both ends, so the bosses never touch glass.

**The bezel lip stops 0.15 mm short of the glass.** The bolts clamp the *board*
between the boss shoulders and the back plate's standoffs. If the lip also
landed on the glass, a 0.2 mm error in `GLASS_T` would decide which of the two
took the load, and the loser would be a sheet of glass. The 0.15 mm is
invisible and takes glass out of the load path entirely.

**The shell's depth is set by what stands proud of the PCB face, not by the
screen.** `FRONT_CLEAR` is 2.5 mm over that face. The bezel lip then reaches
back down the extra 1.15 mm to the glass, which is why the lip is as tall as
it is: it is making up the difference, not styling.

This is worth being explicit about, because the obvious intuition is wrong
twice over. The first print fouled on parts standing proud of the **back** of
the module, and the natural fix looks like "the screen is the tallest thing on
the front, so slide the module forward and spend the gap at the back."

Sliding it forward frees nothing. The clearance is measured *from the PCB
face*, so moving the module forward carries that face forward too and the
ceiling has to follow by exactly as much.

And the screen is not the tallest thing on that face. The glass stands 1.2 mm
proud of the PCB; the tallest component on the exposed strips stands **2.0 to
2.5** (measured 2026-11-24). The bent-over header, which an earlier revision
blamed for the whole 1.25 mm, actually sits *below* those components and never
governs. `FRONT_CLEAR` is named for the face, not the header, for that reason.

So revision 2 grew where it had to: `BACK_RELIEF` 1.5 → **3.2**, total 8.6 →
**10.0**. `report_stack()` prints the whole thing on every run so this is not
re-argued from memory:

```
  1.50  back plate
  3.20  relief behind the PCB
  1.60  PCB
  2.50  over the PCB face (glass is 1.2 of it)
  1.20  front face
 10.00  total
```

The floor on `FRONT_CLEAR` is 1.35 — glass plus the lip gap — and that is only
reachable on a module whose front face carries nothing taller than its own
glass. This one does not qualify, so 1.15 mm of the stack is bought and paid
for.

**The cord exits sit high in the chamber**, just under the ceiling, in line with
where the bent pins point. The chamber runs 9 mm past the board's top edge to
give the pins somewhere to turn.

**Each exit is an open channel, not a bore.** It runs down onto the parting
plane, and the back plate closes its mouth. A bore through the middle of the
wall is a roof with nothing under it: printed face down it droops, and milled
it is a cross-drill needing a setup of its own. Opened downward it is neither
— printed it is a slot cut from the top of the part with a rounded bottom, and
milled it is one plunge of a Ø3.6 ball-nose from the same face as the pocket.
The cross-section is exactly that cutter's envelope: vertical flanks up from
the parting plane, a semicircular top on `CORD_Z`.

Each exit is counterbored from the outside, which does two jobs. The bundle
turns against a seat instead of a printed corner, and the 0.6 mm of land it
leaves around the Ø3.6 channel is what a knot or a crimped ferrule bears on. **Tie
that knot inside the chamber.** The cord is the necklace, so it carries the
pendant; with the knot in place the load runs cord → knot → case and the
header's solder joints carry nothing, which is the whole point. Without it the
pendant hangs off eight soldered wires. The land is thin but not weak — it
fails in shear across roughly 7 mm², some 270 N in PLA, against a part that
weighs about 15 g.

**Two inset panels, above and below the window**, each with a 3.5 mm border all
round, sunk 0.5 mm into the 1.2 mm face. Bare pockets — they are there to take
paint or an inlay. They replaced the groove-and-pill decoration of revision 1.

One consequence, printed: the shell prints face down, so each panel is a void
in the first 0.5 mm and its floor bridges the full 35 mm. **The sag lands on
the panel floor** — which is the surface an inlay covers — and the border,
which is the visible part, prints flat on the plate. The grooves of revision 1
existed to dodge exactly this bridge, so if a panel is left bare and the floor
looks rough, that is why. Milled, it does not arise.

The cord leaves at the top only, confirmed 2026-11-24. `BOTTOM_EXIT = True`
replaces the bottom pill with a second pair of exits mirroring the top, if that
ever changes.

## Printing

Bambu A1, 0.4 mm nozzle, PLA. No part needs support.

| Part | On the plate | Note |
| --- | --- | --- |
| `pendant_front` | front face **down** | Pocket opens upward; bosses and lip grow off the face below them; the nut pockets open downward. The two grooves bridge 1.2 mm. |
| `pendant_back` | outer face **down** | The M2 counterbores bridge Ø4. |
| `pendant_bead` | on end, bore vertical | Print two. |

The STLs are exported lying the way they print, skin on the bed, same rule as
the headband — `pendant_front` is modelled face up and turned over on export,
the other two are already right way round. `pendant.py` does that in
`on_the_bed()`; do not re-orient in the slicer.

### The sliced plate

Everything fits one A1 plate: `print/plate_1.gcode`, from
`print/pendant_pla_a1.3mf`. **43m 44s, 17.62 g, 50 layers, no support.**
Reusing the headband's flattened A1 profiles rather than keeping a second copy
— same printer, same PLA, same 0.2 mm flat process.

Run from `hardware/cad/pendant/`:

```bash
/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --load-settings "../headband/print/profiles/a1_machine.json;../headband/print/profiles/a1_process_flat.json" --load-filaments "../headband/print/profiles/a1_filament_pla.json" --arrange 1 --slice 0 --export-3mf pendant_pla_a1.3mf --outputdir "$PWD/print" stl/pendant_front.stl stl/pendant_back.stl stl/pendant_bead.stl stl/pendant_bead.stl
```

Listing `pendant_bead.stl` twice is how you get the two beads;
`--clone-objects` would have duplicated the shell and plate as well.

> **`--outputdir` must be absolute.** With a relative one the slice still runs
> and still writes `plate_1.gcode`, but the 3MF export fails with
> `Project export to print/pendant_pla_a1.3mf failed` — so a careless read of
> that run looks like a half-success and leaves a gcode with no project beside
> it.

`plate_svg.py` draws `print/plate_1.svg` — the first layer, straight out of
the gcode, coloured per object. It is the arrangement check: the slicer
refuses a plate that cannot fit, but it will happily put an object somewhere
daft, and the gcode is the only record of where things actually went. all three objects land inside the bed
(X 80–176, Y 76–180). The stray geometry down at Y = −0.5 in the raw gcode is
the A1's own prime line, not a part.

The project slices through OrcaSlicer from the shell, not BambuStudio's
headless CLI — see `hardware/cad/headband/README.md` for why, and for the
`inherits`-flattening the CLI needs.

## Machining the front shell

The milled shell is its own part, `front_shell_milled()` in `pendant.py`, drawn
for one machine: the Makera Z1 described in `~/.claude/skills/opencamlib-cam/carvera-z1/docs/handoff.md`. Its 1/8 in
collet takes nothing bigger than a 3.175 mm cutter, and the whole shell is cut
with that one cutter, a 1.5 mm one for four pilot holes, and the chamfer bit.

**It has been cut** (Kai, 2026-12-02: "its already cut"); how it came out is not recorded yet.
Before that: the toolpaths exist and the two programs are in
`nc/`, checked against the model as described below, but nothing has been run
on the machine or through Fusion's stock simulation. The first shell, in an
offcut, is the test.

![the milled shell: inside, and face](milled-shell.png)

| Step | Command or file | What it does |
| --- | --- | --- |
| 1 | `pendant.py --machinable` | writes the shell as STEP and STL, and the numbers CAM needs beside it |
| 2 | `mill_check.py` | proves the Z1's cutters can make that shape and the module fits what they leave |
| 3 | `fusion_mill.py`, through the Fusion MCP | imports the STEP into a new Fusion document and builds the two setups |
| 4 | `nc_check.py <file> --expect front` (or `back`) | reads each posted program back and proves every cut is where it was planned, and that the two sides meet |

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py --machinable
```

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/mill_check.py
```

Run all four again, in order, after any change to `pendant.py`.

| File | What it is for |
| --- | --- |
| `step/pendant_front_machinable.step`, `.json` | the shell for CAM, and its levels as numbers |
| `nc/pendant_1_front.cnc`, `pendant_2_back.cnc` | the two programs for the Z1, hardwood feeds |
| `nc/*.png` | each program's cutting moves in the shell's own plan, one panel per operation, with the block round it and a circle on the corner zero is taken from |
| `nc/old-three-setup/` | the first plan (block on tabs, a nest in scrap, the face in the nest), kept for reference; do not run it |
| `stl/pendant_back_machinable.stl` | the back plate that fits the milled shell. Printed; the standard back plate is 3.4 mm too small each way |
| `stl/pendant_front_machinable.stl` | the milled shape as a print, if a printer is to hand before an offcut is |

### How it differs from the printed shell

| | Printed | Milled |
| --- | --- | --- |
| Outside | 42.3 × 105.0 × 10.0 | 45.7 × 108.4 × 12.3 |
| Side wall | 1.8 | 3.5 |
| Front face | 1.2, and 0.7 under the panels | 3.5, and 1.5 under the panels |
| Inset panels | 0.5 deep | 2.0 deep |
| Inside corners | R1.2 | R1.7, with a dog bone at each pocket corner |
| Bezel lip | a 2 mm rim round the window | the full width of the pocket |
| Fixing | M2 × 6 through the board into a trapped nut | M2 × 6 through the board into a pilot hole in a post |
| Cord exits | a round bore with a slot under it | a flat-bottomed slot and a scallop |
| Front edge | 1.2 round | 1.2 chamfer |

The pocket, the window and where the module sits are the same in both.

**Every inside corner is R1.7** (`TOOL_R`), a little over the cutter's 1.59, so
the cutter sweeps round each corner instead of stopping in it. The first
machinable version of this file used R3.0 and assumed a 6 mm roughing cutter, a
3.6 mm ball-nose for the cord bores and a 2 mm cutter for the channel round the
lip. The Z1 cannot hold the first two.

**The dog bones stay**, one at each corner of the pocket, up to the board's
face. A square board corner sits 0.6 mm in from each wall and an R1.7 corner
would clear it by 0.14 mm; the dog bone makes that clearance a matter of
construction, not of how square the board turns out to be.

**The lip runs the full width of the pocket.** Printed, the lip is a 2 mm rim
standing 1.15 mm down from the ceiling, with a 2.4 mm channel between it and
each side wall. Milled, that channel needs its own cutter and leaves a thin rim
of short grain or thin metal. So the pocket is cut to two depths instead: to
0.15 mm above the glass right across where the glass is, and to full depth only
at the two ends, where the board's taller parts are. Nothing sits beside the
glass that needed the channel.

**Plain posts with pilot holes replace the nut traps**, for three reasons.

- By this file's own numbers a 7 mm boss does not fit beside the glass. The top
  holes are 2.9 mm from the glass's edge and the boss is 3.5 in radius, so the
  two overlap by 0.6 mm (see Known limits). A 4.6 mm post clears the glass by
  0.6.
- A nut trap is the one feature here the 3.175 mm cutter cannot make. It fits
  inside the hexagon but leaves every corner R1.6, and the nut does not go in.
- Milled material holds a thread. The pilot is drawn 1.6 mm and comes out
  1.5, the cutter's own size: in a dense hardwood let the screw cut its own
  thread and wick thin cyanoacrylate into the hole first; in aluminium open it
  to 1.6 and tap it M2. The screw is the same M2 × 6 from the back and gets
  1.9 mm of thread, which is one diameter: enough to close a case, not enough
  to lean on.

The cutter cannot get into the 0.9 mm gap between a post and the wall beside
it, so each post comes out joined to the wall by a web. The model is drawn that
way (`swept()` builds each floor as the cutter would leave it), so the solid in
the STEP file is the shape that comes off the machine.

**The face is 3.5 mm thick and the panels 2.0 mm deep.** Two things set that.
The floor under each panel stays 1.5 mm, which is what makes the face safe to
sand; at the printed shell's 1.2 and 0.5 that floor was 0.7 mm over nearly
900 mm². And 2.0 mm is deep enough to set a metal plate into a panel later
(Kai, 2026-11-26). The cost is a case 12.3 mm thick and a window whose glass
sits 4.65 mm back from the face.

**The cord exits are flat-bottomed.** The printed ones are the envelope of a
3.6 mm ball-nose; with a flat cutter the same passage is a 3.6 mm slot 4.6 deep
through the wall, and the seat on the outside is an R3 scallop 1.2 into it.

**The window's eight corners are R1.7**, which is what the cutter gives them
whether they are drawn or not. Each corner loses 0.14 mm; the aperture is
0.4 mm larger than the image all round, so no pixel is covered.

**The back plate's standoffs are trimmed to the pocket.** As drawn for printing
they are 7 mm across on a centre 3.2 mm from the wall, so they stand 0.3 mm
inside it (Known limits). The milled variant's back plate cuts them back to the
outline of its own locating rib.

### What `mill_check.py` tests

Run on 2026-11-26, against tools 1, 3 and 7 of `~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json`:

| Test | Result |
| --- | --- |
| Front, back plate, board and glass as drawn | no two overlap |
| Anything hidden from straight above and straight below | nothing |
| From behind, 3.175 mm + 1.5 mm cutters | nothing left standing; deepest floor 7.7 mm against 12 and 8.5 mm of flute |
| From the front, 3.175 mm cutter | nothing left standing; deepest floor 2.0 mm |
| Board, taken 0.3 mm bigger all round, against what the cutters leave | seats on the posts |
| Glass, taken 0.25 mm bigger all round, against the same | clear by 0.15 mm, the gap it is meant to have |
| Edge chamfer 1.2 mm | inside the 90° bit's 1.54 mm |

The fourth and fifth rows test the module against the as-cut shape, not the
drawing: the check sweeps each cutter over the part and works out how deep it
can get at every point. `--printed` runs the same sweep on the printed shell
and shows why that one is not the file to mill: it leaves the pocket's corners
and the cord bores standing.

The module it tests against is the one described by the provisional numbers at
the top of this file. It has not been measured.

### What there is to sand

| Where | Thickness | Comes to after 0.5 mm off |
| --- | --- | --- |
| Front face | 3.5 | 3.0, and the panels are still 1.5 deep |
| Floor under each inset panel | 1.5 | not touched by sanding the face |
| Over each pilot hole | 1.1 | under a panel, so not touched either |
| Side walls | 3.5 | 3.0 |
| Wall across each corner, on the diagonal | 2.4 | 1.9 |
| Wall behind each cord scallop | 2.3 | 1.8 |
| Border round each panel | 3.5 wide, 2.3 of it flat inside the chamfer | narrows as the edge is rounded |

Half a millimetre off any outside surface is safe. The corners are where the
least is: the pocket's corner and the outside's R6 leave 2.4 mm between them,
so round the corners over with the edge, not by flattening them.

**Leave the parting face alone**, the flat rim the back plate closes on. The
back plate's standoffs clamp the board against the posts at a fixed height, so
every 0.1 mm sanded off that rim becomes a 0.1 mm gap between rim and plate.

### The two programs

Oak: one piece **89.9 mm wide, sawn to 135–142 mm long, and 20.2 thick**
(Kai, 2026-11-26: the average of 20.0 to 20.3 under the calipers), cut from
both sides. The shell runs **upright**, along the block, centred across it
with 22.1 mm of wood each side; it starts 16.8 mm in from the front edge and
ends 125.2 mm in.

**Why the block must be sawn.** The Z1 moves only 200 mm in Y, and the facing
has to reach the whole top. On the block as it came, just under 200 long, the
facing ran from Y 0.8 to 198.5 from the zero and stopped with *Soft Endstop Y
was exceeded* (2026-11-26). The controller checks each move as it reads it,
a little ahead of the tool, so it stopped at the end of the move down to the
start of the first pass rather than out at the end of the block. Drawn at 142
long, program 1 needs 139.7 mm of Y travel, which leaves 60 mm of room for
where the block sits. A block shorter than 142 is fine: the facing runs off
its end into air. `nc_check.py` now tests both programs against the travel. Feeds are the library's own hardwood presets.
Times are Fusion's, at the Z1's 1200 mm/min rapids.

The first plan used a 106 mm square of tongue-and-groove with the shell corner
to corner and 1 mm to spare; this block was chosen instead for room to hold
it. `BLOCK_ANGLE` in `fusion_mill.py` still lays the shell at any angle.

| Program | Block | Zero | Holding | Bits | Time |
| --- | --- | --- | --- | --- | --- |
| `pendant_1_front.cnc` | the side that will be the pendant's front up, long way front to back, pushed into the L bracket | X and Y: the block's front-left corner. Z: the top of the block | tape, the L bracket and one side clamp, all **at least 4 mm below the block's top** | T1, then T3 | 20 min |
| `pendant_2_back.cnc` | **turned over left to right**, like a page, across the 89.9, and pushed back into the L bracket: the front edge stays at the front | X and Y: unchanged, if the bracket has not moved. Z: the new top of the block, touched again | fresh tape under the whole front, the L bracket and the side clamp | T1, then T7 | 45 min |

**1 Front.** Face 3.1 mm off the whole top, in three passes, so the front is
cut wood and flat; the two inset panels, 2.0 deep; then a V along where the
edge will be, which becomes the 1.2 mm chamfer when program 2 cuts the outline
up to it.

- **Why 3.1 mm and not a skim.** The bits are held by their collars and stick
  out a fixed 20 mm (T1, measured 2026-11-26). Facing 3.1 off the front leaves
  a 17.1 mm block, so the deepest cut on the back is 17.4 mm and the collet
  stays 2.6 mm above the uncut wood beside it. With only 0.5 off the front, the
  outline would go 20 mm down and the collet would meet the block. It also
  makes the back's thinning two passes instead of three. The facing is most
  of this program's time, since it covers the whole top.
- **No clamps on the top in this one**: the facing runs over all of it, and
  it has to. The whole of this face goes down on the bed in program 2, so any
  of it left standing where a clamp was would hold the shell's front off the
  tape. Kai holds it with tape, an L bracket on the front and left edges and
  one side clamp on the right (2026-11-26).
- **Everything touching the block must sit at least 4 mm below its top.** The
  facing runs the cutter's edge 4.4 mm past the left and right edges and
  0.8 mm past the front, 3.1 mm down; a bracket leg or clamp jaw any higher
  is cut.
- The chamfer is cut before the edge exists, so it relies on the turn-over
  landing true. The bit's point runs 0.3 mm outside the edge
  (`CHAMFER_TIP`): if program 2's outline lands up to 0.3 mm off, the chamfer
  only comes out a little wider or narrower; further off, it leaves a small
  ridge at the foot of the chamfer to sand. To sand the edge by hand instead,
  stop the program after the panels.

**Turning it over.** Left to right, across the 89.9, so the front edge, the
one zero was taken from, is still the front edge. Push it back into the L
bracket and the new front-left corner lands where the old one was, so X and Y
need no re-zeroing as long as the bracket has not moved; touch Z again on the
new top, 3.1 mm lower than before. Sand the fuzz off the faced edges first, or
it holds the block off the bracket. The program assumes the
block is exactly `BLOCK_X` across, 89.9: any difference shifts the back
against the front by the same amount, so if the block measures otherwise
where it is zeroed, set `BLOCK_X` in `fusion_mill.py` and build again. The
length does not matter to how the sides meet, since both are zeroed on the
same front edge.

**2 Back.** In order: thin the block by 6.3 mm over the shell and 5 mm round
it; rough the pocket, its two depths, the posts and the window, right
through; the cord scallops and slots; one full-height pass round the window's
edge; the outline, right through to the tape, **no tabs**, in 1.0 mm
step-downs with the last three at 0.35 mm; then, after the one bit change, the
four pilot holes.

- **Holding.** The shell lies on its front, so at breakthrough the tape has
  the flat of the front to grip: about 16 cm² once the window and panels are
  taken out, against about 10 cm² for the rim had it been cut the other way
  up. The front is also backed by the bed while the inside is hollowed out,
  instead of vibrating over the empty pocket.
- **Holding.** Nothing in this program cuts within 17 mm of the block's long
  sides or 11.8 mm of its front end, so the bracket and side clamp are well
  clear.
  The cutter rapids 5 mm above the block's top.
- Z is zeroed on the top, so the shell comes out 20.2 − 3.1 − 6.3 = 10.8 mm
  tall only if the block is 20.2 where it is cut. The through cuts go 0.3 mm
  past the front, into the tape. Where the block is 20.0, the outline goes
  0.5 into the tape and the shell's front is 0.2 thinner; where it is 20.3,
  0.2 into the tape. If it measures more than 0.2 off 20.2 over the shell's
  length, set `BLOCK_T` and build again.
- **The bits must stick out at least what the library says**: T1 20 mm (it
  goes 17.4 down), T7 16.5 mm (it goes 14.0 down), T3 11.5 mm (it goes 4.7
  down). `nc_check.py` tests each operation's depth against that, less 2 mm,
  taking the top of the block as uncut everywhere.
- Fusion warns on operation 2 that its first step-down might be too deep. It
  works from the setup's stock and does not know operation 1 has already
  thinned the block to the rim, so in the wood that first step is the normal
  3.17 mm.

The window and the pocket are cut in the same program because the window has
to line up with the screen, and the screen is located by the pocket. Only the
panels and the chamfer are on the other side, and a turn-over error shows as a
border a few tenths wider on one side of the window.

**In aluminium a 20 mm block is the wrong stock**: about three hours would go
on turning half of it into chips. These programs are for wood.

### How the programs were built, and how they are checked

`fusion_mill.py` builds everything in Fusion through its API, a stage at a
time; its header lists the stages. It always works in its own document, found
by a mark it leaves there, and touches no other. `stage('save')` saves it, and
is run only when Kai asks.

One thing in it is not obvious and must not be simplified away. **Fusion's API
does not work out which side of a line to cut.** The dialog does; the API cuts
to the left of each chain as the tool sees it, and the chain runs whichever
way its first curve happens to. The first version of these toolpaths had every
2D cut on the wrong side: the outline inside the shell, the window pass in the
face, and the two cord-exit pockets clearing the whole block except the cord
exits. Fusion reported all of them as valid. `select()` now measures each
chain's direction and turns it round when needed.

That is why `nc_check.py` exists. It reads a posted program back, with no
Fusion involved, and tests each operation against the numbers beside the STEP:

| Program | Tested |
| --- | --- |
| both | the program fits in the Z1's 200 mm of X and Y travel with at least 25 mm to spare; the shell sits inside the block, 16.8 mm from the nearest edge in the oak. Each program's moves are mapped into the shell's frame by working the turn-over out from the plan's numbers alone, not from Fusion, so every test below is also a test that the two sides line up |
| front | three operations in the planned order; the facing is 3.1 deep and covers the whole top; the panels stay inside the two panels and reach their edges; the chamfer bit's point runs 0.35 to 0.67 mm outside the edge, all the way round, 1.5 mm into the wood, inside the bit's 1.54 |
| back | seven operations in the planned order; thinning stays in the well and clears its middle; roughing stays inside the outline and goes through only inside the window; scallops and slots stay inside their own shapes and are at the cord end; the window pass is inside the window and reaches its edge; the outline pass is outside the shell by the cutter's radius, has no tabs, and its last three step-downs are 0.35; the pilots are on the four hole centres; every depth, feed, speed and tool number; and in both, every operation leaves at least 2 mm under the collet |

Both passed on 2026-11-26, the day the plan went from three setups to two at
Kai's word. A program that fails this test does not go to
the machine.

### In the master (2026-12-09)

The crown master shows this milled front and its printed back plate in place of the printed shell (Kai: "make
pendant is cnced version"): `../master/fusion_master.py`, `stage('pendantmilled', 0)` then `1`, from the two
`step/*_machinable.step` files. Re-run them after any change here.

### An oak back for the milled shell (2026-12-13)

Kai, 2026-12-13: "Can you make a machinable wood back to the pendant?" `back_plate_oak()` in `pendant.py` is that
back: the printed MACHINABLE `back_plate()` made in oak, for the shell that has been cut. Nothing that is already cut
changed: the front shell's STEP, STL and json are byte for byte as they were (regenerated in a scratch folder, the
STEP differs only in its timestamp line), and `--oak-back` writes only the three files below.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py --oak-back
```

| File | What it is |
| --- | --- |
| `step/pendant_back_oak.step` | the oak back, in the assembled frame like the other STEPs: outer face at z −1.0 |
| `step/pendant_back_oak.json` | its numbers, read by the CAM in `hardware/cnc/pendant_back_oak/` |
| `stl/pendant_back_oak.stl` | the same, outer face down |

The programs, their checks and the setup sheet are in `hardware/cnc/pendant_back_oak/` (its README). Its
`cad_check.py` is this folder's `mill_check.py` run on the oak back: nothing a 3.175 cutter (and the 2.0 for the
screw holes) cannot reach, nothing hidden from above or below, clear of the front, the board and the glass, the board
seated on all four standoffs (about 31 mm² each), the standoffs 0.15 off the front's pocket walls as drawn, the cord
slots' mouths closed by the parting face.

**What is the same as the printed back.** The outline, 45.7 × 108.4 with R6 corners, flush with the shell. The parting
plane at z 1.5 and the four standoffs, trimmed to the pocket less 0.15 a side, up to the board's back at z 4.7, so the
board is clamped against the posts at exactly the same height. The M2 holes, Ø2.4 clear, and the head seat at z 2.2.

**What changed, and why.**

- **The slab is 2.5 thick, not 1.5** (`OAK_BACK_T`). PLA is much the same every way; oak is weak across its grain,
  about 5.5 MPa in tension against some 105 along it. The plate rests on the shell's rim all round, a 38.7 × 101.4
  span, and is pressed in the middle whenever the pendant is pushed against the chest. With the grain along the pendant,
  which is how it fits the block, that press bends it across the grain. `hardware/cnc/pendant_back_oak/plate_strength.py`
  (an orthotropic plate on the rim, 20 N on a 10 mm pad, white oak's handbook constants):

  | slab | across the grain at 20 N | cracks along the grain at about | sags |
  | --- | --- | --- | --- |
  | 1.5 oak | 6.7 MPa | **16 N**, a firm thumb | 1.06 |
  | 2.0 oak | 3.8 MPa | 29 N | 0.45 |
  | **2.5 oak** | **2.4 MPa** | **46 N** | **0.23** |
  | 3.0 oak | 1.7 MPa | 66 N | 0.13 |
  | 1.5 printed PLA, for comparison | 12.6 MPa | about 72 N | 0.42 |

  The rule used: at least twice a firm 20 N press. 2.4 is the thinnest that meets it, and 2.5 leaves 0.1 to sand off
  the outer face. It also takes prying off the tape: a 1.5 oak plate that size splits along the grain when levered up.
  3.0 would match the PLA plate's strength, but nothing asks for that. The extra 1.0 goes **outward**: the inside of the
  plate is where it was, so the case is 13.3 thick instead of 12.3, and nothing else moves.
- **The screw is still M2 × 6** (ISO 4762 socket cap). The head seat stays at z 2.2, inside the standoff, so the
  counterbore just starts 1.0 further out: Ø4.2, 3.2 deep from the outer face, the head 1.2 under the face, 2.5 of oak
  under the head. The tip is at z 8.2 as before: 1.9 of thread in each post, the pilot to 9.2.
- **No rib.** The printed back's 0.8 × 0.6 rib only stops the plate sliding before the screws go in, and the four
  standoffs already do that: each is trimmed to the same outline, so each stands 0.15 off the pocket wall in both X
  and Y, at all four corners. In oak the rib would be a 0.8 wide sliver of short grain at each end, the first thing to
  chip, and its inside corners would want R1.7 anyway.
- **A 1.2 chamfer round the outer face**, the front's `EDGE_R`, cut by T3 before the outline exists, as on the front.
- **A 0.3 chamfer round each counterbore mouth** (`OAK_MOUTH`, added 2026-12-13 after the CAM review): the bores are
  3.2 deep in oak and their mouths are on the visible face, where the bit's up-cut tip lifts the fibres. T3 cuts it in
  the same session as the edge chamfer. The head seat, the bore and the screw are unchanged.
- **The screws go in snug only.** Each head bears on about 6.8 mm² of oak across the grain, which gives at about
  50 N on the head: wick thin CA into the counterbore floors, or use a DIN 433 M2 washer (the head then sits 0.9 under
  the face). `hardware/cnc/pendant_back_oak/README.md`, "Not sure, or not done".
- The standoffs are convex and every face opens straight up or down, so the solid is exactly what a 3.175 cutter
  leaves; there are no dog bones or swept floors to model.

The crown master still shows the printed back (`stage('pendantmilled', 1)` reads `pendant_back_machinable.step`).
Swapping in `pendant_back_oak.step` is a Fusion job, not done here.

### What has not been done

- **Nothing has been cut, and no stock simulation has been watched.** The
  check above proves where the tool goes, not how the cut behaves. Open the
  document in Fusion and run *Simulate* on both setups before the first block.
- **The module has never been in this shape**, and its dimensions are still
  the provisional ones. The first shell in an offcut is the fit test: bolt the
  module in before making one to keep.
- **The back plate is printed**, from `stl/pendant_back_machinable.stl`. It is
  not sliced. Since 2026-12-13 there is an oak one to mill instead (above, "An
  oak back for the milled shell"); nothing of it has been cut.
- **Wood.** Nothing here knows about grain. With the shell upright in the
  oak, the grain most likely runs along the pendant: the two long walls are
  long grain, and the 3.5 mm end walls are short grain and the weakest part.
  Plunging a single-flute cutter 4.6 mm for the cord slots is the roughest
  move in the programs.
- **The Fusion document is `BC-EYE Pendant Milled`**, in Imperial / Gizmo,
  saved 2026-11-26 at Kai's word: version 1 has the three-setup plan,
  version 2 the two-setup plan with a 0.5 mm skim (too deep for the 20 mm
  bits), version 3 the 106 mm square with a 3.2 mm facing, version 4 the oak
  block these programs come from. It holds a copy of
  the STEP and is linked to nothing, so after any change to `pendant.py` it is
  stale until the stages are run again and `stage('save')` after them.

## What fits on the screen

The window is an octagon, so the framebuffer's four corners are behind the
case and anything drawn there is never seen.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/screen_template.py
```

Writes `screen-template.svg`, 296 × 128 at one unit per pixel: white is what
comes through the bezel, red is masked by the case, dashed is the largest
centred rectangle. Design card art straight onto it.

| | |
| --- | --- |
| Framebuffer | 296 × 128 px, 66.896 × 29.056 mm |
| Pixel pitch | 0.22600 mm long, 0.22700 mm short |
| Lost per corner | a right triangle, **23 × 23 px** (5.20 mm on each leg) |
| Largest centred rectangle | **272 × 104 px at (12, 12)** |

It reads its numbers from `pendant.py`, so it follows the case: change
`WIN_CHAMFER` or `WIN_OVER` and re-run. For the firmware:

```c
constexpr int SAFE_X = 12, SAFE_Y = 12;
constexpr int SAFE_W = 272, SAFE_H = 104;
constexpr int CORNER_CUT = 24;
```

Anything rectangular — text, the `COUNT` partial window — belongs inside the
safe rectangle. Full-bleed card art can use the whole 296 × 128 as long as
nothing that matters sits within 24 px of a corner diagonal.

## Running the generators

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py
```

Writes the three STLs to `stl/` and STEP to `step/` after checking the parameter mirror and a
short list of clearances that a parameter edit can silently break — the lip
against the glass edge, the bosses against the glass and the pocket wall, the
cord holes against the chamber, and the face thickness under the grooves.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/preview.py
```

Rewrites the three SVGs at the top of this file.

For native Fusion solids, `fusion_pendant.py` builds the same three parts as
one component each, in the same coordinate frame, so the occurrences land
already assembled. In Fusion: *Utilities > ADD-INS > Scripts and Add-Ins >
Scripts > the green +*, point it at the file, Run. It always creates a new
design and never touches an open one. Driven from an agent instead, the MCP
bridge times out on a single long call, so the build is staged and every stage
appends to `/tmp/crown_pendant_build.log`:

```python
mod.stage("new"); mod.stage("front"); mod.stage("back")
mod.stage("bead"); mod.stage("report")
```

Stages are resumable — a stage whose component already exists is skipped, so a
timed-out run can just be repeated.

Built and saved 2026-11-24 as **BC-EYE Pendant v1** in `Imperial/Gizmo`,
beside `EEG Headband v1` and `Eye Mechanism Small`. 3 components, 61 timeline
features, 0 unhealthy.

> Two Fusion API traps, both the same error from opposite directions.
> `saveAs` fails with `failed to find product` unless the document is the
> **active** one — the inverse of the rule that a script cannot `close` the
> active document. And the root component cannot be renamed at all, saved or
> not; it takes the document's name, which `saveAs` sets. That is why
> `stage_new` marks the design with an attribute instead: on a design that has
> never been saved, the marker is the only handle a later stage has on it. The solids
agree with the build123d ones — `pendant_back` and `pendant_bead` to the
printed 0.01 cm³, `pendant_front` 6.36 against 6.37 — and all three bounding
boxes match exactly. That volume agreement is the real check on the Fusion
script: a window that failed to cut would leave about 2.4 cm³ of extra
material, not 0.01.

## Known limits

- **By this file's numbers the printed parts do not quite fit each other or
  the module.** Found on 2026-11-26 by intersecting the solids; `pendant.py`
  now prints both as warnings on every run, and `mill_check.py --printed`
  shows them. Neither has been checked against a real print.
  - *The two top bosses overlap the glass by 0.6 mm*, 3.8 mm³ in all. The top
    holes are `MHOLE_INSET` 2.6 mm from the board's end and the glass starts
    `GLASS_FROM_TOP` 5.5 mm from it, which leaves 2.9 mm for a boss of 3.5 mm
    radius. The old check compared the boss's centre with the glass's ends and
    passed. If the real numbers are as drawn, bolting the module down bends it
    over the edge of its own glass.
  - *The back plate's standoffs stand 0.3 mm inside the shell's side walls*,
    11 mm³ in all: 7 mm standoffs on centres 3.2 mm from the wall.
  The milled variant is drawn round both. The printed one is unchanged, since
  both hang on numbers that want a caliper first.
- Every module dimension is provisional. See the top of this file. **The plate
  is sliced and ready, but printing it before the calipers is a gamble on
  `PCB_L`, `PCB_W` and the hole positions.**
- The case has never been printed, and the module has never been in one.
- Nothing is modelled for the FPC fold specifically; the back plate just gives
  1.5 mm of blanket relief behind the whole board, which should swallow the
  fold and the driver ICs. If the fold stands proud of that, deepen
  `BACK_RELIEF` rather than pocketing locally.
- The cord is assumed to be two bundles of roughly 4 conductors, 3.6 mm each.
  Eight conductors in one bundle will not go through one `CORD_D` hole.
- Strain relief depends on a knot that the model cannot enforce. The seat is
  there; tying it is on you, and the failure is silent until the cord is
  loaded.
- `BAND_Y` is placed by eye from the sketch, not derived from anything inside.
