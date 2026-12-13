# Ear-clip electrode caps — test set

> **Not needed since 2026-12-11.** Kai: "stop using the ear clip and just use the mastoid". `REF_BUS` is the
> left mastoid electrode on the band now, so the clip and its caps are retired. Kept as a record.
> `software/firmware/bc_eye/README.md`, "The reference is the left mastoid".

Caps for the ear-clip electrode that carries `REF_BUS` on the left earlobe
(netlist §6). The headband's electrode map has this site down as "ear clip, no
part" — this is the first printed part for it.

![electrode](preview-electrode.svg)
![cap](preview-cap.svg)

**Since 2026-12-01 the taper runs the other way: the tail is the thick end.**
The caps to print now are `print/ear_caps_LR_pla_a1.3mf`. See "Taper reversed
(2026-12-01)" at the end. The table below is the first ladder print of
2026-11-24 (head thick, flat back) and is kept as the record of it.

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

`MARK = "top"` puts the old raised dots back on the face. It has been broken
since the back was crowned: the dots are placed at the uncut body's height,
7.3 mm, so they float above the 5.95 back as separate solids. Fix it before
using it. `MARK = "none"`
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
| `T_HEAD` / `T_TAIL` | caliper; which end is thick: Kai, 2026-12-01 | 3.5 / 5.0, thick end the tail (5.0 / 3.5 until 2026-12-01) |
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

- The back tapers on **one** face, 3.5 at the head → 5.0 at the tail, at
  3.00°, with the contact face left flat (5.0 → 3.5 until 2026-12-01). If the
  real taper is split across both faces the cap will sit about 0.75 mm proud
  at the thin end, now the head.
- ~~The thick end is assumed to be the **head**. If it is the other way round the
  cap is wrong end to; swap `T_HEAD` and `T_TAIL`.~~ Superseded 2026-12-01: the
  thick end is the **tail**, per Kai, from the printed caps on the real
  electrode. `T_HEAD` is 3.5 and `T_TAIL` 5.0, and the code now builds either
  way round. See "Taper reversed (2026-12-01)".
- The wire is assumed to leave the **+x** edge. `WIRE_SIDE = -1` mirrors it.
  The photograph shows one side only, and an ear clip is usually handed.

## Running it

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/ear_cap.py
```

Writes the four STLs (the electrode, the left and right caps, and the
ladder) and prints the cross-checks above.

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/ear_cap/preview.py
```

Rewrites the SVGs.

Sliced with the headband's flattened A1 profiles, same as the pendant — run
from `hardware/cad/ear_cap/`, and note that `--outputdir` must be absolute:

```bash
/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --load-settings "../headband/print/profiles/a1_machine.json;../headband/print/profiles/a1_process_flat.json" --load-filaments "../headband/print/profiles/a1_filament_pla.json" --curr-bed-type "Textured PEI Plate" --arrange 1 --slice 0 --export-3mf ear_caps_LR_pla_a1.3mf --outputdir "$PWD/print" stl/ear_cap_left.stl stl/ear_cap_right.stl
```

That is the two caps, as sliced on 2026-12-01. The ladder was sliced the same
way with `--export-3mf ear_cap_ladder_pla_a1.3mf ... stl/ear_cap_ladder.stl`.
Its plate of 2026-11-24 is now in `print/superseded/`, tagged `.HEAD-THICK.`:
it was the first, flat-backed ladder, with the head thick.

`print/plate_1.svg` is the first layer drawn from the gcode by the pendant's
`plate_svg.py`, as the arrangement check:

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/plate_svg.py hardware/cad/ear_cap/print/plate_1.gcode hardware/cad/ear_cap/print/plate_1.svg
```

## Known limits

- ~~The cap has never been printed and has never been on an electrode.~~
  Superseded: the ladder printed on 2026-11-24, both caps were on test plate 2
  (2026-11-27), and Kai has had them on the electrode (2026-12-01). The
  reversed-taper caps have not been printed.
- `WIRE_D` and `WIRE_Y` come from a product photograph, which may not be the
  exact unit in hand. `TAB_W` came from there too but has since been confirmed.
- Nothing retains the cap. It is a friction fit on a tapered body, so the
  right clearance is the whole mechanism — that is what the ladder is for. If
  all four are loose, the next move is a small internal lip at the head rather
  than a tighter pocket.
- PLA, per the project default. Nothing here is a spring, so PETG is not
  indicated.
- **The top edges are sharp.** `EDGE_R` (0.8) is there to round them, so no
  edge meets the ear, but nothing in `cap()` uses it and nothing ever has.
  The caps of 2026-11-24 were sharp too. On the STL the wall's top meets the
  bare arc right at the outer edge (4.3103 at the head's crown, the same as
  the arc). Rounding them would change the outside of the cap, so it is
  Kai's call.
- `BACK_CROWN` must stay above 0. `back_arc()` divides by it, so 0 stops the
  build with a division by zero; it does not give the flat ramp back.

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
(4.45 as built; 4.55 was a slip. Since 2026-12-01 it runs the other way, 4.45
at the head up to 5.95 at the tail: "Taper reversed", below.)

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

These are the numbers as of 2026-11-24, head thick. Superseded 2026-12-01 by
the table in "Taper reversed".

| | |
| --- | --- |
| fit | 0.15 mm all round |
| back | 5.95 mm at the head, 4.55 at the tail (4.45 as built), crown 0.35 |
| thinnest floor over the electrode | 0.80 mm |
| each cap | 0.86 cm3 |

Both caps were on the second test plate, [`../test_plate/`](../test_plate/README.md),
which Kai printed and read on 2026-11-27. After the star and moons he said
"the other ones fitted well". That reads as the yellow holder and both caps,
but the caps were not named, so ask before calling the tapered caps
verified. Still unchecked either way, and worth a caliper: that the taper is
on one face only, ~~that the head is the thick end~~, and that the wire leaves the
+x side on the left-ear clip. (Answered 2026-12-01: the tail is the thick end.
Kai has had the caps on the electrode and said the taper was the wrong way
round. He did not say the fit or the wire side were wrong, so those stay
open.)

## Taper reversed (2026-12-01)

![the cap from the side, before and now](taper_reversed_2026-12-01.png)

(Side view drawn from the STLs; the master's copies were re-imported the same evening, master README,
"Ear caps (2026-12-01)".)

Kai, 2026-12-01, dictated, after having both caps from test plate 2 on the
electrode:

> "Also with the electrode cover, the ear electrode covers, the taper goes the
> other way. Like it tapers, but it's tapering the wrong way right now. So do
> it the other way."

**The reading.** The electrode's thick end is the **tail**, the narrow tab's
round end, not the head. So the electrode is 3.5 thick at the head and 5.0 at
the tail. That is the swap "Shape assumptions" already named. Nothing else
changes. The taper is still on the back face only, and the contact face stays
flat and open. The fit stays 0.15. `WALL`, `FLOOR` and the 0.35 crown stay.
So does `EDGE_R`, which has never been applied ("Known limits"). The wire
notch stays where it was, 24.7 mm from the crown: +x on `ear_cap_left`, -x on
`ear_cap_right`. The plan outline does not change. The
back is still a crowned arc. It now falls from the tail down to the head, and
it still falls the whole way.

**What changed in `ear_cap.py`.** Swapping the two numbers alone would have
built a wrong cap, because the code took the head to be the thick end in four
places. Each now works either way round.

- `electrode()` was extruded `T_HEAD` tall before the ramp was cut, so the
  tail could never be thicker than the head. It is now extruded to the thicker
  end.
- The box that cuts the ramp started at the head's crown and ran toward the
  tail. With the head thin, the cavity's 0.15 mm clearance strip beyond the
  electrode's crown was left full height, and it cut a slot through the cap's
  back there (0.20 mm³ gone, no material at z 4.40 over the crown). The box is now
  centred, so the ramp runs out past the crown. With the head thick it cuts
  nothing more than before.
- `cap()` made its body the head's back height plus the crown plus 1.0, then
  cut the arc out of it. With the head thin that is 5.80, which would have cut
  the back flat near the tail. It now uses the taller end.
- `check_back()` tested the fall as head minus tail, and measured the rise
  before the fall only at the head's crown. It now takes the size of the fall,
  and measures the rise at the thick end's outer edge, whichever end that is.
  The old rule would have refused the right cap: a fall of -1.50, and a
  "rise" of 1.64 mm read at the thin head. The new rule gives the old numbers
  mirrored: rise 0.0097 at crown 0.40, 0.0304 at 0.45, and 0.50 refused at
  0.059.

`back_arc()` needed nothing. It was already general: the new arc is the exact
mirror of the old one (centre y 29.737 = 28.7 + 1.037, same height, same
radius 295.15), and it passes through both end points to 6e-14 mm. The neck
fillet still lands at every clearance, 0 to 0.45. The comments that called
`T_HEAD` the thick end are fixed, and the build now prints which end is thick.

**Proof that nothing else moved.** With `T_HEAD` 5.0 and `T_TAIL` 3.5 put back
in a scratch copy, the new code builds the same solids as the old code: the
volumes agree to 5e-10 mm³, the bounding boxes to 1e-15 mm, and the solid
difference between them is 0 mm³, for all four parts. The STL files are not
byte-identical. That is the centred box alone: with the old box put back, all
four came out byte-identical.

The ramp is cut at the angle whose sine is 1.5/28.7, so it would rise 1.502
over the length, not 1.5. It meets the 5.0 top 0.04 mm short of the tail, and
the last 0.04 mm is flat (0.034 mm²; on the cavity, at 0.15 clearance, the
flat is 0.19 mm long). The electrode measures 3.503 at y 0.05 and 4.999 at
y 28.65. Before, with the head thick, there was no flat: the thin tail ran on
to 3.498, 0.002 mm under 3.5. Either way it is 0.002 mm.

| | before (head thick) | now (tail thick) |
| --- | --- | --- |
| fit | 0.15 mm all round | 0.15 mm all round |
| electrode | 5.0 head, 3.5 tail, 1.461 cm³ | 3.5 head, 5.0 tail, 1.426 cm³ |
| back at the head (y 0) | 5.95 | 4.45 |
| back at the tail (y 28.7) | 4.45 | 5.95 |
| crown | 0.35 | 0.35 |
| back's high point | y -1.04, at the head | y 29.74, at the tail |
| rise before the fall | 0.0002 mm | 0.0002 mm |
| thinnest floor, `check_back()` (y 0 to 28.7) | 0.80 at y 0 | 0.80 at y 28.7 |
| thinnest floor over the electrode, measured on the STL | 0.800 at the head's crown | 0.800 at both ends (0.7999 at y 28.66, where the ramp meets the flat) |
| thinnest floor at the cavity's very end, thin end | 0.795 at the tail's tip | 0.793 at the head's crown |
| each cap | 0.857 cm³, 19.00 × 31.40 × 5.95 mm | 0.846 cm³, 19.00 × 31.40 × 5.95 mm |
| ladder | 3.468 cm³, 74.20 × 32.00 × 6.25 mm | 3.433 cm³, 74.20 × 32.00 × 6.25 mm |
| plate | the ladder, 2026-11-24 | both caps, 14 min 43 s, 2.37 g PLA, 30 layers |

The two STL floor rows come from vertical rays cast on `ear_cap_left.stl`, old
and new: a 0.05 mm grid over the electrode's outline, plus the centre line at
0.002 mm steps out to the electrode's ends and 0.001 mm steps out to the
cavity's. The floor depends only on y, because the back and the ramp are both
straight across x. The row first read 0.821 / 0.818, from a coarser grid that
missed both ends. Every value is at least 0.79, so this changes no part.

**The plate.** `print/ear_caps_LR_pla_a1.3mf` is the two caps on the A1, PLA,
the crown's flat profile (0.2 mm layers, 3 walls, 15% infill, 5 mm brim, no
support), textured PEI at 65 °C. `print/plate_1.gcode` is its G-code and
`print/plate_1.svg` its first layer. Read back from the G-code, each cap
prints the way the ladder did, open contact face on the bed: the first layer
is only the rim, inside the cap's outline with nothing more than 0.3 mm into
the cavity, and the wire notch is a gap in it on +x for the left cap and -x
for the right. The top layers sit over the tail: at z 6.0 there is material
only from y 24.4 to the tail's end. The slicer turned the caps about 101° on
the bed, one each way, which does not matter. The brim also fills part of each cap's open
side, as it did on plate 2. Clean it off the inside edge before trying a cap.
Nothing has been sent to the printer.

**What else was regenerated.**

- `stl/` and the three `preview-*.svg`. The old STLs are in
  `stl/before_taper_reversed/`. The old previews are in `superseded/`; they
  were drawn on 2026-11-24 before the crowned back, so they showed the flat
  one. `stl/ear_cap.stl` is older still, the single cap of the first version.
  Nothing writes it any more, and it was left alone.
- `superseded/ear_cap_before_taper_reversed.py` is the builder as it was.
- The master's STEPs, `../master/step/ear_cap_left.step`,
  `ear_cap_right.step` and `ear_electrode_ref.step`, were rewritten from these
  builders with `export_step`. Each re-imports as one valid solid within
  0.0004 cm³ and 0.0011 mm of its STL. The frame is unchanged: x across, y
  along with 0 at the electrode's crown, z through with the open contact face
  at z 0. The old STEPs are in `../master/step/before_taper_reversed/`. The
  original builder writes STEPs identical to those old ones (solid difference
  0 mm³), so the method matches. The master's ear caps need re-importing,
  `stage('ears', 'L')` then `('ears', 'R')`.
- The ear dock was rerun against the new caps: `../ear_dock/README.md`.
- The five docs the change touched have their copies from before it in each
  folder's `superseded/`, named `*_before_taper_reversed.md`: this README,
  `../ear_dock/README.md`, `../master/README.md`, `../master/docs/handoff.md`
  and `../test_plate/README.md`. Each matches the hash taken before the run.
  Nothing in them was lost: the edits added text, or kept the old value
  beside the new one or struck through.
