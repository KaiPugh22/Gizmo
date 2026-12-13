# Restart files: `blocks` (oak block, 45 x 138 x 21.5 blank)

Built 2026-12-13 08:20 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). **For stops of these 2026-12-13 full-depth block programs only.** They have not run on the machine yet. A blank already cut by the 2026-12-12 half-plate programs (the run that stopped that day) cannot be finished with them: start a fresh blank. Every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file's lines inside long stages.

## How to pick

1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or the stage it was cutting.
2. **By line:** take the row whose range holds the line. The Carvera reads ahead of the bit, taken here as up to 50 lines: if the line is within 50 lines of a row's start, take the row before.
3. **By percent:** use the line number instead whenever you have it (the Controller shows played / total lines beside the percent). The Carvera's percent is a whole number, so it can be a point off either way, and whether it counts lines or bytes is not known. With only a percent: find the row holding it in "% lines" and in "% bytes", take the earliest of those rows, and then **always take the row before that one**, not only near a row's start (review 2026-12-12: rounding alone can name the row after the bit, with no read-ahead at all). The row before only cuts again, in air, what was already cut.
4. If unsure, take the row before: it only cuts again, in air, what was already cut.
5. **Stopped in the facing, or within 50 lines after it** (the first row of a TOP or page file, or the start of the row after it): look at the face. If any raw face is left, the facing had not finished: run the original, Z0 on the raw face where the facing has not reached, as its header says. If none is left, the facing finished: run the second row's restart, Z0 on the faced face. Never run the original zeroed on the faced face: it would cut the whole side 0.50 too deep (1.00 on the second side).
6. **Zero.** If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the blank lies, and Z on the surface the row names (line 2 of the file, with an X Y to touch off at). If it was stopped cleanly and nothing moved, Z still goes on that surface: these files zero on the faced face, not on the raw face the original zeroed on (that face is cut away). The X Y is the same for every restart of a program: faced oak at least 3 mm round it from the restart to the end of the program, whichever row was picked, with the full thickness of the blank under it.
7. Load the bit the row names and run the file. Then carry on with the job: each restart's header ends with a NEXT line.
8. **After restarting the page or the engraving file** (so Z0 is now on the faced face): run the engraving and the outline from the rows marked FROM THE START, not the originals. The originals zero on the raw face, which the page faces away: with Z0 on the faced face they would cut 1.00 too deep.
9. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/blocks/<program>.cnc --line N` (or `--percent P`, which takes one point less, then the earliest of by lines and by bytes). It backs up 50 lines, then to the last link, skips a tool load that cuts nothing, writes the file here and runs every check below on it. It makes no file from inside the facing: it says what to run instead, as in 5.

The ranges are the original file's own line numbers. "% lines" is the share of its lines; "% bytes" the share of its size. The spacing of the restarts is by lines: each heading gives the longest re-run in lines and in minutes.

## The programs these restarts are for

These match only these files (the ones in `nc/blocks/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py blocks`).

| Program | Lines | md5 | Time (nc_time) |
|---|---|---|---|
| `blocks_TOP.cnc` | 6723 | `e1bcaec2d35c114b185a2dd1079f6ac5` | 24.9 min |
| `blocks_BOTTOM_page.cnc` | 33218 | `7c47b803858e956b648ce190b6c97994` | 57.3 min |
| `blocks_BOTTOM_engrave.cnc` | 1871 | `958d16f2c4c9338045d3c1aeadc13f46` | 4.9 min |
| `blocks_BOTTOM_outline.cnc` | 7851 | `c89aa9c483592bdb9cb7af1c3f075bf9` | 16.6 min |

These are the full-depth blocks of 2026-12-13, built for the blank 45 x 138 x 21.5 (the bottom files say "built for the blank 21.00 thick after the top's facing"). The 2026-12-12 half-plate build and its menu are in `nc/blocks/superseded/half_plate_2026-12-12/`: none of these restarts fits those programs.

## The originals

Patched by `patch_originals.py` right after they were built (its rules of 2026-12-12), before any run: no rapid goes below 0.3 over the faced face other than straight up, and nothing goes down after a tool change before the first XY move. Every change was made in place, line for line. The files as built, before the patch, are in `nc/blocks/superseded/*_before_patch_2026-12-12.cnc` (the stamp is the patch rule's date); no run used them, so there is no "run before the patch" column here.

## `blocks_TOP.cnc` (6723 lines, about 24.9 min)

Longest re-run within one row, for a stop at the row's end: 9.0% of the lines (the row from 6117), and about 2.3 min of cutting (the row from 1896). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 1.1 | 0 - 1.8 | the original `blocks_TOP.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 72 - 313 | 1.1 - 4.7 | 1.8 - 7.1 | `resume/blocks_TOP_from_72_bores.cnc` | The M3 holes, bored with T20. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 2.8 min |
| 314 - 898 | 4.7 - 13.4 | 7.1 - 16.3 | `resume/blocks_TOP_from_314_inside_R.cnc` | Inside the outline, 13.30 deep, to Z-13.30 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 4.1 min |
| 899 - 1479 | 13.4 - 22.0 | 16.3 - 25.8 | `resume/blocks_TOP_from_899_inside_L.cnc` | Inside the outline, 13.30 deep, to Z-13.30 - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 5.9 min |
| 1480 - 1895 | 22.0 - 28.2 | 25.8 - 32.7 | `resume/blocks_TOP_from_1480_slot_R.cnc` | Open slot at 22.5 14.4, 301 mm2 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 7.7 min |
| 1896 - 2311 | 28.2 - 34.4 | 32.7 - 40.0 | `resume/blocks_TOP_from_1896_slot_L.cnc` | Open slot at 22.5 123.5, 301 mm2 - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 10.0 min |
| 2312 - 2808 | 34.4 - 41.8 | 40.0 - 46.7 | `resume/blocks_TOP_from_2312_floor2_R.cnc` | The floor at 1.50, exact - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.3 min |
| 2809 - 3200 | 41.8 - 47.6 | 46.7 - 51.8 | `resume/blocks_TOP_from_2809_floor2_L.cnc` | The floor at 1.50, exact - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.8 min |
| 3201 - 3312 | 47.6 - 49.3 | 51.8 - 53.4 | `resume/blocks_TOP_from_3201_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.3 min |
| 3313 - 3803 | 49.3 - 56.6 | 53.4 - 57.5 | `resume/blocks_TOP_from_3313_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.7 min |
| 3804 - 3975 | 56.6 - 59.1 | 57.5 - 60.0 | `resume/blocks_TOP_from_3804_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.9 min |
| 3976 - 4478 | 59.1 - 66.6 | 60.0 - 65.8 | `resume/blocks_TOP_from_3976_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.0 min |
| 4479 - 4559 | 66.6 - 67.8 | 65.8 - 66.9 | `resume/blocks_TOP_from_4479_T3_countersinks.cnc` | T3 countersinks | T3 (then T4, T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.5 min |
| 4560 - 4638 | 67.8 - 69.0 | 66.9 - 68.5 | `resume/blocks_TOP_from_4560_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 16.3 min |
| 4639 - 4719 | 69.0 - 70.2 | 68.5 - 70.3 | `resume/blocks_TOP_from_4639_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 17.8 min |
| 4720 - 4800 | 70.2 - 71.4 | 70.3 - 72.1 | `resume/blocks_TOP_from_4720_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 19.4 min |
| 4801 - 4902 | 71.4 - 72.9 | 72.1 - 74.0 | `resume/blocks_TOP_from_4801_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 21.0 min |
| 4903 - 5215 | 72.9 - 77.6 | 74.0 - 78.4 | `resume/blocks_TOP_from_4903_outline_R.cnc` | The outline, 6.50 deep - wing_block_R | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 22.7 min |
| 5216 - 5815 | 77.6 - 86.5 | 78.4 - 87.0 | `resume/blocks_TOP_from_5216_outline_R_level2.cnc` | The outline, 6.50 deep - wing_block_R, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 23.0 min |
| 5816 - 6116 | 86.5 - 91.0 | 87.0 - 91.3 | `resume/blocks_TOP_from_5816_outline_L.cnc` | The outline, 6.50 deep - wing_block_L | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 23.7 min |
| 6117 - 6723 | 91.0 - 100.0 | 91.3 - 100.0 | `resume/blocks_TOP_from_6117_outline_L_level2.cnc` | The outline, 6.50 deep - wing_block_L, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 24.2 min |

## `blocks_BOTTOM_page.cnc` (33218 lines, about 57.3 min)

Longest re-run within one row, for a stop at the row's end: 10.2% of the lines (the row from 12799), and about 11.4 min of cutting (the row from 19490). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 0.2 | 0 - 0.4 | the original `blocks_BOTTOM_page.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 72 - 1239 | 0.2 - 3.7 | 0.4 - 3.7 | `resume/blocks_BOTTOM_page_from_72_inside_R.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_R. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.8 min |
| 1240 - 2401 | 3.7 - 7.2 | 3.7 - 7.0 | `resume/blocks_BOTTOM_page_from_1240_inside_L.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.5 min |
| 2402 - 2759 | 7.2 - 8.3 | 7.0 - 7.8 | `resume/blocks_BOTTOM_page_from_2402_slot_R.cnc` | Open slot at 26.2 32.0, 809 mm2 - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 8.2 min |
| 2760 - 3181 | 8.3 - 9.6 | 7.8 - 8.8 | `resume/blocks_BOTTOM_page_from_2760_slot_L.cnc` | Open slot at 26.2 105.9, 809 mm2 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 9.2 min |
| 3182 - 4291 | 9.6 - 12.9 | 8.8 - 11.7 | `resume/blocks_BOTTOM_page_from_3182_floor4_R.cnc` | The floor at 4.39, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 10.2 min |
| 4292 - 4967 | 12.9 - 15.0 | 11.7 - 13.7 | `resume/blocks_BOTTOM_page_from_4292_floor15_R.cnc` | The floor at 14.99, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 11.5 min |
| 4968 - 6055 | 15.0 - 18.2 | 13.7 - 16.6 | `resume/blocks_BOTTOM_page_from_4968_floor4_L.cnc` | The floor at 4.39, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.8 min |
| 6056 - 6746 | 18.2 - 20.3 | 16.6 - 18.7 | `resume/blocks_BOTTOM_page_from_6056_floor15_L.cnc` | The floor at 14.99, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 15.1 min |
| 6747 - 9575 | 20.3 - 28.8 | 18.7 - 26.8 | `resume/blocks_BOTTOM_page_from_6747_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 17.5 min |
| 9576 - 12798 | 28.8 - 38.5 | 26.8 - 36.6 | `resume/blocks_BOTTOM_page_from_9576_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 26.4 min |
| 12799 - 16179 | 38.5 - 48.7 | 36.6 - 47.0 | `resume/blocks_BOTTOM_page_from_12799_slopes_R_at39pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 28.1 min |
| 16180 - 19489 | 48.7 - 58.7 | 47.0 - 57.1 | `resume/blocks_BOTTOM_page_from_16180_slopes_R_at49pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 29.5 min |
| 19490 - 22831 | 58.7 - 68.7 | 57.1 - 67.3 | `resume/blocks_BOTTOM_page_from_19490_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 32.1 min |
| 22832 - 25208 | 68.7 - 75.9 | 67.3 - 74.6 | `resume/blocks_BOTTOM_page_from_22832_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 43.5 min |
| 25209 - 27838 | 75.9 - 83.8 | 74.6 - 82.9 | `resume/blocks_BOTTOM_page_from_25209_slopes_L_at76pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 44.6 min |
| 27839 - 29647 | 83.8 - 89.2 | 82.9 - 88.5 | `resume/blocks_BOTTOM_page_from_27839_slopes_L_at84pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 45.6 min |
| 29648 - 32902 | 89.2 - 99.0 | 88.5 - 98.8 | `resume/blocks_BOTTOM_page_from_29648_slopes_L_at89pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 46.7 min |
| 32903 - 33218 | 99.0 - 100.0 | 98.8 - 100.0 | `resume/blocks_BOTTOM_page_from_32903_bores.cnc` | The M3 holes, bored with T20 | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 49.2 min |

## `blocks_BOTTOM_engrave.cnc` (1871 lines, about 4.9 min)

Longest re-run within one row, for a stop at the row's end: 10.4% of the lines (the row from 563), and about 0.5 min of cutting (the row from 207). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 206 | 0.0 - 11.0 | 0.0 - 14.6 | `resume/blocks_BOTTOM_engrave_from_24_engrave_R.cnc` | **FROM THE START** (Z0 on the faced face). The engraving - wing_block_R | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.2 min |
| 207 - 387 | 11.0 - 20.7 | 14.6 - 23.7 | `resume/blocks_BOTTOM_engrave_from_207_engrave_R_at11pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.6 min |
| 388 - 562 | 20.7 - 30.0 | 23.7 - 32.5 | `resume/blocks_BOTTOM_engrave_from_388_engrave_R_at21pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.1 min |
| 563 - 756 | 30.0 - 40.4 | 32.5 - 42.4 | `resume/blocks_BOTTOM_engrave_from_563_engrave_R_at30pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.5 min |
| 757 - 940 | 40.4 - 50.2 | 42.4 - 51.7 | `resume/blocks_BOTTOM_engrave_from_757_engrave_R_at40pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.0 min |
| 941 - 1122 | 50.2 - 60.0 | 51.7 - 61.8 | `resume/blocks_BOTTOM_engrave_from_941_engrave_L.cnc` | The engraving - wing_block_L | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.5 min |
| 1123 - 1309 | 60.0 - 70.0 | 61.8 - 71.5 | `resume/blocks_BOTTOM_engrave_from_1123_engrave_L_at60pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.0 min |
| 1310 - 1497 | 70.0 - 80.0 | 71.5 - 81.1 | `resume/blocks_BOTTOM_engrave_from_1310_engrave_L_at70pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.5 min |
| 1498 - 1684 | 80.0 - 90.0 | 81.1 - 90.6 | `resume/blocks_BOTTOM_engrave_from_1498_engrave_L_at80pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 4.0 min |
| 1685 - 1871 | 90.0 - 100.0 | 90.6 - 100.0 | `resume/blocks_BOTTOM_engrave_from_1685_engrave_L_at90pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 4.4 min |

## `blocks_BOTTOM_outline.cnc` (7851 lines, about 16.6 min)

Longest re-run within one row, for a stop at the row's end: 10.7% of the lines (the row from 2245), and about 3.2 min of cutting (the row from 5202). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 355 | 0.0 - 4.5 | 0.0 - 4.6 | `resume/blocks_BOTTOM_outline_from_25_outline_R.cnc` | **FROM THE START** (Z0 on the faced face). The outline, part by part, down to the skin - wing_block_R | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.0 min |
| 356 - 751 | 4.5 - 9.6 | 4.6 - 9.3 | `resume/blocks_BOTTOM_outline_from_356_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_block_R, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.5 min |
| 752 - 1558 | 9.6 - 19.8 | 9.3 - 18.6 | `resume/blocks_BOTTOM_outline_from_752_outline_R_level3.cnc` | The outline, part by part, down to the skin - wing_block_R, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.9 min |
| 1559 - 1937 | 19.8 - 24.7 | 18.6 - 23.1 | `resume/blocks_BOTTOM_outline_from_1559_outline_L.cnc` | The outline, part by part, down to the skin - wing_block_L | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.8 min |
| 1938 - 2244 | 24.7 - 28.6 | 23.1 - 26.7 | `resume/blocks_BOTTOM_outline_from_1938_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_block_L, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.3 min |
| 2245 - 3085 | 28.6 - 39.3 | 26.7 - 36.8 | `resume/blocks_BOTTOM_outline_from_2245_outline_L_level3.cnc` | The outline, part by part, down to the skin - wing_block_L, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.8 min |
| 3086 - 3786 | 39.3 - 48.2 | 36.8 - 47.7 | `resume/blocks_BOTTOM_outline_from_3086_heldback.cnc` | The cuts the page held back for the skin | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.7 min |
| 3787 - 4485 | 48.2 - 57.1 | 47.7 - 58.2 | `resume/blocks_BOTTOM_outline_from_3787_heldback_at48pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.7 min |
| 4486 - 5201 | 57.1 - 66.2 | 58.2 - 69.3 | `resume/blocks_BOTTOM_outline_from_4486_heldback_at57pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 8.5 min |
| 5202 - 5911 | 66.2 - 75.3 | 69.3 - 80.1 | `resume/blocks_BOTTOM_outline_from_5202_heldback_at66pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 10.4 min |
| 5912 - 6332 | 75.3 - 80.7 | 80.1 - 84.4 | `resume/blocks_BOTTOM_outline_from_5912_free.cnc` | Free the parts, 1 mm steps | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.6 min |
| 6333 - 6698 | 80.7 - 85.3 | 84.4 - 88.2 | `resume/blocks_BOTTOM_outline_from_6333_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 15.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.3 min |
| 6699 - 7064 | 85.3 - 90.0 | 88.2 - 92.0 | `resume/blocks_BOTTOM_outline_from_6699_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 16.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.9 min |
| 7065 - 7851 | 90.0 - 100.0 | 92.0 - 100.0 | `resume/blocks_BOTTOM_outline_from_7065_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 17.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 15.5 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 45), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 62 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids, by construction:** below 0.3 over Z0 a rapid only ever goes straight up out of a cut. Every other rapid there is a feed: straight down at F360, any other way at F1200 (the Z1's own rapid speed) or slower so Z stays under 600 (0 lines made feeds in these 62 files; the rest come as feeds already from the patched originals). Above 0.3 the only wood is the flat faced face (on a second side faced only round the parts, Z0 is its raw face, and there is no wood above it), so no rapid comes within 0.3 of the wood at the right zero. That holds exactly, not only on a grid: the review found block1's 0.1 mm grid misses a cusp of oak 0.2 wide and a slope under the bit's edge. In that grid the least clearance of any rapid is 0.50 mm.
- **Zero off by 0.5** in X, Y or Z, and in X or Y with Z low together (against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off alone. oak_nc.deslam ran on every file with those 9 shifts (0 more rapids made feeds).
- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (12 files, marked in the Z0 column). The original's facing moves with its zero, a restart's is already done, so the countersinks come out as much too deep: from 0.24 low T3's plain shank rubs their rims (0.31 into them at 0.5 low, 0.31 with XY 0.5 off too). Those files say "touch off to 0.1".
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file). Every feed move the restart shares with the original runs at the original's own feed (86 lines had it put back, where a rapid made a feed or block1's entry had left another feed in force); none runs faster, and 86 run slower outside the re-entry. feed_by_load.py, rerun on each restart with what was cut before it, slows nothing.
- **The first move back down:** a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid. Where the original's own entry there is a ramp, or a side cut after a feed down an open slot, that move keeps the original's feed (a ramp's Z rate is low). The first move that meets wood is always a feed.
- **After a tool change** nothing moves in Z before the first XY move (the spindle parks over the tool setter at G53 Z-20, far over Z15): that XY move is a rapid that carries the Z, so the bit leaves the setter at the parked height and comes down to Z15 only while it crosses (review 2026-12-12; 62 restarts had resume_at's lone G0 Z put onto it). No move below it was in the originals.
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: none.
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it: flat faced face 3 mm round it at the restart and still at the end of the program (heights only go down, so all the way between), and on the second side the top side cut nothing under it but its facing.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.
