# Restart files: `blocks` (oak block, 45 x 138 x 21.5 blank)

Built 2026-12-13 07:13 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). Kai, 2026-12-12: the job started on the machine and did not finish, and which file and line it stopped at is not known. So every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file's lines inside long stages. Rebuilt after two reviews the same day (README, "What the reviews changed").

## How to pick

1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or the stage it was cutting.
2. **By line:** take the row whose range holds the line. The Carvera reads ahead of the bit, taken here as up to 50 lines: if the line is within 50 lines of a row's start, take the row before.
3. **By percent:** use the line number instead whenever you have it (the Controller shows played / total lines beside the percent). The Carvera's percent is a whole number, so it can be a point off either way, and whether it counts lines or bytes is not known. With only a percent: find the row holding it in "% lines", in "% bytes, this file" and in "% bytes, run before the patch" (a run started before 2026-12-12 11:07, like the wing blocks run that stopped that morning, counted the bytes of the file before `patch_originals.py` made some lines longer), take the earliest of those rows, and then **always take the row before that one**, not only near a row's start (review 2026-12-12: rounding alone can name the row after the bit, with no read-ahead at all). The row before only cuts again, in air, what was already cut.
4. If unsure, take the row before: it only cuts again, in air, what was already cut.
5. **Stopped in the facing, or within 50 lines after it** (the first row of a TOP or page file, or the start of the row after it): look at the face. If any raw face is left, the facing had not finished: run the original, Z0 on the raw face where the facing has not reached, as its header says. If none is left, the facing finished: run the second row's restart, Z0 on the faced face. Never run the original zeroed on the faced face: it would cut the whole side 0.50 too deep (1.00 on the second side).
6. **Zero.** If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the blank lies, and Z on the surface the row names (line 2 of the file, with an X Y to touch off at). If it was stopped cleanly and nothing moved, Z still goes on that surface: these files zero on the faced face, not on the raw face the original zeroed on (that face is cut away). The X Y is the same for every restart of a program: faced oak at least 3 mm round it from the restart to the end of the program, whichever row was picked, with the full thickness of the blank under it.
7. Load the bit the row names and run the file. Then carry on with the job: each restart's header ends with a NEXT line.
8. **After restarting the page or the engraving file** (so Z0 is now on the faced face): run the engraving and the outline from the rows marked FROM THE START, not the originals. The originals zero on the raw face, which the page faces away: with Z0 on the faced face they would cut 1.00 too deep.
9. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/blocks/<program>.cnc --line N` (or `--percent P`, which takes one point less, then the earliest of by lines, by bytes and by the bytes before the patch). It backs up 50 lines, then to the last link, skips a tool load that cuts nothing, writes the file here and runs every check below on it. It makes no file from inside the facing: it says what to run instead, as in 5.

The ranges are the original file's own line numbers. "% lines" is the share of its lines; "% bytes" the share of its size (of the file as it is now; "% bytes, run before the patch" of the file before the patch). The spacing of the restarts is by lines: each heading gives the longest re-run in lines and in minutes.

## The programs these restarts are for

These match only these files (the ones in `nc/blocks/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py blocks`).

| Program | Lines | md5 | Time (nc_time) |
|---|---|---|---|
| `blocks_TOP.cnc` | 6583 | `16e128b2f8fe5a759cf64e73bfced3a6` | 23.9 min |
| `blocks_BOTTOM_page.cnc` | 33492 | `b1617169813ba853fabc427168a22677` | 55.5 min |
| `blocks_BOTTOM_engrave.cnc` | 1871 | `b7b919bf5888f32871e948d59952f91c` | 4.9 min |
| `blocks_BOTTOM_outline.cnc` | 6749 | `2932a6ce3415455cfd4bb12802065274` | 15.3 min |

These are the default 21.5-thick build (blank 45 x 138 x 21.5; the bottom files say "built for the blank 21.00 thick after the top's facing"). The 21.0-thick variant that was also built and checked is NOT in `nc/blocks/`: its programs are in `superseded/nc_review_attempts/blocks_stock_21.0_variant/` (different md5s and line counts) and only its check, `blocks_check_stock_21.0_thick.json`, sits in `nc/blocks/`. No restarts were made for it.

## The originals

Patched on 2026-12-12 by `patch_originals.py` (Kai: "Yeah, do that"), so they keep the same rules as these restarts: no rapid goes below 0.3 over the faced face other than straight up (over the raw face, Z0, on a second side faced only round the parts; those are feeds now), and nothing goes down after a tool change before the first XY move (the engravings' line 24 was a feed down over the tool setter; it now stays at the height the bit is already at). Every change was made in place: each file has the same lines, the same line numbers and the same cuts, so a line number, or a percent of lines, from a run of the file before the patch still points at the same move, and the rows below still hold. A percent of bytes from such a run does not: the patch made some lines longer, so look it up in the column "% bytes, run before the patch". The files before the patch are in `nc/blocks/superseded/*_before_patch_2026-12-12.cnc`.

## `blocks_TOP.cnc` (6583 lines, about 23.9 min)

Longest re-run within one row, for a stop at the row's end: 9.2% of the lines (the row from 5977), and about 2.3 min of cutting (the row from 1838). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes, this file | % bytes, run before the patch | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 1.1 | 0 - 1.7 | 0.0 - 1.7 | the original `blocks_TOP.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 72 - 313 | 1.1 - 4.8 | 1.7 - 7.2 | 1.7 - 7.3 | `resume/blocks_TOP_from_72_bores.cnc` | The M3 holes, bored with T20. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 2.8 min |
| 314 - 898 | 4.8 - 13.6 | 7.2 - 16.7 | 7.3 - 16.7 | `resume/blocks_TOP_from_314_inside_R.cnc` | Inside the outline, 16.50 deep - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 4.1 min |
| 899 - 1479 | 13.6 - 22.5 | 16.7 - 26.6 | 16.7 - 26.4 | `resume/blocks_TOP_from_899_inside_L.cnc` | Inside the outline, 16.50 deep - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 5.9 min |
| 1480 - 1837 | 22.5 - 27.9 | 26.6 - 32.7 | 26.4 - 32.1 | `resume/blocks_TOP_from_1480_slot_R.cnc` | Open slot at 22.5 14.4, 301 mm2 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 7.8 min |
| 1838 - 2204 | 27.9 - 33.5 | 32.7 - 39.3 | 32.1 - 38.3 | `resume/blocks_TOP_from_1838_slot_L.cnc` | Open slot at 22.5 123.5, 301 mm2 - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 10.0 min |
| 2205 - 2701 | 33.5 - 41.0 | 39.3 - 46.3 | 38.3 - 45.5 | `resume/blocks_TOP_from_2205_floor2_R.cnc` | The floor at 1.50, exact - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.3 min |
| 2702 - 3093 | 41.0 - 47.0 | 46.3 - 51.6 | 45.5 - 50.8 | `resume/blocks_TOP_from_2702_floor2_L.cnc` | The floor at 1.50, exact - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.8 min |
| 3094 - 3183 | 47.0 - 48.4 | 51.6 - 52.9 | 50.8 - 52.1 | `resume/blocks_TOP_from_3094_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.4 min |
| 3184 - 3671 | 48.4 - 55.8 | 52.9 - 57.1 | 52.1 - 56.4 | `resume/blocks_TOP_from_3184_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.5 min |
| 3672 - 3855 | 55.8 - 58.6 | 57.1 - 58.7 | 56.4 - 58.0 | `resume/blocks_TOP_from_3672_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.8 min |
| 3856 - 4338 | 58.6 - 65.9 | 58.7 - 64.4 | 58.0 - 63.7 | `resume/blocks_TOP_from_3856_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 14.0 min |
| 4339 - 4419 | 65.9 - 67.1 | 64.4 - 65.5 | 63.7 - 64.8 | `resume/blocks_TOP_from_4339_T3_countersinks.cnc` | T3 countersinks | T3 (then T4, T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 14.5 min |
| 4420 - 4498 | 67.1 - 68.3 | 65.5 - 67.2 | 64.8 - 66.6 | `resume/blocks_TOP_from_4420_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 15.3 min |
| 4499 - 4579 | 68.3 - 69.6 | 67.2 - 69.1 | 66.6 - 68.5 | `resume/blocks_TOP_from_4499_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 16.8 min |
| 4580 - 4660 | 69.6 - 70.8 | 69.1 - 70.9 | 68.5 - 70.4 | `resume/blocks_TOP_from_4580_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 18.4 min |
| 4661 - 4762 | 70.8 - 72.3 | 70.9 - 73.0 | 70.4 - 72.5 | `resume/blocks_TOP_from_4661_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 20.0 min |
| 4763 - 5075 | 72.3 - 77.1 | 73.0 - 77.6 | 72.5 - 77.2 | `resume/blocks_TOP_from_4763_outline_R.cnc` | The outline, 6.50 deep - wing_block_R | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 21.7 min |
| 5076 - 5675 | 77.1 - 86.2 | 77.6 - 86.5 | 77.2 - 86.2 | `resume/blocks_TOP_from_5076_outline_R_level2.cnc` | The outline, 6.50 deep - wing_block_R, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 22.0 min |
| 5676 - 5976 | 86.2 - 90.8 | 86.5 - 91.0 | 86.2 - 90.8 | `resume/blocks_TOP_from_5676_outline_L.cnc` | The outline, 6.50 deep - wing_block_L | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 22.7 min |
| 5977 - 6583 | 90.8 - 100.0 | 91.0 - 100.0 | 90.8 - 100.0 | `resume/blocks_TOP_from_5977_outline_L_level2.cnc` | The outline, 6.50 deep - wing_block_L, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 23.2 min |

## `blocks_BOTTOM_page.cnc` (33492 lines, about 55.5 min)

Longest re-run within one row, for a stop at the row's end: 78.8% of the lines (the row from 7099), and about 38.2 min of cutting (the row from 7099). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes, this file | % bytes, run before the patch | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 0.2 | 0 - 0.3 | 0.0 - 0.3 | the original `blocks_BOTTOM_page.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 72 - 1200 | 0.2 - 3.6 | 0.3 - 3.5 | 0.3 - 3.5 | `resume/blocks_BOTTOM_page_from_72_inside_R.cnc` | Inside the outline, 15.11 deep - wing_block_R. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.8 min |
| 1201 - 2333 | 3.6 - 7.0 | 3.5 - 6.8 | 3.5 - 6.7 | `resume/blocks_BOTTOM_page_from_1201_inside_L.cnc` | Inside the outline, 15.11 deep - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.5 min |
| 2334 - 2931 | 7.0 - 8.8 | 6.8 - 8.1 | 6.7 - 8.0 | `resume/blocks_BOTTOM_page_from_2334_slot_R.cnc` | Open slot at 26.2 32.0, 798 mm2 - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 8.2 min |
| 2932 - 3521 | 8.8 - 10.5 | 8.1 - 9.4 | 8.0 - 9.4 | `resume/blocks_BOTTOM_page_from_2932_slot_L.cnc` | Open slot at 26.2 105.9, 798 mm2 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 9.1 min |
| 3522 - 4630 | 10.5 - 13.8 | 9.4 - 12.2 | 9.4 - 12.3 | `resume/blocks_BOTTOM_page_from_3522_floor4_R.cnc` | The floor at 4.39, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 10.1 min |
| 4631 - 5319 | 13.8 - 15.9 | 12.2 - 14.3 | 12.3 - 14.4 | `resume/blocks_BOTTOM_page_from_4631_floor15_R.cnc` | The floor at 14.99, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 11.4 min |
| 5320 - 6408 | 15.9 - 19.1 | 14.3 - 17.1 | 14.4 - 17.3 | `resume/blocks_BOTTOM_page_from_5320_floor4_L.cnc` | The floor at 4.39, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.6 min |
| 6409 - 7098 | 19.1 - 21.2 | 17.1 - 19.3 | 17.3 - 19.5 | `resume/blocks_BOTTOM_page_from_6409_floor15_L.cnc` | The floor at 14.99, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 15.0 min |
| 7099 - 33492 | 21.2 - 100.0 | 19.3 - 100.0 | 19.5 - 100.0 | `resume/blocks_BOTTOM_page_from_7099_bores.cnc` | The M3 holes, bored with T20 | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 17.3 min |

## `blocks_BOTTOM_engrave.cnc` (1871 lines, about 4.9 min)

Longest re-run within one row, for a stop at the row's end: 10.4% of the lines (the row from 563), and about 0.5 min of cutting (the row from 207). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 206 | 0.0 - 11.0 | 0.0 - 14.4 | `resume/blocks_BOTTOM_engrave_from_24_engrave_R.cnc` | **FROM THE START** (Z0 on the faced face). The engraving - wing_block_R | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.2 min |
| 207 - 387 | 11.0 - 20.7 | 14.4 - 23.6 | `resume/blocks_BOTTOM_engrave_from_207_engrave_R_at11pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.6 min |
| 388 - 562 | 20.7 - 30.0 | 23.6 - 32.4 | `resume/blocks_BOTTOM_engrave_from_388_engrave_R_at21pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.1 min |
| 563 - 756 | 30.0 - 40.4 | 32.4 - 42.3 | `resume/blocks_BOTTOM_engrave_from_563_engrave_R_at30pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.5 min |
| 757 - 940 | 40.4 - 50.2 | 42.3 - 51.7 | `resume/blocks_BOTTOM_engrave_from_757_engrave_R_at40pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.0 min |
| 941 - 1122 | 50.2 - 60.0 | 51.7 - 61.8 | `resume/blocks_BOTTOM_engrave_from_941_engrave_L.cnc` | The engraving - wing_block_L | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.5 min |
| 1123 - 1309 | 60.0 - 70.0 | 61.8 - 71.4 | `resume/blocks_BOTTOM_engrave_from_1123_engrave_L_at60pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.0 min |
| 1310 - 1497 | 70.0 - 80.0 | 71.4 - 81.0 | `resume/blocks_BOTTOM_engrave_from_1310_engrave_L_at70pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.5 min |
| 1498 - 1684 | 80.0 - 90.0 | 81.0 - 90.6 | `resume/blocks_BOTTOM_engrave_from_1498_engrave_L_at80pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 4.0 min |
| 1685 - 1871 | 90.0 - 100.0 | 90.6 - 100.0 | `resume/blocks_BOTTOM_engrave_from_1685_engrave_L_at90pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 4.4 min |

## `blocks_BOTTOM_outline.cnc` (6749 lines, about 15.3 min)

Longest re-run within one row, for a stop at the row's end: 11.7% of the lines (the row from 5963), and about 3.0 min of cutting (the row from 4138). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes, this file | % bytes, run before the patch | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|---|
| 1 - 355 | 0.0 - 5.3 | 0.0 - 5.1 | 0.0 - 5.5 | `resume/blocks_BOTTOM_outline_from_25_outline_R.cnc` | **FROM THE START** (Z0 on the faced face). The outline, part by part, down to the skin - wing_block_R | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.0 min |
| 356 - 751 | 5.3 - 11.1 | 5.1 - 10.5 | 5.5 - 11.2 | `resume/blocks_BOTTOM_outline_from_356_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_block_R, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.5 min |
| 752 - 1103 | 11.1 - 16.3 | 10.5 - 15.3 | 11.2 - 16.2 | `resume/blocks_BOTTOM_outline_from_752_outline_R_level3.cnc` | The outline, part by part, down to the skin - wing_block_R, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.9 min |
| 1104 - 1482 | 16.3 - 22.0 | 15.3 - 20.5 | 16.2 - 21.8 | `resume/blocks_BOTTOM_outline_from_1104_outline_L.cnc` | The outline, part by part, down to the skin - wing_block_L | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.5 min |
| 1483 - 1789 | 22.0 - 26.5 | 20.5 - 24.7 | 21.8 - 26.2 | `resume/blocks_BOTTOM_outline_from_1483_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_block_L, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.9 min |
| 1790 - 2167 | 26.5 - 32.1 | 24.7 - 30.1 | 26.2 - 31.9 | `resume/blocks_BOTTOM_outline_from_1790_outline_L_level3.cnc` | The outline, part by part, down to the skin - wing_block_L, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.4 min |
| 2168 - 2810 | 32.1 - 41.6 | 30.1 - 41.8 | 31.9 - 42.9 | `resume/blocks_BOTTOM_outline_from_2168_heldback.cnc` | The cuts the page held back for the skin | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.9 min |
| 2811 - 3448 | 41.6 - 51.1 | 41.8 - 52.7 | 42.9 - 53.2 | `resume/blocks_BOTTOM_outline_from_2811_heldback_at42pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 4.5 min |
| 3449 - 4137 | 51.1 - 61.3 | 52.7 - 65.1 | 53.2 - 64.8 | `resume/blocks_BOTTOM_outline_from_3449_heldback_at51pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 7.4 min |
| 4138 - 4809 | 61.3 - 71.3 | 65.1 - 77.0 | 64.8 - 75.8 | `resume/blocks_BOTTOM_outline_from_4138_heldback_at61pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 9.3 min |
| 4810 - 5230 | 71.3 - 77.5 | 77.0 - 81.9 | 75.8 - 80.9 | `resume/blocks_BOTTOM_outline_from_4810_free.cnc` | Free the parts, 1 mm steps | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 12.3 min |
| 5231 - 5596 | 77.5 - 82.9 | 81.9 - 86.3 | 80.9 - 85.6 | `resume/blocks_BOTTOM_outline_from_5231_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 15.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.0 min |
| 5597 - 5962 | 82.9 - 88.3 | 86.3 - 90.7 | 85.6 - 90.2 | `resume/blocks_BOTTOM_outline_from_5597_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 16.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.6 min |
| 5963 - 6749 | 88.3 - 100.0 | 90.7 - 100.0 | 90.2 - 100.0 | `resume/blocks_BOTTOM_outline_from_5963_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 17.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.2 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 45), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 53 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids, by construction:** below 0.3 over Z0 a rapid only ever goes straight up out of a cut. Every other rapid there is a feed: straight down at F360, any other way at F1200 (the Z1's own rapid speed) or slower so Z stays under 600 (0 lines made feeds in these 53 files; the rest come as feeds already from the patched originals). Above 0.3 the only wood is the flat faced face (on a second side faced only round the parts, Z0 is its raw face, and there is no wood above it), so no rapid comes within 0.3 of the wood at the right zero. That holds exactly, not only on a grid: the review found block1's 0.1 mm grid misses a cusp of oak 0.2 wide and a slope under the bit's edge. In that grid the least clearance of any rapid is 0.50 mm.
- **Zero off by 0.5** in X, Y or Z, and in X or Y with Z low together (against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off alone. oak_nc.deslam ran on every file with those 9 shifts (0 more rapids made feeds).
- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (12 files, marked in the Z0 column). The original's facing moves with its zero, a restart's is already done, so the countersinks come out as much too deep: from 0.24 low T3's plain shank rubs their rims (0.31 into them at 0.5 low, 0.31 with XY 0.5 off too). Those files say "touch off to 0.1".
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file). Every feed move the restart shares with the original runs at the original's own feed (63 lines had it put back, where a rapid made a feed or block1's entry had left another feed in force); none runs faster, and 63 run slower outside the re-entry. feed_by_load.py, rerun on each restart with what was cut before it, slows nothing.
- **The first move back down:** a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid. Where the original's own entry there is a ramp, or a side cut after a feed down an open slot, that move keeps the original's feed (a ramp's Z rate is low). The first move that meets wood is always a feed.
- **After a tool change** nothing moves in Z before the first XY move (the spindle parks over the tool setter at G53 Z-20, far over Z15): that XY move is a rapid that carries the Z, so the bit leaves the setter at the parked height and comes down to Z15 only while it crosses (review 2026-12-12; 53 restarts had resume_at's lone G0 Z put onto it). No move below it was in the originals.
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: none.
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it: flat faced face 3 mm round it at the restart and still at the end of the program (heights only go down, so all the way between), and on the second side the top side cut nothing under it but its facing.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.

## NOT built (a check failed)

- `blocks_BOTTOM_page_from_23366_slopes_L.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_25876_slopes_L_at77pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_20258_walls_L.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_12517_slopes_R_at37pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_17683_slopes_R_at53pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_15071_slopes_R_at45pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_9978_slopes_R.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_7333_walls_R.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_28382_slopes_L_at85pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_30844_slopes_L_at92pct.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
- `blocks_BOTTOM_page_from_33418_T3_countersinks.cnc`: zero off (0.5, 0, 0): 300 T3 shank rubs; zero off (-0.5, 0, 0): 276 T3 shank rubs; zero off (0, 0.5, 0): 264 T3 shank rubs
