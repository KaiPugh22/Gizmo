# Eye: Kai's notes after the 2026-12-04 print, to do later

Kai, 2026-12-04, after printing `ThirdEye_all_brim_A1_PLA.gcode.3mf` (the one plate). He said **not to do
any of this yet** and that he'd come back to it. Each line is his point, then how I read it. Where
a reading is a guess, it says so.

1. **Higher infill: the floor under the PCB is starting to cave in.** The shells were printed at 5 %
   lightning infill (the eye project's `SHELLS` override, carried over unchanged). Read: raise the
   infill on the back cover, at least under the board bay floor. A modifier there, or the whole
   cover at something like 15–25 % gyroid, instead of lightning.
2. **More holes for wires on the side, maybe one slot.** Read: replace or add to the wire holes in the
   shell's side with a slot. That's a geometry change to `third_eye_compact.py` in the eye project,
   not a slicer setting. Which side, and how big, still needs his word or a look at the part.
3. **The battery cover should be printed flat; its tolerance is decent.** Read: "battery cover" is
   `board_hatch`, the hatch on the back. It printed on a grid support cradle, angled off the bed.
   Next time print it flat on the bed, which needs no support. Its fit clearance is fine, so keep it.
4. **He has heat-set inserts now.** Read: the screw holes can be sized for brass heat-set inserts
   instead of threading straight into plastic. He hasn't said which size of insert; the eye uses M2 and
   M2.5 (`HANDOFF.md` §1). **Settled by point 13: M3.**
5. **The cover doesn't fit: it's square, but the real thing tapers inwards.** Read: the hatch's
   outline is a rectangle, but the opening it closes (or the board it covers) narrows. So the hatch
   should follow that taper. **A guess:** it could instead mean the back cover against the front frame;
   check with him which cover before changing anything.
6. **The brim was really hard to take off. Next time try no brim, and tree supports instead of grid.**
   On that plate the core, hatch, eyeball and yaw rod were on **grid** supports, with my one-layer brim
   rings round them. The back cover was on tree supports. He thought they might all be tree; they
   weren't. Next slice: no brims, no rings, tree supports. Two cautions from earlier: the 25 Nov
   failure was the core with no foot at all (`c2/print/README.md`). And with tree supports, keep
   other objects out of their way, because this OrcaSlicer CLI crashed (exit 155) with anything
   placed near them. Run `bed_grip.py` either way.
   **Revised by Kai the same evening:** he now thinks the trouble came from the ironing (point 15), not
   the brim. So: "get rid of the brim", but keep "a normal brim as opposed to an extended one". Read: no
   wide 8–10 mm brims and no one-layer rings round the supports. Each part gets an ordinary narrow outer
   brim, about 3–5 mm (the size the eye project's v69 plates used), or the slicer's auto brim.
7. **He's thinking of machining it from wood:** two pieces of oak faced and glued together, or
   sycamore. Read: "it" is the eye's housing (front frame and back cover), milled on the Carvera Z1
   from a glued-up blank. Not decided. The crown's front is already planned as one oak piece
   (`../master/docs/handoff.md`), so check how this fits with that first. **Narrowed by point 9:** the
   back cover stays printed, so the wood would be the front. **Narrowed again by point 14:** one
   20 mm offcut, so no glue-up.

Added the same evening:

8. **An aluminium version of the linkages "and stuff".** Read: the links and similar small drive
   parts, machined in aluminium. The eye project's notes (`HANDOFF.md` §9) already say three things.
   Aluminium lid links would need the servo-end click fork replaced with a screw, or a pin and clip.
   The core, sockets and yaw rod should stay printed. And an aluminium eyeball or lids is advised
   against: about 2.2× the weight on 2 g servos. So "and stuff" probably means links, cranks and
   perhaps the horn sockets. Confirm the list with him.
9. **The back cover has to be printed, because of its structure where the PCB goes. The back is hard
   to machine too.** His proposal: make the back from two parts.
   - Another back piece, about 20 mm thick. "20 mil" read as 20 mm; it is a structural block, not a
     skin. Presumably this is the part that could be wood or machined.
   - A cover the electronics mount on.
   - Heat-set inserts, so a bolt can go all the way through.
   He said "let's see what bolts I have". From the eye notes he has M2 and M2.5 cap screws, and the
   shell uses M2.5 × 16 (`HANDOFF.md` §1, §4). He'll check what lengths he has before anything is sized.
   **Kai, 2026-12-04: "I have 35 M3s ... the countersunk ones. And I have..."** The message cut off
   there, and the length of the M3s isn't known yet. 35 M3 countersunk is enough to bolt through
   the back, using countersinks on the outer face and M3 heat-set inserts.
   Note: the crown master already has its own back plate and pivot block behind the eye
   (`../master/docs/eye-back.md`, `eye-pivot.md`). The new back piece has to fit that stack, or replace part of it.
10. **Strengthen the eye's joints where it attaches to the eye shell.** Read: the pivots that hold the
   moving eye (gimbal ring and stubs) in the shell. That means the pitch stub seats and the M3 pitch
   axle from v60, and the right-hand stub's seat. **A guess:** he may mean where the front and back
   shells join instead; ask him to point at it.

Added later still:

11. **"It's really not printing very well." He wants it to print flat with no supports.** Read: a design
   goal for the next iteration. Every printed part needs a flat face to stand on, with no
   overhang that needs support. Today the core, hatch, eyeball and yaw rod need cradles, and the
   lids can't be printed at all. Higher infill (point 1) is part of this, not all of it.
12. **Tilt the board back.** This undoes his own earlier change: Eye Mechanism Small v58 tilted the board
   11.4° to sit parallel to the hatch. Now the outside stays exactly as it is, and the board sits flat
   again, sunk deeper into the wedge to use its space. Read: put the bay floor, pad, rebate, screws, ports
   and wire holes back on a flat plane, deeper inside. Leave the hatch and all outer surfaces untouched,
   and check the board still clears the pitch horn (1.30 mm before, `HANDOFF.md` §4).
13. **Heat-set inserts: he has M2 to M6, and M3 is "a good middle ground".** Read: standardise on M3
   inserts, with his 35 M3 countersunk bolts (point 9). This settles point 4.
14. **The plan, in his words "I think that's the best plan".** Machine one piece, if it fits within flat
   20 mm stock: "make it so that it fits in a single 20 mil thing offcut". Then 3D-print the next bit.
   Read: the machined piece (the ~20 mm back piece of point 9, in wood) is designed to come out of one 20 mm
   offcut, with no glue-up. The part that carries the electronics is printed, and the two bolt
   together with M3 through heat-set inserts. Two Carvera limits apply. The bits stick out a fixed 20 mm,
   so a feature as deep as the full 20 mm is at the limit; the crown's milled front faced 3.1 mm off for
   the same reason (`../master/docs/handoff.md`). And "flat" means 2.5D pockets from two sides: the two-setup,
   flip-the-block workholding he prefers.
15. **No ironing.** Kai, 2026-12-04: "if you're trying to iron the layers, can you stop doing that?" It
   was on in two places, both inherited from the eye project:
   - the process profile itself: `profiles/process_thirdeye_smooth_0.12.json` has `ironing_type: top`,
     so every part's top surface was ironed;
   - per-part overrides on the front frame, back cover and board hatch (`ironing_type top`, flow 10 %).

   Next slice: set the profile to `no ironing` and drop the four `ironing_*` keys from every
   layout's overrides. The headband's profiles already have it off.

Nothing above has been started. Today's plates, files and checks are in `README.md`.
