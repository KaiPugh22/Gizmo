# Plate 1212b: the plate_1212 reprint, without the lids (2026-12-12)

Kai, 2026-12-12: "the PLA print from last night had layer shifting, so I think we're going to have to redo it", then
"The U-shaped parts came out okay. Like the thing that has like a groove in, they seem fine. But everything else seems
pretty not great."

Reading: the U-shaped parts with a groove are the two eyelids printed on their side (each is a U from above, with the
sleeve's slot). They are kept from last night and left off this plate. Everything else from `../plate_1212` is on it again.

## Print this

- **SD card:** `Plate_1212b_reprint_no_lids_A1_PLA_bbs.gcode.3mf` (on the card folder as `../card_1210/PLATE_1212B.gcode.3mf`).
  **6 h 21 m, 54.6 g PLA**, 179 layers of 0.12 (first 0.2), tallest part 21.55 (the spacers).
- **Bambu Studio:** `Plate_1212b_for_Bambu_Studio.3mf`, unsliced: open, Slice, Print. Preset name "Plate 1212b calm 0.12".

## What is on it (29 objects)

The pink cradle twice (plain and seat-eased); both sectors and 25T pinions; both printed lower base layers; two stand-in
racks; both 16T pinions; both cassette spacers; the left cassette clamp; the left leaf (a stand-in until the aluminium one
is cut: `../../cnc/plate10_100x100`, file 4); two spacer sets; four assembly shims; three bolted yaw links; four buttons.
Same meshes, same per-part settings and brims as `../plate_1212`.

## What changed against layer shifting

Last night's plate ran at the A1's top motion settings. A shift there is usually the head catching a curled edge or a
blob at speed, or the motors skipping on hard moves. So this one moves gently:

| setting | plate_1212 | plate_1212b |
| --- | --- | --- |
| travel speed / acceleration | 700 mm/s / 10000 | 250 / 4000 |
| first layer travel acceleration | 6000 | 3000 |
| default acceleration | 6000 | 3000 |
| outer / inner wall acceleration | 2500 / default | 1500 / 2500 |
| sparse infill / solid infill / gap speed | 430 / 350 / 350 | 150 / 120 / 80 |
| outer / inner wall / top speed | 90 / 200 / 90 | 60 / 100 / 60 |
| avoid crossing walls | off | on (travels go round parts) |
| gap between parts | 3 mm | 5 mm |

Unchanged: z-hop 0.4 on every retraction, 0.12 layers, PLA grip filament, textured PEI, no ironing, the brims.

Before starting it, worth a minute on the printer: look for a blob on the nozzle, and run the printer's own
calibration if the belts may have been knocked. A slicer change can't fix a loose belt.

## Read back from the G-code

`../profiles_a1/check_plate.py`: OK. 29 objects, all with a first layer. Accelerations in the G-code: 4000, 3000, 2500,
1500 and lower, apart from Bambu's own start and nozzle-check moves. Packed by `../bambu_repack.py`.

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/plate.3mf $PWD/layout_plate.json
mv -n layout.json plate_boxes_plate.json; ./slice.sh plate process_1212b_0.12_calm filament_pla_grip
python3 -I ../bambu_repack.py plate_sliced.3mf Plate_1212b_reprint_no_lids_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```
