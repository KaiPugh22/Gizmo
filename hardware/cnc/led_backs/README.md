# Stone LED backs in 2.0 6061 (2026-12-09)

Kai asked for flat aluminium plates for the backs of the stone LEDs: "Can you prepare aluminium plates for the back of
the LEDs ... make the slit a little bit bigger for where the wires go ... get rid of some of the features as long as
it's like a flat thing. Also, the slot kind of needs to be bigger anyway to put the LEDs in ... So just do it."

They replace the printed LED caps (`hardware/cad/master/tools/stone_cups_print.py`, `led_cap`; README in
`hardware/print/stones/`).
- **Kept: the cap's interface.** A Ø24 disc, with two holes at y ±6.8 on the stone's long axis into the cradle's
  heat-set inserts. **Now M2, Ø2.4** (Kai, 2026-12-10: "change the bolt holes for the plates to be M2 ones, since those are
  the heat inserts that seem to be actually fitting"). T1 can't bore 2.4 and corn bits are out for small holes, so T2
  marks each one 0.8 deep and Kai drills Ø2.4 by hand.
- **Dropped: the rim seat.** A flat 2.0 plate can't trap the LED's rim. The cradle's press-fit Ø5.0 bore holds the LED
  (Kai, 2026-12-06: "the LED actually presses into the thing").
- **Bigger: the leg slot,** from 4 × 1.6 to a 6.0 × 8.5 obround along x. The LED, with its 5.3 rim, goes in through it,
  and its legs and wires come out.

The part is `led_back_2mm.step`. The wing session was told, for the master.

**Spacer rings (Kai, 2026-12-10: "Add spacer rings"):** four 2.0 rings, Ø24 with a Ø20 bore, one behind each arm's
stone ring. They make up the 1.8 that the printed cradles' spigot stands behind a 2 mm arm, so the flat back holds the
stone tight. The M2 holes sit at r 5.6 to 8.0 from the centre: inside the ring's bore, where the cradle's spigot and
inserts are, and 2.0 clear of the ring's wall. So the ring needs no holes. The part is `led_spacer_ring_2mm.step`.

**Strap cross bracket (Kai, 2026-12-10: "a cross bracket for the elastic ... add it to that plate"; then "I only need
1"):** one, from `hardware/cad/straps/strap_cross.step`: 42 × 55, T-shaped, with four 24.6 × 4.0 slots for 20 mm
webbing. T1 has 0.41 a side in each slot: a gentle ramp round its loop, then one climb lap.

**Nested** (Kai: "nest them more closely together"): `nested()` runs cams_nc's bottom-left nest (each part's quarter
turns, 9.2 between outlines) over widths from 56 to 108. It keeps the smallest footprint that is long along Y and
inside the 175 travel: **98.8 × 132.4**, against 117.2 × 132.4 in rows. The cross lies turned at the front-left, with
the circles round it. A circle's turn changes nothing, so the discs keep their slot along X. About 14 s.

**Program: `nc/led_backs_x4_rings_x4_strap_cross_x1_ONE_FILE_T2_T1.cnc`:** one setup, T2 then T1, 25.6 min plus 2
tool changes, on a **98.8 × 132.4** footprint. Each header lists every part's position, and `sheet_led_backs.png`
shows them.

The earlier files in `nc/` are superseded, don't run them: `led_backs_x4_rings_x4_strap_cross_x2_*` (two crosses, not
nested), `led_backs_x4_rings_x4_ONE_FILE_T2_T1.cnc` (no cross), `led_backs_x4_ONE_FILE_T2_T1.cnc` (no rings) and
`led_backs_x4_ONE_FILE_T1.cnc` (M3).
- **Footprint:** 98.8 × 132.4, long side along Y. XY0 at its front-left corner, on any clean part of a 2.0 plate; Z0
  on top.
- **Holding:** tape only. Every cut stays 1.0 inside the footprint.
- **Order:** T2 marks the eight M2 holes; then T1 cuts each LED slot, then each ring's bore (its slug comes free on the
  tape), then the crosses' webbing slots, (a ramp round its loop at 0.45 a lap, a flat lap, one
  climb lap at F1200); then the outlines last. Those are roughed to −1.0 each, then 0.25 steps over all four, then a
  finishing lap each.

**Checks** (`check_led_backs.json`): no rapids low; nothing past the footprint margin; T2 only at the eight marks, 0.8
deep; T1 never into a disc, a ring or a cross; every outline, slot and ring bore cut through all round; the M2 holes 2.0 clear
of the ring wall.

**Screws:** M2 × 6 through the 2.0 plate, into the M2 inserts.

```bash
~/.local/share/crown-cad/bin/python -I led_backs_nc.py
```

## On Kai's offcuts (2026-12-10)

Kai: "I'm going to try and fit these on off cuts ... 85 by 24 ... around 45 by 70, but try and get them as like low
down as possible because there's a corner taking it out of that bit ... 55 by 105 ... 50 by 88". And of the 24 strip:
"it doesn't matter if the toolpaths go outside of that circle because it's in the center of something". So on an
offcut each part only needs its own outline inside, 0.5 from the edges. The cutter runs off the edges into the tape,
and on the 24 strip the circles touch both long edges.

`led_backs_nc.py --offcuts` builds `nc/offcuts/offcut_<size>_<parts>.cnc`, `offcut_<size>.png` and
`check_offcuts.json`. Each is one setup, long side along Y, XY0 at the offcut's front-left corner, Z0 on top, tape
only, clamps 6 mm or more from its edges.

| offcut (X × Y) | parts | tools | time | the parts reach Y |
|---|---|---|---|---|
| 55 × 105 | the 4 LED backs and 1 ring, zigzag | T2, T1 | 11.1 min | 91.0 |
| 24 × 85 | 2 rings, touching both long edges | T1 | 5.0 min | 57.3 |
| 45 × 70 | 1 ring, at the front, centred (the missing corner) | T1 | 2.3 min | 24.5 |
| 50 × 88 | the strap cross, at the front, centred | T1 | 5.8 min | 55.5 |
| 25 × 25 or bigger | 1 ring at the front-left corner (Kai, 2026-12-11: "a file with just one spacer ring ... on an offcut ... as small as possible", to replace a spoiled one) | T1 | 4.3 min | 24.5 |

The circles zigzag in two columns, each step the least that keeps 9.25 to every neighbour. All four pass: no rapids
low; T2 only on its marks; T1 never into a part; every outline, slot and bore cut through all round.

## The stone suits (2026-12-10)

Kai approved the suit engravings for the backs ("can you update the stone backs", via the wing session). Each back
carries its stone's suit from `graphics/engravings/led_backs.json`, in the disc's own frame: green swords, yellow cups,
pink wands, gray pentacles, in that order over the backs' centres as the header lists them. T2 cuts them first, 0.45
deep in three 0.15 passes at F300 (the arms' design A), fills as an outline plus 0.15 zigzag rows, then marks the M2
holes, then T1 runs as before. The engraved face is the one up on the machine: it faces out, away from the stone. The
check holds every groove's edge (tip plus cone) clear of the disc's outline, slot and holes: 0.63 at the closest.
55 x 105 offcut: 21.9 min (11.1 before). Nested plate: 36.4 min.

## Resuming the 55 x 105 offcut (2026-12-10)

Kai stopped it at 68% late at night and left it set up (work origin at offset X32 Y25). `resume_offcut.py` writes two
files in `nc/offcuts/`, each the original's own lines from its start point behind its setup and tool change:
`..._RESUME_A_T2_from_gray_engraving.cnc` (14.0 min: the gray back's first pass from line 13573, before 66% by lines, then
on to the end) and `..._RESUME_B_T1_from_slots.cnc` (10.7 min: all of T1). 68% by file position is mid-way through the
gray back's first pass; A is safe whichever way the Carvera counts, B only when T1 was already cutting.
