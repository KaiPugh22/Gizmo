# PETG plate: wing follower sleeves and eye click pins (2026-12-12)

Kai, 2026-12-12, asked if the PETG parts left over from the big plate should go on one plate: "Yes, make it".

## Print this

- **Bambu Studio:** `Petg_1212_for_Bambu_Studio.3mf`. Open it, Slice, Print. It is unsliced, because Studio 02.05
  crashes re-reading our Orca G-code (`../lids_1210/README.md`, "Bambu Studio"). The filament preset is named
  Bambu PETG Basic, with the headband's PETG values put back over it.
- **SD card:** `Petg_sleeves_click_pins_A1_PETG_bbs.gcode.3mf` (on the card folder as `../card_1210/PETG_1212.gcode.3mf`).
  **16 min printing, about 23 min with the start, 0.86 g PETG**, 56 layers to 6.80.

## What is on it

| part | qty | from | pose and settings |
| --- | --- | --- | --- |
| wing follower sleeve, 3.0 OD × 2.1 bore × 2.95 | 8 (6 for both wings, 2 spare) | `../wings_1209` (same mesh as `../../cad/wings/stl/follower_sleeve.stl`, moved) | upright, Orca 5 mm outer brim, 2 walls, no supports |
| eye click pin, for the aluminium lid sockets | 6 (2 needed, 4 spare) | `../click_pins_1211` (`../../cad/master/eye_links/click_pin_print.stl` with its modelled brim) | on its head, the brim is in the STL so the slit stays open, Orca brim off, 3 walls |

Both plates' settings, unchanged: the wings' flattened A1 machine and 0.12 process (first layer 0.2), the headband's
PETG filament (245 °C, bed 70, fan off for 3 layers, 13 mm³/s), textured PEI, no ironing. PETG on purpose: the pin's
slit halves are its spring, and the sleeves turn on the M2 screws (memory: PETG only where the material is the mechanism).

After printing: ream each sleeve with a 2.1 drill by hand so it spins on the M2 × 5; snap the ring off each pin and trim
any nub on the lead-in.

## Read back from the G-code

- PETG, 245 / 245 °C, bed 70, textured PEI, no ironing feature, no support feature.
- All 14 objects have a first layer; each sleeve's brim reaches r 6.5 round it; the pins' rings are 13 mm across.
- Packed by `../bambu_repack.py` (zip, byte-identical G-code, md5).

## Rebuild

```bash
~/.local/share/crown-cad/bin/python -I make_layout.py
THIRDEYE_ROOT=$PWD/build THIRDEYE_VER=c2 ~/.local/share/crown-cad/bin/python -I build_plate_blockers.py $PWD/petg.3mf $PWD/layout_petg.json
mv -n layout.json plate_boxes_petg.json; ./slice.sh petg
python3 -I ../bambu_repack.py petg_sliced.3mf Petg_sleeves_click_pins_A1_PETG_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```
