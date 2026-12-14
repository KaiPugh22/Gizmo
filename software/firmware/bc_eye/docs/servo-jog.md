# Servo jog: finding where each mechanism really ends (2026-12-14)

Hobby servos report no position, and the board cannot sense a servo stalling (on the 2 g eye servos the V5 dip is
lost in the noise). So the ends of each mechanism are found by eye: creep one servo toward an end, watch, listen for
the buzz of it pushing on something, and stop just before.

    python3 software/firmware/bc_eye/tools/jog.py     then open http://localhost:8779

- Pick a servo (`look`, `tilt`, `lidr`, `lidl`, `swingr`, `swingl`, `fanr`, `fanl`). It moves to its start: the eye
  at its rest pose, a wing servo at its folded end.
- -5 / -1 / +1 / +5, or CREEP (1 deg every 0.4 s). STOP or the space bar halts it; it stays held there.
- MARK LOW / MARK HIGH writes the angle to `docs/servo-jog-marks.json`. Nothing on the board changes: the marks are
  for `config.h` (`EYE_CENTRE_DEG`, `EYE_*_MAX_DEG`, `WING_*_DEG`) by hand.
- The page shows each servo's current firmware limits and says OUTSIDE ITS LIMITS when you are past them.

The board side is the console's `jog <servo> <deg>`, `jog off`, `jog list` (`actuators_jog()` in `src/actuators.cpp`):
- ONE servo, a raw angle 0 to 180, **not clamped to its limits** - finding the real ends is the point. Creep, with a
  finger on STOP.
- Phase idle only; needs `act on` and `oe on` (the page sends them); refused while something moves or the wings are
  held for assembly. The other group (wings vs eye) is let go first, as with any move.
- Held until `jog off`, another servo, any move, `act off`, the hard kill, or 20 s with no new step (the page re-sends
  every 10 s while open).
- Host checks: `test/host/wings_check.cpp`, section 11.

The tool holds the serial port: stop it (Ctrl-C) before flashing or running `servo_check.py`.
