# The green moon's bites, and what "a bit thicker" could mean

2026-11-26. Kai: "maybe make the pocket a little bit thicker for the suns and
moons and stuff. And smooth it. Like the green moon is smooth. It's not got any
like bites taken out of it. So smooth the green moon." The plate is now wood.
Tool: [`../tools/crest_layout.py`](../tools/crest_layout.py) and
`crest_geom.py`. Backups of everything changed sit beside the originals as
`*.before-smooth`.

## 1. What the bites were

The real stone (photo 6 in the eye project's `claude_code/stones/photos/`)
has a smooth outer edge. The traced outline of it does not: the outer (right,
as photographed) edge scallops, and the top horn has a spike with a dent each
side. The white moon and the star do not have this.

Measured as how far the outline sags below a 4 mm chord laid along its convex
edge (negative is a dent):

| stone | worst dent | samples with a dent over 0.1 mm |
|---|---|---|
| green moon | **-0.41 mm** | 91 of 819 |
| white moon | +0.02 | 0 of 846 |
| star | +0.04 | 0 of 369 |

The green moon's dents, as photographed (x right, y up, from the stone's
centre), by how far a smooth edge has to be filled to bridge them:

| where | fill needed | long |
|---|---|---|
| right edge, mid height (8.7, -0.5) — the big one in the layout picture | 0.65 | 4.1 |
| top horn, top edge, either side of a spike at (-4.9, 14.3): (-2.5, 13.5) and (-6.8, 13.8) | 0.55, 0.49 | 3.7, 2.8 |
| (1.5, 11.4) | 0.37 | 2.8 |
| right edge, lower (7.3, -7.5) and upper (5.0, 8.7), (8.3, 3.3) | 0.26, 0.24, 0.24 | 4.9, 2.8, 1.4 |

**Cause: the trace.** Not the resampling (240 points 0.34 mm apart, then 360;
the chord sag is under 0.01), not the rotation (rigid), not the pocket (it
offsets what it is given). The stone is clear and translucent, and in the photo
its right rim is pink where the red velvet shows through; `trace.py` finds the
stone as "not velvet" (`G+B > 6` for that shot), so the mask edge follows the
colour, not the stone. That is my reading of the photo and of `trace.py`, not
something I could test. What the layout tool did about it was `close=1.2`, a
rolling disc of 1.2 mm radius. A dent 4 to 5 mm wide and 0.5 deep has a
concave radius near 7 mm, so a 1.2 mm disc fills 0.06 of it and leaves the rest.

## 2. What changed

`crest_geom.smooth_outward(outline, width)`, used in `crest_layout.py` through a
per-stone width, `SMOOTH`: **star 0, white moon 0, green moon 4 mm.**

Each sample of the outline may move only straight out along its own normal. A
pass low-passes the curve (gain 0.37 at 8 mm wavelength, 0.94 at 16 mm, a
fourth-power fall-off, which unlike a Gaussian does not shrink big curves) and
sets each sample to how far out the result stands on its normal, or back to
zero if it went inside. So it can only add, the crests stay exactly where they
were, and the fixed point is a smooth curve resting on the crests and bridging
the dents. Two limits keep it to what was asked:

- Fill is faded out for anything more than 0.6 to 1.0 mm inside the outline's
  convex hull. A dent in an edge that is meant to be convex is shallow against
  the hull; the crescent's mouth and the star's valleys are not, and stay.
- No sample goes more than 0.15 mm past the hull, so a bridge cannot ring out
  past a tip and swell the stone.

**Why 4 mm.** The dents are 1.4 to 5 mm across. The only concave things on a
crescent that are meant to be there are its mouth (radius about 23 mm) and the
necks of its horns; nothing real is narrower than about 10 mm. 4 mm bridges all
of the dents above and leaves the mouth alone (checked: the inner edge moves
0.35 mm at most, at the two horn necks). Tried at 1, 2, 3, 4, 6 and 8: from 2
to 6 no dent is left and the outlines differ from each other by 0.3 mm at most;
at 1 a 0.10 dent is left; at 8 the filter starts to see the horns and puts in
dents of its own (0.25). 4 is the middle of the window that works.

**The horns.** Their tips are convex, so they are never moved inward, and the
overall size grows by at most the 0.15 mm slack at the extremes (17.90 x 30.96
becomes 18.07 x 31.01). The small point at the top of the upper horn is the
stone's own traced tip and is still there; removing a spike means taking
material away, which is the one thing the step must not do.

**Only the green moon moves.** The star's and the white moon's pockets and
stones, the plate outline and every placement are identical, number for
number, to before. The pocket never moves inward by more than 0.07 mm anywhere
(that is the n=360 resampling and 0.05 mm raster, the same noise the old
pipeline had); it moves out by up to 0.64.

**The stone drawn in the picture and written to the JSON as `stone` is the
smoothed outline for the green moon** (it is only a picture; it is 0.65 mm
outside the unsmoothed stone at most, 10.8 mm² or 3.5% more area). The unsmoothed,
placed trace is now also in the JSON as `trace` for every part, and
`smooth_mm` records the width used, so a later builder can check against it.

## 3. Before and after (defaults: depth 0.35, gap 0.6, wall 1.5, rim 3.0, land 0.9)

| | before | after |
|---|---|---|
| star pocket, deep | 38.55 x 36.85, 3.57 | same |
| green moon pocket, deep | 19.20 x 32.20, 2.68 | 19.35 x 32.25, 2.68 |
| white moon pocket, deep | 31.05 x 24.14, 2.03 | same |
| 1/8 in cutter: stone clearance left, star / green / white | 0.71 / 0.39 / 0.50 | 0.71 / **0.45** / 0.50 |
| the raw trace's clearance to the pocket, star / green / white | 0.68 / 0.51 / 0.46 | 0.68 / 0.52 / 0.46 |
| the same, in what the cutter leaves | 0.68 / 0.39 / 0.46 | 0.68 / 0.43 / 0.46 |
| outer-edge dents in the green pocket (worst, count) | -0.45, 15 | +0.03, 0 |
| land between pockets, green / white to the star | 1.51 / 1.55 | 1.54 / 1.55 |
| land at the screws, green / white (to a counterbore) | 2.66 / 0.95 | 2.60 / 0.95 |
| floor left under the star | 1.48 | 1.48 |
| plate | 81.5 across, 3543 mm² | same |

Two things the old numbers hid. The pocket clears the **raw trace** by 0.46 to
0.52 for the moons, not the 0.6 gap: the 360-point resample and the raster
shave the tips by about 0.1. The README's "0.5 mm or more all round" is for the
closed stone, not the trace. I did not touch that (it would move the white
moon and star by 0.1); the smoothing does not make it worse. And a 1/8 in
cutter cannot reach the green moon's horn tips either way, which is what the
0.39 / 0.45 is.

## 4. "A little bit thicker": three readings, with numbers

This is Kai's to pick. All rows have the smoothing in. Wide-plate rows come
from the exploration dials (`CREST_SLIDE=1 CREST_CY_MAX=70 CREST_CHEEK_R=80
CREST_TURN=60`), which let a moon be slid out past a screw; with the defaults
the tool finds no layout for them and stops.

Lands are metal between outlines. A wall is only as tall as the shallower
pocket beside it. The floor under the star is 5.05 minus its depth, from the
frame's cavity roof at z 11.95 (README); that holds for the aluminium frame,
not for a wood plate of some other thickness, where it is thickness minus
depth. Floors under the moons, from the README's 3.2 and 5.7: white 5.23 minus
depth, green 8.38 minus depth.

| reading | depth star / green / white | between pockets | white moon to screw | green moon to screw | floor: star / white / green | plate across |
|---|---|---|---|---|---|---|
| today | 3.57 / 2.68 / 2.03 | 1.5 | 0.95 | 2.60 | 1.48 / 3.20 / 5.70 | 81.5 |
| **(a)** depth 0.45 | 4.59 / 3.44 / 2.61 | 1.5 | 0.95 | 2.60 | **0.46** / 2.62 / 4.94 | 81.5 |
| (a) depth 0.5 | 5.10 / 3.83 / 2.90 | 1.5 | 0.95 | 2.60 | **-0.05, through the roof** / 2.33 / 4.55 | 81.5 |
| **(b)** gap 0.8, lands kept | pockets 0.4 bigger each way, depths as today | 1.5 / 2.05 | 0.96 | 2.05 | 1.48 / 3.20 / 5.70 | **102.1** (white moon slid out past its screws) |
| (b) gap 0.8, plate kept | as above | 1.5 | **0.49** | 2.05 | same | 82.9 |
| **(c)** rim 4.5 | as today | 1.5 | 0.95 | 2.60 | same | 84.5 |
| (c) wall 2.0 | as today | 2.0 | 0.91 | 2.27 | same | 101.3 |
| (c) wall 2.5 | as today | 2.5 | 0.92 | 2.09 | same | 101.7 |
| (c) land 1.5 | as today | 1.5 | 1.5 | 2.6 | same | 101.3 |
| (c) land 2.5 | as today | 2.0 to 2.2 | 2.6 | 2.6 | same | 103.9 |
| (c) wall 2.5, land 2.5, rim 4.5 | as today | 2.6 to 2.9 | 2.56 | 3.06 | same | 107.7 |

What this says:

- **Deeper pockets run out of material first under the star.** 0.45 leaves
  0.46 mm; 0.5 cuts through into the cavity. 0.40 leaves 1.0, so 0.35 to 0.40 is as
  far as the star can go in this frame. The moons can take 0.45 to 0.5. Deeper also
  makes every wall taller without making it wider.
- **More gap does not fit.** 0.2 mm more all round is enough to push the white
  moon off the screws. To keep the 81.5 mm plate the screw land has to fall
  from 0.95 to 0.49.
- **More wall or land does not fit either.** The layout has no slack: the
  moons are cupped round the star with 1.5 mm between, and the white one
  squeezes between two counterbores. Asking for anything over about 0.95 at the
  screws or 1.5 between pockets sends it out past the screws, and the plate
  goes from 81.5 to about 102 mm, with the white moon about 11 mm further out and
  the plate standing 14 mm past the frame. Only the rim widens the plate smoothly
  (about 2 mm per extra mm).

### In wood, with the grain across

Today's 0.95 mm land (white moon to each of two counterbores) and 1.5 mm wall
(between pockets) are 2.0 mm tall at the white moon, 2.7 at the green. In wood that is
a sliver, not a wall. Across the grain it is a row of fibre ends a millimetre
long, held at its ends and tapped by a 3.2 mm cutter's side load, then loaded
again by a screw head. Expect the 0.95 to fuzz, chip or crush when it is cut
or the first time the screws are done up, and the 1.5 to be fragile. The usual
hand-rule for a hardwood wall that has to stay is 2.5 to 3 mm wide at 2 mm
tall, and 1.5 only if it is low and has something behind it. I have not tested
that on Kai's wood; a test cut of the white moon's corner is the way to know.

What opens the white moon's land to 2.5 mm or more:

1. **Move the moons outside the screws** (what the tool finds): 104 mm wide,
   the moons at |y| 19 to 49, each 2.6 mm clear of its screws, 3 mm of
   rim. Costs 22 mm of width and a much more cushion-shaped plate.
2. **Move the two upper-side screws.** The moon is 31 mm long and the
   counterbores are 33 apart with a radius of 2.6, so 27.8 clear between them:
   the moon only fits because its horns point in. About 5 mm more between
   the screws, or the screws further out in y, gives the land. It is the eye's
   screws, so it is the eye project's call.
3. **Take the screw heads off the front.** If the shell screws go in from the
   back (or the wood plate is a separate overlay that does not need access
   holes), the counterbore constraint goes and the 1.5 between pockets is the
   only thin land left. This is the only way to keep 81.5 mm.
4. A smaller counterbore does not do it: 2.6 down to 2.1 buys 0.5.

## 5. Left for Kai

- Which reading of "thicker": deeper, looser, or more wood around. (a) is
  cheap but limited by the star; (b) and (c) cost plate width or the screw
  layout, and the screws are the eye project's.
- Wood species and grain direction, and whether the plate is its own wood part
  (its thickness sets every floor) or the frame with a wood face.
- Whether to accept the green moon's stone being drawn 0.1 mm fatter, and
  its horn necks 0.3 mm fuller; and the little point on the upper horn.
- Not done and not verified: nothing was opened in Fusion; the Fusion builder
  has not been re-run on the new JSON; the floors under the moons come from the
  README's rounded numbers, not a measurement; the wide-plate rows come from a
  coarse search (0.5 mm in height, 2.5 degrees in turn), so they are
  feasibility, not optima.

## 6. Horns, and the star's size (2026-11-26, after the v12 print)

Kai's verdict on the eye project's printed pockets:

- **Green moon:** "needs smoothing out ... needs to be completely pointy as well"; "the green is smooth, not bumpy".
- **Star:** sat on its pocket instead of in it.

Two dials were added for this. Both default to no change, so `crest_layout.json` is exactly what it was. The second test plate, [`../../test_plate/`](../../test_plate/README.md), tries them.

- **`HORN`** (per stone, `CREST_HORN_MOON_GREEN`; `crest_geom.extend_horns`) draws each horn tip out that far along its horn. The pull is strongest at the tip and fades to nothing 4 mm of edge either side, so the horn gets longer and narrower and the outline only grows.
  - **Where the tips are.** They are the two ends of the convex hull's edge across the crescent's mouth, the edge the outline sags furthest behind (`mouth_ends`).
  - **What failed first.** The first try took the two ends of the longest chord. On this blunt-horned trace that lands on the spike on the outer edge and on the lower outer edge, nowhere near the horn tips.
  - **The test plate's setting** is 1.0 mm, on top of the 4 mm smoothing.
- **`STAR_SCALE`** (`CREST_STAR_SCALE`) scales the star's trace before anything else happens.
  - **Why it is needed.** The trace was scaled so the star stood 35.0 mm tall: Kai's "tip to opposite flat" calipers, taken as the full height. The printed pocket shows the stone is about 10% bigger. Read as tip to the opposite valley, the same calipers give 1.09×.
  - **What it costs.** At 1.10× the moons no longer fit between the four shell screws (the search stops with "no height suits both moons"). The plate is 84.5 mm across with the screws ignored (`CREST_SCREW_LAND=-50`), and about 101 mm with the moons slid out past them.
  - **The evidence** is written out in the test plate's README.

**Settled 2026-11-27**, from the second test plate. The star went into the smallest ring, 1.07×, and Kai found the plaque's moons best. The defaults are now `STAR_SCALE` 1.07 and `HORN` 1.0 on the green moon. The cost above was paid by moving the screws rather than widening the plate: six in new places, `SCREW_LAND` 1.5 mm of wood, and a plate 84.1 mm across (master README, "The screws").

## Running it

`python -I software/utilities/crest_layout.py <traces.json> ref/eye_front_frame_v63.mesh.json crest_layout.json crest-layout.png`

One-off runs without editing the file:

- **Design dials:** `CREST_GAP`, `CREST_DEPTH_F`, `CREST_WALL`, `CREST_SCREW_LAND`, `CREST_RIM`, `CREST_SMOOTH_MOON_GREEN` (0 turns it off and reproduces the old JSON exactly), `CREST_STAR_SCALE` and `CREST_HORN_MOON_GREEN`.
- **For exploring:** `CREST_SLIDE`, `CREST_CY_MAX`, `CREST_TURN`, `CREST_CHEEK_R`.

The defaults are the design.
