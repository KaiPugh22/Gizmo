# Wing oak parts on the Z1 (rebuilt 2026-12-11)

The oak parts for both wings, from tonight's STEPs (`hardware/cad/wings/step/`, the left copies in `step/left/*_L.step`),
read fresh on every build. The spec is the wing session's CAM brief, `hardware/cad/wings/docs/cam-brief-2026-12-11.md`,
sections 7 and 8 and "Not oak any more". Built on block1's pipeline, the way `../eye_back/` builds the eye back.

The 2026-12-09 version of this folder is in `superseded/`: the scripts and README as they were, its stale programs in
`superseded/nc_before_2026-12-11/`, and its job folders and sheets (fins included) in `superseded/jobs_before_2026-12-11/`.

**Nothing here has been run on the machine.** Every program is proven only in the simulation below.

**Reworked after review (2026-12-11).** The tonight's first build cut the outline ring through (or to under 0.5) round
every part in the page files, before the countersinks, the engraving and the outline file. It now keeps a 2 mm skin
("The skin"). Also new: every face faced 0.5 at least (so the servo cap needs 20.5 stock), the blank's width must match
the build, Z feeds capped at the Z1's 600, rapids that a 0.5 zero error would put into wood made feeds. The first build
is in `superseded/before_review_2026-12-11/` (scripts, README, job folders, sheets) and
`superseded/nc_before_review_2026-12-11/` (programs); the attempts made while fixing it are in
`superseded/nc_review_attempts/`. `review/` is the reviewer's own tools and results, not part of the pipeline.

**Servo caps rebuilt for a 71.5 × 137.3 blank (2026-12-12).** Kai: "wing blocks are done in Metal. So now I'm looking
at the servo blocks. ... What if we do it in 71.5 by 137.3, but can we do it so that the small axis is on the X?" So the
oak blocks job is not needed (its files stay in `nc/blocks/`, unused), and `servo_caps` is built for a 71.5 × 137.3 × 20.5
blank, 71.5 across X: the parts in its front-left corner, the first side faced all over, the second faced only round the
parts, clamps on its free raw wood ("A blank with room to spare"). The 47 × 95 build (programs, layout, sheet, check, its
pre-patch files) is in `nc/servo_caps/superseded/47x95_2026-12-12/`, its restart menu in
`nc/servo_caps/superseded/resume_47x95_2026-12-12/`, the scripts and this README as they were in
`superseded/scripts_before_servo71_2026-12-12/`.

**Servo caps reviewed and rebuilt again (2026-12-12, later).** An independent review of the 71.5 × 137.3 build found
seven small things; each was reproduced, then fixed, and the programs, the patch, the checks and the restart menu were
all run again ("The review of the 71.5 × 137.3 build", below). In short: the REACH and HOLDING notes give the depth
the program really goes to (18.90, the collet nut at Z+1.10); after every tool change the first move is the XY rapid,
which carries Z15 ("After a tool change"); MEASURE says what to do with a thin or a long blank; side 1 has a named
touch-off spot (X23.0 Y47.4); the page file says to peel tape off the face now up; the page and engraving files warn
about the thin pocket floor; no comment has a bracket inside any more. The build before it (programs, layout, sheet,
check, its pre-patch files, patch report) is in `nc/servo_caps/superseded/71x137_before_review_2026-12-12/`, its restart
menu in `nc/servo_caps/superseded/resume_71x137_before_review_2026-12-12/`, the scripts, this README and BUILD-PLAN as
they were in `superseded/scripts_before_servo71_review_2026-12-12/`.

**Blocks rebuilt for the full-depth block, every hole in the program (2026-12-13).** Kai: "can you remodel it so
it's thicker ... Also, make sure that the holes are actually in cam. Using the corn bits for wood's fine ... And add
engravings." The blocks job is needed again. See "Full-depth blocks (2026-12-13)", next, which supersedes what this
README says about the blocks further down wherever the two differ.

## Full-depth blocks (2026-12-13)

Kai, 2026-12-13: "with the machine versions of the wing spread cat, can you remodel it so it's thicker, so it fits the
the whole kind of set, like the thickness of the servo is the whole part. Also, make sure that the holes are actually in
cam. Using the corn bits for wood's fine. That's like not really much of an issue. And add engravings."

**The blocks job is needed again.** The 2026-12-12 note ("wing blocks are done in metal", blocks not needed) is
superseded by this request. The CAD (`hardware/cad/wings/wings.py`, `BLOCK_FULL`; its README, "Full-depth block
(2026-12-13)") now makes the oak block 20 deep over its whole outline, not just at the servo. The 2026-12-12 programs,
check, sim, sheet, restart menu and patch report are in `nc/blocks/superseded/half_plate_2026-12-12/`. The scripts,
this README and BUILD-PLAN as they were are in `superseded/scripts_before_full_block_2026-12-13/`.

### What changed in the part

- 20 deep all over (z -2 front to z -22 back), with a 4.0 x 45° bevel round the back edge.
- A stepped pocket in the back that the printed arm sits in, open out the -y side. One step runs up to the old back face
  (14 from the back), the other is 3.4 deep from the back. The pinion relief carries the wide step out past the +x end.
- The two column screw holes: a 6.4 counterbore from the back up to the old back face, 14 deep, with the M3
  countersink at its top.
- The lead slot, the servo pocket, the arm screws and the tab pilots are as before.
- The back engraving (`engraving/cap_back.json`) now covers the whole back face: seven four-point stars, T2 filled
  0.45 deep.

### What changed in the CAM, and why

- **Every hole is cut by the program; nothing is drilled by hand.** Until today the tab pilots were T2 marks drilled
  by hand. Now:
  - **The M2 tab pilots (1.6):** T4, the 0.8 corn bit, bores each on a helix. The method is
    `oak_extra.pilot_bores`, `holes_nc.bore_section`'s pattern with chip lifts.
    - Depth: 5.00 below the faced front. The design's pilot is 6.0, but T4's flutes are 5.5, so 0.5 of them stays
      above the face. The M2 screw cuts its own way on into the oak.
    - Feeds: 12000 rpm, F120, 0.08 a turn. That is under half the hardwood slot preset (F320, 0.28), the same margin
      `caps72_continue`'s T9 bore keeps (Kai, 2026-12-12: "Just be very conservative with them").
    - Chips: every 1.6 of depth the bit comes out of the hole, goes back down to 0.2 over where it left off at F300,
      and carries on at F120.
    - The +y pilot of each block runs, in the design, 6.0 down into the lead slot's ceiling. T4 can't reach it from
      the back (14 up a 4 wide slot), so it is bored 5.0 from the front like the others. That leaves 1.0 of oak over
      the slot. It stays: no M2 screw that fits the pilot reaches it (corrected after the review, below).
    - **The screws are M2 x 6, not the CAD's M2 x 8** (review 2026-12-13): through the 2.5 tab an x 6 goes 3.5 into the
      oak, inside the 5.0 pilot; an x 8 goes 5.5, 0.5 past the pilot, where a machine screw bottoms out or has to be
      forced (beside the lead slot only 1.7 of oak is left to the end face). An x 8 with 0.5 or more of washer under the
      head also works. The TOP file's PILOTS line says so.
  - **The M3 3.4 holes:** T20 on a helix, as before, from the front to 0.5 past their lower end. The two arm holes
    open into the arm pocket, and the two column holes into the counterbore. Each is through in the sim.
  - **The 6.4 counterbores:** T20 from the back, a helix 0.3 a turn at F300, 14.00 deep, up to the old back face.
    They are filled in the carving model (`oak_prep`, plugs), so they are bored, not pocketed.
  - **The countersinks at the counterbores' floors:** T3, `oak_extra.deep_countersinks`. eye_back's countersinks()
    steps its orbit in as it goes down, which would put T3's shank 1.1 into the bore's wall. Here there is one
    orbit, r 1.5125, which keeps the plain 3.175 shank 0.10 off the 6.4 wall. The tip steps down at it in 3 steps to
    1.59 below the floor, where the 90° flank lies on the 6.3 cone.
    - It leaves the cone's outer 0.05 (r 3.10 to 3.15, 0.05 tall), where the screw head doesn't reach.
    - T3's tip goes to Z-16.59. The collet nut passes Z+3.41, 4.41 over the faced back.
    - The countersink comes out as deep as the zero is low, so touch off to 0.1 (the REACH line says so).
  - **The arm screws' countersinks on the front:** T3, as before.
- **The hole types are recognised honestly** (`oak_prep.py`):
  - A wider full cylinder on a hole's axis is that hole's counterbore, with its own side, mouth and floor.
  - `EXPECT['block']` gained `cbore=2`, with a comment. A design that changes the holes still stops the build.
  - The block's pilots are a new op kind, `pilot` (`PARTS['block']['pilots'] = 'bore'`). The servo cap and the
    fallback cap keep `spot`, so their programs don't change.
- **The engraving:** the same T2 fill as before, on the new json. It is its own optional file, run before the outline.
- **Shared code:**
  - `block1/nc_sim.py` gained T4 (0.8 flat) in `TOOLS`. Before this, an unknown tool was simulated as T1's 3.175.
    No other job's program uses T4 through nc_sim.
  - The REACH-note check in `oak_nc.py` now runs only where a REACH note is written, and compares T20's own deepest
    Z. Since 2026-12-12 it had stopped the fallback caps' build, because that job's T3 chamfer goes deeper than its
    T20.
  - Re-running servo_caps and caps from scratch copies: see "Shared code: the other jobs" below.

### The setups (45 x 138 x 21.5 blank, faced 0.5 / 1.0; Kai measures the stock, rebuild with `--stock`)

Same as before:
- Tape plus clamps, no tabs.
- The whole blank is turned over like a page between the sides (X goes to 45 - X), so the 45 width must be right to
  0.1.
- XY0 is the front-left corner on both sides.
- Side 1's Z0 is the raw top at X22.5 Y69.0 (the red ring on `blocks_sheet.png`). Side 2's Z0 is the raw back at
  X22.5 Y69.0 too (the same spot, turned: between the parts, full thickness under it; peel the tape off there first).
  The engraving and outline files keep the page file's zero: never touch off again for them (their line 3 says so;
  the raw face is faced away, and a zero on the faced back would cut them 1.0 too deep).
- Clamps go beside the blank, within 6 mm of it **lower than 20.5 above the bed for side 1 and lower than 19.5 for
  side 2** (the page faces 1.0 off the back, so its cutter runs at 20.0 above the bed, 3.7 past the sides). Simplest:
  19.5 or lower for both. Every header and the sheet give the number for its side. Nothing goes on top of the blank.

| file | side | tools in order (loads) | what | time (nc_time) |
|---|---|---|---|---|
| `blocks_TOP.cnc` | front up | T20, T3, T4, T20 (4) | face 0.5; the eight 3.4 holes (T20); inside every part, to Z-13.3; the servo pocket, 15.9 below the faced front, open out its end (an open slot); floors exact at 1.0 and 15.9 below the faced front; the 3D finish of its walls and slopes; T3 the arm screws' countersinks; T4 the four tab pilots; T20 the outline, to Z-6.5 (6.5 from the raw top) | 24.9 min |
| `blocks_BOTTOM_page.cnc` | back up | T20, T3 (2) | face 1.0; inside every part, to Z-12.3 (the arm pocket's two steps, the pinion relief, the lead slot); floors exact at 3.4 and 14.0 below the faced back; the 3D finish of the walls, then the 4 x 45° bevel in rows along its slope; **the four 6.4 counterbores (T20), last in the T20 session**; T3 the countersinks at the counterbores' floors. All held 2 mm clear of the top's cuts round the parts | 55.6 min |
| `blocks_BOTTOM_engrave.cnc` | back up | T2 (1) | the seven stars on each back, 0.45 deep. Optional | 4.9 min |
| `blocks_BOTTOM_outline.cnc` | back up | T20 (1) | the outline down to the skin (5, 9, 13); what the page held back; then the free cut in 1 mm steps, 14 to 17 | 16.0 min |

In all: 101.4 min plus 8 tool loads, about 1 h 50. The Carvera's own figure will be longer. (Times after the review's
fixes, below; side 2 is 76.5 min of it.)

### Every hole, and what cuts it (each block; both wings the same, the left mirrored)

| hole (STEP frame, right block) | size | from | bit | depth / how |
|---|---|---|---|---|
| 2 tab pilots, M2, at x -42 y -8.4 and y 19.4 | 1.6 | front | T4 0.8 corn | helix to 5.00 below the faced front (Z-5.50), out every 1.6 for chips. The design's is 6.0 (the y 19.4 one opens into the lead slot; 1.0 left over the slot). **Screws: M2 x 6** (3.5 into the oak) |
| 2 arm screws, M3 x 10 countersunk, at x -27 and -15, y -3 | 3.4 | front | T20 | helix from the faced front to 0.5 into the arm pocket: 6.5 below the faced front, to Z-7.00 (7.0 from the raw top); through |
| their countersinks | 6.3 x 90° | front | T3 | eye_back's countersinks, tips 0.5 / 1.0 / 1.45 |
| 2 column screws, M3 x 30 countersunk, at 0,0 and -19.5, 8 | 3.4 | front | T20 | helix from the faced front to 0.5 into the counterbore: 6.5 below the faced front, to Z-7.00; through |
| their counterbores | 6.4 x 14.0 | back | T20 | helix 0.3 a turn at F300 from the faced back up to the old back face (Z-15.0) |
| their countersinks | 6.3 x 90° at the counterbores' floors | back | T3 | one orbit r 1.5125, the tip to 1.59 below the floor in 3 steps, the shank 0.10 off the bore's wall |

### Checks (`oak_check.py blocks`, after `patch_originals.py blocks`): problems: none

- **Overcut:** none from either side. The grid test allows 0.2 either way (5 cells), so it cannot see a wall gouge
  under about 0.2; since the review (2026-12-13) the check also fails any steep sideways feed move below the face, the
  way the slope rows used to gouge walls: none in any file. And the first feed move after every tool change carries its
  own F: all of them do.
- **Wood left:**
  - 95% of the front within 0.005, and of the back within 0.113. Nothing over 0.3 on more than 0.5 mm².
  - Slopes (the bevel, 746 mm²): 95% within 0.137, worst 0.18.
  - The arm pocket's square inside corners keep T20's R 1.59: six slivers, each the whole corner, r² (1 - π/4) =
    0.54 mm² in section (the review measured 0.44 to 0.57 at 0.025; block1's 0.1 grid shows 0.1 to 0.23), 3.4, 10.6
    and 14.0 tall. They are on the pocket's closed wall, at the ends of its two steps (STEP x -36.4, -32.8 and -10.7, y about
    1.4). No bit on hand gets 14 deep with a smaller radius ("Open").
- **Skin:** 2.0 round each part after the page and after the engraving, nowhere through (1.8 on a blank 0.2 thinner).
- **Outline:** 100% through, 0 bridges. Nothing cut through inside a part.
- **Holes, measured in the sim:**
  - Every 3.4 is through over its whole core.
  - The counterbores are cut to 15.07 or more from the raw back (floor 15.00).
  - The back countersink cones are within +0.06 / -0.04 of the design, and the front ones within -0.01 / -0.11 (the
    -0.1 is eye_back's countersinks, as before).
  - Pilots: 5.00 deep exactly, all four, full 1.6.
- **Engraving:** every full-depth cell reached, nothing deeper than its map, nothing outside it.
- **Rapids into wood:** none in any file, none with the engraving skipped, none with the zero 0.5 off (X±, Y±, Z-).
  No rapid below 0.3 over the side's faced face other than a straight lift.
- **T3:**
  - No shank rubs, on either side or with the zero off.
  - On the back, every T3 move below the faced face is down a counterbore the same file bored. There its rub ring is
    the shank plus 0.05 (`oak_check.CB_RUB`) instead of plus 0.3: a zero error moves the bore and the bit together,
    so the 0.10 gap holds whatever the zero. It is measured exactly from the program, 0.10 at each bore (bore r
    3.2005, shank edge 3.1005). `resume_menu.py` uses the same rule.
- **Reach:**

  | file | bit | deepest Z | below the faced face | flutes |
  |---|---|---|---|---|
  | top | T20 | -16.40 | 15.9 | 17 |
  | top | T3 | -1.95 | 1.45 | 1.54 |
  | top | T4 | -5.50 | 5.00 | 5.5 |
  | page | T20 | -15.00 | 14.0 | 17 |
  | page | T3 | -16.59 | | the shank in the bore, above |
  | outline | T20 | -17.00 | 16.0 | 17 |

  The collet nut is at least 3.0 over Z0 everywhere.
- **Travel:** inside the blank plus the facing in every file.
- **Load:** feed_by_load.py ran on every file.
  - Its "worst bite" for the page, 12.71 mm³ a turn (its line 21620 before the TIME line went in), is a 0.007 mm
    move after a peck, a grid artefact, run at F200.
  - The top's is 2.88 (line 1839 then), a 0.035 corner of the servo pocket's spiral, run at F300; the outline's 0.93.
    Single short moves, all slowed. (After the review's rebuild; before it, 1.46 and 3.59.)
- **Patch:** `patch_originals.py blocks` made 62, 307 and 184 rapids feeds (TOP, page, outline; after the review's
  fixes, below). Nothing changed in the engraving. Times went 24.5 to 24.9, 54.3 to 55.6 and 14.6 to 16.0. Its report is
  `review/patch_originals_blocks_2026-12-12.json`: the stamp in the name is the patch's rule date, not today's. The
  unpatched files are `nc/blocks/superseded/*_before_patch_2026-12-12.cnc`.
- **Rules,** checked by the patch: every comment is one plain (...) at the end of its line, no Z feed over 600, no
  feed over 1200, and nothing goes down after an M6 before the first XY move.

### The restart menu (`nc/blocks/resume/`, rebuilt 2026-12-13)

`resume_menu.py blocks` built 63 restarts, all proven (TOP 20, page 19, engraving 10, outline 14; rebuilt after the
review's fixes, below: every proof now also fails a feed move after a tool change with no F of its own; the menu before
the fixes is in `nc/blocks/superseded/second_build_2026-12-13/resume/`, and two INDEX drafts of the same menu, made
while its wording was fixed, in `nc/blocks/resume/superseded/`). The old menu is in
`nc/blocks/superseded/half_plate_2026-12-12/resume/`. Pick from the new `INDEX.md`, as the section "Restarting after a
stop" says.

New with this build, **restarts never start after the page's counterbores are bored** (`resume_menu.cb_restart`):
- The first menu (in `nc/blocks/superseded/first_build_2026-12-13/`, with that build's unpatched files and patch report)
  had the counterbores bored early in the page. Its 11 page restarts after them failed the zero-off audit: re-zeroed
  0.5 off in X or Y, T3 would rub the walls of bores cut with the old zero.
- So `oak_nc.py` now bores the counterbores last in the page's T20 session, right before T3, wherever a side has any.
- The menu puts no row after that bore section. A stop in the bores or in T3 restarts at the bores (the page's last
  row, "The M3 holes, bored with T20": on the back those are the counterbores). The bores are cut again with the
  restart's own zero, in air when the zero is right, so T3 finds them where it goes.
- The exact-line form (`--line` / `--percent`) backs up to the same place.

The TOP restarts before T3 say "T3 countersinks: touch off to 0.1", as before. Every page restart carries the
original's T3 REACH line, its heights moved to its own Z0, and so does the original. Restarts also carry the PILOTS and
HOLES lines.

A second menu, built before restarts carried those lines (the rows were the same), is in
`nc/blocks/superseded/first_build_2026-12-13/resume_before_header_lines/`.

### Shared code: the other jobs

Changed shared code: `block1/nc_sim.py` (T4 in `TOOLS`; backup `block1/superseded/nc_sim_2026-12-13/`), and
`oak_prep.py`, `oak_nc.py`, `oak_extra.py`, `oak_check.py`, `oak_sheet.py` and `resume_menu.py` here. Every new path is
gated on what only the block has: `pilot` ops, counterbores, T3 down counterbores, the PILOTS and HOLES header lines.

Checked by building the other two jobs from scratch copies of the scripts, before and after the changes, never over
their `nc/` folders:
- **servo_caps** (71.5 x 137.3 x 20.5):
  - `oak_prep`'s ops.json and its parts and real STLs are byte-identical, and layout.json differs only in the
    scratch folder's path.
  - The four programs after `patch_originals.py` are byte-identical to each other and to the ones in
    `nc/servo_caps/` (md5 TOP `1085e59b…`, page `0696e73a…`, engraving `6881ed27…`, outline `35f80a3f…`).
  - `resume_menu.py servo_caps` rebuilt all 72 restarts byte-identical to `nc/servo_caps/resume/`. That run came just
    before the last resume_menu change, which only carries the PILOTS, HOLES and T3-REACH lines that no servo cap
    header has.
- **caps** (the fallback, 45 x 138 x 8):
  - With the old scripts it stopped at the REACH-note check (its T3 chamfer goes to Z-1.45 and its T20 only to
    Z-0.50), so it built nothing since 2026-12-12.
  - With the new scripts it builds. Its three programs are byte-identical to the old scripts' with just that check
    switched off.
  - `nc/caps/` was not touched: it still holds the 2026-12-11 build.

### The review's fixes (2026-12-13, later)

An independent review of the build above. Each finding was checked first; the real ones are fixed and the job rebuilt
(prep, nc, patch, check, sheet, menu). The build before the fixes is in `nc/blocks/superseded/second_build_2026-12-13/`
(with its unpatched files), the scripts, this README, BUILD-PLAN and the sheet as they were in
`superseded/scripts_before_review_fix_2026-12-13/`.

- **Clamp height on side 2 (safety).** Every doc gave one limit, 20.5 above the bed, right only for side 1. The page
  faces 1.0 off the back of the 21.0 blank, so T20 runs at 20.0 above the bed, 3.7 past the sides: a clamp at 20.0 to
  20.5 would be cut. Now side 2 says 19.5 (the faced back less 0.5) in the page's, the engraving's and the outline's
  HOLDING lines and on the sheet's side-2 strips, and side 1's line says to set them at 19.5 or lower from the start.
- **Side 2's Z0.** The page named no spot; now X22.5 Y69.0 on the raw back (side 1's spot, turned: between the parts,
  full thickness), with the tape peeled off there, and the sheet rings it. The engraving and outline files used to say
  "Z0 as for the page file: the raw bottom face", which the page has faced away; now they say to keep the page's zero
  and never touch off again (1.0 too deep otherwise), and point to INDEX step 8 after a restart.
- **The first feed after a tool change had no F.** The page's first T3 move down a counterbore read F300 left modal
  from T20's last bore, across the M6 (feed_by_load drops a repeated F). `oak_nc.f_after_m6` now writes the feed in
  force on the first feed move after every M6 (1 added, in the page). `oak_check` and every restart's proof
  (`resume_menu.prove`) now fail on such a move. No other job's program has one.
- **The slope rows cut wedges into walls.** Where two drop-cutter samples 0.2 apart sat either side of a wall, one
  straight move joined them, 14 to 16 deep: up to 0.17 into the servo pocket's wall, the lead slot's end and the
  relief wall (the review found 75 that reach into the part; the new check's rule counts 8 in the TOP and 89 in the page). `oak_extra.corners` now puts in the corner (across at the higher Z, then
  straight down; or up, then across) wherever neighbours differ by more than 0.5 in Z (a 65° slope rises 0.43). The
  0.1 grid's overcut test (5 cells wide) cannot see a 0.15 gouge, so `oak_check` now also counts steep sideways feed
  moves below the face (over 1.0 in Z with an XY part over 0.1 but under half the Z): 0 in all four files.
- **The servo pocket's clearing ran 0.06 past its +y wall** and stopped 0.03 short of its x walls (the 0.03 is meant).
  `open_slots` found the walls on block1's 0.1 grid, so the clearance came out anywhere from 0.07 short to 0.06 past.
  Now it finds them on a 0.025 grid round each open hollow (`oak_nc.fine_env`, FINE 4): x walls 0.030 off, +y wall 0.042
  off, -y 0.018 off, nothing past. The back's open slots are built the same way.
- **The pilots and the screw.** Bored 5.00 deep (measured, full 1.6). The CAD's M2 x 8 through the 2.5 tab reaches 5.5:
  use M2 x 6, or a washer of 0.5 or more under an x 8 (PILOTS line, the hole table, BUILD-PLAN). The old note that the
  screw "pushes through the 1.0 over the slot" was wrong: no screw that fits reaches it.
- **T4's feed** (optional in the review: 0.01 per turn at 12000 rpm may rub rather than cut). Not changed: Kai asked
  for very conservative corn bits, and the chip lifts every 1.6 stay. The PILOTS line says to watch the first pilot
  and stop on smoke or a burnt smell; if it rubs, S10000 at the same F120 is the next try.
- **Labels.** The inside sections said "16.50 deep" and "15.11 deep" (the planned last level); they now give the depth
  their moves reach, "13.30 deep, to Z-13.30" on the front and "12.29 deep, to Z-12.29" on the back (the servo pocket
  and the arm pocket's deep step below them are the open slots' and the floors'). The HOLES line gives each depth below
  the faced face and its Z ("6.50 deep below the faced face, to Z-7.00"); the ORDER line says the outline's 6.50 is
  from Z0, the raw top. The page header no longer lists "the back cap" (that is the engraving's file name; the
  engraving is its own file).
- **What's left for the hands** is now in the outline file's HAND WORK AFTER: the arm pocket's R1.6 inside corners and
  the 0.1 x 0.4 lip at its deep floor (round the arm's corners about 1.6 and break its edges 0.4, or pare them), and the
  1.0 of oak left over the lead slot by the +y pilot, which stays.
- **The restart menu's intro** said the restarts were for the 2026-12-12 stop and had a "% bytes, run before the patch"
  column. Neither applies to these programs, which have not run: the blocks INDEX now says the restarts are for these
  programs only, and that a blank the half-plate programs cut needs a fresh blank.
- **The sheet:** each side's clamp height in its strips, side 2's touch-off ring, and the "Y 138 (back)" labels moved
  off the panel titles.
- **Numbers corrected here:** the corner slivers (0.54 mm² each, not 0.1 to 0.23), the hole depths (6.5 below the faced
  front, Z-7.0, not "6.5 from the raw top"), the page's order (the counterbores last with T20), the 21.0 claim
  ("What Kai must measure first", "Thickness"), the Open items.

**Shared code, again.** `open_slots` (fine walls) and `slope_rows` (corners) are used by every job, so a rebuild of
`servo_caps` would change its programs; `nc/servo_caps/` was not rebuilt (it may be the job Kai's 2026-12-12 run
stopped in). Its current programs have 26 (TOP) and 18 (page) of the same steep slope-row moves, so `oak_check.py
servo_caps` now reports them as a problem until it is rebuilt. The side-2 clamp number, the side-2 Z0 spot and the
keep-the-zero lines apply to every job whose second side is faced all over (blocks and the fallback caps; the servo
caps' second side has its own); `nc/caps/` was not rebuilt. `f_after_m6` changes nothing in the other jobs (none has
such a move). The label fixes are gated on the block's holes, as before.

Built with the fixed scripts in a scratch copy, never over `nc/` (2026-12-13): **servo_caps** (71.5 x 137.3 x 20.5)
builds, patches and checks with no problems, 0 steep moves, 0 overcut; its engraving is byte-identical to
`nc/servo_caps/`, the other three differ (corners in its slope rows, open-slot walls; TOP 30.0, page 39.4, outline 30.6
min after the patch, against 30.2, 39.8 and 30.5). **caps** (45 x 138 x 8) builds and checks with no problems. Neither
`nc/` folder was touched: rebuilding the servo caps is Kai's call (a rebuilt program needs a rebuilt restart menu).


## The jobs

Each job is one blank holding both wings' copies of one part, one behind the other along Y with the right wing's in
front. Each part's long side runs along Y.

| Job | Part | Blank (X × Y × T), the default | Faced top / bottom | Files and times |
|---|---|---|---|---|
| `blocks` | **NEEDED AGAIN (2026-12-13, the full-depth block; the 2026-12-12 "done in metal" is superseded).** The block, `block.step` / `block_L.step`, 58.6 × 33.5 × 20, 20 deep all over | 45 × 138 × 21.5 | 0.5 / 1.0 | see below |
| `servo_caps` | the servo cap, `cap_servo.step` / `cap_servo_L.step`, 37.3 × 35 × 19.5 | **71.5 × 137.3 × 20.5** (2026-12-12; parts in the front-left corner) | 0.5 all over / 0.5 round the parts | see below |
| `caps` | **FALLBACK, NOT NEEDED.** The old 7 mm oak front cap, `cap_oak.step`. The 5 mm 6061 cap replaces it | 45 × 138 × 8 | 0.5 / 0.5 | see below |

The fin panel job is retired (the hanger is aluminium since Kai's list of 2026-12-10). Its old files are in `superseded/`.

Each job writes four files in `nc/<job>/` (three for the fallback cap, which has no engraving). Run them in this order:

1. `<job>_TOP.cnc`: the first side, whole.
2. Turn the blank over like a page, then `<job>_BOTTOM_page.cnc`: everything on the second side except the outline.
   Every cut stays 2 mm clear of the top's cuts round the parts ("The skin").
3. `<job>_BOTTOM_engrave.cnc`: T2, the engraving. **Optional:** skip it and nothing else changes.
4. `<job>_BOTTOM_outline.cnc`: T20, the outline down to the skin, what the page held back, then the cut that frees
   the parts in 1 mm steps. Always last.

Times (nc_time.py; each header has its own; the Carvera's own figure runs longer):

| Job | TOP | BOTTOM_page | BOTTOM_engrave (optional) | BOTTOM_outline | Tool loads |
|---|---|---|---|---|---|
| `blocks` (2026-12-13) | 24.9 min | 55.6 min | 4.9 min | 16.0 min | 4; 2; 1; 1 |
| `servo_caps` (71.5 × 137.3) | 30.2 min | 39.8 min | 3.8 min | 30.5 min | 3; 1; 1; 1 |
| `caps` | 3.7 min | 5.2 min | - | 2.0 min | 2; 3; -; 1 |

The skin costs time: the first build's second sides were 51.8 min (blocks) and 30.9 min (servo caps) before the
engraving; now 100.0 and 70.3 (the servo caps on the 71.5 × 137.3 blank; 69.4 on the 47 × 95 one), and 95.2 and 67.5
before the 2026-12-12 patch ("The originals' tight moves"). Where it goes:
"The skin".

Other files:
- `<job>_sheet.png` beside this README: the blank, both sides, the zero, where clamps may sit, and the engraving.
- `nc/<job>/<job>_check.json`: the check. `nc/blocks/blocks_check_stock_21.0_thick.json` (the full-depth block at 21.0, review 2026-12-13, scratch build) and
  `nc/blocks/superseded/half_plate_2026-12-12/blocks_check_stock_21.0_thick.json` (the half-plate block): the block built and
  checked on the thinnest blank the rule allows (no problems; built just before the last Z-feed fix, which changes
  F words only, so its geometry and skin numbers stand; its programs are in `superseded/nc_review_attempts/`).
- `nc/<job>/<job>_sim.png`: the simulated result, top and bottom.
- `nc/<job>/<job>.json`: what the build did. `nc/<job>/build_log.txt`: its output.

## What Kai must measure first

- **The blank's width across X, to 0.1.** The turn for the second side mirrors X about the width the programs were
  built for (45 for the blocks and the fallback caps, 71.5 for the servo caps), and the bottom's X0 is the edge that is
  on the left after the turn. On a wider blank the second side lands off by the difference and cuts into the parts.
  Any other width: rebuild with `--stock W L T` before cutting either side (Rebuild, below). The first line of every
  program says so. The length along Y only has to be at least the built one, except on the servo caps' 71.5 × 137.3
  blank: there it must be 137.3 to 1, since side 1's facing stops 5.6 past the back face (a longer blank keeps a raw
  strip there, 0.5 proud, that the turned blank would rest on, the parts off the tape) and the clamp zones behind it
  are measured from it. Longer or shorter: rebuild with `--stock 71.5 L T`.
- **The oak's thickness.** Both faces of each part are faced 0.5 at least (skill, 2026-12-09: "0.5 at least"), so:
  - the block (20) needs **21.0 or more**. His 21.5 stock is the default. The full-depth block was also built and
    checked at 21.0 (review 2026-12-13, in a scratch copy: no problems, skin 2.0, faced 0.5 / 0.5; the check is
    `nc/blocks/blocks_check_stock_21.0_thick.json`, its programs were not kept: rebuild with `--stock 45 138 21.0`).
    As built, the programs want 21.5 to 0.2; anything else, rebuild with the measured size and re-run `oak_check.py`;
  - the servo cap (19.5) needs **20.5 or more**. The default is 20.5. On the 71.5 × 137.3 blank (the TOP file's
    MEASURE line): 20.3 to 20.7, run it as built, and the caps come out as much thicker or thinner than 19.5 as the
    blank is (checked at 20.3: skin 1.76); thicker than 20.7, rebuild with `--stock 71.5 137.3 T`; thinner than 20.3 it
    can't be made with 0.5 off each face, and the prep refuses it (review 2026-12-12: the line used to say "off by more
    than 0.2, rebuild", which on a thin blank sent Kai to a rebuild that refuses to run).
  The prep refuses a thinner blank. Rebuild with the measured size.
- **The servo cap's offcut.** Kai said "about 20". That can't make the servo cap to the 0.5 rule. Reading: build for
  20.5 by default, and use the 21.5 stock if the offcut is under 20.5. If he wants the offcut anyway,
  `oak_prep.py servo_caps --stock W L T --face-min 0.25` builds it at 0.25 a face, an exception the TOP file's header
  names on its own line. Not built or checked tonight.
- **After the first side:** the blank's thickness again. The bottom files are built for T − (top facing) and say so
  on their third line. Say if it is off by more than 0.2.

## Holding and zero

- **Zero:** XY0 is the blank's front-left corner and Z0 its raw top, touched off over the parts, between the front
  one and the one behind it (servo caps X23.0 Y47.4; the TOP file's first line and the sheet's red ring). For the
  bottom side, XY0 is the front-left corner as the blank now sits, and Z0 is on the raw face that is now on top. That
  face sat on the tape: peel off anything left stuck to it, at the touch-off spot above all (the page file's HAND WORK
  BEFORE). The blocks' (and the fallback caps') page file names the spot since 2026-12-13: side 1's, turned (blocks
  X22.5 Y69.0). The engraving and outline files use the same
  zero as the page file: don't move or re-zero anything between the three (their line 3 says so, since 2026-12-13).
- **Holding:** X-Fasten tape under the whole blank on a flat sacrificial board, plus clamps beside it. There are no
  tabs. The facing runs over the whole top, 3.7 past the sides and 5.6 past the ends. So nothing may sit on top of
  the blank, and anything within 6 mm of it must stand lower than the faced top less 0.5: on the second side that is
  the faced back, 1.0 lower for the blocks (20.5 on side 1, 19.5 on side 2; review 2026-12-13). **The servo caps' top:
  within 12 mm**, because the collet nut comes down to Z+1.1 in the servo pocket ("Reach"). Each header gives the
  numbers, and the sheet shows where.
- **Turning over:** like a page. X goes to W − X, and the front stays at the front. That is why the width must match.
- **The servo caps on the 71.5 × 137.3 blank** hold differently: clamps beside the blank for the first side, on the
  blank's free raw wood for the second, and the second side's Z0 is one spot on that raw wood ("A blank with room to
  spare", next).

## A blank with room to spare (servo caps, 2026-12-12)

`oak_prep.py` does this by itself when the blank is 20 mm or more bigger than the parts need across X or along Y
(`FREE_MIN`); a blank that just fits is laid out as before. The servo caps need 46.1 × 94.8; the blank is 71.5 × 137.3.

- **Layout:** the two caps along Y, as before, right wing in front, each 35 across X and 37.3 along Y, in the first side's
  front-left corner, 5.54 from the left and front faces (2 of wood past the outline's slot): right cap X5.5..40.5
  Y5.5..42.8, left cap X5.5..40.5 Y51.9..89.2. Turned like a page, they sit front-right: X31.0..66.0.
- **The first side is faced all over** (71.5 × 137.3, 33 passes, 4.1 min, was 2.0 on 47 × 95). After the turn it is the
  face the blank rests on: a raw patch left on it would stand 0.5 proud, the blank would rest on that, and the parts would
  hover 0.5 over the tape, cut unsupported and freed with no tape under them. So its clamps stand beside the blank, as on
  every other job: zones C (right of it, within 7 mm, lower than 19.5 above the bed), D (right, 7 to 20 mm out, below Z+9),
  E and F (behind it, the same). The parts sit front-left, so these are the sides away from them.
- **The second side is faced only round the parts:** from X22.96 (its own X, as it lies turned) to past the right face, and
  from past the front face to Y97.21, both the cutter's edge, 8 past the parts' boxes (`BOT_FACE_MARGIN`). Every plunge is
  in air past the front face. 22 passes, 1.9 min (the whole face would be 4.1). Nothing on that side ever cuts the rest,
  checked: the raw area (5074 mm²) is uncut after all three files, and the clamp zones and the touch-off spot with the
  zero 0.5 off in X, Y or Z too.
- **Its clamps sit ON that raw wood:** zone A, the left strip X0..10.96 (full length), and zone B, the back strip
  Y109.21..137.3 (full width), each 12 from the faced area (the collet nut is 20 across), below Z+9. `oak_check.py` finds
  no move of the second side within reach of either (no bit within 2.1, no nut within 10.5).
- **Its Z0 is the raw face at X47.2 Y102.7**, 5.5 behind the faced area: never cut on that side, full thickness under it.
  The originals zero there, and so do their restarts, so after a restart the originals carry on with the same zero (the
  INDEX says so). Keep clamps off it.
- **Rapids:** with raw wood standing to the end, the patch measures "0.3 over the wood" from the raw face, Z0, on that
  side: every rapid below Z+0.3 other than straight up is a feed (`patch_originals.py`, `face = 0`). There is no wood above
  Z0, so no rapid comes within 0.3 of it by construction. `oak_check.py` counts them (none, all four files) and its grid
  finds the least rapid clearance 0.80.
- **The sheet** (`servo_caps_sheet.png`) shows the zones, the faced area and the touch-off spot. The headers' HOLDING
  lines give the zones in numbers.
- **What it cost:** 104.4 min against 100.9 on the 47 × 95 blank (nc_time, after the patch): the first side +2.6 (its
  whole facing is 2.1 of that), the page -0.2 (the smaller facing), the outline +1.1 (more rapids below Z+0.3 made
  feeds, now that the raw face is the line). After the review: 104.3 (30.2 + 39.8 + 3.8 + 30.5), plus 6 tool loads,
  about 1 h 50 in all.
- **The thin floor** (review 2026-12-12): over each cap's servo pocket the floor is 23.8 × 13.2 (second side
  X36.6..60.4, Y8.2..21.4 and Y73.3..86.5), 1.70 thick before the page's facing and 1.20 after, with the pocket open
  under it on the tape side. The engraving's star sits on it, 0.35 deep, leaving 0.85 under the grooves. The 47 × 95
  build was the same, and the 1.2 floor is BUILD-PLAN item 6. The page and engraving files now say so on a WATCH line
  (`oak_nc.py` finds the floor from the model): watch it while the facing passes over it. Moving the star is a design
  change, not made here.

## How each part is cut

**Order, each side** (the skill's rules: one feature at a time, inner contours early, the outer one last):
1. Face.
2. T20 bores (and the servo cap's 8.5 pocket bore).
3. Inside every part.
4. Openings, and hollows that open through the outline.
5. Floors at their exact height, then inner edges.
6. A rest pass for any island still standing on a floor.
7. The 3D finish: contours on the walls, then rows on the slopes.
8. The small tools: T3 countersinks, T2 marks.
9. The outline last.

Tool loads are T20, the small bits, then T20 again.

### The block (`blocks`)

**Superseded 2026-12-13:** this is the half-plate block of 2026-12-11/12. The full-depth block is in "Full-depth blocks
(2026-12-13)" above (its setups, tools per file and hole table).

- **Front (top) side, T20, T3, T2, T20:**
  - the face;
  - the four M3 holes, bored whole from the front, 0.5 into the waste under the 6 mm plate;
  - the servo pocket, 15.9 deep from the faced front;
  - the follower head's groove (`head_relief`, 1.0 deep);
  - whatever of the lead slot the front sees (the pipeline sorts each surface by the side that sees it);
  - T3: the arm's two countersinks;
  - T2: marks for the two Ø1.6 tab pilots (drill by hand, 6.0, through the plate);
  - the outline, 6.5 deep.
- **Back (bottom) side, T20, T3:**
  - faced down to the boss floor;
  - the thin region under the plate (exact floor at 14 from the part's back);
  - the boss walls (contours);
  - the 45° bevel round the boss floor and the 1.2 tab-end chamfer (rows, "What is new");
  - T3: the columns' two countersinks;
  - all of it held 2 mm clear of the top's outline round the parts ("The skin").
- **Engraving (back cap):** `engraving/cap_back.json`, three stars, T2 filled 0.45 deep on the boss floor.
- **Outline:**
  - the outline, part by part, down to the skin (13 from the raw back, the top's outline stopped at 15);
  - then what the page held back, each stretch taken down in 1 mm levels to the depth it was planned for: the floor
    under the plate's edge, the tops of the boss walls, the chamfer rows' ends;
  - then 1 mm steps over both parts, 14 to 17.

### The servo cap (`servo_caps`)

- **Top side, T20, T2, T20:**
  - the face;
  - the Ø8.5 at the axis, bored right through from the top ("What is new");
  - the servo pocket, 18.3 deep from the faced top ("Reach");
  - the tab recesses, open through the end walls (cleared as open slots);
  - T2: marks for the three Ø2.5 leaf pilots (9.0 deep) and the two Ø1.6 tab pilots (8.85 and 9.5 deep), on the
    recess floors;
  - the outline.
- **Underside (bottom), T20:**
  - faced;
  - the flat underside and the lead slot through the end wall;
  - the waste under the 8.5 bored out up to the top's bore;
  - the 42° ramp in rows along its slope.
- **Engraving:** `engraving/cap_servo.json`, the crescent and star, T2 filled 0.35 deep on the flat underside. The
  json's x is mirrored (it is drawn seen from below). The prep undoes that and places it in the part's own frame.
- **Outline:** as the block's: down to the skin (7.25), the held-back cuts (here mostly the waste under the ramp's
  thin end, 9.9 deep at most), then 1 mm steps 8.25 to 11.25.

### The fallback oak cap (`caps`)

The 2026-12-09 job, unchanged in shape (`cap_oak.step`):
- top: T20, then T3 for the 1.0 chamfer;
- bottom: the bolt holes, the T9 hex nut pockets, then the outline right through.

It is kept buildable only in case the 6061 cap fails. **Not needed.** The T9 note from 2026-12-09 still holds: T20
can't make the pockets' R 1.0 corners.

## Readings (Kai said "stop asking me things"; each is the most sensible reading, built)

- **The pilots are T2 marks and a hand drill: the Ø1.6 and the Ø2.5** (the servo cap). **Not for the block since
  2026-12-13:** its Ø1.6 pilots are bored by T4 ("Full-depth blocks"). The brief names T2 spots for the 1.6s. For
  the servo cap's 2.5 leaf pilots it gives no method. A T2 mark saves a bit change, since T2 is already in for the
  1.6s, and it keeps the fragile corn bits out (skill, 2026-12-09: "minimizing the amount of the smaller end mills").
  The marks are 1.5 deep and 1.1 wide. The M3 screws cut their own thread in the oak pilot.
- **The engraving is its own file, run before the outline, not after it.** The task says "a separate last pass in its
  own file that can be skipped". The skill says engraving must come before any outline cut, "with no exceptions"
  (2026-12-04: once the outline was cut first, the parts moved and the star chart didn't cut). So the second side is
  three files: the page, the engraving (skip it if you like), then the outline. It is the last *carving* pass, and
  it is still its own file. Skipped or not, the tool loads are the same, and the outline file is checked both ways.
- **The left part carries the mirror image of the right's engraving.** The jsons are drawn on the right part, and the
  left part is the right's mirror. A mirrored crescent faces the other way, which keeps the pair symmetric across the
  crown.
- **The block's face order follows the brief.** The groove and the arm's countersinks are on the front, and the boss
  and the columns' countersinks are on the back. The pipeline finds which side sees each surface from the geometry,
  and it agreed with the brief.
- **The skin, and how it is kept** ("The skin"): the reviewer offered two ways, a seam that follows the part, or
  holding every bottom cut 2 mm short of the top's. Built: the second. The first can't meet both of Kai's rules on the
  block's 6 mm plate: 2 mm of skin under a top cut that stops 2 above the plate's underside leaves the top cutting only
  4 into the part, under the 5 mm the compression bit wants (skill, 2026-12-06).
- **Faces under 0.5 are an exception, not a default** ("What Kai must measure first").


## Thickness

The block is 20 and the servo cap 19.5. Both faces of each part are mating or show faces, so each is faced (skill,
2026-12-09: "Face both sides of any two-sided part, 0.5 at least"). The spare thickness is split: the top takes 0.5,
and the bottom takes the rest, down to the part's lowest face. No face is faced less than 0.5 (`FACE_MIN` in
`oak_prep.py`; `--face-min` lowers it as a named exception).

| Blank | Block: top / bottom facing | Servo cap: top / bottom facing |
|---|---|---|
| 21.5 | 0.5 / 1.0 (default, built and checked) | 0.5 / 1.5 |
| 21.0 | 0.5 / 0.5 (built and checked, the half-plate block and, 2026-12-13, the full-depth one) | 0.5 / 1.0 |
| 20.5 | refused | 0.5 / 0.5 (default, built and checked) |
| 20.0 | refused | refused (or `--face-min 0.25`, an exception) |

## Reach

T20's flutes are 17, and it sticks out 20.
- **Block** (the same on the full-depth block, 2026-12-13, plus T3 at Z-16.59 down the counterbores, "Full-depth blocks"): the deepest cut is 16.4 from the front's Z0. From the back it is 15.0 for the floors and 17.0 for the
  outline, which is 16.0 below the faced back.
- **Servo cap: its pocket is 18.3 deep from the faced top** (19.5 tall with a 1.2 floor), so its floor is 18.8 below
  Z0 with the top faced 0.5, and the program goes 0.1 lower, to Z-18.90 (as every side's deepest cut does). That is 1.9
  past the flutes. The plain shank is the same 3.175, and it runs in the slot the flutes have already cut, level by
  level. The collet nut passes 1.1 over Z0, and the check finds the wood at least 1.6 under it (the faced top is at
  Z-0.5). The header said 18.80 and 1.20 until the review of 2026-12-12; `oak_nc.py` now writes the program's own
  deepest Z there and stops if the two differ. HOLDING in that header says so: within 12 mm of the blank, lower than the faced top less 0.5. This can't
  be done from the other side: the pocket's floor closes it. The cure would be a design change, a thicker floor or a
  shorter cap, which is not mine to make. The limit is `REACH_SHANK` (18.9) in `oak_nc.py`, and nothing else uses it.
  The top is faced at most 0.5, so this is the same on any blank.

## The seam

The two sides' outlines overlap by 2 (each runs 1 past the seam, past the compression bit's ~3 mm up-cut zone).
- **Most parts:** the seam is in the middle.
- **The block:** the seam sits 15 from its back, over the boss walls, which lean out to the plate's edge. Kept on the
  full-depth block (2026-12-13): 15 from the back is the arm pocket's ceiling, so the top's outline reaches down to it
  and the back's open pocket loses only the 2 mm skin to the outline file (a seam in the middle would hold back 7).
  - The top's outline is 6.5 deep (to 15 from the raw back). The back's outline goes to 17, 16.0 below its faced face.

## The skin

Skill, 2026-12-06: "leave about 2 mm of skin round the outline for every bottom-side operation", and the free cut in
1 mm steps, last. The first build didn't: the block's plate is 6 thick and the top's outline stops exactly at its
underside, so the page's floor under the plate, which runs out over the edge, cut the ring through; the boss walls'
finish left 0.2-0.4; on the servo cap the ramp's thin end is thinner than the seam, and the inside roughing and the
underside cuts went through there. The parts were loose before the countersinks and the engraving (review, 2026-12-11).

Now (`skin.py`):
- **The zone** is the waste round the parts: outside every outline, with holes and the 8.5 bore's narrow mouth left
  out (they are inside the part).
- **The limit:** the top's cuts are simulated first. In the zone, the bottom may cut no closer than 2.0 to them, under
  the whole bit. Away from the zone the limit climbs 1 mm per mm, so no held move dives.
- **The page file** is built as before, then every T20 move (rapids down included) is held to the limit. The small
  bits are checked against it and never reach it. A held move runs beside the uncut ring, a deep side cut, so it runs
  at F300 at most (`F_HELD`): at F500 the reviewer's load sim still found 36 moves over 1.2 mm³ a turn.
- **What that holds back** is kept as stretches and cut at the start of the outline file, after the outline loops have
  opened the ring down to the skin: each stretch all the way down before the next (depth first), 1 mm a level
  through the skin and 2.5 below it, each point never deeper than it was planned, back and forth with no lift, the
  last level the planned way round (climb), nearest stretch next. A move cut shallower than planned can't overcut.
- These open the outline only where the part's edge is thinner than the skin (the block's plate, the servo cap's
  ramp end). The rest of the outline holds until the 1 mm free steps, the very last section.
- **Cost:** the page's held moves at F300, the chamfer rows now all in the page, and the held-back cuts again in the
  outline file: blocks +43 min, servo caps +36 min over the first build.
- **Checked:** wood left in the zone within 1 mm of each part after the page and after the engraving: at least 2.0 on
  the blocks, 1.96 on the servo caps (a 0.005 line simplification and the grid), nowhere through; 1.8 and 1.76 if the
  blank is 0.2 thinner than built. The check fails under 1.9, or under 1.0 on the thinner blank.

## What is new (`oak_extra.py`, `skin.py`), and three things block1's passes miss (kept from 2026-12-09)

- **The bore through an end** (`open_bore`): the servo cap's Ø8.5 breaks out of its end through a 2.9 mouth,
  narrower than T20. So the outline can't reach it, and it is bored as a pocket, with no slug (skill, 2026-12-11):
  1. a helix at r 1.0, 0.3 a turn at F300;
  2. climb circles at r 2.66, 3 mm a level;
  3. one finishing lap at full depth.

  From the top it goes through to 0.5 under the hole's lowest end. From the bottom, the waste under the hole is
  bored up to meet it. **The hole leaves two horns of oak at the end, 1.0 thick and tapering to nothing.** That is
  the design. Expect them to be fragile.
- **Slope rows** (`slope_rows`): a contour finish leaves 0.4 terraces on a 45° face. Drop-cutter rows that run along
  the face's own slope leave about 0.05 with a flat bit. Each region gets rows along X or Y, whichever its slope
  runs along, grown 1 mm into the other so the seam is cut both ways. Rows next to each other are joined at depth,
  0.3 over the higher end, instead of lifting. The walls (steeper than 65°) keep ocl_finish's contours at 0.4,
  every level cut. The skill's "contour both ways" rule is for sculpted surfaces; these are planes, and the rows
  along the slope are the pass that matters.
- **The engraving** (`engrave`): a T2 fill of each polygon. Hatch lines 0.25 apart (inside the 0.3 tip, so the floor
  is flat), then once round the polygon. The tool centre covers the polygon, exactly as the depth maps assume
  (`graphics/engravings/depthmaps.py`, `fill`).
- **From 2026-12-09, still true:**
  - **Hollows that open through the outline** (`open_slots`: the lead slots, the tab recesses). block1's inside pass
    drops them, so they are cleared by offsets from their walls, their mouth carried 3.2 into the waste.
  - **Hole plugs** in the carving model sit 0.005 inside the part's faces, so the floor passes don't steer round them.
  - **`AIR_MIN` 0.05 mm³**, so real small passes aren't dropped as air.
- **After feed_by_load** (`oak_nc.py`, review 2026-12-11):
  - **Z feeds:** no G1 asks Z for more than 600 mm/min (the Z1's limit, machine-setup.md); a straight move down
    runs at F360 at most. The controller capped it anyway, but the program now says what happens.
  - **Zero off by 0.5:** the build simulates every file with the zero 0.5 off in X, Y and Z (the skill's audit). Any
    rapid that would then meet wood becomes a feed (`deslam`): one on the blocks, none on the servo caps.
  - **Links** clear the wood within 0.5 of the bit's path too, not just under it.
  - **Entry notes** say "rapid to just over the wood, then down N at a feed" instead of block1's "N into wood",
    which read like a crash warning.


## Checks (`oak_check.py`; run on every build)

The posted files are cut in order into block1's 0.1 mm height map:
- top;
- then, turned, the page, the engraving and the outline;
- compared with the parts as designed, holes and all.

What is checked:
- **Overcut:** from either side, beyond 0.1.
- **Wood left:** on flat faces, over 0.3 on more than 0.5 mm². On the slopes, the same, reported separately.
- **The skin:** after the page and after the engraving, the wood round each part (within 1 mm, in the zone) at least
  1.9, and 1.0 with the blank 0.2 thinner than built ("The skin").
- **The outline:** cut through all round, with no bridges.
- **Through features:** openings and the 8.5 bore through; no hole through a part where none is designed; every T2
  mark at least 1.0 deep.
- **The engraving** against its own depth map, computed from the json the way the maps are. Allowed: one cell either
  way on the V's flank, where 0.1 of grid is 0.37 of depth.
- **Rapids into wood:** in each file, and in the outline file with the engraving skipped.
- **The bits:** T3's shank; the collet nut's clearance; the deepest each bit goes against its flutes.
- **Travel:** each file inside the blank plus the facing's margin, and the blank inside the Z1.
- **The same run with the zero off** by ±0.5 in X and Y and −0.5 in Z.
- **Load:** every file goes through block1's `feed_by_load.py`, the bottom ones with the files before them.

Results (2026-12-11, after the review fixes, the default blanks): **problems: none** on all three jobs.

- **`blocks`** (the 2026-12-11 half-plate build; the full-depth build's are in "Full-depth blocks"; 45 × 138 × 21.5, faced 0.5 / 1.0):
  - Overcut: none over 0.05 from either side.
  - Wood left: 95% of the top within 0.005 and of the bottom within 0.138; nothing over 0.3 on more than 0.5 mm². Slopes: 95% within 0.138, worst 0.26.
  - Skin after the page and the engraving: 2.0 at least, nowhere through (1.8 on a blank 0.2 thinner).
  - Outline through 100.0%, 0 bridges. No hole through a part.
  - Rapids into wood: none in any file, nor with the engraving skipped; the zero off by 0.5 (5 ways): none, no T3 rub.
  - Engraving: every full-depth cell reached, nothing deeper than its map, nothing cut outside it. T2 marks 1.5 deep.
  - Deepest T20 below each faced surface: top 15.9, page 14.0, outline 16.0. Travel inside the blank plus the facing.
  - On a 21.0 blank (faced 0.5 / 0.5): no problems either (`nc/blocks/superseded/half_plate_2026-12-12/blocks_check_stock_21.0_thick.json` (the half-plate block; the full-depth block was not built at 21.0)).
- **`servo_caps`**: the 47 × 95 results below are superseded; the 71.5 × 137.3 build's are in "Checks of the 71.5 × 137.3
  build", after this list. (47 × 95 × 20.5, faced 0.5 / 0.5):
  - Overcut: none over 0.05. Wood left: 95% of the top within 0.005, the bottom within 0.126. Slopes: 95% within 0.126, worst 0.20.
  - Skin: 1.96 at least, nowhere through (1.76 on a blank 0.2 thinner).
  - Outline through 100.0%, 0 bridges; both 8.5 bores 100% through.
  - Rapids: none, nor with the engraving skipped or the zero off. Collet nut at least 1.6 over the wood (the pocket).
  - Engraving as the block's. Deepest T20: top 18.4 below the faced top (the pocket, "Reach"), page 14.25, outline 16.59.
- **`caps`** (fallback, 45 × 138 × 8): no problems; nothing held (the page never comes within 2 of the top's cuts).
- **Load, by the reviewer's own simulator (`review/loads.py`), after feed_by_load:** one move over 1.2 mm³ a turn in
  the blocks' page (1.65) and one in the servo caps' top (1.50, as in the first build); the outline files at most
  0.56 and 0.70 (the first build's blocks outline had 21 moves at 1.2-1.6). block1's feed_by_load, which sets the
  feeds, reads its own simulation and finds none over 0.8 after slowing.

### Checks of the 71.5 × 137.3 build (2026-12-12)

`oak_check.py servo_caps` after `patch_originals.py servo_caps`: **problems: none.**
- Overcut: none from either side. Wood left: 95% of the top within 0.005, the bottom within 0.126; nothing over 0.3 on
  more than 0.5 mm². Slopes: 95% within 0.126, worst 0.22.
- Skin after the page and after the engraving: 1.96 at least, nowhere through (1.76 on a blank 0.2 thinner).
- Outline through 100%, 0 bridges; both 8.5 bores 100% through; no hole through a part; T2 marks 1.5 deep.
- Engraving: every full-depth cell reached, nothing deeper than its map, nothing outside it.
- Rapids into wood: none in any file, none with the engraving skipped, none with the zero 0.5 off (5 ways); no T3.
  Rapids below 0.3 over the side's highest wood (faced top; raw bottom, Z0) other than straight up: none.
- Collet nut at least 1.6 over the wood (the top's pocket), 3.43 in the outline. Deepest T20: top 18.4 below the faced
  top ("Reach"), page 14.15, outline 16.57. Travel inside the blank plus the facing.
- New with this blank: the facing round the parts covers 99.99% of its area and no raw cell; the raw area uncut;
  the touch-off spot raw to the end with full thickness under it; clamp zones: C and E room to Z-0.5 (said Z-1.0), D
  and F to Z+19.5 (said Z+9), A and B nothing within reach (said Z+9).
- Also checked on the patched files (a scratch script, `resume_menu`'s own functions): every comment one plain (...)
  with no ';' and nothing bracketed inside, no Z feed over 600, no feed over 1200, nothing down after a tool change
  before an XY move, no rapid within 0.3 of the wood in block1's grid (least 0.80).

## Rebuild

```bash
cd hardware/cnc/wing_oak
~/.local/share/crown-cad/bin/python -I oak_prep.py blocks --stock 45 138 21.5    # X across, Y long, thickness as measured
~/.local/share/crown-cad/bin/python -I oak_nc.py blocks                           # about 3 min (OpenCAMLib)
~/.local/share/crown-cad/bin/python -I oak_check.py blocks                        # exits 1 on any problem
~/.local/share/crown-cad/bin/python -I oak_sheet.py blocks
```

The same for `servo_caps` (`--stock 71.5 137.3 20.5` since 2026-12-12, T as measured), and for `caps` (the fallback). The prep stops if a part's holes, countersinks, pilots or
bores don't match what it expects (`EXPECT`), so a changed design can't be half cut. The OpenCAMLib results are
cached in `ocl_cache/`.

## Restarting after a stop (2026-12-12)

Kai, 2026-12-12: "the large side caps have started off being milled but havent finished". The Makera app on the Mac
never connected that day, so which file and which line it stopped at is not known here. Read as the blocks job (the
45 x 138 x 21.5 blank); it could be the servo caps, so both jobs have a menu of restart files, built and proven by
`resume_menu.py`, then rebuilt the same day after two reviews ("What the reviews changed", below):

**Rebuilt again after the review of the 71.5 × 137.3 build (2026-12-12, later still):** 72 restarts, all proven, the
same rows by stage and kind (new line numbers: use the new INDEX); every one starts its tool block with the XY rapid
carrying Z15.5, none has a bracket in a comment, and the TOP restarts carry the corrected REACH (18.40 deep, the nut
1.60 over their Z0). A first rebuild lost the two rows right after a tool load (TOP and outline, "outline R") because
their lift had gone into the XY move; `resume_menu.scan` now counts that move as a link. Its files are in the
scratchpad only. The menu before the review is in `nc/servo_caps/superseded/resume_71x137_before_review_2026-12-12/`.

**The servo caps' menu was rebuilt for the 71.5 × 137.3 build (2026-12-12, later).** 72 restarts, all proven: TOP 25,
page 19, engraving 10, outline 18 (same rows' logic, new line numbers: use the new `nc/servo_caps/resume/INDEX.md`; the
47 × 95 menu is in `nc/servo_caps/superseded/resume_47x95_2026-12-12/`). Its touch-off spots: the TOP restarts on the
faced top at X48.1 Y113.9; **the second side's restarts on the raw face at X47.2 Y102.7, the originals' own Z0**, which
that side never cuts ("A blank with room to spare"), so after a restart of the page or the engraving the originals run
on with the same zero (the servo-cap numbers below, X8.8 Y47.4 and "0.50 too deep", are the 47 × 95 build's).
Proven: same wood as the originals (worst 0.0000 mm), least rapid clearance in the grid 0.50, no T3 to warn about, no
';' in any comment. Longest row: 15.5% of a file's lines (the engraving from 492), 5.2 min of cutting (the page from
30401).

- **Pick the file** in `nc/blocks/resume/INDEX.md` or `nc/servo_caps/resume/INDEX.md`: per program, one row per
  restart file, by the line or the percent the Carvera showed, or by the stage it was cutting. By line, take the row
  whose range holds it, or the row before if the line is within 50 lines of the row's start (the Carvera reads ahead
  of the bit). By percent, only when there is no line number (the Controller shows played / total lines beside
  it): the Carvera's percent is a whole number, so it can be a point off, and whether it counts lines or bytes is not
  known. Find the row holding it in "% lines", "% bytes, this file" and "% bytes, run before the patch", take the
  earliest, then always the row before that one. The last column exists because a run started before the
  2026-12-12 patch (the blocks run that stopped) counted the bytes of the file before it, up to 1.1 points
  different. The second review found that rounding alone could name the row after the bit, with no read-ahead.
  The row before only cuts again, in air, what was already cut. If unsure, take the row before.
- **Stopped in the facing, or just after it** (the first row of a TOP or page file): look at the face. Any raw face
  left: rerun the original, Z0 on the raw face where the facing has not reached. None left: run the second row's
  restart, Z0 on the faced face. Never the original zeroed on the faced face: the whole side would be 0.5 too deep
  (1.0 on the blocks' back).
- **Zero:** every restart zeroes Z on the faced face, at the X Y on its line 2. That spot is the same for every
  restart of a program, in the frame between the two parts: faced oak at least 3 mm round it from the restart to the
  end of the program (so wherever in a row it stopped, and whichever row was picked), with the full thickness of the
  blank under it. Blocks top X10.1 Y68.9, back X34.9 Y68.9; servo caps top X38.2 Y47.4, underside X8.8 Y47.4. After
  an alarm, a crash, a power cut or a reset, or if the blank moved, re-zero XY at the front-left corner as the blank
  lies and Z on that spot. After a clean stop with nothing moved, XY0 holds, but Z still goes on that spot: the raw
  face the original zeroed on is cut away.
- **After restarting the page or the engraving file,** finish that side with the engraving and outline restarts marked
  FROM THE START in the index (each restart's NEXT line names them), not the originals. The originals zero on the raw
  face; with Z0 on the faced face they would cut 1.00 (blocks) or 0.50 (servo caps) too deep. After a restart of a TOP
  file, the bottom files are run as built (their zero is the raw bottom face, untouched by the top).
- **An exact line** (or percent) instead of a row:

  ```bash
  ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/blocks/blocks_TOP.cnc --line 3120
  ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/servo_caps/servo_caps_BOTTOM_page.cnc --percent 41
  ```

  It backs up 50 lines, then to the last link (a rapid lift between two passes), writes
  `nc/<job>/resume/<program>_from_<line>_<stage>.cnc`, runs every check below on it, and writes nothing if one fails.
  `--percent` takes one point less, then the earliest of the line, byte and before-the-patch byte readings. If nothing would be cut before the next tool change, it
  starts after that change instead of loading a bit for nothing. For a line in the facing or up to 50 lines past it,
  it makes no file and prints the two choices above.
- **These restarts match only today's programs** (their md5s are at the top of each index: the default 21.5-thick
  blocks build, not the 21.0 variant kept in `superseded/nc_review_attempts/`, patched as below). After any rebuild
  of a program, patch it, then rebuild the menu: `~/.local/share/crown-cad/bin/python -I patch_originals.py`, then
  `~/.local/share/crown-cad/bin/python -I resume_menu.py` (both jobs, about 10 min on this Mac).

How it is built: block1's `resume_at.py`, unchanged, run on a scratch copy of each program (it writes beside the file
it is given, so nothing lands in `nc/<job>/` but `resume/`). Round it, `resume_menu.py`:
- restarts at every link, not only after a lift to 1 mm over the top: a scratch lift goes after the link in the copy
  and resume_at backs up to it. The second sides' long stages have no lift over the top for thousands of lines (the
  blocks page's slope rows: 16 000), so resume_at alone would re-run up to a quarter of a file. Points: every stage in
  each ORDER line, every tool load, every outline level, and about every 10% inside any stage over 12% of its file;
  empty stages (passes all dropped as air) get none. 132 files: blocks 17 + 15 + 10 + 19, servo caps 25 + 19 + 10 + 17
  (TOP, page, engraving, outline). The spacing is by lines: no row is longer than 12% of its file's lines but two in
  the servo engraving (15.5% from line 492 and 13.9% from 1383, 0.1 min each). By time the longest row is 9.3 min of
  cutting (the blocks page's right-wall contours, from 24754); each index heading gives both for its program;
- names the stage the file starts with (resume_at's "was in" named the section before the restart);
- carries the original header's PARTS, HOLDING, ORDER, HAND WORK AFTER, WHAT and REACH lines, their heights moved to
  the new Z0, and adds what comes next and with which zero (the originals' own NEXT is dropped: it names the originals);
- holds the oak rules on what resume_at adds and keeps: `oak_nc.zfeed` (no Z feed over 600); `oak_nc.deslam` run
  against what is cut at the restart, with the zero 0.5 off in X, Y or Z and in X or Y with Z low together; and below
  0.3 over Z0 a rapid only ever goes straight up, every other rapid there being a feed (straight down at F360, any
  other way at F1200, which on the Z1 is the rapid's own speed). Above 0.3 the only wood is the flat faced face, so
  "no rapid within 0.3 of the wood" is true by construction, not only on block1's 0.1 mm grid;
- runs every feed move it shares with the original at the original's own feed (a feed put in by block1's re-entry or a
  rapid made a feed no longer carries on into the moves after it);
- makes the first move back down a rapid to 0.5 over Z0, then a feed at F300 or slower. Where the original's own
  entry there is a ramp, or a side cut after a feed down an open slot, that move keeps the original's feed (a ramp's
  Z rate is low); the first move that meets wood is always a feed;
- after a tool change sends nothing down before the first XY move: the spindle parks over the tool setter (the
  engraving originals' `G1 Z.. F1200` there is dropped from their restarts);
- picks one touch-off spot per program (above);
- takes the side's earlier files as cut: the page before the engraving and the outline. The outline's touch-off is
  checked with the engraving cut, and its rapids without it (more wood).

Proven for every file it writes (the numbers are in each `INDEX.md` and `menu.json`):
- the original up to the restart plus the restart, its Z put back, leaves the same wood as the whole original in
  block1's height map (within 0.05; worst 0.0000 mm), the outline's with and without the engraving before it;
- no rapid below 0.3 over Z0 but straight lifts (above that only the faced face; least grid clearance 0.40); with the
  zero off by 0.5 in X, Y or Z, or in X or Y with Z low, no rapid into wood;
- no Z feed over 600, no feed over 1200; no shared feed move faster than the original's, none slower after the
  re-entry; feed_by_load.py, rerun with what was cut before, slows nothing;
- every move of the original from the restart line on is in the restart, in order, same end point and arc centre
  (rapids made feeds count as the same move; the four servo cap 8.5-bore restarts have one rapid that ends 0.5 over
  the new Z0 instead of 1.0);
- the tool block (the bit, spindle speed and M6 that were in force) before any cut; nothing down over the tool setter;
  line 1 names the program, the restart line and the tool loads; line 2 names the Z0 surface and the program's X Y,
  flat 3 mm round it at the restart and at the end of the program, with the top side's cuts nowhere under it; every
  comment one plain (...) at the end of its line; block1's travel check.

What a restart can't do. Every depth in it is from the Z0 Kai touches off, and the facing that would have taken up a
zero error in the original is already done. That matters most for **T3's countersinks** (blocks top and back): they
come out as deep as the zero is low, and with Z0 more than 0.24 too low (0.31 into them at 0.5 low, the same with XY
0.5 off too) T3's plain shank rubs their rims. The 19 files where T3 is still to run say so in their header ("touch
off to 0.1"): the 12 blocks TOP restarts before line 4384 and the 7 blocks page restarts from 33834 on (in the
earlier page restarts the finishing passes they re-run lower the rims by the same amount). It is the one audit item
they do not pass. Since the originals were patched ("The originals' tight moves", below) their rapids below the
faced face are feeds too, so a restart runs about as long as the same stretch of the original: the outlines FROM THE
START take 26.9 min (blocks) and 29.4 (servo caps), as their originals now do; a page restart from just after the
facing about as long as the whole original.

### What the reviews changed (2026-12-12)

Two independent reviews of the first menu (`review/resume_menu_review_machine-safety_2026-12-12.md`,
`review/resume_menu_review_equivalence_2026-12-12.md`), each finding reproduced before it was fixed:
- **Touch-off spots pocketed by their own row.** resume_at puts the spot in the middle of the widest face at the
  restart, which was often a part's face that the row then pockets: in 5 files by up to 15.3 mm, and 6 more partly.
  Zeroed there after a stop late in the row, the file would have run that much too deep. Now one spot per program,
  faced to the end of it (checked again by replaying every original: no spot is cut after any restart line).
- **Rapids the 0.1 mm grid passed.** `servo_caps_BOTTOM_page.cnc` line 42051 (`G0 Z-6.138`) passes 0.21 inside the
  bit's edge through a cusp of oak 5.3 tall, at rapid, with the zero right; `blocks_BOTTOM_page.cnc` line 42621 ends
  0.10 over the wood. Both measured again by exact geometry. Now every rapid below 0.3 over Z0 that is not a straight
  lift is a feed, in every restart.
- **The exact-line form wrote restarts from inside the facing**, with a raw-face touch-off the facing had already
  passed. Now it makes none and says what to run.
- **Feeds:** an F300 from block1's re-entry carried on into T2 plunges built for F100 (`servo_caps_TOP` T2 marks).
  Now every shared feed move runs at the original's feed.
- **The engraving restarts** fed down over the tool setter right after the tool change, as their originals do. Dropped.
- **The index:** the percent columns can name different rows (take the earlier); the read-ahead in percent per
  program; a stop just after the facing; the spacing by lines and by time; the ramp sentence was wrong.
- **The exact-line form** could back up into air moves just before a tool change and load the old bit for nothing.

The originals were not changed by these reviews; they were patched afterwards, the same day (next section).

### The originals' tight moves (2026-12-12)

Kai, 2026-12-12, to "Patch those tight moves in the original oak programs too?": "Yeah, do that". `patch_originals.py`
changed the eight programs in `nc/blocks/` and `nc/servo_caps/` in place, line for line:
- **Every rapid that goes below 0.3 over the faced face, other than straight up, is a feed:** straight down at F360,
  any other way at F1200, or slower where Z would pass 600. Among them are the four the reviews measured: blocks page
  lines 42535 and 42621 (ending 0.10 over the wood), blocks outline line 7235 (0.02 into it at the bit's edge) and
  servo caps page line 42051 (0.21 into a cusp of oak 5.3 tall). Also among them are the safe-entry plunges whose
  edge the exact-geometry review found grazing the wood beside them. The facings have no rapid below 0.3 over the
  raw face, and after a facing the only wood above that height is the flat faced face. So no rapid comes within 0.3
  of the wood by construction, not only on block1's 0.1 mm grid. Rapids made feeds: blocks TOP 54, page 806,
  outline 523; servo caps TOP 85, page 209, outline 426.
- **Both engravings' line 24**, a feed down right after the tool change with the spindle parked over the tool setter,
  is now `G0 Z15.0`, the height the bit is already at.
- **Line 2's TIME note** gives the new nc_time figure.

What it costs: blocks 115.0 to 120.1 min and servo caps 97.7 to 100.9. Plunges run at F360 instead of the Z1's
600. Sideways, the Z1's rapid runs at 1200 anyway.

**Nothing else changes.** Every file keeps:
- the same line count;
- the same moves in the same order;
- every feed move at its own mode and feed;
- the same wood in block1's simulation.

`patch_originals.py` checks all of it and writes nothing if a check fails. It also checks there is no Z feed over 600,
nothing goes down after a tool change before an XY move, and each comment is one plain (...) at the end of its line.
Its report is `review/patch_originals_<job>_2026-12-12.json`, always against the backups. So a line number, or a
percent of lines, from a run of the unpatched file points at the same move, and the restart menus' rows still hold.
A percent of bytes does not: the indexes have a column for the bytes before the patch. The
menus were rebuilt from the patched files. `resume_menu.py` still counts a former rapid (its comment starts "was a
rapid") as a link and not as a cut, so the restart points are the ones they were. A first rebuild without that moved
15 rows; its extra files are in `nc/<job>/resume/superseded/from_first_rebuild_after_patch_2026-12-12/`.

The unpatched files are in `nc/<job>/superseded/<name>_before_patch_2026-12-12.cnc`. Running it again changes nothing.
After any rebuild with `oak_nc.py`, run `patch_originals.py`, then `oak_check.py` and `resume_menu.py`.

**Checked** by `oak_check.py` on both jobs: no problems, the same as before the patch apart from the times. Two
independent reviews followed, each with a skeptic per serious finding:
- `review/patch_originals_review_machine-safety_2026-12-12.md` replayed both sides on a 0.02 grid, at the right zero
  and with it 0.5 off. Every changed line is one of the kinds above. No rapid is left within 0.3 of the wood (least
  0.40). The facings cover the whole blank. The 137 rapids into wood in the backups are all feeds now. The few former
  rapids that cut (at most 0.49 mm³ each) run at F360.
- `review/patch_originals_review_equivalence_2026-12-12.md` found the same moves and feeds, and the same wood in block1's
  grid sim and an exact sim. The rebuilt restarts are equal to their originals (worst cell 7e-15 mm). The rows match the
  index Kai already had.

What they changed:
- The byte-percent column. The rebuilt indexes first gave it only for the patched files, a shift of up to 1.1
  points for a run started before the patch.
- The percent rule (above). The Carvera's percent is a whole number, which the old rule did not allow for. Kai's
  Controller shows the percent with `int()`, and the firmware's byte percent is rounded.
- The INDEX and README sentences that said a percent from an unpatched run still holds.

Left as they are:
- These are comments only:
  - About 330 safe-entry comments still say "rapid to just over the wood" where the move is a feed. They were
    already like that before the patch, or the move before them is now the feed.
  - The two engravings' FROM THE START restarts keep the original's line 24 as a no-op G0 that repeats the height
    before it. Its note's Z is moved to the restart's zero.
- `servo_caps_TOP.cnc`'s REACH note said the deepest cut is 18.80 with the collet nut 1.20 over Z0, where the program
  goes to 18.90. Fixed in the rebuild after the review of the 71.5 × 137.3 build (below).

### The servo caps' rebuild for the 71.5 × 137.3 blank (2026-12-12, later)

`oak_nc.py servo_caps` ran again, then `patch_originals.py servo_caps`, which now measures the second side of a blank
with room to spare from its raw face, Z0 ("A blank with room to spare"). Rapids made feeds: TOP 116, page 231, outline
446; the engraving's line 24 as before. 100.8 min before the patch, 104.4 after. Line counts: TOP 20462, page 45770,
engraving 1812, outline 27088. `nc/servo_caps/superseded/*_before_patch_2026-12-12.cnc` are now this build's unpatched
files; the 47 × 95 ones are in `nc/servo_caps/superseded/47x95_2026-12-12/before_patch/`, and the 47 × 95 patch report
beside them. `review/patch_originals_servo_caps_2026-12-12.json` is this build's. No run ever used these programs, so the
"% bytes, run before the patch" column of the new INDEX means nothing for them. That build, its pre-patch files and its
patch report are now in `nc/servo_caps/superseded/71x137_before_review_2026-12-12/`: the review below rebuilt it.

### The review of the 71.5 × 137.3 build (2026-12-12, later)

An independent review of the rebuilt servo caps gave seven minor findings. Each was reproduced on the files first, then
fixed in the scripts, and the job rebuilt (`oak_nc.py`, `patch_originals.py`, `oak_check.py`, `oak_sheet.py`,
`resume_menu.py servo_caps`):

1. **REACH and HOLDING said 18.80 deep and the collet nut at Z+1.20; the program goes to Z-18.900** (six moves). They
   now say 18.90, 1.90 past the flutes, the nut at Z+1.10 ("Reach"). `oak_nc.py` checks the TOP file's deepest Z
   against the note and stops if they differ. The restarts carry it moved to their Z0 (18.40, 1.60).
2. **After every M6 the first move was a G0 Z15.0 on its own** (TOP lines 24, 18032, 18101 and line 22 to 25 of the
   other three). The spindle waits over the tool setter at G53 Z-20, which is far over work Z15 (the soft limits are
   Z -102..0, the blank's top is about 20 over the bed), so that move went down before any XY move.
   **After a tool change** the Z-only moves before the first XY move are now dropped and that XY move, a rapid, carries
   their Z: `G0 X-2.087 Y-4.000 Z15.0`. The bit leaves the setter at the parked height, comes down only while it
   crosses the bed, and is never under Z15 on the way, so it crosses higher than before. (The reviewer's form, XY on
   its own line first and then Z15, can't be read by block1's simulators at the start of a program, where no Z is known
   yet.) `oak_nc.xy_first_after_m6` does it and checks every feed move keeps its mode and feed; the restarts get the
   same (`resume_menu.py`, on resume_at's `G0 Z15.5`). `resume_menu.post_m6_low`, which the patch and every restart's
   proof run, now fails any Z move there, not only one below Z15. The skill's `machine-setup.md` ("make that move high,
   Z15") is unchanged: still true, and outside this folder.
3. **MEASURE** sent a thin blank to a rebuild the prep refuses, and "at least 137.3 along Y" let a long blank keep a raw
   strip at the back. It now says: 137.3 along Y to 1, else rebuild with its length; 20.3 to 20.7 thick, run as built;
   thicker, rebuild; thinner, it can't be made with 0.5 off each face ("What Kai must measure first").
4. **Side 1's Z0 had no spot**, and side 2's Z0 is on the face that sat on the tape. Side 1 now touches off at X23.0
   Y47.4, between the two caps (first line, sheet). The page file's HAND WORK BEFORE says to peel off any tape stuck to
   the face now up, at X47.2 Y102.7 above all.
5. **The thin pocket floor** under the page's facing and the engraving: not changed (design, BUILD-PLAN item 6); the
   page and engraving files have a WATCH line ("A blank with room to spare", "The thin floor").
6. **Square brackets inside comments**: none of the programs in Makera Studio's GCodes folder has one (only its own
   `;@MKR` lines do). Every comment is now plain text: the asides that were in brackets are set off by commas
   (`oak_nc.plain_lines`), in the originals and the restarts; the patch's and the restarts' comment checks refuse a
   bracket or a ';' inside a comment.
7. **Numbers in the documents**: BUILD-PLAN's total (now about 1 h 50: 104.3 min plus 6 tool loads), this README's
   second-side figure, and the T2 mark comments, which now give the depth to 0.01 as HAND WORK AFTER does (8.85, not
   8.8).

Checked after the rebuild: `oak_check.py servo_caps`, **problems: none**, the same numbers as before the review (overcut
none; skin 1.96, 1.76 on a blank 0.2 thinner; outline 100% through; rapids into wood none, with the engraving skipped or
the zero off; collet nut at least 1.6 over the wood; deepest T20 on the top Z-18.90, the nut at Z+1.10; the raw area,
the touch-off spot and the clamp zones as before). The rule script on the patched files: no bracket or ';' in any
comment, Z feeds at most 600, feeds at most 1200, no Z move after an M6 before the first XY move, no rapid within 0.3 of
the wood in block1's grid (least 0.80), no rapid meeting wood. The skill's `fixture_check.py` with the blank at bed
X20 Y20 and X100 Y60 and the side-1 clamps at their limits: no issue, the moves from the tool setter included (at bed
X10 the blank sits on the L-bracket's arm, which is the placement, not the program). Rapids made feeds by the patch:
TOP 116, page 231, outline 446, the engraving none (its line 24 is gone). Line counts: TOP 20459, page 45770 (a WATCH
line in, a tool-change line out), engraving 1810, outline 27087. `nc/servo_caps/superseded/*_before_patch_2026-12-12.cnc`
are this build's unpatched files (none for the engraving, which the patch no longer changes).

## Open

- Kai's measured stock sizes for each job, the width above all. The servo caps' 71.5 × 137.3 blank is built for 20.5
  thick: measure it.
- ~~The wing blocks are done in metal (Kai, 2026-12-12)~~ superseded 2026-12-13: the full-depth oak blocks are wanted.
  Their blank, 45 × 138 × 21.5, is the default until Kai measures: the width to 0.1, the thickness 21.0 or more.
- **The arm pocket's square inside corners** (full-depth block): T20 leaves R 1.59 in them, 14 deep, and no bit on hand
  reaches that deep with a smaller radius. If the printed arm has sharp corners there, round them by about 1.6, or the
  CAD gets corner reliefs (not mine to change: `wings.py`, `arm_nest`). Also a lip about 0.1 wide and 0.4 high along
  the deep step's walls at its floor (review 2026-12-13): the wall contours stop at Z-14.6 (0.2 short of the top's
  outline, "The skin") and the exact floor at Z-14.99 keeps 0.1 off the walls. Break the arm's edges 0.4, or pare the
  lip. The outline file's HAND WORK AFTER says both.
- **The +y tab pilot** of each block opens into the lead slot in the design. It is bored 5.0 from the front, leaving 1.0
  of oak over the slot. It stays: the M2 x 6 the pilots take ends 1.5 short of the pilot's floor, so nothing goes
  through it, and the slot's ceiling stays closed over the lead (the outline file's HAND WORK AFTER says so).
- **The pilots stop at 5.0 of 6.0** (T4's flutes). Use M2 x 6 (3.5 into the oak), not the CAD's x 8 (5.5, past the
  pilot); the CAD's BOM still says x 8 (`hardware/cad/wings/`, not mine to change). A longer 0.8 bit
  would take them to full depth.
- **The servo cap's pocket depth versus T20's flutes** ("Reach"). It is built and checked. A design change (floor or
  height) would remove it.
- **The second sides are long** (blocks 76.5 min with the engraving, 101.4 for the whole job; servo caps 69 min
  before the engraving). The skin's held moves and
  their replay are most of the growth. A faster way would cut the ring to the skin depth before the edge passes, so
  they don't side-cut fresh ring; that goes against "outline last" (2026-12-04), so it is not built.
- The fallback cap's nut pockets still need T9, or pockets widened to about AF 6.1 for T20. Not needed while the
  6061 cap is used.

