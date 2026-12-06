# build:ear-dock

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I built the ear-clip dock as one printed PLA part. It snaps onto the elastic anchor (END_BOSS) at the end of the printed band, and nothing on the band, the wooden covers or the cap had to change. Not printed, not sliced, and not tried with the real clip.

**Where it lives: on the band.**
- The crown strap is not there today (CROWN_LUG = False).
- The pendant is a separate necklace, so it stays on the wearer when the crown comes off, which is exactly when the clip needs somewhere to go.
- The band end is where the ear lead leaves the band. The anchor is the band point nearest the earlobe:
  - long band: theta 108.4 to 115.6 deg, centred at x 72.4, y -37.0, just behind the mastoid arm's station at 100; about 79 mm in a straight line from the master's parked EAR_POS.
  - short band: theta 68 to 75, in front of the ear; about 81 mm.
- The wooden cover stops at the anchor, so its outer face is bare. A clip that dangles from the band end parks there with no extra lead.

**How it holds on (outside only).**
- Two 1.4 mm lips go over the anchor's top and bottom faces.
- A 0.30 mm bump on each lip sits in the anchor's r 1.0 inner round. Seated, it stands 0.04 mm clear. Sliding on or off bends each lip 0.20 mm, about 1.08 % strain by beam theory.
- Seat bars stop it on the anchor's face. Fingers on the two end faces stop it sliding along the band; the front pair stays above z 11.9, clear of any cover (no cover flange reaches above 11.7).
- A 3 mm channel under the block, at |z| < 10.5, leaves room for the elastic and the ear lead.
- Nothing of the dock comes closer than 0.40 mm to the band's skin face; the anchor's own skin face is at 0.20.

**The tongue.**
- It points rearward, so the parked clip lies along the elastic.
- The pocket on its head side is the capped electrode's outline from ear_cap.outline(), plus 0.4 mm clearance, 0.8 mm deep. The 19.0 mm head cannot pass the 14.5 mm neck, so the clip has to open 0.8 mm to come off.
- The jaws close on 3.0 mm of tongue under the pocket, 3.8 mm at the rim.
- The electrode faces the head when docked. The seated capped electrode ends up 4.87 mm from the band.

**Checks run.**
- Interference with a rebuilt band end: 0 mm3. Against the full build_band_v3() solid: 0 mm3 on the long band, and 0.0065 mm3 on the short band, a touch at the detent.
- The detent catches: pulling the seated dock out 0.1 / 0.3 mm gives 0.08 / 0.57 mm3 of overlap with the band.
- Docked electrode vs dock and vs band: 0 / 0 mm3.
- Against the end of the last wooden cover at WOOD_T 7.0 and 10.3: 0 / 0 mm3.

**Printing.**
- 38.3 x 31.5 x 15.2 mm, 6.15 cm3, about 7.6 g PLA.
- Prints outer face down, pocket up, no supports.
- Nothing overhangs past 45 deg; the steepest down-facing face is 36.9 deg from vertical (the bump's back flank).
- 969 mm2 on the bed.
- Walls: lip 1.4, finger 1.4 x 1.2, pocket rim 1.6, tongue under the pocket 3.0.
- The 0.3 mm bump will print coarse.

## Numbers

| what | value |
|---|---|
| part size | 38.3 x 31.5 x 15.2 mm, 6.15 cm3, ~7.6 g PLA |
| anchor (long band) | theta 108.40-115.55 deg, 3.6 thick, +-14.25 tall, slot +-10.25 |
| tongue thickness the clip closes on | 3.0 mm under the pocket, 3.8 mm at the rim |
| pocket | 0.8 deep, capped outline + 0.4 clearance (19.8 head, 14.5 neck) |
| detent | 0.30 bump, 0.20 mm lip deflection, 1.08 % strain, 0.04 mm seated gap |
| interference, long / short band | 0 / 0.0065 mm3 |
| nearest approach to the band's skin face | 0.40 mm |
| docked electrode to band | 4.87 mm |
| overhang past 45 deg | 0.00 mm2 (steepest 36.9 deg) |
| bed area | 969 mm2 |

## For the main session

1. Nothing needs editing in files outside ear_dock/. The dock fastens to the band's existing elastic anchor with no change to any part.
2. Optional, in Fusion: to show the dock in the master, import /Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/stl/ear_dock_on_band_L.stl as a mesh with no transform. It is in band frame (x across, y forward, z up, 0 on the band centreline), on the left end of the long band. It holds the dock, the last 30 mm of the band end as rebuilt here, and a docked capped left electrode, so delete or hide the band-end and electrode bodies after import if only the dock is wanted. For a placed dock alone, rerun ear_dock.py with a line exporting mirror(dock, Plane.YZ). One file per import call, as the Fusion traps say.
3. In shared docs: the backlog row "A dock or clip for the ear electrode" (master/docs/backlog.md) can point to hardware/cad/ear_dock/README.md, and the open question "Where the ear electrode dock lives" can be answered: on the band's elastic anchor, left end.
4. Rerun after headband.py settles: ~/.local/share/crown-cad/bin/python -I hardware/cad/ear_dock/ear_dock.py. By default it reads the live headband.py. This run used the frozen copy through HEADBAND_PY. If END_BOSS_*, BAND_T, ARRIS_R or the cover's flange height change, the dock follows on rerun.
5. Before printing, ask Kai for the real clip's closed jaw gap, how far it opens, and where its hinge is. FLOOR_T (3.0) and the 3.8 rim assume it closes below 3.0, opens past 3.8, and is hinged at the tail.

## Open

- The clip's jaw gap, opening and hinge position are unmeasured. The model only has the electrode, not the clip around it. The design assumes the jaws open at the head end, close below 3.0 mm and open past 3.8 mm.
- The other jaw's shape is unknown. It meets the flat outer face of the tongue.
- How the webbing is threaded is assumed: one 1.5 mm layer over the anchor's outside (WEB_V, an estimate). Doubled webbing still fits the 3 mm channel but shrinks the parked clip's 1.2 mm margin over it.
- Detent force is beam theory only. Neither insertion nor pull-off force has been measured. BUMP (0.30) is the first thing to change.
- Not printed, not sliced, not fitted on a band, not tried with the real clip.
- The ear-lead route through the channel assumes next-pass 3e's groove ending at the cover's end. That route is not decided.
- Hair is not modelled. The no-skin-or-hair claim is geometric only: everything stays outboard of the band's skin face and of the webbing.
- The tapered caps are still not confirmed as verified (ear_cap README); the pocket is sized to them.
- A stray ear_dock/__pycache__ folder was created when my scratch scripts imported ear_dock.py. It is harmless, and I could not delete it under the no-delete rule. ear_dock.py now sets dont_write_bytecode.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/ear_dock.py`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/README.md`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/preview.png`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/stl/ear_dock.stl`
- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/ear_dock/stl/ear_dock_on_band_L.stl`
