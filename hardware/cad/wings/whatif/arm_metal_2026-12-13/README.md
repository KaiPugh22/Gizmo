# Wing swing arm in metal: comparison (2026-12-13)

Kai asked: "make that out of aluminium but still 3D print the gear to go on it? Or make some kind of machinable version of it". Three designs were briefed. Two came back. `compare.png` shows them side by side in W at the same scale (grey is 6061, orange is PLA). `compare_picture.py` redraws it.

| | A: alu arm + printed gear | B: thin plate on printed gear | C: fully machined |
|---|---|---|---|
| Works first time (fit, mesh, strength) | 7 | 3 | 0 |
| Easy for Kai tonight | 7 | 6 | 0 |
| Changes elsewhere | 9: the block is unchanged | 5: the block's front setup changes for the fix | n/a |
| Looks | 7 | 6 | n/a |
| Stock | 5 mm 6061, a 40 x 45 blank | 5 mm 6061, a 45 x 50 blank | none |
| Clash state, as I re-checked it | arm vs nuts 0, arm vs gear 0 | **arm vs fasteners 4.59 mm³ (confirmed)** | not built |

How deep the judging went: the Mac was at 3 % battery with about 6 minutes left, so I did not repeat the full swing sweeps. I ran booleans on the delivered W-placed STEPs with crown-cad python, read both check JSONs and looked at the pictures. The mesh figures are the designs' own; I did not reproduce them.

## Recommendation: A

- **The block stays as it is.** A fits the oak block's existing ARM_NEST pocket and uses its two M3 x 10 countersunk holes, so the block CAM being built now still holds.
- **The teeth are unchanged.** It uses `wings.swing_sector_teeth()`, and its pose-by-pose boolean against today's `sector_part()` shows the 25T overlap is identical (0.000 mm³ difference). So the servo numbers and firmware don't change.
- **One setup, 2.5D, from the one face.** It uses T9, T3 and T1 on tape plus clamps, with no flip and no T4. This fits [CNC one feature at a time] and [Z1 workholding].
- **It is clash-clean.** My spot booleans agree.
- **The torque has a proper path.** The arm sits 2 mm deep in a pocket shaped like itself, and two screws into inserts hold the parts together.

Caveats to fix while making it:

- The walls beside the two nut windows are 0.9–1.2 thick, and the bridge over each window is 1.2. Finish them gently with T9, using shallow steps.
- The square nuts stand 0.25 proud of each face of the plate.
- The packer sets the position along the turntable axis. Sand it to fit.

## Why not B

B's own clash check found that its square nuts overlap the plate. I confirmed the overlap at 4.59 mm³. B's fix moves the block's two arm countersinks to a single one at x -21. That changes the block that was just rebuilt, and the fix was never rebuilt or re-checked. Its gear (the old sector sliced) is a neat idea, but it is not as far along.

## Why there is no C

The C agent stopped. The request relayed to this run was Kai's "quick PLA file of the eyelids with the shaft, printed on its side with the old supports", not this arm. It refused the off-request study. **That eyelid print file is still not made by any step of this run.** The main session should pick it up.

## What Kai must decide

- **Stock:** both designs need a 5 mm 6061 sheet blank of about 40 x 45. Is there 5 mm sheet on hand, as listed? Neither design uses the 10 mm plate, which matches "maybe not from the 10 mm". If there is no 5 mm sheet, A could be cut from 10 mm only after facing it down, which adds a setup.
- **Fasteners:** A needs 2 DIN 562 M3 square nuts, 2 M3 x 10 countersunk screws (gear to arm), 2 M3 heat-set inserts and 1 M3 hex nut. Are the square nuts in the box? A hex nut also fits the window but stands 0.7 proud.
- **Material:** the gear stays PLA, as before.

## Worth grafting from the runners-up

- **From B:** carry the turntable screw as a countersunk screw coming down through the metal, with a nut under the washer, so the hub clamp is metal on metal. A already ends the screw in a nut pocketed in the arm.
- **From B:** make the gear by slicing the old sector solid. This keeps the hub and axis hole exactly as they were; A should keep its hub bore on the old axis to match.
- **From B:** a lightening window in the plate to win back the 1–3 g. A is about 3 g heavier than the printed sector.

## Flag for the wings.py owner (from A, not re-checked here)

A says that the live wings.py (modified 08:04 today) puts the CURRENT sector up to about 16.5 mm³ into the 25T, and that the ±3° in-mesh test fails at beta 34.5, 106.5 and 112.5. B says that at 178.5 the current sector overlaps the pinion by 17.1 mm³. Both point at the shared gear geometry upstream of these designs. I did not reproduce this for lack of battery. It should be checked before anything is printed or cut.

Files: `compare.png`, `compare_picture.py`. Neither design's own files were edited.
