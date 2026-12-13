# Restart files: `blocks` (oak block, 151.3 x 86 x 21.5 blank)

Built 2026-12-13 10:31 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). **For stops of these 2026-12-13 full-depth block programs only.** They have not run on the machine yet. A blank already cut by the 2026-12-12 half-plate programs (the run that stopped that day) cannot be finished with them: start a fresh blank. Every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file's lines inside long stages.

## How to pick

1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or the stage it was cutting.
2. **By line:** take the row whose range holds the line. The Carvera reads ahead of the bit, taken here as up to 50 lines: if the line is within 50 lines of a row's start, take the row before.
3. **By percent:** use the line number instead whenever you have it (the Controller shows played / total lines beside the percent). The Carvera's percent is a whole number, so it can be a point off either way, and whether it counts lines or bytes is not known. With only a percent: find the row holding it in "% lines" and in "% bytes", take the earliest of those rows, and then **always take the row before that one**, not only near a row's start (review 2026-12-12: rounding alone can name the row after the bit, with no read-ahead at all). The row before only cuts again, in air, what was already cut.
4. If unsure, take the row before: it only cuts again, in air, what was already cut.
5. **Stopped in the facing, or within 50 lines after it** (the first row of a TOP or page file, or the start of the row after it): look at the face. If any raw face is left, the facing had not finished: run the original, Z0 on the raw face where the facing has not reached, as its header says. If none is left, the facing finished: run the second row's restart, Z0 on the faced face. Never run the original zeroed on the faced face: it would cut the whole side 0.50 too deep. **The second side here is faced only round the parts** (README, "A blank with room to spare"): its Z0, the raw face at X56.2 Y43.0, is never cut, so after a stop in its facing run the page original again, or its second row, with that same Z0.
6. **Zero.** If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the blank lies, and Z on the surface the row names (line 2 of the file, with an X Y to touch off at). If it was stopped cleanly and nothing moved, Z still goes on that surface: the first side's files zero on the faced face, not on the raw face the original zeroed on (that face is cut away); the second side's zero on the raw face at X56.2 Y43.0, the originals' own Z0, which that side never cuts. The X Y is the same for every restart of a program: faced (or, on the second side, raw) oak at least 3 mm round it from the restart to the end of the program, whichever row was picked, with the full thickness of the blank under it.
7. Load the bit the row names and run the file. Then carry on with the job: each restart's header ends with a NEXT line.
8. **After restarting the page or the engraving file:** Z0 stays on the raw face, as the originals' own, so carry on with the engraving (optional) and the outline originals, or their FROM THE START rows, which are the same.
9. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/blocks/<program>.cnc --line N` (or `--percent P`, which takes one point less, then the earliest of by lines and by bytes). It backs up 50 lines, then to the last link, skips a tool load that cuts nothing, writes the file here and runs every check below on it. It makes no file from inside the facing: it says what to run instead, as in 5.

The ranges are the original file's own line numbers. "% lines" is the share of its lines; "% bytes" the share of its size. The spacing of the restarts is by lines: each heading gives the longest re-run in lines and in minutes.

## The programs these restarts are for

These match only these files (the ones in `nc/blocks/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py blocks`).

| Program | Lines | md5 | Time (nc_time) |
|---|---|---|---|
| `blocks_TOP.cnc` | 7000 | `a59fd6c24934e13d41600e8babf74cf2` | 30.4 min |
| `blocks_BOTTOM_page.cnc` | 35852 | `c1239d587a52bfc70acadc6fbaecda3e` | 61.3 min |
| `blocks_BOTTOM_engrave.cnc` | 1871 | `86d9ffe82d8d8d02f8f483c01e49b355` | 4.9 min |
| `blocks_BOTTOM_outline.cnc` | 7818 | `2593a076b1d0fc2a554148edb81a14ec` | 16.2 min |

These are the full-depth blocks of 2026-12-13, built for the blank 151.3 x 86 x 21.5 (the bottom files say "built for the blank 21.00 thick after the top's facing"). The 2026-12-12 half-plate build and its menu are in `nc/blocks/superseded/half_plate_2026-12-12/`: none of these restarts fits those programs.

## The originals

Patched by `patch_originals.py` right after they were built (its rules of 2026-12-12), before any run: no rapid goes below 0.3 over the faced face other than straight up, and nothing goes down after a tool change before the first XY move. Every change was made in place, line for line. The files as built, before the patch, are in `nc/blocks/superseded/*_before_patch_2026-12-12.cnc` (the stamp is the patch rule's date); no run used them, so there is no "run before the patch" column here.

## `blocks_TOP.cnc` (7000 lines, about 30.4 min)

Longest re-run within one row, for a stop at the row's end: 8.5% of the lines (the row from 975), and about 2.8 min of cutting (the row from 3244). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 161 | 0 - 2.3 | 0 - 2.9 | the original `blocks_TOP.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 162 - 403 | 2.3 - 5.8 | 2.9 - 8.1 | `resume/blocks_TOP_from_162_bores.cnc` | The M3 holes, bored with T20. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 5.4 min |
| 404 - 974 | 5.8 - 13.9 | 8.1 - 17.0 | `resume/blocks_TOP_from_404_inside_R.cnc` | Inside the outline, 13.30 deep, to Z-13.30 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 6.8 min |
| 975 - 1569 | 13.9 - 22.4 | 17.0 - 26.3 | `resume/blocks_TOP_from_975_inside_L.cnc` | Inside the outline, 13.30 deep, to Z-13.30 - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 8.6 min |
| 1570 - 1966 | 22.4 - 28.1 | 26.3 - 32.7 | `resume/blocks_TOP_from_1570_slot_R.cnc` | Open slot at 22.2 22.2, 301 mm2 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 10.4 min |
| 1967 - 2363 | 28.1 - 33.8 | 32.7 - 39.1 | `resume/blocks_TOP_from_1967_slot_R.cnc` | Open slot at 64.8 63.7, 301 mm2 - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.7 min |
| 2364 - 2861 | 33.8 - 40.9 | 39.1 - 45.8 | `resume/blocks_TOP_from_2364_floor2_R.cnc` | The floor at 1.50, exact - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 14.9 min |
| 2862 - 3243 | 40.9 - 46.3 | 45.8 - 50.7 | `resume/blocks_TOP_from_2862_floor2_L.cnc` | The floor at 1.50, exact - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.4 min |
| 3244 - 3636 | 46.3 - 51.9 | 50.7 - 55.3 | `resume/blocks_TOP_from_3244_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 15.9 min |
| 3637 - 4120 | 51.9 - 58.9 | 55.3 - 59.3 | `resume/blocks_TOP_from_3637_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 18.7 min |
| 4121 - 4440 | 58.9 - 63.4 | 59.3 - 63.2 | `resume/blocks_TOP_from_4121_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 18.9 min |
| 4441 - 4936 | 63.4 - 70.5 | 63.2 - 68.8 | `resume/blocks_TOP_from_4441_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3, T4, T20 again) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 20.7 min |
| 4937 - 5017 | 70.5 - 71.7 | 68.8 - 69.9 | `resume/blocks_TOP_from_4937_T3_countersinks.cnc` | T3 countersinks | T3 (then T4, T20) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 21.1 min |
| 5018 - 5096 | 71.7 - 72.8 | 69.9 - 71.5 | `resume/blocks_TOP_from_5018_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 21.9 min |
| 5097 - 5177 | 72.8 - 74.0 | 71.5 - 73.3 | `resume/blocks_TOP_from_5097_stage.cnc` | wing_block_R M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 23.4 min |
| 5178 - 5258 | 74.0 - 75.1 | 73.3 - 75.0 | `resume/blocks_TOP_from_5178_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 25.0 min |
| 5259 - 5360 | 75.1 - 76.6 | 75.0 - 76.9 | `resume/blocks_TOP_from_5259_stage.cnc` | wing_block_L M2 pilot 1.6 | T4 (then T20) | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 26.6 min |
| 5361 - 5640 | 76.6 - 80.6 | 76.9 - 80.8 | `resume/blocks_TOP_from_5361_outline_R.cnc` | The outline, 6.50 deep - wing_block_R | T20 | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 28.2 min |
| 5641 - 6188 | 80.6 - 88.4 | 80.8 - 88.6 | `resume/blocks_TOP_from_5641_outline_R_level2.cnc` | The outline, 6.50 deep - wing_block_R, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 28.6 min |
| 6189 - 6452 | 88.4 - 92.2 | 88.6 - 92.3 | `resume/blocks_TOP_from_6189_outline_L.cnc` | The outline, 6.50 deep - wing_block_L | T20 | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 29.3 min |
| 6453 - 7000 | 92.2 - 100.0 | 92.3 - 100.0 | `resume/blocks_TOP_from_6453_outline_L_level2.cnc` | The outline, 6.50 deep - wing_block_L, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X117.9 Y33.2, in the frame round the parts | 29.7 min |

## `blocks_BOTTOM_page.cnc` (35852 lines, about 61.3 min)

Longest re-run within one row, for a stop at the row's end: 11.7% of the lines (the row from 31358), and about 12.0 min of cutting (the row from 21454). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 105 | 0 - 0.3 | 0 - 0.4 | the original `blocks_BOTTOM_page.cnc` | its first stage, the facing | T20 | the raw face as its own header says, where the facing has not reached. **No raw face left** (the facing finished): use the next row, not this one | - |
| 106 - 1311 | 0.3 - 3.7 | 0.4 - 3.6 | `resume/blocks_BOTTOM_page_from_106_inside_R.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_R. Also for a stop shown in the facing or up to 50 lines past it, if no raw face is left | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 3.2 min |
| 1312 - 3219 | 3.7 - 9.0 | 3.6 - 8.7 | `resume/blocks_BOTTOM_page_from_1312_inside_L.cnc` | Inside the outline, 12.29 deep, to Z-12.29 - wing_block_L | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 6.0 min |
| 3220 - 3579 | 9.0 - 10.0 | 8.7 - 9.4 | `resume/blocks_BOTTOM_page_from_3220_slot_R.cnc` | Open slot at 26.0 39.9, 809 mm2 - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 9.1 min |
| 3580 - 3962 | 10.0 - 11.1 | 9.4 - 10.2 | `resume/blocks_BOTTOM_page_from_3580_slot_R.cnc` | Open slot at 68.6 46.0, 808 mm2 - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 10.0 min |
| 3963 - 5147 | 11.1 - 14.4 | 10.2 - 13.1 | `resume/blocks_BOTTOM_page_from_3963_floor4_R.cnc` | The floor at 4.39, exact - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 11.0 min |
| 5148 - 6144 | 14.4 - 17.1 | 13.1 - 15.9 | `resume/blocks_BOTTOM_page_from_5148_floor15_R.cnc` | The floor at 14.99, exact - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 12.3 min |
| 6145 - 7171 | 17.1 - 20.0 | 15.9 - 18.3 | `resume/blocks_BOTTOM_page_from_6145_floor4_L.cnc` | The floor at 4.39, exact - wing_block_L | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 14.6 min |
| 7172 - 7831 | 20.0 - 21.8 | 18.3 - 20.0 | `resume/blocks_BOTTOM_page_from_7172_floor15_L.cnc` | The floor at 14.99, exact - wing_block_L | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 15.9 min |
| 7832 - 10944 | 21.8 - 30.5 | 20.0 - 29.3 | `resume/blocks_BOTTOM_page_from_7832_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 18.2 min |
| 10945 - 14394 | 30.5 - 40.1 | 29.3 - 39.1 | `resume/blocks_BOTTOM_page_from_10945_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 29.3 min |
| 14395 - 17934 | 40.1 - 50.0 | 39.1 - 49.2 | `resume/blocks_BOTTOM_page_from_14395_slopes_R_at40pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 31.1 min |
| 17935 - 21453 | 50.0 - 59.8 | 49.2 - 59.3 | `resume/blocks_BOTTOM_page_from_17935_slopes_R_at50pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 32.5 min |
| 21454 - 25038 | 59.8 - 69.8 | 59.3 - 69.9 | `resume/blocks_BOTTOM_page_from_21454_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 35.3 min |
| 25039 - 28489 | 69.8 - 79.5 | 69.9 - 79.5 | `resume/blocks_BOTTOM_page_from_25039_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 47.3 min |
| 28490 - 31357 | 79.5 - 87.5 | 79.5 - 87.3 | `resume/blocks_BOTTOM_page_from_28490_slopes_L_at79pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 48.8 min |
| 31358 - 35536 | 87.5 - 99.1 | 87.3 - 98.9 | `resume/blocks_BOTTOM_page_from_31358_slopes_L_at87pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 50.2 min |
| 35537 - 35852 | 99.1 - 100.0 | 98.9 - 100.0 | `resume/blocks_BOTTOM_page_from_35537_bores.cnc` | The M3 holes, bored with T20 | T20 (then T3) | raw face, X56.2 Y43.0, in the frame round the parts | 53.0 min |

## `blocks_BOTTOM_engrave.cnc` (1871 lines, about 4.9 min)

Longest re-run within one row, for a stop at the row's end: 10.4% of the lines (the row from 563), and about 0.5 min of cutting (the row from 207). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 206 | 0.0 - 11.0 | 0.0 - 13.4 | `resume/blocks_BOTTOM_engrave_from_24_engrave_R.cnc` | **FROM THE START** (Z0 on the raw face, as the original). The engraving - wing_block_R | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 0.2 min |
| 207 - 387 | 11.0 - 20.7 | 13.4 - 22.9 | `resume/blocks_BOTTOM_engrave_from_207_engrave_R_at11pct.cnc` | The engraving - wing_block_R, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 0.6 min |
| 388 - 562 | 20.7 - 30.0 | 22.9 - 32.2 | `resume/blocks_BOTTOM_engrave_from_388_engrave_R_at21pct.cnc` | The engraving - wing_block_R, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 1.1 min |
| 563 - 756 | 30.0 - 40.4 | 32.2 - 42.3 | `resume/blocks_BOTTOM_engrave_from_563_engrave_R_at30pct.cnc` | The engraving - wing_block_R, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 1.6 min |
| 757 - 940 | 40.4 - 50.2 | 42.3 - 51.8 | `resume/blocks_BOTTOM_engrave_from_757_engrave_R_at40pct.cnc` | The engraving - wing_block_R, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 2.0 min |
| 941 - 1122 | 50.2 - 60.0 | 51.8 - 61.8 | `resume/blocks_BOTTOM_engrave_from_941_engrave_L.cnc` | The engraving - wing_block_L | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 2.5 min |
| 1123 - 1309 | 60.0 - 70.0 | 61.8 - 71.5 | `resume/blocks_BOTTOM_engrave_from_1123_engrave_L_at60pct.cnc` | The engraving - wing_block_L, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 3.0 min |
| 1310 - 1497 | 70.0 - 80.0 | 71.5 - 81.2 | `resume/blocks_BOTTOM_engrave_from_1310_engrave_L_at70pct.cnc` | The engraving - wing_block_L, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 3.5 min |
| 1498 - 1684 | 80.0 - 90.0 | 81.2 - 90.9 | `resume/blocks_BOTTOM_engrave_from_1498_engrave_L_at80pct.cnc` | The engraving - wing_block_L, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 4.0 min |
| 1685 - 1871 | 90.0 - 100.0 | 90.9 - 100.0 | `resume/blocks_BOTTOM_engrave_from_1685_engrave_L_at90pct.cnc` | The engraving - wing_block_L, continued | T2 | raw face, X56.2 Y43.0, in the frame round the parts | 4.4 min |

## `blocks_BOTTOM_outline.cnc` (7818 lines, about 16.2 min)

Longest re-run within one row, for a stop at the row's end: 9.6% of the lines (the row from 2023), and about 2.5 min of cutting (the row from 5453). The original has no rapid below 0.3 over the faced face other than straight up.

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 320 | 0.0 - 4.1 | 0.0 - 4.3 | `resume/blocks_BOTTOM_outline_from_25_outline_R.cnc` | **FROM THE START** (Z0 on the raw face, as the original). The outline, part by part, down to the skin - wing_block_R | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 0.0 min |
| 321 - 668 | 4.1 - 8.5 | 4.3 - 8.3 | `resume/blocks_BOTTOM_outline_from_321_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_block_R, level 2, 9.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 0.5 min |
| 669 - 1419 | 8.5 - 18.2 | 8.3 - 17.0 | `resume/blocks_BOTTOM_outline_from_669_outline_R_level3.cnc` | The outline, part by part, down to the skin - wing_block_R, level 3, 13.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 0.9 min |
| 1420 - 1753 | 18.2 - 22.4 | 17.0 - 20.8 | `resume/blocks_BOTTOM_outline_from_1420_outline_L.cnc` | The outline, part by part, down to the skin - wing_block_L | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 1.8 min |
| 1754 - 2022 | 22.4 - 25.9 | 20.8 - 23.7 | `resume/blocks_BOTTOM_outline_from_1754_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_block_L, level 2, 9.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 2.3 min |
| 2023 - 2775 | 25.9 - 35.5 | 23.7 - 32.3 | `resume/blocks_BOTTOM_outline_from_2023_outline_L_level3.cnc` | The outline, part by part, down to the skin - wing_block_L, level 3, 13.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 2.7 min |
| 2776 - 3435 | 35.5 - 43.9 | 32.3 - 42.3 | `resume/blocks_BOTTOM_outline_from_2776_heldback.cnc` | The cuts the page held back for the skin | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 3.7 min |
| 3436 - 4095 | 43.9 - 52.4 | 42.3 - 52.5 | `resume/blocks_BOTTOM_outline_from_3436_heldback_at44pct.cnc` | The cuts the page held back for the skin, continued | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 5.0 min |
| 4096 - 4358 | 52.4 - 55.7 | 52.5 - 56.7 | `resume/blocks_BOTTOM_outline_from_4096_heldback_at52pct.cnc` | The cuts the page held back for the skin, continued | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 7.5 min |
| 4359 - 4901 | 55.7 - 62.7 | 56.7 - 64.1 | `resume/blocks_BOTTOM_outline_from_4359_heldback_at56pct.cnc` | The cuts the page held back for the skin, continued | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 8.7 min |
| 4902 - 5452 | 62.7 - 69.7 | 64.1 - 72.9 | `resume/blocks_BOTTOM_outline_from_4902_heldback_at63pct.cnc` | The cuts the page held back for the skin, continued | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 8.9 min |
| 5453 - 6135 | 69.7 - 78.5 | 72.9 - 83.5 | `resume/blocks_BOTTOM_outline_from_5453_heldback_at70pct.cnc` | The cuts the page held back for the skin, continued | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 10.8 min |
| 6136 - 6534 | 78.5 - 83.6 | 83.5 - 87.4 | `resume/blocks_BOTTOM_outline_from_6136_free.cnc` | Free the parts, 1 mm steps | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 13.3 min |
| 6535 - 6830 | 83.6 - 87.4 | 87.4 - 90.4 | `resume/blocks_BOTTOM_outline_from_6535_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 15.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 14.0 min |
| 6831 - 7125 | 87.4 - 91.1 | 90.4 - 93.3 | `resume/blocks_BOTTOM_outline_from_6831_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 16.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 14.5 min |
| 7126 - 7818 | 91.1 - 100.0 | 93.3 - 100.0 | `resume/blocks_BOTTOM_outline_from_7126_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 17.00 deep from the raw face | T20 | raw face, X56.2 Y43.0, in the frame round the parts | 15.1 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 151.3), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 63 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids, by construction:** below 0.3 over Z0 a rapid only ever goes straight up out of a cut. Every other rapid there is a feed: straight down at F360, any other way at F1200 (the Z1's own rapid speed) or slower so Z stays under 600 (0 lines made feeds in these 63 files; the rest come as feeds already from the patched originals). Above 0.3 the only wood is the flat faced face (on a second side faced only round the parts, Z0 is its raw face, and there is no wood above it), so no rapid comes within 0.3 of the wood at the right zero. That holds exactly, not only on a grid: the review found block1's 0.1 mm grid misses a cusp of oak 0.2 wide and a slope under the bit's edge. In that grid the least clearance of any rapid is 0.50 mm.
- **Zero off by 0.5** in X, Y or Z, and in X or Y with Z low together (against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off alone. oak_nc.deslam ran on every file with those 9 shifts (0 more rapids made feeds).
- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (12 files, marked in the Z0 column). The original's facing moves with its zero, a restart's is already done, so the countersinks come out as much too deep: from 0.24 low T3's plain shank rubs their rims (0.31 into them at 0.5 low, 0.31 with XY 0.5 off too). Those files say "touch off to 0.1".
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file). Every feed move the restart shares with the original runs at the original's own feed (0 lines had it put back, where a rapid made a feed or block1's entry had left another feed in force); none runs faster, and 0 run slower outside the re-entry. feed_by_load.py, rerun on each restart with what was cut before it, slows nothing.
- **The first move back down:** a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid. Where the original's own entry there is a ramp, or a side cut after a feed down an open slot, that move keeps the original's feed (a ramp's Z rate is low). The first move that meets wood is always a feed.
- **After a tool change** nothing moves in Z before the first XY move (the spindle parks over the tool setter at G53 Z-20, far over Z15): that XY move is a rapid that carries the Z, so the bit leaves the setter at the parked height and comes down to Z15 only while it crosses (review 2026-12-12; 63 restarts had resume_at's lone G0 Z put onto it). No move below it was in the originals.
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: none.
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it: flat faced face 3 mm round it at the restart and still at the end of the program (heights only go down, so all the way between), and on the second side the top side cut nothing under it but its facing.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.
