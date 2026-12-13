# Eye click pins (2026-12-11)

**`Click_pins_A1_PETG_bbs.gcode.3mf`: PETG, about 21 min, 0.56 g. Six pins: two for the horn sockets, four spares.**

- The part is `../../cad/master/eye_links/click_pin_print.stl`, used unchanged. It is described in
  `../../cad/master/docs/eye-links-alu.md` ("The sockets and the click pin").
- **PETG on purpose:** the slit halves are the spring that holds each link on (memory: PETG only where the material is
  the mechanism).
- Printed as the file is posed: on the head (the click end), shank up.
  - Standing on the shank instead would leave the Ø4.2 collar as a flat 1 mm overhang at 4.75.
  - In this pose the only overhang is the head's 45° lead-in.
- Settings: 0.12 layers (0.2 first layer), three walls, no supports, no ironing. Profiles are the wings' flattened A1
  machine and 0.12 process, with the headband's PETG filament (245 °C, bed 70).

## Why the brim is modelled

- The 0.6 slit runs all the way to the bed. An Orca outer brim dipped into the slit's mouth on the first layer, which
  could glue the halves together.
- So each pin carries its own brim in the STL, the way `../eye_fix/outer_brim.py` and the wings' hull brims do: one
  0.2 layer, a 5 mm ring starting 0.1 off the head's r 1.7 bed outline. Orca's brim is set to none.
- Checked in the G-code (`Pins_layer1.png`, plus layers at z 0.56, 2.0 and 5.0): the slit stays open on every layer,
  the first included. The ring joins the head like a normal brim, so snap it off and trim any nub on the lead-in.

## Rebuild

```
~/.local/share/crown-gaze-venv/bin/python -I make_plate.py
./slice.sh
cp pins_sliced.3mf Click_pins_A1_PETG.gcode.3mf
python3 -I ../bambu_repack.py Click_pins_A1_PETG.gcode.3mf Click_pins_A1_PETG_bbs.gcode.3mf
```

`build_plate_blockers.py` and `layer1_png.py` are copies from `../wings_1209`.
