# Oak eye-back plate for Kai's block, 123.9 × 125.8 × 21.5 (2026-12-09)

**Hold lifted (2026-12-09, late):** Kai kept the eye where it is; the printed saddle grows a 1.0 land instead. The oak
plate is unchanged: cut both sides as built.

Rebuilt by the wing machining session for Kai's block. He said: "1 to 3.9 across, exactly ... 1 to 5.8 long ... 21.5
thickness, approximately"; "avoid using the PCB mills ... just do a little pilot with the V-bit". `../eye_back_prep.py`
needs a mesh venv that is gone, so `run.py` moves its outputs instead. The block is the same thickness and the part
sits centred, so every X moves by 3.0 and every Y by (125.8 − 100)/2 = 12.9. That is whole 0.1 grid cells; the part sits 0.05 right of centre. Then `run.py` runs
`eye_back_nc.build('plate')`, `eye_back_check.main('plate')` and block1's `feed_by_load.py` unchanged, with their
folder pointed here. Nothing in `../` is overwritten. The design is the one `../` was built from (`plate/`,
2026-12-08 00:13).

**Run:**
1. Top: `nc/plate/eye_back_plate_TOP_load.cnc`, 64 min. Tool loads T20, T3, T2, T20.
2. Then turned like a page, bottom: `nc/plate/eye_back_plate_BOTTOM_page_load.cnc`, 58 min. Tool loads T20, T2, T20.

No corn bits. The run sheet, the clamps, the turn and the hand-drilling depths are in `../README.md`, "Run sheet".

**Check** (`nc/plate/eye_back_plate_check.json`), the same as `../`'s 2026-12-09 build:
- no overcut from either side, and no rapids into wood;
- no T3 rubs, and the zero ±0.5 audit clean;
- the same wood left, which is the hand-drilled pilots and plugs;
- 6 tabs, 1.0 thick, 11.74 to 12.74 over the bottom face. The check counts 8 bridges, but two are 1 to 2 cell
  fragments beside their own tab;
- the collet nut 3.2 from the wood on the bottom side (it must be over 1.0).

Not rerun: `eye_back_fit.py` (it needs the mesh venv). The part only moved, so the fit is unchanged.

**Bottom side cleared (the wing session, 2026-12-09):** the 2.0 back plate doesn't change the oak plate.
- The seat is cut at PLATE_SEAT_Z = −12.84, the back plate's front plus the seat gap. The plate's front stays at −12.89;
  only its rear moved.
- Nothing in the oak reads the plate's thickness.
- The four back plate pilots stay Ø2.1 × 6.8. An M2.5 × 8 countersunk now reaches about 6.2 into the oak.

## The half-cell glitch (2026-12-09, fixed)

The first rebuild moved X by 2.95, half a grid cell. The re-sampled envelope read one cell of the lip as an underside at
19.5 (the original's highest underside is 8.5). So the bottom side faced 2.8 off and free-cut up to 19.5 deep. Kai
started that bottom file: one facing line, in the waste, and the block is still 21.5. He stopped it.

`run.py` now moves by whole cells (3.0, 12.9). The rebuild matches `../`'s build:
- the bottom faced 0.5;
- the free cut 9.75, 10.75, 11.75;
- the same tabs;
- the same check: overcut 0, the 6 tab bridges, the same wood left, no rapids into wood, no rubs, and the zero ±0.5
  audit clean.

The glitched files are kept in the session scratch only. Run the 22:12/22:14 pair, top then bottom: both sides must come
from the same build. `zero_on_faced.py` (shift every Z by what's already faced, drop the facing) wasn't needed.
