# Restart files: `blocks` (oak block, 45 x 138 x 21.5 blank)

Built 2026-12-13 07:59 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). **For stops of these 2026-12-13 full-depth block programs only.** They have not run on the machine yet. A blank already cut by the 2026-12-12 half-plate programs (the run that stopped that day) cannot be finished with them: start a fresh blank. Every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file's lines inside long stages.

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
| `blocks_TOP.cnc` | 6722 | `2531c228e0bf1e0a3b4ad561fe9b2869` | 24.9 min |
| `blocks_BOTTOM_page.cnc` | 33089 | `4b5f45e4ec01ed15a4c68404a4b04a77` | 55.6 min |
| `blocks_BOTTOM_engrave.cnc` | 1871 | `87aef1b5ae3569edbf4ed33548c4e303` | 4.9 min |
| `blocks_BOTTOM_outline.cnc` | 7677 | `a6d6e890d708b65d6473a0f1995119fa` | 16.0 min |

These are the full-depth blocks of 2026-12-13, built for the blank 45 x 138 x 21.5 (the bottom files say "built for the blank 21.00 thick after the top's facing"). The 2026-12-12 half-plate build and its menu are in `nc/blocks/superseded/half_plate_2026-12-12/`: none of these restarts fits those programs.

## The originals

Patched by `patch_originals.py` right after they were built (its rules of 2026-12-12), before any run: no rapid goes below 0.3 over the faced face other than straight up, and nothing goes down after a tool change before the first XY move. Every change was made in place, line for line. The files as built, before the patch, are in `nc/blocks/superseded/*_before_patch_2026-12-12.cnc` (the stamp is the patch rule's date); no run used them, so there is no "run before the patch" column here.

## `blocks_TOP.cnc` (6722 lines, about 24.9 min)

Longest re-run within one row, for a stop at the row's end: 9.0% of the lines (the row from 6116), and about 2.3 min of cutting (the row from 1896). The original has no rapid below 0.3 over the faced face other than straight up.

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
| 3804 - 3974 | 56.6 - 59.1 | 57.5 - 60.0 | `resume/blocks_TOP_from_3804_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.9 min |
| 3975 - 4477 | 59.1 - 66.6 | 60.0 - 65.8 | `resume/blocks_TOP_from_3975_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.0 min |
| 4478 - 4558 | 66.6 - 67.8 | 65.8 - 66.9 | `resume/blocks_TOP_from_4478_T3_countersinks.cnc` | T3 countersinks | T3 (then T4, T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.5 min |
| 4559 - 4637 | 67.8 - 69.0 | 66.9 - 68.5 | `resume/blocks_TOP_from_4559_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 16.3 min |
| 4638 - 4718 | 69.0 - 70.2 | 68.5 - 70.3 | `resume/blocks_TOP_from_4638_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 17.8 min |
| 4719 - 4799 | 70.2 - 71.4 | 70.3 - 72.1 | `resume/blocks_TOP_from_4719_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 19.4 min |
| 4800 - 4901 | 71.4 - 72.9 | 72.1 - 74.0 | `resume/blocks_TOP_from_4800_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 21.0 min |
| 4902 - 5214 | 72.9 - 77.6 | 74.0 - 78.4 | `resume/blocks_TOP_from_4902_outline_R.cnc` | The outline, 6.50 deep - wing_block_R | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 22.7 min |
| 5215 - 5814 | 77.6 - 86.5 | 78.4 - 87.0 | `resume/blocks_TOP_from_5215_outline_R_level2.cnc` | The outline, 6.50 deep - wing_block_R, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 23.0 min |
| 5815 - 6115 | 86.5 - 91.0 | 87.0 - 91.3 | `resume/blocks_TOP_from_5815_outline_L.cnc` | The outline, 6.50 deep - wing_block_L | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 23.7 min |
| 6116 - 6722 | 91.0 - 100.0 | 91.3 - 100.0 | `resume/blocks_TOP_from_6116_outline_L_level2.cnc` | The outline, 6.50 deep - wing_block_L, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 24.2 min |

## `blocks_BOTTOM_page.cnc` (33089 lines, about 55.6 min)

Longest re-run within one row, for a stop at the row's end: 9.4% of the lines (the row from 19609), and about 10.3 min of cutting (the row from 19609). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 0.2 | 0 - 0.4 | the original `blocks_BOTTOM_page.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 72 - 1200 | 0.2 - 3.6 | 0.4 - 3.6 | `resume/blocks_BOTTOM_page_from_72_inside_R.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_R. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.8 min |
| 1201 - 2333 | 3.6 - 7.1 | 3.6 - 6.9 | `resume/blocks_BOTTOM_page_from_1201_inside_L.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.5 min |
| 2334 - 2698 | 7.1 - 8.2 | 6.9 - 7.7 | `resume/blocks_BOTTOM_page_from_2334_slot_R.cnc` | Open slot at 26.2 32.0, 798 mm2 - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 8.1 min |
| 2699 - 3122 | 8.2 - 9.4 | 7.7 - 8.7 | `resume/blocks_BOTTOM_page_from_2699_slot_L.cnc` | Open slot at 26.2 105.9, 798 mm2 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 9.1 min |
| 3123 - 4231 | 9.4 - 12.8 | 8.7 - 11.5 | `resume/blocks_BOTTOM_page_from_3123_floor4_R.cnc` | The floor at 4.39, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 10.1 min |
| 4232 - 4920 | 12.8 - 14.9 | 11.5 - 13.6 | `resume/blocks_BOTTOM_page_from_4232_floor15_R.cnc` | The floor at 14.99, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 11.4 min |
| 4921 - 6009 | 14.9 - 18.2 | 13.6 - 16.5 | `resume/blocks_BOTTOM_page_from_4921_floor4_L.cnc` | The floor at 4.39, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.6 min |
| 6010 - 6711 | 18.2 - 20.3 | 16.5 - 18.7 | `resume/blocks_BOTTOM_page_from_6010_floor15_L.cnc` | The floor at 14.99, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.9 min |
| 6712 - 9356 | 20.3 - 28.3 | 18.7 - 26.3 | `resume/blocks_BOTTOM_page_from_6712_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 17.2 min |
| 9357 - 11899 | 28.3 - 36.0 | 26.3 - 34.0 | `resume/blocks_BOTTOM_page_from_9357_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 25.6 min |
| 11900 - 14457 | 36.0 - 43.7 | 34.0 - 41.9 | `resume/blocks_BOTTOM_page_from_11900_slopes_R_at36pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 27.0 min |
| 14458 - 16989 | 43.7 - 51.3 | 41.9 - 49.8 | `resume/blocks_BOTTOM_page_from_14458_slopes_R_at44pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 28.1 min |
| 16990 - 19608 | 51.3 - 59.3 | 49.8 - 57.7 | `resume/blocks_BOTTOM_page_from_16990_slopes_R_at51pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 29.7 min |
| 19609 - 22716 | 59.3 - 68.7 | 57.7 - 67.1 | `resume/blocks_BOTTOM_page_from_19609_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 31.5 min |
| 22717 - 25165 | 68.7 - 76.1 | 67.1 - 74.7 | `resume/blocks_BOTTOM_page_from_22717_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 41.8 min |
| 25166 - 27676 | 76.1 - 83.6 | 74.7 - 82.7 | `resume/blocks_BOTTOM_page_from_25166_slopes_L_at76pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 42.8 min |
| 27677 - 30218 | 83.6 - 91.3 | 82.7 - 90.8 | `resume/blocks_BOTTOM_page_from_27677_slopes_L_at84pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 43.8 min |
| 30219 - 32773 | 91.3 - 99.0 | 90.8 - 98.8 | `resume/blocks_BOTTOM_page_from_30219_slopes_L_at91pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 45.8 min |
| 32774 - 33089 | 99.0 - 100.0 | 98.8 - 100.0 | `resume/blocks_BOTTOM_page_from_32774_bores.cnc` | The M3 holes, bored with T20 | T20 (then T3) | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 47.5 min |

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

## `blocks_BOTTOM_outline.cnc` (7677 lines, about 16.0 min)

Longest re-run within one row, for a stop at the row's end: 11.0% of the lines (the row from 2246), and about 3.0 min of cutting (the row from 3737). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 355 | 0.0 - 4.6 | 0.0 - 4.8 | `resume/blocks_BOTTOM_outline_from_25_outline_R.cnc` | **FROM THE START** (Z0 on the faced face). The outline, part by part, down to the skin - wing_block_R | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.0 min |
| 356 - 751 | 4.6 - 9.8 | 4.8 - 9.6 | `resume/blocks_BOTTOM_outline_from_356_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_block_R, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.4 min |
| 752 - 1559 | 9.8 - 20.3 | 9.6 - 19.1 | `resume/blocks_BOTTOM_outline_from_752_outline_R_level3.cnc` | The outline, part by part, down to the skin - wing_block_R, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 0.9 min |
| 1560 - 1938 | 20.3 - 25.2 | 19.1 - 23.8 | `resume/blocks_BOTTOM_outline_from_1560_outline_L.cnc` | The outline, part by part, down to the skin - wing_block_L | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.8 min |
| 1939 - 2245 | 25.2 - 29.2 | 23.8 - 27.5 | `resume/blocks_BOTTOM_outline_from_1939_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_block_L, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.3 min |
| 2246 - 3087 | 29.2 - 40.2 | 27.5 - 37.8 | `resume/blocks_BOTTOM_outline_from_2246_outline_L_level3.cnc` | The outline, part by part, down to the skin - wing_block_L, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.7 min |
| 3088 - 3736 | 40.2 - 48.7 | 37.8 - 48.3 | `resume/blocks_BOTTOM_outline_from_3088_heldback.cnc` | The cuts the page held back for the skin | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 3.6 min |
| 3737 - 4409 | 48.7 - 57.4 | 48.3 - 58.5 | `resume/blocks_BOTTOM_outline_from_3737_heldback_at49pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.2 min |
| 4410 - 5056 | 57.4 - 65.9 | 58.5 - 68.8 | `resume/blocks_BOTTOM_outline_from_4410_heldback_at57pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 8.2 min |
| 5057 - 5737 | 65.9 - 74.7 | 68.8 - 79.6 | `resume/blocks_BOTTOM_outline_from_5057_heldback_at66pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 10.0 min |
| 5738 - 6158 | 74.7 - 80.2 | 79.6 - 83.9 | `resume/blocks_BOTTOM_outline_from_5738_free.cnc` | Free the parts, 1 mm steps | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.0 min |
| 6159 - 6524 | 80.2 - 85.0 | 83.9 - 87.9 | `resume/blocks_BOTTOM_outline_from_6159_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 15.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 13.7 min |
| 6525 - 6890 | 85.0 - 89.7 | 87.9 - 91.8 | `resume/blocks_BOTTOM_outline_from_6525_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 16.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.3 min |
| 6891 - 7677 | 89.7 - 100.0 | 91.8 - 100.0 | `resume/blocks_BOTTOM_outline_from_6891_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 17.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.9 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 45), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 63 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids, by construction:** below 0.3 over Z0 a rapid only ever goes straight up out of a cut. Every other rapid there is a feed: straight down at F360, any other way at F1200 (the Z1's own rapid speed) or slower so Z stays under 600 (0 lines made feeds in these 63 files; the rest come as feeds already from the patched originals). Above 0.3 the only wood is the flat faced face (on a second side faced only round the parts, Z0 is its raw face, and there is no wood above it), so no rapid comes within 0.3 of the wood at the right zero. That holds exactly, not only on a grid: the review found block1's 0.1 mm grid misses a cusp of oak 0.2 wide and a slope under the bit's edge. In that grid the least clearance of any rapid is 0.50 mm.
- **Zero off by 0.5** in X, Y or Z, and in X or Y with Z low together (against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off alone. oak_nc.deslam ran on every file with those 9 shifts (0 more rapids made feeds).
- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (12 files, marked in the Z0 column). The original's facing moves with its zero, a restart's is already done, so the countersinks come out as much too deep: from 0.24 low T3's plain shank rubs their rims (0.31 into them at 0.5 low, 0.31 with XY 0.5 off too). Those files say "touch off to 0.1".
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file). Every feed move the restart shares with the original runs at the original's own feed (93 lines had it put back, where a rapid made a feed or block1's entry had left another feed in force); none runs faster, and 93 run slower outside the re-entry. feed_by_load.py, rerun on each restart with what was cut before it, slows nothing.
- **The first move back down:** a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid. Where the original's own entry there is a ramp, or a side cut after a feed down an open slot, that move keeps the original's feed (a ramp's Z rate is low). The first move that meets wood is always a feed.
- **After a tool change** nothing moves in Z before the first XY move (the spindle parks over the tool setter at G53 Z-20, far over Z15): that XY move is a rapid that carries the Z, so the bit leaves the setter at the parked height and comes down to Z15 only while it crosses (review 2026-12-12; 63 restarts had resume_at's lone G0 Z put onto it). No move below it was in the originals.
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: none.
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it: flat faced face 3 mm round it at the restart and still at the end of the program (heights only go down, so all the way between), and on the second side the top side cut nothing under it but its facing.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.
