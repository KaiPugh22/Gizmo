# Engravings

**Design A, the bold one, is chosen for everything** (Kai, 2026-11-27: "Bold (A)").

- **Arms and hub covers:** exported as outlines for the CAD in `design_A.json`. **Since 2026-11-29 they are cut in the Fusion master**, on the four arms and the two hub covers. The counts and depths are in the next section.
- **Headband cover plates: the star chart, in CAD.** The covers have since been rebuilt (8.3 thick, an L section, countersunk bolts, a lead groove and a fabric kerf: see `../headband/README.md`, *What changed on 2026-11-27 and 28*). The plate maps from `depthmaps.py` are **still drawn on the old covers** and are not used. The band covers got their own design instead: the star chart without a border, chosen 2026-12-02 and **cut into the seven covers' CAD the same day** ("Band covers: stars in CAD").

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

Kai looked at the three proposals and said, on 2026-12-02: "I like the star one, but without any kind of border. I don't like the border look on any of them." This is that version. **Since 2026-12-02 it is cut into the seven covers' CAD** (Kai: "Yes, into CAD"): see "Band covers: stars in CAD", below. Nothing is machined.

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_stars.py                  # about 55 s; --out DIR writes somewhere else
    ~/.local/share/crown-gaze-venv/bin/python -I -B graphics/engravings/band_stars_sheet.py   # about 10 s; the sheet for Kai

`band_stars.py` writes `band_stars_<cover>.png`, `_mask.png` and `.json` for `keystone`, `plate1_R/L`, `plate2_R/L` and `plate1_short_R/L`, and `band_stars_preview.png` (every cover). Black is 1.0 mm, as on the plates. The mask is the flat outer face only: 0 on the rolls, the countersinks and the kerf. Each `.json` says where x = 0 is (as a θ) and what band z y = 0 is, so a map can be put back on the cover. Its `size_mm` is the map's: the cover's own outline plus 0.5 on every side.

`band_stars_sheet.py` reads those maps and the cover STLs and changes neither. It writes `band_stars_borderless_sheet.png`: the four R covers hill-shaded on their own outlines at 12 px/mm, one line per cover with its size, deepest cut and least wood left, and the long band from the front of the crown at 9 px/mm. The size on the sheet is the cover's own length along its outer face and its height, from the STL, so it is 1.0 smaller each way than the map's `size_mm`. The drawing and the wood-left measure are imported from `band_covers_sheet.py`. The long groove near the bottom of every cover is the fabric kerf, which is part of the cover, not the engraving. The preview and the sheet print least wood left the same way: the value to three places, then rounded to two.

**Second pass, 2026-12-02.** Two checkers read the first borderless maps and found three blocking defects, all fixed here: the land rule only skimmed the thin wood between grooves ("Lands"), and the small stars fell into rows along the edges and rings round the bolts ("Small stars"). They also found five smaller ones, fixed too: the sharp-end check missed most of the end edge, the face tolerance had little margin, the kerf clearance was taken from pixel centres, the preview rounded differently from the sheet, and some numbers in this section were wrong. The first borderless version is kept in `superseded/stars_borderless_v1/`.

**Third pass, 2026-12-02.** Two more checkers read the second pass and found nine smaller defects, none of them blocking. All nine were real and are fixed here:

- The tilt bullet understated how much a groove across the band grows on the tilted face. It also missed that the growth is lopsided. There is now a "Tilt" section, with its own check. That section also shows that the checker's own widths were too large, and that its worst case at the keystone's end ran the wrong way.
- The L covers' JSONs gave their bolts positive thetas.
- The sharp-end distance was measured to the end wall's triangles, not to the edge itself.
- On plate1_short, two seeded small stars carried the asterism's line on toward the corner. A new star rule stops this ("Small stars").
- The sheet's caption named the long band's covers in the wrong order.
- The Fix 1 bullet overstated the old error.
- Two code comments gave their reasons instead of pointing here.
- "under 0.01 mm²" was not strictly true.

Only plate1_short's maps changed: its small stars were drawn again from the same seed. The second pass is kept in `superseded/stars_borderless_v2/`.

![stars without a border](band_stars_borderless_sheet.png)

![stars, every cover](band_stars_preview.png)

### What was removed

- **The border, all of it:** the beaded frame line round the canvas, its beads, and the planisphere ticks that arched over each bolt. Nothing now runs along the canvas's edge or arches round a bolt as a line or a row of dots. The stars simply stop where the clearance rules stop them.
- **Kept:** the constellations, the chain of fine chords between them, a four-point star over each bolt, plate1_short's asterism and the seeded small stars. The pentacles keep both their rings, because the rings are part of the pentacle symbol, not a border. Cups keep their open rings, swords their spikes, wands their rays and dots.
- **The framed version** is kept in `superseded/band_stars_with_frame.py`, with its maps, JSONs and preview in `superseded/stars_with_frame/` and this README as it was in `superseded/README_before_band_stars_borderless.md`. Its frame was a 0.50-deep line 0.65 in from the canvas's edge, with 0.75-deep beads about 2.4 apart, arched over every countersink, and seven 0.20-deep ticks over each arch.

### The idea

- **A star chart.** Small constellations built by the deck's rule (`graphics/cards/STYLE.md`): the rank sets how many points, the step comes from `software/crown/cards/deck.json` exactly as `graphics/cards/cards.py` reads it, and the suit sets how the points are drawn. They are joined into one chain by fine chords that stop short of each star, as the lines do on a printed star chart. Small stars of three depths fill the ground right out to the edge of the canvas; a few of them are V-carved four-point stars (a mirrored pair on the keystone, one on plate1, two on plate1_short, none on plate2). Wordless; no objects.
- **A four-point star over each bolt.** The bolts are the pivots the arms turn on. Each has a V-carved four-point star (R1.65, 0.45 deep) set as low as it fits above its countersink's clearance, and the chain passes through it.
- **The figures are bigger.** The frame took about 1.9 mm all round, so with it gone every figure reaches the largest size set for it, and cups 6 now fits at the forehead end of plate1 and plate1_short (the framed version had room only for cups 4 there).
- **The stars' points come out solid.** Where two chords meet at a sharp point, the wood between them is too thin to keep, so it is cut out ("Lands"). The pentagrams (pentacles 5, swords 5), the 7-pointed wands and the 6-pointed cups become solid stars with an open middle. Pentacles 3 and cups 3 keep their open middles, with their sharp corners cut square. This is a visible change from the line drawings on the 2026-12-01 sheet, where the thin wood was still standing.

| cover | constellations (points' radius) | the chain | small stars | groove | time |
|---|---|---|---|---|---|
| keystone | pentacles 5 (R4.2) and cups 3 (R2.4), each side | star over the bolt → pentacles → cups, mirrored: 4 chords | 48 (52 wanted) | 287 mm | 2.3 min |
| plate1 R, L | swords 4 (R3.2), wands 7 (R4.2), cups 6 (R3.0) | swords → star → wands → star → cups: 4 chords | 52 | 168 mm | 2.0 min |
| plate2 R, L | pentacles 3 (R2.6), swords 5 (R3.6) | pentacles → star → swords: 2 chords | 29 | 123 mm | 1.1 min |
| plate1_short R, L | wands 7 (R4.2), cups 6 (R3.0); an asterism of three stars at the anchor end | asterism → star → wands → star → cups: 4 chords, and 2 inside the asterism | 42 | 149 mm | 1.7 min |

The groove is the strokes' length. The time also counts the land rule's fills, cut as small pockets ("Cut time").

- **plate1_short now has a star over both bolts.** In the framed version the ticks took the room over the back bolt. Now its chain runs the whole cover, as plate1's does, starting from the asterism.
- **The asterism leans 30°.** Standing upright, its three stars made a column about 3 mm from the anchor end and parallel to it, which looked like a dotted line along the edge. Leaning, it reads as a small constellation. No small star may carry its line on past its ends either ("Small stars").

### Why one cutter

**Only T2** (30° V, 0.3 flat) is used. Every line, dot and star is a T2 move. The Z1 has no probe, and the face is curved along its length, so every tool change means touching off Z again by hand on a curve. A 0.05 error moves a T2 groove's width by 0.03; it would move a T14 dimple at 0.2 deep from 0.80 across to 0.71 or 0.87. One cutter also means one pass with no change. T2 at 0.20 to 0.60 deep gives grooves 0.41 to 0.62 wide and dots 0.41 to 0.92 across, enough to tell line weights and star sizes apart.

| what | how | depth | width at the surface |
|---|---|---|---|
| constellation chords | line | 0.35 | 0.49 |
| cups' open points (ring R0.55), pentacles' two rings, wands' rays | line | 0.25 | 0.43 |
| pentacles' solid points | pocket R0.20 | 0.45 | 0.94 |
| swords' spikes, the four-point stars | V-carved to their own width | up to 0.35 / 0.45 | |
| chords between figures | line | 0.20 | 0.41 |
| small stars | plunges 0.20 / 0.40 / 0.60; pocket R0.15 at 0.60; now and then a V-carved four-point star R0.95 | | 0.41 to 0.92 |
| a star over thin skin ("Skin", below) | pocket at 0.40, as wide at the surface as the star it stands for | 0.40 | 0.62 or 0.92 |
| the land rule's fills ("Lands") | small pockets: a star's point cut out whole, or a sharp corner cut off square | the shallower floor beside them: 0.35 or 0.25 | |

### The face and the canvas

- **The face is the STL's own flat triangles** (`../headband/stl/`, the taller covers A): those whose three corners all lie within 0.00034 of the swept face, 12.3 out from the skin line, measured along the skin line's normal as `headband._radial_w` does. x is arc length along the face itself, so the unroll is exact for this vertical sweep.
- **Fix 1: the face stops where the rolls really start.** The framed version took the face as every triangle whose corners all lie less than 0.004 under the swept face. In places the first row of vertices on an R3 roll is shallow: 0.135 past the tangent line and 0.003 under it at the shallowest (0.135² / 2R). There the old face, and every clearance measured from it, reached into the roll. Measured at the old face's outline, it reached up to 0.16 past the true roll start, with a median of 0.06 to 0.10 for each cover. Cuts came as close as 0.70 to where a roll really starts, against the 0.8 rule.
- **Why 0.00034.** Measured from the STLs, the face's own corners lie 0.00021 to 0.00024 under the swept face on the keystone, 0.00013 to 0.00017 on plate1, −0.00002 to 0.00003 on plate2 and 0.00010 to 0.00012 on plate1_short: the CAD's own error, at most 0.00024. The shallowest corner off the face is 0.00054, 0.00052, 0.00075 and 0.00045 on those covers, each low on the cover by the kerf, outside the canvas. 0.00034 falls between the two on every cover. The first borderless version used 0.0005, which took in one 0.00045 corner on plate1_short (two triangles, outside the canvas, so its maps were not affected).
- **Clearances are exact distances,** from each pixel's centre to the face's outline, less half a pixel. The outline is the STL's own edges, sorted by what lies past each one: a roll, a sharp end, a countersink or the kerf. A separate check reads the STL again without the face ("Checks").
- **The canvas** is what is at least 0.8 from where a roll starts, 1.0 from a countersink's rim (1.5 at θ 48 and 62 on plate1 and plate1_short, where the leaning heads stand 0.27 to 0.41 proud) and 1.0 above the kerf's top (z −5.70). The kerf clearance, like the others, is measured to the pixel's edge, half a pixel below its centre (the first borderless version measured it to the centre). On the keystone the canvas is also cut to its own mirror image. Every rim sits at z 0.00, R3.2, so nothing passes under a bolt.
- **The anchor ends of plate2 and plate1_short are not rolled in the STLs.** The face runs to a sharp end edge there, and the same 0.8 is kept to that edge. The nearest cut is 1.050 from it on plate2 (L 1.056) and 0.950 on plate1_short (L 0.947). Both are small stars, measured in the STL to the face's own outline edge, where the end wall meets the face. The second pass gave 1.04 and 0.94, which were the distances to the end wall's triangles. Those triangles lean in a little past the edge, so that figure is about 0.009 smaller and errs on the safe side. Each `.json` gives both.
- **L is R mirrored.** Each L map is the R map flipped. The L STL's own face is read too, and every L check runs against it. The two faces differ by 48 to 206 pixels at their edges (the STLs' tessellation).

### Rendering

- The map is drawn from the strokes: at each pixel centre, the deepest that any stroke's T2 cuts there. Lines, plunges and pockets are exact.
- **A V-carve** (the four-point stars, the swords' spikes) is every T2 position inside its polygon whose cut stays inside it, capped at its depth. At each pixel that is the deepest of those positions within the tool's 0.15 flat, sampled at 720 points round the pixel plus the polygon's widest point. The framed version drew a V-carve as "distance to the outline ÷ tan 15°". That cuts the stars' points and the spikes' tips narrower and deeper than the T2's 0.3 flat can go, and the opening then shaved them back. Drawn properly the points stop where the tool no longer fits; the middle still reaches the full depth (0.45 for the four-point stars, 0.35 for the spikes).
- **Fix 2: nothing is shaved.** The framed version ran the whole map through the T2's opening on the 0.05 pixel grid. That puts the tool's centre only on pixel centres, so a plunge or line whose centre fell between them lost up to 0.13 of depth and its floor widened: the 0.20 stars came out as shallow as 0.086, the 0.40 as 0.28, the 0.60 as 0.47, and line floors wobbled. Now the land rule only adds depth (below), and the map is never opened.

### Constellations

- n points on a circle, the first at the top, joined by stepping k round (k from the deck: 3/1, 4/1, 5/2, 6/2, 7/3). Each figure stands upright, so it is symmetric about its own axis.
- **In wood:** cups' chords bow inward (control point at 0.55 of the chord's middle, as `graphics/cards/cards.py`) and stop at the open rings, so each ring's middle stays a clean disc of wood. Swords' spikes run out from each point, V-carved to a point. Pentacles' points are solid, on the inner ring, with the outer ring 1.09 out. Wands' rays leave each point with a dot 0.40 of wood beyond.
- **Fewer points rather than a clogged figure:** a figure keeps its points only if neighbouring marks stay 0.35 + 0.3 apart and, for a stepped star, R is at least 0.35 n. Otherwise it drops a point at a time, down to three. Without the frame no figure had to drop any.
- **The land rule makes the points solid.** Where two chords meet at a star's point, the wood between them is under 0.35 wide for the first 1.3 mm (pentagram) to 1.8 mm (7/3 star). The whole small piece of wood inside each point is cut out to the chords' depth ("Lands"). The pentagrams, the 7-point star and the 6-point star come out as solid stars, with the open middle kept.

### Layout

- A fitter places each figure where it has most room in a hand-set window, keeping 0.9 of wood to everything already placed and 0.5 from the canvas's edge, so no ring or spike sits hard against the edge. Then it sizes the figure up to its set largest radius. The windows in `SPECS`, the suits and the seeds are unchanged from the framed version. plate1_short's chain and waypoints did change: its chain went from [f0, wp1, f1] to [a0_2, wp0, f0, wp1, f1], and it now has a star over both bolts, not one (see the bullet under the table).
- **The star over a bolt** goes at the lowest place over the bolt's centre (within 0.6 either side) that has as much room as that column offers, up to R1.7, less 0.05. On the keystone it sits on the centre line.
- Chords run between the two nearest points of neighbouring figures (a wands figure's dots, a swords figure's spike tips), and keep 0.5 of wood clear of every other cut. A chord is left out if something is in the way, if it would be shorter than 0.9, or if it would stop more than 3.2 from its point.

### Small stars

- Placed from a fixed seed with the cards' own xorshift32 (`graphics/cards/cards.py Rng`), about one per 14 mm² of canvas, at least 1.5 apart, 0.55 of wood clear of everything, and right out to the canvas's edge. The keystone's are placed on its left half and mirrored. The seeds are unchanged.
- **They may not line up.** In the first borderless version the draws happened to fall in level rows along the edges. On plate1_short six stars sat within 0.24 of one height just above the kerf and read as a dotted rule. On plate1 three made a column against the forehead end. On the keystone six sat round the bolt at one radius, a loose dotted ring once mirrored. That is the border look Kai turned down, so each draw is now refused if it would break any of the rules below (the fourth came in the third pass). The bolts' stars and the asterism's stars count too, and on the keystone a star is tried together with its mirror.
  - **No row along an edge:** no three stars within 1.5 of the canvas's edge, beside parts of it that face the same way (within 30°), whose distances from it lie within 0.5 of each other.
  - **No ring round a bolt:** no three stars within 2.5 of a countersink's clearance whose distances from its bolt lie within 0.5 of each other.
  - **No straight row anywhere:** no four stars within 0.15 of one straight line.
  - **Nothing carrying an asterism on:** no small star within 0.4 of a line through two of an asterism's stars (its axis through the end stars, or either chord), between them or up to one step (3.6) past either end. In the second pass two seeded stars on plate1_short continued the asterism's axis toward the bottom-left corner. One was at (1.64, 5.71), 0.00 off the axis and 3.48 past its lowest star; the other was at (2.61, 7.04), 0.17 off. They missed the four-in-a-line rule by only 0.02. With the chords drawn as dashes, the shaded map showed a dotted, dashed diagonal about 10.7 mm long, the kind of dotted rule Kai turned down. The rule refuses 3 draws on plate1_short. Its stars are drawn again from the same seed, and the 42 that come out leave the corner clear (`band_stars_plate1_short_R.png`). Only plate1_short has an asterism, so no other map changed.
- **Why four in a line, not three.** In any scatter this dense, a great many threes happen to fall near one line. Refusing three within 0.2 of a line over more than 6 mm leaves room for only 22 of plate1's 52 stars and 18 of plate2's 29. Four in a line, and three only along an edge or round a bolt, is what reads as a border.
- **What it costs.** Up to 400 seeded draws a star are allowed (it was 80). The rules refuse 32 (plate2) to 990 (plate1) of them, and 433 on plate1_short, 3 of those for the asterism (`layout.small_star_tries_refused_for_lining_up`). Every plate gets all the stars it wants. The keystone gets 48 of its 52: each of its stars is a mirrored pair, so every rule bites twice there.

### Lands

The rule is 0.30 of wood between cuts at the surface; the maps are drawn to 0.35.

- **What was wrong.** The first borderless version raised only the thin wood itself and then took the T2's opening. A tool sitting on the thin wood is wider than it, so it also has to fit over the groove walls beside it, which were left shallow. The opening therefore went only 0.03 to 0.17 deep: the slivers still stood about 0.3 tall between the grooves, with their tops skimmed. That version's checks counted anything deeper than 0.002 as cut, so they passed. Its README claim, that the points came out solid, was not true of its maps.
- **Which land is cut.** Every piece of land narrower than 0.25, 0.30 or 0.35 is measured by how far it reaches past wood that is wide enough. A corner where two grooves cross at about 65° or more is only a tip, and is left alone: it may run 0.125 past wood 0.30 wide, scaled with the width (0.104 at 0.25, 0.146 at 0.35). Anything longer is a real thin land, the inside of a sharp point or a sliver, and is cut. Measured on the 0.05 pixel grid, a corner's reach comes out up to about 0.03 long, so corners near 70° can land either side of the line.
- **At three depths.** The land is looked for at the surface, and again 0.10 and 0.24 below it. There, wood is whatever stands that high, and every width grows by the walls' slope (0.30 becomes 0.353 at 0.10 and 0.428 at 0.24). The tip allowed grows in step, with one pixel more, because a corner's reach measures up to a pixel long there. Below the surface the rule finds two things the surface cannot show:
  - a sliver whose top has been skimmed;
  - a pin. Where three chords cross almost at one point, their floors leave a tiny pyramid of wood up to 0.24 tall, whose top is already a little below the surface. The wands' 7-point star has them, and plate1 and plate1_short had 13 each.

  0.24 is as deep as this goes, because the rings and rays are 0.25 deep. Any deeper and their floors would read as thin wood between the deeper chords.
- **How it is cut.** It is cut to the shallower of the two floors it joins: the deepest cut on each side within 0.56 (the 0.35 land and the widest wall), taken the way across that gives the most, and never past the skin allowance. The groove walls beside it are raised to that depth as well, so the tool's flat reaches the floor right across.
  - An enclosed island of wood under 1.5 mm² that holds such a land is cut out whole: the inside of a star's point (0.23 to 1.18 mm²), or a pin (0.01 mm² or less: of the 13 on each of plate1 and plate1_short, two are exactly 0.010, 4 pixels). This makes the points solid. All of a round's islands are cut together, so where two of them meet across a crossing the tool fits between them. Cut one at a time, they left pins at the crossings.
  - Elsewhere the land's tip is cut off square, across the wedge, where the wood is 0.35 wide with a pixel to spare. The floor reaches that line and the T2's wall rises beyond it, so the corner left is blunt (90° plus half the wedge's angle). A round end would have left a new sharp corner each side, and the rule would keep eating into the wood. Each such cut is repeated at every turn of its figure, so all the points of a figure look alike. This happens at pentacles 3's corners (60°, between its chords at 0.35 and where they leave the inner ring at the ring's 0.25) and at cups 3's inner corners (0.35). It also happens where the pentagram's chords leave the inner ring on the keystone. Those corners are 72°. On the grid they measured just over the limit at one of the five points, so all five points have them cut, at the ring's 0.25.
- **The 1.5 mm² limit** falls in a clear gap. The pentagram's points are 1.14 to 1.18 mm² at R4.2. The smallest open region that keeps its middle (pentacles 3's segments) is 2.1 mm², and pentacles 3's triangle is 5.9.
- **It only ever adds depth:** the map becomes the deeper of itself and the T2's opening of the raised map, so nothing drawn is shaved, and every fill is a union of T2 cuts. It cuts 6.0 (plate1, plate1_short), 7.3 (plate2) and 21.9 mm² (keystone) of new wood a cover, in 26, 26, 14 and 36 fills (13 of plate1's and plate1_short's are pins). Each `.json` lists every fill (`layout.land_fills`: island or corner, centre, wood cut, depth).
- **The fills are in the map, not among the strokes.** `band_stars_strokes.json` exports each one as a small T2 pocket at its floor depth, with the short edge moves the map's own pixel-centre cuts add ("Band covers: stars in CAD").

### Skin

**At least 1.2 mm of wood is left under every cut.**

- **A skin map per cover, from its STL.** At each pixel: the outer face less the first surface below it that faces the head (the back, or the lead groove's roof), along the band's normal. This is how `band_covers_sheet.py` measures it, with one difference. The 2026-12-01 sheet counts only surfaces that face the head by more than 0.3, which misses the steep walls at the ends of the pockets in the back (they face it by 0.09 to 0.21). Here every surface that faces the head at all counts. Those walls all have 4 to 8 mm of wood over them, so the sheet's numbers stand, and `band_stars_sheet.py` measures both ways and shows the lower.
- **The lead groove** runs under the canvas from band z 3.9 to 8.7. The skin over it is 1.64 to 2.0 on plate1 and 1.65 to 2.0 on plate1_short (it changes along the band, because the groove's roof does not follow the face's curve), 1.86 on plate2 and 2.31 on the keystone. Elsewhere it is 3.4 or more.
- **The allowance:** a cut may go no deeper than the skin less 1.2, taking the thinnest skin under the pixel and its eight neighbours, and never past 0.60. That is 0.43 over the thinnest part of the groove on plate1 and 0.45 on plate1_short, 0.66 on plate2 (so 0.60 still rules) and 1.1 on the keystone.
- **How the design keeps it.** Every stroke is checked against the allowance under its own cut as it is added. A round star that lands where the skin is too thin for its depth is cut instead to the deepest of 0.20 / 0.40 / 0.60 that fits, as a small pocket just as wide at the surface, so it reads as the same size: a 0.60 plunge (0.62 across) becomes a 0.40 pocket R0.05, and a 0.60 pocket (0.92 across) becomes a 0.40 pocket R0.20. Three stars on plate1_short needed this and one on plate1. Any other stroke would be cut to the allowance, but none needed it: on plate1 and plate1_short no figure stroke is deeper than 0.40 (the wands' dots), the pentacles' 0.45 points are on the keystone and plate2 where the skin takes 0.60, and the bolt stars (0.45) sit where the skin is 1.80 or more. The land rule's fills (0.25 and 0.35) are capped at the allowance too, and none reached it.
- **Least wood left under a cut:** 1.711 on the keystone; 1.261 on plate1 (a 0.60 pocket star over 1.86 of skin near the top of the groove); 1.265 on plate2 (a 0.60 pocket star over 1.865); 1.258 on plate1_short (a 0.60 plunge over 1.858). Each `.json` gives the place (`least_wood_left_at`). `band_stars_sheet.py` reads the same numbers off the maps independently, to 0.001.

### Checks (every number is in each `.json`; all pass)

| cover | nearest cut to the true roll start / a sharp end's edge / a countersink rim / above the kerf (needed 0.8 / 0.8 / 1.0 or 1.5 / 1.0) | longest thin tip under 0.30, at the surface / 0.10 deep / 0.24 deep (allowed 0.125 / 0.197 / 0.228) | thin land not cut to its floors | stars: most in a row by an edge / round a bolt / on a line / carrying an asterism on (allowed 2 / 2 / 3 / 0) | map deeper than the T2 can cut it (allowed 0.03) | strokes short of their depth | least wood left (needed 1.2) | largest face tilt to the milling axis ("Tilt") |
|---|---|---|---|---|---|---|---|---|
| keystone | 0.857 / – / 1.35 / 1.25 | 0.071 / 0.112 / 0.100 | 0 px | 2 / 2 / 3 / – | 0.018 | 0 of 89 | 1.711 | 19.0° |
| plate1 R, L | 1.023 (L 1.013) / – / 1.88 and 1.66 (L 1.66 and 1.88) / 1.20 | 0.112 / 0.141 / 0.200 | 0 px | 2 / 2 / 3 / – | 0.019 | 0 of 99 | 1.261 | 13.6° |
| plate2 R, L | 0.874 (L 0.876) / 1.050 (L 1.056) / 1.35 / 1.15 | 0.112 / 0.071 / 0.112 | 0 px | 2 / 2 / 3 / – | 0.017 | 0 of 50 | 1.265 | 6.8° |
| plate1_short R, L | 0.951 (L 0.952) / 0.950 (L 0.947) / 1.88 and 1.89 (L 1.89 and 1.88) / 1.05 | 0.112 / 0.141 / 0.200 | 0 px | 2 / 2 / 3 / 0 | 0.020 | 0 of 86 | 1.258 | 12.5° |

Every cover's deepest cut is 0.60, the limit.

- **Canvas:** no cut pixel lies outside it, on R or on L.
- **The face's own corners** are found from the STL with no tolerance given: the tight cluster of corner depths most corners share (each within 0.00005 of the next), and the next corner depth past it. The check fails unless the face tolerance, 0.00034, falls between the two ("The face and the canvas").
- **The true roll start** is measured again from the STL, without the face mask. For each cut pixel: the distance to the nearest roll triangle that touches the face, less half a pixel. A roll triangle has one corner in the face's own cluster and one deeper, taking the line halfway to the next corner depth (0.00028 to 0.00039). The first borderless version took 0.001, which hid 4 to 32 roll triangles a cover. No pixel of the face lies on a roll triangle, and no cut does. Run with the old 0.004 tolerance, 47 (keystone), 51 (plate1), 185 (plate2) and 172 (plate1_short) face pixels land on roll triangles and the check fails, so a tolerance cannot hide the roll again.
- **The sharp anchor ends and the countersinks** are checked the same way against their own triangles. Only the kerf groove's own triangles are left out, those lying wholly between its two edges (z −6.70 to −5.70). For a sharp end the rule is measured to the edge itself: the end triangles' edges whose two corners both lie on the face. The distance to every edge of those triangles is given too, as `nearest_cut_to_end_wall_triangles_mm`. It is about 0.009 smaller, because the wall leans in a little. The first borderless version left out every triangle reaching below the kerf's top, which dropped most of the end face. It reported 3.86 (plate2) and 2.69 (plate1_short) to the end edge, where the checker measured 1.05 and 1.80 from the STL. The 0.8 held even so, because the canvas is cut back from the whole end edge.
- **Lands** are measured on the map: a Euclidean disc rolled inside the uncut wood, the edge of each pixel half a pixel from its centre. Each piece narrower than 0.25 or 0.30 must reach no further past wide wood than a corner's tip may ("Lands"). They are measured again 0.10 and 0.24 below the surface, where only wood standing that tall counts and the widths grow by the walls' slope (0.30 becomes 0.353 and 0.428). A skimmed sliver or a pin still stands there, so neither can pass. The longest tips are in the table.
- **The land rule's own check.** Every thin land the strokes leave, as the rule sees it, must end within 0.02 of the shallower floor it joins. Over the three depths that is 2.44 (keystone), 2.38 (plate1, plate1_short) and 1.91 mm² (plate2), and none is short. Run on the first borderless version's maps, 752 to 974 pixels a cover were short by up to 0.35, and its tips 0.10 deep reached 0.40 to 0.50 (allowed 0.197).
- **Small stars:** the first three rules of "Small stars", counted over every star on the cover, the bolts' and the asterism's included. On the first borderless version the counts were 10 / 7 / 8 on the keystone, 6 / 3 / 6 on plate1, 4 / 4 / 4 on plate2 and 4 / 5 / 5 on plate1_short. Then the fourth: how many small stars lie on an asterism's axis or chords as that rule reads them. It must be none; on the second pass's plate1_short it would have been 2.
- **Strokes reach their depth.** Along every line every 0.025 mm, at every plunge, over every pocket's floor and at every V-carve's widest point, the map is within 0.01 of the stroke's own depth. Shaved by the pixel opening as the framed version was, these maps would have 27 (plate2) to 61 (plate1) strokes short by up to 0.12, and the check fails.
- **Nothing is deeper than the T2 can cut.** The map is compared with everything the T2 can cut of it with its centre anywhere on a 0.007 mm grid, not only on pixel centres: at each centre the deepest it can go without cutting past the map, then everything those cuts reach. A cut narrower than the tool at its depth, or a corner sharper than it can make, comes back shallower. The grid itself can lose 0.0051 / tan 15° = 0.019, which is what the plunges show; anything over 0.03 fails. The land rule's fills pass it too. The framed version's way of drawing a V-carve fails it by 0.31.
- **Depth:** 0.60 at most, the limit. With no frame there is no separate frame limit.
- **Skin:** least wood left as above, and no canvas pixel is without a surface found under it. Without the skin rule, plate1 would leave 1.117 and plate1_short 1.148, and both fail.
- **Symmetry:** the keystone map equals its own mirror exactly. Every figure's strokes equal their own mirror about the figure's axis, within 10⁻⁶ mm. Each L map is the R map flipped.
- **Tilt:** every clearance and the least wood left are measured again with the cuts grown the way the tilted face grows them. All of them hold ("Tilt").

### Tilt

The map's depths are measured along the face's own normal. The Z1 cuts along d (`headband.cover_axes`: the normal of the chord across the cover), and the face turns away from d toward each end of the cover. The largest tilt is 19.0° on the keystone (at θ ±15.2), 13.6° on plate1, 6.8° on plate2 and 12.5° on plate1_short. The face is a vertical sweep, so it tilts only along the band. Where it is tilted, a groove that runs across the band is cut as a V leaning by the tilt.

- **Which way a cut grows.** A leaning V reaches further on the side its axis leans toward. On the face, as the machine sees it, that side is uphill: toward the place near the middle of the cover where the face is square to d. On the downhill side, toward the cover's end, the cut pulls in a little. So the tilt never brings a cut nearer an end roll or a sharp end. It can bring a cut nearer a countersink that lies uphill of it, and it can narrow the land between two grooves.
- **How much.** `tilted_cut` models it exactly: the T2's cone and its 0.3 flat, tilted, cut by the face's plane. CAM can set the depth in two ways:
  - **A:** the tool's lowest point at the map's depth, with its axis through the stroke's point on the face. This is what the map asks for.
  - **B:** the tip's centre plunged the map's depth along d below that point.

  At the keystone's 18.97° (+ grows, − pulls in):

| depth | A: uphill / downhill / groove across the band, wider by | B: uphill / downhill / wider by / deepest point |
|---|---|---|
| 0.20 | +0.021 / −0.017 / +0.004 | +0.034 / −0.007 / +0.027 / 0.238 |
| 0.25 | +0.024 / −0.017 / +0.008 | +0.036 / −0.007 / +0.029 / 0.285 |
| 0.35 | +0.030 / −0.016 / +0.014 | +0.040 / −0.008 / +0.032 / 0.380 |
| 0.40 | +0.033 / −0.016 / +0.018 | +0.042 / −0.008 / +0.034 / 0.427 |
| 0.45 | +0.037 / −0.015 / +0.021 | +0.045 / −0.009 / +0.036 / 0.474 |
| 0.60 | +0.046 / −0.014 / +0.032 | +0.051 / −0.010 / +0.041 / 0.616 |

  A groove that runs along the band changes width by less than 0.02. Under A it is 0.007 to 0.020 narrower, and under B under 0.003 wider. At each other cover's largest tilt, a 0.60 cut grows uphill by 0.026 (A) or 0.031 (B) on plate1, 0.022 or 0.028 on plate1_short, and 0.009 or 0.013 on plate2. Each `.json` has the full table at that cover's own largest tilt (`checks.tilt`).
- **What the checker found.** It had a 0.60 cut 0.066 wider, reaching 0.046 past its edge on one side, and a 0.40 cut 0.039 wider, reaching 0.034 past on one side. The one-side figures agree with A (0.046 and 0.033). The widths do not. The downhill side pulls in by 0.014 to 0.016 instead of growing, so under A the width grows only 0.032 and 0.018, and under B 0.041 and 0.034. The old line here, "up to 0.04 wider", came from widest × (1/cos tilt − 1), which fits neither.
- **The cut it named.** On the keystone the cut nearest a roll is a 0.40 plunge at (57.03, 10.28), 0.857 from the end roll at x 57.91, where the tilt is 18.97°. Seen along d, the face there falls 0.033 for every 0.1 toward that roll. So the plunge grows toward the middle of the cover and pulls back from the roll by 0.016 (A) or 0.008 (B). Its clearance does not drop to 0.823.
- **Checked with the tilt.** Every clearance is measured again with each cut grown uphill as B grows it, the larger of the two. For each cut pixel the check takes the deepest cut within the tool's reach and the tilt at its column. The downhill side is left where it was. 0.0014 is taken off all round as well, for the slight growth up and down the band: under B a groove that runs along the band is up to 0.003 wider. All pass, and they count in `all_pass`:

| cover | nearest cut to the true roll start / a sharp end's edge / a countersink rim / above the kerf, with the tilt | least wood left under B (needed 1.2) |
|---|---|---|
| keystone | 0.856 / – / 1.349 / 1.249 | 1.703 |
| plate1 R, L | 1.022 (L 1.012) / – / 1.883 and 1.663 (L 1.657 and 1.883) / 1.199 | 1.244 |
| plate2 R, L | 0.874 (L 0.876) / 1.050 (L 1.056) / 1.35 / 1.15 | 1.255 |
| plate1_short R, L | 0.950 (L 0.951) / 0.949 (L 0.946) / 1.876 and 1.885 (L 1.885 and 1.876) / 1.049 | 1.251 |

- **Lands.** Between two grooves across the band, the downhill groove's uphill edge comes toward the uphill groove, which pulls away a little. Between two 0.60 cuts the land narrows by 0.041 on the keystone (B); between two 0.35 chords it narrows by 0.033. On plate1 the figures are 0.021 and 0.016, on plate1_short 0.017 and 0.014, and on plate2 0.005 and 0.004. The maps keep lands of 0.35, so they stay over 0.30.
- **Under B the cuts also go deeper,** by up to 0.018 (0.618 at most), past the 0.60 limit. The least wood left falls by up to 0.017 but stays over 1.2 (the table). So **CAM should put the tool's lowest point at the map's depth (A)** and follow the strokes. Machining the map as a surface the tool may not cut past would not work either. A leaning V cannot reach the floor of an upright V groove without crossing its uphill wall, so the grooves across the band would come out shallower.

### Cut time

Strokes at 600 mm/min (the T2 hardwood preset is 1000; short strokes on a curved face will not reach it), each with a plunge at 300 from 1.0 over the surface, a retract at 1200 and 0.3 s for the machine to slow and start, and rapids at 1200 between strokes, nearest first. The land rule's fills are counted as small pockets, passes 0.1 apart over the wood each one cuts: 168 mm of passes on the keystone, 56 to 61 on the others. **About 1 to 2 minutes a cover:** 2.3 (keystone), 2.0 (plate1), 1.1 (plate2), 1.7 (plate1_short), most of it plunges and retracts for 64 to 125 strokes and fills a cover. That is about 60 to 75 percent of the framed version's time (3.1 / 3.2 / 1.9 / 2.9), which went mostly on the frame and its beads. No tool change is needed. If CAM rasters the map instead of following the strokes, at 0.05 stepover and 1000 mm/min over the box the cuts fill, it is about 16 / 19 / 10 / 16 minutes.

### Judged, not measured

- How it reads at arm's length in walnut or oak. The preview's strips (8 px a mm) are about that scale. The 0.20-deep chords and faint stars (0.41 across) may be lost in oak's open grain; walnut is the safer wood.
- Without a frame the canvas's edge is drawn nowhere: the stars stop 0.8 short of the rolls. Looked at again after the second pass, the sheet and the preview read as a field of stars on the cover, not a panel. No row of dots runs along the kerf, the ends or the top, and none rings a bolt. The keystone's stars come in mirrored pairs, so each pair is level. Two pairs never share a height within 0.15, but pairs a little apart in height can still hint at a row there.
- On plate1_short, looked at after the third pass, the asterism no longer runs on to the bottom-left corner. One small four-point star, at (4.16, 6.84), lies 0.14 off the line of the asterism's upper chord, but 4.9 past its middle star, beyond the rule's one step. It is a different mark from the dots and dashes and is not on the chain, so it should not read as part of a line. It is worth a look on the sheet.
- The solid-pointed figures are bolder than the line drawings Kai saw on 2026-12-01. They come from keeping the 0.30 land rule honestly. Kai saw them on the borderless sheet on 2026-12-02 and sent it into CAD.
- The face curves along its length, so the strokes have to be wrapped onto it in CAM, not cut as a flat V-carve. With no probe, Z zero on a curved face needs care. The strokes are exported, with the face's mapping and normals, in `band_stars_strokes.json` ("Band covers: stars in CAD").
- plate2 is the tighter R33 arc that `../headband/docs/next-pass.md` asks Kai to look at before it is engraved. It is drawn on that face as it stands.
- In the crown the saddle replaces the keystone, so the keystone's map matters only on the plain band.

## Band covers: stars in CAD (2026-12-02)

Kai, 2026-12-02, after the borderless sheet: "Yes, into CAD". The star chart is now cut into all seven covers' models. The blank covers are not changed. The engraved covers are new files beside them.

**Run order:**

    ~/.local/share/crown-cad/bin/python -I -B hardware/cad/headband/headband.py                         # the blanks, headband/stl/wood_*.stl
    ~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars.py                     # the depth maps, about 55 s
    ~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars_strokes.py             # band_stars_strokes.json, about 60 s
    ~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars_cad.py                 # the engraved covers and their checks, about 9 min
    ~/.local/share/crown-cad/bin/python -I -B hardware/cad/headband/docs/next-pass/placed_for_fusion.py # assembly_v4 with the engraved covers, about 20 s

`-B` keeps Python from writing `__pycache__` into the project. The first CAD pass ran without it and left `__pycache__/band_stars.cpython-312.pyc` and `band_stars_cad.cpython-312.pyc` here; they do no harm. The second review pass rewrote the second one with a syntax check (`py_compile` writes a cache even with `-B`).

Then the Fusion re-import, `../headband/docs/next-pass/fusion_reimport.py`. Its seven `wood_*` entries now point at `headband/stl/engraved/`. `band_stars_cad.py cover ...` runs only the covers named; the picture is drawn only on a full run. It also writes scratch files (the blanks' check STLs and STEPs) to the system's temp folder, in `band_stars_cad_blank_check/`, overwriting them each run. A second run gives byte-identical STLs and STEPs.

**What they write:**

- `band_stars_strokes.json`: every T2 move, for the CAD and for CAM.
- `../headband/stl/engraved/wood_<cover>.stl` and `../headband/step/engraved/wood_<cover>.step`, for the keystone and plate1, plate2 and plate1_short, R and L.
- `band_stars_cad_<cover>.json`: every check, per cover, with `all_pass`.
- `band_stars_cad_check.png`: for each R cover, the engraved STL hill-shaded from its own triangles, the depth map hill-shaded, and the STL less the map.
- `../headband/stl/placed_for_fusion/assembly_v4.stl`: 768,290 triangles (323,654 with the blank covers; 653,206 after the first CAD pass).

**`headband/stl/wood_*.stl` stay blank.** `band_stars.py` reads them to find the face, so an engraved file there would break it.

![star chart in CAD](band_stars_cad_check.png)

### The strokes file

`band_stars_strokes.py` runs `band_stars.design()` and `land_rule()` again for each R cover and the keystone. It stops unless the map comes out byte for byte as the `band_stars_<cover>.png` on disk. It does not change `band_stars.py` or any of its files.

Per cover it gives:

- **`frame`**: `s_ref_mm`, `z0_mm`, the head ellipse and `w_face_mm`. The top-level `mapping` says how to use them. A map point (x, y) at depth d is E(t) + (w_face − d) N(t) at band z = y + z0, where t is the ellipse parameter whose arc length along the outer face is s_ref − x. This is the map's own unroll, and depth is along the face's normal, as `headband._radial_w` measures it.
- **`strokes`**: every stroke of `design()`, with its kind, tag, tool (T2), depth, its points in map x/y, the same points on the face in band frame (`band_xyz`) and the outward normal there. A line says whether it is closed. A stroke cut shallower for thin skin keeps `capped_from_depth`.
- **V-carves** (the four-point stars and the swords' spikes) also carry `t2_paths` and `t2_floor_outline`. A V-carve is every T2 position inside its polygon whose cut stays inside it ("Rendering"). Every such position is covered by one on the polygon's medial line with at least as much room, so the cut is the T2 run down each corner's medial line, from where its flat first fits (depth 0) to where the room reaches the flat's radius plus d tan 15. The depth at each point is min(d, (room − 0.15) / tan 15), linear between the points to 0.0005. Past that point every tool centre with that much room goes the full depth. That region is `t2_floor_outline`: for a spike it is the polygon's sides moved in, and for a four-point star it is sampled every 0.25° round the core.
- **`land_fills`**: as `layout.land_fills` (kind, centre, floor depth, wood cut), each with the pocket it belongs to.
- **`land_fill_pockets`**: the map's fills are the T2's opening on the pixel grid, so every fill is the T2 at some pixel centres, each at the deepest it goes there without cutting past the map. At each fill's floor depth those centres make a pocket. `tool_centre_outline` runs through its outermost centres, in steps along the grid and its diagonals; the T2's centre covers it at the pocket's depth. plate1 and plate1_short each have three holes in their pockets (`tool_centre_holes`), inside the wands' seven-point star.
  - **Diagonal steps.** Between two pixel centres, a diagonal step brings the T2 nearer some pixels than either centre does, so it can cut past the map there. Where that is more than 0.01, the outline goes round the step's inner corner (a centre of the pocket) instead. This happens 8 times, all in the keystone's pockets 26 to 29; without it those four pockets cut 0.0131 past the map.
- **`land_fill_edge_moves`**: centres at other depths, round the pockets' edges, added as short lines and plunges, most useful first, until the map is nowhere more than 0.01 deeper than the moves. A line that would cut past the map by more than 0.01 between its centres is split into a plunge at each centre (none needs it now). There are 180 on the keystone, 73 on plate2 and none on plate1 or plate1_short.
- **`land_fill_stats`** gives the match both ways. The map is at most 0.0098 deeper than the moves (plate2), and the moves at most 0.0056 deeper than the map (keystone and plate2). `band_stars_strokes.py` stops if either is over 0.01.
- **L covers** are the R strokes mirrored, x to w − x, in the L map's own frame, with 3D from the L STL. That frame comes from the L STL itself, so the L engraving sits within 0.010 (plate1), 0.006 (plate2) and 0.003 (plate1_short) of the exact mirror of R along the band. This is the half-pixel the map's width is rounded to; the L maps were always the R maps flipped on that grid.

### The build: B-rep

Every T2 cut is built as a solid, all of them are fused, the union is bent onto the face, and it is cut from the blank solid. The result is one valid solid per cover.

- **Flat first.** The cuts are built in a flat copy of the map: x and y on the map, z up from the face. Every tool runs from its depth to 0.2 over the face.
  - A line is its polyline's outline, offset by the flat's radius (0.15), drafted out 15° up (OCCT's draft prism). That is exactly the T2 run along it, with the round ends the T2 leaves. A closed ring is that, less the island inside, drafted in.
  - A plunge is a frustum.
  - A pocket or a fill pocket is a region the T2's centre covers. Its cut is the region's own prism plus the T2 along every convex stretch of its outline. This is exact: a point the T2 reaches from inside the region is either over the region or reached from the point where the line to it leaves the region. A convex region is one draft prism. A draft prism of a concave outline fails where the draft closes a notch, so it is not used for those.
  - A V-carve is the convex hull of the T2 at each pair of points along its medial lines, plus its floor region. The floor region is the region's prism, the T2 along each straight side, the T2 swept round each arc at a reflex corner (a revolve of the T2's half-section) and the T2 at each joint. The hulls are polyhedra: the T2's circles as 64-gons round the outside, grown 0.1 % so their facets never just touch an exact cone on the same axis.
  - The pockets are the design's 12- and 16-gons, as the map draws them, not circles. They differ from a frustum by up to 0.007 at R0.2.
- **Fusing.** One fuse of every tool at once took 346 s on plate2 and came out invalid; it also dropped tools without saying so. So tools whose boxes touch are fused in groups, two at a time, and the groups, which do not meet, are only gathered. If a merge of two big partial unions fails, that group is fused one tool at a time. Each boolean is tried at fuzzy 1e-5, then 1e-6, 1e-4 and none. Then the union's depth is read at every pixel centre and compared with the same tools drawn by an independent renderer. A tool the boolean dropped shows there and is fused in again, from a copy kept before any boolean. Between 0 and 4 tools a cover were fused in again; no group had to go one tool at a time. The flat union matches its tools to 0.0042 everywhere.
- **The wrap.** The flat union's faces are made B-spline (ShapeCustom), refined to spans of 0.2 mm, and every pole is sent through the map's mapping: x to arc length along the face, z along the face's normal. Each edge's curve is made a B-spline in the same parameter and bent the same way. The bent surfaces lie within 6e-5 of the exact mapping. Edge tolerances come out at most 0.0006, except one vertex of the keystone's flat union at 0.014. It sits 0.2 over the face, where the cut takes no wood, and comes from a fuse that needed a looser fuzzy value. The engraved STEPs read back with every tolerance under 0.0001.
- **The cut.** The blank is `headband.wood_cover_parts()`'s own solid. Before anything, `band_stars_cad.py` exports it with headband.py's own `export_stl` settings: all seven are byte-identical to `headband/stl/wood_<cover>.stl`, the files `band_stars.py` measured. If one were not, it stops.
- **Meshing.** The STL is meshed from the STEP as read back, to an absolute deflection, at 0.5 rad. build123d's `export_stl` takes its tolerance relative to each edge's size: the blanks' STLs, made that way, have chords up to 26 mm long on plate2's flat lead-groove roof. Meshed straight from the boolean's result, the keystone's outer face came out up to 0.03 under its surface whatever deflection was asked; meshed from the STEP as read back it comes out right.
  - **Measured, not trusted.** OCCT's mesher does not always hold the deflection it is asked for on a B-spline face, and asking for less does not always help. At 0.004 the keystone's back lay 0.024 off its surface; plate1_short_L at 0.002 had a face 0.014 off. So every triangle's centroid and edge midpoints are measured against its face's own surface: at the same point in the face's parameters, which bounds the distance from above, and projected onto the surface where that bound is over the limit. The deflections 0.004, 0.0035, 0.003 and so on are tried in turn until every triangle lies within 0.005 (`STL_TOLS`, `STL_LIMIT`). At each deflection a shortest edge of 0.02 is tried first, then the mesher's own (`STL_MINSIZES`); the 0.02 leaves far fewer slivers (next bullet). The covers end at 0.003 or 0.0035.
  - **Self-crossings.** The STLs are closed and consistently oriented, but not quite free of self-crossings. At the bottom end corners, where the lower lip meets the end rolls, the mesher leaves sliver triangles folded over their neighbours. The first CAD pass, meshed at 0.004 with the mesher's own shortest edge, had 67 such pairs on the keystone and 66 on plate1 by the first count, which took only pairs sharing no corner (its checker counted 91 and 82). Now every kind is counted: pairs sharing no corner, pairs sharing one corner where the edge opposite it passes through the other, and pairs sharing an edge that are folded back onto each other. There are 7 on the keystone (2, 2 and 3 of those kinds) and 12 on each plate1 (3, 4 and 5), at band z −7.32 to −6.96, 3.1 mm or more from the footprint on the map, and none on plate2 or plate1_short. headband.py's blank STLs have the same kinds at the same corners: 46 pairs on the keystone (29, 2, 15) and 45 on each plate1 (30, 4, 11), none on the others. Flipping the folded pairs' shared edge, judged against the surface's normal, fixed only 6 of 24 on the keystone, and finer meshes made more, so the few left stay. Check d counts them and fails if any is in the engraving.
  - Where V-carve walls meet at a single point on the face (a four-point star's reflex corners), the mesher leaves 3 to 6 triangles whose corners coincide in float32. They are left out of the STL, which closes it.

### What is approximated

- **Land fills: nothing.** The CAD cuts every fill pocket on its outline exactly as the JSON gives it, and every edge move (`EDGE_MOVES` and the 0.03 smoothing are gone). A fill pocket or edge move that would add less than 0.002 anywhere would be left out; none is.
- **V-carves:** the hulls lie up to 0.0007 outside the T2's true hull (64-gons round the outside, grown 0.1 %). The CAD follows the JSON's medial paths to 0.002 in depth, so the medial ridge of a four-point star may be up to 0.002 deeper than the map.
- **The wrap:** within 6e-5 of the exact mapping.
- **The STL:** every triangle within 0.005 of its surface, measured. The STEP has no faceting.
- Every cut is square to the face, to the map's depth, as the map draws it. The tilt is CAM's business ("Tilt").

### Checks (every number is in each `band_stars_cad_<cover>.json`; all pass)

| cover | STL triangles | floors / surface off the map (allowed 0.01) | walls: largest, 99th percentile, pixels outside the map's 3 × 3 range | footprint pixels that differ (more than 1 px off) | cut volume, CAD / map | least wood: along the normal / read band_stars' way / the JSON's |
|---|---|---|---|---|---|---|
| keystone | 176,524 | 0.0016 / 0.0036 | 0.013, 0.004, 0 | 45 (0) | 40.882 / 41.007 (−0.30 %) | 1.968 / 1.710 / 1.711 |
| plate1 R | 132,668 | 0.0013 / 0.0037 | 0.012, 0.006, 0 | 69 (0) | 26.507 / 26.552 (−0.17 %) | 1.285 / 1.261 / 1.261 |
| plate1 L | 132,966 | 0.0012 / 0.0037 | 0.012, 0.006, 0 | 67 (0) | 26.506 / 26.552 (−0.17 %) | 1.286 / 1.261 / 1.261 |
| plate2 R | 80,304 | 0.0015 / 0.0035 | 0.011, 0.005, 0 | 30 (0) | 17.855 / 17.876 (−0.12 %) | 1.297 / 1.265 / 1.265 |
| plate2 L | 80,948 | 0.0015 / 0.0035 | 0.012, 0.005, 0 | 22 (0) | 17.855 / 17.876 (−0.12 %) | 1.296 / 1.265 / 1.265 |
| plate1_short R | 110,194 | 0.0012 / 0.0035 | 0.012, 0.006, 0 | 52 (0) | 22.980 / 23.023 (−0.19 %) | 1.299 / 1.258 / 1.258 |
| plate1_short L | 113,944 | 0.0012 / 0.0031 | 0.014, 0.005, 0 | 59 (0) | 22.980 / 23.023 (−0.19 %) | 1.298 / 1.258 / 1.258 |

| cover | deflection, shortest edge | most a triangle lies off its surface | self-crossing pairs (the blank STL's) | STEP |
|---|---|---|---|---|
| keystone | 0.003, 0.02 | 0.0050 | 7 (46) | 49.7 MB |
| plate1 R / L | 0.0035, 0.02 | 0.0050 | 12 / 12 (45 / 45) | 25.6 / 25.5 MB |
| plate2 R / L | 0.0035, the mesher's own / 0.02 | 0.0050 | 0 / 0 (0 / 0) | 19.5 / 19.4 MB |
| plate1_short R / L | 0.0035, 0.02 / 0.003, the mesher's own | 0.0050 | 0 / 0 (0 / 0) | 26.0 / 25.9 MB |

- **a. Depth against the map.** At every map pixel centre on the face a ray runs along the face's normal, from 1 mm out, into the engraved STL. Surface and floor pixels are those where the map is flat within 2 px (0.1 mm). Their depth is within 0.0016 (floors) and 0.0037 (surface, most of it the STL's own facets) of the map. The walls' median difference is 0.0001 to 0.0003, and the largest is 0.011 to 0.014: on a wall 15° off the normal, a facet 0.005 off the surface moves the depth along the normal about four times as far. No wall pixel lies outside the map's own range over its 3 × 3 neighbourhood by more than 0.01. Footprints (deeper than 0.005) differ by 22 to 69 pixels a cover, none more than one pixel off. No cut pixel lies outside band_stars' canvas. Measured in the review, not in the JSONs: the keystone's CAD matches its own mirror image to 0.009, as the map does, and each L cover matches its R flipped to 0.011.
- **b. Nothing else changed.** Every vertex of the engraved STL away from the engraving (the map's footprint grown 2 px, from 0.01 over the face to 0.7 under it) lies within 0.0005 of the blank: on its mesh made the same way, or projected onto its own surfaces where that mesh's chords are too coarse to tell. No vertex off the blank lies outside the canvas.
- **c. Volume.** The B-rep's cut (blank less engraved, both integrated to 1e-8) is 0.12 % to 0.30 % under the map's sum of depth × pixel area. About 0.1 to 0.2 points of that is the face's curvature: depth along the normal of a convex face sweeps less than its map area at the face. With that taken off the map, the CAD is within 0.09 % of it (keystone −0.09 %; plate2 +0.001 % and +0.003 %). The default volume integration was 1.5 mm³ off on a blank, so it is not used. The STL's ray depths summed over the cut pixels, curvature taken off the same way, agree with the B-rep to 0.04 mm³.
- **d. Closed and valid.** Each B-rep is one valid solid. Each STL has every edge in exactly two triangles, each way once, and no zero-area triangle. Every triangle lies within 0.005 of its surface. Self-crossings of every kind ("Meshing") are counted on the engraved STL and on the blank STL, split by how many corners each pair shares. The engraved STLs have 0 to 12 a cover, the blanks 0 to 46, and none is in the engraving: no corner of a crossing pair lies in the footprint grown 2 px.
- **e. Least wood, on the engraved STL.** Along the normal, from the engraved surface to the first surface below that faces the head, it is 1.285 to 1.968: over 1.2 everywhere. Read the way `band_stars.py` reads it on the same STL, it is within 0.001 of each JSON's `least_wood_left_mm`, and at the JSON's point the CAD's depth equals the map's (0.6). The two ways differ because of what is described next.
- **f. The STEP** reads back as one valid solid, its volume within 0.009 mm³ of the B-rep's (0.0001 on plate2). The files are 19 to 50 MB.
- **g. The JSON rendered back.** An independent T2 renderer, written in `band_stars_cad.py` from the T2's profile alone, draws every move of the JSON (fills unsmoothed, every edge move) on the map's pixels. Every move's own points reach its depth within 0.01 ("strokes reach their depth"): the strokes, the fill pockets and, since the review, each edge move (180 on the keystone, 73 on each plate2). Nowhere is the map deeper than the render by more than 0.0098, and nowhere the render deeper than the map by more than 0.0056.

### Found: band_stars' least wood is cautious

`band_stars.py` reads the skin from the blank STL by interpolating each head-facing triangle's corner depths across the map. That is right for a surface that follows the face. The lead groove's roof does not: on plate2 it is one flat plane in the solid, and the blank STL meshes it as triangles 26 mm long. Between its corners the plane lies up to 0.53 deeper than the map assumes. At plate2's least-wood point the true skin is 2.397, not 1.865. The other covers show the same at their JSON's point: 3.404 against 2.311 on the keystone, 2.269 against 1.861 on plate1, 2.402 against 1.858 on plate1_short. So the JSONs' `least_wood_left_mm` (1.711 / 1.261 / 1.265 / 1.258) understate the wood. On the engraved solid the least is 1.968 / 1.285 / 1.297 / 1.299, at other places. Nothing needs changing: the rule held with margin under the cautious reading.

### Not done

- **Fusion:** nothing is imported and nothing is saved. That is the main session's step: `fusion_reimport.py`, for the seven `wood_*` names and `assembly_v4`.
- **CAM is not started.** `band_stars_strokes.json` is its input. Per "Tilt", put the tool's lowest point at the map's depth and follow the strokes.
- The STEPs are B-spline throughout, because the wrap bends B-spline poles, so they are large (19 to 50 MB).

### Fixes after review (2026-12-02)

Two checkers read the first CAD pass and found twelve defects, all minor. All twelve were real, and this pass fixes them. The first pass's files are kept in `superseded/cad_review_fixes/` folders beside each changed file (here, `../headband/stl/engraved/`, `../headband/step/engraved/`, `../headband/stl/placed_for_fusion/`, `../headband/docs/`, `../headband/docs/next-pass/` and `../master/docs/`).

- **Fill corners.** The first pass simplified the fill pockets' outlines to 0.03 and left the edge moves out. Its walls at the square-cut fill corners came out up to 0.174 shallower than the map on the keystone and 0.150 on plate2. Part of that was the simplifying, not only the edge moves: it pulled pocket edges in by up to 0.029, so the keystone's CAD was 0.084 off its own mirror and plate2_L 0.104 off R flipped. Now the CAD cuts the outlines exactly and every edge move: walls within 0.014, mirrors within 0.011 (check a).
- **The strokes file cut past the map.** The keystone's moves were up to 0.0131 deeper than the map, over the file's own 0.01. The cause was four fill pockets, not the edge moves: their outlines' diagonal steps. Those 8 steps now go round their inner corner ("The strokes file"), and the moves are within 0.0056.
- **Faceting.** The claimed 0.004 did not hold: the keystone's back was 0.024 off its surface, and other covers up to 0.0064. Every triangle is now measured and the mesh made finer until all lie within 0.005 ("Meshing").
- **Self-crossings.** "Closed" was true, but the STLs were not free of self-crossings: 67 pairs on the keystone, 66 on plate1. Now 0 to 3 a cover by that count (0 to 12 counting every kind, since the second review), none near the engraving, and counted in check d ("Meshing").
- **A NaN in every check JSON** (the curvature-corrected volume from the ray depths), which also made the files invalid JSON. It is now summed over the cut pixels, and the JSONs are written strictly.
- **Check g** did not test the edge moves' own points. It does now.
- **Docs:** the master's handoff still said nothing was in CAD; the headband handoff's run order left out paths; `fusion_reimport.py`'s README pointer was one folder short; the three-proposals section did not point here; three code comments gave reasons instead of pointing here.
- **`__pycache__`:** the first pass left two caches in this folder and did not say so. The run order now uses `-B`.

The engraved covers now have more triangles (keystone 176,524, was 135,932), so `assembly_v4.stl` has 768,290 (was 653,206).

### Fixes after the second review (2026-12-02)

Two more checkers read the fixed pass and found six defects, all minor. All six were real, and this pass fixes them. The files before it are in `superseded/cad_review_fixes_2/` folders beside each changed file (the same folders as above).

- **Self-crossings were under-counted.** Check d counted only pairs that share no corner. It now also counts pairs that share one corner and pairs folded back over a shared edge, and gives the split. The keystone has 7 (was given as 2) and each plate1 12 (was 3); the blanks 46 and 45 (was 29 and 30). None is in the engraving. The "in the engraving" count now counts pairs, not their corners. The STLs and STEPs are unchanged.
- **Docs:** check d's text gave 0 to 3 a cover for the blanks too; "Found" gave the keystone's least wood as 1.967 (it is 1.968); the stars section still said Kai had not seen the solid-pointed figures, and the top of this README still said the cover plates were next. The master handoff's to-do item 5, its question 10 and its folder table still said the cover plates were not started. The headband handoff's paragraph on `placed_for_fusion.py` left out the three engraving scripts that must run after `headband.py`.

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

**2026-12-02: Kai picked the stars, without a border:** "I like the star one, but without any kind of border. I don't like the border look on any of them." It is built in "Band covers: stars, without a border", above, with the stars checker's two blocking defects fixed and 1.2 of wood kept under every cut, and then a second time with what two more checkers found in it. Its sheet is `band_stars_borderless_sheet.png`. The same day Kai said "Yes, into CAD", and it is now cut into the seven covers' CAD files: see "Band covers: stars in CAD", above. The rays and lattice families, and the sheet below, are left as they were.

    ~/.local/share/crown-gaze-venv/bin/python -I -B graphics/engravings/band_covers_sheet.py   # about 10 s

**Do not rerun it.** The 2026-12-01 sheet was drawn from the framed stars maps, now in `superseded/stars_with_frame/`. `band_covers_sheet.py` reads `band_stars_<cover>.png/.json` by name, and those are now the borderless maps, so a rerun would put them under the framed version's notes. If it must ever be rerun, point its stars row at `superseded/stars_with_frame/` first.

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
