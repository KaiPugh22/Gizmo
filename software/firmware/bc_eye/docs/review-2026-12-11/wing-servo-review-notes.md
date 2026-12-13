# Review notes: wing servo limits and assembly pose (2026-12-11)

Scratch notes from an independent review. The firmware was not edited.

## Direction (the main finding)
From hardware/cad/wings/wings.py (read only), all in her frame W, which is right-handed:
- Swing: pinion24_mat = HB_T @ rz(phase - beta). HB_T's z axis is W +Y, which is also where the swing servo's
  spline points (swing_servo_mat: up = M[:3,2]). beta rises from folded to in (beta_of). So going folded -> in, the
  24T turns by -157.5 about its own spline: **clockwise seen from the spline end**.
- Fan: pinion16_mat = ... @ rz(phase - RACK_DEG * s / TRAVEL). s goes 12 (folded) -> 0 (spread), so the angle
  rises: **counter-clockwise seen from the spline end** (spread_servo_mat: spline up along W +Z).
- Same servo model (MG90S) for both. So on one wing the swing and the fan must be driven in opposite senses in
  command numbers. config.h drives both the same way (right: 11->169 and 47->123, both up; left: both down).
  So on each wing one of the two servos is set to turn the wrong way, whatever the MG90S's own convention is.
- With the common TowerPro reading (longer pulse = counter-clockwise from the horn), the fan is right and the swing
  is backwards: right swing folded 169 / in 11, left swing folded 11 / in 169. Not confirmed on a servo.
- The doc's claim that "the direction looks after itself if you mesh at the assembly pose" is wrong. Meshing at the
  folded end fixes where folded is, not which way the next move turns. A backwards fan drives its cam stack into
  the slot end from the first `wings spread` (the 60-570 N case); a backwards swing drives the head past folded
  into the 24T. The clamp does not catch either, because both are inside the command limits.

## Other checks
- Builds: pio run -e bc_eye -e bc_eye_worn -e bc_eye_servo_sweep, all SUCCESS.
- Host check: wings_check rebuilt in the scratchpad from the shipped sources, all passed.
- dsp_params.h/.cpp regenerated from config.yaml into the scratchpad: byte-identical to the refreshed files.
  The three refreshed headers differ from their backups only in the SHA256 line.
- Fan spread reach 76: check.json mech.drive leading row, mu_lock 0.168 at s 1.25 and 0.178 at s 1.5, so mu 0.17
  locks at s ~1.30 mm -> blade 28.4 deg, 9.3 deg of servo. 76 stops at s 1.39 (mu_lock ~0.175). Correct.
- Clamp: every wing path goes through move_channels; limits mirror correctly (R swing 8..171, L 9..172, fans 46..134).
