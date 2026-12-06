# Engravings

**Design A, the bold one, is chosen for everything** (Kai, 2026-11-27: "Bold (A)").

- **Arms and hub covers:** exported as outlines for the CAD in `design_A.json`. **Since 2026-11-29 they are cut in the Fusion master**, on the four arms and the two hub covers. The counts and depths are in the next section.
- **Headband cover plates: next.** The covers have since been rebuilt (8.3 thick, an L section, countersunk bolts, a lead groove and a fabric kerf: see `../headband/README.md`, *What changed on 2026-11-27 and 28*). The plate maps here are **still drawn on the old covers**, `depthmaps.py` still draws the old plates, and they are not exported. The engraving on them has not been started.

## In the Fusion master

Design A is cut into the front faces of the four arms and the two hub covers in the crown master document. It was built on 2026-11-29, in the seventh pass. **That document has not been saved.** It holds passes five, six and seven, unsaved, on top of version 7. The record is `../master/docs/pass7/BUILT.md`.

- **Arms:** 0.45 deep on the front face, read from `design_A.json`. An outline with an odd nesting count is an island of uncut metal, so it is not cut. Cut volume is what the build logged.

  | arm | suit | outlines | islands (not cut) | cut volume |
  |---|---|---|---|---|
  | straight R | swords | 7 | 2 | 13.7 mm³ |
  | straight L | cups | 10 | 5 | 17.1 mm³ |
  | diagonal R | wands | 18 | 9 | 25.7 mm³ |
  | diagonal L | pentacles | 47 | 27 | 41.4 mm³ |

- **Hub covers:** the crescent and star, 0.40 deep, cut after the chamfer. The chamfer is 1.50 on 6 edges. Each cover lost 19.2 mm³ to the cut. The build logged 3.851 cm³ for the stage.
- The switch is `ENGRAVING` in `fusion_master.py`: "A" is on, and "" goes back to the generated pattern.
- The pentacles arm takes longer than the MCP call's time-out. The call reports a time-out and the stage still finishes, so the log is what to read.
- **Not checked:** whether the master's sketch found exactly one profile per outline was not recorded in the build record. Nothing was machined.

Three scripts write every file here:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/depthmaps.py   # depth maps and sheets, about 25 s
    ~/.local/share/crown-cad/bin/python -I graphics/engravings/vectors.py     # design_A.json and design_A_check.png, about 2 min

- `depthmaps.py` draws both designs as depth maps and checks them.
- `vectors.py` turns design A into closed outlines and checks those.
- `contours.py` holds the 2D tools both of them use.

Arm and hub cover geometry are read from `../master/fusion_master.py` at run time, loaded headless with adsk stubbed.

## Depth maps: convention

- 16-bit greyscale PNG, **0.05 mm per pixel**, linear. White (65535) is untouched surface and everything outside the part. Black (0) is `black_means_depth_mm` below the surface: 0.5 mm on the arms, 1.5 mm on the hub covers (their chamfer is the deepest thing on them), 1.0 mm on the plates.
- `<name>_mask.png`: 255 is material; 0 is outside the part or a hole. `<name>.json` gives the scale, black depth, size, tool and checks.
- Groove depth follows the cutter. T2 is the 30° V with a 0.3 mm flat tip: width at the surface = 0.3 + 0.536 × depth. T14 is the R0.5 ball. Filled shapes are pockets with walls shaped like the cutter. The hub chamfer is a 45° ramp.
- Views:
  - Arms: the engraved face (+z) in the arm's own sketch frame, x right, y up, as `build_arm` draws it.
  - Hub covers: seen from the front of the crown, so `_R` has its outer edge on the left.
  - Plates: the outer face unrolled, seen from outside the head; the forehead end is on the right for `_R` and on the left for `_L`.
- Files ending `_fine` are design B; the rest are design A. `sheet.png` (depth) and `sheet_shaded.png` (hillshade) show every part at 7 px/mm, with A marked as chosen.

## Arm to suit

This pairing is the one on the sheet Kai chose from:

| arm | suit |
|---|---|
| straight L | cups |
| straight R | swords |
| diagonal L | pentacles |
| diagonal R | wands |

Straight is the front pair; diagonal is the pair that rises and sweeps back. The pairing is set in `ARM_SUIT`. Firmware ties a suit to an LED channel, not to a stone colour (`software/firmware/bc_eye/src/actuators.h`, `deck_map.h`). Which stone colour sits on which arm is still `fusion_master.py ARMS`'s guess.

## What is engraved

The suit figures follow STYLE.md's "how the points are drawn":

- **wands:** straight chords, with a ray leaving each point;
- **cups:** chords bowed inward, open points;
- **swords:** straight chords, spiked points;
- **pentacles:** a pentagram inside two rings, solid points.

They are abstract: no objects, nothing readable.

| family | A (bold), chosen | B (fine) |
|---|---|---|
| arms, T2 | 0.45 deep (0.54 wide). Suit figures in beads down the ray: the full figure where the ray is wide, a single-point mark where it narrows | 0.30 (0.46 wide): a ruled border 0.97 in from each edge and a row of single-point marks |
| hub covers | T14, 0.40 deep: a filled crescent with its horns toward the eye, and a filled four-point star in its mouth | T2, 0.50: a fan of five rays and a dot |
| cover plates (old plates) | T14, 0.40: a ruled chamfered frame, with filled four-point stars between the bolts | T2, 0.50: two ruled lines and a ray fan between the bolts |

Changes to A since the sheet Kai chose from:

- **Pentacles' solid points:** radius 0.32 → 0.26 (`PENT_DOT_R`). This leaves 0.15 of metal to the outer ring; it was 0.09, which is under the CAD's 0.12.
- **The bead spacing leaves no room for a centre line between figures**, on any arm (a line needs 0.8). The old description claimed one; none was ever drawn.

## Hub covers: the cover as built now

`hub_face()` replays `hub_cover_body()`'s own solid calls as point tests (`contours.install_recorder`) on a plane 0.3 under the front face, and traces the face from them.

**Measured (native x, y; R cover y > 0, L the mirror):**

- **Box:** x −19.7 to 3.7, outer edge |y| = 55.
- **Eye side:** the eye's nose (r 34.3) below x −0.5, then the flank at |y| 34.7.
- **Counterbore:** one visible, Ø6.5 at (−13.5, ±43.5). The `HUB_HIDDEN` bolt does not reach the face.
- **Cuts that reach the face:** the nose, the flank, and the visible bolt's hole and head. None of the others.
- **Front face:** native z −5.89.
- **Chamfer:** 1.5 (`HUB_CHAMFER`) on the top, bottom and outer edges. The depth map draws it there.

**Layout rules:**

- 1.5 from every edge, with the chamfer's inner edge counting as an edge;
- 1.5 from the counterbore;
- 0.05 of slack on each rule.

**One conflict, settled conservatively.** `_hub_chamfer()` chamfers the whole outer loop of the face, and the master README says "all round". `backlog.md` says the eye-side edge is square. `HUB_EYE_CHAMFERED = True` keeps the chamfer's width off the eye side as well, so the design is clear either way: 3.06 from the eye edges.

**Design A on it.** The proposal's proportions (crescent R 4.6 / 3.9, offset 1.1, star R 2.4 at 8.2) are scaled down until the rules hold:

- crescent R1 4.18, centre (−4.03, ±47.27);
- star R 2.18, centre (−4.03, ±39.82).

On the old layout the crescent's cut came within 1.7 of the top edge; the rule now needs 3.0 there, so the old layout fails.

**Design B** is the same fan at 0.82 scale, with its dot at (−6.36, ±44.5).

## Vector export (design A)

`design_A.json` holds the following:

- **`arms.<name>`**
  - `polys`: closed outlines in the ray's own (s, v), for a ray of `length` = s_ring − RING_END (42.5 straight, 64.5 diagonal), the frame `engraving_polygons(length)` returns. Each outline is a list of [s, v], with the first point not repeated.
  - `nesting[i]`: how many other outlines contain outline i. Odd means it is an island of uncut metal inside a cut. `parent[i]` is the outline it sits in.
  - `tool` T2, `depth` 0.45.
- **`hub_covers.hub_cover_R` / `_L`**
  - `polys`: outlines in the eye's native (x, y) on the front face; no holes.
  - `face`: the face outline.
  - `face_z` −5.89, `counterbore`, `chamfer` (size and edges), `layout`.
  - `tool` T14, `depth` 0.40.
- **`checks`**: everything below, per part.

**How the outlines are made.**

1. Each part's strokes come from `depthmaps.py` itself, in the part's own frame: the same placement and the same glyphs.
2. The distance to the strokes is computed on a 0.02 grid, with filled figures at 0 inside.
3. The outline is traced at what the cutter removes at the surface. For T2 at 0.45 that is 0.271 a side. For T14 at 0.40 the ball leaves 0.49; the outline uses 0.50, so that no slot is under 1.0 and every inside corner is R0.5 or more.
4. Two keep-outs are applied as limits on the same field: 0.7 to the ray's edge, and s from 9.5 to length − 4.0. Neither had to remove anything (clipped area 0).
5. The outline is simplified (Douglas–Peucker, 0.004).
6. Loops under 0.003 mm² are dropped. They are slivers of metal where two strokes almost meet, and they would sit closer than 0.12 to the cut around them. Arms, in order straight L, straight R, diagonal L, diagonal R: 0, 6, 6 and 8 slivers, each 0.0024 mm² or less.

**Left and right.** `build_arm` draws (s, v) at (x, sgn·v), so each arm is the mirror of its opposite. The export is in (s, v), and `depthmaps.py` draws the maps through the same formula, so each map shows exactly what the CAD will cut. A figure could still come out chirally different on one side only if it were lopsided about its own axis. `mirror_check` rasterises every glyph, full and single-point mark, against its own v → −v mirror: 0.0000 mm² differ. Every star's point faces +s, toward the stone (`outermost_point_toward_stone`).

**Results** (all pass; `checks` has every number):

| part | outlines (islands) | segments | nearest two outlines | to ray edge / face edge | s range |
|---|---|---|---|---|---|
| arm_straight_L, cups | 10 (5) | 571 | 0.54 | 0.81 | 9.60–33.41 |
| arm_straight_R, swords | 7 (2) | 378 | 0.58 | 0.79 | 9.58–33.36 |
| arm_diagonal_L, pentacles | 47 (27) | 1624 | 0.15 | 0.75 | 9.53–54.98 |
| arm_diagonal_R, wands | 18 (9) | 1120 | 0.54 | 0.81 | 10.10–55.61 |
| hub_cover_R | 2 | 254 | 2.75 | 1.55 (eye edge 3.06), counterbore 2.26 | |
| hub_cover_L | 2 | 235 | 2.75 | 1.55 (eye edge 3.06), counterbore 2.26 | |

Other checks:

- No self-crossings.
- On the hub covers, an R0.49 disc reaches every point of each outline, to within 0.006 on a 0.0025 grid (it shrinks with the grid).
- `engrave_check.py`'s own edge test, on its 200-point outline, gives the same edge figures.
- The CAD's ray edge is a fitted spline through 31 points. A chord-length cubic through those points sits up to 0.010 from the analytic edge over the engraved length. That is inside the 0.04 or more of slack on every arm.

**Rasterised back and compared with the depth map** (step 4). Each part's outlines are filled on the map's own pixels with the cutter's profile, taken from the distance inside the outline, and compared with the map's engraving:

| part | largest difference | where | away from ridges | footprint edges |
|---|---|---|---|---|
| arm_straight_L | 0.373 | (s 30.68, v 3.42) | 0.148 | within 0.05 |
| arm_straight_R | 0.445 | (13.03, 1.53) | 0.213 | within 0.05 |
| arm_diagonal_L | 0.445 | (52.28, 2.61) | 0.177 | within 0.05 |
| arm_diagonal_R | 0.450 | (52.86, 0.99) | 0.175 | within 0.05 |
| hub_cover_R | 0.094 | native (−1.18, 50.98) | 0.094 | within 0.05 |
| hub_cover_L | 0.102 | (−2.78, −51.76) | 0.102 | within 0.05 |

How to read the arm differences:

- **The largest ones are full depth (0.37 to 0.45), and every one is inside a figure.** Some are where two strokes overlap: the V-bit leaves a crest below the surface there, and an outline cannot carry a crest. Others are on the dropped slivers. Either way, the CAD's square-walled cut takes that metal away.
  - straight L: the cups figure at s 30.9;
  - straight R: the swords spikes against the chords;
  - diagonal L and R: the last full figure.
- **Away from those, the largest difference is 0.15 to 0.21, always on a V wall.** That is the depth map's own pixel: its lines are drawn one pixel wide, and 0.05 sideways on a 15° wall is 0.19 of depth.
- Off the walls (surface and floor) they agree to 0.000.
- The cut footprints match to one pixel everywhere.

On the hub covers the difference is entirely on the ball's steep wall at the outline, 0.1 at most.

`design_A_check.png` shows each part's depth map in grey with the exported outlines in red.

## Not checked, or assumed

- **The engraving is cut in the Fusion master, which is unsaved,** and nothing is machined. `BUILT.md` does not say whether Fusion found exactly one profile per outline: 47 on the pentacles arm, with islands nested three deep. The cut finished.
- **The cut is square-walled in CAD.** The V and ball walls, the crests between overlapping strokes, and the slivers exist only in the depth maps. CAM should follow the depth maps or the strokes, not V-carve the outlines; V-carving the outlines would cut the crests deeper.
- **The 0.12 between outlines is the CAD's rule, not a machining one.** The thinnest metal left on an arm is 0.15, between the pentacles' points and the outer ring.
- **Hub covers:** the T14 0.40 depth and the 3 mm of the chamfer's width plus clearance off the eye edge are untried in oak. The chamfer is 1.5 against T3's 1.54 reach. The corner of the exported `face` where the nose meets the bottom edge is cut short by about 0.02 (reference only).
- **Plates:** still on the old plates (54.4 and 34.0 × 23.4, bolt keep-out R4.5 assumed). **They are the next job.** The new covers are built, so they can be redrawn. They are 20.4 tall and 52.2 / 54.5 / 34.3 mm along the chord (keystone, `plate1`, `plate2`, from `../headband/docs/next-pass.md`). The face now carries the 6.4 countersinks, and low on it the 1.0 mm fabric kerf, which the old plates did not. Where the new plate map should avoid them has not been worked out.
- **The single-point marks on the arms are small**: the wands mark reads as a small fan. Judge them on the shaded sheet.

## Band covers: rays (proposal, 2026-12-01)

One of the design families proposed for the band covers after Kai asked for "proper detailed" engravings on them (2026-12-01). **Depth maps only. Nothing is in CAD and nothing is cut.** It is built only if Kai picks it.

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_rays.py   # about 8 s; --out DIR writes somewhere else

It writes `band_rays_<cover>.png`, `_mask.png` and `.json` for `keystone`, `plate1_R/L`, `plate2_R/L` and `plate1_short_R/L`, and `band_rays_preview.png`. The maps follow the convention above: black is 1.0 mm, as on the plates.

### The face

- Read from the cover STLs in `../headband/stl/` (the taller covers A of 2026-12-01), not rebuilt. The flat outer face is every triangle whose three corners lie within 0.003 of the swept face, 12.3 out from the skin line, with its normal within 8° of the band's. It is unrolled along the band: x = X0 − s, y = band z, where s is the arc length along that face from the forehead centre. The face is a vertical sweep, so the unroll is exact.
- What is left out of it: the R3 rolls on the top and the ends, the R1.5 round along the bottom, the countersinks and the kerf.
- **The canvas** is what is at least 0.8 from where a roll starts, 1.5 from a countersink's rim and 1.0 above the kerf's top (measured: z −5.70). The rim is 1.5 on every cover, not only where the leaning heads stand proud (plate1 and plate1_short), so all the suns come out the same size. On the keystone the canvas is also cut to its own mirror image, because the kerf runs out of one end only.
- Each countersink's rim measures R3.21 to R3.24 at the face, and all of them sit at z 0.00. So 1.5 off the rim reaches z −4.7, which is the canvas's bottom. **Nothing can pass under a bolt.** That decides the layout.
- **L is R mirrored.** Each L map is the R map flipped. The L STL's own face, put on the same grid, matches the flipped R face pixel for pixel, and the L maps are checked against the L STLs' own canvases.

### The design

- **Each bolt is a sun on the horizon.** The double rule runs 0.39 in from the canvas's edge, so it arches over every countersink (outer rule 0.70 deep, inner rule 0.35, 0.45 of wood between them, outer corners R2). The bolt's head is the sun's disc.
- **Rays fan out from each arch:** one every 7.5°, from 10° above the horizon on each side. Straight rays (0.12 deep at the root, 0.50 at 60 % of their length, 0.03 at the point) alternate with shorter wavy ones (0.30 deep, 0.22 amplitude). They stop 0.5 short of the inner rule, inside a circle round the sun (R12.5), and at the midline between two suns. Rays under 1.6 long are left out, because they read as stray marks.
- **The keystone's sun stands upright and its fan is symmetric.** It is drawn as the right half and mirrored.
- **On the side covers every ray bends toward the back**, 0.0005 rad a mm per degree of the bolt's θ: 0.024 at θ 48, 0.031 at θ 62, 0.050 at θ 100. The fan's circle also sits 2.5 toward the back. Laid out along the band, the rays stream away from the eye on both sides (the preview's strips).
- **Four-point stars fill the empty ground.** Each is two crossed V strokes, 0.50 deep at the centre and 0.02 at the points. The upright arm is 0.8 to 1.45 long and the cross arm is 0.8 of it. They are placed from a fixed seed, as large as fits with 0.5 of wood round each.
- **Where a neck is too narrow for both rules, the inner rule splits into panels** inside the one outer rule. This happens only at plate1_short's anchor end, over its rear bolt, where the canvas is 5.1 tall. Rays stay in the panel over their own sun, so that end panel holds a star.
- Only T2 is used. There is no fill and no T14, and every line is the V's own width at its depth.

### Checks (every number is in each `.json`; all pass)

| cover | size, mm | rays straight + wavy | stars | least land: between the rules / anywhere else | to roll / rim / kerf | grooves, length | time |
|---|---|---|---|---|---|---|---|
| keystone | 64.3 × 26.8 | 11 + 10 | 20 | 0.44 / 0.55 | 0.85 / 1.55 / 1.06 | 63, 416 mm | 1.3 min |
| plate1 R, L | 65.2 × 27.4 | 22 + 19 | 8 | 0.44 / 0.51 | 0.85 / 1.55 / 1.06 | 59, 472 mm | 1.3 min |
| plate2 R, L | 39.6 × 24.8 | 7 + 5 | 7 | 0.44 / 0.45 | 0.85 / 1.55 / 1.06 | 28, 262 mm | 0.7 min |
| plate1_short R, L | 56.1 × 26.2 | 15 + 10 | 6 | 0.44 / 0.50 | 0.85 / 1.55 / 1.06 | 40, 378 mm | 0.9 min |

- **Land** is measured from the strokes themselves. Every pair of points on different grooves less than 1.0 apart is checked: distance less both half-widths. The rule is 0.30. The map is also checked on its own pixels: the only wood a 0.3 disc cannot reach is in the 90° corners where a star's arms cross, 0.10 at most.
- **Margins** are each groove's edge to the face's limits, at every 0.05 mm along it, against 0.8 / 1.5 / 1.0. No cut pixel lies outside the canvas.
- **Groove against the tool:** each map against its own opening by the T2's shape. The largest difference is 0.11 to 0.12, which is pixel noise on a 75° wall (up to about 0.13). Nothing is over 0.15.
- **Depth:** 0.50 at most off the rules, 0.70 on the outer rule (the limits are 0.60 and 0.80).
- **Symmetry:** the keystone map equals its own mirror exactly. Each L map equals the R map flipped.
- A test with the rays at 4° apart, and another with the gap to the rule at −0.1, both fail the land checks, so the checks do catch a bad layout.
- **Time** is cut length at 1000 mm/min (the T2 hardwood preset), plus 3 mm down at 300 and up at 1200 per groove, plus travel at 1200 in nearest-groove order. Ramps and acceleration are not counted, so take it as a lower bound: perhaps twice that.

### Judged, not measured

- How it reads on oak or walnut at arm's length (the preview's strips are about that scale), and whether the wavy rays read as flames or as noise.
- 0.44 to 0.55 of wood between grooves is over the 0.30 rule, but untried in open-grained oak. Walnut is the safer wood for this.
- The face curves along its length (it follows the band), so the strokes have to be wrapped onto the curved face in CAM. A flat 2D V-carve of the map would cut the ends too shallow. With no probe, Z zero on a curved face needs care.
- In the crown the saddle replaces the keystone, so the keystone's map matters only on the plain band.

## Band covers: stars, without a border (chosen 2026-12-02)

Kai looked at the three proposals and said, on 2026-12-02: "I like the star one, but without any kind of border. I don't like the border look on any of them." This is that version. **Depth maps only. Nothing is in CAD and nothing is cut.**

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_stars.py                  # about 40 s; --out DIR writes somewhere else
    ~/.local/share/crown-gaze-venv/bin/python -I -B graphics/engravings/band_stars_sheet.py   # about 10 s; the sheet for Kai

`band_stars.py` writes `band_stars_<cover>.png`, `_mask.png` and `.json` for `keystone`, `plate1_R/L`, `plate2_R/L` and `plate1_short_R/L`, and `band_stars_preview.png` (every cover). Black is 1.0 mm, as on the plates. The mask is the flat outer face only: 0 on the rolls, the countersinks and the kerf. Each `.json` says where x = 0 is (as a θ) and what band z y = 0 is, so a map can be put back on the cover.

`band_stars_sheet.py` reads those maps and the cover STLs and changes neither. It writes `band_stars_borderless_sheet.png`: the four R covers hill-shaded on their own outlines at 12 px/mm, one line per cover with its size, deepest cut and least wood left, and the long band from the front of the crown at 9 px/mm. The drawing and the wood-left measure are imported from `band_covers_sheet.py`. The long groove near the bottom of every cover is the fabric kerf, which is part of the cover, not the engraving.

![stars without a border](band_stars_borderless_sheet.png)

![stars, every cover](band_stars_preview.png)

### What was removed

- **The border, all of it:** the beaded frame line round the canvas, its beads, and the planisphere ticks that arched over each bolt. Nothing now runs along the canvas's edge or arches round a bolt as a line or a row of dots. The stars simply stop where the clearance rules stop them.
- **Kept:** the constellations, the chain of fine chords between them, a four-point star over each bolt, plate1_short's asterism and the seeded small stars. The pentacles keep both their rings, because the rings are part of the pentacle symbol, not a border. Cups keep their open rings, swords their spikes, wands their rays and dots.
- **The framed version** is kept in `superseded/band_stars_with_frame.py`, with its maps, JSONs and preview in `superseded/stars_with_frame/` and this README as it was in `superseded/README_before_band_stars_borderless.md`. Its frame was a 0.50-deep line 0.65 in from the canvas's edge, with 0.75-deep beads about 2.4 apart, arched over every countersink, and seven 0.20-deep ticks over each arch.

### The idea

- **A star chart.** Small constellations built by the deck's rule (`graphics/cards/STYLE.md`): the rank sets how many points, the step comes from `software/crown/cards/deck.json` exactly as `graphics/cards/cards.py` reads it, and the suit sets how the points are drawn. They are joined into one chain by fine chords that stop short of each star, as the lines do on a printed star chart. Small stars of three depths, and a few V-carved four-point stars, fill the ground right out to the edge of the canvas. Wordless; no objects.
- **A four-point star over each bolt.** The bolts are the pivots the arms turn on. Each has a V-carved four-point star (R1.65, 0.45 deep) set as low as it fits above its countersink's clearance, and the chain passes through it.
- **The figures are bigger.** The frame took about 1.9 mm all round, so with it gone every figure reaches the largest size set for it, and cups 6 now fits at the forehead end of plate1 and plate1_short (the framed version had room only for cups 4 there).

| cover | constellations (points' radius) | the chain | small stars | groove | time |
|---|---|---|---|---|---|
| keystone | pentacles 5 (R4.2) and cups 3 (R2.4), each side | star over the bolt → pentacles → cups, mirrored: 4 chords | 52 | 284 mm | 1.7 min |
| plate1 R, L | swords 4 (R3.2), wands 7 (R4.2), cups 6 (R3.0) | swords → star → wands → star → cups: 4 chords | 52 | 169 mm | 1.6 min |
| plate2 R, L | pentacles 3 (R2.6), swords 5 (R3.6) | pentacles → star → swords: 2 chords | 29 | 123 mm | 0.9 min |
| plate1_short R, L | wands 7 (R4.2), cups 6 (R3.0); an asterism of three stars at the anchor end | asterism → star → wands → star → cups: 4 chords, and 2 inside the asterism | 42 | 142 mm | 1.4 min |

- **plate1_short now has a star over both bolts.** In the framed version the ticks took the room over the back bolt. Now its chain runs the whole cover, as plate1's does, starting from the asterism.
- **The asterism leans 30°.** Standing upright, its three stars made a column about 3 mm from the anchor end and parallel to it, which looked like a dotted line along the edge. Leaning, it reads as a small constellation.

### Why one cutter

**Only T2** (30° V, 0.3 flat) is used. Every line, dot and star is a T2 move. The Z1 has no probe, and the face is curved along its length, so every tool change means touching off Z again by hand on a curve. A 0.05 error moves a T2 groove's width by 0.03; it would move a T14 dimple at 0.2 deep from 0.80 across to 0.71 or 0.87. One cutter also means one pass with no change. T2 at 0.20 to 0.60 deep gives grooves 0.41 to 0.62 wide and dots 0.41 to 0.92 across, enough to tell line weights and star sizes apart.

| what | how | depth | width at the surface |
|---|---|---|---|
| constellation chords | line | 0.35 | 0.49 |
| cups' open points (ring R0.55), pentacles' two rings, wands' rays | line | 0.25 | 0.43 |
| pentacles' solid points | pocket R0.20 | 0.45 | 0.94 |
| swords' spikes, the four-point stars | V-carved to their own width | up to 0.35 / 0.45 | |
| chords between figures | line | 0.20 | 0.41 |
| small stars | plunges 0.20 / 0.40 / 0.60; pocket R0.15 at 0.60; a few V-carved four-point stars R0.95 | | 0.41 to 0.92 |
| a star over thin skin ("Skin", below) | pocket at 0.40, as wide at the surface as the star it stands for | 0.40 | 0.62 or 0.92 |

### The face and the canvas

- **The face is the STL's own flat triangles** (`../headband/stl/`, the taller covers A): those whose three corners all lie within 0.0005 of the swept face, 12.3 out from the skin line, measured along the skin line's normal as `headband._radial_w` does. x is arc length along the face itself, so the unroll is exact for this vertical sweep.
- **Fix 1: the face stops where the rolls really start.** The framed version took the face as everything less than 0.004 under the swept face. The first row of vertices on each R3 roll sits 0.135 past the tangent line and only 0.003 under (0.135² / 2R), so the face, and every clearance measured from it, reached about 0.15 into every roll, and cuts came as close as 0.70 to where a roll really starts, against the 0.8 rule. The face's own corners lie within 0.00045 of the swept face (the CAD's error) and the roll's first row is at 0.003, so 0.0005 falls between the two.
- **Clearances are exact distances,** from each pixel's centre to the face's outline, less half a pixel. The outline is the STL's own edges, sorted by what lies past each one: a roll, a sharp end, a countersink or the kerf. A separate check reads the STL again without the face ("Checks").
- **The canvas** is what is at least 0.8 from where a roll starts, 1.0 from a countersink's rim (1.5 at θ 48 and 62 on plate1 and plate1_short, where the leaning heads stand 0.27 to 0.41 proud) and 1.0 above the kerf's top (z −5.70). On the keystone it is also cut to its own mirror image. Every rim sits at z 0.00, R3.2, so nothing passes under a bolt.
- **The anchor ends of plate2 and plate1_short are not rolled in the STLs.** The face runs to a sharp end edge there, and the same 0.8 is kept to that edge. No cut comes within 2.69 of it anyway.
- **L is R mirrored.** Each L map is the R map flipped. The L STL's own face is read too, and every L check runs against it. The two faces differ by 48 to 206 pixels at their edges (the STLs' tessellation).

### Rendering

- The map is drawn from the strokes: at each pixel centre, the deepest that any stroke's T2 cuts there. Lines, plunges and pockets are exact.
- **A V-carve** (the four-point stars, the swords' spikes) is every T2 position inside its polygon whose cut stays inside it, capped at its depth. At each pixel that is the deepest of those positions within the tool's 0.15 flat, sampled at 720 points round the pixel plus the polygon's widest point. The framed version drew a V-carve as "distance to the outline ÷ tan 15°". That cuts the stars' points and the spikes' tips narrower and deeper than the T2's 0.3 flat can go, and the opening then shaved them back. Drawn properly the points stop where the tool no longer fits; the middle still reaches the full depth (0.45 for the four-point stars, 0.35 for the spikes).
- **Fix 2: nothing is shaved.** The framed version ran the whole map through the T2's opening on the 0.05 pixel grid. That puts the tool's centre only on pixel centres, so a plunge or line whose centre fell between them lost up to 0.13 of depth and its floor widened: the 0.20 stars came out as shallow as 0.086, the 0.40 as 0.28, the 0.60 as 0.47, and line floors wobbled. Now the land rule only adds depth (below), and the map is never opened.

### Constellations

- n points on a circle, the first at the top, joined by stepping k round (k from the deck: 3/1, 4/1, 5/2, 6/2, 7/3). Each figure stands upright, so it is symmetric about its own axis.
- **In wood:** cups' chords bow inward (control point at 0.55 of the chord's middle, as `graphics/cards/cards.py`) and stop at the open rings, so each ring's middle stays a clean disc of wood. Swords' spikes run out from each point, V-carved to a point. Pentacles' points are solid, on the inner ring, with the outer ring 1.09 out. Wands' rays leave each point with a dot 0.40 of wood beyond.
- **Fewer points rather than a clogged figure:** a figure keeps its points only if neighbouring marks stay 0.35 + 0.3 apart and, for a stepped star, R is at least 0.35 n. Otherwise it drops a point at a time, down to three. Without the frame no figure had to drop any.
- **The land rule closes acute points.** Where two chords meet at a star's point, the wood between them is under 0.35 wide for the first 1.3 mm (pentagram) to 1.8 mm (7/3 star), so that wood is cut away to the chords' depth ("Lands"). The points of the pentagram and the 7-point star come out solid, with the open middle kept.

### Layout

- A fitter places each figure where it has most room in a hand-set window (`SPECS`, unchanged from the framed version, as are the suits and the seeds), keeping 0.9 of wood to everything already placed and 0.5 from the canvas's edge, so no ring or spike sits hard against the edge. Then it sizes the figure up to its set largest radius.
- **The star over a bolt** goes at the lowest place over the bolt's centre (within 0.6 either side) that has as much room as that column offers, up to R1.7, less 0.05. On the keystone it sits on the centre line.
- Chords run between the two nearest points of neighbouring figures (a wands figure's dots, a swords figure's spike tips), and keep 0.5 of wood clear of every other cut. A chord is left out if something is in the way, if it would be shorter than 0.9, or if it would stop more than 3.2 from its point.
- Small stars are placed from a fixed seed with the cards' own xorshift32 (`graphics/cards/cards.py Rng`), about one per 14 mm² of canvas, at least 1.5 apart, 0.55 of wood clear of everything, and right out to the canvas's edge. The keystone's are placed on its left half and mirrored.

### Lands

The rule is 0.30 of wood between cuts at the surface; the maps are drawn to 0.35. After the strokes are drawn, any land narrower than 0.35 inside the canvas is cut away to the depth of the cuts beside it (never past the skin allowance), as far as the T2 reaches, and this is repeated until none is left. It only ever adds depth: the map becomes the deeper of itself and the T2's opening of the filled map. It cuts 0.9 to 1.7 mm² a cover, the acute points above.

### Skin

**At least 1.2 mm of wood is left under every cut.**

- **A skin map per cover, from its STL.** At each pixel: the outer face less the first surface below it that faces the head (the back, or the lead groove's roof), along the band's normal. This is how `band_covers_sheet.py` measures it, with one difference. The 2026-12-01 sheet counts only surfaces that face the head by more than 0.3, which misses the steep walls at the ends of the pockets in the back (they face it by 0.09 to 0.21). Here every surface that faces the head at all counts. Those walls all have 4 to 8 mm of wood over them, so the sheet's numbers stand, and `band_stars_sheet.py` measures both ways and shows the lower.
- **The lead groove** runs under the canvas from band z 3.9 to 8.7. The skin over it is 1.64 to 2.0 on plate1 and 1.65 to 2.0 on plate1_short (it changes along the band, because the groove's roof does not follow the face's curve), 1.86 on plate2 and 2.31 on the keystone. Elsewhere it is 3.4 or more.
- **The allowance:** a cut may go no deeper than the skin less 1.2, taking the thinnest skin under the pixel and its eight neighbours, and never past 0.60. That is 0.43 over the thinnest part of the groove on plate1 and 0.45 on plate1_short, 0.66 on plate2 (so 0.60 still rules) and 1.1 on the keystone.
- **How the design keeps it.** Every stroke is checked against the allowance under its own cut as it is added. A round star that lands where the skin is too thin for its depth is cut instead to the deepest of 0.20 / 0.40 / 0.60 that fits, as a small pocket just as wide at the surface, so it reads as the same size: a 0.60 plunge (0.62 across) becomes a 0.40 pocket R0.05, and a 0.60 pocket (0.92 across) becomes a 0.40 pocket R0.20. Two stars on plate1_short needed this. None on plate1 did, because no deep star happened to land over its thinnest skin. Any other stroke would be cut to the allowance, but none needed it: on plate1 and plate1_short no figure stroke is deeper than 0.40 (the wands' dots), the pentacles' 0.45 points are on the keystone and plate2 where the skin takes 0.60, and the bolt stars (0.45) sit where the skin is 1.80 or more. The land rule never cuts past the allowance.
- **Least wood left under a cut:** 1.71 on the keystone; 1.23 on plate1 (a 0.60 star over 1.83 of skin near the top of the groove); 1.265 on plate2 (a 0.60 star over 1.86); 1.30 on plate1_short (a wands chord 0.35 deep over 1.65). `band_stars_sheet.py` reads the same numbers off the maps independently, to 0.002.

### Checks (every number is in each `.json`; all pass)

| cover | nearest cut to the true roll start / a sharp end / a countersink rim / above the kerf (needed 0.8 / 0.8 / 1.0 or 1.5 / 1.0) | land under 0.25 / under 0.30 | map deeper than the T2 can cut it (allowed 0.03) | strokes short of their depth | deepest (limit 0.60) | least wood left (needed 1.2) | face tilt to the milling axis |
|---|---|---|---|---|---|---|---|
| keystone | 1.17 / – / 1.27 / 1.23 | 0 / 0.63 mm², patches of 2 px | 0.017 | 0 of 93 | 0.60 | 1.71 | 18.4° |
| plate1 R, L | 0.87 (L 0.86) / – / 1.65 and 1.66 (L 1.66 and 1.64) / 1.08 | 0 / 0.58 mm², 2 px | 0.018 | 0 of 99 | 0.60 | 1.23 | 13.7° |
| plate2 R, L | 0.87 (L 0.88) / 3.86 / 1.35 / 1.18 | 0 / 0.28 mm², 2 px | 0.019 | 0 of 50 | 0.60 | 1.265 | 6.7° |
| plate1_short R, L | 0.88 / 2.69 / 1.88 and 1.63 (L 1.63 and 1.88) / 1.43 | 0 / 0.53 mm², 2 px | 0.019 | 0 of 86 | 0.60 | 1.30 | 12.4° |

- **Canvas:** no cut pixel lies outside it, on R or on L.
- **The true roll start** is measured again from the STL, without the face mask. For each cut pixel: the distance to the nearest roll triangle that touches the face (one corner on the face, one more than 0.001 under it), less half a pixel. No pixel of the face lies on such a triangle, and no cut does. Run with the old 0.004 tolerance, 158 face pixels on plate1_short land on roll triangles and the check fails, so a tolerance cannot hide the roll again. The sharp anchor ends and the countersinks are checked the same way against their own triangles.
- **Lands** are measured on the map: a Euclidean disc rolled inside the uncut wood, the edge of each pixel half a pixel from its centre. Nothing is narrower than 0.25. What a 0.30 disc misses comes as patches of one or two pixels in the corners of lands, which is the grid, not the design: a patch of 3 pixels or fewer is not counted as a failure, anything bigger would be.
- **Strokes reach their depth.** Along every line every 0.025 mm, at every plunge, over every pocket's floor and at every V-carve's widest point, the map is within 0.01 of the stroke's own depth. Shaved as the framed version was, plate1_short has 69 strokes short by up to 0.11, and the check fails.
- **Nothing is deeper than the T2 can cut.** The map is compared with everything the T2 can cut of it with its centre anywhere on a 0.007 mm grid, not only on pixel centres: at each centre the deepest it can go without cutting past the map, then everything those cuts reach. A cut narrower than the tool at its depth, or a corner sharper than it can make, comes back shallower. The grid itself can lose 0.019, which is what the plunges show; anything over 0.03 fails. The framed version's way of drawing a V-carve fails it by 0.31.
- **Depth:** 0.60 at most, the limit. With no frame there is no separate frame limit.
- **Skin:** least wood left as above, and no canvas pixel is without a surface found under it. Without the skin rule, plate1_short leaves 1.16 and fails.
- **Symmetry:** the keystone map equals its own mirror exactly. Every figure's strokes equal their own mirror about the figure's axis, within 10⁻⁶ mm. Each L map is the R map flipped.
- **Tilt:** the face turns away from the milling axis d (`headband.cover_axes`) by up to 18.4° at the keystone's ends. A 0.60 groove across the band there comes out up to 0.03 wider at the surface, and the land beside it 0.03 narrower.

### Cut time

Strokes at 600 mm/min (the T2 hardwood preset is 1000; short strokes on a curved face will not reach it), each with a plunge at 300 from 1.0 over the surface, a retract at 1200 and 0.3 s for the machine to slow and start, and rapids at 1200 between strokes, nearest first. **About 1 to 2 minutes a cover:** 1.7 (keystone), 1.6 (plate1), 0.9 (plate2), 1.4 (plate1_short), most of it plunges and retracts for 50 to 100 strokes a cover. That is about half the framed version's time, which went mostly on the frame and its beads. No tool change is needed. If CAM rasters the map instead of following the strokes, at 0.05 stepover and 1000 mm/min over the box the cuts fill, it is about 16 / 19 / 9 / 16 minutes.

### Judged, not measured

- How it reads at arm's length in walnut or oak. The preview's strips (8 px a mm) are about that scale. The 0.20-deep chords and faint stars (0.41 across) may be lost in oak's open grain; walnut is the safer wood.
- Without a frame the canvas's edge is drawn nowhere: the stars stop 0.8 short of the rolls. On the sheet it reads as a field of stars on the cover, not a panel.
- The face curves along its length, so the strokes have to be wrapped onto it in CAM, not cut as a flat V-carve. With no probe, Z zero on a curved face needs care. The strokes are not exported for CAD yet (as `vectors.py` does for design A); `design()` holds them, each with its depth.
- plate2 is the tighter R33 arc that `../headband/docs/next-pass.md` asks Kai to look at before it is engraved. It is drawn on that face as it stands.
- In the crown the saddle replaces the keystone, so the keystone's map matters only on the plain band.

## Band covers: lattice (proposal, 2026-12-01)

The guilloche family for the band covers, drawn after Kai asked for "proper detailed" engravings on them (2026-12-01). **Depth maps only. Nothing is in CAD and nothing is cut.** It is built only if Kai picks it.

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_lattice.py   # about 40 s

It writes `band_lattice_<cover>.png`, `_mask.png` and `.json` for `keystone`, `plate1_R/L`, `plate2_R/L` and `plate1_short_R/L`, and `band_lattice_preview.png`. Black is 1.0 mm, as on the plates. The mask is the STL's flat outer face: 0 on the rolls, the countersinks and the kerf. Each `.json` holds the strokes themselves (centre lines with their depths, and the stars), and per mm of x the θ, the chord coordinate u, the face's height along the milling axis d and its lean off d, so a map can be wrapped back onto its cover.

![lattice](band_lattice_preview.png)

### The idea

- **An engine-turned ribbon** runs the length of each cover under its top: four wave lines a quarter wave apart, crossing into a lattice of lens shapes. Its top follows the cover's top arc. Its lower edge rises over each bolt and medallion.
- **A medallion where a bolt is not**: the same wave closed into a ring (two lines in counterphase, 7 or 8 lobes) inside a rim, with a V-carved four-point star in the middle. plate2's smaller medallion has no star; its waves close round a small hub.
- **A fine ruled border** follows the canvas's edge, so it arches over each countersink: the bolt's head sits in it like a stone in a bezel.
- **Four-point stars**, V-carved, fill the pockets left under the ribbon.
- Wordless and abstract. Each cover's design mirrors about its axis: the midpoint between two bolts, or the one bolt.

| cover | medallions (outer R) | stars (point R) | ribbon wavelength | groove | time |
|---|---|---|---|---|---|
| keystone | 2 (R4.65), one each side of the bolt | 2 (R2.6) | 12.00 | 631 mm | 1.3 min |
| plate1 R, L | 1 (R5.0) between the bolts | 2 (R2.4) at the ends, 2 (R1.2) beside the medallion | 12.09 | 603 mm | 1.2 min |
| plate2 R, L | 1 (R3.9), forehead side | 2 (R1.75, R1.91) | 12.00 | 367 mm | 0.8 min |
| plate1_short R, L | 1 (R4.75) between the bolts; a divider over the back bolt | 4 (R1.72, R1.18) | 12.09 | 497 mm | 1.0 min |

### Why it is drawn this way

- **Only T2** (30° V, 0.3 flat), for the reason the stars family gives ("Why one cutter"): one touch-off on a curved face with no probe. Border and medallion rims 0.60 deep (0.62 wide), wave lines 0.40 (0.51), stars V-carved to a 0.60 floor. The rules and rims are the heavier lines and the waves the finer, so the lattice reads as texture inside a frame.
- **Four lines in the ribbon, two in a medallion.** Four lines 6 mm tall keep every cell open. Four lines in a medallion's 1.5 mm band, and four squeezed to 1.8 mm over plate1_short's back bolt, both left specks and slivers of wood under 0.3 (the land check caught them), so medallions take two lines and a squeezed ribbon is closed off instead.
- **The wavelength** is 12 mm, nudged per cover (12.09 on plate1 and plate1_short) so each bolt lies on one of the ribbon's mirror lines, which come every λ/8. The ribbon then crosses itself symmetrically over every bolt. Two lines cross at 48° to 66°.
- **The ribbon's top** is a circle fitted to the top arc's own stretch, centred on the axis on the keystone and plate1, so there the ribbon mirrors exactly. Where the cover's top falls away (the corners, the hollow at the anchor end) the border crops it.
- **Where a wave line meets the border** at 35° or steeper it runs into it. Flatter, or within 1.2 of another line meeting it there, it stops 0.35 of wood short. Without the second rule two lines meeting the end border close together trapped specks of wood 0.75 long between them and the border.
- **A divider** closes the ribbon off where it cannot pass over a bolt with 3.5 of height: only over plate1_short's back bolt, beside the hollow, where it would have 2.9. It is a double rule (0.5 of wood between) over the bolt, and the corner beyond becomes its own panel with a star.
- **Medallions** are as big as fits while 4.5 of ribbon stays over them (R5.0 at most). plate2 is too short for a mirrored pair at that size, so it has one, on the longer forehead side, and a star on the anchor side.
- **Stars** go in the pockets under the ribbon, as large as fits with 0.35 of wood round them, as mirrored pairs where both sides allow.

### The face and the canvas

- Drawn from the cover's plan (`headband.cover_E_plan`, run headless with build123d stubbed, as `master/tools/cap_shapes.py` does) and checked against the STLs in `../headband/stl/` (the taller covers A). Unrolled along the band: x = s_hi − s, y = band z, with s the arc length along the outer face, 12.3 out from the skin line. The face is a vertical sweep, so the unroll is exact.
- **The canvas** is what is at least 0.8 from where a roll starts (the R3 rolls taken as starting a full 3.0 in from the outline, which is never nearer the edge than the STL's), 1.0 above the kerf's top (so z −4.70 and up), 1.0 from a countersink's rim (1.5 on plate1 and plate1_short, where the leaning heads stand proud), and 1.5 from the square end at the elastic anchor (plate2, plate1_short). That end is a sharp arris, so 1.5 is a judgement, not a given rule.
- Every rim sits at z 0, R3.2. The canvas therefore pinches to nothing under a plate1 bolt and to 0.5 under the keystone's and plate2's: nothing passes under a bolt.
- **Lean.** The cutter's axis is the milling axis d. The face leans off it by up to 18.4° at the keystone's canvas ends, 13.4° on plate1, 6.8° on plate2 and 12.4° on plate1_short. There a V cuts a wider, lopsided groove: at 18.4°, 0.546 for 0.40 deep and 0.660 for 0.60. **Every clearance in the layout is kept at the groove width of that cover's steepest lean**, so the rules hold at the ends too.
- **L is R mirrored.** Each L map is the R map flipped. The L STL, read back mirrored, matches R's flat face pixel for pixel (0 differ).

### Checks (every number is in each `.json`; all pass)

| cover | to roll / rim / kerf / anchor end, read back off the STL (needed 0.8 / 1.0 or 1.5 / 1.0 / 1.5) | longest wedge tip of land under 0.30 (allowed 0.45) | least crossing | least wood under a cut |
|---|---|---|---|---|
| keystone | 0.83 / 1.02 / 1.08 / – | 0.32 | 55° | 1.79 |
| plate1 R, L | 0.83 / 1.50 / 1.08 / – | 0.37 | 56° | 1.04 |
| plate2 R, L | 0.81 / 1.00 / 1.03 / 1.81 | 0.35 | 48° | 1.26 |
| plate1_short R, L | 0.83 / 1.49 / 1.03 / 1.81 | 0.28 | 53° | 1.05 |

- **Canvas:** no cut pixel lies outside it. Every groove's edge, every 0.02 along it, is measured against each rule with the groove at its steepest-lean width: the least margin is 0.006. The STL read-back above is on the map's pixels, so it is good to about 0.03.
- **Lands:** every piece of land under 0.30 wide is the tip of a wedge where two grooves cross or meet, and reaches at most 0.37 past wood 0.30 wide. The allowance, 0.45, is what two grooves crossing at 36° leave. No specks, no slivers. Run again with every groove at its steepest-lean width: the same.
- **Grooves:** widths read across the map every 0.5 mm, away from crossings: none is under the T2's width at its depth.
- **Tool:** the map closed with the T2's own shape changes by 0.12 at most, under one pixel's step on the cutter's 15° wall (0.19). So everything drawn is within the cutter's reach.
- **Depth:** 0.60 at most, on the border and elsewhere (the limits are 0.80 and 0.60).
- **Symmetry:** the keystone mirrors to 0.06, which is the raster. plate1 mirrors to 0.09 away from its ends; the border and the ribbon's ends follow the cover's own ends, which sit 1.1 off the bolts' midpoint. plate2 and plate1_short are not mirrored: their back end is the anchor's low shoulder.
- **STL:** the canvas lies wholly on the STL's flat face. That face is larger than the plan's, since its rolls run down to R1.5 round the bottom corners and up the open end.

### Judged, not measured

- How it reads at arm's length in walnut or oak. The preview's strips (3.6 px a mm) are about that scale. Walnut is the safer wood for 0.40-deep wave lines.
- **Wood under the cut** is 1.04 on plate1 and 1.05 on plate1_short, where the top of the medallion's rim crosses the end of the lead groove's run under the bolts' notches. A 0.45 rim would leave about 1.2.
- The face curves along its length, so the strokes have to be wrapped onto it in CAM: the face moves 5.1 along d across the keystone, 3.8 across plate1, 1.5 across plate2 and 3.2 across plate1_short (each `.json`'s `frame.table`). With no probe, Z zero on a curved face needs care.
- **Time** is the groove length at 600 mm/min (the T2 hardwood preset of 1000, derated for short curved moves on a curved face), plus a plunge at 300 from 1.0 over the face, a retract at 1200 and 0.3 s per groove, and travel at 1200, nearest first. Acceleration is only in the derate, so take it as a lower bound. No tool change.
- plate2 is the tighter R33 arc that `../headband/docs/next-pass.md` asks Kai to look at before it is engraved. It is drawn on that face as it stands.

## Band covers, 2026-12-01: three proposals

Three families were drawn for the band covers on 2026-12-01: **rays**, **stars** and **lattice** (the three sections above). A second agent checked each one. **Nothing is in CAD and nothing is cut until Kai picks one.** Whichever he picks still needs the fixes listed below before it goes to CAM.

**2026-12-02: Kai picked the stars, without a border:** "I like the star one, but without any kind of border. I don't like the border look on any of them." It is built in "Band covers: stars, without a border", above, with the stars checker's two blocking defects fixed and 1.2 of wood kept under every cut. Its sheet is `band_stars_borderless_sheet.png`. The rays and lattice families, and the sheet below, are left as they were.

    ~/.local/share/crown-gaze-venv/bin/python -I -B graphics/engravings/band_covers_sheet.py   # about 10 s

`band_covers_sheet.py` reads the depth maps and the cover STLs and changes neither. It writes one sheet, `band_covers_sheet_2026-12-01.png`:

- **One row per family.** plate2_R, plate1_R and the keystone in band order, then plate1_short_R (the short band's cover; that band has no plate2). Each is hill-shaded on its own outline from the STL, at 12 px/mm, with the family's idea and what its checker found.
- **Crown scale.** Under the rows, the plain long band seen from the front of the crown, 10° above, at 5.5 px/mm: `band.stl` and the five cover STLs, with each family's maps laid on the flat faces. plate2 is round the side and out of sight from the front. In the crown the saddle takes the keystone's place.

![band covers](band_covers_sheet_2026-12-01.png)

| family | files | checker | before cutting |
|---|---|---|---|
| rays | `band_rays.py`, `band_rays_<cover>.png/_mask.png/.json`, `band_rays_preview.png` | minor defects | over the lead groove the outer rule leaves 1.00 mm of wood: cut shallower there. The lines taper, against STYLE.md's one weight. plate2's sun has a 75° gap. |
| stars | `band_stars.py`, `band_stars_<cover>.png/_mask.png/.json`, `band_stars_preview.png` | blocking | rerun with the face taken at the true roll start (the beads come 0.70 from the rolls, rule 0.8) and without the pixel opening, which takes 0.07 to 0.13 off every star's depth. The beads leave 0.95 mm over the lead groove. Done 2026-12-02 in the borderless version (the maps named here are now that version; the framed ones are in `superseded/stars_with_frame/`). |
| lattice | `band_lattice.py`, `band_lattice_<cover>.png/_mask.png/.json`, `band_lattice_preview.png` | minor, nothing blocking | the medallion rim leaves 1.04 mm over the lead groove on plate1 (0.45 deep would leave 1.2). plate1's border sits off-centre over the ribbon. The section's clearance and crossing-angle numbers need correcting. |

- **The skin over the lead groove** (z 3.9 to 8.7) is 1.64 mm on plate1, 1.65 on plate1_short, 1.86 on plate2 and 2.31 on the keystone. All three families cut into it. The sheet measures the wood left the same way for all three: the outer face less the cut, along the band's normal, down to the first inward-facing surface of the STL. The least is 1.00 (rays), 0.95 (stars) and 1.04 (lattice), each on plate1 or plate1_short. This matches the rays checker's 1.00 and the lattice designer's 1.04. A least skin (about 1.2) needs agreeing with Kai before any of them is cut.
- **Registration.** Each family's map is put on the rays map's grid by its own frame, then shifted to the best match of its mask with the rays mask (overlap 0.986 or better, never more than one pixel off the frame). The map is moved by whole pixels, not resampled, so the sheet is good to 0.05 mm.
- **Cut times** on the sheet are the designers' own estimates, all lower bounds.
