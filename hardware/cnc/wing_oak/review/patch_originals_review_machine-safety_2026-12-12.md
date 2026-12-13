# Patched originals review, machine-safety lens (2026-12-12)

What was reviewed: the 8 programs `patch_originals.py` patched in place today, as Kai would run them:
`nc/blocks/blocks_{TOP,BOTTOM_page,BOTTOM_engrave,BOTTOM_outline}.cnc` and the same four in `nc/servo_caps/`.
Their md5s now are the ones in the patch report (`bb3c67cd`, `4b18fa5d`, `718aeddb`, `0e67c241`; `1b4bba38`,
`ba136a77`, `7de5c056`, `c46290a9`). The backups in `nc/<job>/superseded/*_before_patch_2026-12-12.cnc` have the md5s
the earlier reviews checked (blocks `aaa3f556`, `6af05c09`, `37f62840`, `e861a9b9`).

How: my own G-code reader and my own height-map simulator, written for this review. Nothing from
`patch_originals.py`, `resume_menu.py`, block1's `nc_sim` or the earlier reviewers' code was used for any check.
- The reader cuts each line at the first `(` or `;`, as the controller does, and tracks the modal mode, feed, spindle
  speed, tool, air, plane, units and position. After an M6 the XY is unknown, because the spindle is parked over the
  tool setter.
- The simulator uses a 0.02 mm grid. For each cell it takes the exact lower envelope of each move, so the bit's
  circle is never snapped to the grid. The flat T20 uses the exact interval of the move inside the bit's circle. The
  V-bits use their real profile: T3 a 90° cone with a 0.1 tip, T2 a 30° cone with a 0.3 tip, both with a 3.175 shank
  above. Arcs are split to 0.0005 sagitta.
- Each column holds wood from a low to a high value. So the top side's cuts, turned over like a page (X to W - X,
  Z to -T - Z), are exact on the second side. An emptied column's top is the board.
- For each rapid it measures, against the wood at that moment, two things: the vertical gap under the bit, and the
  3D distance from the bit's solid to any wood within 1 mm. Then it cuts. For each former rapid it records the wood
  that line removes.
- Spot checks of single lines were rerun on a 0.005 grid (`exact.py`).

## Verdict

**The patch is sound as machine moves.**
- Every changed line falls into one of the five expected kinds.
- No rapid left in the 8 programs comes within 0.3 mm of wood, or touches it, in any order or zero case I ran. The
  least clearance is 0.40 mm.
- The premise holds: each facing covers the whole blank with 3.7 mm or more to spare, and leaves no ridge or raw
  corner.
- Feeds, Z rates, modes, the tool-change moves, comments and arcs are all right.
- The former rapids that now cut wood take slivers, at most 0.49 mm³ a line, at a load per turn about 1/120 of the
  house limit.

Nothing here can crash the bit. The findings are a restart-index side effect I noticed outside this lens, and two
pre-existing documentation nits.

## 1. Every changed line, classified (backup vs patched)

`diffc.py`: same line count in all 8 files; no line falls outside the five kinds.

| Program | Lines | G0 made G1 (low rapid) | Safe-entry comment reworded | F word added | Line 24 setter | Line 2 TIME | Other |
|---|---|---|---|---|---|---|---|
| blocks TOP | 6245 | 54 | 34 | 17 | - | 17.7 to 18.0 | 0 |
| blocks page | 64318 | 806 | 377 | 279 | - | 70.4 to 73.1 | 0 |
| blocks engrave | 798 | 0 | 0 | 0 | 1 | unchanged (2.1) | 0 |
| blocks outline | 19515 | 523 | 108 | 97 | - | 24.8 to 26.9 | 0 |
| servo TOP | 19691 | 85 | 46 | 36 | - | 27.0 to 27.7 | 0 |
| servo page | 45053 | 209 | 174 | 137 | - | 39.0 to 40.0 | 0 |
| servo engrave | 1812 | 0 | 0 | 0 | 1 | unchanged (3.8) | 0 |
| servo outline | 26429 | 426 | 107 | 103 | - | 27.9 to 29.4 | 0 |

The checks behind each kind:
- **G0 made G1:** each one keeps its X, Y and Z words character for character. The patch adds only `G1`, one F and the
  comment `(was a rapid: a feed below 0.3 over the faced face)`. Each one goes below the faced face + 0.3 and is not a
  straight lift.
  - Straight down at F360: blocks 40 / 416 / 250, servo 57 / 190 / 253 (TOP / page / outline).
  - Sideways, all exactly horizontal, at F1200: 14 / 390 / 273 and 28 / 19 / 173.
  - None is oblique.
- **Comments:** only the text "rapid to just over the wood" became "down to just over the wood at a feed". The depth
  and the "in pecks" or "ramped" stay.
- **F words added:** all 669 were needed. The line before was a converted rapid or its comment, so without the F the
  line would have inherited F360 or F1200. Each one restores the backup's feed exactly. No G word was added anywhere.
- **Setter lines:** `G1 Z-0.500 F1200` (blocks) and `G1 Z0.000 F1200` (servo) became `G0 Z15.0`. Line 21 had already
  put the bit at Z15.0.
- **TIME notes:** they agree with my own estimate of the slower plunges: blocks page +2.71 min, outline +2.12, TOP
  +0.30; servo page +1.02, outline +1.52, TOP +0.62. The sideways conversions cost nothing, because F1200 is the Z1's
  rapid speed.
- **Patch report:** these counts equal the report's `rapids_made_feeds` and `lines_changed` (106, 1463, 1, 729, 168,
  521, 1, 637).

## 2. Every rapid left, replayed in Kai's order from the real wood

Order: the TOP from the raw blank (45 x 138 x 21.5, 47 x 95 x 20.5). Then the page on what the TOP leaves, turned like
a page. Then the engraving, then the outline. The outline was also run without the engraving.

Zero cases:
- **A, the whole side's zero off:** right; X ±0.5; Y ±0.5; Z 0.5 low; X or Y ±0.5 with Z 0.5 low.
  - For the TOP this moves the program against the raw blank.
  - For the second side, the three bottom files move together against the TOP's cuts (they share one zero).
- **B, a re-zero between files:** the page at the right zero, then the engraving and the outline zeroed 0.5 off, the
  same nine ways.

Rapids measured: every G0 with a known start, 3,374 blocks and 2,883 servo lines per case. The few after an M6 have an
unknown start and run at Z15. Straight lifts are counted apart.

| Program | Least clearance of a rapid to wood, right zero (line) | All 9 offsets (A) | Re-zero between files (B) | Rapids that touch wood / closer than 0.3 |
|---|---|---|---|---|
| blocks TOP | 0.800 (319, `G0 Z0.300`) | 0.800 | - | 0 / 0 |
| blocks page | 0.505 (24767, `G0 Z-0.495`) | 0.505 | - | 0 / 0 |
| blocks engrave | 0.800 (30) | 0.800 | 0.300 with Z low | 0 / 0 |
| blocks outline, with or without the engraving | 0.800 (26, `G0 Z-0.200`) | 0.800 | 0.300 with Z low | 0 / 0 |
| servo TOP | 0.800 (214, `G0 Z0.300`) | 0.800 | - | 0 / 0 |
| servo page | 0.400 (31922; 37620, `G0 Z-0.100`) | 0.400 | - | 0 / 0 |
| servo engrave | 0.800 (30) | 0.800 | 0.300 with Z low | 0 / 0 |
| servo outline, with or without the engraving | 0.800 (26, `G0 Z0.300`) | 0.800 | 0.300 with Z low | 0 / 0 |

Why case A changes nothing: run straight through, a zero error moves a file's own facing and cuts with its rapids. The
only things the error moves against are the blank's edges and the other side's cuts. The facing passes the edges by
3.7 mm or more. The other side's cuts only take wood away.

Case B is the one that can bite: Z0 0.5 low on the outline after a right page. There, the rapids that sit 0.8 over the
faced face come down to 0.3, and none goes lower.

Straight lifts below the faced face + 0.3 (blocks 90 / 891 / 120 / 395, servo 194 / 414 / 214 / 326) cut nothing in
any case. The largest removal the simulator records for one is under 0.00001 mm, which is float rounding.

Check that the simulator sees what it should: the same runs on the backups find the tight rapids the earlier reviews
measured.
- blocks page 42535 and 42621 end 0.100 over the wood;
- blocks outline 7235 is 0.151 over the wood under it and 0.0095 from the wall beside it;
- servo page 42051 cuts 0.233 mm³ of a cusp 5.29 tall, 0.197 inside the bit's edge. On the 0.005 grid it is 0.2425 mm³
  and 0.214, the same as the earlier review's exact figure.

In all, the backups had 137 rapids into wood at the right zero (blocks 4 + 73 + 18, servo 6 + 28 + 8, counted by line).
Almost all were slivers 0.002-0.08 wide at the bit's edge. All of them are feeds now.

The same result follows without the grid. After a file's facing no wood stands above the faced face (section 3). The
rapids left that are not straight lifts are all at the faced face + 0.3 or higher. The lowest are blocks page 15695
`G0 X16.505 Y44.750` and servo TOP 9347 `G0 X15.250 Y12.038`, both exactly 0.300 over the faced face, and they pass
over pockets, so the wood under them is lower. Every bit's lowest point is its tip.

## 3. The premise: the facings

`facecheck.py`:
- **The passes:** each facing runs along Y at the facing depth. The bit's centre goes from X-2.087 to X47.087 (blocks)
  or X49.087 (servo), and from Y-4.0 to Y142.0 or Y99.0. The stepover is at most 2.382 against the bit's 3.175.
- **What they cover:** X -3.675 to W + 3.675 and Y -5.588 to L + 5.588. That is 3.675 to spare at the sides and 5.588
  at the ends. A flat bit leaves no cusp when the passes overlap.
- **Simulated alone** on a raw face, every one of the 15,525,000 blocks cells and 11,162,500 servo cells ends exactly at
  the faced level (-0.50 or -1.00). That holds at the right zero and with the zero 0.5 off in +X, -X, +Y and -Y. There
  is no raw strip, ridge or uncut corner.
- **Rapids in the facings:** `G0 Z15.0`, `G0 X-2.087 Y-4.000` at Z15, `G0 Z1.0` straight down outside the blank (1.0
  over the raw face), and `G0 Z15.0` up at the end. There is no non-vertical rapid below the raw face + 0.3. The plunge
  to the facing depth is `G1 ... F280` at X-2.087 Y-4.0. There the bit's edge is at X -0.5 and Y -2.41 or less, so it
  is in air.
- **After the facing,** nothing that goes below Z0 comes nearer the blank's edges than 2.3 mm. The bit spans X 2.3 to
  42.7 and Y 2.5 to 135.5 on the blocks, X 2.6 to 44.4 and Y 2.3 to 92.7 on the servo caps. So a blank longer than
  built leaves a raw strip only where nothing goes below the raw face.

## 4. Feeds, modes, the tool changes, comments, arcs

On every G1 and G3 move of the 8 patched files (`diffc.py`, `statecheck.py`):
- **Feeds:** no feed over 1200. No Z rate over 600; the worst is exactly 600.0, on original lines such as blocks TOP
  3255 and servo page 37318. Every converted straight plunge is F360. Every converted sideways move is F1200 with no Z
  change.
- **Mode and feed:** the effective mode and feed of every motion line equal the backup's. The exceptions are the 2103
  converted lines and the two setter lines. Line 25 of each engraving starts from Z15 now instead of Z-0.5, as
  intended.
- **State:** the spindle speed, tool, spindle on, air, plane, units, absolute mode and the M words are unchanged on
  every line. The spindle and air are on for every feed and every move below Z0.3.
- **After every M6** (blocks TOP at 23, 4300, 4383, 4422; page 22, 64245; engrave 21; outline 23; servo TOP 24, 17447,
  17516; page 22; engrave 21; outline 23): the only moves before the first XY move are `G0 Z15.0`. Nothing goes below
  Z15 there.
- **Comments:** every comment is one plain `(...)` at the end of its line, with no `(` or `)` inside it and no `;`
  outside it. The `;` and `[ ]` found are all inside header comments.
- **Arcs:** G3 count and every arc's start, end, I and J are identical to the backups: 204, 12, 0, 0, 86, 46, 0, 0. No
  G2, R, G91, G20 or plane change.

## 5. Former rapids that now cut wood

At the right zero (`analyze.py`, `convscen.py`). All of them are straight plunges at F360. None of the sideways F1200
former rapids cuts wood.

| Program | Lines that cut | Wood in all | Worst line | Its cut |
|---|---|---|---|---|
| blocks TOP | 4 | 0.020 mm³ | 3108 `G1 Z-0.695` (S8000) | 0.0066 mm³, 0.195 deep, 0.063 inside the bit's edge |
| blocks page | 73 | 2.52 mm³ | 37214 `G1 Z-12.200` (S8000) | 0.48 mm³ (0.005 grid: 0.49), 11.2 deep, 0.076 inside the edge (0.081) |
| blocks outline | 18 | 0.26 mm³ | 11430 `G1 Z-13.800` (S10000) | 0.13 mm³, 0.8 deep, 0.050 inside the edge |
| servo TOP | 6 | 0.15 mm³ | 16522 `G1 Z-17.995` (S8000) | 0.11 mm³, 15.05 deep, 0.012 inside the edge |
| servo page | 27 | 0.75 mm³ | 38889 `G1 Z-2.500` (S8000) | 0.41 mm³ (0.42), 2.0 deep, 0.066 inside the edge |
| servo page | | | 42051 `G1 Z-6.138` (S8000) | 0.23 mm³ (0.2425), 5.29 deep, 0.197 inside the edge (0.214) |
| servo outline | 8 | 0.015 mm³ | 5007 `G1 Z-7.856` (S10000) | 0.0095 mm³, 0.87 deep |
| engravings | 0 | - | - | - |

What the cuts are: each is a sliver at the edge of the bit, at most 0.21 wide, from the faced face or a pocket wall
the plunge's circle overlaps.

The feed is sane:
- **Feed per turn:** F360 is 0.045 mm a turn at S8000, 0.036 at S10000 and 0.030 at the 12000 the brief names. That
  is 0.015-0.023 a tooth on two flutes.
- **Load:** the heaviest is 38889, at 0.0066 mm³ a turn. The house limit is 0.8 (`feed_by_load`), so it is about
  1/120 of it.
- **Side load:** these plunges are a light side cut along the flute, the kind the end mill's own wall-finishing passes
  take. The side load is a small fraction of what they had as rapids.

The spindle speeds above are the ones in force in the files: T20 runs at S10000 or S8000 here, not 12000.

With a re-zero between page and outline (case B), the outline's former rapids cut more. The worst is blocks outline
9842 `G1 X34.700 Y107.100 F1200` with X+0.5 and Z 0.5 low: 0.15 mm³, 0.60 inside the edge, 1.19 deep, 0.0105 mm³ a
turn. That is still far under 0.8. In the backups these were rapids.

## Findings

### F1 (outside this lens, restart menus): the rebuilt INDEX's "% bytes" column is in the patched files' scale

The rebuilt `INDEX.md` rows keep their line ranges, "% lines" and file names exactly. The "% bytes" column changed,
by up to 1.1 points: `blocks_BOTTOM_outline_from_12096` went from 73.3 to 74.4, and `servo_caps_BOTTOM_page_from_26177`
from 62.3 to 61.8.

The cause is that the patched files grew, and unevenly: blocks page +3.0 %, outline +6.0 %, TOP +2.5 %; servo outline
+3.7 %. Kai's stop happened on an unpatched file. If the Carvera counts bytes, the same percent now names lines up to
742 apart (blocks page at 37.2 %: unpatched line 24844, patched 25586).

`pctcheck2.py` applies the INDEX's whole rule: the earlier of the two columns, then the row before within the
read-ahead. I swept unpatched byte readings in 0.01 steps:
- **The INDEX Kai already has** never names a row that starts after the line the file was at.
- **The rebuilt INDEX** does, in two programs:
  - `servo_caps_TOP`, 10 readings: at 75.35 % the file was at line 14513, and the rebuilt INDEX names
    `from_14527_walls_R`, 14 lines on.
  - `servo_caps_BOTTOM_outline`, 22 readings: at 45.09 % the file was at line 11832, and it names `from_11857`, 25
    lines on.

The README sentence "a line or percent the Carvera showed for a run of the unpatched file points at the same move" is
true for lines and "% lines" but not for "% bytes".

Fix: for today's stop, read "% bytes" from the old INDEX's values (unpatched scale), or carry both columns, and correct
that sentence.

### F2 (pre-existing, doc): servo_caps_TOP's REACH line says 18.80; the program goes to 18.90

`servo_caps_TOP.cnc` line 8 says the deepest cut is 18.80 below Z0, with the collet nut 1.20 over Z0. 140 moves go
below Z-18.80, down to Z-18.900 (lines 10590, 11538 and others), and the backup is the same. So the nut comes to
about 1.10 over Z0, and the plain shank runs 1.90 past the 17 mm flutes. The clamp rule (lower than Z-1.0 within
12 mm) still leaves about 2.1 under the nut. Not caused by the patch.

### F3 (pre-existing, nit): 415 safe-entry comments still say "rapid" above a move that is a feed

The patch reworded only the comments above lines it converted. 415 others read "(safe entry: rapid to just over the
wood, ...)" directly above a `G1` that was already a feed before today:
- blocks TOP 14, page 227, outline 89;
- servo TOP 18, page 59, outline 8;
- for example blocks TOP lines 489-490: the comment, then `G1 Z-3.400 F360`.

Every safe-entry comment also says "then down 0.00 at a feed" where there is nothing further down. Comments only: the
controller ignores them.

## Limits

- **Grid:** 0.02, with exact per-cell envelopes. A sliver narrower than about 0.02 could be missed. The rapid result
  does not depend on the grid, though: it follows from "no wood above the faced face after the facing" plus "every
  rapid left is a lift or at the faced face + 0.3 or higher", and both were checked exactly.
- **Not modelled:** the tape, the clamps, the collet nut's shape, chips, and the rapid from the tool setter to the
  first XY at Z15 (its start is unknown; Z15 is 15 over the raw face).
- **Two sides:** the top's cuts enter the second side exactly. The offset cases move the whole bottom side, or the
  engraving and outline after a right page (B). They do not change the zero inside one file, which cannot happen in a
  run.
- **Nothing was changed** in `nc/`, `resume/` or any `.py` here, and nothing was deleted. Files from an earlier attempt
  (`review_a/*.py`, `diffclass.json`, 11:14) were left untouched; my work is in `review_a/v2/`.

## Reproduce

Scripts and outputs: `/private/tmp/claude-501/s/586082512404/scratchpad/review_a/v2/`.

```bash
cd /private/tmp/claude-501/s/586082512404/scratchpad/review_a/v2
PY="$HOME/.local/share/crown-cad/bin/python -I"
$PY diffc.py            # sections 1 and 4: diff classes, modes and feeds, Z rate, post-M6, comments, arcs (diffc.log)
$PY statecheck.py       # spindle, tool and air on every feed; deepest Z
cc -O3 -march=native -o sim sim.c -lm
$PY segs.py             # programs (patched and backup) as move segments
$PY facecheck.py        # section 3 (facecheck.log)
$PY run.py blocks cur; $PY run.py servo_caps cur          # section 2, case A: 10 zero cases each
$PY run.py blocks bak nom; $PY run.py servo_caps bak nom  # the backups, the simulator check
$PY runB.py blocks; $PY runB.py servo_caps                # case B: re-zero between files
RA_JOB=blocks $PY analyze.py cur; RA_JOB=servo_caps $PY analyze.py cur   # analyze_*_cur.log
$PY analyze.py bak nom                                    # analyze_bak_nom.log
RA_JOB=blocks $PY convscen.py; RA_JOB=servo_caps $PY convscen.py         # section 5
$PY exact.py servo_caps BOTTOM_page 42051                 # 0.005-grid spot checks (also 38889; blocks page 37214, 63198)
$PY pctcheck2.py        # F1
```
