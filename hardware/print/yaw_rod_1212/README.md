# Eye yaw rod, bolted (2026-12-12)

**`Yaw_rod_bolted_A1_PLA_bbs.gcode.3mf`: PLA, about 17 min, 1.1 g. Two rods: one to fit, one spare.**

- The part is `../../cad/master/eye_links/yaw_rod_bolted_print.stl`, used unchanged. What it is and how it goes
  together: `../../cad/master/docs/yaw-rod-bolted.md`.
- **Pose:** upside down, on its flat top (z −6.7 in the eye's frame).
  - The crank disc, the lever disc's flat and the bar all sit on the bed: 75 mm² of first layer per rod.
  - The crank pin points straight up. Its hollow neck has 0.35 walls, and printing it vertical is what keeps them whole.
- **Supports:** tree, from the build plate only, 30°.
  - They go under the lever pin, which lies along the bed about 0.9 above it, and under the round part of the lever disc.
  - There is also a two-layer support base beside the bar.
  - Support blockers sit over both nut pockets, so no support is built inside them. The crank pocket's roof is a
    4 mm bridge.
- **Settings:** 0.12 layers (0.2 first), three walls, 100 % infill (the parts are tiny), outer brim 5 mm, no ironing.
  Profiles are the wings' flattened A1 machine and 0.12 process, with the eye plates' Bambu PLA Basic (220 °C, bed 65).
- Checked in the G-code: PLA, Textured PEI Plate, 0 ironing moves, support only at the lever end and the base by the
  bar (`Yaw_rod_layer1.png`).

After printing:
- pull the support off the lever end;
- press an M2 nut into each hex pocket (warm it on the iron if it's tight);
- run an M2 screw through each pin's bore (a Ø2.0 drill by hand if it binds).

## Rebuild

```
~/.local/share/crown-cad/bin/python -I ../../cad/master/tools/yaw_rod_bolted.py
~/.local/share/crown-gaze-venv/bin/python -I make_plate.py
./slice.sh
cp yaw_rod_sliced.3mf Yaw_rod_bolted_A1_PLA.gcode.3mf
python3 -I ../bambu_repack.py Yaw_rod_bolted_A1_PLA.gcode.3mf Yaw_rod_bolted_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I layer1_png.py Yaw_rod_bolted_A1_PLA_bbs.gcode.3mf Yaw_rod_layer1.png layout.json
```

`build_plate_blockers.py`, `layer1_png.py` and `project_settings.config` are copies from `../click_pins_1211`.
