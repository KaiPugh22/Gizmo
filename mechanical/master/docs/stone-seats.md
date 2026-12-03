# The four tumbled stones' seats, as printed and tried

2026-11-27. The master's stone cradles were ellipses. The eye project's
traced prong carriages have now been printed and tried: on the v12 plate
(2026-11-26) the purple, grey and green holders were "a complete success", the
yellow "pretty close"; the yellow rebuilt narrower on the second test plate
(2026-11-27) "fitted well". This brings exactly those seats across.

Tool: [`../tools/stone_seats.py`](../tools/stone_seats.py), run with the gaze
venv (stones.py needs matplotlib). Output:
[`../stone_seats.json`](../stone_seats.json) and
[`../stone-seats.png`](../stone-seats.png). Every number below is from a run
of that tool unless it says otherwise.

![the four cups from the front](../stone-seats.png)

## 1. Which stone is "purple"

The pink one, `tum_pink`. The v12 plate carried four carriages, green, gray,
yellow and pink (`c2/stones/carriage_*.stl`, `plate.py`), plus the star and
moon bezels. Kai's verdict named purple, grey, green, yellow and the white
moon, so purple can only be the pink carriage. Its photograph (`1.webp`, the
one `trace.py` uses for `tum_pink`) shows a pale lilac, translucent stone. No
file calls it purple, so this is by elimination plus the photo.

## 2. What the seats are

The tool does not re-derive anything. It calls the eye project's own
`stones.traced()`, `angular()` and `carriage()` exactly as `stones.main()`
does, and for yellow it first applies `squeeze()` and `WIDTH` lifted out of
`test_plate/yellow_carriage.py` as written. It then reads the rings back off
the mesh `carriage()` returns. Those rings match the printed STLs
(`c2/stones/carriage_{green,gray,pink}.stl`, and
`test_plate/stl/carriage_yellow_v2.stl`) to under 0.0001 mm.

What `carriage()` builds, for every stone:

| | what it is | value |
|---|---|---|
| stone | the trace, closed with a 2.0 mm disc, then its star-shaped hull on 240 rays about its box centre (`angular`) | below |
| seat | the stone moved out 0.8 along each point's bisector (`offset`, FIT) | clearance 0.80 everywhere |
| wall | the seat moved out 1.6 the same way | outside wall = `outer` |
| floor | 2.0 thick, open under the stone through the seat shrunk by 3.0 (the LED aperture) | the stone rests on a 3.0 ledge |
| collar | a continuous wall 1.0 over the floor between the prongs | `seat_depth` 1.0 |
| prongs | four, centred at 45, 135, 225 and 315° about the stone's centre (over the shoulders, between the axes), 18° half-wide with a cos² rise; the top reaches 0.75 of the stone's thickness over the floor; the inner face leans in from the seat at the floor to 1.3 in at the top (lip 1.0 × PRONG_CURL 1.3) | `lip` 1.3 |

Per stone:

| | trace | thick | stone (box) | seat | outer | prong top over floor | best fit of the photo trace in the seat |
|---|---|---|---|---|---|---|---|
| green | `tum_green` | 11.0 | 19.36 × 26.23 | 20.96 × 27.84 | 24.18 × 31.06 | 8.25 | +0.71 |
| gray | `tum_gray` | 14.0 | 17.18 × 21.37 | 18.78 × 22.98 | 21.99 × 26.20 | 10.50 | +0.73 |
| yellow | `tum_yellow`, squeezed to 19.35 | 11.0 | 20.01 × 24.91 | 21.61 × 26.51 | 24.81 × 29.72 | 8.25 | +0.43 (the squeezed trace: +0.73) |
| pink | `tum_pink` | 13.6 | 18.60 × 25.19 | 20.20 × 26.79 | 23.41 × 30.00 | 10.20 | +0.70 |

The fit column is `stones.fits()` and agrees with MEASURING.md and the test
plate's README. The yellow seat is the master's present `STONES["yellow"]`
(21.6, 26.5).

## 3. Into the cradle's frame

**Turned, never mirrored.** `traced()` turns each outline so its longest
chord is on +y and its heavier side is at −x; that is the frame the printed
carriages were built in, and it is already the cradle's (+y the long axis,
seen from the front). The turn from "as photographed" (trace.py's frame:
image x right, y up) was found by fitting the closed trace before and after
`traced()` turns it. Every fit is a pure rotation (determinant +1, residual
under 1e-6):

| green | gray | yellow | pink |
|---|---|---|---|
| +80.65° | +158.50° | +175.00° | −173.96° |

Anticlockwise positive, seen from the front. This assumes the photographed
face is the good face, the one that faces out. That was not checked.

**Centred** on the stone's box centre, as `carriage()` centres it, so the
prongs keep their angles. The area centroid then sits within 0.6 mm of the
light tube's axis (green (−0.47, −0.35), the worst).

**Against the interface:**

| | green | gray | yellow | pink |
|---|---|---|---|---|
| Ø12 light tube inside the stone's outline by | 3.21 | 2.44 | 3.26 | 2.21 |
| floor left between the seat and the tube (the stone's ledge; the carriage's was 3.0) | 4.01 | 3.24 | 4.06 | 3.01 |
| M2 pilots at (0, ±8) inside the seat | yes | yes | yes | yes |
| pilot's edge to the seat wall | 3.54 | 2.05 | 4.31 | 4.27 |
| prong to pilot, in plan | 5.50 | 3.93 | 5.00 | 5.26 |
| cup's outside, radius min…max | 11.61…16.35 | 10.84…13.18 | 11.69…14.88 | 10.61…15.04 |
| cup past the Ø28 ring, at most | 2.35 | none (0.82 inside) | 0.88 | 1.04 |
| ring showing past the cup, at most | 2.39 | 3.16 | 2.31 | 3.39 |

The same for all four: 1.2 mm of floor between a pilot (Ø1.6) and the light
tube, and each pilot 1.0 inside the Ø19.6 spigot.

The carriage's own LED aperture could not come across: it is the seat shrunk
by 3.0, which puts the pilots inside it on green, yellow and pink (and one of
gray's). So the floor stays the master's, solid with the Ø12 tube, and that
leaves the stone at least the 3.0 ledge it had.

## 4. What the master copies

| | from the verified carriage | stays the master's |
|---|---|---|
| seat outline, 0.8 clear | yes, `seat` | |
| wall 1.6 | yes, `outer` (CUP_WALL is 1.6 already) | |
| collar height | yes, 1.0 (`seat_depth`), replacing CUP_SEAT 3.5 | |
| prongs: place, width, height, lean | yes, `prongs` | |
| floor thickness | | CUP_FLOOR 2.5 (the carriage's is 2.0) |
| floor opening | | the Ø12 light tube, not the 3.0-ledge aperture |
| fixing | | spigot Ø19.6, M2 pilots at (0, ±8) stopping 0.4 under the floor; not the carriage's ears |
| LED cap, wooden cover | | untouched, on hold |

## 5. The data

`stone_seats.json`: one entry per master colour with the fields asked for,
plus `prong_top`, `wall`, `fit`, `ledge_carriage` and the `checks` above.
Loops are closed, anticlockwise, no point closer than 0.05 to the next, no
self-crossings (all checked by the tool before it writes).

**Outer wall.** `offset()` moves each point along its own bisector, and on
these bumpy outlines the outer loop crosses itself in small swallowtails: 4
(pink) to 25 (gray) points of it. The printed part is the envelope, so the
tool cuts each swallowtail out at its crossing. No cut-out point lies outside
the result by more than 0.0001 mm. `outer` therefore has 215 to 236 points;
`stone` and `seat` keep `carriage()`'s 240.

**Prongs.** A prong's top rises and falls with angle, which one extrusion
cannot make, so each is given as stacked slabs, each at most 1.0 tall
(`PRONG_STEP`): 8 per prong for green and yellow, 10 for gray and pink. A
slab's plan is the prong's section at its mid-height: from the outer wall to
the leaning inner face, over the angles where the top stands that high. So
the stairs are within ±0.5 of the true top, and the lean within ±0.08.
Prong volume above the collar from 1.0 mm slabs against 0.1 mm slabs: green
289.2 against 288.6 mm³, pink 306.4 against 305.9. The slabs start at the
collar's top, 1.0. Below that the inner face leans in 0.16 at most, which is
left out, so there is slightly more room there, not less. Where an outer
swallowtail falls at a slab's end, cutting it moved the slab's edge by up to
0.10 mm (green). Slab loops are short, so they carry 116 to 240 points: below
the 200 asked for, to keep the 0.05 spacing.

## Taller jaws (2026-12-01)

Kai: "can you make the jaws of the stones a bit bigger? So I can like kind of bend them inwards if I need
to." `PRONG_EXTRA` = 2.0 stretches carriage()'s collar-top profile above the collar (`RIM`), so each prong
keeps its shape and its lean and stands 2.0 mm taller: green and yellow 8.25 → 10.25, gray 10.5 → 12.5,
pink 10.2 → 12.2 over the seat floor. Seats, outer walls, pilots and the light tube are unchanged; the
printed-STL deviation and the fit numbers come out as before. The old file is
`docs/pass7/stone_seats_before_jaws.json`.

## Not checked

- Which face of each stone was photographed. The turn assumes it is the good one.
- Where the green cup's 2.35 overhang points on its arm, against the ray, the
  engraving's end and the hub cover. Nothing in the master was built.
- Whether a fitted spline through every second point keeps the slabs' sharp
  corners. A polyline would be exact.
- Print orientation and support for the cup in the master's form (floor
  2.5 thick, spigot under it). The carriages were printed on their ears.
- Gray's notch at the top right is in the trace and in the printed seat. It
  was kept.
