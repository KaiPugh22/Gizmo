# Ear-clip dock

> **Not needed since 2026-12-11.** Kai: "stop using the ear clip and just use the mastoid". The left mastoid
> electrode is the reference now, so there is no clip to park. Kept as a record; do not print.
> `software/firmware/bc_eye/README.md`, "The reference is the left mastoid".

Somewhere to park the ear electrode when the crown is off, or when the ear
channel is not in use. Kai, 2026-11-26: "a little dock or something, like a
little clip thing where you can dock the thing."

![dock](preview.png)

It is one printed part. It snaps over the **elastic anchor** at the end of the
printed band, and it carries a **tongue** that the clip closes on, the way it
closes on an earlobe. Nothing on the band, the covers or the cap changes.

## Do not print this yet

An independent check in the seventh pass found four defects. The README below
was written before it. The full report is
`../master/docs/pass7/dictated-list--verify-ear-dock.md`. None of the four has
been fixed.

1. **The dock can hit the mastoid arm.** The covers now let an arm turn 20
   degrees and the nut slide 4.5 mm. Inside that range the dock's lower front
   finger touches the arm. At the nominal spot and 20 degrees one way it
   clears by only 0.27 mm, and at 25 degrees it overlaps by 0.87 mm³. With the
   nut slid 4.5 mm and the arm turned 7 degrees it overlaps by 1.83 mm³. On a
   bare band with no cover the nut can slide further. At 7.5 mm the overlap is
   19 mm³, and a 59.3 cm head puts the bolt in that range. This was checked
   with a flat arm instead of a bent one, so treat the numbers as rough. The
   README had no arm check.
2. **The lips reach the scalp.** Both lips come down to 0.40 mm from the band's
   skin face, at the band's top and bottom edges, which is where hair is. Against
   the master's head model, the lower lip's tip pokes into the head by up to
   about 0.59 mm. Hair can also catch in the 0.10 mm gap between a lip and the
   anchor. The upper lip clears by about 2 mm. So the claim that nothing
   touches skin or hair is wrong for the lower lip.
3. **The hold depends on how the clip closes, and that was never checked.**
   The tongue is a flat 3.0 mm slab, and its tip sits 18.25 mm from the
   electrode's crown. A clip that pivots closes onto the tip of the tongue, not
   onto the head. If the hinge is at the tail, 28.7 mm from the crown, the jaws
   are 4.02 mm apart at the head's shoulder, not 3.0. That is 1.02 mm open,
   more than the pocket's 0.8 mm, so the pocket would not hold. A hinge at
   24.7 mm gives 4.65 mm, at 35 mm 3.64 mm, and at 50 mm 3.34 mm. If the hinge
   or spring sits between 18.25 mm and the tail, the tongue runs into it and
   the clip cannot dock at all. The hold "has to open 0.8 mm to come off" is
   only true with the hinge far behind the electrode.
4. **The lip strain pulls across the layers.** The dock prints outer face down,
   so each lip stands upright and bends across the layer lines when it snaps
   on. Its inside face meets the block at a sharp square corner with no
   fillet. The 1.08 % strain in this README is the average along the lip, and
   the corner makes it higher there. PLA printed across its layers often
   breaks at 1 to 2 %. That figure is the checker's estimate, not a
   measurement. Print one test lip before the whole part.

**What is needed from Kai: where the clip's hinge is, and how far its jaws
open.** Measure the hinge's distance from the electrode's crown, along the
clip, and the jaw gap when it is open. Defect 3 cannot be settled without
them, and the tongue should not be frozen before they are known.

The check also found four smaller mistakes in the text below, which is left
as it was written:

- the tongue's tip is 6.45 mm short of the wire's centre and 4.6 mm short of
  the cap's wire notch, not 5.1 and 3.3 (the wire's position is measured from
  the electrode's crown, not the cap's);
- the anchor is not "the band point nearest the earlobe". It is 78.6 mm from
  the parked ear position on the long band and 81.0 on the short band, and the
  band is 72.0 mm away at theta 93.5. It is the nearest bare, unclaimed spot;
- the docked electrode's nearest distance to the band is 4.83 mm on the full
  band, and the 4.87 mm below was measured on a rebuilt band end. Both are
  for the old cap, thick at the head. With the reversed caps the rebuilt band
  end gives 5.93 ("Rerun, 2026-12-01"). The full band has not been measured
  again: that check was a scratch script and is not in this folder;
- the 0.3 mm bump is not "about one and a half layers". The lip prints
  upright, so the bump's height lies in the print's flat plane, under one
  0.42 mm line width, and the flank spans about 2.75 layers. XY accuracy
  decides whether it comes out, so check that the slicer keeps it.

| | |
| --- | --- |
| part | 38.3 x 31.5 x 15.2 mm, 6.15 cm³, about 7.6 g PLA |
| fastening | two snap lips over the anchor's top and bottom faces; no bolt |
| what the clip closes on | 3.0 mm of tongue under a 0.8 mm deep head pocket (3.8 at the rim) |
| sides | one part fits either end of the band (it is symmetric top to bottom) |
| how many | one, on the left end, for `REF`. A second if a right-ear clip is ever used. |

## Where it lives: the band's elastic anchor

The backlog asked: band, pendant or crown strap?

- **The crown strap does not exist today.** `CROWN_LUG = False` in
  `headband.py`, so there is no strap to hang it on.
- **The pendant is a separate piece.** The master hangs it "roughly where a
  pendant hangs"; it is not attached to the band. When the crown comes off,
  the pendant stays on the wearer and the clip goes with the crown, so a dock
  on the pendant is out of reach exactly when it is needed.
- **The band end is where the ear lead leaves the band.** The lead runs from
  the left earlobe up behind the ear to the band. The band's last point is the
  elastic anchor (`END_BOSS`): on the long band it spans theta 108.4 to 115.6
  degrees, centred at x 72.4, y -37.0, just behind the mastoid arm's station at
  100. On the short band it sits at theta 68 to 75, in front of the ear. Either
  way it is the band point nearest the earlobe: about 79 mm (long) or 81 mm
  (short) in a straight line from the master's parked ear position `EAR_POS`,
  which is not a fitted position. next-pass 3e's wire groove would also end
  there, because the wooden cover stops at the anchor. So when the crown is
  off, the clip dangles from the band end. Parking it there takes no extra
  lead and no re-routing.

The anchor is also the one part of the printed band's outer face that no
wooden cover sits on. `wood_covers()` clips the last cover at
`end_s - END_BOSS_ARC`. The arm notches are the only other bare face, and the
arms pivot there.

## How it holds on

The anchor is 3.6 mm thick and 28.5 mm tall, and has a r 1.0 round on all
four long edges. The dock grips it from the outside only.

- **Lips.** A 1.4 mm lip runs over the anchor's top face and another over its
  bottom face, 0.10 mm clear. Each lip ends 0.40 mm out from the band's skin
  face, so nothing goes past the anchor's own skin face (0.20).
- **Detent.** A 0.30 mm bump on each lip tip sits in the anchor's inner round.
  When it is seated, the bump stands 0.04 mm clear. Sliding on or off, the
  bump rides the flat top face, which bends each lip 0.20 mm: 1.08 % strain at
  the lip root by beam theory. The anchor's outer round is the lead-in.
  Measured on the full band, pulling the seated dock out 0.1 mm gives
  0.08 mm³ of overlap, and 0.3 mm gives 0.57 mm³. So it is caught, not just
  resting there.
- **Seat bars** stop it on the anchor's outer face, 0.05 mm clear. They sit at
  |z| 10.5 to 13.1, above the webbing and short of the round.
- **End locators.** Fingers on the anchor's front and rear end faces stop it
  sliding along the band. The front pair stays above z 11.9. No cover flange
  reaches above 11.7, so the fingers clear the cover today and with any
  thicker roof.
- **A 3 mm channel** runs under the block at |z| < 10.5. The elastic wrapped
  round the anchor goes through it, and so does a lead coming out of the
  cover's end.

## The tongue

The tongue points **rearward**, so a parked clip lies along the elastic behind
the band end. Pointing outward would make it stick out like an ear. Pointing
up would put it above the band.

- The pocket on its head-side face is the **capped** electrode's outline from
  `ear_cap.outline()`, at `CLEAR + WALL` = 1.35 plus 0.40 clearance. So the
  clip docks with its cap on.
- The head sits in the pocket. Its 19.0 mm disc cannot pass the 14.5 mm neck
  of the pocket toward the tip, and it cannot slide sideways or toward the
  root. To come off, the clip has to open 0.8 mm, and its spring resists that.
- The tongue is 23.0 mm wide and reaches 20.0 mm past the pocket's crown. The
  wire leaves the cap 24.7 mm from the cap's crown, so the tongue stops 5.1 mm
  short of the wire's centre and 3.3 mm short of the cap's wire notch.
- **The electrode faces the head when docked.** The pocket is on that side.
  The other face is flat for the other jaw.
- The tongue sits far enough out that the docked jaw clears one layer of
  webbing wrapped over the anchor (estimated as 1.5 mm) by 1.2 mm. The seated
  capped electrode ends up 4.87 mm from the band at its nearest (5.93 with
  the reversed caps, see "Rerun, 2026-12-01").

## Checks run

All from `ear_dock.py`, against `headband.py` and `ear_cap.py`'s own builders
(the frozen headband copy of 2026-11-27 for this run):

| check | result |
| --- | --- |
| dock vs band end, long band (rebuilt from `swept_bar`) | 0.0000 mm³ |
| dock vs the full `build_band_v3()` solid, long | 0 mm³, 0.03 mm nearest |
| same, short band, same part moved to its anchor | 0.0065 mm³, a touch at the detent (curvature R 118.7 vs 115.8) |
| docked capped electrode vs dock / vs band | 0 / 0 mm³ |
| nearest the dock comes to the band's skin ellipse | 0.40 mm |
| dock vs the last wooden cover's end, `WOOD_T` 7.0 and 10.3 | 0 / 0 mm³ |
| overhang past 45° (from the STL) | 0.00 mm²; steepest down-facing face 36.9° from vertical (the bump's back flank) |
| bed face | 969 mm² |
| walls | lip 1.40, finger 1.40 x 1.20, pocket rim 1.60, tongue under the pocket 3.00 |

## Rerun, 2026-12-01: the ear caps' taper reversed

The ear cap's thick end is now the tail (`../ear_cap/README.md`, "Taper
reversed"). The dock reads the cap from `ear_cap.py`, so it was rerun.
Nothing in the dock was changed.

- **The live `headband.py` no longer runs this script to the end.** Its new
  `WOOD_ARC_LIFT` (2.0, 2026-12-01) makes the 6 mm cover stub in the
  wooden-cover check raise "a 2.1 rise is too tall for a cover this short".
  It does so with the old cap and the new one alike. So both runs used the
  pass-7 frozen headband, `../master/docs/pass7/headband_before_pass7.py`,
  through `HEADBAND_PY`. With the old cap that reproduces both shipped STLs
  byte for byte.
- **Every check prints the same as before but one:** the docked capped
  electrode's nearest distance to the band went from 4.87 to 5.93 mm. The
  capped jaw is still 5.95 thick (1.4e-8 mm apart), so the levels, the pocket
  and the tongue do not move. The dock is the same solid (difference 0 mm³);
  its STL differs only in how it is meshed. The checks the live headband did
  reach, before the crash, agree too.
- The docked electrode's nearest approach to the skin ellipse went from 6.94
  to 8.56 mm. Its thick tail hangs past the tongue's tip, where the head falls
  away.
- `stl/ear_dock.stl` and `stl/ear_dock_on_band_L.stl` were rewritten; the old
  ones are in `stl/before_taper_reversed/`. `preview.png` was not redrawn,
  because its script was scratch, so it still shows the old taper on the
  docked cap. A copy is in `before_taper_reversed/`.
- The four defects above are untouched, and so is "Do not print this yet".

To repeat it:

```bash
HEADBAND_PY=hardware/cad/master/docs/pass7/headband_before_pass7.py ~/.local/share/crown-cad/bin/python -I hardware/cad/ear_dock/ear_dock.py
```

## Printing

`stl/ear_dock.stl` is already in print orientation: the outer face is on the
bed and the pocket faces up. It needs no supports. Use PLA (it is not a
spring) on the A1 with a 0.4 nozzle. **Not sliced.** The 0.3 mm bump is about
one and a half layers at 0.2 mm, so it will come out coarse.

`stl/ear_dock_on_band_L.stl` is a reference, not for printing. It is the dock,
the last 30 mm of the long band and a docked capped electrode, in band frame,
on the left end.

## Not checked, and assumptions

- **The clip's jaw gap, opening and hinge position are unknown.** The model
  only has the electrode (`ear_electrode_ref`), not the clip around it. The
  dock assumes three things. The jaws open at the electrode's head end, with
  the hinge toward the tail. They close below 3.0 mm. They open past 3.8 mm.
  An earlobe-rated clip should do all three, but that is not measured.
  `FLOOR_T` is the one number to change.
- **The other jaw's shape is unknown.** It meets the flat outer face. The
  envelope of the parked clip on that side has not been checked against
  anything, but nothing of the crown is out there.
- **How the webbing is threaded** is assumed to be one layer wrapped over the
  anchor's outside (`WEB_V`, 1.5 mm, an estimate). If it is threaded double,
  the channel still clears 3 mm, but the parked clip's 1.2 mm margin over it
  shrinks.
- **The detent force is not known.** The strain is beam theory. Neither
  insertion nor pull-off force has been measured. If it comes off too easily,
  raise `BUMP` before anything else. It still needs no change to the band.
- **Hair is not modelled.** The dock and the parked clip are kept outboard of
  the band's skin face and of the webbing. That is the claim, and it is
  geometric only.
- Not printed, not tried on a band, not tried with the real clip.

## Running it

```bash
~/.local/share/crown-cad/bin/python -I hardware/cad/ear_dock/ear_dock.py
```

Takes about 6 s. It reads `../headband/headband.py`, or the file named in
`HEADBAND_PY`, and `../ear_cap/ear_cap.py`, writes both STLs, and prints the
checks above. The full-band check (about 45 s) and the preview were scratch
scripts. They are not part of this folder.
