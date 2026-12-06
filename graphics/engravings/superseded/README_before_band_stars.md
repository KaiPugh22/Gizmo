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
