# Wing mounts ×2, 10 mm 6061 (2026-12-10)

> **Superseded, don't run (2026-12-10):** its program is moved to `superseded/nc_old_mount_with_tapped_lock/`. The mount
> changed after it was written. It now
> carries the hanger down to a 6061 base plate, with a T-slot and no tapped lock (Kai has no taps;
> `hardware/cad/wings/README.md`, "Base frame"). Kai: "Don't get started on Cam until I've looked at the CAD
> properly", so the new program waits for his review.

`mount_nc.py` builds one file, one setup, for both mounts (`hardware/cad/wings/step/mount.step` and
`step/left/mount_L.step`). They replace the 2.0 side plates (`wing_blades/nc/side_plates/`, retired).

**Setup:**
- Front face up, the rear face (the plate's own) on the bed.
- Footprint 27.3 × 83.6, long side along Y. Place it anywhere on the plate.
- Z0 is the top of the plate; XY0 is the footprint's front-left corner.
- Tape under the footprint; clamps outside it.
- Built for a 10.00 plate, with the web floor at Z−8.00. Measure the plate. If it's off by more than 0.05, rebuild:
  `mount_nc.py --stock <mm>`.

**Program:** `nc/wing_mounts_x2_10mm_ONE_FILE_T1_T2_T1.cnc`, 38.4 min.

1. **T1:** each mount stepped down to its 2.0 web (rows along the block's wall, 1.0 a level, 0.8 over, F600), then one
   climb pass on the wall at full depth, then the ear's two Ø3.4 on a helix through the web.
2. **T2:** a 1.5 deep centre mark for each lock.
3. **T1:** the Ø3.4 dog-bone (`RAIL_DOGBONE`) bored through from above. Its mouth to the notch is only about 0.4 wide,
   so no side cut can reach it. Then each outline: a 4.4 wide channel to 1.0 over the bed, one finishing lap on the
   wall while the skin still holds, then the freeing laps over both, 0.25 a step, to 0.3 under the plate.

**After:** drill each lock 2.5 at its mark, 6.5 deep from the top, and tap M3. Deburr the dog-bone's knife edges. The
notch's inside corner at the dog-bone's mouth is about 105°, tighter than the 3.175 bit. Beside the relief it leaves a
wedge of waste up to about 0.3 thick along about 0.9 mm of each flank, 0.24 mm² per mount. The deburr takes it off.

**Check** (`check_wing_mounts.json`, a 0.05 height-map simulation of the posted program):
- overcut 0;
- web floor fully cleared;
- every outline and hole cut through all round, apart from the mouth wedge above;
- no XY rapid below Z2;
- T2 only at the lock marks.
