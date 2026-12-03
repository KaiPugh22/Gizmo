# How to lay out a job's toolpaths - Carvera Z1

The house rules for any job on this machine, in Fusion or written by hand.
They come from Kai watching block 1's top side run in oak on 2026-12-03,
after it started fast and then slowed to small passes scattered over the
block. The worked example is `mechanical/master/mill_block1/` (its README,
"Part by part", and `ring_nc.py`).

## Kai's words

> "it's using adaptive clearing too much. It needs to do one part at a time
> to reduce travel time because it's moving all over, doing very small passes
> on things, opposed to just doing a few passes in the same place. There needs
> to be more use of like contouring rather than like adaptive clearing around
> an outline. Why would you do that when you can just like contour it?
> Especially for finishing pass."

> "when you're doing roughing stuff, do it part by part", but not the last
> cut, the one that goes all the way through.

> "ideally like a feature would be done one at a time."

## The rules

1. **One feature at a time.** Rough a feature (a part, a pocket, a hole
   group) completely, then finish it, before the cutter moves on. Don't run
   one operation across the whole block and then the next. On the Z1 every
   hop costs: rapids are capped at the same 1200 mm/min as cutting, plus a
   lift and a drop each time. Order the features by nearest neighbour.
2. **Exception: the cut that frees the parts.** Run it last, level by level
   across all the parts, so nothing comes loose until the final level. Keep
   it a slot round each part. Leave the rest of the ring as a thin web, so
   the waste stays one piece with the frame and nothing else comes loose.
3. **Contour round outlines, don't adapt.** A channel round a part, or the
   wall of a pocket, is a few offset contours per level. The first one is a
   full slot, within the slot preset's depth. The ones beside it take a fixed
   side step at the adaptive feed. Ramp in along the contour and climb-mill.
4. **Finish with contours.** Run one full contour at each finishing depth,
   with each step at least 5 mm for the compression bit. Add extra passes
   only along stretches where the outline moves with depth (chamfers, rounds,
   curves), finer on the show faces. Don't run a 3D contour over every wall.
5. **Adaptive is for open areas.** Use it for faces and wide pockets with
   wood on many sides. There, full-depth adaptive at the library's wood
   presets is still right. See `feeds-and-speeds.md`.
6. **Few long moves over many tiny ones.** Fusion's 3D passes post moves of
   0.07 to 0.3 mm, and the controller runs those well under their programmed
   feed. Prefer paths of a millimetre or so per move. Times worked out at
   programmed feed flatter tiny-segment paths.

## Doing it in Fusion

Fusion orders a setup's operations one after another across every body, so
"one feature at a time" means one of these:

- one set of operations per part, each limited to that part (its own
  boundary or model selection), placed in feature order;
- or post the operations and regroup their posted moves by part, cutting at
  the retracts (`ring_nc.py`'s `chunks()` does this). Any piece that crosses
  between parts goes after the roughing of every part it touches.

## Checks that caught real problems

These all came up in block 1. Check each one when changing a job's order or
its contours:

- **Keep the footprint later passes expect.** Fusion's inside passes counted
  on the 7.3 mm band its ring had cleared. With a narrower ring, some of their
  moves would have cut 11 mm deep at full feed.
- **Clear hollows inside a part's outline as well**, not just the ring round
  it. Otherwise the inside passes meet the full depth.
- **Look for loose waste.** Rings round neighbouring parts can enclose an
  island that comes free with them.
- **Measure how much wood the bit meets before every move** in a height-map
  simulation. Look at the depth, and at how much of the bit's width is in
  wood: a deep cut that only takes a wall's last 0.3 is fine, a deep slot
  isn't.
