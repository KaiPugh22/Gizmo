# Stone cradles and LED caps for the crown's arms (2026-12-06)

Kai, 2026-12-06, looking at the master's stone holders: "the holders aren't the same as the test ones
... The hole needs to be bigger and have space for a heat set insert, and also smooth out the steps. You
might need to make the jaws just a bit taller for it to work. And maybe make it so that the LED is more
like press fitted rather than ... floating ... have it so that like the LED actually presses into the thing."

![the four cradles](StoneCups_cradles.png)

## Print this

**`StoneCups_A1_PLA.gcode.3mf`**: four cradles (green, gray, yellow, pink) and four LED caps. **1 h 57 m, 17.2 g
PLA**, 0.12 mm, textured PEI, tree supports (under each cup's rim, which overhangs the spigot), 3 mm brims, no
ironing. `bed_grip`: every part is held. First layer: `StoneCups_layer1.png`.

## What changed, against the master's cups (`../../cad/master/fusion_master.py`, `_cup_features`)

| | the master today | these |
|---|---|---|
| seat, wall, jaw shape and lean | the tested holders' (`docs/stone-seats.md`) | the same, untouched |
| jaws | stacked 1.0 mm slabs, visible as steps | **0.25 mm steps**, about two print layers: smooth |
| jaw height over the seat floor | +2.0 over the tested holders (2026-12-01) | **+3.0**: green and yellow 11.25, gray 13.50, pink 13.20 |
| fixing | two dia 1.6 M2 pilots at y +-8 | **two M3 heat-set insert holes**, dia 4.0 x 5.5 deep from the back of the spigot, at y +-6.8 |
| light path | a dia 12 tube, the LED floating in it | **a dia 5.0 bore the LED presses into**, through the spigot and floor, tip 0.3 under the stone |
| LED cap | a tower holding the LED loosely, 1.9 short of the stone | a flat 24 x 3 flange; the LED's rim is trapped in a seat at its base, legs out through a 4 x 1.6 slot |

**Why the inserts are at y +-6.8, not 8.** The spigot is dia 19.6 (the arm's ring bore less 0.4). An M3 insert hole at 8 would
break out of its side. At 6.8 it keeps 1.0 mm to the spigot's edge and 2.3 to the LED bore. That is only possible because the
dia 12 light tube is gone: with it there was no room for anything bigger than the old M2 pilots.

**The LED.** A nominal dia 5.0 bore prints about 0.1-0.15 small, so the LED's body is gripped over the spigot and floor
(6.3 mm), and the cap holds its rim from behind. If it is too tight, run a 5 mm drill through by hand.

**Screws.** M3 through the cap into the inserts: M3 x 8 with just the cap. With the wooden cover behind it (its back is 9 mm
behind the arm), about M3 x 14 countersunk, and the cover's holes need to move to y +-6.8 and grow to 3.4 mm. The
cover is still a stand-in in the master.

## How the jaws are built

`../../cad/master/tools/stone_cups_print.py` builds the base (spigot, cup, seat, LED bore, insert holes) as one solid with
build123d. Each jaw is a stack of 0.25 mm slabs from `stone_seats.py`, and fusing hundreds of thin slabs with the CAD kernel
left jaw tops floating free. So the slabs stay separate closed shells in the STL, each overlapping the one below by 0.1 mm,
and the slicer unions them in every layer. Checked in the gcode: each jaw prints as one clean outline at every height.
The STLs are therefore not single solids: fine to print, not for CAD.

`stone_seats_print.json` is `../../cad/master/tools/stone_seats.py` run with `PRONG_STEP = 0.25` and `PRONG_EXTRA = 3.0`,
written here rather than over the master's `stone_seats.json`, so the master is unchanged.

Rebuild:

1. Run `stone_seats.py` with those two settings into this folder. The test plate moved to `hardware/print/test_plate`, so point
   `YELLOW_PY`/`YELLOW_STL` there.
2. `~/.local/share/crown-cad/bin/python -I -B ../../cad/master/tools/stone_cups_print.py stone_seats_print.json stl [colour]`
   (one colour per process runs four at once, about 3 minutes).
3. Slice the four cradles plus four `led_cap.stl` with `profiles/` (`process_stones_0.12.json`), `--arrange 1`.

**In the master:** since 2026-12-09 `fusion_master.py` and the master's `stone_seats.json` build these cups: the same seats, 0.25 jaws, inserts, LED bore and cap, with the jaws as solid slabs rather than shells. The wooden cover's holes moved to y +-6.8 at 3.4 mm with an M3 countersink. Rebuilt in the Fusion master 2026-12-09, which was saved as v15 with them (`../../cad/master/docs/handoff.md`). `../../cad/master/docs/stone-seats.md`, "Printable cups".

## Damaged STLs (found 2026-12-11)

- All four `stl/cradle_*.stl` read back with NaN and ±3e38 coordinates. Their sizes and triangle counts look right, so
  the damage is in the floats.
- The meshes inside `stone_cups_sliced.3mf` (`3D/Objects/cradle_*.model`) are clean: finite, no zero-area triangles,
  23.4 × 30 × 19.5 for pink. Take a cradle from there.
- `../lids_1210/make_studio_project.py` does this for the pink one. Rebuilding with `stone_cups_print.py` would also
  replace the STLs.
