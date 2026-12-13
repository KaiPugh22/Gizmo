# The eye's drive in 2 mm aluminium (2026-12-10)

![what goes metal, what stays printed](eye-links-alu.png)

Kai, 2026-12-04: "an aluminium version of the linkages and stuff", then "some of those can be made out of 2mm
aluminium plate" (`hardware/print/eye/NEXT.md`, point 8). Kai, 2026-12-10:
- "you can't change the shell as the main constraint. But you can use things like bolts and stuff instead";
- he chose the click (below) over keeping the links printed;
- then: "Is there any way we can replace any of the other parts? I don't mind epoxying the horns into a cap. Or
  anything. I do have end mills now under 1.6. I've got lots of 0.8 cob mills";
- and "we can use thicker aluminium";
- shown the options (`eye-links-proposal.png`), he chose "All my picks (A)": the links, both sockets and the yaw crank
  in aluminium with the horns epoxied in; the yaw rod, lids and core printed. That is what is built here.

Built by `tools/eye_links_alu.py`, checked by `tools/eye_links_check.py`, drawn by `tools/eye_links_picture.py`, cut by
`hardware/cnc/eye_links/`. In the master as `stage('eyelinks', 0)` (the metal, STEP) and `stage('eyelinks', 1)` (the
PETG pins, mesh, and the hide). The first pass, with only the links in metal and a printed socket carrying the click,
is in `eye_links/superseded/`.

## What goes metal and what stays printed

| part | v63, printed | now |
| --- | --- | --- |
| upper lid link | 1.6 plate, click fork at the servo end | **2 mm 6061**, 0.34 g (was 0.13) |
| lower lid link | the same, longer | **2 mm 6061**, 0.49 g (was 0.18) |
| upper and lower horn sockets | scabbard round the horn's blade, M2 cross bolt, Ø3.2 pin | **2 mm 6061 plate, the horn epoxied into a window**, 0.22 g each, plus a 0.06 g PETG click pin (was 0.25 g) |
| yaw crank | scabbard on the yaw horn plus a 1.6 crank plate; "has never printed right" | **2 mm 6061 plate, the horn epoxied in**, 0.43 g (was 0.41 in v63, 0.58 as reprinted) |
| click pins (new, x2) | — | **printed PETG**: the spring that holds each link on (below) |
| upper and lower lids | domes, 3.0 g and 2.3 g | printed: about 2.2× in aluminium, and they are most of what the lid servos move |
| yaw rod | two ball pins at right angles | printed: 3D, and its snap heads are the assembly. In metal it would need miniature ball links. **2026-12-12: a bolted version** (M2 screws through hollow ball pins, nuts in the rod), [`yaw-rod-bolted.md`](yaw-rod-bolted.md) |
| gimbal ring, yaw member, eyeball | the core | printed: print-in-place, and weight on the gimbal |
| pitch drive | the stock two-blade horn in the core's boss | nothing to make |
| spacers | none | none: the click pin's collar is the spacer |

**Epoxy turns each socket into a flat plate.** The printed parts were 3D only because they had to grip the horn: a
pocket round the 1.2 mm blade, a clip round the hub, a cross bolt. Glued in, the horn only needs a window the shape of
its hub and blade, cut through a plate that lies flat against the blade. The horn's blade (1.2 thick) sits inside the
plate's 2.0. So every part is still 2.5D from one plate, one setup, and no block or second setup is needed.

**No corn bit is needed either.** The stock horn's blade is 3.0 wide and its hub Ø4.88 (measured off v63's mesh), so
the window is a Ø5.10 hub circle plus a 3.30 slot. Those are the 3.175 cutter's own sizes, with 0.11–0.15 of epoxy
gap. The 0.8 corn bits stay in the drawer.

**Thicker plate buys nothing here.** Each part's thickness is set by the gap it runs in, not by strength:
- the links already use 0.4 of their 0.9 gap between crank and socket;
- a thicker socket would shorten the click pin's spring length;
- the yaw crank sits between the yaw rod above (z −9.4) and the back below.

## Preparing the horns (before epoxy)

- **Lid horns (2):** cut the blade **square at r 6.0** from the shaft. That's 3.4 off the 9.4 blade, so the click pin's
  hole at r 9 sits past it. File the **short back stub** (2.5 behind the shaft) **flush with the hub**.
- **Yaw horn:** keep the full blade and file its back stub flush with the hub.
- Glue each horn into its window with its outer face (the one the horn screw goes through) 0.1 proud of the plate's
  link side, which puts the blade in the middle of the plate. The hub sticks out on the servo side as before, and the
  horn screw stays reachable through the window.

## The links

- **2.0 thick**, centred on the printed link's mid-plane (x 27.05–29.05 and 36.3–38.3): 0.25 to the crank (was 0.45).
- **The same outline as the printed link**: the bar is 3.2 wide, the end boss Ø4.4, and the fork ±3.4. Every inside
  corner is R1.7, over the 3.175 cutter's radius.
- **The fork's top is 2.45 above the pin** (printed 2.3), so the bridge over the seat is 0.675. The frame's cavity was
  cut 0.5 over the printed fork's top (`_lid_link_env`, `min(MCLR, 0.5)`), so 0.35 is left.
- **Crank end**: a Ø2.2 hole for the same stock M2 x 4 into the lid's crank. Its head stands 0.2 further out, and the
  screw reaches 1.75 into the 2.0 crank (it was 1.95).
- **Servo end**: a slot **3.30** wide, open to the back as before, with R0.5 mouth corners, into a round **seat Ø3.55**.

## The sockets and the click pin

- **Plate**: x 30.75–32.75 (upper) and 40.0–42.0 (lower), centred on the horn's blade. Its outline is the hull of an r 3.6
  ring round the hub and an r 2.1 boss round the click pin at r 9. That stays inside the cavities the frame and cover
  were cut with for the printed socket: the r 4.75 hub disc and the swept bands.
- **Window**: a hub circle r 2.55 and a 3.30 blade slot out to r 7.15. A blade cut square at r 6.0 has its corners
  inside the slot's round end (r 6.19 at the 1.5 half width), with a 0.75 web left to the pin hole.
- **Click pin**, printed PETG, one per socket (`eye_links/click_pin_print.stl`; print a few, standing on the head as the file is posed; plate: `print/click_pins_1211`):
  - a Ø2.1 shank glued into the plate's Ø2.2 hole;
  - a Ø4.2 collar to 0.25 off the link (it is the spacer);
  - a **Ø3.45 click section split by a 0.6 slit** through the link's slot;
  - v63's Ø4.2 head inboard.

  The slit stops 0.5 into the shank, so the halves bend from the plate's face, 2.7 from the click: about 2.2% strain
  at 0.075 a side, which is why it is PETG (the material is the spring).

**Why a click at all.** The servo end is joined as the servo slides in from the back: the pin drops into the link's
open slot. Every pivot runs along x, and the only way in is along z from the open back, so no bolt or clip can be fitted
there once the core is in. A pin in a slot leaves the link free to swing about its crank screw and lift off, because
nothing else holds the lid. The frame doesn't stop it: its link cavity is a box swept over the lid's range
(`_c2_lid_drive`), and with the lid shut there is about 3.7 mm of room over the link, more than the slot's 3.4. So
something has to spring: the printed fork did, and now the PETG pin does. Assembly order is unchanged.

## The yaw crank

A 2 mm plate at z −12.4..−10.4: it holds the yaw blade (z −11.85..−10.65), and its bottom is v63's crank's bottom at the
ball. The outline is a hub ring r 3.6, an arm to a **Ø3.3 ball hole at r 9.2** (r 2.7 boss), and a band (r 2.65 end)
over the full blade, which points away from the arm. The rod's printed ball pin runs in the hole as before. The plate's
top is 1.0 under the rod's plate (was 0.8). The boss was trimmed from 3.0 to 2.7 for the back cover at the −36° end.

## What the servos feel

Moving inertia about each servo, from the meshes (PLA 1.24, 6061 2.70, PETG 1.27), printed → aluminium:
- **Upper lid:** 1136 → 1173 g·mm², **+3%**. The lid is 1105 of it.
- **Lower lid:** 694 → 781 g·mm², **+12%**. Its link is the longest part, and it translates on the crank's 9 mm.
- **Yaw:** lighter. The crank loses about 0.1 g against v63, and more against the reprinted one.

So a blink is at most about 6% slower (time goes with the square root of inertia when the servo is torque-limited).
The holding load is unchanged: the parts' weight about the shafts is under 0.2% of a 2 g servo's stall torque. These
are 2 g class servos, and the lids still dominate.

## Checks

`tools/eye_links_check.py`: every aluminium part exact (its outline and windows as a 0.01 distance grid, extruded 2.0),
everything else sampled at 0.05, posed over the full range.
- **Links:** translate with the crank over upper −5..50 and lower −50..5, against the oak front as built, v63's frame
  and back cover, the master's milled back, the servos, both lids (the other one over its range), the cut-back horns,
  and the gimbal and pitch horn at pitch ±25.
- **Sockets:** turn with their horns over the same ranges.
- **Yaw crank:** ±36°, the range the cover was cut for.

Nothing overlaps. Nearest approaches (mm):

| pair | aluminium | printed v63 |
| --- | --- | --- |
| upper link to its crank / the front / the lower lid | 0.25 / 0.35 / 0.185 | 0.45 / 0.50 / 0.185 |
| lower link to the upper lid's servo, at −50° | **0.04** | **0.04** |
| lower link to its crank / the front / the pitch horn | 0.25 / 0.35 / 0.68 | 0.45 / 0.50 / 0.78 |
| lower M2 head to the front, at −50° | 0.40 | 0.60 |
| each socket to its cut-back horn (epoxy gap) | 0.096 | — |
| each socket to the front / v63 cover / milled back | 0.52 / 0.75 / 1.03 | — |
| upper socket to lower socket | never within 2.5 | — |
| yaw crank to its horn (epoxy gap) / v63 cover / milled oak back, at −36° | 0.096 / 0.43 / 0.54 | v63's crank: 0.04 to the cover there |

The 0.04 to the upper-lid servo is v63's own, at the very end of the design range; the servo clamp (eye `HANDOFF.md` §8,
48–93) stops the lid at −42°. In the master, an interference check of the seven metal bodies against every visible body
finds only what is designed:
- the M2 screws in the lid cranks;
- the parts of v63's uncut horns that Kai cuts off;
- the yaw rod's ball-pin head in the crank's hole, 0.14 mm³, where the printed crank had 0.88.

## Not done

- Nothing has been printed, glued or cut. The click's feel (0.075 a side) is a first guess; if it's wrong, change
  `PIN_D` in `tools/eye_links_alu.py` and reprint the pins. The aluminium doesn't change.
- The eye project's `third_eye_compact.py` still draws the printed links, sockets and crank. If the eye is rebuilt
  there, carry these over, or the master's proposal and the eye source part ways.
