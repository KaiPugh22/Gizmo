# Overnight plate, night of 2026-12-10

Kai, 2026-12-10: "prepare a plate for tonight overnight, which has the band in, as well as we were having bed adhesion
issues last time ... might be worth including some other stuff as part of that."

## Print this

> **2026-12-12: the band on this plate is not wanted.** It is the band with the longer front plate, for the under-eye
> station, and the under-eye arms are retired (`../../cad/headband/docs/under-eye-arms.md`, "Retired, 2026-12-12").
> The band printed before 2026-12-09 is the right one. The wing parts and the cradle on this plate are unaffected.

> **2026-12-11:** the wing sectors and 24T pinions on this plate are the old 1:1 gears; the wing now turns out parallel
> to the eye on 25T on 23T, and those come from `../wings_parallel_1211`. The rest of this plate is unchanged.

**`Overnight_band_wings_A1_PLA_bbs.gcode.3mf`**: **5 h 52 m, 64.6 g PLA**, 0.12 mm (first layer 0.2), textured PEI,
no ironing. On the card it is `NIGHT_A.gcode.3mf` (`../card_1210`); `NIGHT_B.gcode.3mf` is the same G-code in Orca's
own packaging, in case A sticks at loading.

![first layer](Overnight_layer1.png)

| part | why it's on | from | brim | supports |
| --- | --- | --- | --- | --- |
| `band_v3_long` | The band with the third under-eye bolt station has never been printed: last night's plate did not run. | `../overnight_1210/build/c2/print/parts/band_v3_long.stl` (64k triangles), on edge, at (17, 17) as before | 12 mm, no gap | tree, as on the 2026-12-10 plate |
| every printed wing part: 2 sectors, 2 pinion24, 2 pinion16, 2 leaves, 2 cassette spacers, 2 cassette clamps, 4 assembly shims, 2 spacer sets | First prints. The same posed meshes and per-part settings as `../wings_1209` (`layout_precision.json`); volumes checked against `../../cad/wings/stl` after the 2026-12-10 joint fixes: unchanged. | `../wings_1209/build/c2/print/parts` | modelled 5 mm ring (shims 3 mm); Orca 5 mm on the spacer sets | none |
| `cradle_yellow` | A spare, in case the short cradle print (`../card_1210/CRADLE_A.gcode.3mf`) fails again. | `../overnight_1210/build/c2/print/parts/cradle_yellow.stl` | 5 mm, full width (supports start 5.2 mm out) | tree under the cup rim |

## Bed adhesion (the cradle lifted on 2026-12-10)

`profiles/process_overnight_0.12_grip.json` and `profiles/filament_pla_grip.json` are the wings' 0.12 profiles with:

| setting | was | now |
| --- | --- | --- |
| first-layer speed, walls | 50 mm/s | 30 mm/s |
| first-layer speed, infill | 105 mm/s | 50 mm/s |
| slow layers after the first | 0 | 3 (speed ramps up over them) |
| fan off for the first layers | 1 | 3 |
| first-layer nozzle temperature | 220 °C | 225 °C |

The bed stays at 65 °C: a hotter bed would fatten the gear teeth that sit on it. Every part has a brim or ring.
Wash the plate with dish soap first; one dirty patch is the likeliest reason a single part lifted.

## Layout

`make_layout.py` keeps the band where it was and packs the other parts round its arch on a 1 mm grid: 3 mm between
brims, 5 mm from the bed's edges, clear of the A1's purge line at the front. Checked in the G-code: 20 objects, each
with a first layer; 4 Orca brims (band, cradle, 2 spacer sets); no ironing; flow cap 21 mm³/s.

## Rebuild

```bash
PY=~/.local/share/crown-cad/bin/python
$PY -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 $PY -I build_plate_blockers.py $PWD/overnight.3mf $PWD/layout_overnight.json
mv layout.json plate_boxes_overnight.json; ./slice.sh overnight process_overnight_0.12_grip filament_pla_grip
python3 -I ../bambu_repack.py overnight_sliced.3mf Overnight_band_wings_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I layer1_png.py Overnight_band_wings_A1_PLA_bbs.gcode.3mf Overnight_layer1.png plate_boxes_overnight.json
```
