# Review: the patched originals and the rebuilt restart menus, equivalence (2026-12-12)

This review covers two things. First, the 8 programs that `patch_originals.py` patched in place
(`nc/blocks/blocks_*.cnc`, `nc/servo_caps/servo_caps_*.cnc`), checked against their backups in `nc/<job>/superseded/`.
Second, the restart menus that `resume_menu.py` rebuilt from them (`nc/<job>/resume/`, second rebuild, log
`rebuild_menu2.log`), checked against the copies taken before the rebuild.

I changed nothing in `nc/`, `resume/` or any `.py` here. This file is the only one I wrote in the folder. My scripts and
outputs are in `/private/tmp/claude-501/s/586082512404/scratchpad/review_b/`. Each script has its own G-code parser
(`p1_parse.py`), which cuts each line at the first `(` or `;` as the controller does. Smoothie modal rules apply: an F on
a G0 line sets the seek rate, and on G1/G2/G3 the feed rate. I also ran a second reading in which one F covers both,
and it gives the same results. I used the earlier reviewers' `esim.py` (exact swept volume at 0.1 mm cell centres) and
block1's `nc_sim` as simulators. I never used patch_originals' own checks. The only places I imported `resume_menu.py`
were to compare its link and pick results on the backup against the patched file. Three files in that folder
(`p1_lines.py`, `p1_lines_*.json`, written at 11:14) were there before I started. They are not mine and I did not use
them.

State reviewed: the INDEX.md files from 11:18:13 (blocks) and 11:20:49 (servo caps), plus their menu.json and restart
files. `resume_menu.py` changed again at 11:22:34 and `README.md` at 11:23:32, after the rebuild. Finding 1 covers what
that means.

## Verdict

- **Part 1, the originals: correct.** All 8 files have the same line count. Every line has the same move (end point,
  arc centre, G3 direction; there is no G2). Every original feed move has the same mode and feed. The only
  rapid-to-feed changes are the noted conversions. Block1's grid and the exact sim give the same wood on both sides, in
  order: 0.0 difference in every cell. There is one deliberate exception: line 24 of each engraving, which is now a
  no-op G0 Z15.0. So a line number N from a run of the unpatched file is the same move as line N of the patched file.
  The nc_time figures match line 2, the README "Times" table and "The originals' tight moves".
- **Part 2, the rebuilt menus.** The rebuild exited 0, with 132 ok and 0 failed. The same 61 + 71 files exist with the
  same names, restart lines, lines 1 and 2, row line ranges, % lines, stage, bit and Z0 columns. There is no extra
  `.cnc`. The md5s are today's files. The WAS_RAPID rule reproduces the old restart points exactly. Every byte that
  differs is explained. Every restart, replayed after the patched original's prefix from the side's real start, matches
  the whole patched original: the worst cell is 7.1e-15 mm (float rounding).
- **One real problem: the "% bytes" column and the claim about it** (finding 1). The rebuilt INDEX.md files give byte
  percents of the patched files. They differ from the INDEX.md Kai already has by up to 1.1% of a file. The new
  "## The originals" section says a percent from a run before the patch still points at the same move and the rows
  still hold. That is not true for a byte percent. Using the new index with a byte percent from the run that stopped
  today can name a row that starts up to 64 lines (servo caps TOP) or 75 to 85 lines (servo caps outline) after the
  bit. A later `resume_menu.py` edit adds a "run before the patch" column, but the INDEX.md files on disk do not have
  it yet.

## Findings (most severe first)

### 1. The rebuilt INDEX's "% bytes" is the patched files' bytes; a percent from the unpatched run that stopped can name a row after the bit (part)

The patch made 1 to 1463 lines per file longer (106 or more outside the engravings) (blocks page: 1699779 to 1751077 bytes). The line count stayed the
same, so line numbers and "% lines" still hold. The share of bytes up to a given line moved, though: by up to 0.895%
(blocks TOP), 0.861% (blocks page), 0.532% (blocks engraving), 1.133% (blocks outline), 0.334% / 0.476% / 0.265% /
0.367% (servo caps TOP, page, engraving, outline). `resume_menu.py` rebuilt the "% bytes" column from the patched
files. Compared with the INDEX.md from before the rebuild (the one Kai has), the "% bytes" ranges differ in 15/11/9/17
rows (blocks) and 20/17/9/14 rows (servo caps), by up to 0.9 / 0.8 / 0.5 / 1.1 and 0.3 / 0.5 / 0.3 / 0.3 points. The
"Saves" column also changed (expected: the originals take longer now). So the rows do not match the old index exactly.

What it does. I modelled INDEX step 3 as written: find the row by % lines and by % bytes, take the earlier, and take
the row before if within the heading's read-ahead percent. The bit is at line L and the Carvera shows anything up to
50 lines ahead (sampled every 5), as a byte percent of the file that was running. I counted the stops that land on a
row starting after the bit (so lines are skipped). The facing rows are left out (their own rule applies).
`p2_pct.py`, exact percent:

| Program | old INDEX, unpatched run (today's stop) | **new INDEX, unpatched run** | new INDEX, patched run | old INDEX, patched run |
|---|---|---|---|---|
| blocks_TOP | 58 bit lines, worst 11 lines | 18, worst 12 | 79, worst 19 | 354, worst 55 |
| blocks_BOTTOM_page | 1, worst 1 | 1, worst 1 | 0 | 0 |
| blocks_BOTTOM_engrave | 10, worst 10 | 8, worst 8 | 10, worst 10 | 12, worst 12 |
| blocks_BOTTOM_outline | 23, worst 9 | 0 | 50, worst 14 | **998, worst 199** |
| servo_caps_TOP | 80, worst 17 | **444, worst 64** | 91, worst 15 | 189, worst 29 |
| servo_caps_BOTTOM_page | 0 | 0 | 0 | 0 |
| servo_caps_BOTTOM_engrave | 19, worst 12 | 11, worst 9 | 17, worst 12 | 25, worst 14 |
| servo_caps_BOTTOM_outline | 22, worst 14 | **245, worst 75** (85 with the percent to 1 decimal) | 32, worst 15 | 80, worst 27 |

Example (servo caps TOP). In the old index, row 14527 starts at 75.4 % bytes; in the new one it starts at 75.1. The
bit is at 14463 (edges_L) and the Carvera shows 14513, which is 75.35 % of the unpatched file. The new index gives row
14527 (walls_R), so lines 14463 to 14526 (the L part's inner-edge finish) are never cut. The old index gives 12823, the
right row. Each index is right only for runs of its own file version. The two crossed cases (bold) are wrong by up to
64, 85 and 199 lines.

The text that is not true:
- INDEX.md "## The originals" (and the code that writes it, `resume_menu.py` line 1400): "a line or percent the Carvera
  showed for a run of the file before the patch still points at the same move, and the rows below still hold". This
  holds for a line and for % lines, not for % bytes. "each file has the same lines" means the same line count and
  numbers; the line contents changed.
- README "The originals' tight moves" (line 495): "So a line or percent the Carvera showed for a run of the unpatched
  file points at the same move, and the restart menus' rows still hold."

State of a fix in progress. `resume_menu.py` (11:22:34) now has `pre_bytes()` and an INDEX column "% bytes, run before
the patch", and step 3 says to take the earliest of the three. `--percent` also takes the pre-patch bytes into account.
README (11:23:32) already tells Kai the index has that column. **The INDEX.md files on disk (11:18 and 11:20) do not
have it** (`grep -c "run before the patch"` gives 0 for both). In principle that column fixes the unpatched-run case:
the earliest of three is never later than the old index's pick. The menus need regenerating, and the regenerated
INDEX and its "## The originals" sentence need checking again. Until then: for today's stop, use the line number, or
the old INDEX.md Kai has for a byte percent.

Reproduce: `~/.local/share/crown-cad/bin/python -I p2_index.py` (row diffs and shifts), `... p2_pct.py` (the table,
first three columns), `... p2_pct2.py` (last column).

### 2. Pre-existing: the read-ahead allowance is a % of lines, too small when counting bytes (part, pre-existing)

Even with the index that matches the file version, the percent lookup can name a row 9 to 17 lines after the bit
(exact percent; up to 24 with the percent read to 1 decimal). See the first column above: servo caps TOP worst 17
(bit at 125, row 142, the 8.5 bore R not finished), servo caps outline 14 (24 to 1 dp), blocks TOP 11, engravings 10
to 12. The heading gives "50 lines is x%" of lines. Where lines are longer than average, 50 lines is a bigger share of
the bytes. Step 4 ("if unsure, take the row before") covers it only if Kai is unsure. A fix: give the read-ahead per
column, or simply back up one more row for a percent.

### 3. 330 safe-entry comments still say "rapid to just over the wood" where that move is now a feed (doc)

The patch reworded the safe-entry comment only where the move after it was the converted plunge. In 330 places the
comment follows a converted sideways approach (`G1 X.. Y.. F1200 (was a rapid...)`) and then a G1 plunge or ramp. The
comment still says "rapid": blocks TOP 12, page 189, outline 87; servo caps TOP 18, page 16, outline 8 (e.g.
`blocks_TOP.cnc` lines 488/489). The restarts inherit them (e.g. `blocks_BOTTOM_outline_from_12096` line 29). This is
comment-only. The line itself carries "(was a rapid...)". `... p1_stale_comments.py`.

### 4. INDEX "What was proven" now reads as if no restart line is a former rapid (nit)

"Every other rapid there is a feed ... (0 lines over the 61 files)" (71 for servo caps). The count is of lines
`resume_menu.py` converted. Now the originals carry the conversions, so the restarts hold 13153 (blocks) and 7780
(servo caps) such feed lines (`grep -c 'feed below 0.3 over the faced face)'`), against 13135 and 7770 converted
before. Servo caps also says "(1 lines had it put back". "After a tool change ... none was in the originals" is true
of the patched originals. The two engraving FROM THE START restarts still carry the old line 24 as a no-op (finding 5).

### 5. Engraving FROM THE START: the old line 24 is now a kept no-op whose note is shifted to the restart's zero (nit)

`blocks_BOTTOM_engrave_from_22` line 27 is now `G0 Z16.000 (was G1 Z0.500 F1200: down over the tool setter ...)`, and
`servo_caps_BOTTOM_engrave_from_22` line 27 is `G0 Z15.500 (was G1 Z0.500 F1200 ...)`. Before the rebuild these lines
were dropped (menu.json `setter_moves_dropped` 1 to 0). Each repeats the G0 on the line before it, so it does not
move. The Z in the note was moved to the restart's zero, so it reads `Z0.500` where the original says `Z-0.500`
(blocks) or `Z0.000` (servo caps). Harmless.

## Part 1: the originals against their backups

`p1_compare.py` compares every line with my own parser. "Moves" means lines with an X, Y or Z word. "F added" means
feed lines that got an F word because a conversion before them set another feed.

| File | Lines | Moves | Rapids made feeds (down F360 / sideways F1200) | F added | Lines changed | Per-line problems | Low rapids left |
|---|---|---|---|---|---|---|---|
| blocks_TOP | 6245 = 6245 | 6046 | 54 (40 / 14) | 17 | 106 | 0 | 0 |
| blocks_BOTTOM_page | 64318 = 64318 | 63597 | 806 (416 / 390) | 279 | 1463 | 0 | 0 |
| blocks_BOTTOM_engrave | 798 = 798 | 766 | 0 | 0 | 1 | line 24 only | 0 |
| blocks_BOTTOM_outline | 19515 = 19515 | 19255 | 523 (250 / 273) | 97 | 729 | 0 | 0 |
| servo_caps_TOP | 19691 = 19691 | 19489 | 85 (57 / 28) | 36 | 168 | 0 | 0 |
| servo_caps_BOTTOM_page | 45053 = 45053 | 44722 | 209 (190 / 19) | 137 | 521 | 0 | 0 |
| servo_caps_BOTTOM_engrave | 1812 = 1812 | 1780 | 0 | 0 | 1 | line 24 only | 0 |
| servo_caps_BOTTOM_outline | 26429 = 26429 | 26234 | 426 (253 / 173) | 103 | 637 | 0 | 0 |

- **Same moves, line for line.** On every line, the move/no-move status, end point and arc centre are identical, and
  so is the code of every non-move line. The exception is line 24 of the engravings. It changed from `G1 Z-0.500 F1200`
  (blocks) or `G1 Z0.000 F1200` (servo caps) to `G0 Z15.0`, at an unknown XY over the setter right after the M6, the
  same height as line 21. Line 25 (`G0 Z15.0`) is unchanged. No later line used line 24's F1200: line 27 sets F100.
  So the line-N mapping holds for every move.
- **Feeds.** Every line that was a feed move has the same mode and feed in force, under both F readings. No G0 line
  has an F word, in the backups or the patched files.
- **Conversions.** Every rapid-to-feed line carries "(was a rapid: a feed below 0.3 over the faced face)". The counts
  match README and the patch report. Every converted move went below 0.3 over the faced face (face −0.5 on the tops,
  −1.0 on the blocks bottom, −0.5 on the servo caps bottom) and was not a lift. Straight down is F360; every other
  move is F1200 with Z at most 600. No rapid is left below that height other than a straight lift. Inside the facings,
  no rapid goes below 0.3 over the raw face, in the backups or the patched files.
- **Other changes.** All other changed lines are the line-2 TIME note and safe-entry comment rewordings (34 / 377 / 0 /
  108 / 46 / 174 / 0 / 107). Each reworded comment is above a converted plunge (`p1_comments.py`: no "down ... at a
  feed" comment is followed by a G0). The 27 + 14 page comments still saying "rapid" have a real G0 after them that
  ends 0.38 to 0.70 (blocks) or 0.40 to 0.80 (servo caps) over the faced face, so they are correct. Every changed line
  has one plain (...) at its end. No `;` comes before a `(` and no code follows a `)` in any file. Files are ASCII with
  no CR, and the trailing newlines are unchanged.
- **The four measured lines are now feeds:** blocks page 42535 and 42621 (`G1 Z-14.200 F360`), blocks outline 7235
  (`G1 Z-12.849 F360`), servo caps page 42051 (`G1 Z-6.138 F360`).
- **Same wood** (`sim_p1.py`, each side in order: top, then page, engraving and outline): block1's grid (nc_sim.moves
  plus nc_sim.cut) and esim both give 0.0 maximum difference in every cell after every file. On the backups, esim finds
  the rapids into wood that the earlier review found (blocks 4 / 23 / 0 / 7, servo caps 6 / 8 / 0 / 3, least clearance
  down to −15.05, edge grazes). On the patched files it finds none: least clearance 0.8 / 0.505 / 0.8 / 0.8 (blocks) and
  0.8 / 0.4 / 0.8 / 0.8 (servo caps). Block1's grid finds none in either.
- **Times.** nc_time on each file: blocks 17.7→18.0, 70.4→73.1, 2.1→2.1, 24.8→26.9 (115.0→120.1); servo caps
  27.0→27.7, 39.0→40.0, 3.8→3.8, 27.9→29.4 (97.7→100.9). These equal line 2 of every file, the README Times table, the
  "115.0 to 120.1 / 97.7 to 100.9" sentence, and the second sides' 95.2→100.0 and 66.9→69.4. My own time model
  (`p1_time.py`) gives the same increases to 0.1 min (+0.30, +2.71, 0, +2.12; +0.62, +1.02, 0, +1.52).

## Part 2: the rebuilt menus

- **Rebuild.** `rebuild_menu2.log`: blocks "61 ok, 0 failed", servo caps "71 ok, 0 failed", then `exit 0`. There are
  no other lines than these, the scratch paths and the 132 "ok" lines.
- **menu.json** (`p2_menu.py`): all 61 + 71 `ok: true` with empty `fails`, and `equal_worst_mm` is 0.0 everywhere.
  `low_rapids_made_feeds` totals 0 (was 13135 / 7770). Program md5s, line counts and `t_orig` match the files today.
- **INDEX.md** (`p2_misc.py`, `p2_index.py`): the 4 + 4 md5s are today's patched files. Line 5 of all 132 restarts
  names today's md5. Rows: 18/16/10/19 and 26/20/10/17, the same as before. Line ranges, files, % lines, "It starts
  with", bit and Z0 are identical. "% bytes" and "Saves" differ (finding 1).
- **Files.** The same 61 and 71 names. There is no extra `.cnc` in `nc/<job>/resume/`. The first rebuild's 9 + 6 extra
  files are in `resume/superseded/from_first_rebuild_after_patch_2026-12-12/`.
- **WAS_RAPID** (`p2_links.py`, `resume_menu.scan`/`pick`/`first_cut` on the backup and on the patched file):
  - The links are identical for every TOP, page and outline (818, 905, 379; 571, 455, 332).
  - The engravings gain one link at line 24 (the new `G0 Z15.0` lift), which moves no point.
  - The restart points and file names are identical in all 8 programs. First cuts are identical except in the
    engravings, where line 24 is no longer a cut. Nothing changes as a result.
  - With the note stripped, the points move in blocks page and outline and servo caps page and outline. That is the
    first rebuild's 15.
  - 17 restart lines now begin with a former rapid: blocks page 33834, 53256; blocks outline 4500, 6385, 8276, 10191,
    12096, 13998, 14993, 16322; servo caps page 42249; servo caps outline 4078, 6928, 9431, 14777, 17309, 21937. Each
    follows a lift.
  - Their re-entry now goes down at F300 to the lift's height over the lift's XY, then runs the former rapid as the
    original's own feed. For example, `blocks_BOTTOM_outline_from_6385` has `G0 Z0.500`, `G1 Z-0.256 F300`,
    `G1 X35.950 Y14.138 F1200`, `G1 Z-12.800 F360`. Before, it moved at safe height and plunged at F300.
  - Replayed from the real state at the restart line, the re-entry of every restart cuts no wood (`p2_head.py`: 168
    restart/start cases, 0 mm³). The WAS_RAPID change therefore starts no restart at a bad place.
- **Every differing byte, new restart against old copy** (`p2_bytes.py`, `p2_timenotes.py`):
  - Line 5 md5: 132 files.
  - Line 3 TIME: 112 files. Only the whole file's time and the saving changed; each restart's own time is the same in
    all 132.
  - Note "(was a rapid: a feed below 0.3 over Z0)" changed to "... over the faced face" on otherwise identical code:
    20905 lines.
  - Safe-entry comment reworded: as in the originals.
  - Head (lines 25 to 31) only, as a consequence of the patch:
    - The 17 re-entries above. Of these, 8 now feed down to the lift height first, and 9 keep the former rapid in
      place of a safe-height G0.
    - In 19 files a `G0 Z0.800`/`Z1.500`/`Z2.000` (the lift height) was added before `G0 Z0.500`. It is above 0.3 over
      Z0 and only rapids in air.
    - The two engraving FROM THE START no-ops (finding 5).
    - In `servo_caps_TOP_from_17448_T2_marks`, three M2 pilot spots changed from `G0 Z1.000` + `G1 Z-1.450 F300` to
      the original's own converted `G1 Z-1.450 F360`. That file is 3 lines shorter (2273 to 2270), and menu.json
      `feeds_put_back` went from 3 to 0.
  - Nothing else. Line 1 and line 2 are identical in all 132 files.
- **Equivalence against the patched originals** (`p2_replay.py`, esim). For each restart I replayed the original from
  the side's real start up to the restart line, then the restart with its Z shift (line 2) undone, and compared that
  with the whole original from the same start. Real start:
  - top: uncut;
  - bottom: the top's finished cut carried as a floor in the mirrored column, so the wood is the material between the
    bottom surface and that floor;
  - engraving: after the page;
  - outline: after page and engraving, and after the page only.

  Worst cell difference per program:

| Program | Restarts | Worst cell, wood cells | Worst, all cells | Worst wood thickness | Cells over 0.05 | Least rapid clearance over wood |
|---|---|---|---|---|---|---|
| blocks TOP | 17 | 0 | 0 | 0 | 0 | 0.50 |
| blocks BOTTOM_page | 15 | 1.8e-15 | 1.8e-15 | 3.6e-15 | 0 | 0.50 |
| blocks BOTTOM_engrave | 10 | 0 | 0 | 0 | 0 | 0.50 |
| blocks BOTTOM_outline (with / without engraving) | 19 | 0 | 0 | 0 | 0 | 0.50 |
| servo_caps TOP | 25 | 0 | 0 | 0 | 0 | 0.50 |
| servo_caps BOTTOM_page | 19 | 3.6e-15 | 3.6e-15 | 3.6e-15 | 0 | 0.40 |
| servo_caps BOTTOM_engrave | 10 | 0 | 0 | 0 | 0 | 0.50 |
| servo_caps BOTTOM_outline (with / without engraving) | 17 | 7.1e-15 | 7.1e-15 | 7.1e-15 | 0 | 0.50 |

  The same replay in block1's grid (`p2_grid.py`) gives a worst of 0 / 1.8e-15 / 0 / 0 (blocks) and 0 / 1.8e-15 / 0 /
  7.1e-15 (servo caps). Every file name matches its line 1, and there are no plunges at an unknown XY.

  Is the replay sensitive enough? When I gave a restart the wrong Z shift (0.50 instead of 1.00), it showed 0.5 mm in
  31189 cells. A height map cannot see a dropped intermediate pass that a later, deeper pass covers. Two 30-line drops
  showed no wood difference.
- **Move alignment** (`p2_moves2.py`) covers what the height map cannot see. For every restart, the patched original's
  moves from the restart line on appear in order, with the same end point and arc centre (Z shift undone). The only
  exceptions are the head (re-entry, at most the first 12 moves) and the `G0 Z20` park lines. The restarts write those
  as `Z20.000` in their own frame, which puts the bit 0.5 or 1.0 lower than the original's park; this is not new and
  is harmless. The aligned feed moves keep the original's feed, except the first plunge after the re-entry, which runs
  at F300 instead of F360 (slower). The same alignment finds the 31 dropped moves in both mutants.
- **The new "## The originals" section.** These claims are true:
  - no rapid below 0.3 over the faced face but straight lifts;
  - nothing goes down after an M6 before an XY move (checked in all 8 originals and all 132 restarts);
  - same line numbers and the same cuts;
  - a line number from an unpatched run points at the same move;
  - the backups are where it says.

  This claim is not true: "a ... percent ... still points at the same move, and the rows below still hold", for a byte
  percent (finding 1).

## Reproduce

All scripts are in `/private/tmp/claude-501/s/586082512404/scratchpad/review_b/`. Run each with
`~/.local/share/crown-cad/bin/python -I <script> [job]`, one job per process where a job is taken.

| Check | Script | Output |
|---|---|---|
| Part 1, line for line | `p1_compare.py` | `p1_compare.json` |
| Part 1, comments | `p1_comments.py`, `p1_stale_comments.py` | printed |
| Part 1, sims | `sim_p1.py blocks`, `sim_p1.py servo_caps` | `sim_p1_<job>.json` |
| Part 1, times | `p1_time.py`; `../block1/nc_time.py` on each file and backup | printed |
| menu.json | `p2_menu.py` | printed |
| md5s, post-M6, restart times | `p2_misc.py` | printed |
| INDEX rows, byte shifts | `p2_index.py` | `p2_index.json` |
| Percent lookup model | `p2_pct.py`, `p2_pct2.py` | `p2_pct.json`, `p2_pct2.json` |
| Links and picks | `p2_links.py <job>` | printed |
| Byte diffs, restart against old copy | `p2_bytes.py`, `p2_timenotes.py` | `p2_bytes.json` |
| Equivalence replay, exact | `p2_replay.py <job>` (8 workers, about 2 min) | `p2_replay_<job>.json` |
| Equivalence replay, block1 grid | `p2_grid.py <job>` | `p2_grid_<job>.json` |
| Re-entry wood | `p2_head.py <job>` | `p2_head_<job>.json` |
| Move alignment | `p2_moves2.py` | `p2_moves2.json` |
| Mutants | files in `mutants/`, run through `p2_replay.one` | printed |
