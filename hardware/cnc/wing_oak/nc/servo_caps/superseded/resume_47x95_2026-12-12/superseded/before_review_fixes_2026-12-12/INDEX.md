# Restart files: `servo_caps` (oak servo cap, 47 x 95 x 20.5 blank)

Built 2026-12-12 04:37 by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). Kai, 2026-12-12: the job started on the machine and did not finish, and which file and line it stopped at is not known. So every program below has restart files at every stage, every tool load, every outline level, and about every 10% of the file inside long stages.

## How to pick

1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or the stage it was cutting.
2. Pick the row whose range contains that line or percent. If unsure, take the row before: it only cuts again, in air, what was already cut. Take the row before too if the line is within 50 lines of a row's start (the Carvera reads ahead of the bit).
3. If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the blank lies, and Z on the surface the row names (it is on line 2 of the file, with an X Y to touch off at). If it was stopped cleanly and nothing moved, the same rule still applies to Z: these files zero on the surface named on line 2, not on the raw face the original zeroed on (that face is cut away).
4. Load the bit the row names and run the file. Then carry on with the job: each restart's header ends with a NEXT line.
5. **After restarting the page or the engraving file** (so Z0 is now on the faced face): run the engraving and the outline from the rows marked FROM THE START, not the originals. The originals zero on the raw face, which the page faces away: with Z0 on the faced face they would cut 0.50 too deep.
6. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/resume_menu.py hardware/cnc/wing_oak/nc/servo_caps/<program>.cnc --line N` (or `--percent P`). It backs up 50 lines, then to the last link, writes the file here and runs every check below on it.

The ranges are the original file's own line numbers. "% lines" is the share of its lines; "% bytes" the share of its size (the two differ a little; use whichever the Carvera shows, both point at the same row).

## The programs these restarts are for

These match only these files (the ones in `nc/servo_caps/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py servo_caps`).

| Program | Lines | md5 | Time (nc_time) |
|---|---|---|---|
| `servo_caps_TOP.cnc` | 19691 | `69a2a84188540274b10cbd8ba2a8610c` | 27.0 min |
| `servo_caps_BOTTOM_page.cnc` | 45053 | `17157b4c2b09c939f6f92946779ad06d` | 39.0 min |
| `servo_caps_BOTTOM_engrave.cnc` | 1812 | `acf4441f5e4ca57577db2031d2a129bd` | 3.8 min |
| `servo_caps_BOTTOM_outline.cnc` | 26429 | `72a045bbf1da13a730fd951a206f1ecd` | 27.9 min |

## `servo_caps_TOP.cnc` (19691 lines, about 27.0 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 74 | 0 - 0.4 | 0 - 0.5 | the original `servo_caps_TOP.cnc` | its first stage, the facing | T20 | as its own header says: the raw face, which is still there if it stopped before the facing finished: touch off where the facing has not reached | - |
| 75 - 141 | 0.4 - 0.7 | 0.5 - 1.0 | `resume/servo_caps_TOP_from_75_bore8p5_R.cnc` | The 8.5 bore through the end - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X23.4 Y23.4, on wing_cap_servo_R | 2.0 min |
| 142 - 208 | 0.7 - 1.1 | 1.0 - 1.4 | `resume/servo_caps_TOP_from_142_bore8p5_L.cnc` | The 8.5 bore through the end - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X23.4 Y66.1, on wing_cap_servo_L | 3.2 min |
| 209 - 1393 | 1.1 - 7.1 | 1.4 - 7.2 | `resume/servo_caps_TOP_from_209_inside_R.cnc` | Inside the outline, 18.90 deep - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X28.3 Y18.6, on wing_cap_servo_R | 4.2 min |
| 1394 - 2565 | 7.1 - 13.0 | 7.2 - 12.9 | `resume/servo_caps_TOP_from_1394_inside_L.cnc` | Inside the outline, 18.90 deep - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X28.3 Y76.3, on wing_cap_servo_L | 6.5 min |
| 2566 - 3998 | 13.0 - 20.3 | 12.9 - 20.5 | `resume/servo_caps_TOP_from_2566_opening_R.cnc` | Opening at 33.1 14.9, 22 mm2 - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 8.8 min |
| 3999 - 5449 | 20.3 - 27.7 | 20.5 - 28.2 | `resume/servo_caps_TOP_from_3999_opening_R_at20pct.cnc` | Opening at 33.1 14.9, 22 mm2 - wing_cap_servo_R, continued | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 9.0 min |
| 5450 - 6881 | 27.7 - 34.9 | 28.2 - 35.8 | `resume/servo_caps_TOP_from_5450_opening_L.cnc` | Opening at 33.1 80.0, 22 mm2 - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 9.2 min |
| 6882 - 8331 | 34.9 - 42.3 | 35.8 - 43.5 | `resume/servo_caps_TOP_from_6882_opening_L_at35pct.cnc` | Opening at 33.1 80.0, 22 mm2 - wing_cap_servo_L, continued | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 9.4 min |
| 8332 - 8526 | 42.3 - 43.3 | 43.5 - 44.4 | `resume/servo_caps_TOP_from_8332_slot_R.cnc` | Open slot at 23.0 15.0, 440 mm2 - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 9.6 min |
| 8527 - 8721 | 43.3 - 44.3 | 44.4 - 45.3 | `resume/servo_caps_TOP_from_8527_slot_L.cnc` | Open slot at 23.0 79.9, 440 mm2 - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 10.6 min |
| 8722 - 9219 | 44.3 - 46.8 | 45.3 - 47.3 | `resume/servo_caps_TOP_from_8722_floor3_R.cnc` | The floor at 2.94, exact - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X33.5 Y47.3, in the frame round the parts | 11.5 min |
| 9220 - 9938 | 46.8 - 50.5 | 47.3 - 51.1 | `resume/servo_caps_TOP_from_9220_floor19_R.cnc` | The floor at 18.80, exact - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X34.2 Y60.7, on wing_cap_servo_L | 12.2 min |
| 9939 - 11556 | 50.5 - 58.7 | 51.1 - 59.9 | `resume/servo_caps_TOP_from_9939_edges_R.cnc` | The openings' edges, inner contours - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X34.2 Y60.7, on wing_cap_servo_L | 13.6 min |
| 11557 - 12088 | 58.7 - 61.4 | 59.9 - 62.2 | `resume/servo_caps_TOP_from_11557_floor3_L.cnc` | The floor at 2.94, exact - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X34.2 Y60.7, on wing_cap_servo_L | 14.4 min |
| 12089 - 12822 | 61.4 - 65.1 | 62.2 - 66.1 | `resume/servo_caps_TOP_from_12089_floor19_L.cnc` | The floor at 18.80, exact - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 15.1 min |
| 12823 - 14526 | 65.1 - 73.8 | 66.1 - 75.4 | `resume/servo_caps_TOP_from_12823_edges_L.cnc` | The openings' edges, inner contours - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 16.5 min |
| 14527 - 14776 | 73.8 - 75.0 | 75.4 - 76.4 | `resume/servo_caps_TOP_from_14527_walls_R.cnc` | 3D finish of the walls, contours - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 17.2 min |
| 14777 - 16320 | 75.0 - 82.9 | 76.4 - 84.0 | `resume/servo_caps_TOP_from_14777_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_cap_servo_R | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 19.6 min |
| 16321 - 16576 | 82.9 - 84.2 | 84.0 - 85.0 | `resume/servo_caps_TOP_from_16321_walls_L.cnc` | 3D finish of the walls, contours - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 20.4 min |
| 16577 - 17447 | 84.2 - 88.6 | 85.0 - 89.2 | `resume/servo_caps_TOP_from_16577_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_cap_servo_L | T20 (then T2, T20 again) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 22.4 min |
| 17448 - 17516 | 88.6 - 89.0 | 89.2 - 89.4 | `resume/servo_caps_TOP_from_17448_T2_marks.cnc` | T2 centre marks for the pilots | T2 (then T20) | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 23.3 min |
| 17517 - 17893 | 89.0 - 90.9 | 89.4 - 91.2 | `resume/servo_caps_TOP_from_17517_outline_R.cnc` | The outline, 11.25 deep - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X38.1 Y47.4, in the frame round the parts | 24.3 min |
| 17894 - 18585 | 90.9 - 94.4 | 91.2 - 94.6 | `resume/servo_caps_TOP_from_17894_outline_R_level2.cnc` | The outline, 11.25 deep - wing_cap_servo_R, level 2, 11.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X38.1 Y47.6, in the frame round the parts | 24.8 min |
| 18586 - 18955 | 94.4 - 96.3 | 94.6 - 96.4 | `resume/servo_caps_TOP_from_18586_outline_L.cnc` | The outline, 11.25 deep - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X38.1 Y47.6, in the frame round the parts | 25.7 min |
| 18956 - 19691 | 96.3 - 100.0 | 96.4 - 100.0 | `resume/servo_caps_TOP_from_18956_outline_L_level2.cnc` | The outline, 11.25 deep - wing_cap_servo_L, level 2, 11.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X38.2 Y47.4, in the frame round the parts | 26.1 min |

## `servo_caps_BOTTOM_page.cnc` (45053 lines, about 39.0 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 72 | 0 - 0.2 | 0 - 0.2 | the original `servo_caps_BOTTOM_page.cnc` | its first stage, the facing | T20 | as its own header says: the raw face, which is still there if it stopped before the facing finished: touch off where the facing has not reached | - |
| 73 - 4845 | 0.2 - 10.8 | 0.2 - 10.4 | `resume/servo_caps_BOTTOM_page_from_73_inside_R.cnc` | Inside the outline, 17.09 deep - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X23.6 Y23.4, on wing_cap_servo_R | 2.1 min |
| 4846 - 9738 | 10.8 - 21.6 | 10.4 - 20.9 | `resume/servo_caps_BOTTOM_page_from_4846_inside_L.cnc` | Inside the outline, 17.09 deep - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X23.6 Y67.9, on wing_cap_servo_L | 6.7 min |
| 9739 - 12620 | 21.6 - 28.0 | 20.9 - 27.2 | `resume/servo_caps_BOTTOM_page_from_9739_opening_R.cnc` | Opening at 33.1 14.9, 22 mm2 - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X32.8 Y14.2, on wing_cap_servo_R | 11.2 min |
| 12621 - 15495 | 28.0 - 34.4 | 27.2 - 33.6 | `resume/servo_caps_BOTTOM_page_from_12621_opening_L.cnc` | Opening at 33.1 80.0, 22 mm2 - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X32.8 Y14.2, on wing_cap_servo_R | 11.7 min |
| 15496 - 15885 | 34.4 - 35.3 | 33.6 - 34.3 | `resume/servo_caps_BOTTOM_page_from_15496_slot_R.cnc` | Open slot at 20.7 32.4, 393 mm2 - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X32.8 Y14.2, on wing_cap_servo_R | 12.1 min |
| 15886 - 16271 | 35.3 - 36.1 | 34.3 - 35.0 | `resume/servo_caps_BOTTOM_page_from_15886_slot_L.cnc` | Open slot at 20.7 62.5, 393 mm2 - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X32.8 Y80.7, on wing_cap_servo_L | 12.6 min |
| 16272 - 18079 | 36.1 - 40.1 | 35.0 - 38.9 | `resume/servo_caps_BOTTOM_page_from_16272_slot_R.cnc` | Open slot at 38.2 15.0, 28 mm2 - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 13.0 min |
| 18080 - 19897 | 40.1 - 44.2 | 38.9 - 42.8 | `resume/servo_caps_BOTTOM_page_from_18080_slot_L.cnc` | Open slot at 38.2 79.9, 28 mm2 - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 13.8 min |
| 19898 - 22490 | 44.2 - 49.9 | 42.8 - 48.6 | `resume/servo_caps_BOTTOM_page_from_19898_floor9_R.cnc` | The floor at 8.70, exact - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 14.7 min |
| 22491 - 25112 | 49.9 - 55.7 | 48.6 - 54.5 | `resume/servo_caps_BOTTOM_page_from_22491_floor9_L.cnc` | The floor at 8.70, exact - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 17.1 min |
| 25113 - 25644 | 55.7 - 56.9 | 54.5 - 55.7 | `resume/servo_caps_BOTTOM_page_from_25113_bore8p5_R.cnc` | The 8.5 bore through the end - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 19.5 min |
| 25645 - 26176 | 56.9 - 58.1 | 55.7 - 57.0 | `resume/servo_caps_BOTTOM_page_from_25645_bore8p5_L.cnc` | The 8.5 bore through the end - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 20.5 min |
| 26177 - 28500 | 58.1 - 63.3 | 57.0 - 62.3 | `resume/servo_caps_BOTTOM_page_from_26177_edges_R.cnc` | The openings' edges, inner contours - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 21.4 min |
| 28501 - 30268 | 63.3 - 67.2 | 62.3 - 66.3 | `resume/servo_caps_BOTTOM_page_from_28501_edges_L.cnc` | The openings' edges, inner contours - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 22.9 min |
| 30269 - 32231 | 67.2 - 71.5 | 66.3 - 70.4 | `resume/servo_caps_BOTTOM_page_from_30269_walls_R.cnc` | 3D finish of the walls, contours - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y12.6, on wing_cap_servo_R | 24.0 min |
| 32232 - 37571 | 71.5 - 83.4 | 70.4 - 83.0 | `resume/servo_caps_BOTTOM_page_from_32232_slopes_R.cnc` | 3D finish of the slopes, in rows - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X34.4 Y82.2, on wing_cap_servo_L | 28.8 min |
| 37572 - 39596 | 83.4 - 87.9 | 83.0 - 87.2 | `resume/servo_caps_BOTTOM_page_from_37572_walls_L.cnc` | 3D finish of the walls, contours - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X34.4 Y82.2, on wing_cap_servo_L | 31.6 min |
| 39597 - 42248 | 87.9 - 93.8 | 87.2 - 93.4 | `resume/servo_caps_BOTTOM_page_from_39597_slopes_L.cnc` | 3D finish of the slopes, in rows - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X31.2 Y79.5, on wing_cap_servo_L | 36.3 min |
| 42249 - 45053 | 93.8 - 100.0 | 93.4 - 100.0 | `resume/servo_caps_BOTTOM_page_from_42249_slopes_L_at94pct.cnc` | 3D finish of the slopes, in rows - wing_cap_servo_L, continued | T20 | faced face, 0.50 under the raw face, X31.3 Y15.3, on wing_cap_servo_R | 37.7 min |

## `servo_caps_BOTTOM_engrave.cnc` (1812 lines, about 3.8 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 197 | 0.0 - 10.9 | 0.0 - 14.1 | `resume/servo_caps_BOTTOM_engrave_from_22_engrave_R.cnc` | **FROM THE START** (Z0 on the faced face). The engraving - wing_cap_servo_R | T2 | faced face, 0.50 under the raw face, X31.3 Y15.3, on wing_cap_servo_R | 0.1 min |
| 198 - 377 | 10.9 - 20.8 | 14.1 - 23.0 | `resume/servo_caps_BOTTOM_engrave_from_198_engrave_R_at11pct.cnc` | The engraving - wing_cap_servo_R, continued | T2 | faced face, 0.50 under the raw face, X31.4 Y79.7, on wing_cap_servo_L | 0.6 min |
| 378 - 491 | 20.8 - 27.1 | 23.0 - 28.7 | `resume/servo_caps_BOTTOM_engrave_from_378_engrave_R_at21pct.cnc` | The engraving - wing_cap_servo_R, continued | T2 | faced face, 0.50 under the raw face, X31.4 Y79.7, on wing_cap_servo_L | 1.1 min |
| 492 - 772 | 27.1 - 42.6 | 28.7 - 45.0 | `resume/servo_caps_BOTTOM_engrave_from_492_engrave_R_at27pct.cnc` | The engraving - wing_cap_servo_R, continued | T2 | faced face, 0.50 under the raw face, X31.4 Y79.7, on wing_cap_servo_L | 1.4 min |
| 773 - 912 | 42.6 - 50.3 | 45.0 - 52.1 | `resume/servo_caps_BOTTOM_engrave_from_773_engrave_R_at43pct.cnc` | The engraving - wing_cap_servo_R, continued | T2 | faced face, 0.50 under the raw face, X31.4 Y79.7, on wing_cap_servo_L | 1.5 min |
| 913 - 1088 | 50.3 - 60.0 | 52.1 - 61.7 | `resume/servo_caps_BOTTOM_engrave_from_913_engrave_L.cnc` | The engraving - wing_cap_servo_L | T2 | faced face, 0.50 under the raw face, X31.4 Y79.7, on wing_cap_servo_L | 1.9 min |
| 1089 - 1268 | 60.0 - 70.0 | 61.7 - 70.7 | `resume/servo_caps_BOTTOM_engrave_from_1089_engrave_L_at60pct.cnc` | The engraving - wing_cap_servo_L, continued | T2 | faced face, 0.50 under the raw face, X25.8 Y79.4, on wing_cap_servo_L | 2.5 min |
| 1269 - 1382 | 70.0 - 76.3 | 70.7 - 76.4 | `resume/servo_caps_BOTTOM_engrave_from_1269_engrave_L_at70pct.cnc` | The engraving - wing_cap_servo_L, continued | T2 | faced face, 0.50 under the raw face, X9.0 Y47.5, in the frame round the parts | 3.0 min |
| 1383 - 1633 | 76.3 - 90.1 | 76.4 - 91.3 | `resume/servo_caps_BOTTOM_engrave_from_1383_engrave_L_at76pct.cnc` | The engraving - wing_cap_servo_L, continued | T2 | faced face, 0.50 under the raw face, X9.0 Y47.5, in the frame round the parts | 3.3 min |
| 1634 - 1812 | 90.1 - 100.0 | 91.3 - 100.0 | `resume/servo_caps_BOTTOM_engrave_from_1634_engrave_L_at90pct.cnc` | The engraving - wing_cap_servo_L, continued | T2 | faced face, 0.50 under the raw face, X9.0 Y47.5, in the frame round the parts | 3.4 min |

## `servo_caps_BOTTOM_outline.cnc` (26429 lines, about 27.9 min)

| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |
|---|---|---|---|---|---|---|---|
| 1 - 296 | 0.0 - 1.1 | 0.0 - 1.1 | `resume/servo_caps_BOTTOM_outline_from_24_outline_R.cnc` | **FROM THE START** (Z0 on the faced face). The outline, part by part, down to the skin - wing_cap_servo_R | T20 | faced face, 0.50 under the raw face, X9.0 Y47.5, in the frame round the parts | 0.0 min |
| 297 - 1057 | 1.1 - 4.0 | 1.1 - 3.7 | `resume/servo_caps_BOTTOM_outline_from_297_outline_R_level2.cnc` | The outline, part by part, down to the skin - wing_cap_servo_R, level 2, 7.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X8.9 Y47.7, in the frame round the parts | 0.2 min |
| 1058 - 1388 | 4.0 - 5.3 | 3.7 - 4.8 | `resume/servo_caps_BOTTOM_outline_from_1058_outline_L.cnc` | The outline, part by part, down to the skin - wing_cap_servo_L | T20 | faced face, 0.50 under the raw face, X8.9 Y47.7, in the frame round the parts | 0.9 min |
| 1389 - 2102 | 5.3 - 8.0 | 4.8 - 7.2 | `resume/servo_caps_BOTTOM_outline_from_1389_outline_L_level2.cnc` | The outline, part by part, down to the skin - wing_cap_servo_L, level 2, 7.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 1.3 min |
| 2103 - 4077 | 8.0 - 15.4 | 7.2 - 14.9 | `resume/servo_caps_BOTTOM_outline_from_2103_heldback.cnc` | The cuts the page held back for the skin | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 2.0 min |
| 4078 - 6927 | 15.4 - 26.2 | 14.9 - 26.0 | `resume/servo_caps_BOTTOM_outline_from_4078_heldback_at15pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 4.2 min |
| 6928 - 9430 | 26.2 - 35.7 | 26.0 - 35.7 | `resume/servo_caps_BOTTOM_outline_from_6928_heldback_at26pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 6.9 min |
| 9431 - 11856 | 35.7 - 44.9 | 35.7 - 45.2 | `resume/servo_caps_BOTTOM_outline_from_9431_heldback_at36pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 9.3 min |
| 11857 - 14776 | 44.9 - 55.9 | 45.2 - 56.8 | `resume/servo_caps_BOTTOM_outline_from_11857_heldback_at45pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 11.2 min |
| 14777 - 17308 | 55.9 - 65.5 | 56.8 - 66.5 | `resume/servo_caps_BOTTOM_outline_from_14777_heldback_at56pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 14.8 min |
| 17309 - 19777 | 65.5 - 74.8 | 66.5 - 75.9 | `resume/servo_caps_BOTTOM_outline_from_17309_heldback_at65pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 16.5 min |
| 19778 - 21936 | 74.8 - 83.0 | 75.9 - 84.3 | `resume/servo_caps_BOTTOM_outline_from_19778_heldback_at75pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 19.5 min |
| 21937 - 25075 | 83.0 - 94.9 | 84.3 - 96.2 | `resume/servo_caps_BOTTOM_outline_from_21937_heldback_at83pct.cnc` | The cuts the page held back for the skin, continued | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 21.6 min |
| 25076 - 25362 | 94.9 - 96.0 | 96.2 - 97.0 | `resume/servo_caps_BOTTOM_outline_from_25076_free.cnc` | Free the parts, 1 mm steps | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 25.6 min |
| 25363 - 25577 | 96.0 - 96.8 | 97.0 - 97.6 | `resume/servo_caps_BOTTOM_outline_from_25363_free_level2.cnc` | Free the parts, 1 mm steps, level 2, 9.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 26.0 min |
| 25578 - 25846 | 96.8 - 97.8 | 97.6 - 98.4 | `resume/servo_caps_BOTTOM_outline_from_25578_free_level3.cnc` | Free the parts, 1 mm steps, level 3, 10.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 26.5 min |
| 25847 - 26429 | 97.8 - 100.0 | 98.4 - 100.0 | `resume/servo_caps_BOTTOM_outline_from_25847_free_level4.cnc` | Free the parts, 1 mm steps, level 4, 11.25 deep from the raw face | T20 | faced face, 0.50 under the raw face, X8.8 Y47.4, in the frame round the parts | 26.9 min |

## What was proven for every file above

Each restart was simulated in block1's 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned like a page, X mirrored about 47), starting from what the side's earlier files and the original up to the restart line leave. A file is written here only if every check passed:

- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the same wood as the whole original, within 0.05 mm everywhere. Worst over all 71 files: 0.0000 mm. The outline's restarts are checked with and without the engraving before them.
- **Rapids:** no rapid comes within 0.3 mm of the wood left at that moment (least clearance over all files: 0.35 mm). Rapids that did were made feeds by oak_nc.deslam's converter (0 lines in all).
- **Zero off by 0.5** in X, Y or Z (the skill's audit, against what is cut at the restart): no rapid into wood over 0.1, no T3 shank rub with X or Y off. oak_nc.deslam ran on every file the same way (617 rapids made feeds in all).
- **Feeds:** no Z feed over 600 mm/min (fastest 600), no feed over 1200 (oak_nc.zfeed ran on every file); feed_by_load.py, rerun on each restart with what was cut before it, slows nothing (the load rule holds).
- **The first move back down** is a rapid to 0.5 over Z0, then a feed at F300 or slower, never a rapid (where the original's own entry there is a ramp, the ramp runs at F300 until it stops going down).
- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: servo_caps_BOTTOM_page_from_25113_bore8p5_R.cnc, 1 rapid ending lower, 0.5 over the new Z0 [the rapid and zero-off checks above cover it]; servo_caps_TOP_from_75_bore8p5_R.cnc, 1 rapid ending lower, 0.5 over the new Z0 [the rapid and zero-off checks above cover it]; servo_caps_TOP_from_142_bore8p5_L.cnc, 1 rapid ending lower, 0.5 over the new Z0 [the rapid and zero-off checks above cover it]; servo_caps_BOTTOM_page_from_25645_bore8p5_L.cnc, 1 rapid ending lower, 0.5 over the new Z0 [the rapid and zero-off checks above cover it].
- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line and the tool loads; **line 2** names the Z0 surface and an X Y on it, and the simulation has that surface flat under the whole bit there.
- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.
- **Travel:** block1's check (inside the blank plus the facing margin, Z within the bit's reach).
- The original header's PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.

Per-file numbers: `menu.json` beside this file.
