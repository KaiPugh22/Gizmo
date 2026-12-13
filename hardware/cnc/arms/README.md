# The four LED sun-ray arms in 2 mm 6061, one side, on the Z1 (2026-12-09)

Kai, 2026-12-09: "The plate that I'm using is 2 millimeters, not 4 millimeters"; "I'm going to assume that it's just a
one-sided thing"; "I've got a plate that is 137.5 by ... around 180 Y ... Can you nest them ... but also make the
toolpaths separate programs so I can do them 1 or 2 arms at a time?"

The arms are the crown master's `arm_straight_R/L` and `arm_diagonal_R/L` (`hardware/cad/master/fusion_master.py`,
`build_arm`), rebuilt at `ARM_T = 2.0`. Every feature is cut from the engraved face: the engraving, two Ø3.4 bolt
holes at the tab, the Ø20 stone bore and the outline. So it is **one setup, no flip**.

![the nest](nest.png)

## Programs (`nc/`)

All six use the same nest, so any of them can be run on the same plate, in any order, one at a time.

| program | arms | time (incl. 2 tool changes) |
| --- | --- | --- |
| `arm_diagonal_R.cnc` | diagonal R (front row) | 11.5 min |
| `arm_diagonal_L.cnc` | diagonal L | 11.8 min |
| `arm_straight_R.cnc` | straight R | 9.4 min |
| `arm_straight_L.cnc` | straight L (back row) | 9.1 min |
| `pair_diagonals.cnc` | both diagonals | 21.3 min |
| `pair_straights.cnc` | both straights | 16.6 min |

Each program: **T2** engraves its arms, then **T1** bores the holes and stone bores, then cuts each outline last.
Two tool loads per program.

## Run sheet

- **Plate:** 137.5 × ~180 × 2.0, the 137.5 along X. The nest uses X 5–115 and Y 9–152, so the plate's Y only has to
  be over 160. Measure the thickness: the through cuts end at Z −2.15, which is 0.15 into the tape on a 2.00 plate.
- **Hold it:** double-sided tape over a flat sacrificial board, pressed down well. Clamps only within 5 mm of the
  front and back edges, and **no taller than 15 mm** over the plate (the collet nut passes 18 over them). No tabs:
  the tape holds the parts and the stone-bore slugs.
- **Zero:** XY on the plate's front-left corner as it sits; **Z0 on the plate's top**.
- **Tools:** T2, the 30° V-bit, and T1, the 3.175 single-flute O-flute for aluminium. Air on (M7) after every tool
  change.
- After a program, **leave the cut arms and slugs on the tape** until you're done with the plate, or lift only the
  freed ones: nothing else in the nest is cut by another program.

## How it cuts

- **Engraving, T2:** the design A strokes themselves, from `graphics/engravings/depthmaps.py`, which is what the
  CAD's engraving was traced from. Three passes, 0.15, 0.30 and 0.45 deep, at 12,000 rpm and F300, with F150
  plunges. The library's aluminium engrave preset is F500 at 0.2 a pass; it's taken down because Kai asked for small
  bits to run gently. Filled shapes (sword spikes, pentacle dots) are a loop round the outline, then zigzag rows
  0.15 apart. Between strokes it hops at Z1.
- **Holes, T1:** each Ø3.4 a climb helix on a 0.1125 orbit, 0.1 a turn at F300, to Z −2.15, then one full turn there.
- **Stone bores, T1:** a climb spiral (counter-clockwise inside), ramping 0.3 a lap at F500 with 0.15 left on the wall,
  then one finishing lap at full depth, F1200 and 10,000 rpm.
- **Outlines, T1, last:** a climb spiral (clockwise outside), ramping 0.3 a lap at F500 to −1.5, then 0.25 and 0.4 for
  the last bit (small steps near the cut-out), with 0.15 left, then one finishing lap at F1200 and 10,000 rpm.
- **Feeds:** the library's T1 aluminium slot preset is F500 at 0.2 a lap. These ramp 0.3 a lap; the back plate job
  used 0.5. If the first lap sounds wrong, set `LAP_STEP = 0.2` and rebuild.

### The ring's inside corner

Where the ray meets the round ring end, the arm has a sharp inside corner. A 3.175 cutter can't reach into it, so the
outline leaves its own R1.59 fillet of metal there. OCCT's offset of the outline makes a small swallowtail at that
corner, two tails crossing inside the cutter's reach. `arm_geometry` drops every point nearer the outline than the
cutter's radius, and refuses to build if a chord between the points kept still dips inside it.

## Checks (`arms_check.py`, from the G-code)

| check | result, all six programs |
| --- | --- |
| T1 tool centre inside any arm's metal (outline or holes, exact distances, 0.01 grid on the outlines) | 0 points; nearest centre to a wall 1.5868 (the cutter's radius) |
| every through cut reaches Z −2.15 | yes |
| T2's footprint against the CAD's engraving (0.02 grid, arm frame) | overcut 0; missed 0.001–0.052 mm² per arm |
| XY rapids below Z1, rapids down below Z1 | 0, 0 |
| front clamp band | the cutter's edge 4.0 off it (row 1); the back band is 28 mm clear on a 180 plate |

**Independent review, 2026-12-09** (three reviewers, each with its own simulation of the G-code alone: crashes and
zero errors, bits and feeds, does each program make the part). Fixed after it, and every program rebuilt:
- **Crash:** the first move after the T2 change crossed the bed at Z5, over the back clamp band, from the tool
  setter. It now crosses at Z20 and drops to Z1 over the first stroke.
- T1's ramps and helices started at Z0.2–0.3, so a zero 0.5 low plunged 0.2–0.3 into metal. They now start at Z0.6.
- The stone bore's finishing lap ran 0.15 from a slug already freed by the roughing. The roughing now stops at −1.75,
  and the last lap cuts the wall and the skin together, at F500, freeing the slug as the very last cut there.
- The outline's finishing pass cuts about 0.9 wide at the ring's inside corner, full depth. It now runs at F600, not
  F1200.

Left as found: a zero 0.5 low makes T2's first pass 0.65 deep (zero carefully on the plate's top); some roughing laps
take 0.45 instead of 0.3 near the top; the inside corners keep R1.6 fillets (the cutter's radius); the outlines are
0.05 mm G1 segments, so the finishing passes may run under their programmed feed.

## Rebuild

```bash
cd hardware/cnc/arms
~/.local/share/crown-cad/bin/python -I arms_nc.py --sheet 137.5 180   # the plate as measured
~/.local/share/crown-cad/bin/python -I arms_check.py
```

`step/arm_*.step` are the arms exported flat from the master (each arm component's own frame: engraved face +z, rear
face z 0). After any change to the arms in `fusion_master.py`, run `stage('arms')` in the master and export them again.
