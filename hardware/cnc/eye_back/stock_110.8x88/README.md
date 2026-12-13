# Oak eye-back cup for Kai's block, 110.8 × 88 × 21.5 (2026-12-10)

**Cleared (2026-12-10, the wing session).** The fit test flagged the oak plate 1.51 into the cup's legs. That was not
wood: `eye_back_wood.stl` carries a zero-thickness double-walled sheet along the old legs' edge (|y| 31.8–32.45,
x 2.3–10.5, z −15 to −16.51), left from the 12-08 trim. The fit counts surface points, so it saw the sheet's vertices.
A ray-parity test, sections and the plate's own cut simulation all show no plate below −15 there. Cut as built.

Kai's block: "on the x-axis, which is going to be the flip axis. It's 110.8 for the thickness of 21.5, and then the
y-axis is approximately 88 mil". The 110.8 runs along X and is exact (the page turn mirrors X). The cup needs
79.3 × 96.2 with its slot, so it lies **turned 90°**: its long side along X, the legs at the front, the top end at the
back. `run.py` turns it and runs `../eye_back_prep.py`, `eye_back_nc.py`, `eye_back_check.py` and `eye_back_fit.py`
with their folder pointed here; nothing in `../` is overwritten.

- **Top, rim up:** `nc/cup/eye_back_cup_TOP_load.cnc`. Tool loads T20, T2 (spots for the M3 pillar pilots and the
  board-post pilots, drilled by hand), T9 (the two hex nut pockets and the 3.0 of oak under each), then T20 again.
- **Bottom, turned like a page:** `nc/cup/eye_back_cup_BOTTOM_page_load.cnc`. T20 only. It faces 2.77 off first,
  because the legs are now flanges whose undersides sit 19.47 above the bed.

**Check** (`nc/cup/eye_back_cup_check.json`):
- overcut 0 from both sides;
- rapids into wood 0, 0;
- the zero ±0.5 audit clean;
- the collet nut at 3.28 at the closest.

**Wood left:**
- the hand-drilled pilots;
- two narrow patches the bit can't reach near the top end, rim side: native (64.8, −6.4), 77 mm² up to 5.5 deep;
  and (64.4, 28.0), 14 mm² up to 14.3 deep. Both were in the old cup too, at 27 and 10 mm².

The old cup's 68 mm² patch under the top end is gone.
