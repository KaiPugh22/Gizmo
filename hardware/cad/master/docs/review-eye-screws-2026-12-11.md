# Review of eye-assembly-screws.md (2026-12-11)

An independent check of the eye screw guide, before Kai builds from it. The guide itself was not edited.

## How it was checked

- I wrote my own ray caster in numpy; trimesh is not in any venv here. It casts vertical lines through the design
  meshes at each hole, at radii 0 to 4 mm. I used it on `eye_back_cup.stl`, `eye_back_wood.stl`,
  `eye_backplate_alu.stl` and `eye_pitch_seat.stl` (along x for the seat).
- Read against: `eye_back_split.json` (holes), `cnc/eye_back/stock_110.8x88` (the cup program that ran: its spot
  comments, nut pockets, T9 bolt-hole helix depths), `stock_123.9x125.8`, `cnc/eye_back/README.md`,
  `cnc/eye_links/README.md`, `eye-links-alu.md`, `block1/front2/holes.json`, `front-milling.md`, `fusion_master.py`
  (saddle pilots, head pockets, tab recess; read only), the wings README (web 2.0), `print/eye_fix/README.md`, the
  eye source (`third_eye_compact.py`: M2 x 4 link screw, Ø1.7 crank pilot, pitch axle, SOLID_STUB) and BUILD-PLAN §8–9.

## Confirmed right (my own numbers)

| entry | guide | measured or recorded |
| --- | --- | --- |
| cup M3 pillar pilots | Ø2.5 × 6.8 from the pillar top at −15 | pilot r 1.1–1.6, top −15, bottom −21.8. Oak under: 1.60 (23,23), 2.26 (25,−32), 8.02, 8.42 |
| plate-to-cup M3 × 20 csk | 5.3 of thread, head ~0.3 under the face | plate is full 15 at all four holes; Ø3.4 through; counterbore at −0.35, r 3.8; cone r 2.0 at −1.65. Tip at −20.3, pilot ends at −21.8 |
| board posts | Ø1.6 × 5.0; oak under H1 4.9, H2 0.98, H3 1.83 | post tops −21.82, pilots to −26.82; back face at −31.72, −27.81, −28.65 |
| fishing eye | Ø3.4 through, AF 5.9 pocket, 3.0 oak, nut top 1.35 under the board | through from −25.57 to −28.57; pocket −22.77 to −25.57; T9 helix goes to Z −14.45, 0.38 past the land |
| front pilots in the plate | 5.5 / 6.8 / 5.7 | rays: −5.5, −6.8, −5.7 at all six |
| front thread lengths | 4.0 / 6.2 / 4.2 | front2 holes are 16.0, 13.8 and 5.8 long (Ø3.2, Ø5.2 counterbore), so 20−16, 20−13.8, 10−5.8 |
| back plate pilots | Ø2.1 × 6.8 from the seat at −12.84 | rays: −12.84 to −6.04 at all four; 6.0 of oak past |
| back plate screws | M2.5 × 8 button head + washer, 5.45 of thread | 8 − 0.5 − 2.0 − 0.05 = 5.45; all 8 alu holes are Ø3.4 |
| saddle head pockets | Ø5.5 × 2.2 | `HEAD_POCKET = (2.75, 2.2)` (eye-back-split.md still says Ø6: that doc is stale, the guide is right) |
| ear thickness at holes | 1.78 | 1.71 to 1.78 |
| ear bolts with web | M3 × 12 gets 6.2, M3 × 16 gets 6.4; pilot 8.0 below the tab | tab recess zm−1 to zm−3, pilot to zm−11; web 2.0 (wings README); hub cover 7.0 − 3.2 counterbore = 3.8 |
| diagonal arm | M3 × 8, 6.0 thread, pilot 9 | `facet pilot` +1 to −9 |
| pitch seat | Ø2.6 for 3.7 (−32.3 to −28.6), head seat to −33.7 | my rays give exactly that; head seat r 2.8–3.2 |
| pitch axle M3 × 12 | tip 0.5 short of the stub bore's end (−19.8) | eye source: bore from −19.8; head on −32.3 + 12 = −20.3 |
| lid link screw | M2 × 4 into a Ø1.7 pilot, 1.75 deep | eye source `BOLT_PILOT_R 0.85`, `BOLT_L 4.0`; eye-links-alu.md 1.75 |
| link holes | 8 T2 marks, Ø2.2 through, two sets | eye_links README: 8 of 8 marks |
| assembly order | fishing eye before board; motors before core | nut pockets are under the board (|y| 21.25 < 22.5). The servos now drop in from the front, so the link slot (open toward −z) lands on the click pin when the core goes in |
| audit H2 / pillars / cap head | flagged | correct as flagged |

## Defects

### 1. Step 9: the "no shim, M3 × 10 and × 14" option bends the ear (wrong)

The guide says: "Or, without a shim, use M3 x 10 inner and M3 x 14 outer: 6.2 and 6.4 of thread."

The 6.2 and 6.4 only come true if the ear has been pulled 2.0 mm back into the empty web recess. The side-plate
recess (`fusion_master.py`, "side plate recess", y 31 outward) removes the land under the ear holes. So without the web
the ear holes sit over a 2.0 gap, and the only support is the land inboard of y 31. Snugged without bending, an
M3 × 10 has only 10 − 1.78 − 2.0 − 2.0 = 4.2 in the saddle. The audit itself says "Don't clamp the ear over an
empty recess", and item 5 says "with a shim of anything". The two places disagree. The x 14 is also one of the only two
M3 × 14 on the buy list, and the wing hanger needs it.

Audit item 5's "both bottom out (8.2, 8.4)" assumes the same collapse. If the ear is held flat, M3 × 12 reaches 6.2
and does not bottom out. The real problem is only the bend.

**Corrected text:** "Until the wing mounts exist (the web is part of the new 10 mm mount, not cut yet), put a 2.0
shim in the web's place at each ear: a 2 mm nylon spacer, the old 2.0 side plate, or four 0.5 M3 washers stacked on
each bolt (8 a side). Keep M3 × 12 inner and M3 × 16 outer: 6.2 and 6.4 of thread. Never tighten an ear bolt with
nothing in the web's place: the ear bends into the 2 mm gap."

### 2. Step 9 table: "2 per ear" is wrong (wrong)

Each ear has one inner bolt (|y| 36.5) and one outer (|y| 43.5): `EAR_Y = (36.5, 43.5)`, one hole each per side.
The rays find the same four holes. The fastener table (2 + 2 in all) is right, but the step 9 rows say "2 per ear,
inner" and "2 per ear, outer".
**Corrected text:** "1 per ear, inner (|y| 36.5): 2 in all" and "1 per ear, outer (|y| 43.5): 2 in all".

### 3. Shim "four M3 washers" is ambiguous (minor)

A washer is 0.5 thick, so 2.0 takes four per bolt, 16 in all. Read as four in all, you get 0.5 per bolt. Fixed in the
text under item 1.

### 4. Fishing eye screw range overstated (minor)

M3 × 8 "suits an eye base 1.5 to 3.5". The screw is flush with the nut at base + 5.4 and touches the board at
base + 6.75 (the 1.35 gap measured above). With M3 × 8:
- the tip reaches the board for a base under 1.25;
- the nut is fully engaged only for a base up to 2.6;
- at 3.5 only 1.5 of the 2.4 nut is engaged (3 threads).

Step 3 says "no longer than base + 6.5", the audit says "+ 6.7". The real limit is 6.75.
**Corrected text:** "M3 × 8 countersunk for an eye base 1.3 to 2.6 (full nut). For a base 2.6 to 3.3 it still holds
on part of the nut; past 3.3, use M3 × 10. Never longer than base + 6.7 (it touches the board)."

### 5. H2 at 4.6: the drill point leaves less than 4.4 of full bore (minor)

A Ø1.6 twist drill has a 118° point, which is 0.48 long. A tape flag at 4.6 to the tip gives a full Ø1.6 bore only to
about 4.1. The M2 × 6 reaches 4.4, so its last 0.3 wedges into the cone. It can feel like a seated screw before the
board is clamped, and then Kai over-turns it in 1.4 of oak over the back face.
**Corrected text:** "H2: drill 4.6 to the drill's tip and use an M2 × 5 there (3.4 of thread; M2 × 5 is on the buy
list). Or keep the M2 × 6 and stop as soon as the board is held."

### 6. The pitch axle needs the master gimbal (minor, worth a line)

Two printed gimbals exist. The v3/eye_fix one has `SOLID_STUB = True`: its left stub is not bored, so the axle cannot
go in. `Gimbal_master` keeps the Ø3.2 bore (`print/eye_fix/README.md`). The guide does not say which one to use.
**Add to step 7:** "Use the `Gimbal_master` print (left stub bored Ø3.2). The v3 gimbal's left stub is solid and takes
no axle."

### 7. Small wording (minor)

- Step 5 says the servos are held "once the front and the cup close round them". The cup is behind the plate's
  2.5 oak floor, so it touches nothing. **Text:** "held in their pockets by the oak front".
- Step 8 should name the upper pair: (−12.81, ±27.46), the pair under the ears.
- The fastener table: M2 × 4 (lid links) is not on the buy list. The band's two nuts for the saddle's M3 × 8 are not
  listed either (the saddle is probably already on the band).
- The picture: the plate panel's caption is cut off at "The M3 heads sit in". The hole positions and mirroring I
  checked (M3s against the front pilots, on both the plate and the cup panels) are right.

## Verdict

**Needs fixes.** No drill size or pilot depth is wrong. Every oak and PLA screw ends short of its hole's bottom and
clear of every show face. Items 1 and 2 must be fixed before Kai works from step 9. Item 1, if followed, bends the
aluminium ear or leaves the ear bolts with 4.2 of thread. The rest are small.
