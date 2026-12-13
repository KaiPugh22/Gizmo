# Review: caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc (2026-12-12)

The file reviewed is `nc/caps_72/caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc` (md5 60fad8fd…, 16170 lines),
written by `caps72_continue.py`. I tried to show it is unsafe or makes the wrong parts. I replayed it with my own
parser and my own height map. That code is in `/private/tmp/claude-501/s/983004606397/scratchpad/caps72/review/`
and imports nothing from block1.

## Verdict: do not run it

The file is fine for the board it was built for, but that board does not exist. MakeraStudio's controller log
shows that the bottom side's faces were never cut. The bit that snapped on 2026-12-06 was T5 in **caps_TOP**,
not in caps_BOTTOM_page. The top side's outline was never cut either. On the real board this file plunges T2
and drags it sideways through solid oak, up to 5.8 mm deep. The free cut also never meets a slot from the
other side, so the caps would not come free.

## 1. What the controller log says was cut (crash-or-scrap)

Source: `~/Library/Application Support/MakeraStudio/logs/log_2026-12-06-00-00-04.txt`. Every play, tool change
and alarm is logged there, with the tool number the machine measured (`M493.2 Tn`).

| time (12-06) | event |
|---|---|
| 20:45:27 | Playing file: `/sd/gcodes/caps_TOP.cnc` (the third start, after two early aborts) |
| 20:45:57 / 20:46:14 | probe tool, `M493.2 T0` |
| 20:47:07 / 20:47:17 | `M493.2 T20`: facing, the backs inside the outline, 3D finish (41 min) |
| 21:28:02 / 21:28:13 | `M493.2 T3`: caps_TOP's rest pass (line 22675) |
| 21:34:14 / 21:34:25 | `M493.2 T5`: caps_TOP's "Holes bored - T5 ... helix" (line 27473) |
| 21:35:25 | **Aborted by halt.** T5 snapped. caps_TOP's T20 outline (line 27575) never ran |
| 21:35:56 | Kai: "Okay, I got onto the T5 part of the front side, and the 1mm bit has snapped." |
| 21:43:06 | `caps_BOTTOM_set_Z0_with_T3.cnc` (T3 parked at X36.3 Y90) |
| 21:49:32 → 21:51:00 | `caps_BOTTOM_page_from_T3_no_T5.cnc`, **spindle alarm** (Kai: "halted at 3% progress") |
| 22:05:01 → 22:08:01 | `caps_BOTTOM_page_from_rest_no_rub.cnc`, T3, **spindle alarm** (Kai: "it just plowed into it") |
| after that | no caps file is played again in any log up to today; `caps_BOTTOM_page.cnc` is never played |

- In caps_TOP, T3 comes before T5 (lines 22675, 27473). In caps_BOTTOM_page, T5 comes before T3 (lines 23676,
  23746). The machine measured T20, then T3, then T5, so the run that snapped T5 was caps_TOP, and the file
  name in the log says so.
- On 12-06 the agent read "front side" as the faces (its own words at 21:38: "I've assumed 'front side' means
  the caps' face side"). Every caps file after that, the 22:12 file included, rests on that wrong guess.
- Kai's later words fit a board that was never turned over. At 22:08: "it's the top of the current stock
  that's already been cut". At 22:17: "set the new origin ... on the like new faced piece of wood". Only the
  top side was ever faced. It is likely the two T3 files ran on the backs, at mirrored places. Their first
  move, `G0 Z-5.398` (from_T3_no_T5 line 19), is a rapid 5.4 mm below Z0.

So the board as it really is:
- **Top side (the backs):** faced; backs carved inside the outlines; 3D finish and T3 rest done. T5 helix ran
  for about 1 min, so perhaps one or two of the 3.6 holes were started (plate1_L at X22.6 Y25.96 first), and a
  T5 stub may be in one. **No outline slot.**
- **Bottom side (the faces):** never machined by its own program. The T20 faces (3 and 6 mm, 3D finish), the
  1.0 holes and the countersinks were never cut.
- **Crash marks from the two T3 files (21:49, 22:05)** are on whichever side was up, most likely the backs.
  That means four countersink cones down to Z-7.85 at X50.0 Y25.96 / Y50.77 and X13.81 Y23.76 / Y48.57, plus
  the start of the rest pass "plowed into it". Nobody has looked at them.

The hub's reading went wrong in two places:
- "In caps_BOTTOM_page, T5 runs before T3, so T5 snapped in the 1.0-hole pecks." The log shows T3 ran before
  T5 in that run.
- "caps_BOTTOM_page.cnc ... reached the machine some other way." It never reached the machine.

The block1 README repeats both mistakes: "snapped ... drilling one of the caps' 1.0 holes", and the new section's
"ran through the faces, until T5 snapped in the 1.0 holes".

### What this file does to the real board (my replay)

Start: caps_TOP up to line 27469, nothing else.

| | turned like a page, raw bottom up (as the header says) | not turned, carved backs up (what "carved faces UP" will lead to) |
|---|---|---|
| T2 sideways feeds taking > 1 mm of wood | **1337** (717 over 3 mm), worst 5.79 deep, e.g. line 6602 `G1 X11.512 Y60.031 F1200` | **223** (41 over 3 mm), worst 5.34 deep, line 6141 |
| T2 spot plunge | `G1 Z-7.375 F300` into solid wood, a 7.4 mm plunge | 7.4 mm into the back |
| T20 sideways feeds taking > 5.1 mm | 599 | 273 |
| caps come free? | **no**: 7.96 mm of wood left under the slot (the top side's slot was never cut), and both caps stay joined to the frame | no; it also cuts 553 and 559 mm² of the two caps' backs, up to 10.6 deep, about 2040 mm³ each |
| faces | flat raw oak, no 3D face; the star chart is cut 5–7 mm deep into it | — |

A 30° V-bit dragged 5.8 mm deep through oak at F1200 will snap. The rapids themselves stay clear, because they
now all sit at Z0.3 or higher. The danger is the feeds.

**There is also a trap in the header's XY check.** It says to put the bit's point over the countersinks at X50.0
Y25.96 and X13.81 Y48.57. The 21:49 file cut T3 cones at exactly those machine coordinates, on whichever side
was up then. If that was the backs, a board placed backs up passes the XY check on the wrong side.

**Fix (not done here, I edited nothing else):**
1. Look at the board first. Which side is carved? Is there a 3.6 hole with a T5 stub? Where are the crash
   cones and gouges from the two T3 files, and are any in the caps' backs?
2. If the backs are sound, put the board backs up as for caps_TOP. Take XY from the front-left corner and Z0
   on the faced top (every Z word +0.5). Finish the top side from line 27470: the four 3.6 holes bored with T9
   (no T5), then T20's outline 8.96 below the faced top, with its tabs.
3. Page turn. Measure X (72.6). Take Z0 on the raw bottom and run the whole bottom: T20 faces and 3D finish,
   T2 spots for the 1.0 holes, T3 countersinks, the star chart, the outline and the free cut. Treat the T3 rest
   as unproven. The "shank rub" diagnosis of 12-06 came from a crash that was most likely on the wrong side.
4. Bring it to today's rules (Z ≤ 600, no rapid below 0.3 but lifts, nothing down after M6) and check it
   again.
5. Correct the block1 README (both caps sections) and the 12-06 note on where T5 snapped.

## 2. The file against the board it was built for (the hub's start states)

My replay of the hub's state: caps_TOP whole, then the page turn (X → 72.6 − X, z' = −(z_top + 21.5)), then
caps_BOTTOM_page up to line 23818, with and without the T5 block. I also ran it with the full T3 rest
(23819–38807), with from_rest_no_rub lines 7–15847, and with both. Grid 0.1 mm, two surfaces per cell (the
top of the wood and the floor left by the other side). Results were the same from every start:

- **Same wood as the 22:12 file:** largest difference 0.000.
- **Rapids (straight lifts left out), against the wood as cut at that moment:** least clearance 0.50 (line
  8621, `G0 Z0.500` over the uncut frame before T20's first entry). The 22:12 file: 0.30.
- **Zero-off audit**, X/Y ±0.5, Z 0.5 low, and each XY shift with Z low: the new file never goes into wood.
  With Z 0.5 low, line 8621 ends exactly on the wood (0.00), and so does the T2 `G0 Z0.500`. The 22:12 file
  goes 0.10 to 0.42 into wood in every Z-low case.
- **Tabs:** at the end both caps are joined to the frame. With the six tab columns (tabs.json, mirrored)
  removed, each cap is its own piece: 7753 and 7751 mm³, against 7760 in the model. Each tab is top −13.04,
  floor −14.04, so 1.0 thick. No other piece over 0.05 mm overlap is loose.
- **Outline meets the top side's slot:** yes. The ring is through everywhere except the tabs.
- **Touch-off spot X36.3 Y90, 1.5 radius:** top 0.00 and floor −21.00 at the end, and nothing within 5 mm of
  it is cut.
- **Text rules** (my own reader): Z rate over 600: 0 (the 22:12 file: 148, matching the hub). Feed max 1200.
  Comment faults: 0 (the 22:12 file: line 3 `;` and line 8598). Down after M6 before an XY move, below Z15:
  none (the 22:12 file: line 17 `G0 Z5.000`). Rapids below 0.3 that are not lifts: 0 (the 22:12 file: 1051).
  First move below Z0: line 27 `G1 Z-7.375 F300`.
- **Collet:** the deepest moves reach Y 68.29 at most (tool edge 69.9, nut r8 to 76.3). The nut is at about
  +7 over the stock top when the tip is at −13.04, so the HOLDING line holds.
- **Orientation text against caps_72.py:** "front edge stays at the front, the top side's right edge is now on
  the left" matches caps_72.py's page turn (`flip="x"`, "the RIGHT edge goes to the bracket's left leg"). But
  "carved faces UP, as the faces were cut on 2026-12-06" is false (section 1).

## 3. Minor

- Kai measures 108-ish long. caps_72 was built for 105, and no other block1 job is about 72 wide (front_108 is
  108.2 × 107.7, the eye front). The length doesn't matter to the program. Still, ask him to confirm it is the
  board with two carved cap backs on it.
- Since 2026-12-09 the oak jobs hold with tape and clamps and no tabs. Here the tabs come from the top side's
  slot as it was designed (12-06, Kai asked for thin tabs). Keeping them is right for this board, but say so in
  the run sheet.

## Files

- Replay code: `/private/tmp/claude-501/s/983004606397/scratchpad/caps72/review/` (`sim.py` parser and
  cutter, `drive.py` start states, `runs.py`, `analyse.py`, `analyse2.py`, `tabs_check.py`, `zoff.py`,
  `textchk.py`, `csk.py`, `extra.py`; results in `runs.json`, `analyse.json`, `analyse2.json`).
- Only this review was written. No program, README or script was changed.
