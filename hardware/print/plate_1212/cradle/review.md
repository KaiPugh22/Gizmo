# Review of the two pink cradles (2026-12-12)

Independent check of `cradle_pink_led52.stl` (A) and `cradle_pink_led52_seat.stl` (B) against the mesh that printed
before, `../../crown_bits_1209/build/c2/print/parts/cradle_pink.stl`. My own scripts are in the scratch folder
(`/private/tmp/claude-501/s/983004606397/scratchpad/plate1212/cradle_review/`: `rev.py` for mesh health and
hole fits, `dist.py` for the surface distances, `jaws.py` and `thick.py` for the jaws). Nothing in this folder was
changed except this file.

**Verdict: pass.** No blocker or major. Both are fit for the plate as they are. Three minor notes follow.

## Mesh health (my code: vertex weld at 1e-6, edge-connected shells)

| | old | A | B |
|---|---|---|---|
| triangles | 21506 | 24688 | 25984 |
| finite | yes | yes | yes |
| shells | 197 | 197 | 197 |
| directed edges not matched exactly once by their reverse | 0 | 0 | 0 |
| shells with volume <= 0 | 0 | 0 | 0 |
| zero-area (< 1e-9 mm2) / index-degenerate / duplicate triangles | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| smallest triangle (mm2) | 1.6e-4 | 1.6e-5 | 2.2e-6 |
| volume, shells summed (mm3) | 2912.146 | 2902.014 | 2858.375 |
| bbox min / max | (-11.706, -15.003, 0) / (11.702, 14.993, 19.5) | same | same |

## Holes (least-squares circle fit to the section's points, 16 heights z 0.05 to 6.25)

- **LED bore:** old 4.999-5.000 (fit), A and B **5.200** at every height from z 0.05 to 6.25 (min/max radius within
  0.0003 of the fit), centred at (0, 0). It runs the full 6.3 to the seat floor.
- **Insert holes:** dia 4.000 at (0, +-6.800) in all three, present at z 5.3, gone by z 5.5 in all three (5.5 deep from
  the 0.1 start, unchanged).
- **Walls:** bore to each insert hole 2.20 (was 2.30); insert hole to the spigot's edge 1.00 (spigot r 9.80, unchanged).
- **Dot:** only in B. Fit dia 1.500 at (5.000, 0.000), present at z 0.05, 0.15 and 0.3, absent at 0.6, so 0.4 deep from
  the bed face. Absent in A and old at every height. It is 1.65 from the bore's edge, 5.69 from the insert holes and
  4.05 from the spigot's edge. It takes about 1.8 of roughly 255 mm2 of first-layer contact (0.7 %), and it
  is far inside the brim. It does no harm to strength or to the first layer.

## A against the printed mesh (30000 points each way, exact point-to-triangle distance)

- bore region (r < 2.75, z < 6.45): max **0.1007**, as expected for +0.1 on the radius.
- everything above the seat floor (seat, jaws, cup): max **0.0069**.
- everything else: max **0.0220**, one point at (-11.03, 2.28, 6.02), the notch in the outer outline the builder
  found. The next largest is 0.0056.
- Rays at 1 deg round the cup at 18 heights: A's inner faces within 0.0061 of the old ones, except 0.034 at the jaw
  tops (z 13.1 over the floor), which is tessellation.

So A is the printed cradle with a bigger bore and nothing else.

## B: seat and jaws (rays from the bore axis at 1 deg, 18 heights over the seat floor z 6.3)

- **Collar (0.2-0.6 over the floor):** the inner wall moves out 0.146-0.20 along the ray (0.15 normal to the wall).
  The stone's clearance goes from 0.80 to 0.95. The collar wall goes 1.60-1.63 -> 1.45-1.48 thick, still more than 3 walls.
- **Jaws' inner faces moved out, by height:** 1.1-7.1: up to 0.17-0.18; 8.1: 0.15; 9.1: 0.12; 10.1-11.1: 0.09;
  12.1: 0.04; 12.6: 0.02; 13.1: 0.004. Outer faces unchanged (max 0.005; one 0.031 at 8.1, a slab-edge vertex).
- **Does the stone still get held?** Here is how far the jaw material reaches inside the stone's traced outline, at
  most (+ = into the stone), old -> B, with the number of 1-deg rays that reach in:

  | over floor | 8.1 | 9.1 | 10.1 | 11.1 | 12.1 | 12.6 | 13.1 |
  |---|---|---|---|---|---|---|---|
  | max into stone | +0.001 -> -0.122 | +0.114 -> 0.000 | +0.232 -> +0.145 | +0.354 -> +0.294 | +0.468 -> +0.439 | +0.507 -> +0.498 | +0.546 -> +0.544 |
  | rays reaching in | 3 -> 0 | 60 -> 1 | 52 -> 52 | 39 -> 39 | 30 -> 30 | 22 -> 22 | 9 -> 9 |

  The grip above 10 mm is kept, on the same rays, with the top 2 mm within 0.03. Between 8 and 10 mm the
  interference is gone, which is the point of the easing. Yes, the stone is still held, by the same tips. The builder's
  table matches this to within the difference between radial and normal measurement.

## Is 5.2 a sensible "a bit"?

Yes. The notes say a 5.0 bore prints 0.1-0.15 small (about 4.85-4.9), so a 5.0 LED body was being forced in. At 5.2
it should print about 5.05-5.1. That is the smallest step that reliably turns a forced fit into an easy push. It is
0.1 on the radius, the same as one line-width tolerance, and it leaves 2.2 of wall to the inserts. 5.1 would print
about 4.95-5.0, which is still a press and would risk Kai having to drill it again. More than 5.2 starts to let the
LED tilt. The assembly plan already fixes the LED with a drop of glue once it touches the stone
(`../../../BUILD-PLAN.md`, section 8). So losing the press grip costs nothing, now that the flat aluminium backs no
longer trap the LED's rim.

## Minor notes

1. **README wording.** "The LED should still go in snug rather than loose" is optimistic. At a printed 5.05-5.1
   against a 5.0 body it is a slip fit with 0.05-0.1 clearance. The README should say so and point to the glue step
   in BUILD-PLAN section 8, since the flat aluminium backs (`../../../cnc/led_backs/README.md`) no longer trap the rim.
2. **"Kai's M2 inserts sit loose in them"** is stated as fact. BUILD-PLAN only says they "may spin: test one".
3. **The reading is a guess.** BUILD-PLAN lists a pink cradle as already made, so Kai has handled one. The LED bore
   is the likeliest hole, and B hedges the seat reading. The insert holes are not a candidate, because the M2 inserts
   are already small for them. Shipping both, told apart by the dot, is the right call.
