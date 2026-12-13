# The eye's lid links in 2 mm 6061, two sets, on the Z1 (2026-12-10)

Kai, 2026-12-04: "an aluminium version of the linkages and stuff"; later, "some of those can be made out of 2mm
aluminium plate". Of the eye's drive parts only the two lid links are flat, so they are the only ones here; the
rest stay printed. Why, and what changed so they work in metal: `../../cad/master/docs/eye-links-alu.md`.

One program, `nc/eye_links.cnc`: two sets (upper + lower link, twice: one to fit, one spare), one setup, tape only.

## Run sheet

- **Stock:** any 2.0 mm 6061 with a **13.5 × 117.1** strip free, the 117 along Y. The 22.5 mm strip the arms leave on
  the 137.5 × 180 plate (X 115–137.5) takes it. Measure the thickness: the through cuts end at Z −2.15.
- **Zero:** XY on the strip's **front-left corner**; the cuts stay 0.5 inside it on every side. **Z0 on the plate's
  top.**
- **Hold it:** double-sided tape on a flat sacrificial board, pressed well. No tabs. No clamp within 5 mm of the strip.
- **Tools:** T2, the 30° V-bit (centre marks), then T1, the 3.175 single-flute O-flute. Air on after each change.
- **After:** drill the four centre marks **2.2** by hand (M2 clearance for the crank screws). Deburr the slot mouth
  lightly; leave the seat's edges alone (they are the click).
- **Time:** about 11 min with the two tool changes.

Order in Y, front to back: upper, lower, upper, lower.

## How it cuts

- **T2:** one centre mark per M2 hole, 1.5 deep in three 0.5 pecks at F150 (Kai, 2026-12-09: centre marks with T2,
  1.5 deep).
- **T1, part by part** (one feature at a time):
  - **seat** Ø3.55: a climb helix on a 0.1875 orbit, 0.1 a turn at F300, to Z −2.15, then one turn there;
  - **slot** 3.30: a zigzag ramp up its middle from outside the mouth to the seat, 0.2 down a stroke at F300, then one
    lap 0.0625 each side of the middle at F600 to bring it to width;
  - **outline** roughed: a climb ramp, 0.3 a lap at F500, to Z −1.6, 0.15 left on the wall.
- **The freeing cut, last,** part by part: Z −1.85 and −2.15 (small steps at the cut-out), then one finishing lap at
  F600 and 10,000 rpm, which also rounds the slot's mouth corners.
- The tool-centre paths come from a distance field (EDT on a 0.01 grid, marching squares), set 0.012 outside the true
  offset and thinned to a 0.003 chord: OCCT's `offset_2d` gives up on this outline because of the slot and seat. The
  finished outline is at most 0.012 proud.

## Checks (`links_check.py`, from the G-code)

| check | result |
| --- | --- |
| T1 tool centre nearer the metal than its radius (exact distance, 0.02 steps along every move) | 0 points; nearest 1.587 |
| metal the CAD keeps that a through cut touches (0.02 grid) | 0 mm² on all four |
| ring 0.06–0.3 round each part left uncut (does it come free) | 0 mm² on all four |
| uncut metal 0.03 or more outside an outline | none (the 0.05–0.13 mm² within 0.06 is grid noise) |
| T2 marks | 4, each on a hole centre, 1.5 deep |
| XY rapids below Z1, rapids down below Z1 | 0, 0 |
| first XY move after each tool change | at Z20, both |
| cuts inside the 13.5 × 117.05 footprint | X 0.49–13.45, Y 0.49–116.56 |
| G2/G3 | 116, all full helix turns of r 0.1875 (no sliver arcs) |
| deepest | Z −2.15 |

Left as found: the slot is only 0.125 wider than the cutter, so it is a plunge-width slot. If the first strokes sound
wrong, set `SLOT_STEP = 0.1` and rebuild.

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/eye_links_alu.py
~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_nc.py
~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_check.py
```
