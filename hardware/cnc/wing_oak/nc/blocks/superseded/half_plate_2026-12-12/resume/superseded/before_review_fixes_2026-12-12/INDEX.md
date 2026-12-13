# Restart files: `blocks` (oak block, 45 x 138 x 21.5 blank)

Built 2026-12-12 04:38 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). Kai, 2026-12-12: the job started on the machine and did not finish, and which file and line it stopped at is not known. So every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file inside long stages.

## How to pick

1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or the stage it was cutting.
2. Pick the row whose range contains that line or percent. If unsure, take the row before: it only cuts again, in air, what was already cut. Take the row before too if the line is within 50 lines of a row's start (the Carvera reads ahead of the bit).
3. If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the blank lies, and Z on the surface the row names (it is on line 2 of the file, with an X Y to touch off at). If it was stopped cleanly and nothing moved, the same rule still applies to Z: these files zero on the surface named on line 2, not on the raw face the original zeroed on (that face is cut away).
4. Load the bit the row names and run the file. Then carry on with the job: each restart's header ends with a NEXT line.
5. **After restarting the page or the engraving file** (so Z0 is now on the faced face): run the engraving and the outline from the rows marked FROM THE START, not the originals. The originals zero on the raw face, which the page faces away: with Z0 on the faced face they would cut 1.00 too deep.
6. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/blocks/<program>.cnc --line N` (or `--percent P`). It backs up 50 lines, then to the last link, writes the file here and runs every check below on it.

The ranges are the original file's own line numbers. "% lines" is the share of its lines; "% bytes" the share of its size (the two differ a little; use whichever the Carvera shows, both point at the same row).

## The programs these restarts are for

These match only these files (the ones in `nc/blocks/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py blocks`).

| Program | Lines | md5 | Time (nc_time) |
|---|---|---|---|
| `blocks_TOP.cnc` | 6245 | `aaa3f55687d923a2e4a031888e673e55` | 17.7 min |
| `blocks_BOTTOM_page.cnc` | 64318 | `6af05c09ccdf47ad74bd2dd95bf32de4` | 70.4 min |
| `blocks_BOTTOM_engrave.cnc` | 798 | `37f62840ae77f25800f4cfc4b0edd77e` | 2.1 min |
| `blocks_BOTTOM_outline.cnc` | 19515 | `e861a9b919bf95eeb9ed35e57ec7794b` | 24.8 min |

These are the default 21.5-thick build (blank 45 x 138 x 21.5; the bottom files say "built for the blank 21.00 thick after the top's facing"). The 21.0-thick variant that was also built and checked is NOT in `nc/blocks/`: its programs are in `superseded/nc_review_attempts/blocks_stock_21.0_variant/` (different md5s) and only its check, `blocks_check_stock_21.0_thick.json`, sits in `nc/blocks/`. No restarts were made for it.

## `blocks_TOP.cnc` (6245 lines, about 17.7 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 71 | 0 - 1.1 | 0 - 1.6 | the original `blocks_TOP.cnc` | its first stage, the facing | T20 | as its own header says: the raw face, which is still there if it stopped before the facing finished: touch off where the facing has not reached | - |
| 72 - 313 | 1.1 - 5.0 | 1.6 - 7.7 | `resume/blocks_TOP_from_72_bores.cnc` | The M3 holes, bored with T20 | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X22.4 Y22.4, on wing_block_R. **T3 countersinks: touch off to 0.1** | 2.7 min |
| 314 - 898 | 5.0 - 14.4 | 7.7 - 17.8 | `resume/blocks_TOP_from_314_inside_R.cnc` | Inside the outline, 16.50 deep - wing_block_R | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X16.9 Y16.9, on wing_block_R. **T3 countersinks: touch off to 0.1** | 4.0 min |
| 899 - 1479 | 14.4 - 23.7 | 17.8 - 28.3 | `resume/blocks_TOP_from_899_inside_L.cnc` | Inside the outline, 16.50 deep - wing_block_L | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X16.9 Y121.0, on wing_block_L. **T3 countersinks: touch off to 0.1** | 5.8 min |
| 1480 - 1837 | 23.7 - 29.4 | 28.3 - 34.6 | `resume/blocks_TOP_from_1480_slot_R.cnc` | Open slot at 22.5 14.4, 301 mm2 - wing_block_R | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X15.6 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 7.6 min |
| 1838 - 2204 | 29.4 - 35.3 | 34.6 - 41.4 | `resume/blocks_TOP_from_1838_slot_L.cnc` | Open slot at 22.5 123.5, 301 mm2 - wing_block_L | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X15.6 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 9.8 min |
| 2205 - 2701 | 35.3 - 43.3 | 41.4 - 49.1 | `resume/blocks_TOP_from_2205_floor2_R.cnc` | The floor at 1.50, exact - wing_block_R | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X15.6 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 12.0 min |
| 2702 - 3093 | 43.3 - 49.5 | 49.1 - 54.9 | `resume/blocks_TOP_from_2702_floor2_L.cnc` | The floor at 1.50, exact - wing_block_L | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X13.5 Y87.1, on wing_block_L. **T3 countersinks: touch off to 0.1** | 12.5 min |
| 3094 - 3168 | 49.5 - 50.7 | 54.9 - 56.1 | `resume/blocks_TOP_from_3094_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.1 min |
| 3169 - 3655 | 50.7 - 58.5 | 56.1 - 60.7 | `resume/blocks_TOP_from_3169_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.2 min |
| 3656 - 3820 | 58.5 - 61.2 | 60.7 - 62.4 | `resume/blocks_TOP_from_3656_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.5 min |
| 3821 - 4300 | 61.2 - 68.9 | 62.4 - 68.5 | `resume/blocks_TOP_from_3821_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3, T2, T20 again) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 13.6 min |
| 4301 - 4383 | 68.9 - 70.2 | 68.5 - 69.6 | `resume/blocks_TOP_from_4301_T3_countersinks.cnc` | T3 countersinks | T3 (then T2, T20) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 14.0 min |
| 4384 - 4422 | 70.2 - 70.8 | 69.6 - 70.1 | `resume/blocks_TOP_from_4384_T2_marks.cnc` | T2 centre marks for the pilots | T2 (then T20) | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts | 14.8 min |
| 4423 - 4737 | 70.8 - 75.9 | 70.1 - 75.2 | `resume/blocks_TOP_from_4423_outline_R.cnc` | The outline, 6.50 deep - wing_block_R | T20 | faced face, 0.50 under the raw face, X10.2 Y68.9, in the frame round the parts | 15.4 min |
| 4738 - 5337 | 75.9 - 85.5 | 75.2 - 85.0 | `resume/blocks_TOP_from_4738_outline_R_level2.cnc` | The outline, 6.50 deep - wing_block_R, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y69.0, in the frame round the parts | 15.8 min |
| 5338 - 5638 | 85.5 - 90.3 | 85.0 - 90.0 | `resume/blocks_TOP_from_5338_outline_L.cnc` | The outline, 6.50 deep - wing_block_L | T20 | faced face, 0.50 under the raw face, X10.1 Y69.0, in the frame round the parts | 16.5 min |
| 5639 - 6245 | 90.3 - 100.0 | 90.0 - 100.0 | `resume/blocks_TOP_from_5639_outline_L_level2.cnc` | The outline, 6.50 deep - wing_block_L, level 2, 6.50 deep from the raw face | T20 | faced face, 0.50 under the raw face, X10.1 Y68.9, in the frame round the parts | 17.0 min |

## `blocks_BOTTOM_page.cnc` (64318 lines, about 70.4 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 70 | 0 - 0.1 | 0 - 0.1 | the original `blocks_BOTTOM_page.cnc` | its first stage, the facing | T20 | as its own header says: the raw face, which is still there if it stopped before the facing finished: touch off where the facing has not reached | - |
| 71 - 7736 | 0.1 - 12.0 | 0.1 - 11.3 | `resume/blocks_BOTTOM_page_from_71_inside_R.cnc` | Inside the outline, 16.30 deep - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X22.6 Y22.4, on wing_block_R | 2.7 min |
| 7737 - 14340 | 12.0 - 22.3 | 11.3 - 20.8 | `resume/blocks_BOTTOM_page_from_7737_inside_L.cnc` | Inside the outline, 16.30 deep - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X22.6 Y88.1, on wing_block_L | 8.7 min |
| 14341 - 14931 | 22.3 - 23.2 | 20.8 - 21.5 | `resume/blocks_BOTTOM_page_from_14341_slot_R.cnc` | Open slot at 24.7 34.2, 1313 mm2 - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X21.6 Y11.8, on wing_block_R | 14.6 min |
| 14932 - 15445 | 23.2 - 24.0 | 21.5 - 22.1 | `resume/blocks_BOTTOM_page_from_14932_slot_L.cnc` | Open slot at 24.7 103.7, 1313 mm2 - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X21.6 Y126.1, on wing_block_L | 15.5 min |
| 15446 - 20189 | 24.0 - 31.4 | 22.1 - 29.7 | `resume/blocks_BOTTOM_page_from_15446_floor15_R.cnc` | The floor at 14.99, exact - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.4 Y68.9, in the frame round the parts | 16.5 min |
| 20190 - 24753 | 31.4 - 38.5 | 29.7 - 37.0 | `resume/blocks_BOTTOM_page_from_20190_floor15_L.cnc` | The floor at 14.99, exact - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.4 Y68.9, in the frame round the parts | 21.1 min |
| 24754 - 28620 | 38.5 - 44.5 | 37.0 - 42.2 | `resume/blocks_BOTTOM_page_from_24754_walls_R.cnc` | 3D finish of the walls, contours - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.4 Y68.9, in the frame round the parts | 25.6 min |
| 28621 - 33833 | 44.5 - 52.6 | 42.2 - 50.7 | `resume/blocks_BOTTOM_page_from_28621_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_block_R | T20 (then T3) | faced face, 1.00 under the raw face, X34.4 Y68.9, in the frame round the parts | 34.0 min |
| 33834 - 39094 | 52.6 - 60.8 | 50.7 - 59.4 | `resume/blocks_BOTTOM_page_from_33834_slopes_R_at53pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.4 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 37.8 min |
| 39095 - 44360 | 60.8 - 69.0 | 59.4 - 67.7 | `resume/blocks_BOTTOM_page_from_39095_slopes_R_at61pct.cnc` | 3D finish of the slopes, in rows - wing_block_R, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.5 Y69.4, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 42.5 min |
| 44361 - 48144 | 69.0 - 74.9 | 67.7 - 73.1 | `resume/blocks_BOTTOM_page_from_44361_walls_L.cnc` | 3D finish of the walls, contours - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.5 Y69.4, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 47.5 min |
| 48145 - 53255 | 74.9 - 82.8 | 73.1 - 81.7 | `resume/blocks_BOTTOM_page_from_48145_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_block_L | T20 (then T3) | faced face, 1.00 under the raw face, X34.5 Y69.4, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 55.8 min |
| 53256 - 58820 | 82.8 - 91.5 | 81.7 - 91.0 | `resume/blocks_BOTTOM_page_from_53256_slopes_L_at83pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 59.7 min |
| 58821 - 64245 | 91.5 - 99.9 | 91.0 - 99.9 | `resume/blocks_BOTTOM_page_from_58821_slopes_L_at91pct.cnc` | 3D finish of the slopes, in rows - wing_block_L, continued | T20 (then T3) | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 64.4 min |
| 64246 - 64318 | 99.9 - 100.0 | 99.9 - 100.0 | `resume/blocks_BOTTOM_page_from_64246_T3_countersinks.cnc` | T3 countersinks | T3 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts. **T3 countersinks: touch off to 0.1** | 69.4 min |

## `blocks_BOTTOM_engrave.cnc` (798 lines, about 2.1 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 95 | 0.0 - 11.9 | 0.0 - 19.4 | `resume/blocks_BOTTOM_engrave_from_22_engrave_R.cnc` | **FROM THE START** (Z0 on the faced face). The engraving - wing_block_R | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.1 min |
| 96 - 173 | 11.9 - 21.7 | 19.4 - 28.0 | `resume/blocks_BOTTOM_engrave_from_96_engrave_R_at12pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.3 min |
| 174 - 252 | 21.7 - 31.6 | 28.0 - 36.9 | `resume/blocks_BOTTOM_engrave_from_174_engrave_R_at22pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.5 min |
| 253 - 325 | 31.6 - 40.7 | 36.9 - 45.2 | `resume/blocks_BOTTOM_engrave_from_253_engrave_R_at32pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.7 min |
| 326 - 405 | 40.7 - 50.8 | 45.2 - 54.1 | `resume/blocks_BOTTOM_engrave_from_326_engrave_R_at41pct.cnc` | The engraving - wing_block_R, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.8 min |
| 406 - 479 | 50.8 - 60.0 | 54.1 - 64.2 | `resume/blocks_BOTTOM_engrave_from_406_engrave_L.cnc` | The engraving - wing_block_L | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 1.0 min |
| 480 - 563 | 60.0 - 70.6 | 64.2 - 73.7 | `resume/blocks_BOTTOM_engrave_from_480_engrave_L_at60pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 1.3 min |
| 564 - 636 | 70.6 - 79.7 | 73.7 - 82.1 | `resume/blocks_BOTTOM_engrave_from_564_engrave_L_at71pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 1.5 min |
| 637 - 715 | 79.7 - 89.6 | 82.1 - 91.2 | `resume/blocks_BOTTOM_engrave_from_637_engrave_L_at80pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 1.7 min |
| 716 - 798 | 89.6 - 100.0 | 91.2 - 100.0 | `resume/blocks_BOTTOM_engrave_from_716_engrave_L_at90pct.cnc` | The engraving - wing_block_L, continued | T2 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 1.9 min |

## `blocks_BOTTOM_outline.cnc` (19515 lines, about 24.8 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 356 | 0.0 - 1.8 | 0.0 - 1.7 | `resume/blocks_BOTTOM_outline_from_24_outline_R.cnc` | **FROM THE START** (Z0 on the faced face). The outline, part by part, down to the skin - wing_block_R | T20 | faced face, 1.00 under the raw face, X34.7 Y68.9, in the frame round the parts | 0.0 min |
| 357 - 752 | 1.8 - 3.9 | 1.7 - 3.5 | `resume/blocks_BOTTOM_outline_from_357_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_block_R, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.8 Y69.2, in the frame round the parts | 0.0 min |
| 753 - 1318 | 3.9 - 6.8 | 3.5 - 6.0 | `resume/blocks_BOTTOM_outline_from_753_outline_R_level3.cnc` | The outline, part by part, down to the skin - wing_block_R, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.8 Y69.2, in the frame round the parts | 0.4 min |
| 1319 - 1697 | 6.8 - 8.7 | 6.0 - 7.7 | `resume/blocks_BOTTOM_outline_from_1319_outline_L.cnc` | The outline, part by part, down to the skin - wing_block_L | T20 | faced face, 1.00 under the raw face, X34.8 Y69.2, in the frame round the parts | 1.1 min |
| 1698 - 2006 | 8.7 - 10.3 | 7.7 - 9.1 | `resume/blocks_BOTTOM_outline_from_1698_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_block_L, level 2, 9.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 1.6 min |
| 2007 - 2599 | 10.3 - 13.3 | 9.1 - 11.9 | `resume/blocks_BOTTOM_outline_from_2007_outline_L_level3.cnc` | The outline, part by part, down to the skin - wing_block_L, level 3, 13.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.0 min |
| 2600 - 4499 | 13.3 - 23.1 | 11.9 - 22.2 | `resume/blocks_BOTTOM_outline_from_2600_heldback.cnc` | The cuts the page held back for the skin | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 2.6 min |
| 4500 - 6384 | 23.1 - 32.7 | 22.2 - 32.4 | `resume/blocks_BOTTOM_outline_from_4500_heldback_at23pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 5.6 min |
| 6385 - 8275 | 32.7 - 42.4 | 32.4 - 42.3 | `resume/blocks_BOTTOM_outline_from_6385_heldback_at33pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 9.2 min |
| 8276 - 10190 | 42.4 - 52.2 | 42.3 - 52.6 | `resume/blocks_BOTTOM_outline_from_8276_heldback_at42pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 11.5 min |
| 10191 - 12095 | 52.2 - 62.0 | 52.6 - 63.1 | `resume/blocks_BOTTOM_outline_from_10191_heldback_at52pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 14.0 min |
| 12096 - 13997 | 62.0 - 71.7 | 63.1 - 73.3 | `resume/blocks_BOTTOM_outline_from_12096_heldback_at62pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 18.6 min |
| 13998 - 14992 | 71.7 - 76.8 | 73.3 - 78.6 | `resume/blocks_BOTTOM_outline_from_13998_heldback_at72pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 20.1 min |
| 14993 - 16321 | 76.8 - 83.6 | 78.6 - 85.6 | `resume/blocks_BOTTOM_outline_from_14993_heldback_at77pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 20.7 min |
| 16322 - 17810 | 83.6 - 91.3 | 85.6 - 93.4 | `resume/blocks_BOTTOM_outline_from_16322_heldback_at84pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 21.5 min |
| 17811 - 18022 | 91.3 - 92.3 | 93.4 - 94.2 | `resume/blocks_BOTTOM_outline_from_17811_free.cnc` | Free the parts, 1 mm steps | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 22.0 min |
| 18023 - 18379 | 92.3 - 94.2 | 94.2 - 95.6 | `resume/blocks_BOTTOM_outline_from_18023_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 15.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 22.5 min |
| 18380 - 18728 | 94.2 - 96.0 | 95.6 - 97.0 | `resume/blocks_BOTTOM_outline_from_18380_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 16.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 23.1 min |
| 18729 - 19515 | 96.0 - 100.0 | 97.0 - 100.0 | `resume/blocks_BOTTOM_outline_from_18729_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 17.00 deep from the raw face | T20 | faced face, 1.00 under the raw face, X34.9 Y68.9, in the frame round the parts | 23.7 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 45), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 61 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids:** no rapid comes within 0.3 mm of the wood left at that moment (least clearance over all files: 0.30 mm). Rapids that did were made feeds by oak_nc.deslam's converter (253 lines in all).
- **Zero off by 0.5** in X, Y or Z (the skill's audit, against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off. oak_nc.deslam ran on every file the same way (994 rapids made feeds in all).
- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (19 files, marked in the Z0 column). The original's facing moves with its zero, a restart's is already done, so the countersinks come out as much too deep: from 0.24 low T3's plain shank rubs their rims (0.31 into them at 0.5 low). Those files say "touch off to 0.1".
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file); feed_by_load.py, rerun on each restart with what was cut before it, slows nothing (the load rule holds).
- **The first move back down** is a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid (where the original's own entry there is a ramp, the ramp runs at F300 until it stops going down).
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: none.
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it, and the simulation has that surface flat under the whole bit there.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.
