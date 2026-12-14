# Wing cassette spacers, reprint (2026-12-14)

Kai, 2026-12-14: "we're missing ... the 5 mil spaces, the PLA spaces ... make a file that has those in it." Read as the
5.0 PLA cassette spacer of each wing's rack stack (`cassette_spacer`, `_L`; the only 5 mm PLA spacer in the wing),
which carries the two stack bolts' M3 heat-set inserts. Same parts as `cad/wings/stl` (2026-12-13 08:05), unchanged.

- **SD card:** `Wing_cassette_spacers_A1_PLA_bbs.gcode.3mf` (also `../card_1210/CASSETTE_SPACERS.gcode.3mf`).
  **23 m 16 s, 5.26 g PLA**, 25 layers at 0.20, 5.00 tall. Two right, two left (one spare of each).
- **Bambu Studio:** `Wing_cassette_spacers_1214_for_Bambu_Studio.3mf`, unsliced.
- **Settings:** `../profiles_a1` 0.20 grip; per object 4 walls, 100 % rectilinear (the inserts need solid plastic round
  them), Orca 5 mm outer brim, no supports. Insert holes (4.0 × 4 deep) face up, as modelled. `check_plate.py`: OK.
- **Picture:** `plate.png` (`plate_picture.py`).
- **After printing:** press the two M3 heat-set inserts in from the top, square: stand an M3 bolt in each afterwards and
  check it is upright, or the rack-stack bolts miss the plates below.

Rebuild: as `../spacers_1214` with `layout_cassette_spacers.json` (parts copied from `cad/wings/stl` as
`cassette_spacer_{R,L}__{1,2}.stl` into `build/c2/print/parts`).
