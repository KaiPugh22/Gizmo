# The eye's drive parts in 2 mm 6061, two sets, on the Z1 (2026-12-10)

Kai, 2026-12-04: "an aluminium version of the linkages and stuff"; 2026-12-10: "I don't mind epoxying the horns into
a cap". What goes metal and why: `../../cad/master/docs/eye-links-alu.md` (and its picture, `eye-links-alu.png`).

One program, `nc/eye_links.cnc`. Two sets (one to fit, one spare), each set a column, front to back:
1. upper lid link;
2. lower lid link;
3. two horn sockets;
4. the yaw crank.

One setup, tape only. The first pass's links-only program is in `superseded/`.

## Run sheet

- **Stock:** 2.0 mm 6061 with a **26.1 × 124.2** strip free, the 124 along Y. Measure the thickness: the through cuts
  end at Z −2.15.
- **Zero:** XY on the strip's **front-left corner**; the cuts stay 0.5 inside it on every side. **Z0 on the plate's
  top.**
- **Hold it:** double-sided tape on a flat sacrificial board, pressed well. No tabs. No clamp within 5 mm of the strip.
- **Tools:** T2, the 30° V-bit (centre marks), then T1, the 3.175 single-flute O-flute. Air on after each change.
- **After:**
  - drill the **8 centre marks 2.2** by hand: the links' M2 crank-screw holes and the sockets' click-pin holes;
  - deburr the windows and the slot mouths;
  - leave the edges of the links' seats sharp: they are the click.
- **Time:** about 24 min with the two tool changes.

## How it cuts

- **T2:** one centre mark per 2.2 hole, 1.5 deep in three 0.5 pecks at F150.
- **T1, part by part** (one feature at a time):
  - **round bores** by climb helix, 0.1 a turn at F300, to Z −2.15, then one turn there:
    - the links' Ø3.55 seats (0.19 orbit);
    - the sockets' and crank's Ø5.10 hub windows (0.96 orbit);
    - the crank's Ø3.3 ball hole (0.06 orbit);
  - **slots**: a zigzag ramp along the middle, 0.2 down a stroke at F300, then one lap 0.0625 each side at F600:
    - the links' open slots, from outside the mouth;
    - the 3.30 blade windows, from the middle of the hub just bored;
  - **outline** roughed by a climb ramp, 0.3 a lap at F500, to Z −1.6, leaving 0.15.
- **The freeing cut, last,** part by part: Z −1.85 and −2.15, then one finishing lap at F600 and 10,000 rpm. On the
  links this lap also rounds the slot mouths.
- The tool-centre paths come from a distance field (EDT on a 0.01 grid, marching squares), set 0.012 outside the true
  offset, then thinned to a 0.003 chord. OCCT's `offset_2d` gives up on the links because of the slot and seat. A
  finished outline is at most 0.012 proud.

## Checks (`links_check.py`, from the G-code)

| check | result |
| --- | --- |
| T1 tool centre nearer the metal than its radius (outline and window edges, exact distances) | 0 points; nearest 1.5867 |
| metal the CAD keeps that a through cut touches (0.02 grid) | 0 mm² on all ten |
| window left uncut | 0 mm² on all ten |
| ring 0.06–0.3 round each part left uncut (does it come free) | 0 mm² on all ten |
| uncut metal 0.04 or more off a part | none |
| T2 marks | 8 of 8, each on a hole centre, 1.5 deep |
| XY rapids below Z1, rapids down below Z1 | 0, 0 |
| first XY move after each tool change | at Z20, both |
| cuts inside the 26.05 × 124.23 footprint | X 0.49–25.80, Y 0.49–123.74 |
| G2/G3 | 348, all full helix turns (r 0.0625, 0.1875, 0.9625), no sliver arcs |
| deepest | Z −2.15 |

Left as found: the slots and windows are only 0.125 wider than the cutter, so they are plunge-width. If the first
strokes sound wrong, set `SLOT_STEP = 0.1` and rebuild.

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/eye_links_alu.py
~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_nc.py
~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_check.py
```
