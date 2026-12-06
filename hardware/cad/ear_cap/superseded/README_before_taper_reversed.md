# Ear-clip electrode caps — test set

Caps for the ear-clip electrode that carries `REF_BUS` on the left earlobe
(netlist §6). The headband's electrode map has this site down as "ear clip, no
part" — this is the first printed part for it.

![electrode](preview-electrode.svg)
![cap](preview-cap.svg)

| | |
| --- | --- |
| Cap | 19.2 × 31.6 × 6.05 mm, 1.08 cm³ |
| Ladder | 74.2 × 32.0 × 6.85 mm, four clearances on one plate |
| Plate | 22m 42s, 5.63 g PLA, 31 layers, no support |

## What the cap is

A tray. It closes over the electrode's sloped back and wraps its rim, and is
**open on the flat contact face** so the metal still reaches skin. The
electrode presses in through that open face, which is why the wire notch is a
plain gap in the side wall and does not have to run out to an edge.

`ear_cap_ladder` is four of them at **0.15 / 0.25 / 0.35 / 0.45 mm** clearance.
Same idea as the headband's `test_fit` coupon: four parts that differ by
0.1 mm are indistinguishable once they are off the plate unless you mark them.

**The count is notched across the rim at the crown of the head, not on the
closed face.** The rim sits against the electrode in use, so the visible face
is left unbroken — the caps print as plain black shells. Cut rather than
raised, because a gap in a wall prints cleaner than a bump on one. One notch
is 0.15, four is 0.45.

The row has to stay on the rim, and the rim at the crown is only a chord
wide — 6.65 mm at the smallest clearance. `check_marks()` runs that on every
build and refuses to export if the row will not fit with margin; it is what
caught 2.2 mm spacing leaving 0.22 mm of rim outboard of the end notches.

`MARK = "top"` puts the old raised dots back on the face. `MARK = "none"`
leaves the caps completely bare, in which case print and fit them one at a
time, because nothing then tells them apart.

Print `ear_electrode_ref` too, or at least hold the real electrode against
`preview-electrode.svg`, **before** printing caps. It is the model's idea of
the electrode, and the section below is why that is worth checking.

## Where the numbers came from

Half are Kai's calipers and half are scaled off the product photograph, using
the calipered head diameter as the ruler (3.988 px/mm). They do not completely
agree, and the disagreements are recorded rather than averaged away.

Throughout, **head** is the circular end and **tab** is the narrower
straight-sided part below it, ending in a semicircular tip.

| | Source | Value |
| --- | --- | --- |
| `HEAD_D` | caliper | 16.3 |
| `TOTAL_L` | caliper | 28.7 |
| `T_HEAD` / `T_TAIL` | caliper | 5.0 / 3.5 |
| `TAB_W` | photograph, confirmed by Kai 2026-11-24 | 11.0 |
| `WIRE_D` | **photograph** | 2.3 |
| `WIRE_Y` | **photograph** | 24.7, i.e. 4.0 mm up from the tail |

**The wire leaves sideways, out of the tab's edge, near the tail** — not off
the end. In the photograph it emerges at the point where the tab's straight
flank starts rounding into the tip, and runs off perpendicular to the body. A
moulded strain-relief boot, 7.8 mm long and 4.0 mm thick, starts a few
millimetres clear of the body, so it never meets the cap.

### Settled: the tab is 11.0, not 7.5

The first caliper reading for the tab was 7.5, which disagreed with the
photograph's 11.0 while every other photographic dimension agreed with the
calipers to within a few percent — so a genuine 7.5 mm tab would have been the
lone outlier. Kai withdrew that reading on 2026-11-24 and confirmed 11.0.
Probably a caliper across the semicircular tip rather than the flanks: the tip
radius is 5.5, and the width about 1.5 mm from the end is almost exactly 7.5.

### Still open

1. **The straight flank comes out 9.04 mm against a calipered 10.7**, which the
   build prints on every run. With `HEAD_D` and `TOTAL_L` both fixed by
   caliper, the flank length is not free — it is whatever is left between the
   head and the tip. Something in the trio is about 1.7 mm out.
2. **Total length reads 27.6 from the photograph against 28.7 calipered.** The
   caliper wins; this is only noted so the 4% is not mistaken for agreement.

These two pull in **opposite** directions, which is the useful part. Honouring
the 10.7 flank would need a total length of 30.4 mm; honouring the photograph
would need 27.6. The calipered 28.7 sits between them, so it is the right
thing to keep rather than a compromise nobody chose. Neither is fatal to a
*test* cap, which is what the clearance ladder is for.

## Shape assumptions worth knowing

- The back tapers on **one** face, 5.0 → 3.5 over the length, at 3.00°, with
  the contact face left flat. If the real taper is split across both faces the
  cap will sit about 0.75 mm proud at the tail.
- The thick end is assumed to be the **head**. If it is the other way round the
  cap is wrong end to; swap `T_HEAD` and `T_TAIL`.
- The wire is assumed to leave the **+x** edge. `WIRE_SIDE = -1` mirrors it.
  The photograph shows one side only, and an ear clip is usually handed.

## Running it

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/ear_cap.py
```

Writes the three STLs and prints the cross-checks above.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/preview.py
```

Rewrites the SVGs.

Sliced with the headband's flattened A1 profiles, same as the pendant — run
from `hardware/cad/ear_cap/`, and note that `--outputdir` must be absolute:

```bash
/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --load-settings "../headband/print/profiles/a1_machine.json;../headband/print/profiles/a1_process_flat.json" --load-filaments "../headband/print/profiles/a1_filament_pla.json" --curr-bed-type "Textured PEI Plate" --arrange 1 --slice 0 --export-3mf ear_cap_ladder_pla_a1.3mf --outputdir "$PWD/print" stl/ear_cap_ladder.stl
```

`print/plate_1.svg` is the first layer drawn from the gcode by the pendant's
`plate_svg.py`, as the arrangement check.

## Known limits

- The cap has never been printed and has never been on an electrode.
- `WIRE_D` and `WIRE_Y` come from a product photograph, which may not be the
  exact unit in hand. `TAB_W` came from there too but has since been confirmed.
- Nothing retains the cap. It is a friction fit on a tapered body, so the
  right clearance is the whole mechanism — that is what the ladder is for. If
  all four are loose, the next move is a small internal lip at the head rather
  than a tighter pocket.
- PLA, per the project default. Nothing here is a spring, so PETG is not
  indicated.

## After the first print (2026-11-24)

The ladder printed and **the smallest clearance, 0.15 mm, is the fit**.
`CLEAR` is now 0.15 and the ladder is reference for the next electrode
rather than something to print again.

Two things were wrong with that print, and they were the same mistake:

**The outside was a constant-height slab.** Only the *cavity* was tapered —
`electrode()` sloped 5.0 down to 3.5 and the cap's body was a plain
`extrude(outline, T_HEAD + clear + FLOOR)` on top of it. So the part was
6.00 mm tall from head to tail and sat on the ear like a tile. The cap's
back now follows the electrode: 5.95 at the head down to 4.55 at the tail.

**And it was flat.** The back is now a crowned arc rather than a plane,
`BACK_CROWN` proud of the straight line between its two ends.

The crown cannot be large. The arc runs between two points at different
heights, so its high point sits off the middle, toward the thick end — push
the crown up and the back rises before it falls, which is the slab again
with a bump on it. `check_back()` measures the rise rather than ruling on
where the high point lands: the first version of that check compared the
crown against half the fall, which is the wrong criterion, and the second
failed the part over a rise of two ten-thousandths of a millimetre.

**There are two caps now**, `ear_cap_left` and `ear_cap_right`. The clips
mirror, so the wire notch is on the other side; nothing else differs.

| | |
| --- | --- |
| fit | 0.15 mm all round |
| back | 5.95 mm at the head, 4.55 at the tail, crown 0.35 |
| thinnest floor over the electrode | 0.80 mm |
| each cap | 0.86 cm3 |

Both caps were on the second test plate, [`../test_plate/`](../test_plate/README.md),
which Kai printed and read on 2026-11-27. After the star and moons he said
"the other ones fitted well". That reads as the yellow holder and both caps,
but the caps were not named, so ask before calling the tapered caps
verified. Still unchecked either way, and worth a caliper: that the taper is
on one face only, that the head is the thick end, and that the wire leaves the
+x side on the left-ear clip.
