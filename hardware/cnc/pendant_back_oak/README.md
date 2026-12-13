# The milled pendant's oak back plate on the Z1 (built 2026-12-13)

Kai, 2026-12-13: "Can you make a machinable wood back to the pendant?" The milled oak front shell was cut on 2026-12-02
(`hardware/cad/pendant/nc/`); its back plate has been printed. This folder makes that back plate in oak instead: the
part is `back_plate_oak()` in `hardware/cad/pendant/pendant.py`, and why it is drawn the way it is (2.5 thick, no rib,
the same M2 × 6 screws) is in that folder's README, "An oak back for the milled shell".

**Nothing here has been run on the machine, and nothing has been delivered to it.** Every program is proven only in the
simulation below. Kai's rule of 2026-12-10 ("Don't get started on CAM until I've looked at the CAD properly") applies:
these programs were built in the same pass as the CAD, so they wait for his look at `pendant_back_oak.step` first.

**Reviewed 2026-12-13 and rebuilt** (`review.md`, and "After the review" below): side 2 now cuts at most 0.4 mm³ of
oak a spindle turn in levels of 2.1 and 1.25, the screw holes are all T9's, the blank goes against two spacer bars
instead of into the L-bracket's corner, and the counterbore mouths get a 0.3 chamfer. The programs before the review
are in `superseded/before_review_2026-12-13/`.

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
| `sheet.png` | both sides as they lie: XY0, the touch-off spots, the spacer bars, the clamp zone, how far the facing runs past the blank |
| `pb_nc.py` | the builder. Reads `step/pendant_back_oak.json`, writes the programs, slows any move whose bite is over 0.4 mm³ a spindle turn (only F words change), runs `pb_check.py` |
| `pb_sim.py` | the height-map simulator both use: a 0.05 grid over the whole blank, the flat bits swept exactly along each move, the cone sampled |
| `pb_check.py` | every check below; exits 1 on any problem |
| `cad_check.py` | `hardware/cad/pendant/mill_check.py`'s swept-cutter test on the oak back |
| `review.md` | the independent review of 2026-12-13, and the verdict on each finding |
| `superseded/before_review_2026-12-13/` | the programs, scripts, checks and sheet as they were before the review |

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
the spare is one strip on side 1's right (left of the plate on side 2). Only X 64.3 to 86 of it, **21.7 wide**, stays
the full 21.0: from X 53.7 to 57.7 is the well's margin, cut to the parting face, and from 57.7 to 64.3 side 2's skim
takes it down to 18.5 (the review's finding 8; an earlier version of this line said about 32 wide). `--at XL YF`
moves it; the build refuses a place where side 2's well would come within 2.0 of a face.

`--stock W L T` rebuilds for the block as measured. **The width must be right to 0.1**: side 2 is the blank turned over
left to right like a page, which mirrors X about the width (X → W − X), so each 0.1 off shifts side 2 by 0.1 against
side 1 (the chamfer's foot and the counterbores against the standoffs). The length only has to be right to 1.

## The two sides

| File | Side | Tools (loads) | What | Time |
| --- | --- | --- | --- | --- |
| `..._SIDE1_outer_face_ALL_IN_ONE.cnc` | outer face up | T20, T9, T3 (3) | face 0.50 all over (T20); then T9, hole by hole, the head counterbore Ø4.2 to 3.20 below the faced face (Z-3.7, a 1.1 orbit) and the clearance hole Ø2.4 from its floor to Z-7.4, both on a helix 0.25 a turn at F400, S8000, out every 2.0 for chips; then T3, a 0.3 chamfer round each counterbore mouth and the 1.2 chamfer round the plate, two laps to 1.0 and 1.40 below the faced face | 7.7 min |
| `..._SIDE2_inner_face_ALL_IN_ONE.cnc` | inner face up | T20 (1) | skim 2.50 for the collet nut in two levels of 1.25; the well, 4.0 past the outline, down to the standoff tops (Z-15.3) in six levels of 2.13, loops 1.41 apart; a 60 s pause at Z15, spindle running; inside it down to the parting face (Z-18.5) round the four standoffs in two levels of 1.6, loops 1.88 apart, 0.2 left on their walls; one finishing pass round each standoff, full height, climb; the outline last, three laps of 0.93 from Z-18.5 to Z-21.3 and one flat lap, which frees the plate | 41.9 min |

By `block1/nc_time.py` (rapids and feeds at 1200, Z at 600) and the pause, plus about a minute a tool load: about 11
min and 43 min, **about 54 min in all** (36 before the review). The Carvera's own figure will be longer; take that as
the real one. Where side 2's time goes: skim 6.6, well 23.2, pause 1.0, parting level 9.5, standoffs 0.5, outline 1.2.

### Why it is cut this way

- **Side 1 is the outer face, and it is faced all over.** After the turn it is the face the blank lies on, with the
  plate's whole outer face on the tape: that is what holds the plate when the outline frees it. The alternative, the
  inner face first, would leave the plate standing on its four standoff tops for side 2.
- **Both screw holes come from side 1, both with T9**, the counterbore and the clearance hole with one zero and one
  bit, so they are concentric whatever the turn does. T9 bores the Ø4.2 counterbore on a 1.1 orbit (T20 would be on a
  0.51 one, nearly a plunge: Kai's 2026-12-06 rule keeps T20 to holes of about 4.5 and up), then the Ø2.4 hole from
  its floor. The clearance holes go 1.2 past the standoffs' tops (6.9 below the faced face), and side 2's well opens
  them, with either zero 0.5 high and the blank 0.1 thick too. T9 is the one extra bit: nothing else on hand cuts a
  Ø2.4 hole, and Ø2.4 is what the screw head needs to bear on (a T20 Ø3.4 hole would leave a 0.2 rim under a Ø3.8
  head).
- **The counterbore mouths get a 0.3 chamfer**, T3's point 0.6 below the faced face on a 1.75 circle inside each bore,
  in the same T3 session. A compression bit's up-cut tip lifts the fibres round a 3.2 deep bore; the chamfer cuts that
  lip away and reads as a finished edge on the outer face. It is in the CAD (`OAK_MOUTH` in `pendant.py`).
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
  the side face nearest the plate (the right one on side 2) and 4.05 from the ends. Above Z-15.3 it is one pocket in
  six levels of 2.13, loops 1.41 apart from the middle out, entered by a ramp along the middle (at most 4.6 degrees);
  the first lap of each level is a full-width slot at F600 (3.175 × 2.13 × 0.05 = 0.34 mm³ a turn), the rest F1200 at
  1.41 × 2.13 × 0.1 = 0.30. Below Z-15.3 the standoffs stand in it, so its loops go round them (offsets of the well
  less the standoffs grown 0.2), in two levels of 1.6 with loops 1.88 apart (0.30 again), every lift going over the
  standoff tops. The step-over is set per level for 0.30 on a straight stretch (`BITE_NOM`, the pad caps' level on
  this block); corners and links that would bite more are slowed to 0.4 by the load pass. The 2026-12-13 spindle
  alarms in the oak blocks came after 20-30 min of steady cutting at 0.4-0.8, hence the 60 s pause between the well
  and the parting level, as in the blocks' fix.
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
- **Side 1 holding:** X-Fasten tape under the whole blank on a flat sacrificial board (1 mm or more), clamps beside it
  only, nothing on the top: the facing runs 3.7 past the sides and 5.6 past the ends at Z-0.50. Anything within 6 mm of
  the blank lower than 19.5 above the bed.
- **Between the sides:** knife or sand the facing fuzz off the four faced edges. After the turn they are the foot of
  the faces pushed against the bars, and fuzz there holds the blank off them, which moves the screw holes (side 1)
  against the standoffs and outline (side 2): the slack is about 0.35 (0.2 of the M2 in its Ø2.4 hole, 0.15 from a
  standoff to the front's pocket wall).
- **Side 2 holding:** fresh tape under the whole blank on the sacrificial board (the plate's outer face is on it; with
  the zero 0.5 low the outline goes 0.8 past the plate, 0.5 into the board), and clamps on **zone A, the raw
  strip X0..19.5, Y0..124.5, tops below Z+9**, clear of the touch-off spot. 19.5 is 2.2 short of the skim's cutter edge
  (X21.7) and 2.4 short of where the collet nut reaches when it is low. The skim runs 3.7 past the right face and 5.6
  past both ends at Z-2.50: anything within 6 mm of those faces lower than 17.0 above the bed.
- **Where on the bed: NOT in the L-bracket's corner.** A 7 mm spacer bar along each bracket arm, lower than 17.0 over
  the bed, and the blank pushed hard against both, puts its front-left corner at bed X22 Y22 on both sides (the page
  turn keeps that corner in the same spot), as the pad caps on this blank do. Without the bars, the facing (5.6 past
  the front, 3.7 past the left) and side 2's skim and collet nut pass over the bracket's arms, so the job would depend
  on the bracket's height, which is not known: with the blank in the corner a 19 bracket is hit by side 2's skim and
  the nut passes 1 mm over it, and a 22 one by side 1's facing. With the bars, `fixture_check.py` is clear on both
  sides with the bracket at its assumed 12, at 22, and with each zero 0.5 low. The bars are lower than 17.0 because
  side 2's skim passes over the front one at 18.5 over the bed (1.5 under it, as the house margin).
- **Measure first:** the blank across X to 0.1 (86.0), along Y to 1, and its thickness. Side 1 is built for 21.5.
  **After side 1, measure the thickness at side-1 X76.0 Y62.2**, the spot side 2 touches off on (X10.0 there): side
  2 is built for 21.00 at that spot, and on a "21.5 ish" block the raw underside need not be parallel to the faced top,
  so a reading elsewhere can mislead. The outline goes 0.30 past the plate's face, so a blank up to 0.25 thicker there
  still comes free; more than 0.1 off either way, rebuild side 2 with `--faced` that reading. What a thickness error changes is the slab (2.5 comes out 2.5 plus the error),
  not the fit: the standoff tops and the parting face are both cut from side 2's one zero, so the board is clamped at
  the same height whatever the blank does.

### Restarting

`nc/restart/` has a restart at the start of every section after the first: `side1_from_section2..3.cnc` (the T9
holes, the T3 chamfers) and `side2_from_section2..5.cnc` (the well, the parting level, the standoffs, the outline). Each loads its own tool, starts with the XY rapid at Z15.5 or Z15, and comes down by a feed. Side-1
restarts zero on the faced top at X30.9 Y62.2 (all their Z words 0.5 higher than the original's); side-2 restarts keep
the original zero. For a stop part way through a section, the controller fork's "continue from where it stopped"
(the 2026-12-13 rule) is the better way; these are for redoing a whole section.

## Checks (`pb_check.py`, after every build): problems none

Run 2026-12-13 after the review, on the build above (86 × 124.5 × 21.5, side 2 for 21.00).

| Check | Result |
| --- | --- |
| Text rules | every comment one plain (...) at the line end, no semicolons; F ≤ 1200, S ≤ 13000, Z at most 600 on every feed (Z-only feeds and the Z part of ramps); after every M6 the first move is the XY rapid with Z on it, and the first descent is a feed |
| Rapids | none nearer the wood than 1.5 (side 1) and 1.0 (side 2), other than straight lifts |
| Zero 0.5 off in X+, X−, Y+, Y−, 0.5 low and 0.5 high, each side | no rapid meets wood in any of the twelve cases; least clearance 1.5 and 1.0, as set |
| Zero 0.5 high: side 2; side 2 with the blank 0.1 thick; both sides with the blank 0.1 thick | all four screw holes open (no film), the plate free, in all three |
| Load | worst bite 0.11 mm³ a spindle turn on side 1; 0.40 on side 2 after 1058 moves were slowed (corners and links); time-weighted median 0.30, nothing over 0.4 |
| Shank | T3's shank stays 0.14 over the faced face; T9's wider shank never reaches the wood |
| Collet nut | 13.8 over the wood at the least on side 1, 1.2 on side 2 (the outline's last lap, over the skim) |
| Reach | T20 to Z-0.5 (side 1) and Z-21.3 (side 2), T9 to Z-7.4 with 10.5 of flute, T3 point to Z-1.90 |
| The plate against the design (0.05 grid, 4790 mm² of its area compared away from walls and steps, the mouth chamfers included) | overcut 0.001, wood left 0.004, nothing cut through inside it; the 0.095 mm² that differ by more than 0.06 all sit on a wall, the grid |
| Faces | standoff tops, parting face and outer face all within 0.001 of their heights |
| Holes | all four clearance holes through over their whole core; counterbore floors exact |
| Freed | the plate is one piece, joined to nothing, no loose bits left |
| Restarts | all seven, cut from the wood the original leaves at their section, end exactly where the original does; their rapids no nearer than 1.0 |
| Bed (`fixture_check.py`, corner at bed 22,22, the two spacer bars and side 2's zone A as clamps, tape 0.3) | no issues either side, in each of three runs: as placed with the bracket at its assumed 12, with the bracket at 22, and with the zero 0.5 low (board 1.3: the tape and the 1 mm sacrificial board) |

`cad_check.py` (run 2026-12-13, after the review): the oak back clear of the front, the board and the glass; nothing
hidden from above or below; from the inside T20 leaves nothing, from the outside T20 and T9 leave nothing (the edge
chamfer and the 0.3 mouth chamfers are T3's, the edge one 1.2 of its 1.54); the board sits on all four standoff tops at z 4.70, about 31 mm² each; the standoffs 0.15 off the front's pocket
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
- **The L-bracket's height**, still not measured. With the spacer bars in it does not matter up to 22.
- **The screws: snug only.** Each head bears on about 6.8 mm² of oak across the grain (Ø3.8 to Ø2.4), and oak gives
  at about 7 MPa that way, so a firm turn of the key (over about 50 N) sinks the head. Wick thin CA into the four
  counterbore floors first, as the front's README says for its pilots, or put a DIN 433 M2 washer (OD 4.0, 0.3 thick)
  under each head in the Ø4.2 bore; the head then sits 0.9 under the face. The 0.95 wall between each counterbore
  and its standoff's trimmed side, over z 1.5..2.2, is short grain on its ±Y sides: internal, it carries nothing, but
  look at it after side 2 (wick CA into it too if it chipped).


## After the review (2026-12-13)

`review.md` is an independent review of the first build: one major finding and eight minor. Each was reproduced on the
first build (`superseded/before_review_2026-12-13/`) before anything changed; all nine were real. What changed:

| # | Finding | Reproduced | Done |
| --- | --- | --- | --- |
| 1 | Side 2 cut heavy for most of its run | `pb_sim` on the old side 2: 15.8 of 23.2 cutting min over 0.4 mm³ a turn, 14.2 over 0.5, time-weighted median 0.51 | `CAP` 0.4 (was 0.8); the skim in two levels of 1.25; the well in six levels of 2.13 (`LEVEL_MAX` 2.2, was three of 4.27); the parting level in two of 1.6 (was one of 3.2); loops set for 0.30 a turn (`BITE_NOM`); a `G4 S60` pause at Z15 between the well and the parting level. Now nothing over 0.4, median 0.30. Side 2 is 41.9 min, up 17.2, more than the review's +8-10: the time is the extra levels at full feed, not the slowing. Loops 1.2 apart everywhere (0.26 and 0.19) would be 47 min |
| 2 | T20 bored the Ø4.2 counterbores on a 0.51 orbit | side 1 lines 107-229, `G3 ... I±0.5125` at F300 | T9 bores them on a 1.1 orbit, 0.25 a turn, F400, S8000, then each Ø2.4 hole from that floor, hole by hole. Still three tool loads |
| 3 | Side 2 zero 0.5 high with the blank 0.1 thick left the holes shut | a 0.10 film over all four holes; open by 0.00 at 21.0 | holes to Z-7.4, 1.2 past the standoff tops (the review asked 1.0; 1.2 also opens them with BOTH zeros 0.5 high and the blank 0.1 thick, which 1.0 leaves at a 0.1 film). `pb_check` now audits Z 0.5 high on each side and those three cases for open holes and a free plate |
| 4 | No warning about the facing fuzz at the page turn | neither header said it | side 1's NEXT line and side 2's HOLDING line say to knife it off and push the blank hard against the bars. The holes stay on side 1 (one zero for counterbore and hole) |
| 5 | The thickness check did not name side 2's touch-off spot | side 1 header line 6 | side 1's MEASURE line and side 2's: measure at side-1 X76.0 Y62.2 and rebuild with `--faced` that reading |
| 6 | The L-bracket's height unknown, checked at 12 only | `fixture_check`, blank in the corner: bracket 19, side 2's skim hits it (line 30) and the nut passes over it (8619); 22, side 1's facing hits it (27) | two 7 mm spacer bars, the blank's corner at bed 22,22, both headers' BED line; `pb_check` runs `fixture_check` as placed, with the bracket at 22 and with the zero 0.5 low: clear |
| 7 | The parting-face edge and the counterbore mouths are cut by T20's up-cut tip | the outline is Z-18.5 to -21.3, the bores 3.2 deep, both inside its up-cut zone | side 2's AFTER line: break the parting-face edge lightly by hand, leave the face flat. A 0.3 chamfer round each counterbore mouth in side 1's T3 session, also drawn in `back_plate_oak()` (`OAK_MOUTH`) |
| 8 | The spare strip is narrower than said | full 21.0 only from X 64.3 to 86, 21.7 wide | corrected under "Where the plate sits" |
| 9 | The head bears on oak across the grain | 6.8 mm² at about 7 MPa is about 50 N | "snug only", CA in the floors or a DIN 433 washer, in side 2's SCREWS line and "Not sure, or not done" |

Two faults turned up on the way, both fixed in `pb_nc.py`:

- **build123d's `offset()` on a face with holes** raises "'Face' object has no attribute 'unwrap'" when the cut comes
  back as a Compound, and silently drops a hole whose offset fails. The old `offsets()` read any exception as "nothing
  left" and stopped: at the new 1.88 step the parting level lost its middle 2100 mm², which `pb_check` caught as wood
  left 3.2 deep. `face_offset()` now does the same offset without either fault, and `offsets()` stops only when its
  last loop's cutter reaches every point inside it (`covered()`), else the build stops.
- **The parting level's lifts.** Once it was two levels, its lifts (1.0 over the floor above) crossed the standoff
  tops 0.6 low; they now go to 1.0 over the standoff tops.

`pb_sim.parse` reads `G4 S60` as a dwell, not a spindle speed, and the time estimate counts the dwell.
