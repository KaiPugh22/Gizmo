# Wing mounts with hangers ×2, 10 mm 6061 (2026-12-11)

The mount and hanger of each wing (`hardware/cad/wings/step/mount.step`, `step/left/mount_L.step`, tonight's smoother
outline), from the CAM brief `hardware/cad/wings/docs/cam-brief-2026-12-11.md`, section 1. One setup, front face up,
the plate's own rear face on the bed, **T1 only**. Nothing is tapped: square M3 nuts (DIN 562) go in the windows.

The old mount's generator and README (tapped lock, dog-bone, no hanger) are in `superseded/`. Its program was
already there. Its check, sheet and log are in `superseded/old_mount_outputs_2026-12-10/`.

```bash
cd hardware/cnc/wing_mount
~/.local/share/crown-cad/bin/python -I mount_nc.py                    # all three, 10.00 plate, smallest blanks
~/.local/share/crown-cad/bin/python -I mount_nc.py --plate 9.96       # the plate as measured
~/.local/share/crown-cad/bin/python -I mount_nc.py --only R --stock 50 80   # one program on the blank you have
```

Files: `mount_nc.py` builds the programs, `mount_geom.py` reads the STEPs, `mount_check.py` simulates the posted file,
and `mount_sheet.py` draws the sheet. Nothing here talks to the machine.

## The programs (`nc/`)

| program | blank X × Y × 10 | time (this estimate) | check | sheet |
|---|---|---|---|---|
| `wing_mounts_x2_R_and_L_blank42.5x134.4_10mm_T1.cnc`: both, the right in front, the left behind, neither turned | 42.5 × 134.4 | about 94 min | `check_wing_mounts_x2_R_and_L.json` | `sheet_wing_mounts_x2_R_and_L.png` |
| `wing_mount_R_alone_blank42.5x72.5_10mm_T1.cnc` | 42.5 × 72.5 | about 47 min | `check_wing_mount_R_alone.json` | `sheet_wing_mount_R_alone.png` |
| `wing_mount_L_alone_blank42.5x72.5_10mm_T1.cnc` | 42.5 × 72.5 | about 47 min | `check_wing_mount_L_alone.json` | `sheet_wing_mount_L_alone.png` |

The Carvera's own time estimate is the real one, and it usually runs longer than this one.

## What Kai measures first
1. **The plate's thickness.** The programs are built for 10.00. If it is off by more than 0.05, rebuild with
   `--plate <mm>`. The web is always cut to 2.0 over the bed.
2. **The blank.** The blank must be at least the size in the file name. On a bigger blank, rebuild with
   `--only pair|R|L --stock X Y`. The parts then sit at the front-left, and the spare is one piece at the right and back.
3. **After cutting:** measure each mount's thickness at the foot. The base plate's register pocket is cut to that
   + 0.10 (in the base plate's program, not here).

## Setup
- **Long side along Y.** X0 Y0 is the blank's front-left corner, and Z0 is the top of the plate. Tape goes under the
  whole blank.
- **Clamps** go only on the front and back 6 mm (Y), and no taller than 8 over the plate: at the deepest cut the
  collet nut passes 9.7 over it. Every cut stays 1.0 inside the left and right edges.
- **T1** is the single-flute 3.175 × 12, 20 out of the collet. It reaches Z−10.3, which leaves 1.7 of flute.
- **Air** stays on throughout (M7). Lubricate before each mount, and at the T-slot lifts.

## Order on each mount (one feature at a time; the freeing laps last, over every mount on the blank)
1. **The web step,** down to the 2.0 floor (Z−8). First a ring round the pocket is cut as a slot: the row next to the
   wall, both sides 0.3 past the outline, and the bottom row. It ramps 0.2 a lap at F500. Then rows run parallel
   to the block's wall, 0.32 apart, in 5 levels of 1.6 at F690 (the aluminium adaptive preset). Every row starts
   and ends in the ring's cleared cut, so no row slots into metal at its ends (the first build did, at 1.6 deep,
   and the in-order sweep caught it). Last comes one full-depth lap on the wall.
2. **The ear's two Ø3.4,** through the web. The brief says "peck plunges". A plain plunge with the 3.175 bit would
   leave Ø3.18, so each hole is a helix of r 0.11 (a near-plunge), 0.1 a turn at F300, lifting out of the hole every
   0.6 (the pecks).
3. **The outline channel,** 4.5 wide (room for chips at 10 deep), to 1.0 over the bed.
   - It follows the outline with the T-slot left out: it runs straight across the slot's mouth at the foot.
   - The inner loop ramps 0.2 a lap at F500 (the slot preset).
   - The outer loop, 1.2 further out, ramps beside it every 2 laps (0.4 × 1.2), started at the same place, so it
     never bites into what the inner lap left.
   - Then one finishing lap on the wall, down to the skin, while the skin still holds the part.
4. **The T-slot's neck,** 3.6 wide, entered from the foot through the channel. 52 levels of 0.2 at F500, down to
   Z−10.3. Details below.
5. **The two nut windows,** 7.0 × 4.0, entered down the neck (already cut through, so the bit descends in air).
   52 levels of 0.2. Each level is one lap round the window at its finished size.
6. **The freeing laps:** at the finished size, 0.2 a step, from the skin to 0.3 under the plate, over every mount
   level by level.

## The T-slot: chips
The slot is 3.6 wide for a 3.175 bit, and 10 deep. Packed chips that get recut are what snap the bit, so:
- Each level goes **in along one wall** as a full-width slot, ramping only 0.2, and **comes back out along the other
  wall** at the level. The way back takes only the 0.425 left, so it sweeps the loose chips toward the open foot
  and out into the 4.5 wide channel, ahead of the next level.
- The bit never plunges in the slot. It ramps down along the in-pass, which starts in the channel 2.2 outside the
  foot.
- **Every 2 mm** the bit lifts clear and rises slowly over the slot (5 mm at F100, about 3 s). The air blast gets a
  clear shot down the slot, and that is Kai's moment to press pause, blow the slot out, add a drop of lubricant and
  resume. No M0 or dwell is posted: it isn't known how the Z1's controller reads them, and a G1 rise is.
- The windows work the same way, from the neck.

## The nut windows: corners and floor
- The windows' inside corners are the STEP's R 1.65. T1's path follows them, so the cut corner is R 1.65: no
  reliefs. The nuts seat on those fillets (`hardware/cad/wings/README.md`, "Base frame").
- A window's inside is 0.825 narrower than the bit, so one lap at its finished size sweeps all of it. No ridge is
  left on the floor: the check finds the windows through everywhere, with no metal left in them.

## Finishing laps (the web wall and the outline)
These are one lap each at full depth (8 and 9 deep), taking 0.10. At the machine's top feed ("finish fast"), a
0.1 × 9 cut would put about 5× the adaptive preset's side load on a 3.175 bit in aluminium. So the feed holds the
side load (chip thickness × depth) to the adaptive preset's: F280 on the 8 deep wall and F250 on the 9 deep outline
(`finish_feed`). Each lap takes under a minute.

## The flare's 0.8 tip
The outer face's R 12 flare ends in a 0.81 wide end face. The finishing lap and the freeing laps take only the 0.1
stock and the skin there. The check measures the end face as cut at 0.83 (0.05 grid), with no overcut and no metal
left within 1.5 of it, on both mounts. The exit burr on the bed side isn't something the simulation can see:
deburr the tip by hand, gently. It is thin.

## Readings (Kai was asleep; nothing was asked)
- **Blank size.** The brief's "31.5 × 51.5" is the mount's own size: the part is 31.55 × 51.53. A blank needs the
  4.5 channel plus 1.0 on each side, and the 6 mm clamp bands front and back, so one mount needs 42.5 × 72.5. Both
  mounts on one blank: 42.5 × 134.4, one above the other. The nest search tried side by side and stacked, with the
  left turned 0 or 180, and this is the smallest that keeps the long side along Y.
- **Peck plunges** read as a helix with pecks, for the true Ø3.4.
- **Slot depth.** 0.2 a level is the skill's aluminium slot preset. It is used for every full-width cut (the
  channel's inner loop, the ring, the T-slot, the windows, the freeing laps). The old mount used 0.5; this costs
  time, but it follows the preset.
- **"Blow every 2"** is a slow rise every 2 mm, not a machine pause (above).
- **Workholding:** tape and clamps on the front and back bands. No tabs.

## The check (`mount_check.py`, on the posted .cnc)
- **A height map at 0.05** of every T1 move, swept with a flat 3.175 cutter, compared with the STEP's heights (the
  block, the 2.0 web, holes and outside through). It reports:
  - the overcut;
  - metal left on the web floor;
  - every through feature: the ring just outside each outline, the ear holes, and the T-slot with its windows;
  - the flare's tip;
  - the cut pieces: each mount free of the frame and of the other mount, and no loose waste.
- **The same sweep in order at 0.1:** the metal each stretch of about 1 mm meets (mm² of cross-section and the
  depth), against the presets. It flags anything over 0.8 mm² at F400 or more, and any rapid that meets metal.
- **Travel:** every cutter edge against the blank's margins, the travel box, and the deepest reach against the
  flute and the 20 mm stick-out.
- **Results:** in each `check_*.json`. Its `problems` list is empty for all three programs.
- **Not checked:** chip packing and tool deflection. No simulation sees those, which is why the chip strategy and
  the feeds are set as above.
