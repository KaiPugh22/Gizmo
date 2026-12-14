# Eye yaw link, bolted (2026-12-14)

**`Yaw_link_bolted_A1_PLA_bbs.gcode.3mf` (card: `YAW_LINK`): PLA, 21 min, 0.12 layers. Three links (one to fit, two
spare) and five crank buttons: three standard (`std`), two tight (`tight`, for if the standard one is loose in the
crank's hole).** Unsliced for Bambu Studio: `Yaw_link_bolted_1214_for_Bambu_Studio.3mf`. Plate: `plate.png`.

- Parts: `../../cad/master/eye_links/yaw_link_bolted.stl`, `yaw_link_bolted_button.stl`,
  `yaw_link_bolted_button_tight.stl`, used unchanged. What they are and how they go on:
  `../../cad/master/docs/eye-yaw-link-bolted.md` (M2 x 6 into the ball at the lever, M2 x 5 into the button at the
  crank; screws Kai has, no nuts or washers).
- Settings, from that doc's "Printing": no supports, 3 walls, 100 % infill, 5 mm outer brims, no ironing, 0.12
  layers. Profiles: `../profiles_a1` (machine, 0.12 grip process, PLA grip small-cool for the tiny parts).
- Checked in the G-code (`../profiles_a1/check_plate.py` OK): PLA, Textured PEI, 0 support, 0 ironing, 8 brims,
  G29 levelling present.
- Kai asked 2026-12-14 ("Can I put a bolt in the yaw link to stop it sliding off his notch?"): the snap-pin rod's
  crank head ends inside the 2 mm crank, so it only holds by friction; this is the bolted replacement.

After printing: run an M2 x 6 into each link's ball and an M2 x 5 through each button, by hand and slowly, to cut
the threads (PLA melts), then back them out. Check the M2 x 5 drops through the link's crank-end hole (Ø2.2 drill
by hand if not).

## Rebuild

```
~/.local/share/crown-gaze-venv/bin/python -I make_plate.py
./slice.sh
python3 -I ../bambu_repack.py yaw_link_sliced.3mf Yaw_link_bolted_A1_PLA_bbs.gcode.3mf
python3 -I ../profiles_a1/check_plate.py Yaw_link_bolted_A1_PLA_bbs.gcode.3mf
~/.local/share/crown-gaze-venv/bin/python -I make_studio_project.py
```
