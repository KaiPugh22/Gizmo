---
name: opencamlib-cam
description: Generate CNC toolpaths headlessly in Python with OpenCAMLib (open-source CAM) instead of Fusion. Use for any milling job on Kai's Makera Carvera Z1 that needs 3D toolpaths (surface finishing, waterline/contour-at-depth, raster drop-cutter), or as the engine for 3+1 indexed / wrapped 4th-axis passes.
---

# OpenCAMLib CAM

Kai asked for an open-source CAM that Claude can drive instead of Fusion (2026-12-04), installed in his
Documents folder, not inside a project.

## Where it is

- Python env: `~/Documents/Claude/opencamlib/.venv/bin/python`. Python 3.11, because OpenCAMLib 2023.1.11
  has no wheel for 3.12. `numpy` and `numpy-stl` are installed alongside.
- Smoke test: `~/Documents/Claude/opencamlib/smoke_test.py <part.stl>`. It runs a drop-cutter line and one
  waterline and should finish in about a second.
- Always run with `-I`. `~/Documents` is iCloud-synced, and evicted files make Python hang silently. If an
  import stalls, open the folder in Finder, or run `brctl download ~/Documents/Claude/opencamlib`, then retry.
- Don't pip-install anything else into it without asking Kai.

## The machine: Carvera Z1 (`carvera-z1/` in this skill)

Moved out of the Gizmo project on 2026-12-06 at Kai's request: it is machine setup, not project data,
and it applies to every job on this machine.

- `carvera-z1/docs/handoff.md` — **start here.** The 20-tool library, what fits the collet, the gotchas.
- `carvera-z1/docs/feeds-and-speeds.md` — every preset, and the model that produced it. Generated.
- `carvera-z1/docs/machine-setup.md` — travel, spindle, the post processor, no probe, clamp work holding.
- `carvera-z1/docs/toolpath-strategy.md` — the ordering rules (one feature at a time, outline last).
- `carvera-z1/docs/cam-speed-research.md` — what to speed up next.
- `carvera-z1/docs/bed-and-fixtures.md`: where things are on the bed (2026-12-12). It covers the 206 x 206 MDF
  bed frame, anchors, the tool setter keep-clear, the L-bracket, the clamp holes and the rotary axis.
  `bed/z1_bed_map.svg`/`.json` is the drawn map; rebuild it with `python3 -I carvera-z1/tools/build_bed_map.py`.
  Unknowns are marked as such: L-bracket height, which holes take clamps, clamp sizes.
- `carvera-z1/tools/fixture_check.py`: checks a program against the bed, the L-bracket, clamps and the collet
  nut (Ø16 x 23). Run it before handing a program over:
  `python3 -I carvera-z1/tools/fixture_check.py PROG.cnc --stock-corner BX,BY --stock-thickness T [--clamp x0,y0,x1,y1,h] [--bed-clamp ...] [--svg out.svg]`.
  Exit 0 is clear, 1 is issues, 2 is bad input. Pass `--spoil-pass` only for a deliberate cut into the spoil board.
- `carvera-z1/Carvera Z1.json` / `.mch` — the Fusion tool library and machine definition. **Generated:
  never hand-edit.** Rebuild with `python3 -I carvera-z1/tools/build_library.py` (and `build_machine.py`),
  then copy into Fusion:
  `~/Library/Application Support/Autodesk/CAM360/libraries/Local/` and `.../CAM360/machines/`.

Hard limits that bind every program: 13,000 RPM, **1200 mm/min** on every axis including rapids,
200 x 200 x 100 mm travel, 1/8" collet only, bits stick out 20 mm, no probe.

Project code reads the tool table straight out of this skill by absolute path — `mill_check.py`,
`nc_check.py` and `front_depths.py` in Gizmo all point at `carvera-z1/Carvera Z1.json`. Moving or
renaming this folder breaks them.

## What it gives you (3-axis only; the tool points straight down)

```python
import opencamlib as ocl
s = ocl.STLSurf(); ocl.STLReader("part.stl", s)          # mm, model frame
cutter = ocl.CylCutter(3.175, 20.0)                      # flat; BallCutter, BullCutter, ConeCutter for V-bits
# raster / parallel finishing: drop the cutter onto the model along lines
bdc = ocl.BatchDropCutter(); bdc.setSTL(s); bdc.setCutter(cutter)
bdc.appendPoint(ocl.CLPoint(x, y, zmin)); bdc.run(); pts = bdc.getCLPoints()   # z = tool tip height
# contour at a depth (walls, and roughing/finishing levels)
wl = ocl.AdaptiveWaterline(); wl.setSTL(s); wl.setCutter(cutter); wl.setZ(z)
wl.setSampling(0.5); wl.setMinSampling(0.05); wl.run(); loops = wl.getLoops()  # closed tool-centre loops
```

`PathDropCutter` / `AdaptivePathDropCutter` drop the cutter along a path you supply. Point positions are
tool-centre positions that never gouge the model.

**4th axis:** none built in. For indexed 3+1, rotate the STL per index and run 3-axis passes. For wrapped
rotary passes, rotate the model per A step and drop-cutter along X at Y = 0.
RotaryCAM (`~/MCP/servers/3dCamSlicer`, branch `feat/kai-z1`, set up 2026-12-12) does true XYZA volumetric CAM,
but for **preview only**. Its `makera-z1-kai` profile is unverified (measuring checklist:
`docs/makera-z1-kai.md`), its planner still gouges between poses at different A angles, and its output says
UNVERIFIED. The carvera MCP refuses to upload such output. Use `rotarycam init` / `preview`, or the MCP's
`rotary_init` / `rotary_preview`, to look at a part, never to cut it.

## Getting programs to the machine (carvera MCP)

The `carvera` MCP server lives in Kai's Carvera Controller fork (`~/MCP/servers/Carvera_Controller`, branch
`feat/ai-control`; contract `docs/ai-control.md`). Its offline tools need no machine:
- `toolpath_key`: what each section of a program does, by tool, with the resume line for each.
- `deliver_program`: see the 2026-12-12 preference below.
- `bed_map` and `fixture_check`: the bed map and the checker above.

With the fork's GUI running and its AI bridge on, the `carvera_*` tools read status, the loaded job and the
console, and can pause, feed hold, abort or e-stop. Starting, continuing, jogging, homing or MDI need Kai to arm
it with the **AI** button. Never ask him to arm it just to save him a click. Continue a stopped job from a
section's `resume_line`, which comes after that section's own tool change, never from `start_line`.

## Kai's toolpath preferences

These are his words, dated. Kai, 2026-12-04: "When I say stuff like this, can you add it to the skill?" So
whenever he comments on how toolpaths cut (step-overs, ordering, finishing, holding), add a dated line
here with his words, and apply it to the next programs you write.

- **2026-12-03, one feature at a time:** "do one part at a time to reduce travel time ... doing a few
  passes in the same place". Rough, then finish, each part before moving on. The cut that frees the parts
  is the exception ("not ... all the way through"): it runs last, level by level over every part.
- **2026-12-03, contour, don't adapt, round outlines:** "Why would you do that when you can just like contour
  it? Especially for finishing pass." Use adaptive only for open areas.
- **2026-12-03, step-overs:** "with the roughing, you can be a little bit more aggressive with step overs.
  The step downs were good." The contour roughing went from 1.4 to 2.4 mm (76% of the 3.175 bit).
- **2026-12-03, two-sided jobs:** "one part with the setup and everything, and then go on to the next one".
  That means a part's top, turn the block, its bottom down to freeing it, then the next part.
- **2026-12-04, 3D roughing is too fine:** "for the 3D carving ... you could have a much bigger step over,
  and then just do the 3D contouring at the end ... the roughing pass is kind of too fine." Rough 3D
  surfaces at a wide step-over (about 60-75% of the bit), leave a little stock, and let the final 3D
  contour / surface pass take the shape. Don't run a fine (around 38%) adaptive pass first.
  Applied the same day: mill_block1 dropped Fusion's 1.21 mm rough-inside pass (`by_part_nc.TOP_OPS`/`BOT_OPS`).
- **2026-12-04, chip load and heat:** "I'm still not cutting aggressively enough ... the machine's still doing
  like nothing most of the time ... rough a lot harder and have like a really small [finishing] pass ...
  keeping the chip load as high as possible ... the feed rate's just really high for what it's cutting ...
  the whole enclosure is really heating up." The feed is capped at 1200 on the Z1, so raise the chip load
  by lowering RPM, not by raising the feed. Run finishing and other light cuts slower (around 8000 rpm at
  F1200), never thin slivers at 12000. Simulate the program and drop passes that cut (nearly) nothing:
  air moves cost as much time as cutting on this machine. Leave little stock for one small finishing pass.
- **2026-12-04, depth first:** "instead of just doing one feature and going down on it, it will just like keep
  going ... on ... what's right next." Rough each region (outer ring, each hollow) all the way down before
  moving to the next region. Don't do one level across all regions and come back.
- **2026-12-04, one finishing pass:** "even the new finishing pass didn't really do a lot ... you can be just way
  more aggressive, cut way less air. You don't need to be taking off 0.5 mil at a time ... I want one
  finishing pass, not loads. And then everything else should be aggressive step downs and roughing." Do
  the roughing in few, deep levels and leave a thin skin. Then make one finishing pass over each surface:
  a single full-depth contour on walls, and one surface pass on 3D areas. Don't step the finishing in
  0.25-0.5 mm levels, and don't stack rest passes on top. A full-width first loop at a deep level
  spirals down a few mm per lap rather than slotting the whole depth at once.
- **2026-12-04, outline last:** "can you only start trying to free a part and go all the way through near the end
  ... it's basically contoured the part before it's doing the rest of the carving, which means it can't
  be anywhere near as aggressive." On each side, carve first, with the part still held by solid wood
  all round: rough and finish everything inside the outline (faces, hollows, 3D surfaces, rest passes,
  holes). Only then cut the ring round the outline. The cut that frees the part comes very last.
  Confirmed on the 106 offcut's bottom (2026-12-04): with the outline cut first, the parts pushed down
  under the bit, and much of the T2 star chart engraving didn't cut. Engraving especially must come
  before any outline cut. This applies to every program, with no exceptions.
- **2026-12-04, finish fast:** "in finishing, you should just be like going really fast ... at that kind of depth
  of cut you can just drag the machine around ... I can see it potentially defaulting to its normal tool
  library speeds." Run light finishing and rest passes at the machine's maximum feed (1200 mm/min on the Z1
  standard; 2000 on the Pro), whatever the bit, and set RPM to suit. Never fall back on the library's
  preset feeds for finishing.
- **2026-12-04, 3D carving both ways:** "on 3D carving ... contour both ways. Do one pass across, and then the
  main pass along, going up and down, but only on 3D carving." For sculpted surfaces only (not flats, walls
  or outlines), finish with two raster passes: first across the part, then the main pass along it.
  OpenCAMLib drop-cutter rows run in both directions, zigzagging without lifting. Flat and wall finishing
  stays a single pass.
- **2026-12-06, every continuation zeroes on what is still there:** Kai: "If I tell you to continue, can you
  just have it so that I can set it as 0 and that will be the correct height, just generally. And it won't
  try and go back to stock that's not there anymore ... the stock that's not there anymore isn't the 0." He
  touches off Z himself, then runs the file. So every continuation and resume names a surface that exists
  at the restart, on its second line with an X Y to touch off at, and all its heights are from that surface.
  If the original top is gone (faced), shift every Z by the facing depth. `resume_at.py` does it
  (`zero_surface`); a hand-built continuation must do the same.
- **2026-12-06, a zero you can find again:** after a spindle stop and a power cycle, Kai: "make it so I can
  reprobe ... use like the Z surface ... so that I can just reprobe it and it will be fine." Reference Z
  to a surface that still exists after the cutting, never to one the program faces away. For a resume,
  make the Z0 the faced top: Z words + the facing depth, as `front_TOP_from_14271_Z0_on_faced_top.cnc`
  did. For new jobs, consider zeroing Z on the bed under the block, which never changes, or face first
  and zero on the faced top. Say in the program's first line exactly where Z0 and X0 Y0 are.
- **2026-12-13, every hole is cut in the program; corn bits are fine in wood:** of the full-depth oak wing blocks, Kai:
  "make sure that the holes are actually in cam. Using the corn bits for wood's fine. That's like not really much of an
  issue." This supersedes "T2 centre marks, drill by hand" (2026-12-06 and 2026-12-09) for new oak programs. Every
  hole goes in the program:
  - Pilots smaller than T20 are bored by the corn bit that fits on a helix (1.6 with T4 0.8), conservatively (about
    half the slot preset, chip lifts every 2 diameters). They go no deeper than the flutes less 0.5 (T4: 5.0 of 5.5);
    say in the header how much of the design's depth is left to the screw.
  - Counterbores are bored by T20 from their own side.
  - A countersink at the floor of a deep counterbore is cut by T3 at one orbit, keeping the shank about 0.1 off the
    bore's wall (`wing_oak/oak_extra.deep_countersinks`). Its rub check is to the shank plus 0.05: the bore is cut
    in the same file, so the zero moves both together.
  - Still no corn bit in aluminium (2026-12-11).
  Built in `hardware/cnc/wing_oak` (README, "Full-depth blocks (2026-12-13)").
- **2026-12-12, the originals keep the restarts' rapid rules:** a review of the wing oak restarts found rapids in the
  posted programs that block1's 0.1 mm grid had passed. One went 0.21 into a 5.3-tall cusp of oak, and two ended
  0.10 over the wood. The engravings also fed down over the tool setter right after M6. Asked "Patch those tight moves
  in the original oak programs too?", Kai: "Yeah, do that". In every posted program:
  - no rapid below 0.3 over the faced face (the raw face during a facing) other than a straight lift: make it a feed,
    straight down at F360, otherwise F1200 or slower so Z stays under 600. Above that height the only wood is the
    faced face, so the clearance holds by construction, not by the grid;
  - after every M6 nothing goes down before the first XY move, because the spindle parks over the tool setter.
  It cost about 4% of run time. `wing_oak/patch_originals.py` does it in place and keeps every line number. A new
  generator should do it itself.
- **2026-12-11, the 0.8 corn cob (T4) does not slot 6061:** rack teeth in a 5 mm plate, 12000 rpm, F260, 0.44 a level, 0.08 wide climb loops, simulated and reviewed twice. On the machine the first bit finished one gap and snapped in the second at 3 mm deep; a second bit, with a lift every level, a pause to clean and lubricant in the gap, snapped too. Kai: "I don't think this is going to work." Corn-cob PCB bits load up with aluminium. Do not program T4 into aluminium deeper than a millimetre or so; ask for a proper single-flute end mill of the size, or change the part. And never put an untried small-tool path straight onto a real part: the 3-tooth scrap test existed and I let him skip it.
- **2026-12-11, the zero is always the front-left, X never negative:** a reviewer had moved a second setup's zero to the front-right corner (the same physical corner after a page turn, so the plate width would not matter). Kai, at the machine: "on setup 2 origins in wrong place". Every program on every setup zeroes at the front-left of the blank as it lies, with all cutting in +X +Y. After a page turn that means the mirror uses the blank's width: say which width, how exact it must be, and give a rebuild parameter. If the front-left corner is missing (a notch), say which two edges X0 and Y0 are taken from.
- **2026-12-12, put finished programs in the Makera folder, but keep it tidy:** Kai: "even just moving files over to
  the Makera folder would be useful when you've made them. Although I don't want it to get too cluttered, so maybe
  don't add loads of files or remove them periodically." When a program is final, deliver it with the carvera MCP's
  `deliver_program` (`~/MCP/servers/Carvera_Controller/carvera_mcp`): to the machine's `/sd/gcodes` through the
  Carvera Controller fork's AI bridge when it is running, else into Makera Studio's local folder
  `~/Library/Application Support/MakeraStudio/GCodes/`. Deliver only what he runs (the one program per side), never
  the per-stage files beside it. Tidying keeps our newest 8 and nothing older than 14 days, and only ever removes
  files we delivered (the manifest in `~/.carvera-ai/`); his own files are never touched.
- **2026-12-11, one file per side:** of a nested 5 mm plate posted as setup 1 plus five setup-2 files (one per tool) and two optional ones, Kai: "Why are there so many setups? Why can't we just do a top and bottom?" He said the same on 2026-12-02 ("just have a top side and a bottom side"). Post ONE program per setup, with the tool changes inside it (the Carvera stops at each for the swap), named so the two sides are obvious. A truly optional pass (an engraving) gets a second complete file without it, not a file of its own to slot in. Per-tool or per-stage files may sit beside the all-in-one for resuming after a stop, but the all-in-one is what he is handed, and it must be proven to be the same moves in the same order (as `hardware/cnc/wing_alu5_nest/join_setup2.py` does). Put any check that must happen between tools (a fit test, a Z0 re-check) in the header as "at the tool change to Tn".
- **2026-12-11, no bracket inside a comment:** two reviewers found header comments with (...) inside (...). Some readers end the comment at the first closing bracket and read the rest as code; the Carvera is believed to drop everything after the first opening bracket, not confirmed. Every comment is one plain (...) at the end of its line, and the job's check fails anything else.
- **2026-12-11, clamps never on a faced top:** I told Kai spare oak round the parts gave clamps somewhere to sit; the first cut faces the whole top, past every edge. When a program faces the blank, say in the header and the README that nothing may sit on the top, and draw low edge clamps only.
- **2026-12-11, the 30° V-bit (T2) pecking deep marks in 6061 is too aggressive:**
  - The job: the wing base stack's 3 mm tops (`hardware/cnc/wing_base_stack`, tops_4). Four marks 2.7 deep, in pecks of 0.3, at F100, 12000 rpm, with the bit out between pecks.
  - Kai, while it ran: "the 30 degrees being used a bit too aggressively".
  - The cause: the cone's cut widens with depth, so by 2.7 deep each peck is a full-width bite.
  - Next time, keep T2 marks shallow: a centring mark of about 0.5 deep is enough to start a hand drill.
  - When a mark has to sit under a later counterbore, mark the counterbore floor after T1 instead of plunging T2 through the metal T1 will remove.
  - If a deep T2 plunge can't be avoided, use pecks of 0.1 to 0.15 at about F50.
- **2026-12-11, pocket bores, no slugs:** of the 2.0 aluminium spacer rings' Ø20 bore, Kai: "for the next set of rings can you pocket the middle". As the arms' stone bore (2026-12-09): clear a through bore as a pocket (a helix down in the middle, then climb circles stepping out, each level), then one finishing lap, so no loose slug is left on the tape. It costs time (the 24 x 85 offcut went 5.0 to 9.0 min), but he prefers it.
- **2026-12-10, no tapped holes:** of the wing's blind holes, Kai: "I don't own a set of tabs [taps] for the this blind holes". He has no M3 tap, and the M3 thread mill (T17) has a 4 mm shank the Z1's 1/8" collet can't hold. So design and program no threaded hole in metal: through holes with nuts (a nut window or T-slot cut through the stock as part of the outline works in one setup), heat-set inserts in printed parts, pilots in oak. Don't post a "drill 2.5 and tap" step.
- **2026-12-10, CAM after the CAD review:** "Don't get started on Cam until I've looked at the CAD properly." When a part's CAD changes, wait for his look before writing its programs.
- **2026-12-04, time estimates run short:** "the estimates in the Carvera are always longer than your estimates."
  My estimator assumed rapids at 3000 mm/min, but the Z1's are 1200, the same as its feed. It also left
  out tool changes (about 45 s each with the bit measured), acceleration on short segments, and dwells
  and M-codes. Estimate with rapids at 1200 and about 1 min per tool change, and allow for short-segment
  slowdowns. Calibrate against the Carvera's own figure, and treat that figure as the real one.
  `hardware/cnc/block1/nc_time.py` does the 1200 cap and splits cut, lift, traverse, descent and plunge time
  per section (2026-12-06); it still leaves out tool changes and short-segment slowdowns.
- **2026-12-04, engrave deeper:** "I think you can engrave a bit deeper ... in general." The block 1 star chart
  went about 0.3-0.35 deep (0.7 at most) with T2, the 30 deg V-bit. Go deeper next time, roughly 0.6-0.8,
  and check the line width it gives: a 30 deg V at 0.7 deep is about 0.67 wide, plus the 0.3 tip.
- **2026-12-06, a skin that holds, free cut last on tabs:** "make a thicker skin. 0.5 isn't going to hold it in
  place", then "You can run a free and cut after, because it will stay on the 6 tabs, but it needs to be like
  the last thing." On two-sided jobs, leave about 2 mm of skin round the outline for every bottom-side
  operation. Free the part in the very last section, in 1 mm steps through the skin, then on down to the
  tabs' undersides where the top side left them standing, so the tabs come out about 2.5 thick. Mill
  waste right through in openings inside the part (bores) before the free cut, so no chips come loose.
  Worked example: `hardware/cnc/block1/front_bottom_skin2_page.py`.
- **2026-12-06, 3D contours travel instead of following an edge:** watching the eye front's top continuation,
  "it's spending quite a lot of time like traveling ... I think it's doing a 3D contour, but it's not going
  along an edge first ... See if there's any way that you can improve your G-code toolpath skills stuff, and
  any utilities we can add." `nc_time.py` showed 59% of that run was not cutting: OpenCAMLib's own loop order
  sent the bit 30 mm on average between stretches, each with a lift to 1 mm over the block and a pecked
  descent at F360. For every 3D finish:
  - **Order the passes** (`link_order.order`, on by default in `ocl_finish.py`): the nearest pass next, and a
    wall finished from the top down one stack at a time, so the bit steps down the edge it is on rather than
    crossing the part for the next level. Rows go nearest end next, either way.
  - **Link at local clearance** (`holes_nc.relink`, after `drop_air`): up only 0.5 over the wood under the bit.
  - **Ramp in, don't peck** (`holes_nc.ramp_entry`, inside `make_safe`): out and back along the pass at 15 deg.
  - **Judge entries by the bit's core** (`holes_nc.CORE`): a just-cut wall the 0.1 grid puts inside the bit's
    edge isn't pecked through; a descent past one is a feed at 1200, not a rapid.
  - **Report where the time goes** with `nc_time.py PROGRAM --sections` before handing a program over. More
    than about a third not cutting means links or entries need work.
  On the front's bottom these took the estimate from 63.5 to 38.3 min (3D finish 40.6 to 17.8), with the same
  finished surface in the simulation.
- **2026-12-06, bore holes, don't drill with a corn bit:** watching T12 (3.0 corn-cob) peck the eye front's 3.2
  holes: "in future, use a smaller corn bit and bore holes rather than trying to drill with it, because it's
  burning the wood a bit ... because it's not really boring it enough." A corn-cob (PCB) bit has no point or
  chip flutes for plunging, so a same-size plunge rubs and scorches. Helix-bore every hole bigger than the
  smallest bit: a corn bit about half to two-thirds of the hole (T9, 2.0, for 3.2-3.6; T5, 1.0, for 2.1),
  ramping down a helical path at the finishing feed, a full circle at the bottom. Keep straight pecks only where
  the bit is the hole's own size (the 1.0 holes with T5). Built the same day: `holes_nc.hole_sections(side,
  drills)` (with `BORE`, `bore_section`) does exactly this. G3 full circles with a Z change at each bit's
  hardwood slot preset (T9: F800, 6700 rpm, 0.5 a turn; T5: F400, 12000 rpm, 0.25), one full turn at the
  bottom, back to the centre, straight up. It goes no deeper than the bit's flutes allow below the mouth
  (9.5 for T9, 6.0 for T5). A through hole may be bored short, and the build checks the two sides meet; a
  one-sided hole past that reach is still drilled, with a note. For those, a longer small corn bit would let
  them be bored too. First used on the front's bottom
  (six 3.2 holes, T9). Use `hole_sections` in every new build instead of looping over `PILOTS` with
  `drill_section`. Details: `hardware/cnc/block1/README.md`, "Holes are bored".
- **2026-12-06, inner contours early, only the outside last:** watching the front's top reach "The outline last",
  Kai: "you can also contour things on the inside, like inside pockets and stuff. Actually, it'd be preferable
  to do that before the end ... You can't contour the outside. That's the main issue." Only the contour round
  the part's outside has to wait for the end, because it is what loosens the part. Inner contours (a bore's
  edge, a through opening, a pocket's walls) go with the carving, while the part is still held all round. The
  front's top put the bore's inner edge in the outline-last pass (`ring_nc.ring_section(which="outline")` makes
  no difference between inner and outer loops): split them next time, inner loops with each feature, the outer
  loop last. The same holds for the bottom's outline: the bore's through-loops can go before the skin outline.
- **2026-12-06, compression bit straight through:** after the front's centre bore was cut as two pockets meeting
  in the middle (17 deep from the top, 5 from the bottom), Kai: "With the compression fit, for surface finish
  reasons, if possible, make the bit go all the way through the stock ... That would have been a much better
  finish if you just ran the compression bit on the top side all the way through the stock." A compression bit
  (T20, 3.175 x 17 flutes) only leaves both faces clean when its cut runs right through, so the up-cut flutes at
  the tip come out of the far face while the down-cut flutes hold the near one. Where a through feature (a
  bore, an opening, an outline) fits within its reach, cut it right through from one side, onto a spoil board
  or with tabs, instead of meeting halfway. The reach is about 17 (20 sticking out, the flute length 17): stock
  up to about 16.5 thick can be cut through from one side. Thicker stock, like the 20.5 front, still has to be
  done from both sides. Then Kai: "Or maybe then it's better to center the tabs more instead, if possible, so
  that it reaches the downcutter part on both sides. Or go further all the way through." So put the seam where
  the two sides meet, and the tabs with it, near the middle of the stock. Each side must cut well past the
  ~3 mm up-cut zone at the bit's tip (5 mm at least, `build_library.py`'s `AP_MIN_COMP`), so the down-cut flutes
  cut both faces. Better still, let the two sides overlap past the middle, as far as the tabs allow. Never
  leave one side a thin last stretch (the front's bore: 16.5 from the top, then 3.5-5 from the bottom).
- **2026-12-06, rough both ways too:** after climb vs conventional was explained (finish walls one way, climb;
  surface rows both ways), Kai: "Can we also do it for roughing?" Yes: roughing may alternate direction
  wherever that removes a lift or a trip back. The facing already zigzags with no lifts, and the pocket circles
  spiral. Closed roughing loops gain nothing from direction (each ends where it starts). The gain is in open
  stretches, such as a ring broken by tabs or by a neighbouring feature, and in stepping down a level: ramp
  straight on into the next level along the loop instead of lifting. On the front's top, the outline section
  spent 2.2 of its 7.6 min not cutting (115 lifts). Keep the last pass on every wall and outline climb.
- **2026-12-06, thin tabs, easy to cut out:** for the two big caps, Kai: "Make sure that it's tabbed, but tabbed
  pretty thinly, so I can very easily cut it out and leave the contouring till the end." Where the part's
  thickness varies round its edge, give each tab its own height (`front2.pick_tabs_local`): at mid-height
  where the wall allows, else as near as it can, and spread them all round; one band put all six of the
  front's tabs on one half. Tabs 1.0 thick (1.2
  first, then "a little bit thinner again"; 2.5 before), centred on the part's thickness, three per small part. Use `tabs.place` and give each tab the height
  you want as its fourth field (the tab's top), with `tabs.TAB_T` the thickness: `clamp` keeps the top side
  above the tab and the bottom side below it. Worked example: `hardware/cnc/block1/caps_72.py`.
- **2026-12-06, Z0 on the top of the stock, not the bed:** I built the caps and the second front with Z0 on the
  bed; Kai: "have you swapped the origin? ... the origin is now at the bottom of the stock ... Can you please
  change that back?" Keep Z0 on the stock's top (the bottom side on its new top), and build the bottom for the
  thickness measured after the top's facing. The bed-zero note below is kept as reasoning only; don't use it
  unless he asks.
- **2026-12-06, zero on the bed when the thickness is rough (dropped, see above):** the caps' board was "21.5 ish". Face the top to a
  fixed height over the bed and zero Z on the bed on both sides: after the turn the block is that height
  exactly, and the two sides meet where they should. Build and check with the usual block-top zero, then
  raise every Z on the way out (`caps_72.bed_zero`). It also gives a zero that survives a power cut (the
  2026-12-06 "a zero you can find again" note).
- **2026-12-06, the first front crashed twice:** at 86% of the top's continuation it "collided with a clamp": the
  108.2 block left no room for a one-bit slot round the 104.3 front, so the outline ran out through both side
  faces, and I had only warned about clamps for the bottom. Then the continuation, after a reset, "just went
  directly into the whole thing": its first move back down was a rapid, and the zero was off. Kai, after:
  "I think that was probably a zeroing issue. I don't think it was a rapids thing". The feed re-entry stays
  as cheap insurance (a wrong zero then cuts slowly instead of slamming); the real fix is re-zeroing. Lessons, built in:
  - **Size the block so every slot stays at least 2 mm inside every face** (`front2.py` refuses a smaller
    block). Where a toolpath must leave the block, say on the first line where, for both sides.
  - **A continuation goes back into the cut at a feed** (`resume_at.py`, F_REENTER 300 from 0.5 over the
    top), never a rapid. After a crash, re-zero before resuming.
  - **Tabs:** "Some of the tabs are the right thickness, although they could do with being a little bit
    thinner again, but then some of them are very thick from the bottom side." The old tabs hung from the
    part's back and the top side left the column under them, for the bottom to trim. Now tabs are 1.0,
    centred in the wall, and each side cuts down to its face of the tab.
- **2026-12-06, fewer bits: every swap costs Kai work:** the second front's top used five bits (T20, T3, T12,
  T9, T5, then T20 again) and its bottom four changes. Kai: "reduce the number of bits needed because the
  corn cob mills, you could probably make do with one of those. You could make do with a 1 mil one and then
  bore the rest. Because you need to factor in how annoying it is to change bits. Because I actually have to
  do work, whereas normally I can just kind of leave it." He let that job run as built ("just a
  preference"). So a bit change counts as his time, while unattended minutes are cheap. Next time:
  - **One corn bit, the 1.0 (T5), for every hole it can reach.** It helix-bores everything 1.3 and up and
    drills the 1.0 holes, at 0.5 pecks. A slower helix is fine. Today `holes_nc.BORE` / `bore_pick` pick the
    biggest corn bit that fits, and `hole_sections` drills with a same-size bit (T12, T9) when a hole is past
    the borer's reach. **Built (same day):** `holes_nc.CORN = 5` takes every hole it reaches. The caps job's
    T9 is gone: T20, T3, T5 and T2 for both sides.
  - **Big holes, about 4.5 and up, go to T20, inside its own session** (it is already in the spindle and
    reaches 17 mm). Not closer to its 3.175 than that: the orbit would be under 0.6 mm, nearly a plunge,
    with nowhere for the chips to go.
  - **Reach is the catch.** T5's flutes are 6 mm. A deeper hole is bored from both sides when it is open at
    both ends (as now). If it isn't, that is the one case for a second bit. Say so before building, with the
    count of swaps, rather than adding one silently.
  - **Count the swaps on each program's first line, and order to keep them down.** Gather each bit's work
    into one stretch per side. Weigh whether a rest pass (T3) is worth a swap. The outline must come back to
    T20 last, so the pattern to aim for is T20, small bits, T20.
- **2026-12-06, spindle halted 11% in:** Kai: "The spindle alarm just went off ... It says spindle's
  halted." Most likely the second front's bottom (the top at 11% is the same section), in the roughing inside the outline, where the bites reached
  about 15,000 mm3/min of oak (15 mm2 per mm at F1000); the median was 1-2 thousand. Worse spots were
  waiting: 11 mm deep full-width strokes at the bore edge (46,000 at F1200), and a 6 mm deep one-bit slot
  for the whole outline. None of the checks measured load. Now:
  - **Every program goes through `hardware/cnc/block1/feed_by_load.py`** (cap 0.8 mm3 of wood per spindle
    turn, only F words change; about +1.3 min a side) before it is sent, and a continuation is built from its output.
  - **Load is wood per spindle turn, not per minute.** Kai: "Surely the amount that's being taken per
    minute doesn't matter. It's just the instantaneous like chip load ... I don't think that's a good
    metric." Torque, which stalls the spindle, goes with the wood sheared per turn: chip load times the depth
    and width the bit is buried. Judge every move by that, at its own spindle speed.
  - **When building:** no rough level may leave wood that a lower level meets at full depth, and give deep
    outlines room for the chips (a slot about 1.5 bits wide, or a trochoid). The compression bit packs
    chips down into a one-bit slot. README "Feed by load".
- **2026-12-06, the 1.0 corn bit (T5) snapped:** Kai: "I got onto the T5 part of the front side, and the 1mm
  bit has snapped. Note down that it's snapped, and also come up with an alternative." It broke drilling the
  caps' two 1.0 holes (0.5 pecks at F150 into the carved face, where the mouth is on a slope: a 1 mm bit walks
  and snaps there). Until he has a new one:
  - **No T5.** `holes_nc.CORN` is 9 (the 2.0). It bores holes from 2.3 up, reaching 9.5.
  - **A hole under 2.3 gets a T2 spot** (30° V-bit, 0.8 deep) inside the star chart's T2 block, so it costs no
    swap, and Kai drills it by hand. The caps' continuation does this:
    `nc/caps_72/caps_BOTTOM_page_from_T3_no_T5.cnc`.
  - **When a new 1.0 arrives:** never drill it into a slope. Spot first, or bore only. Bore no deeper than about
    4 diameters without lifting to clear chips. A 1.0 is the fragile choice for "one corn bit"; the 2.0 does
    the same job with the same number of swaps for every hole 2.3 and up.
- **2026-12-10, the 0.8 that arrived is another corn cob - it is T4, not a new tool:** Kai ordered
  `0.8mm Carbide End Mill Engraving Milling Cutter, 1/8" Shank x 5.5mm` to cut module 1 gear gaps, and on
  opening it: "I think I might have accidentally ordered corn cob ones... I can't tell actually." Nothing on
  the listing or the bit settles it by feel, so take him at his word: corn cob. That makes it the bit the
  library already had at **T4**, so no new number - the listing title now sits in T4's `product-id` so a
  reorder is traceable. A separate T21 was briefly added and has been removed; T1-T20 never moved.
  - **The 0.8 corn is now on hand.** Until today his only small cutters were T9 (2.0) and T12 (3.0).
  - **It is the wrong shape for the job he bought it for.** A corn cob in a narrow aluminium slot packs its
    serrations and snaps. Never give it the full-width slot preset there - that is 0.056 mm a pass anyway.
    Use **Aluminium - adaptive: 12000 rpm, F260, 0.48 deep, 0.08 wide**, and ramp in.
  - **In wood, FR4 or plastic it is fine**, and for those it is a better PCB cutter than an end mill would
    have been. If module 1 gaps in aluminium prove unworkable at 0.08 of radial bite, the fix is to buy an
    actual 2-flute 0.8 end mill; nothing in the library changes but the flute count and the feeds.
  - Same day: **every corn size now carries an adaptive preset**, not just 1.5 and up. Slotting full width
    with a sub-1.5 corn bit is a few hundredths a pass and packs the serrations; a narrow bite is what keeps
    a small one alive. Six presets added, none changed.
- **2026-12-06, the spindle halted again, at 3% with T3 in:** T3, the 90° chamfer bit, has only 1.54 mm of
  cutting edge; above that is a plain 3.175 shank. The caps' rest pass ran rows along the parts' edges before
  the outline was cut, up to 3.5 mm deeper than the flutes, so the shank rubbed the oak and stalled the
  spindle. **The height-map simulator can't see this:** its cone kernel "cuts" any wood inside the bit's
  circle at any height, as if the flutes were endless. Kai asked: "What's the difference between the V bit
  and the chamfer bit? I thought they were the same." T2 is a 30° V-bit with about 5.4 mm of cone; T3 is the
  90° chamfer with 1.54. Rules:
  - **Never put a cone bit deeper than its flute length into wood.** Check every T3 and T2 move against the wood
    in its circle (plus 0.3), and lift before any move that would climb into a wall. The caps' fix was
    `nc/caps_72/caps_BOTTOM_page_from_rest_no_rub.cnc`, and the check is a post-pass to build into
    `ocl_finish.cone_rest` and `holes_nc.analyse`.
  - **Run rest passes inside the part only,** never along an edge whose outline is still uncut.
- **2026-12-06, it crashed again on the no-rub file:** Kai: "It just crashed again. Can you be a lot more
  careful? ... I was literally running the no rub version of it, and it just plowed um, into it." The file
  was clean against the model with a perfect zero. But its raised T3 rows ran within 0.3 mm of the uncut
  frame wall, 7 mm tall. Shifting the zero 0.5 mm in X or Y put the shank into that wall at 7-10 mm deep
  (425 points). A hand-set zero is never that exact, least of all after a re-zero. Rules:
  - **Before sending any file, simulate it with the zero off by ±0.5 in X and Y and −0.5 in Z** (scratch tool:
    `scratchpad/caps/audit_off.py`; make it a block1 utility). Send it only if the only issues left are rapid
    grazes of 0.1 or less.
  - **No cone bit within 1 mm of a wall taller than its flutes.** Drop the pass instead; on the caps it was a
    cosmetic rest pass.
  - **After two failures on one part, cut the program down to what has to be done:** the caps went to T2 and
    the outline only, `nc/caps_72/caps_BOTTOM_page_T2_and_outline_only.cnc`.
- **2026-12-09, flat parts, fewer small bits:** Kai, of the eye's oak motor plate: "it being flat is like very
  important for that piece of it. So make sure that you're like facing both sides"; "minimizing the amount of
  the smaller end mills that are used, since they snap quite easily. And if you are using smaller end mills, be
  very conservative, like the corn mills"; of the 1/8 bit: "there's probably enough clearance in that, since
  we're bolting from both sides, to just kind of keep that for a lot of holes". Rules:
  - **Face both sides of any two-sided part**, 0.5 at least, before anything else on each side. Then cut every
    flat floor at its exact height from that faced reference. Keep the roughing levels where they were: shifting
    them to start at the facing left a 1.5 mm sliver on a mating face.
  - **Holes of 3.4 or more: T20 on a helix** (0.3 a turn, F300), through holes half from each side meeting 1 mm
    past the middle. No corn bit for them.
  - **Centre marks for hand-drilled holes: T2** (30° V-bit, 1.5 deep), not T3. T3's 90° cone and short flute
    catch any wall within about 1.5 mm, such as a register lip beside a pilot.
  - **Corn bits only where nothing else can do it, at half feed** (T9: F400, 0.3 a turn, 0.4 a lap).
  - Built in `hardware/cnc/eye_back/eye_back_nc.py`; README there, "Fewer small bits, both sides faced".
- **2026-12-09, thinnest footprint for manual nesting:** Kai, of the wing blades: "create the thinnest strip you can
  possibly make it with the toolpaths, because I've got a big plate and I'm like manually nesting things." When he is
  nesting by hand on a big plate:
  - build each part as its own program on the smallest rectangle that holds its toolpaths;
  - turn the part to its thinnest angle;
  - hold by tape only;
  - keep the cuts about 0.5 inside the rectangle on every side (`wing_blades/blades_nc.py --thin`);
  - state the footprint, which end the part is at, and where XY0 is, so he can place the rectangle.
- **2026-12-09, Y is the long axis:** Kai, flipping the wing cam plate stock: "make that so that the y, like flip it by
  90 degrees. The y-axis is the long axis now, and assume that from now on. That was kind of an exception before." Lay
  every new stock out with its long side along Y (X the short side) unless he says otherwise, and say so on the
  program's first line (`blades_nc.py --along-y`; `cams_nc.py --sheet X Y` with Y the longer).
- **2026-12-09, only what's final:** of spare plates, "Only build things into the cam that you're sure are kind of
  finalized ... don't do anything that you're not 100% sure about." Before nesting a part onto stock, confirm with the
  design session that its geometry is final; hold anything that isn't confirmed, and say which.
- **2026-12-09, pack into a corner:** "clump the parts close together ... so there's less waste." On a small plate, put
  the parts tight in the front-left corner, so the spare is one piece (`cams_nc.py --corner`). State where the cuts
  stop, and clamp only on the spare.
- **2026-12-04, to do (noted, not built yet):**
  - **Moves and flips by arithmetic.** "if there's something like an origin move or a flip move ... you can just
    add numbers to all of the G code numbers." A new origin or a turn (like a page or end over end) is a
    transform of the existing X/Y/Z words (offset, mirror, and arc I/J with a G2/G3 swap on a mirror). Don't
    regenerate for it; re-run only the checks.
  - **Zigzag clearing.** "It will go do one pass, like one line, go up, and then go straight back down. When it
    could just be going backwards and forwards." Raster and clearing rows should link end to end at depth
    when the step between them is in cleared or thin wood, not lift between rows. The 3D finish now orders
    rows nearest end first and relinks low (2026-12-06, above); ring_nc's roughing and clearing still lift.
  - **Links at local clearance** (`holes_nc.relink`): in use since 2026-12-06 on the front's bottom, where with
    the new pass order it saved 4.5 m of Z travel. Not yet wired into by_part_nc, small_blank or front_offcut.
  - **Too short to reach:** when a feature is deeper than the bit's reach, cut clearance round it
    automatically for the collet (needs the collet nut's diameter).
  - **Deterministic and fast:** a single command (blank, parts, turn type in; checked programs out) with no AI
    in the loop, and the height-map simulator compiled (numba) or on the GPU.
- **2026-12-04, small steps only at cut-out:** "the only time that I want small step downs is when you're
  contouring and you're getting close to cutting the part out on the two-sided setup." Use big step-downs
  everywhere else. On the final outline contour, as it nears the skin where the two sides meet, step down
  in small increments (about 1 mm) so the part doesn't tear or shift as it comes free.
- **2026-12-04, resuming:** "if I stop it at a certain point, being able to continue at a certain
  percentage of the way through, or edit toolpaths that are only from a certain percentage through,
  knowing what's already been cut." Use the resume utility in mill_block1 (`resume_at.py`): give it the
  program and the stop % or line. It simulates what was cut and writes a continuation from the last safe
  lift, with the tool block and safe entries, and air passes dropped.
- **2026-12-04, ball nose for what the flat bit can't reach:** "for 3D carving, so we're using the chamfer bit
  for like thin carving, but just use the bull nose bit instead for things that you can't really get with
  a flat end mill." The rest pass after the flat finish uses T14, the tapered ball nose (R0.5, 15 mm
  flute, 4.15 deg per side; OCL `BallConeCutter`), in rows about 0.3 apart. Keep T3, the 90 deg chamfer,
  for countersinks.
- **2026-12-04, tabs:** "add tabs". Hold parts with tabs rather than tape: 2.5 mm thick, 3 mm wide, 3-6 per part.
  Put each one at the part's own wall top where it meets the back, never at a fixed height: a tab above
  a lower back or below a sloped rim bridges to nothing. On the top side, hold every tool centre over a
  tab above it. On the bottom side, hold tool centres outside the part below it.
- **2026-12-04, travel:** after a soft-limit stop, "add like checks to make sure that it won't go out
  of [travel]". Every move stays over the block plus the facing's margin (`holes_nc.write_program`).
- **2026-12-04, tight blanks:** "just have the room of one bit around, contouring around it". The ring is
  one bit wide, the L bracket is the anchor, and nothing is clamped on the side the cut runs off.

## House rules for any job (read before writing G-code)

- `carvera-z1/docs/toolpath-strategy.md` (in this skill) has the house rules:
  - one feature at a time;
  - contours round outlines, adaptive only for open areas;
  - the freeing cut last, over all parts;
  - stay over the block.
- `carvera-z1/docs/feeds-and-speeds.md` has the numbers.
- The machine is the Carvera Z1: 1200 mm/min ceiling, 1/8" collet, no probe, bits stick out 20 mm (17 usable).
- The working pipeline it should plug into is `~/Documents/SideProjects/Gizmo/hardware/cnc/block1/`.
  It already has its own contours (`ring_nc.py`), safety pecks (`holes_nc.analyse`/`make_safe`) and a
  height-map simulator (`nc_sim.py`). Write every program through `holes_nc.write_program()`, which runs
  the travel check. Simulate the whole run in order with both faces combined before handing files over.
