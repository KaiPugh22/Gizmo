# Pendant inlays: 2 mm aluminium in the oak front's two panels

Kai, 2026-12-13: "it would be cool if we could do some engravings for ... the recesses in the pendant where 2mm
aluminium could be put. Maybe make them recesses."

The milled oak front (`../README.md`, "Machining the front shell", cut 2026-12-02) has two inset panels, one above
the window and one below, 2.0 deep so that a metal plate can be set into each. This folder has three things:

- the two inlays' outlines, drawn from the panels as the program cut them;
- four engraving proposals, as **depth maps only**;
- where the inlays fit on Kai's 2 mm offcuts.

**Status.** Nothing is cut and nothing is in the Fusion master. The engravings are not in any STEP. No G-code is
written: Kai picks a proposal first.

**CNC (2026-12-13):** Kai picked D for both inlays; the Z1 program, its checks and setup sheet are in `../../../cnc/pendant_inlays_alu/` (README there).

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/inlays/inlays.py       # ~10 s: as-cut panels, inlays, stock
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/inlays/engravings.py   # ~3 s: the four proposals
```

`inlays.py --measured "bottom=WxH,top=WxH"` draws the inlays from caliper readings on the oak instead of from the
program (see "Measure before cutting"). `--allow` changes the fit.

| File | What it is |
| --- | --- |
| `as_cut.png` | each panel as the program cut it, the drawing over it (blue), and the inlay (red) |
| `inlays.json` | every number below: panels as cut and drawn, the inlay outlines in the pendant's frame and their own, the stock plan |
| `step/inlay_top.step`, `inlay_bottom.step`, `inlays.step` | the inlays placed in the pendant's frame (pendant.py's), sitting in the panels, z 10.3 to 12.3 |
| `stl/inlay_*.stl` | each inlay flat, in its own frame |
| `proposals.png` | the overview: A, B, C, D |
| `proposals/proposal_<P>.png` | one set: the oak front as worn with both inlays shaded in place, and the two depth maps |
| `proposals/<P>_top.png`, `<P>_bottom.png`, `_mask.png`, `<P>.json` | the depth maps (house convention, below), and every feature and check |
| `stock.png` | where the inlays go on the 100 × 100 blank and on the L's leg |

## The panels as cut

`inlays.py` reads `../nc/pendant_1_front.cnc`, the face side. That program was posted by Fusion, and the oak front was
cut from it.

- **Operation 1** faces the top to Z −3.1.
- **Operation 2, "Inset panels"**, cuts both panels with T1. The header gives T1 as the 3.175 flat O-flute.
  - Each panel goes in on a helix to −4.1. Three offset loops clear it, the outermost being the wall pass. Then the
    same again at −5.1.
  - No stock is left for finishing, and there is no separate finishing pass.

The script expands every move, arcs included, at 0.02 mm. It then measures each panel in two ways.

- **Analytically:** the outermost path's extents plus the tool's radius give the size. The distance from each box
  corner to the nearest point on the path gives the corner radius.
- **Swept:** it sweeps a 3.175 disc along the moves on a 0.01 grid. This checks the analytic numbers, and checks that
  the walls are the same at the top as at the floor and that the floor is cleared.

Pendant frame: x = X − 44.95 and y = Y − 16.8. The shell is centred on the 89.9 block and starts 16.8 from its front
edge.

| Panel | As cut (program) | Drawn (`step/pendant_front_machinable.json`) | Difference |
| --- | --- | --- | --- |
| bottom, y 3.5–17.1 | 38.701 × 13.605, R2.00, 2.000 deep | 38.700 × 13.604, R2.0 (`INLAY_R`), 2.0 deep | +0.001 each way, centre 0.000 |
| top, y 91.8–104.9 | 38.701 × 13.101, R2.00, 2.000 deep | 38.700 × 13.100, R2.0, 2.0 deep | +0.001 each way, centre 0.000 |

- **The program matches the drawing.** The 0.001 differences are the post's rounding.
- **The walls are vertical:** the outline is the same at −3.1 as at −5.1, to the 0.01 grid.
- **Both floors are cleared:** no cell inside the outline was missed.
- **The corners measure 2.0008 to 2.0032.** The path's corner arcs are R0.413 plus the tool's 1.5875.
- **The depth is exact:** the facing's last pass is at −3.100 and both floors are at −5.100.

**What the program cannot tell, and the wood might:**

- **The cutter's real diameter and runout.** Fusion compensated in the computer, so a cutter that cuts 0.02 small
  makes the panel 0.02 smaller each way, and runout makes it bigger.
- **Fuzz on the oak walls.**
- **Sanding.** Any sanding of the face after cutting makes the panels shallower. The shell's README allows 0.5 off the
  face, which would leave the panels 1.5 deep.

## The inlays

Each inlay is the as-cut panel less **0.08 a side**. Its corners are **R2.0**, the panel's own radius. It is **2.0**
thick: the sheet, which Kai measures at 1.95 to 2.05.

| Inlay | Size | Centre (pendant frame) | Gap at the sides | Gap across each corner |
| --- | --- | --- | --- | --- |
| top | 38.541 × 12.941, R2.0 | (0, 98.350) | 0.08 | 0.097 |
| bottom | 38.541 × 13.445, R2.0 | (0, 10.302) | 0.08 | 0.098 |

Placed, the inlays do not intersect the oak front's STEP: the intersection is empty. The two inlays are not
interchangeable. The bottom one is too tall for the top panel, and the top one would leave a 0.66 gap in the bottom
panel. Mark which is which, and which edge is up, before they come off the tape.

### Fit: why 0.08 a side

- **A glue line.** Epoxy wants 0.05 to 0.1 to wet both faces, and squeezes out of anything tighter. Thin CA would take
  less, but it grabs before the plate is pressed flat.
- **The oak moves; the aluminium hardly does.** The grain most likely runs along the pendant (shell README, "Wood"), so
  the panels' 38.7 is across the grain. Oak moves about 0.3 % across the grain for each 1 % change in moisture, which
  is about 0.12 mm over 38.7.
  - The 0.16 of total clearance takes about 1.3 % of drying before the wood touches the plate.
  - It was cut in December, in heated rooms, so it is likely near its driest already. The more likely movement is
    swelling, which opens the gap. Along the grain (13 mm) the movement is negligible.
- **The two machines' tolerances.** An aluminium outline cut with a finishing lap (as `../../../cnc/wing_blades/`
  does) holds about 0.02 to 0.03. The oak wall is the cutter's size give or take its runout.
  - With 0.03 a side, one bad tolerance would stop the plate going in.
  - At 0.08 a side the line is a hairline. Tinted epoxy (black or bronze) makes it read as meant.
- **The corners use the panel's radius, R2.0, and not the 1.92 that an exact 0.08 offset would give.** So the corners
  can never touch first: the gap across a corner is 0.097.

### Flush

The panels are 2.000 deep by the program, the sheet is 1.95 to 2.05, and a pressed epoxy line adds about 0.03 to 0.05.
So the plate sits anywhere from 0.02 below the oak to 0.10 above it.

1. Glue with the plate pressed down by a flat block over waxed paper.
2. If it sits proud, sand the aluminium flush on a block. First tape off or seal the oak: aluminium dust greys open oak
   pores.

Every engraving here is at least 0.20 deep, so 0.1 of flushing still leaves every feature. Only the tips of B's and D's
rays (0.20) would fade further, and they are meant to fade.

### Measure before cutting

The numbers above are the program's.

1. Before cutting aluminium, measure each panel on the oak with calipers: width, height, and depth at the middle.
2. Rebuild with `--measured` if any size differs from the program's by more than 0.02.
3. If the depth is under 1.95, say so. The plate would then stand proud, and the inlay program would need to face its
   back.

## Engraving proposals (depth maps only)

The overview is `proposals.png`. Each set shows the top inlay and the bottom inlay. They are drawn at true size on the
inlay outlines, with no border or frame lines.

The style follows the crown's adopted engravings:

- **design A:** the arms' suit figures and the hub covers' crescent and star (`graphics/engravings/`);
- **the band covers' star chart**, borderless;
- **the wing caps' fan B**, a four-point star with tapered rays (`../../wings/README.md`).

| | Name | Top inlay (above the window) | Bottom inlay (below the window) | Tools |
| --- | --- | --- | --- | --- |
| **A** | star chart | an asterism of five four-point stars on short chords, small stars and dots, as on the band covers | the hub covers' crescent and star (their proportions, 4.6 / 3.9 / 1.1, star 2.4 at 8.2), small stars trailing off both ways | T2 only: stars filled 0.45 (small ones 0.35–0.40), chords 0.25, dots 0.30 |
| **B** | the card shines | a four-point star on the window's edge with 13 tapered rays fanning up and out, long and short in turn | the same, fanning down: the light comes out of the card on both sides | T2 only: star filled 0.45, rays 0.50 at the star to 0.20 |
| **C** | the eye and the four suits | an eye whose lids cross at the corners; the iris a flat T1 ring 0.40 deep round a pupil left standing; a four-point star each side | wands, swords, cups and pentacles, design A's figures at R4.0 | T2 lines 0.40, stars 0.45; T1 for the iris |
| **D** | pierced moons and sun (the inlay itself carries the design) | the triple moon in time order: waxing crescent, first quarter, the full moon **cut through** so the oak floor shows, last quarter, waning crescent; the lit part is cut and each dark limb is a fine line | the sun **cut through**, with 16 tapered rays | T1 holes 6.35; T2 lit parts 0.45, limbs 0.20, rays 0.50 to 0.20 |

Notes on the designs:

- **B is a fan from the window.** The star sits at the panel's edge nearest the screen, so both fans start from the
  card.
- **C's suits read left to right as the crown's arms do from in front.**
  - Wands (diagonal R) is outermost on the viewer's left. Swords (straight R), cups (straight L) and pentacles
    (diagonal L) follow.
  - The pendant faces out the same way as the crown, so the pendant's left (seen from in front) is the wearer's right.
- **C changes design A's figures in three small ways**, so that no metal between two separate strokes is under the
  0.35 rule:
  - the cups' bowed chords stop at each point's ring, leaving a small disc standing inside it;
  - the wands' rays run 0.86 R to 1.06 R (0.80 to 1.00 in design A);
  - the pentacles' two rings are 1.15 apart (0.95 in design A). This gives the solid points 0.35 to the outer ring.
- **D's holes are 6.35, one T1 lap at r 1.5875.**
  - One lap clears the whole hole, so no slug is left loose on the tape.
  - The oak behind is the panel's own floor, 2 mm down, so keep glue off the holes' footprint: glue a band round the
    edge only.
  - D's top is the High Priestess's triple moon, extended to five phases.

**Rules, checked on every map** (`proposals/checks.json`; all eight inlays pass):

| Rule | Value | Least found |
| --- | --- | --- |
| every cut's surface edge inside the inlay outline | 1.0 | 1.025 (B, D rays), 1.075 (A) |
| metal between two separate cuts | 0.35, as the aluminium wing cap | 0.44 (C), 0.48 (A, B), 0.55 (D) |
| depth | 0.2 to 0.6; only D's two holes go through | 0.20 to 0.50 used |
| T1 pockets and holes reachable by the 3.175 cutter | all of it | 0.000 mm² unreachable (C's iris, D's holes) |
| D's holes | 3.4 to 6.35: room to helix, and no slug | 6.35 |

**Thin metal inside one figure** is reported and is not a rule. Where two strokes of one figure converge, the metal
between the two V grooves narrows to nothing. Every V-cut pentagram does this at its points, and design A's arms leave
0.15 there.

- It is nil on A, B and D's bottom.
- It is 0.04 mm² at the crossing of C's eyelids, and 0.015 mm² on D's top.
- On C's suits it is 1.8 mm² in all, the largest piece 0.17 mm² at a pentagram's point.

**Depth-map convention** (as `graphics/engravings/README.md`):

- 16-bit, 0.05 mm a pixel, in the inlay's own frame seen from the front, with y toward the neck.
- White is untouched, and black is 1.0 deep or more. A through hole is black in the map and 0 in `_mask.png`.
- Widths follow the cutter:
  - T2 (30° V, 0.3 tip) is 0.3 + 0.536 d wide;
  - T1 cuts flat with square walls, and every inside corner is R1.5875 or more.

Kai picks one (or mixes a top from one with a bottom from another; each inlay stands alone). The engraving CAM is then
written from that set's `<P>.json` strokes, following the maps.

## Stock: Kai's 2 mm aluminium

See `stock.png`. Each inlay is cut out with a 3.175 channel round it, held by tape only, with every cut 1.5 inside the
stock's edge. The outlines are 9.2 apart, so the waste stays one piece, as in `../../../cnc/wing_blades/`.

**Recommended: both inlays on one 100 × 100 blank, in its front-left corner. One setup, one program.**

- Both lie long along X. The bottom inlay is at X 4.675–43.216, Y 4.675–18.120. The top inlay is at X 4.675–43.216,
  Y 27.320–40.261.
- The cuts stop at X 46.4 and Y 43.4. Clamp only at X ≥ 49.4 or Y ≥ 46.4.
- **For the cut, the program's clamp line governs:** X ≥ 49.6 or Y ≥ 46.6, in its header and setup sheet (`../../../cnc/pendant_inlays_alu/`). It is 0.2 further out because the roughing channel runs 0.15 off the outline for the finishing lap.
- **Measure the panels' depth too.** The program cuts the engraving deeper by what is sanded off the face after glue (sheet − depth + 0.04), so rebuild it with `--depth` once the depth is measured (its README, "Review fixes, 2026-12-13").
- The rest of the blank stays one L, 100 wide by 56.6 deep along the back plus a 53.6 × 43.4 strip at the right.

**The L's leg (28 × 82) takes one inlay, not two.**

- One needs 22.8 × 47.9 of it.
- Two end to end need 95.6, or 89.6 even with one shared channel and no web.
- The leg has 82, or 85.4 counting the foot from where the left lower cam plate's cuts stop (Y 42.6).
- If the leg is used, the other inlay still goes on a blank, so the blank gets cut either way. The leg saves nothing
  and costs a second setup. Keep the leg as the clamp place and spare it is.

## Program plan (outline only, no G-code yet)

These are the rules of the opencamlib-cam skill (`carvera-z1/docs/toolpath-strategy.md`). They are built the way
`../../../cnc/wing_blades/cams_nc.py` builds its 2 mm plates, and checked by its `text_rules` and `hmap_check.py`.

- **Setup.** Z0 on the sheet's top and XY0 at its front-left corner. X-Fasten tape goes under the whole sheet, on a
  flat sacrificial board. The first XY rapid after each M6 runs at Z20, so clamps stay well under that.
- **1. T2, the 30° V: the engraving, one inlay at a time, nearest feature first.**
  - Filled shapes are V-pockets in 0.2 levels. Lines follow their depth along the stroke, tapers included.
  - Aluminium engrave preset: S12000, F500, plunge F200.
- **2. T1, only for C or D.**
  - C's iris: two laps at r 2.3375 and 2.4125 round the pupil, 0.2 a level to 0.40, F500.
  - D's holes: helix r 1.5875 at 0.1 a turn, F300, through to −2.15, with a full turn at the bottom.
- **3. T1: the outlines, LAST.**
  1. Rough each inlay's channel to −0.5, −1.0 and −1.5 at F500, leaving 0.15.
  2. Free both inlays level by level: −1.75, −2.0, −2.15 (0.15 into the tape).
  3. One finishing lap each at full depth, F1200 and S10000, to size. The 0.08 fit depends on this lap.
  4. Ramp in along the contour and climb-mill.
- **Text and safety rules.** Comments are one plain `( )` at the line's end. After M6 there is no Z move before the
  first XY move. The first descent is a feed. No rapid comes within 0.3 of material. Z feed ≤ 600 (200 used),
  F ≤ 1200, S ≤ 13000. The zero-off audit (XY ± 0.5, Z 0.5 low) must put no rapid into material. Arcs under 0.05 are
  written as lines (no sliver arcs).
- **By hand:**
  - deburr the outline edges, but do not round them, or the glue line shows;
  - mark the back "T"/"B" and an arrow toward the neck;
  - try each inlay in its panel dry before glue.

## Not done, or assumed

- **No G-code.** The engraving is in no STEP and nothing is in the Fusion master.
  - The inlays' STEP is placed in the pendant's frame. It can be linked in the master next to the milled front, but
    only when Kai asks (`../../master/fusion_master.py`, stage `pendantmilled`).
- **The panel sizes are the program's, not a measurement of the oak.** See "Measure before cutting".
- **The wood back** Kai also asked for (2026-12-13) is not part of this folder.
- **Not measured, only judged from the maps:** how the 0.20 ray tips and C's small pentagram points read at arm's
  length.
