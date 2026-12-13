# Short plate, 2026-12-10 evening

Kai, 2026-12-10: "I want something else to put on in the meantime before the big overnight plate, to make use of
printer time." (The yellow cradle was already printed.)

**`Wing_R_parts_A1_PLA_bbs.gcode.3mf`**: **1 h 38 m, 14.9 g PLA**, 0.12 mm, textured PEI, no ironing, no supports.
On the card: `SHORT_A.gcode.3mf` (`../card_1210`); `SHORT_B` is the same G-code in Orca's own packaging.

The right wing's printed parts, one of each: sector, pinion24, pinion16, leaf, cassette spacer, cassette clamp,
two assembly shims and one spacer set. Same posed meshes, rings and per-part settings as `../wings_1209`, with the
adhesion profiles from `../overnight_1211` (slow, hot, fan-off first layer). The overnight plate still carries both
wings' parts, so these come out twice: the second set is a spare for the first fit.

![first layer](Short_layer1.png)

Rebuild: `make_layout.py`, then the same commands as `../overnight_1211/README.md` with `short` and `layout_short.json`.
