# The milled pendant's oak back plate on the Z1 (built 2026-12-13)

Kai, 2026-12-13: "Can you make a machinable wood back to the pendant?" The milled oak front shell was cut on 2026-12-02
(`hardware/cad/pendant/nc/`); its back plate has been printed. This folder makes that back plate in oak instead: the
part is `back_plate_oak()` in `hardware/cad/pendant/pendant.py`, and why it is drawn the way it is (2.5 thick, no rib,
the same M2 × 6 screws) is in that folder's README, "An oak back for the milled shell".

**Nothing here has been run on the machine, and nothing has been delivered to it.** Every program is proven only in the
simulation below. Kai's rule of 2026-12-10 ("Don't get started on CAM until I've looked at the CAD properly") applies:
these programs were built in the same pass as the CAD, so they wait for his look at `pendant_back_oak.step` first.

The engravings and the aluminium inlays for the front's two panels, the other half of the same request, are not in
this folder.

![the setup sheet](sheet.png)

## Files and commands

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/pendant.py --oak-back     # the part and its numbers
cd hardware/cnc/pendant_back_oak
~/.local/share/crown-cad/bin/python -I pb_nc.py [--stock W L T] [--faced T1] [--at XL YF]   # programs, then pb_check
~/.local/share/crown-gaze-venv/bin/python -I pb_sheet.py                               # sheet.png
~/.local/share/crown-cad/bin/python -I cad_check.py                                    # the part against the cutters
~/.local/share/crown-cad/bin/python -I plate_strength.py                               # why 2.5 thick
```

| File | What it is |
| --- | --- |
| `nc/pendant_back_oak_SIDE1_outer_face_ALL_IN_ONE.cnc` | side 1, the outer face up: T20, T9, T3 |
| `nc/pendant_back_oak_SIDE2_inner_face_ALL_IN_ONE.cnc` | side 2, turned over like a page, the inner face up: T20 only |
| `nc/restart/side<S>_from_section<N>.cnc` | a restart at the start of every section after the first, both sides |
| `nc/build.json`, `nc/check.json` | what the build did, and every check's numbers |
| `nc/bed_side1.svg`, `nc/bed_side2.svg` | `fixture_check.py`'s bed picture for each side |
| `nc/sim.npz` | the simulated blank at the end, for the sheet |
| `sheet.png` | both sides as they lie: XY0, the touch-off spots, the clamp zone, how far the facing runs past the blank |
| `pb_nc.py` | the builder. Reads `step/pendant_back_oak.json`, writes the programs, slows any move whose bite is over 0.8 mm³ a spindle turn (only F words change), runs `pb_check.py` |
| `pb_sim.py` | the height-map simulator both use: a 0.05 grid over the whole blank, the flat bits swept exactly along each move, the cone sampled |
| `pb_check.py` | every check below; exits 1 on any problem |
| `cad_check.py` | `hardware/cad/pendant/mill_check.py`'s swept-cutter test on the oak back |

Every program, every check and the sheet are rebuilt by the commands above; nothing here is edited by hand.

## The stock: oak block 1, 86 × 124.5 × 21.5, long side along Y

Two pieces were candidates:

- **The free half of the wing blocks' blank (151.3 × 86 × 21.5).** Not used. The free region left of the blocks' holes
  is 66.45 × 86, too short for a 108.4 plate whichever way it lies, and since 2026-12-13 it is where all seven pad caps
  are planned (`hardware/cnc/pad_caps/README.md`, "On the oak blocks' blank, after the blocks").
- **Oak block 1, 124.5 × 86 × about 21.5.** Used. Its only planned work was the pad caps' "square piece" layout
  (`pad_caps`, "On a wide blank", 2026-12-12), which their 2026-12-13 plan on the wing blocks blank replaces. The two
  clash: the caps take the front-left 95.4 × 52.7 of it, and the plate needs 53.7 of the 86. **Cut one or the other.**

The block lies with its long side along Y (the 2026-12-09 rule), 86 across X and 124.5 along Y, and the plate runs
along it, neck end at the back. That puts the grain along the pendant if, as is usual, it runs along the block's
long side. **Not checked: which way block 1's grain runs.** The slab thickness assumes it is along the pendant.

**Where the plate sits (side 1):** outline X 8.00..53.70, Y 8.05..116.45, centred along Y and pushed to the left, so
the spare is one strip, X 53.7 to 86 on side 1 (left of the plate on side 2), 21.0 thick and about 32 wide. `--at XL YF`
moves it; the build refuses a place where side 2's well would come within 2.0 of a face.

`--stock W L T` rebuilds for the block as measured. **The width must be right to 0.1**: side 2 is the blank turned over
left to right like a page, which mirrors X about the width (X → W − X), so each 0.1 off shifts side 2 by 0.1 against
side 1 (the chamfer's foot and the counterbores against the standoffs). The length only has to be right to 1.

## The two sides

| File | Side | Tools (loads) | What | Time |
| --- | --- | --- | --- | --- |
| `..._SIDE1_outer_face_ALL_IN_ONE.cnc` | outer face up | T20, T9, T3 (3) | face 0.50 all over; the four head counterbores Ø4.2, 3.20 below the faced face (Z-3.7), T20 on a helix 0.3 a turn at F300; the four clearance holes Ø2.4 from the counterbore floors to Z-6.7, T9 on a helix 0.25 a turn at F400, S8000, out every 2.0 for chips; the 1.2 chamfer with T3, two laps to 1.0 and 1.40 below the faced face | 7.0 min |
| `..._SIDE2_inner_face_ALL_IN_ONE.cnc` | inner face up | T20 (1) | skim 2.50 for the collet nut; the well, 4.0 past the outline, down to the standoff tops (Z-15.3) in three 4.27 levels; inside it down to the parting face (Z-18.5) round the four standoffs, 0.2 left on their walls; one finishing pass round each standoff, full height, climb; the outline last, three laps of 0.93 from Z-18.5 to Z-21.3 and one flat lap, which frees the plate | 24.7 min |

By `block1/nc_time.py` (rapids and feeds at 1200, Z at 600), plus about a minute a tool load: about 10 min and 26 min,
**about 36 min in all**. The Carvera's own figure will be longer; take that as the real one.

### Why it is cut this way

- **Side 1 is the outer face, and it is faced all over.** After the turn it is the face the blank lies on, with the
  plate's whole outer face on the tape: that is what holds the plate when the outline frees it. The alternative, the
  inner face first, would leave the plate standing on its four standoff tops for side 2.
- **Both screw holes come from side 1**, the counterbore and the clearance hole with one zero, so they are concentric
  whatever the turn does. The clearance holes go 0.5 past the standoffs' tops (6.2 below the faced face), and side 2's
  well opens them. T9 is the one extra bit: nothing else on hand cuts a Ø2.4 hole, and Ø2.4 is what the screw head
  needs to bear on (a T20 Ø3.4 hole would leave a 0.2 rim under a Ø3.8 head).
- **The chamfer is cut before the edge exists**, as on the front: T3's point runs 0.25 outside the edge (the front's
  was 0.3), 1.40 below the faced face, inside its 1.54 of cone, and its shank stays 0.14 over the faced face. Side 2's
  outline then cuts the edge up to it. If the turn lands up to about 0.25 off, the chamfer only comes out a little
  wider or narrower; further off, a small ridge at its foot needs sanding.
- **Only 0.5 off side 1, and a 2.5 skim on side 2, instead of facing side 1 deeper.** The outline has to go 21.3 below
  side 2's top, and with every bit 20 out of the collet the nut would then be 1.3 below the raw top beside the plate.
  Two ways out: face 3.8 off the whole of side 1, so nothing on side 2 goes deeper than 18; or skim side 2 2.5 deep where
  the nut passes during the outline (from 10.6 outside the outline, the nut's 8 plus the bit's 1.59 plus 1.0, out past
  the right face and both ends). The skim removes about 5 cm³ more than the well does anyway; facing side 1 3.8 deep
  removes about 10 cm³ more in all and leaves the spare strip 3.3 thinner. So the skim. The collet nut then stays 1.2
  over the skimmed face at the outline's last lap (the check measures it). T20 goes 4.3 past its 17 of flute there,
  but the plain shank, the same 3.175, is in the open well: nothing is beside it.
- **The well is 4.0 wider than the outline**, room for the outline's slot and its chips, and its walls stay 4.0 from
  the side face nearest the plate (the right one on side 2) and 4.05 from the ends. Above Z-15.3 it is one pocket, loops
  1.2 apart from the middle out, entered by a ramp along the middle (at most 4.6 degrees, about 2 here); the first lap of each level is a full-width slot at F600, the rest F1200 at
  1.2 × 4.27 × 0.1 = 0.51 mm³ a turn. Below Z-15.3 the standoffs stand in it, so its loops go round them (build123d
  offsets of the well less the standoffs grown 0.2).
- **One finishing pass on each standoff**, the full 3.2 at once, climb, with a straight lead in and out from the
  middle side. The parting face and the standoff tops are the floors of their levels, cut flat by the end of the bit,
  exactly at their heights; no floor pass.
- **The outline last, in four laps**, the first three going down 0.93 each and the last flat at Z-21.3, 0.30 past the
  outer face into the tape, climb (clockwise round the plate). No tabs: the tape holds the plate by its outer face.

### Zero, holding, measuring

- **XY0 is the front-left corner of the blank as it lies, on both sides** (2026-12-11 rule); after the page turn that
  is the other corner of the wood, and X becomes 86 − X.
- **Z0, side 1:** the raw top, touched off at X30.9 Y62.2, over the middle of the plate (faced off afterwards; every
  side-1 restart re-zeroes on the faced top there instead, its heights 0.5 higher, line 2 of each says so).
- **Z0, side 2:** the raw face now up, at X10.0 Y62.2, on the strip side 2 never cuts. Peel the tape off there first.
  The restarts keep this zero.
- **Side 1 holding:** X-Fasten tape under the whole blank on a flat sacrificial board, clamps beside it only, nothing on
  the top: the facing runs 3.7 past the sides and 5.6 past the ends at Z-0.50. Anything within 6 mm of the blank, the
  L-bracket included, lower than 19.5 above the bed.
- **Side 2 holding:** fresh tape under the whole blank (the plate's outer face is on it), and clamps on **zone A, the raw
  strip X0..19.5, Y0..124.5, tops below Z+9**, clear of the touch-off spot. 19.5 is 2.2 short of the skim's cutter edge
  (X21.7) and 2.4 short of where the collet nut reaches when it is low. The skim runs 3.7 past the right face and 5.6
  past both ends at Z-2.50: anything within 6 mm of those faces lower than 17.0 above the bed.
- **Where on the bed:** pushed into the L-bracket's corner (Anchor 1, bed 15,15), both sides. `fixture_check.py` passes
  there with the bracket at its default 12 high; the facing passes over the bracket at 21.0 above the bed on side 1,
  the skim at 18.5 on side 2, so a bracket up to 17 high is fine.
- **Measure first:** the blank across X to 0.1 (86.0), along Y to 1, and its thickness. Side 1 is built for 21.5.
  **After side 1, measure the thickness again** at the four corners and the middle: side 2 is built for 21.00. The
  outline goes 0.30 past the plate's face, so a blank up to 0.25 thicker still comes free; more than 0.1 off either
  way, rebuild side 2 with `--faced T1`. What a thickness error changes is the slab (2.5 comes out 2.5 plus the error),
  not the fit: the standoff tops and the parting face are both cut from side 2's one zero, so the board is clamped at
  the same height whatever the blank does.

### Restarting

`nc/restart/` has a restart at the start of every section after the first: `side1_from_section2..4.cnc` (the
counterbores, the T9 holes, the chamfer) and `side2_from_section2..5.cnc` (the well, the parting level, the standoffs,
the outline). Each loads its own tool, starts with the XY rapid at Z15.5 or Z15, and comes down by a feed. Side-1
restarts zero on the faced top at X30.9 Y62.2 (all their Z words 0.5 higher than the original's); side-2 restarts keep
the original zero. For a stop part way through a section, the controller fork's "continue from where it stopped"
(the 2026-12-13 rule) is the better way; these are for redoing a whole section.

## Checks (`pb_check.py`, after every build): problems none

Run 2026-12-13 on the build above (86 × 124.5 × 21.5, side 2 for 21.00).

| Check | Result |
| --- | --- |
| Text rules | every comment one plain (...) at the line end, no semicolons; F ≤ 1200, S ≤ 13000, Z at most 600 on every feed (Z-only feeds and the Z part of ramps); after every M6 the first move is the XY rapid with Z on it, and the first descent is a feed |
| Rapids | none nearer the wood than 1.5 (side 1) and 1.0 (side 2), other than straight lifts |
| Zero 0.5 off in X+, X−, Y+, Y− and 0.5 low, each side | no rapid meets wood in any of the ten cases; least clearance 1.5 and 1.0, as set |
| Load | worst bite 0.11 mm³ a spindle turn on side 1; 0.80 on side 2 after 496 short moves were slowed (corners of the inner loops, links between loops; F720 at the least) |
| Shank | T3's shank stays 0.14 over the faced face; T9's wider shank never reaches the wood |
| Collet nut | 13.8 over the wood at the least on side 1, 1.2 on side 2 (the outline's last lap, over the skim) |
| Reach | T20 to Z-3.7 (side 1) and Z-21.3 (side 2), T9 to Z-6.7 with 10.5 of flute, T3 point to Z-1.90 |
| The plate against the design (0.05 grid, 4790 mm² of its 4954 compared away from walls and steps) | overcut 0.001, wood left 0.002, nothing cut through inside it; the 0.095 mm² that differ by more than 0.06 all sit on a wall, the grid |
| Faces | standoff tops, parting face and outer face all within 0.001 of their heights |
| Holes | all four clearance holes through over their whole core; counterbore floors exact |
| Freed | the plate is one piece, joined to nothing, no loose bits left |
| Restarts | all seven, cut from the wood the original leaves at their section, end exactly where the original does; their rapids no nearer than 1.0 |
| Bed (`fixture_check.py`, corner at bed 15,15, tape 0.3, side 2 with zone A as a clamp at Z+9) | no issues either side |

`cad_check.py` (run 2026-12-13): the oak back clear of the front, the board and the glass; nothing hidden from above or
below; from the inside T20 leaves nothing, from the outside T20 and T9 leave nothing (the chamfer is T3's, 1.2 of its
1.54); the board sits on all four standoff tops at z 4.70, about 31 mm² each; the standoffs 0.15 off the front's pocket
walls (0.20 on its grid); the cord slots' mouths closed by the parting face. The thinnest oak is the 0.95 wall between
each counterbore and its standoff's trimmed side over z 1.5..2.2, with the 2.5 slab behind it.

## Not sure, or not done

- **Kai has not looked at the CAD yet** (see the top). Nothing is delivered.
- **Block 1's grain direction**, and its thickness: "21.5 ish". Measure; rebuild with `--stock`.
- **The pad caps' square-piece job** (`pad_caps/nc/set_124.5x86_T21.5/`) and this one cannot both use block 1.
- **The module's dimensions are still the provisional ones** (pendant README, top). The oak back clamps the board at
  the same height as the printed one, so it fits whatever the printed back fits.
- **No engraving on the back.** The request's engravings are for the front's two panels, in another job; the oak back
  has none, and none was proposed (depth maps first, if one is wanted).
- **The crown master** still shows the printed back; swapping it is a Fusion job.
- T9 at S8000, F400 in oak is the "half feed" rule (2026-12-09), not tried on this oak. Watch the first hole.
