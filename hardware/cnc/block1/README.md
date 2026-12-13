# Block 1: the wooden crown parts on one oak block (Makera Z1)

Kai, 2026-12-02: "dont worry about the pendant its already cut just do everything else", "Yes,
toolpaths", "the covers dont have engravings though", then: "just have a top side and a bottom side",
"are you using the compression bits", "do the countersinks around the bolt holes", "the PCB bits ...
use them as drill bits ... for at least some kind of pilot hole", "don't have tabs. I'll tape it down",
"does the facing pass ... go, especially in the y direction, slightly over".

**On the block:** the eye's wooden front, the four band covers (plate1 R/L, plate2 R/L, with the star
chart), and both hub covers. **Not on it:** the pendant (already cut), the four LED covers (below), the
keystone and short-band covers (not in the current build), the aluminium arms, the beads.

**Status:** two programs, checked in a height-map simulation (`nc_sim.py`) and by two independent
checkers; not cut, not run through Fusion's own stock simulation. The Fusion document is new and
**unsaved**.

## The block

Oak **152 × 180 × 21.5** for the second blank (one part at a time, below); the first was 151.7. Kai, 2026-12-03, new stock: "151.7 is the exact width ... roughly the same on the
y-axis ... thickness is about the same, 21.5". The first block was 152.5 × 220, sawn to 180. Grain along
the 180. **Length: anything from about 178.5 to 185.5 works.** The parts and their rings reach 178.3 from
the front edge. The facing reaches 185.8, and it must cover the whole top, since the faced top goes down on
the tape after the flip. So a block still near 220 long has to be sawn to about 180 first.

![layout](layout.png)

## The two programs

| Program | Block | Zero | Bits, in order | Time |
|---|---|---|---|---|
| `nc/block1_TOP.cnc` | as it comes, on tape, L bracket on the front and left edges, clamp on the right | front-left corner, Z on the top | T20, T12, T9 | about 2 h 50 counting every move at its programmed feed (was 4 h 25) |
| `nc/block1_BOTTOM.cnc` | **turned over left to right like a page**, fresh tape under the whole face, pushed back into the bracket (the front edge stays at the front) | front-left corner again, Z on the new top | T20, T12, T5, T3, T2, T20 | about 2 h 10 the same way (was 2 h 15, with rougher face edges) |

The controller stops at every tool change for the swap and measures the new bit itself.

**Top side:** faces 0.5 off the top with passes that **run along Y, past the front and back edges**
(and past the left and right edges too: figures under "Holding"), pockets the eye's bore (below), then
**one part at a time**: contours round it 12 deep and through its hollows, Fusion's passes inside it, and
its finishing; then drills the pilot holes that open on the back. "Part by part", below.

**Bottom side:** first pockets the eye's bore from below to meet the top side's pocket, then **one part
at a time**: contours round it and over its face 9 deep, Fusion's passes over its face, its finishing;
drills the pilot holes that open on the face; cuts the **countersinks**; cuts the **star chart** into
the four band covers; then, last, a slot round every part from 9 to 17, **level by level over all the
parts**, so none comes free until the last level, **with no tabs**: the tape holds them.

Pictures of every cutting move, one colour per bit: `program_TOP.png`, `program_BOTTOM.png` (the star
chart in red, the countersinks in orange) and `program_BOTTOM_covers.png`.

## Bits

- **T20, the compression bit**, does all the shaping (Kai, 2026-12-02). Roughing uses the library's
  "Hardwood - adaptive, deep" preset (10 mm steps), and the wall finishing steps 5 mm, since the bit
  wants no pass shallower than 5.
- **Pilot holes** with the PCB corn-cob bits used as drills, 0.5 mm pecks at **F60**: T12 (3.0) for
  the 3.2 to 3.6 holes, T9 (2.0) for the front's 2.1 holes, T5 (1.0) for the four 1.0 holes in the
  band covers (the same size as the hole, so those are final). Each hole is drilled from whichever side
  it opens on, to its own floor, no deeper than the bit's flutes allow; a hole open on both sides is
  drilled from both. Every hole of 3.6 or less is drilled. The covers' 1.0 holes are slightly tilted, so
  the upright bit goes up to 0.17 past their sloped floor on one side, inside the hole.
- **Countersinks**, all six (plate1 four, plate2 two): T3, 90°, three circles stepped down to 1.45,
  6.3 across at the face. T20 has already cut most of plate1's; their cones lean with the curved face,
  so up to 0.35 is left on one side of each plate1 cone (ease by hand if a head sits proud). plate2's
  are exact.
- **The star chart**, T2, written by `engrave_block1.py` from `../../engravings/band_stars_strokes.json`
  (each stroke's floor points mapped onto the placed cover, the tip on them with the bit upright).
  The parts in Fusion are the plain covers, so **Fusion's view does not show the engraving: it is the
  T2 section of the bottom program**. The simulation measures what T2 takes off: 95 mm² on each
  plate1, 65 on each plate2, median depth 0.30 to 0.35, deepest 0.70.

## Part by part

Kai, 2026-12-03, watching the top side run: "it's using adaptive clearing too much. It needs to do one
part at a time to reduce travel time ... more use of like contouring rather than like adaptive clearing
around an outline", and "when you're doing roughing stuff, do it part by part", but not the last cut,
the one that goes all the way through. The program he was running then is in
`superseded/before_eye_bore/block1_TOP_w151_7_adaptive.cnc`.

Fusion's ring round the parts was an adaptive pass over the whole block, 245,000 moves of 0.3 mm on
average and 4,600 hops between parts, and its wall finishing a 3D contour of 0.07 to 0.14 mm moves.
`ring_nc.py` replaces both (Fusion's ops 2 and 4 on the top, 1, 5 and 6 on the bottom) with plain
contours, worked out on the 0.1 mm height map of the parts:

- **Roughing**, per part and per level (top 4, 8, 12; bottom half and all of the depth to the skin, 4.5 and 9 on a 21.5 block): concentric loops 2.4 apart (Kai, 2026-12-03: "you can be a little bit more aggressive with step overs"; was 1.4), with an extra loop wherever that spacing would leave a strip standing (`cover()`), over
  the band Fusion's ring cleared (to 7.28 from the outline, which Fusion's inside passes count on) and
  on into any hollow above the part, leaving 0.3 on walls and 0.2 over surfaces. Each loop ramps in at
  3 degrees and climb-mills. The first loop in a patch of wood is a full slot, at most 4.5 deep, at F940
  (the library's slot preset allows 5); the loops beside it take up to 2.4 of the bit at F1200, under the
  deep adaptive preset's load (1.21 x 10). The path is 15 to 25% shorter than at 1.4, but the programs
  are only about 3% quicker: most of their time is Fusion's finishing inside the parts.
- **Finishing round the outline**, per part: a full loop at 6 and 12 deep (top) or 5 and 9 (bottom), and
  in between, every 1 mm on the top and 0.5 on the bottom (the faces), passes only along the stretches
  where the outline moves with depth: its chamfers, rounds and the band covers' curve. F940.
- **Fusion's passes inside the parts** (rough inside, walls inside, tops and floors) are cut at their
  retracts and regrouped by part. Six pieces that cross between two parts are finishing passes,
  which run after every rough of their parts. Each piece starts with a rapid up, over and down to where it began.
- **The last cut** (bottom): only a slot 0.3 off each part, then its finishing, at 13 and then 17, over all
  the parts at each level. The rest of the ring keeps a 0.5 web between the two sides' cuts, so all the
  waste stays in one piece with the frame, as before.

Checked: the same gouges as before (only the 0.17 at the 1.0 holes), no rapid into wood, every part
cut free and only by the last level, no loose waste, the bore clear. Less wood is left on the parts than
with Fusion's wall passes, most of all on the faces' edges (below, the front 39 mm² over 0.5 against
184). Before each move the simulation reads the wood under the bit: no slot is deeper than 4.5, and
every deeper move takes less than a third of the bit's width (a wall's last 0.3, as Fusion's finishing
did). Times count every move at its programmed feed. Fusion's tiny segments ran slower than that on the
machine, so the real gain should be larger.

## One part at a time (the second blank, 152 wide)

Kai, 2026-12-03, after the first block bent badly part-way through its top side: "Can we have it so it
does one part at a time? Like I do one part with the setup and everything, and then go on to the next
one", for tomorrow's blank, "the width is 152", same stock otherwise. `block1_parts.py` now lays the nest
on 152 (`SHIFT_X` -0.1, so about 2.1 mm of wood is left at both side edges). `by_part_nc.py` writes
`nc/by_part/`, two programs per part, run in this order:

| # | Part | Programs |
|---|---|---|
| 1 | eye_front | `01_eye_front_TOP.cnc` (faces the whole block first), `01_eye_front_BOTTOM.cnc` |
| 2 | plate2_L | `02_plate2_L_TOP.cnc`, `02_plate2_L_BOTTOM.cnc` |
| 3 | plate1_L | `03_...` |
| 4 | plate1_R | `04_...` |
| 5 | hub_cover_R | `05_...` |
| 6 | hub_cover_L | `06_...` |
| 7 | plate2_R | `07_...` |

For each part: the **TOP** program, with the block the right way up, is T20 (the eye's bore for the front,
the contours round the part, Fusion's passes inside it), then its top pilot holes. Turn the block over like
a page, onto fresh tape, into the bracket. The **BOTTOM** program is T20 (the bore's other half for the front,
the contours, Fusion's passes over the face), its pilot holes, countersinks and star chart, then T20 again
for the slot that frees it. Lift the block off and take the freed part from the tape. Turn the block back
for the next part's TOP. The zero is the front-left corner on whichever face is up, as before. The front
goes first, while the block is at its stiffest.

Each program is made safe against the block as the earlier ones leave it. Fusion's passes are cut at
their retracts and given to their part. Four that cut round two neighbouring parts without lifting are
split where they cross: each half starts with a rapid over, a move straight down (pecks where there is
wood), and its own mode and feed. Simulated as a sequence:
- after each BOTTOM program, that part and the ones before it are free, and every later part is still
  held by the frame;
- no loose waste at any stage, no rapid into wood;
- no gouges beyond the 0.17 at the 1.0 holes;
- the star chart is the same as before (95 and 65 mm²);
- no move deeper than 5.5 takes over a third of the bit's width.

At programmed feed: the front about 2 h 10 for both sides (including the facing), each band cover 25 to
40 min, each hub cover about 20.

The first block's files (151.7 wide: `nc/block1_TOP.cnc`, `nc/block1_BOTTOM.cnc`,
`nc/block1_TOP_resume.cnc`) are copied in `superseded/w151_7/`, with that block's layout. Running
`holes_nc.py` or `resume_top.py` now would rewrite them for 152.

Kai's reviewer found one defect in the first version: where a Fusion pass is split between two parts,
the second half restarted inside the other part's zone. In the part-by-part order, that meant a link at
depth across wood not yet cut: a 6.25 mm full-width slot at F940 in `02_plate2_L_BOTTOM.cnc`. Each half
now starts where its move enters its own part's zone, whose ring is always cut first. The sweep that
found it replays the programs in order with both faces combined. It is run on every set now, and it
flags nothing. (The first version is in `superseded/by_part_v1/`.)

**Fusion's fine roughing dropped, 2026-12-04.** Kai, watching the offcut's top side: "for the 3D carving ...
you could have a much bigger step over, and then just do the 3D contouring at the end ... the roughing pass
is kind of too fine", then "not for the top one of the file I'm currently running, but ... for everything
else, do it". `by_part_nc.TOP_OPS` / `BOT_OPS` now take only Fusion's finishing passes, not its "Rough inside
the parts" (adaptive at 1.21, 38% of the bit). `ring_nc`'s loops already rough the hollows at 2.4, leaving
0.3, and the finishing takes the shape. Rebuilt: the 152 set, the offcut's two programs (the running
`small_TOP_continue.cnc` is unchanged) and the front. All re-verified, with wood left on the parts unchanged.
At 3 mm deep the both-faces sweep finds the same number of loaded moves as before, and the heaviest are
the designed roughing slots, not finishing. Times: 152 set 4 h 45 to 4 h 21, offcut 2 h 04 to 1 h 53, front
1 h 51 to 1 h 45. The versions with Fusion's roughing are in `superseded/*_with_fusion_rough/`.

## The small offcut (106 x 106 x 20)

Kai, 2026-12-03 evening: "Can you fit just like a few items onto a thing it's 106 mil by 106 mil ... that
could be done fairly quickly tonight", then "The thickness is 20 exactly". `small_blank.py` nests the
parts there without turning them: both hub covers, both plate2, plate1_L (the front does not fit). Each
part is moved there, 1.5 lower since the blank is 20 thick, and keeps Fusion's passes, holes and star
chart, moved with it. The bottom ring stops at 7.5, not 9 (`ring_nc.BOT_DEPTH`, from the thickness),
so the parts still come free only at the last cut. Then: "combine the smaller offcut plate into just a top
and bottom". `nc/small_106/small_TOP.cnc` faces the top, then works part by part (contours round the
part, Fusion's passes inside it), then drills the top pilots (T20, T12). Turn the block over like a page.
`small_BOTTOM.cnc` works part by part, then the pilots, countersinks and star chart, then frees every part
with a slot, level by level over all of them (T20, T12, T5, T3, T2, T20). `small_106/layout.png` shows
where each part sits, with the front edge at the bottom. Checked: every part still held just before the
last cut, all five free after it, no loose waste, no rapid into wood, gouges only at the 1.0 holes, and
the both-faces sweep flags nothing. About 1 h 10 for the top and 1 h for the bottom at programmed feed.
The per-part version from earlier that evening is in `superseded/small_106_by_part/`.

**Soft-limit stop, 2026-12-04.** Kai: the top side stopped twice on a soft limit at the same place,
on the second hub cover. Each regrouped Fusion piece started with a rapid to where the previous
piece had ended in Fusion's own order, which is often over another part. Moved onto the offcut, that point
can be far off it: line 52730 was `G0 X-34.396 Y94.073`, the first move of hub_cover_R's inside passes.
These rapids ran 5 to 15 over the top, so nothing was cut. `ring_nc.chunk_code()` now starts each piece
over its own entry point (`entry_xy()`), so every program stays inside the facing's own range.
`nc/small_106/small_TOP_continue.cnc` carries on from hub_cover_R's inside passes. It is checked against the
block as the stopped run left it: no extra pecks, no rapid into wood. `small_BOTTOM.cnc` and the 152
set in `nc/by_part/` were rebuilt the same way and re-verified. The old files are in `superseded/small_106_v2_head_bug/`
and `superseded/by_part_v2_head/`.

## The front on the tongue-and-groove offcut (108.2 x 107.7 x 20.5)

Kai, 2026-12-04: the front alone on an offcut 20.5 thick, "the y-axis is 107.7 [the solid board, excluding
the groove], and then the x-axis is 108.2". He asked to "flip it on its side", for "just the room of one bit
around, contouring around it", with the L bracket as the anchor and a clamp "at the top" (the back edge),
and no clamp on the right. `front_offcut.py` writes `nc/front_108/front_TOP.cnc` and `front_BOTTOM.cnc`.

- **Turned +90 degrees.** The front's 104.3 length runs across X. That leaves 3.9 spare across 108.2: the plate
  sits 0.2 off the right edge, and the left (bracket) edge gets the rest. Front to back it is centred, with
  11.3 each side.
- **The ring is one bit wide** (`ring` 1.95 in the layout). That is narrower than the 0.1 grid can hold as a band,
  so `ring_nc.rough_loops` cuts one exact slot 0.3 off the part at each level instead, plus concentric
  loops only inside the outline. Part windows are padded past the block's edges, so the ring runs off
  the free right edge into the air rather than being closed off along the grid's edge.
- **Turning for the bottom side.** The plate was re-centred across X (2026-12-04, `RIGHT = None`), so both
  side edges have the same room and either turn works: like a page (`flip: "x"`, X = W - x, the
  layout's default) or end over end (`flip: "y"`, Y = L - y, `front_108/layout_end_over_end.json`). What must be
  exact is the block's size along the turn: W = 108.2 for a page turn, L = 107.7 for end over end. An error
  there shifts every bottom feature against the top side's by the same amount.
- **The bracket side.** At full depth the tool centre reaches X 0.21, so the cutter runs about 1.4 past the
  block's left face (independent review, 2026-12-06). **Put a spacer of at least 2 mm (5 mm is used) between
  the block and the L's left leg** for `front_TOP.cnc` (the new bottoms don't need one, see below), and set X zero on the block's own left edge, not on the bracket. The
  spacer's thickness doesn't matter. On the tongue-and-groove edges, set Y zero on the board's face edge,
  not on the tongue.
- **Checked:**
  - the part comes free only at the last cut, with no loose waste;
  - no gouges, no rapids into wood, the bore clear through;
  - every move passes the travel check;
  - an independent review (2026-12-04) rederived the turn from the original posts and found every one of
    Fusion's moves in place, the end-over-end frame the same in every bottom section, climb milling on
    both sides, and no depth left at the old thickness.
  
  The both-faces sweep flags six short moves (1 mm or less) in the freeing slot, 12.5 and 17 deep from
  below, at 44% of the bit's width. With a ring this narrow the slot paths at different depths don't
  quite line up where the face's edge curves. That is a lighter load than the full-width 5 mm slot the
  library's preset allows. About 1 h 10 for the top and 40 min for the bottom at programmed feed.

## The front's bottom: 2 mm skin, free cut last (2026-12-06)

Kai, on the first bottom: "0.5 isn't going to hold it in place", then "You can run a free and cut after,
because it will stay on the 6 tabs, but it needs to be like the last thing." `front_bottom_skin2_page.py`
and `front_bottom_skin2_end_over_end.py` write `nc/front_108/front_BOTTOM_page_skin2.cnc` and
`front_BOTTOM_end_over_end_skin2.cnc`, about 38 min each by `nc_time.py` (63.5 before the pass-order and link changes of the same day, see "Ordering and linking the 3D finish"). They are identical except for the turn.

- The outline ring on the bottom stops 6.5 deep, so everything before the free cut works on a plate held
  all round by 2 mm of oak (the top ring went 12 deep on 20.5).
- Inside the eye bore the outline loops go right through (7.5, 8.5, 9.5). Otherwise two crescents of
  waste, 2 mm thick, came loose in the bore during the free cut.
- The free cut is the last section: 1 mm steps at 7.5, 8.5 and 9.5, every pass kept (9.5 is 1 mm past the
  top ring's floor, margin for a thicker block). Then 11.5 to 17 only where wood is left. That is the tab
  zones, which the top side left standing. Without these levels, the tabs came out up to 9.35 thick (review,
  2026-12-06). Air passes there are dropped.
- Checked in the height map with the top program that ran: the plate is held only by the six tabs
  (`tabs.json`, the same as the top's), 2.3 to 2.5 thick; nothing comes loose; no gouges; no rapids into
  wood; travel passes. The T3 rest pass runs at S12000, as in the file that ran.
- The narrow frame strip between the slot and the block's edge at the eye end is left at the skin
  thickness. It is frame, not plate (one reviewer misread it as unfreed skin).
- **No spacer needed (Kai, 2026-12-06: the L bracket is only about 5 mm tall).** `bracket.clear()` holds every
  point whose tool centre is within 2.6 of X0 at Z -14.5 or above, 0.5 clear of a 5 mm bracket's top
  (Z -15.0: the top was faced 0.5, so the block is 20.0). Only the tab-trimming passes went that deep there, and they were cutting air, so the
  tabs and times are unchanged. The front leg is never reached: the cutter stays 7.9 inside the front face.
  The versions sent before this change are in `superseded/front_108_sent_1240/`.
- `front_BOTTOM.cnc` (0.5 skin) is kept for the record. The no-free 2 mm version is in
  `superseded/front_108_no_free/`.

## How the programs are made now (2026-12-04)

Kai's toolpath preferences, in his words and dated, are in the `opencamlib-cam` skill
(`~/.claude/skills/opencamlib-cam/SKILL.md`). This is how the code follows them.

- **Chip load.** The feed is capped at 1200, so light cuts run at lower RPM: roughing at 10000, finishing at
  8000 (`ring_nc.S_ROUGH`, `S_FINISH`), with finishing and rest passes at F1200. Drills peck 1.0 (0.5 under 2 mm)
  at F150, and countersinks run at F600. `holes_nc.drop_air()` cuts each program into a height map pass by
  pass and drops any pass between two lifts that removes under 0.5 mm³.
- **Depth first.** `ring_section` takes each region (the ring, each hollow) all the way down before the next.
- **3D finishing with OpenCAMLib** (`ocl_finish.py`). Contours every `DZ` on steep ground, each stretch cut at
  the last level before it changes shape. Rows every `ROW` on shallow ground. Bit positions over small holes
  count as inside, so counterbores are reached. Then a rest pass (T3, or T14 in the aggressive profile)
  where the flat bit left more than 0.3 and the rest bit would take at least `CONE_GAIN` off.
- **Outline last.** `ring_section(..., which="inside")` carves inside the outline first.
  `which="outline"` cuts the ring and its wall later: on the top after the holes, and on the bottom right
  before the freeing cut. The front uses this order.
- **Tabs** (`tabs.py`). 3 to 6 per part, 3 wide and 2.5 thick, each at the top of the part's own wall where it
  meets the back. Over a tab, top-side moves stay above it and bottom-side moves outside the part stay
  below it. Checked by cutting the tabs away in the simulation: every part must then come free.
- **Aggressive profile** (`ring_nc.aggressive()`, `ocl_finish.aggressive()`), used for the 152 set:
  top levels 6 and 12, loops 2.0 apart on the top and 2.4 on the bottom, a first loop that spirals 3 mm per
  lap, one finishing loop, coarser 3D finishing (contours every 0.4, rows every 0.8) and T14 for the rest.
- **The travel check** (`write_program`) runs on everything written.
- **Resuming at any point** (`resume_at.py PROGRAM --percent P` or `--line N`). It simulates what was cut, backs
  up to the last safe lift, and writes `PROGRAM_from_LINE.cnc`: the bit's tool block and speed, a rapid
  over the restart, and the rest of the program, made safe against what is cut, with air passes dropped.
  `--save-state` keeps the height map, so the rest can be rebuilt knowing what is already gone.
- **What's still open:** the research in `~/.claude/skills/opencamlib-cam/carvera-z1/docs/cam-speed-research.md` ranks the next steps. First is
  linking at local clearance instead of lifting to 1 mm over the top every time (the Z1's rapids are no
  faster than its feed). Then ordering by nearest neighbour, dropping air within a pass, and ramps
  instead of pecks.

## The front again: front2.py (2026-12-06)

The first front's top crashed into a clamp at 86% of its continuation (the slot ran out through both side
faces of the 108.2 block), and its continuation then rapided back into the cut after a reset. Kai: "it's the
I front ... I'm gonna go cut some more stock". `front2.py` writes a complete top and bottom for a fresh
offcut, `FRONT2_BLOCK=W,L,T`: `front2/` (layout, the front_108 model and holes, centred) and
`nc/front2/front2_TOP.cnc` and `front2_BOTTOM_page.cnc`. As the caps (`caps_72.py`), plus:

- **The block must hold the slot:** at least 104.3 + 2 x (1.95 + 1.59 + 2) = 115.4 across X and 96.2 front
  to back, or `layout` stops. Every slot then stays 2 mm inside every face.
- **Inner contours early.** The bore is cleared from each side to meet 1 mm past the part's mid-thickness
  (`bore_pockets`), and the bore's own edge (`outline_sel(..., want_inner=True)`) is cut right after, on
  each side, with the carving. Only the outside outline waits for the end.
- **Tabs 1.0**, six, spread all round (`pick_tabs_local`): each at the part's mid-height (10.75 to 11.75 on
  the 124.36 block) where its wall spans that, else as near as the wall allows. The right half's face meets
  the edge 11.8 to 14 up, so the tab there sits at 15.7 to 16.7, and the bottom's free cut goes on up under
  it (passes that only cut air are dropped). The first version put one band everywhere, so all six landed
  on the left half and the right half hung free (independent review). Before the free cut 41% of the
  outline is already through on the right, where the bottom's carving meets the top's slot, but the part
  stays joined to the frame after every section (the left skin and the right tabs).
- **Z0 on the top of the stock**, both sides (Kai: "change that back", after a first build zeroed on the bed).
  The bottom is built for the block's thickness after the top's facing (21.0 here): measure it.
- On a 116 x 107.7 x 20.5 placeholder: no rapid into wood, no overcut, the six tabs 1.00, held only by
  them at the end, nothing loose, the bore clear through. The back has the same 143 mm² of narrow corners
  and reliefs left for hand work as the first front. About 53 min top, 35 bottom by `nc_time.py`.
- Resumes (`resume_at.py`) now go back into the cut at F300 from 0.5 over the top.

## The two big caps on the 72.6 offcut (2026-12-06)

Kai: "the next thing I want to machine is the 2 large caps ... Make sure that it's tabbed, but tabbed pretty
thinly, so I can very easily cut it out and leave the contouring till the end. The stock is ... 72.6 ... and
the length is 105 ... keep it in the lower bit, and we'll flip it x-axis ways ... make this as efficient as
possible". The caps are plate1_L and plate1_R, the two big band covers; the board is "21.5 ish". `caps_72.py`
writes `caps_72/` (layout, moved models, holes) and `nc/caps_72/caps_TOP.cnc` and `caps_BOTTOM_page.cnc`.

- **Z0 on the top of the stock, both sides** (first built with Z0 on the bed; Kai: "change that back"). The
  bottom is built for the block 21.0 thick after the top's facing: measure it. The block must also be at least
  21.1, and exactly 72.6 across X, or the page turn puts the bottom side off by the difference. If the
  block sits on tape, touch off on a scrap of the same tape on the bed. The programs are built and checked
  with the zero on the block's top as usual, then every Z is
  raised by 21.5 (top) and 21.0 (bottom) on the way out (`bed_zero`).
- **Placed** with orientation kept from the 152 block, 8 from the front edge, 10 apart, 5.1 from each side.
  The back 37 mm of the board is left free.
- **Thin tabs, centred.** Three per cap, 1.0 thick and 3 wide (1.2 first; Kai: "a little bit thinner again"), centred on the caps' mid-thickness (13.04 to
  14.04 over the bed), and only where the wall spans that band with 0.5 to spare (`pick_tabs`): the caps'
  right edges are only 6.1 to 9.6, and a tab there would hang over the part, with the top side held above
  it leaving a 3 x 4 mm lump on the back (independent review). The top side's slot (one bit wide) goes to
  12.04, 1 mm past the tabs' underside; the
  bottom side's comes up to 13.04. Elsewhere the two sides' slots overlap by 1 mm, and each face is cut at
  least 6 mm past it by the compression bit (SKILL.md, 2026-12-06, "compression bit straight through").
- **Top side (the backs):** face, then per cap the back inside the outline (4, 7, 9.56) and its 3D finish,
  T3 rest, the 3.6 holes bored with T5 (T9 until the evening of 2026-12-06: one corn bit for the whole job now), then the outline last, 9.06 below the faced top.
- **Feeds limited by load** (`feed_by_load.py`, 0.8 mm3 a turn) on both programs after the build: top 30.9 min, bottom 37.2.
- **Bottom side (the faces):** per cap the face inside the outline (3, 6) and its 3D finish, the 1.0 holes
  (T5, drilled: the bit is the hole's size), T3 countersinks and rest, the star chart (T2, 0.3 deeper than on
  the first block: grooves 0.56 deep typically, dots wider; the strokes' rapids stop 0.3 over the face's
  highest point instead of 1.0), then the outline to 10.04 (2 mm skin), and the free cut last: 11.04, 12.04,
  13.04, with no tool change after it.
- **Checked** in the height map: no rapid into wood; no overcut except the star chart and 0.17 at the tilted
  1.0 holes (as on the first block); both caps joined all round until the free cut, then held only by the
  six tabs (each 1.00 across the slot); nothing loose. A groove about 1 mm wide along one edge of each face
  is left (104 mm², narrower than any bit), as before. About 30 min for the top and 37 for the bottom by
  `nc_time.py`.
- **Clamps:** the facing runs 4 mm past every edge at the top surface, so on the top side nothing may sit
  above the block's top (as for the front). Below the top, the cutter stays within X 1.7 to 70.9 and Y 4.6
  to 69.9 (tool edge included), so on the bottom side clamps can go on the back 35 mm.
- **What ran (corrected 2026-12-12):** caps_TOP up to its T5 holes, where T5 snapped. Its outline and the whole
  bottom side never ran. Next section.

## Continuing the caps on 2026-12-12 (caps72_continue.py)

Kai, 2026-12-12: "can we continue with the unfinished oak plates now from before? Tell me what orientation it needs
to be in as well", then "it's the headband cat ... It's a 72-ish mil by 108-ish".

**Where the board really is.** The first version of this section, and of `caps72_continue.py`, took the faces as
cut up to T5. MakeraStudio's controller log (`log_2026-12-06-00-00-04.txt`, review 2026-12-12) says otherwise:
- 20:45 `caps_TOP.cnc` played (its third start). The machine measured T20 (20:47), T3 (21:28), then T5 (21:34:25), and
  halted at 21:35:25. In caps_TOP T3 comes before T5; in caps_BOTTOM_page T5 comes before T3. So T5 snapped in
  **caps_TOP**, about a minute into helix-boring the 3.6 bolt holes from the back (plate1_L X22.6 Y25.96 first).
  Kai, 21:35: "I got onto the T5 part of the front side": the side he was on, not the faces.
- caps_TOP's outline never ran. `caps_BOTTOM_page.cnc` was never played, from 12-06 to today. No caps file has
  run since 22:08 on 12-06.
- 21:43 `caps_BOTTOM_set_Z0_with_T3.cnc`, 21:49 `caps_BOTTOM_page_from_T3_no_T5.cnc` (spindle alarm at 21:51) and
  22:05 `caps_BOTTOM_page_from_rest_no_rub.cnc` (spindle alarm at 22:08) were built for the faces. Kai zeroed Z
  on "the top of the current stock that's already been cut", so they most likely ran on the backs. That makes
  the 12-06 diagnosis of those two stalls (T3's shank on uncut edges) doubtful too.
- `caps_BOTTOM_page_T2_and_outline_only.cnc` (22:12) and this script's first output,
  `caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc`, rest on the wrong guess. On the real board, turned, the
  12-12 file plunges T2 7.4 mm into raw oak and drags it sideways up to 5.8 deep (T2 bites up to 9.5 by this script's count, 5.8 by the review's). **Do not run either.**

So: the backs are faced, carved, 3D finished and T3-rested; perhaps one or two bolt holes started, maybe with a
piece of T5 in one; no outline; the bottom raw, 21.0 thick. Simulated on the backs, the two T3 files would have
left four 90° pits, each about 29 mm² and 5.0 to 5.5 deep into a cap's back, at X12.0 Y23.7, X12.0 Y48.5,
X48.2 Y25.9 and X48.2 Y50.7 (backs up), a T3 plunge at X58.2 Y8.0 and a groove along Y8 to its left. Nobody has
looked yet. Both programs' headers ask Kai to, before anything runs.

`caps72_continue.py` now writes two programs (the first version is in `superseded/caps72_continue_pre_redo_2026-12-12.py`):

| order | file | side up | zero | bits | time |
|---|---|---|---|---|---|
| 1 | `nc/caps_72/caps_1_TOP_backs_up_holes_and_outline_2026-12-12.cnc` | **carved backs up**, as for caps_TOP | front-left corner; Z0 on the faced top at X36.3 Y90 | T20 | 4.5 min |
| 2 | `nc/caps_72/caps_2_BOTTOM_raw_side_up_faces_to_free_2026-12-12.cnc` | **raw bottom up**, turned like a page (front stays front, right edge to the left) | front-left corner, **measure X: 72.6**; Z0 on the raw bottom at X36.3 Y90, **measure the thickness: 21.0** | T20, T3, T2, T20 | 39.1 min |

- **caps 1:** caps_TOP from its T5 block on, all Z words +0.5 (Z0 on the faced top; safe heights stay 20). T5 is
  gone: the four 3.6 bolt holes are bored by T20 on a helix, 0.3 a turn at F300 (skill, 2026-12-09: 3.4 and up on
  T20, no corn bit), from the back's mouth to 0.5 past the countersink's top, inside its cone. Then caps_TOP's own
  outline, 8.96 below the faced top, round the six tabs. One bit, no change after the first.
- **caps 2:** caps_BOTTOM_page whole, except T5's pilot holes (the 1.0 holes get T2 spots, 0.8 deep, for drilling
  by hand) and T3's rest pass, dropped (skill: no cone bit along an edge whose outline is still uncut). From the
  star chart on it is the 22:12 file's body.
- **The rules,** applied to both by the script: Z feeds at most 600 (`oak_nc.zfeed`); nothing down after a tool
  change before the first XY move; every rapid below **1.0** over Z0 other than a straight lift made a feed
  (`resume_menu.convert_low_rapids`), a straight one split into a rapid to Z1.0 and a feed; the first move down a
  straight feed at F300 from Z1.0; every comment one plain (...). The 1.0, not 0.3, answers the review's point that
  with Z set 0.5 low the 12-12 file's Z0.5 entries ended exactly on the wood.
- **Tabs stay** on this job, though the oak jobs since 2026-12-09 go without: the top's slot was designed round
  them on 12-06, and the free cut relies on them. The headers say so.
- **Board size:** built for 72.6 x 105. Kai's "108-ish" only adds wood at the back; X matters for the page turn.
  `CAPS72_WIDTH=<measured X>` rebuilds caps 2 shifted by the difference (checked as built, travel-checked as written).

**Checked** in block1's height map, starting from caps_TOP up to its T5 block (`BLOCK1_LAYOUT` on `caps_72/layout.json`):
caps 1, then the page turn, then caps 2.
- the same wood as the source lines before the rules (difference 0.0) and the same moves below Z1.0 in order;
- no rapid within 0.3 of the wood as cut (least: 0.53 top, 0.50 bottom); the zero-off audit (X or Y ±0.5, Z 0.5
  low, XY with Z low): no rapid meets wood, least clearance 0.50, so even Z 0.5 low leaves half a millimetre;
- cone bits: no wood above T3's or T2's flutes within the bit's circle plus 0.3 (T3's countersinks come within
  0.07 of it). Sideways bite: T3 at most 1.32 (its countersink circles), T2 at most 1.19 (112 star-chart moves
  over 1.0, on faces with no rest pass);
- caps 1 cuts nothing into a cap's back outside the bolt holes; the touch-off spot X36.3 Y90 stays as it was
  (faced, then raw) to the end of each file;
- caps 2: both caps joined to the frame by more than their tabs until the free cut, by their tabs only at the end,
  nothing loose, no crumbs (T20's bore leaves no core); all four bolt holes open through;
- Z feeds at most 600, feeds at most 1200, block1's travel check, the skill's `fixture_check.py` with clamps on the
  back (up to 15 over the top from Y79, or 4 from Y72).

**Not known until Kai looks:** which side is carved and whether the pits and the groove are there (if they are
in the backs, whether the caps are still worth finishing is his call); whether a piece of T5 is in a bolt hole
(both programs cut through every hole: get it out or tell me first); whether T3's point survived the two stalls;
the real width and thickness. The skill's note on where T5 snapped (SKILL.md, 2026-12-06) and the comment on
`holes_nc.CORN` still say "the faces' 1.0 holes" and need the same correction.

## Ordering and linking the 3D finish (2026-12-06)

Kai, watching the front's top continuation: "it's spending quite a lot of time like traveling ... it's not
going along an edge first". `nc_time.py` put that run at 59% not cutting. OpenCAMLib lists its contours
level by level across the whole part, so the bit crossed the part (30 mm on average) between stretches. It
also rose to 1 mm over the block each time and pecked back down at F360. Five changes, all checked in the
height-map sim against the files they replace:

- **Pass order** (`link_order.py`, `ocl_finish.ORDER`): the nearest pass next. A contour waits for every
  higher contour within 2R + 0.5 of it, so each wall is finished from the top down, a stack at a time, and
  the bit steps down the edge it is on. Closed loops start at their vertex nearest the bit. Contours keep
  their climb direction; rows go either way, nearest end first.
- **Links at local clearance** (`holes_nc.relink`, run after `drop_air` and before `bracket.clear` and
  `make_safe`): up only 0.5 over the highest wood under the bit's path, as simulated so far.
- **Ramped entries** (`holes_nc.ramp_entry`, called by `make_safe`): where an entry goes more than 0.5 into
  wood, the bit ramps down out and back along the pass that follows, at no more than 15 deg. At 1200
  mm/min that is about F360 straight down, plus a sideways move. Ramps run only along straight G1 moves,
  and never below the pass's own Z at any point, so they stay over a tab's clamp and over rows' rises.
- **Entries judged by the bit's core** (`holes_nc.CORE` = 0.15): the 0.1 grid can put a just-cut wall up to
  0.1 inside the bit's edge, which made entries peck down from the wall's top. Now pecks and ramps start
  0.5 over the wood under the core. A descent that only grazes a wall at the edge becomes a feed at 1200
  (the "_graze" entries), so the sim counts no rapid into wood. On the Z1 a feed at 1200 takes as long as a rapid.
- **The T3 rest pass** hops in by rapid to 0.3 over each row, then F200 for the tip, rather than F200 all
  the way down from the link height.

Front bottom, page turn: 63.5 to 38.3 min (end over end: 63.6 to 37.9). The 3D finish went from 40.6 to
17.8 min, and not cutting from 60% to 25% of the run. Tabs (2.29 to 2.5), the free cut last, the bracket
hold, 0 gouges, 0 rapids into wood and 0 loose pieces are unchanged. Away from steep walls the finished
surface matches the old files to within 0.18 mm. On steep walls the 0.1 grid swings heights by millimetres.
The files before this are in `superseded/front_108_before_relink/`.

## Holes are bored (2026-12-06)

Kai, watching T12 plunge the front's 3.2 holes: "use a smaller corn bit and bore holes rather than trying to
drill with it, because it's burning the wood a bit". A corn-cob bit has no point and no chip flutes for
plunging, so a same-size plunge rubs and scorches. `holes_nc.hole_sections(side, drills)` bores every hole
at least 0.3 bigger than a bit in `BORE`, and drills only where the bit is the hole's own size:

One corn bit, `CORN`, takes every hole it reaches. It is T9, the 2.0, since the 1.0 (T5) snapped on 2026-12-06 helix-boring the caps' first 3.6 bolt hole from the back, in caps_TOP (MakeraStudio's log; it was first noted as the faces' 1.0 holes, which never ran); a 1.0 hole now gets a T2 spot for drilling by hand. Each corn bit reaches its flute length (T5 6 mm, T9 9.5), or any depth when the hole
is open at both ends and gets bored from both sides. A bigger corn bit comes in only past that, and the build
says so (Kai: "You could make do with a 1 mil one and then bore the rest. Because you need to factor in how
annoying it is to change bits"). Holes too close to the 3.175's own size are not given to T20: below about
4.5 its orbit is under 0.6 mm and the chips have nowhere to go.

- 3.2 to 3.6 holes: T9, the 2.0 corn bit. 2.1 holes: T5, the 1.0 bit. The 1.0 holes are still drilled with T5.
- Each hole: rapid to 1 over the mouth beside the centre, F150 to 0.2 over it, then a climb helix (G3 full
  circles with a Z change, as the eye pocket's helix already does). Each bit runs its library hardwood slot
  preset: T9 at F800, 6700 rpm, 0.5 a turn; T5 at F400, 12000 rpm, 0.25 a turn. One more full turn at the
  bottom, back to the centre, straight up.
- No deeper than the bit's own reach below the mouth: 9.5 for T9 (10.5 flutes), 6.0 for T5. A hole open at
  both ends may be bored short of the plan's stop, and the bottom build scripts stop if it then no longer
  meets the top side's drilling. A hole deeper than that from one side only is drilled as before, with a
  printed note (on the front's top that would be 15 of them, mostly 2.1 holes 8 to 9.5 deep). On the front, the 3.2 holes from
  the bottom go 9.5 (they meet the top's 3.0 holes 4.5 to 6.7 deep) and 2.8.
- `bracket.clear()` now checks an arc against its real circle rather than refusing any deep arc within 12.6
  of the left face (the end-over-end bottom has two holes at X 10.5).

The front's bottom files bore their six 3.2 holes this way (old files in `superseded/front_108_before_boring/`). The top side's holes, drilled with T12 and T9
before this, are 3.0 in the top half.

## Feed by load (feed_by_load.py, 2026-12-06)

The second front halted with "spindle halted" 11% in (most likely the bottom; on the top, 11% is the same section), in the roughing inside the outline.
Cutting both programs into the height map line by line showed the bites there at about 15,000 mm3 of
oak a minute (15 mm2 of wood per mm of travel at F1000), against a median of about 1,000-2,000. The
programs had worse spots too, which had run, or hadn't been reached yet:

- the bottom's bore edge at about 16% of its time: short strokes at Z-11.5 that bury the bit about
  11 mm deep at full width, at F1200, up to 46,000 mm3/min, because the higher levels of that
  section didn't reach as far;
- the top's last outline: a full-width slot about 6 mm deep at F1000 for about 3 minutes.

None of the checks looked at load: they look at gouges, rapids and what is left. `feed_by_load.py`
cuts the feed on any move that takes more than CAP (0.8 mm3) of wood per spindle turn, and leaves
everything else. It was mm3 a minute at first; Kai: "Surely the amount that's being taken per minute
doesn't matter. It's just the instantaneous like chip load." Per turn is the measure: the spindle stalls
on torque, and torque goes with the wood sheared each turn, which is chip load times how deep and how
wide the bit is buried. Chip load alone misses the depth (the same 0.05 a tooth is eleven times the
force 11 mm deep as 1 mm deep), and per minute penalises a fast spindle. The halt was at about 1.5 a
turn; the bore-edge strokes were near 6.
It changes only F words, so line numbers and percentages still match, and the geometry checks still
hold. On the front it added 1.3 min to each side. Run it on every program before it goes out, and
run `resume_at.py` on its output, not the other way round: the resume's height map starts at the
restart, so it would judge every bite as if nothing before had been cut.

The real fixes belong in the builders: no level may leave wood that a lower level then meets at full
depth, and outlines should be cut as a slot a bit and a half wide (or with a trochoid), not one bit
wide, so chips can get out. A compression bit packs chips down into a deep one-bit slot.

## Where the time goes (nc_time.py)

`nc_time.py PROGRAM.cnc --sections` splits a program's time into cut, plunge, lift, traverse and descent,
with every move at its feed and rapids at the Z1's 1200 cap. With `--sections` it also lists each
section's cut time against everything else. It leaves out tool changes (about 1 min each) and
short-segment slowdowns, so the Carvera's own figure stays the real one. Run it before handing a program
over: if more than about a third of the time is spent not cutting, the links or entries need work.

## Resuming the top side

Kai, 2026-12-03, about the earlier top program (Fusion's order, now
`superseded/before_eye_bore/block1_TOP_w151_7_adaptive.cnc`): "I accidentally stopped it at 41% ... can you
make a file that's the rest of that from like 40% onwards or something safe, but with the faster setup". 41%
of that file, by lines or by bytes, is inside its op 4, "Finish walls round the parts" (26.7% to 60%), so
the facing, the eye's bore, the ring roughing and the rough inside the parts were all done.
`resume_top.py` writes `nc/block1_TOP_resume.cnc`, the rest done the new way. For each part in turn, it
runs `ring_nc.py`'s finishing round the part and then Fusion's passes 5 and 6 inside it. The pilot holes come last.
The safety step judges every move against the block as cut up to the end of op 3. That is less than was
really cut, so the only cost is a few extra pecks. Simulated after a stop at the end of op 3, or at 41%: no gouges, no rapid into wood,
and the backs end as the old program would have left them (317 mm² over 0.5 against 325). Fusion's
passes meet no more than 5.4 mm of wood. The contours' deeper moves are all a wall's last 0.3. About
1 h 35 at programmed feed; the old program's remainder was about 1 h 45, in 0.07 mm moves.


**Z0 on a surface that is still there (2026-12-06).** Kai: "If I tell you to continue, can you just have it so
that I can set it as 0 and that will be the correct height, just generally ... the stock that's not there
anymore isn't the 0." `resume_at.zero_surface` looks at what is left at the restart and takes the highest
flat level with a patch at least 3 mm in radius. If any of the stock's own top is uncut, Z0 stays there. If
the facing took it all, Z0 moves to the faced top and every Z word is shifted by the facing depth, with the
safe height capped at 20. The program's second line says which surface it is and gives an X Y on it to
touch off at. Hand-built continuations carry the same line.

## Travel check

Kai, 2026-12-04, after the offcut's soft-limit stop: "Can you add like checks to make sure that it won't
go out of [travel]?" Every script now writes its programs through `holes_nc.write_program()`, which runs
`check_travel()` first and refuses to write the file if any point fails. The checks:
- every point a move passes through (arcs swept in full) is over the block, plus 2.5 at the left and
  right and 4.5 at the front and back (the facing's own reach);
- every point is between 20 over the top and 17.05 under it;
- G90 comes before the first move, and there is no G91.

The work zero sits wherever the block sits, so the block is the only travel a program can count on. Run on
the file that stopped, it names line 6525 (`G0 X-10.135`), an earlier rapid off the block that the machine
happened to reach. Every current program passes.

## Why the parts sit flush with the top

Every part's back is at the same height, 0.5 under the block's top, and only a ring is cut round
each part, so the faced top stays one flat face. Turned over, all of it lies on the tape, every part's
back included, so nothing is loose when the last pass frees it. The LED covers could not come: flush
at the top, their faces sit 12 mm down on the bottom side and their features reach 19.5, past the 17
the bit can go (20 mm stick-out, 2 mm clear under the collet). They are stand-ins anyway.

## Holding

The parts sit **9.6 mm in from the front edge and about 9.25 from the left and right**, and the ring round them reaches 7.28 from
the outline, so below 4 mm deep the cutter keeps **at least 1.94 mm of wood** (2.24 at the front) between itself and those edges, on both
sides: the bracket and the clamp are safe if they sit at least 4 mm below the top, as for the pendant,
and a hand-set zero can be a couple of millimetres out. The back edge has no fixture; the ring round
plate1 reaches it and runs 0.06 past it on a block exactly 180 long.

**Y travel:** see the facing figures in `nc_sim.json` (`xy_range_prog1`); the block's front edge must sit
close to the machine's Y zero, since the facing needs about 192 mm of the 200 (the 198 mm block tripped
the Y soft limit on 2026-11-26).

**The four band covers' backs are curved.** After the turn-over they touch the tape only along a ridge
(about 1.3 mm² within 0.1 mm of the face), unlike the front and the hub covers. Kai, 2026-12-03: "Cut
free, I'll tape": the last pass cuts them fully free and he tapes or supports them himself.

## Limits

- **Deepest cut 17.0 from either side** (`INSIDE_MAX`).
- **No rapid meets wood, and no plunge is fast or deep.** `holes_nc.py` cuts each joined program into a
  plain block as it runs and reads the highest wood under the whole bit before every move down. Any
  move that would go more than 0.5 mm into wood, or a rapid that would stop within 0.5 mm of it (a
  re-measured bit may be that far out), becomes a rapid to 0.5 over the wood and then 1 mm pecks at
  F250, lifting back between pecks (1072 on the top side, 813 on the bottom; the deepest is 5.7 mm). Most are
  where a contour of `ring_nc.py` starts by going straight down: it is written that way and left to this step. Steep moves down that are not quite
  vertical (most in the top side's floor finishing) and go more than 0.5 mm into wood keep their path
  but run at F250 (538 top, 23 bottom). No rapid carries a feed word. Running the same check on the
  output finds nothing left.
- **Finishing passes that slot.** In a few places (the front's back near Y 104) a wall-finishing pass
  runs full width up to 2.9 mm deep at F940, because roughing left the floor there. That is within the
  library's "slot & profile" preset for this bit, but it is the loudest part of the job.
- **Left for hand work**: inside corners and anything narrower than 3.2 (the hub covers' crescent and
  star, a groove about 1 mm wide along one edge of each band cover's face, narrow reliefs on the
  front's back), and the pilot holes opened to size. `nc_sim.json` lists every place more than 0.5 mm
  is left.

## Block width

The parts were nested, and Fusion's toolpaths made, on the first block, 152.5 wide. For the 151.7 block,
`block1_parts.py` keeps that nest and moves it 0.25 to the left (`NEST_W`, `SHIFT_X`), so the cut keeps
the same wood to the left and right edges (1.97 and 1.98). Every part moves by the same amount, so
Fusion's moves only need shifting in X: `holes_nc.py` moves the top side's by -0.25, and the bottom
side's, which are mirrored about the block's width, by -0.55 (0.8 narrower, less the 0.25). The star
chart, the pilot holes, the countersinks and the eye's bore are written from the layout, so they follow
it. The Fusion document is still the 152.5 one; `layout.png` too (0.25 is not visible at its scale).
Checked: the shifted cuts match the old ones cell for cell, and `nc_sim.py` gives the same results. The
152.5 files are in `superseded/w152_5/`.

## The eye's bore

Kai, 2026-12-03: "just create like a single operation new file with just like the pocketing of that
eye on the top side". Fusion's ops treat the front's 48 mm bore as outside the part. They cut a ring
round its edge from both sides and never touch the middle, so the two programs alone free a 37 mm
plug, 21 mm tall (1456 mm²). That plug is held only by the tape, mid-way through the bottom side.
Then: "Can you just put it in the main setup?" `eye_pocket.py` writes one pocket per side, and
`holes_nc.py` puts them into the two programs. Both use T20 in concentric climb circles from a helix in
the middle, centre 51.80 / 40.95 on the 151.7 block, tool centre out to r 22.26 (0.25 left on the bore's wall):

- **Top side, section "1b Eye bore"**, straight after the facing: 17 deep in three 5.67 levels.
- **Bottom side, section "0 Eye bore"**, first, before any ring cut: 5 deep, which meets the top
  pocket 0.5 over its floor. Without it, a 4.5 mm disc would be left at the bore's bottom, and the
  ring cuts would free it.

About 5 minutes on the top side and 2 on the bottom. Checked in `nc_sim.py` (unchanged results: no
gouges beyond the 0.17 at the 1.0 holes, no rapids into wood, every part free and on the tape), and
by a connectivity check of what is left: no loose waste anywhere (the plug was the only piece), the
bore clear through inside r 22. The separate eye programs from earlier the same day are in
`superseded/before_eye_bore/`.

## Checking the programs

`nc_sim.py` cuts both programs into a 0.1 mm height map of the block from both sides, with each bit's
real profile (flat or V), and compares the result with the parts: gouges (a cell is a gouge only if
the cut goes below every part surface within 0.2 mm, because a tool that only touches a wall clips the
grid cells on its edge), rapids that would meet wood, wood left, every part cut free, every part's
back on the tape, the deepest cut, the cutter past the block's edges, and what the star chart takes
off. Last run: no gouges (0.08 at the 1.0 holes is the grid), no rapids into wood, every part free,
every back on the tape, 17.0 deep at most, nothing past the front, left or right edges.

## Run order

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/block1_parts.py
```

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/engrave_block1.py
```

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/holes.py
```

then `fusion_block1.py` through the Fusion MCP, one stage per call: `new`, `setups`, `ops('1')`,
`ops('2')`, generate, and post into `nc/parts/`: `post(S1, parts)`,
`post(S2, parts, 'block1_2_turned', [1, 2, 3, 4])`, `post(S2, parts, 'block1_4_edges_free', [5, 6])`;
then join and check (`holes_nc.py` also writes the contours round the parts, with `ring_nc.py`, and regroups Fusion's passes by part):

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/holes_nc.py
```

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/nc_sim.py
```

```bash
~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/plot_programs.py
```

The hub covers and the front come from the saved master (v11), exported as STEP; the band covers from
`headband.py`'s `wood_cover_parts()` (the blanks; the star chart is the T2 section). Earlier versions
(four programs, T1, centred parts, an 8 mm frame) are in `superseded/`.
