# Headband — next pass: what is true, and what each change takes

Written 2026-11-26 for Kai's batch of headband requests. Analysis and
proposals only: **nothing in `headband.py`, `fusion_headband.py`, the README
or any STL has changed.** The printer is down, so the wooden parts would be made
first. Those are the pad caps and covers, on the Z1.

Two scripts in [`next-pass/`](next-pass/) import `headband.py` without
running `main()` and call its own functions. The generator imports headless
without trouble.

| script | what it gives |
|---|---|
| `spring_numbers.py` | `spring_plan`, `spring_force`, `slot_travel`, `fork_profile`, `land_radius`, then a variable-section beam over the real fork geometry |
| `covers_and_fabric.py` | `v3_plan`, `wood_covers`, `arc_length`, `theta_at_arc`, `ribbon`; arm-turn clearance; the fabric pattern; writes the SVGs |

Run either with `~/.local/share/crown-cad/bin/python -I <script>`.

---

## 1. The two questions

**When I move an electrode, does its cap move with it?** That depends on what
"move" is, and on which cap.

| you move | `pad_cap` (Ø16 × 3, `build_pad_cap`) | wooden cover (`build_wood_cover`) |
|---|---|---|
| the electrode along its stadium slot (`slot_ends`, `SNAP_SLOT_FRAC`) | no — only the snap moves | no |
| the arm, turning on its bolt | **yes** — it is bonded to the boss's flat top and turns with it (`build_pad_cap` docstring; README *So the wood goes on the pads*) | **no** — its channel keys it to the band, and the same bolt clamps it onto the boss (`build_wood_cover` docstring, notch to `BAND_T + PIVOT_BOSS_T`) |
| the arm, sliding along the rail | yes, same reason | no, and it stops the slide: the notch leaves **±1.5 mm** (`WOOD_NOTCH` 20 − the Ø17 pad) |

Two consequences no doc spells out:

- The pad cap is glued over the bolt head. To re-aim an arm, the cap has to come
  off first.
- The cover rides the arm's own bolt. Slackening an arm to re-aim it also
  slackens the cover.

The caps and covers are alternatives on the same boss, never a stack (README,
end of *The covers, as built*).

**Can the electrode pivot today?** The **arm** can. The **electrode** cannot.

- **The arm.** v4 gives each arm one M3 as a pivot (`HOLE_D` 3.2 "a PIVOT, not a
  clearance"; `build_arm` cuts one hole). The pad is a disc of
  `PIVOT_R = BAND_H/2`, so it sweeps nothing new as it turns. With a bare boss
  or a pad cap the arm turns freely. **With the wooden covers fitted it turns
  only about ±7° before it hits the cover**, computed for every arm:

  | arm | today (cover with skirt) | skirt below the band removed |
  |---|---|---|
  | `pod_forehead` | 6.6° / 8.2° | 11.1° / 10.8° |
  | `arm_rim` | 6.5° / 7.9° | 10.2° / 9.8° |
  | `pod_bias` | 7.3° / 7.3° | 9.6° / 9.6° |
  | `arm_mastoid` | 7.4° / 7.5° | 9.5° / 9.3° |

  The README's "20° moves its tip 25 mm" (*Three ways to aim an arm*) holds
  only without covers. The limit comes from the arm's 17 mm wide clamp plate
  (`halfw` = `PIVOT_R` from s 0 to 13). As it turns, it swings into the side
  walls of a 20 mm notch.
- **The electrode.** Nothing at the tip is a joint. The land can only rock by
  twisting the spring. The St Venant estimate (rails only) is 1.2–1.5 N·mm per
  degree, which is **0.14–0.18 N at the dome's edge per degree**. The README
  puts the fork's extra couple at 9–31 % on top of that. So the electrode
  already self-levels quite easily, and a gimbal would add little.

---

## 2. The springs

### Geometry, from `spring_plan` and `ARMS`

Every spring is `PLATE_T` **0.8 mm** thick and forked: two rails with a slot
between them, `SPRING_W` 17 overall. The generator's force model
(`spring_force`) takes the width as a uniform `2·halfw[-1]`. The free length
runs from the rib's end to the snap. Lengths depend on the sizing set
(`_petg` / `_pla` / `_petg_dry`), not on the spool.

| arm | free length, `_petg` set | `2·halfw[-1]` | slot travel |
|---|---|---|---|
| `pod_forehead` | 17.7 mm | 5.5 | 4.44 |
| `arm_rim` | 23.6 | 9.0 | 5.89 |
| `pod_bias` | 15.0 | 5.5 | 3.75 |
| `arm_mastoid` | 24.6 | 9.0 | 6.15 |

**Material assumed:** E = 3.5 GPa for PLA and 2.0 GPa for PETG (`MATERIALS`).
The dry-electrode build is the `_petg` geometry printed in PLA. That pairing is
deliberate (README, *Contact force* box), and every number below is for it
unless the row says otherwise.

### Force and stiffness at the design deflection, 3 mm

Three models, because they disagree and the disagreement is the honest error
bar:

- **gen** is `spring_force(spec, "petg", 3.0, printed_in="pla")`, the
  generator's own figure.
- **spring-only** is a variable-section cantilever over the real fork. It uses
  the widths from `fork_profile`: the solid 1.5 mm ramp, the rails, the
  converging shoulder, and the 14 mm land less the snap slot. The bend zone
  and rib are taken as rigid.
- **whole arm** is the same, but the `BEND_T` 1.6 zone and the `PAD_T` 3 rib
  (inset `RIB_INSET`) flex too. Only the clamp pad is rigid.

| arm | k gen | F gen (back / nom / fwd) | k spring-only | k whole arm | F whole arm |
|---|---|---|---|---|---|
| `pod_forehead` | 0.44 N/mm | 1.97 / **1.32** / 0.93 N | 0.70 | 0.52 | **1.56 N** |
| `arm_rim` | 0.31 | 1.38 / **0.93** / 0.65 | 0.37 | 0.28 | **0.84** |
| `pod_bias` | 0.73 | 3.27 / **2.19** / 1.54 | 1.28 | 0.93 | **2.78** |
| `arm_mastoid` | 0.27 | 1.21 / **0.81** / 0.57 | 0.32 | 0.19 | **0.57** |

**The target, from the docs:** dry silver cloth wants **1–1.5 N** (README,
*Contact force* box). `pod_bias` is the DRL return, not a measurement channel.
It "wants contact rather than a calibrated 0.6 N" (README, *The arms*). The
wet-cup figure was 0.5–0.76 N.

**Where code and docs disagree:** `spring_force` ignores the wide root, the
ramp and the stiff land. It also ignores the flexing bend zone. Those errors
partly cancel, so the generator lands between the two fuller models. Its
numbers are good to roughly ±30 % as a model, before print variation:
±0.05 mm on 0.8 mm is ±19 % in k, and printed E varies too. The kitchen-scale
reading (handoff *Open* #4) is still the only real number. I trust the
whole-arm column most, because it is the only one that models every part that
bends.

### Strain at the design deflection

Outer-fibre strain at the most-strained section. Stress = E·ε, with E 3.5 GPa.

| arm | gen formula `3tδ/2L²` | spring-only | whole arm | deflection to 2 % (spring-only / whole arm) |
|---|---|---|---|---|
| `pod_forehead` | 1.15 % (40 MPa) | 1.08 % | **0.80 % (28 MPa)** | 5.6 / 7.5 mm |
| `arm_rim` | 0.65 % (23) | 0.60 % | **0.45 % (16)** | 10.0 / 13.3 |
| `pod_bias` | 1.60 % (56) | 1.66 % | **1.20 % (42)** | 3.6 / 5.0 |
| `arm_mastoid` | 0.59 % (21) | 0.56 % | **0.33 % (12)** | 10.7 / 18.2 |

The worst case is the electrode at the back of its slot (shortest spring),
spring-only model. There `pod_bias` reaches 1.96 % (69 MPa) and `pod_forehead`
1.39 % (49 MPa).

**What PLA and PETG tolerate.** These are textbook values: typical filament
datasheet ranges, not measured, and not checked against the spools in hand.

| | PLA | PETG |
|---|---|---|
| E | 2.3–3.6 GPa (generator: 3.5) | 1.9–2.1 GPa (generator: 2.0) |
| tensile / yield strength | 50–60 MPa (the README's figure), lower for printed parts | ~45–50 MPa yield |
| strain to failure | ~2–6 %, brittle | >20 %, yields before it breaks |
| glass transition | ~55–60 °C | ~80 °C |
| sustained load | creeps noticeably above ~30 % of strength, faster at skin temperature | creeps much less |

**Where code and docs disagree:** the README's stress table (*Is a forked
spring flimsier?*: 27.5 / 15.6 / **38.6** / 14.3 MPa) is for the **`_pla`
geometry in PLA**, which is the wet set. For the dry combination the README
recommends, the springs are shorter by 1/1.205. That makes the stress
**1.45×** higher in the generator's own formula: 40 / 23 / **56** / 21 MPa.
The table answers a different combination from the one Kai would print.

### Is "too flimsy" supported?

**Not as a lack of force.** Built as the README intends (`_petg` arms in
PLA), the springs press at or above the 1–1.5 N target. They are 0.8 mm
plastic, though, so they will feel floppy in the hand. That softness is
deliberate: k ≈ 0.2–0.9 N/mm is what makes a 1–2° error in the hand-formed
fold forgiving.

**But three things behind the worry are real:**

1. **The plate that is ready to print has the wet springs.**
   `print/v4_long_full_pla_a1.3mf` carries `arm_*_pla.stl` and
   `pod_bias_pla.stl` (checked in its `model_settings.config`). So does the
   command in `handoff.md`. Printed as-is, the arms press **0.76 / 0.53 /
   0.46 N**, 1.75× under the dry target. That plate really would be too soft.
   It is the opposite of the `_petg`-in-PLA pairing, not a case of it.
2. **The short pods are strained, not under-built.** At the design deflection,
   `pod_bias` sits at 42–56 MPa in PLA and `pod_forehead` at 28–40 MPa. Both
   are a large fraction of PLA's strength, held for hours at ~33 °C. Expect
   the force to relax over a session, and a permanent set after repeated
   wearing. That loss of preload over time is how a PLA spring "goes
   flimsy". Handling is the other risk: pushing `pod_bias` 4–5 mm, or
   `pod_forehead` 6–7 mm, takes it to about 2 % strain, where printed PLA can
   crack.
3. **Twist is soft.** About 0.15 N at the dome's edge rocks it 1°.

### The levers

Effects come from the beam formulas (k ∝ w·t³/L³; strain at a given deflection
∝ t/L²). The base is `pod_forehead` / `pod_bias`, `_petg` in PLA: 1.32 /
2.19 N and 40 / 56 MPa at 3 mm (generator model).

| change | stiffness | strain at the same force | what it costs |
|---|---|---|---|
| **`PLATE_T` 0.8 → 1.0** (5 layers) | **×1.95**; twist ×1.95 | ×0.64 → 26 / 36 MPa, folded only 1.54 mm | Force per degree of fold doubles, to ~0.42 N/° on the pods. The snap land is the same plate, and the stud's budget drops from 3.5 − 0.8 = 2.7 mm to **2.5 mm**, exactly what the snap needs. So either code keeps the land at 0.8, or `test_fit` has to prove the snap still latches. |
| **wider rails**: `halfw[-1]` and the taper ×1.5, which narrows the slot inside `SPRING_W` 17 | ×1.5; twist ×1.5 | ×0.67 → 27 / 37 MPa at 2.0 mm | Fold sensitivity rises ×1.5. The wire slot narrows. Stiffness is linear in width, so this is the gentle dial. |
| **spring length**: the last `sched` entry's end | ∝ 1/L³ | ∝ L at the same force, but each mm of fold matters less | The pods cannot grow: `pod_bias`'s length is its drop, and `pod_forehead` would pull AF7/AF8 toward the midline (README, *The springs are forked*). |
| **PETG springs** (`_petg_dry` geometry in PETG; PETG is allowed here because the spring is the mechanism) | same force as `_petg` in PLA | 33 / 47 MPa | Not much less stress, but PETG yields rather than cracks, and creeps far less at skin temperature. |
| **`pod_bias` from the `_pla` set, in PLA** (no code change) | 1.25 N at 3 mm | **39 MPa** instead of 56 | Inside the 1–1.5 N target, and the cheapest fix for the most-strained part. It is a deliberate mixed plate, so it is Kai's call. |

**Recommendation:**

1. Print the dry set, but take `pod_bias` from the `_pla` set.
2. Do one 24-hour relaxation test: an arm held 3 mm deflected on the kitchen
   scale, read at 0 h, 1 h and 24 h. That settles whether PLA's creep matters.
3. Only if Kai wants a stiffer *feel*, go to `PLATE_T` 1.0 with a shallower
   fold and a decoupled land.

(A side note: the comment on `PLATE_T` calls 0.8 mm "2 perimeters". The arm
prints flat, so 0.8 mm is 4 layers at 0.2, and the bending stress runs in the
top and bottom skin lines, not in perimeters. It changes nothing above.)

---

## 3. The requests

### 3a. Thicker cover plates, a countersink, and room for engraving

**Today.** The roof is `WOOD_T` **7.0 mm** over the band's face, out to 11.0
from the skin line. At each arm the notch goes out to `BAND_T + PIVOT_BOSS_T`
= 8.0, so **only 3.0 mm of wood sits over the boss**, under the bolt. The bolt
hole is a plain Ø3.4 (`WOOD_BOLT_D`), with no countersink or counterbore.

**A gap in the docs.** No doc gives the covers' bolt. The stack is wood 3.0 +
boss 4.0 + band 4.0 + nut 1.8 = **12.8 mm**:

- An M3 × 12 ends 0.8 mm short of the nut's skin face. That is about 1 mm of a
  1.8 mm nut, two threads.
- An M3 × 14 stands 1.2 mm proud on the forehead, which the README forbids.

**Proposal: `WOOD_T` 7.0 → 8.3.**

- Wood over the boss becomes **4.3 mm**, the master saddle's `SADDLE_ROOF`.
- The stack is 14.1, so an **M3 × 14 countersunk stops 0.1 mm short of the
  skin**. That is the same bolt the saddle already uses for `pod_bias`. Every
  dressed station takes one bolt length.
- The roof's face lands 12.3 mm from the skin line, level with the saddle's
  front.

The heavier option is `WOOD_T` 10.3, M3 × 16: 6.3 mm over the boss and 4.8 mm
under the head, but 2 mm prouder than the saddle.

**The countersink fits.** The bolt is DIN 7991 / ISO 10642, head Ø6.0
(`CSK_D`), with a 90° head.

- Cut it to Ø6.4 at the surface so the head sits just below flush. Depth is
  (6.4 − 3.4)/2 = **1.5 mm**. That leaves **2.8 mm of wood under the cone**
  at 8.3, or only 1.5 mm at today's 7.0, which is thin enough for the wedging
  head to split the grain.
- The tool is **T3**, the Makera 90° chamfer bit: 3.175 mm wide, cone 1.54 mm,
  0.1 mm tip. One ring pass with the tip on the Ø3.4 hole's edge cuts the whole
  1.5 mm cone band. In Fusion that is a 2D chamfer on the hole's edge, width
  1.5. T18 is no good: it has a 3 mm shank.

**Engraving 0.5–1 mm deep** leaves at least 7.3 mm over the band face and
3.3 mm over a boss at 8.3. Keep about Ø8 clear around each countersink. The
roof's face is curved: it sags **4.64 mm** across the keystone, 3.23 mm across
plate1 and 1.07 mm across plate2 (computed). So the engraving has to be a
toolpath that follows the surface, not a flat 2D one. The artwork belongs to
the other agent.

**Pad caps, with the same logic.** `PAD_CAP_T` 3.0 → **4.3**, with a Ø3.4
hole and the same countersink. The cap is then **clamped by an M3 × 14
countersunk instead of glued**. The arm can be re-aimed from outside, and the
cap still turns with it. This is the easiest first Z1 job: a flat Ø16 disc,
profiled with T1/T13 and countersunk with T3. It is also the test piece for
how a countersunk head behaves in the chosen hardwood.

**Touches:**

- `WOOD_T` and `PAD_CAP_T`, and a countersink cone in `build_wood_cover` and
  `build_pad_cap` (`PAD_CAP_RELIEF` goes).
- A new `WOOD_CSK_D` constant, or reuse `CSK_D` + 0.4.
- The bolt row in `main()`'s summary.

**Risks:**

- **Fusion.** The covers in `EEG Headband v1` are staged meshes, so they would
  be re-exported and re-imported (the `meshBodies.add` trap, handoff).
- **Master.** It reads `WOOD_GAP`, `WOOD_FLANGE_T`, `WOOD_FLANGE_D` and
  `WOOD_NOTCH` from `v4_params.json`, but not `WOOD_T`, so the saddle does not
  move. Its `meshcheck` needs *Get Latest* afterwards.
- **plate1.** Its two bolt axes lean **6.7° and 6.0°** off a single setup's Z
  (computed). A vertical Ø3.4 hole through 4.3 mm then binds, and the head sits
  ~0.4 mm proud on one side. Either open that cover's holes to Ø3.6, or wedge
  the stock per hole. The keystone and plate2 are within 0.6°.

**Machinable on the Z1.** **Low-hanging** for the pad caps. **Needs a test
piece** for the curved covers. Those are two-sided jobs from stock about
16 mm thick, with no probe, so a hand-registered flip.

### 3b. A cover the arm can pivot under: no bottom walls, closed at the top

**Reading.** Arms hang **down** from the band, so what stops them pivoting is
everything at or below the band beside the notch. A closed top costs the arm
nothing. (If Kai meant a cap over the electrode itself, it would be stiffer
than the spring's own twist and would not help; see §1.)

**What the numbers say.** Removing only the skirt below the band buys just
3–4° (table in §1). **The notch width is the real limit.**

| `WOOD_NOTCH` | turn before contact | nut slide |
|---|---|---|
| 20 (today) | ~±7° | ±1.5 mm |
| **26** | **±20° on every arm** (computed: 24.7–25.4 needed + 0.5 each side) | ±4.5 mm |
| 32 | ±30° | ±7.5 mm |

`pod_forehead` is the exception on one side. Turned toward its tip, its
brow-running leg rises to the band's own edge at about 20°, whatever the
cover does.

**Smallest change, in `build_wood_cover`:**

1. `WOOD_NOTCH` 20 → 26.
2. Cut the notch only **up to the band's top edge** (z ≤ +8.7) instead of the
   full height, so the top flange and roof run continuously over every arm.
3. Drop the bottom flange and the 3 mm of skirt below the band.

The cover becomes an **L section**: roof plus top flange.

This is a net gain in grip:

- **plate1 has no flange at all today.** All three runs are under
  `WOOD_FLANGE_MIN` (2.2 / 2.6 / 4.2) and get deleted, so the cover is held
  only by its bolts.
- **plate2 keeps one 7.0 mm run.** With a continuous top flange, both covers
  get a 34–54 mm flange that keys them.
- The two notches on plate1 (arms 22.6 mm apart) merge at 26. The capped top
  keeps that cover one piece.

**Risks:**

- **Master.** The saddle imports `WOOD_NOTCH` for `pod_bias`'s notch. At 26
  that notch meets the counterbores of its M3 × 10s at ±16. Give the covers
  their own constant, or let the master's owner decide.
- **Fusion.** Re-import the meshes, as in 3a.

**Machining.** The L section is easier than today's channel: one side of the
band slot opens, and nothing is undercut.

**Needs Kai's decision** (is this what "capped up top" meant?), **then a
test piece.**

### 3c. Fabric over the springs, and where it fastens

**Today.** Nothing is designed for it.

**The hard constraint is the snap.** The stud stands about 3.5 mm
(`SNAP_POST_H`), the land takes 0.8 (`LAND_T`), and the snap needs ~2.5 to
latch. That leaves ~0.2 mm, so **no fabric can go under or over the land.**

**Option A, a sock (recommended).** No geometry change at all.

- It is a two-way stretch knit tube, slipped on from the tip and closed over
  the land's round end like a finger cot.
- It has **two windows**: about Ø18 on the skin side for the 16.7 mm dome, and
  about Ø12 outward for the lead's snap. Both are long enough for the
  electrode's slot travel (3.75–6.15 mm).
- Its mouth is gathered with shirring elastic round the 17 × 3 mm clamp plate
  just below the band (s 0–13, `PAD_T`). A stitch through the existing Ø2.0
  lead-through at s = 10.8 keeps it from riding down.
- The lead runs inside it from the snap to the lead-through, so the sock also
  holds the lead.
- **Form the bend zones first.** The hairdryer step comes before the sock.

**Option B, a hood.** A loose fabric skirt hangs from the cover, or from a
taller pad cap, over the outward face only.

- To fasten it, mill a 1.0 mm kerf with T5 along the cover's lower outer face
  and press the fabric in with cord, like a screen spline. With pad caps,
  raise `PAD_CAP_T` to about 6 and cut a groove round its rim for an elastic
  hem; that cap then needs an M3 × 16.
- It never touches the spring. It hides the spring from outside but not from
  below.

**What fabric does to the spring.** These are estimates.

- A loose knit adds ≈0.
- Woven cloth **glued** to the convex face could add ~10–15 % to k. That uses
  E·t ≈ 20 N/mm per mm of width, a rough textbook figure for plain-weave
  cotton.
- So never bond fabric to the 0.8 mm rails. Bonding to the clamp plate and rib
  is free.

**Fusion and master.** Unaffected for A. For B, a cover or cap mesh changes.

**Machinable.** B is (T5 kerf, profiled disc). A is sewing.

**Needs Kai's decision (A or B), then a test piece.**

### 3d. Fabric over the bare printed band: the flat patterns

**What is bare.** With every cover fitted, two arches per side are bare,
**10 × 4 mm** in section (`V3_NECK`, `BAND_T`, r1.0 arrises). The elastic
anchors are bare too, but the webbing wraps them, so leave them. All values
below are computed from `v3_plan` and `wood_covers`.

| piece | inner arc | outer face | skin face | turns through | x at the outer face |
|---|---|---|---|---|---|
| arch1 (keystone → temple) | 22.25 → 56.99 | **36.61 mm** | 34.75 | 26.7° | 23.2 → 53.2 |
| arch2 (temple → mastoid) | 106.09 → 139.82 | **34.81 mm** | 33.71 | 15.7° | 77.4 → 82.0 |

**Developable?** Mostly.

- The outer and skin faces are vertical sweeps of the band curve, so each
  unrolls to an exact rectangle.
- The 4 mm top and bottom edges are flat strips that curve in plan. A single
  piece that wraps all three cannot be exact. Its skin-side flaps come out too
  long by T·Δφ: **1.86 mm (5.1 %)** on arch1 and **1.10 mm (3.1 %)** on arch2.
- The patterns shorten the flaps by exactly that. What remains is ±2.5 % across
  the 4 mm edges, which any knit, or woven cloth cut on the bias, takes up.

**Patterns, 1:1** (print at 100 % and check the 50 mm bar):
[`next-pass/fabric_arch1.svg`](next-pass/fabric_arch1.svg) and
[`next-pass/fabric_arch2.svg`](next-pass/fabric_arch2.svg). Cut two of each;
left and right are alike.

| | |
|---|---|
| finished width | **24.28 mm**: outer face, both edges, and 3 mm turned onto the skin face, measured round the r1.0 arrises |
| seam allowance | **6 mm at each end**, which folds under at the cover. **3 mm on each long edge**, one turn-under on the skin face. |
| cut size | 48.6 × 30.3 mm (arch1), 46.8 × 30.3 mm (arch2) |
| fold lines | 3.0, 8.1, 16.1 and 21.3 mm from the finished top edge |

**Attaching it.**

- Glue the skin-face flaps and the edges. Fabric on the arches costs
  ≈1.00× hoop stiffness (README: felt ~1.00, leather 1.04).
- The ends meet the covers' end faces. The cover is a slip fit on the band's
  height and sits flush on its face, so today there is nowhere to tuck a raw
  end.
- The smallest fix is a **0.6 mm × 4 mm rebate inside each cover's channel at
  both ends**, so the folded end slips under the wood. That is one extra cut
  in `build_wood_cover`, milled in the channel setup.
- Keep the silicone strip on the plates only, an option the README already
  offers, so the flaps stay free.

**Risk, master.** If the saddle's 95 mm is its width across x, as its layout
implies, its lobes reach x ±47.5 with only 0.5 mm clearance over the arch. That
leaves about 6 mm of arch1 exposed in the master build. With the saddle, cut
arch1 back to the exposed part, or leave it out. arch2 is unaffected.

**Low-hanging** for the patterns, which are done. The rebate is a small code
change.

### 3e. Wire channels

**The earlier design** was not snap-on. `cable_clip` **bolts** on:

- 14 × 27.8 × 10 mm, with a 7 × 4 mm tunnel (`CLIP_BORE_W` / `CLIP_BORE_H`)
  hanging below the band's lower edge.
- One M3 × 8 countersunk through a rail station.
- Its first print snapped at a 0.5 mm wall, now 2.0 (README, *What the first
  print proved*).

**On a v4 band with covers it has no home.** The covers take every plate face
except the arm notches, and the arches have no rail.

| option | what it is | for | against |
|---|---|---|---|
| clips | `cable_clip` as is, or a new C-clip that snaps over the 10 × 4 arch | exists; reversible | printed (printer down); clashes with the covers on plates; a clip on an arch is a new part |
| in the band | a groove in the printed band's outer face | hidden | printed; hoop stiffness ∝ t³, so a 1.5 mm groove at the face costs roughly 10 %; the native Fusion band port would have to be redone |
| **through the covers** | a groove milled in each cover's underside | **wood, so it can be made now**; hidden; goes where Kai suggested | depends on 3b to cross the notches cleanly |

**Recommendation: through the covers, at the top edge.**

- **The groove.** About 2.0 mm tall at z +6.7 to +8.7, on the band face just
  under the top flange. Depth is the lead count × the lead's diameter, which
  nobody has measured yet. Expect one lead on plate2 and three on plate1.
- **Over each notch** the groove runs in the roof at radial 8 and beyond.
  There it clears the pad (radial ≤ 7), the boss (|z| < 7) and the countersunk
  head (r ≤ 3.2). That only works with 3b's capped top, which keeps the roof
  continuous over the notch.
- **Each lead's path** runs from the snap, down the fork slot, and through the
  arm's Ø2.0 lead-through. It then climbs the notch beside the pad, which needs
  3b's wider notch (4.5 mm of gap instead of 1.5), and runs forward in the
  groove.
- **On the arches** the leads drop 3.5 mm to the arch's top edge and lie in the
  fabric's top fold (3d).
- **Cutting it.** T9, T15 or T16 (2.0 mm flat), from the channel side, in the
  same setup as the channel and the notches.
- **Without 3b,** run the same groove along the band's bottom edge, deepened
  over each notch to clear the arm's 3 mm clamp plate (radial ≤ 7).

**Fusion and master.** A cover mesh changes. The saddle owns the route behind
the eye (master *Open*: "the electrode loom ... has to pass through the 11 mm
behind the hatch").

**Needs Kai's decision** (top or bottom route, which follows from 3b) **and a
test piece**. Measure the lead's diameter first.

---

## 4. In recommended order

| # | change | effort | needs a test? | needs Kai? |
|---|---|---|---|---|
| 1 | Re-slice the dry arm set (`_petg` in PLA), with `pod_bias` from `_pla`; the current full plate has the wet springs | a slice, no code | kitchen scale + 24 h relaxation when the printer is back | yes: the mixed plate |
| 2 | Pad caps: `PAD_CAP_T` 4.3, Ø3.4 + T3 countersink, M3 × 14, clamped not glued | small code; first Z1 job | yes: the countersink in the chosen hardwood | no |
| 3 | Covers: `WOOD_T` 7.0 → 8.3, T3 countersink, M3 × 14; plate1 holes Ø3.6 | small code | yes: one cover | yes: 8.3 or 10.3 |
| 4 | Pivot cover: `WOOD_NOTCH` 26 (own constant), top capped, no bottom flange | moderate, `build_wood_cover` | yes | **yes**: is this "capped up top"? |
| 5 | Fabric on the arches: SVGs done; 0.6 × 4 mm tuck rebate at the cover ends | patterns done; small code | a fabric scrap on a band offcut | no |
| 6 | Wire groove in the covers, top route (bottom if 4 is declined) | moderate | yes; measure the lead first | follows 4 |
| 7 | Sock over each spring (or hood: kerf + taller cap) | sewing / small code | yes | yes: sock or hood |
| 8 | `PLATE_T` 1.0 with a decoupled 0.8 land, if a stiffer feel is still wanted | moderate code + reprint | `test_fit` + scale | yes |

## Computed vs read

**Computed by running the generator's own functions:**

- the spring lengths, generator forces, slot travel, fork widths and the
  land radius;
- the plates, arm stations and the covers' extents, flange runs and face sag;
- the bolt-axis lean on plate1;
- the arm-turn limits and the notch widths each turn needs;
- the arch lengths, turning angles and patterns.

**Computed by my own beam and torsion models on that geometry:** the
spring-only and whole-arm stiffness and strain, and the twist.

**Read from the docs:** the dry target, the master saddle's bolt and 95 mm
size, the cable clip's history, and the tool library.

**Textbook values, flagged as such:** the material limits and the stiffness of
fabric.

**Not checked at all:** anything inside Fusion. No Fusion call was made.

---

## Built 2026-11-27

Items 2 to 6 of section 4, plus the hood kerf from 3c, are now in
`headband.py`. Only the wooden covers and the pad cap changed. Kai had said
"implement it", so where a "needs Kai's decision" line above had a reading,
that reading was built: the 8.3 roof, the capped top, the top lead route and
the kerf. The analysis above is left as it was. Where it turned out wrong,
the correction is in this section.

**Checks you can re-run** (all in [`next-pass/`](next-pass/)):

| script | what it checks |
|---|---|
| `cover_check.py` | each cover is one valid solid; the bolt shank on its own axis (the nut's) clears the wood; where the head seats; arm turn by 3D booleans; whether the groove clears the arm and the bolt; wood behind the groove and the kerf; undercut along each cover's milling axis |
| `covers_and_fabric.py` | its new last block: the 2D arm-turn model, rerun for the capped cover |
| `cover_pictures.py` (gaze venv) | `covers_2026-11-27.png`, `cover_sections_2026-11-27.png` |

### What did not change

I ran the generator once before the edit and once after, and recorded the
volume and bounding box of every STL each time. **Every band, arm, pod, fitting,
clip and test part came out identical.** Only six STLs changed:
`pad_cap`, `wood_keystone`, `wood_plate1_L/R` and `wood_plate2_L/R`.
(The fixed centre mount and the fixes of 2026-11-28, both below, changed
or added more; each says which.)
`assembly_preview` changed too, because it contains the covers. Its volume went
from 37 573 to 60 232 mm³, which is about the covers' own volume. In the old
preview the covers seem to have added nothing to the volume. I did not look
into why.

In `v4_params.json`, the keys the master reads (`HEAD_A`, `HEAD_B`, `BAND_T`,
`BAND_H`, `PIVOT_BOSS_T`, `WOOD_GAP`, `WOOD_FLANGE_T`, `WOOD_FLANGE_D`,
`WOOD_NOTCH`) and the `covers` lists did not change. `WOOD_T` changed from 7.0
to 8.3. The rest are new keys: `WOOD_PIVOT_NOTCH`, `WOOD_RUN_MIN`,
`WOOD_BOLT_LEAN_D`, `WOOD_BOLT_LEAN_MAX`, `WOOD_CSK_D`, `WOOD_TUCK_T/L`,
`WOOD_KERF_W/D/LIP`, `WIRE_LEAD_D`, `WIRE_LEADS`, `WIRE_CLEAR`,
`WIRE_GROOVE_D/H` and `PAD_CAP_D/T/R`.

### The milling axis (new, for every cut below)

Each cover is now cut along one **milling axis** (`cover_axes`). That axis is
the outward normal of the chord across the roof's face. It is the machine Z
for the outer setup, and minus Z after the flip.

The bolt holes, the notch walls, the end-run cuts and the rebate walls are
all parallel to it. Before this, they were radial, and a radial wall leans
by as much as the band turns. The proposal's lean figures come out the same
on this axis: 0.0° on the keystone, **6.7° / 5.9°** on plate1's two bolts,
and 0.6° on plate2.

**Undercut check.** I sampled the surface of each exported cover, about
0.6 to 1.0 million points per cover. A point fails if it can be seen from
neither +Z nor −Z along the milling axis. The height map flags each
suspect point, and a ray cast with six jittered starts then confirms or
clears it.

- **New covers:** 0 points hidden on all three.
- **Old covers (sanity test):** with the same test, 43 481 points were
  flagged on the old keystone and 40 517 on old plate1. Of a ~300-point
  sample on each, 297 and 294 were confirmed hidden. They sit on the old
  radial notch walls.

So the test can find an undercut, and the new covers have none.

The stock each cover needs, along the milling axis: **15.3 mm** (keystone),
14.3 (plate1) and 12.3 (plate2). It is 20.4 tall, and 52.2 / 54.5 / 34.3 mm
along the chord.

### a. Thicker roof, countersunk bolts

- `WOOD_T` changed from 7.0 to **8.3**. That leaves **4.3 mm** of wood over a
  boss.
- `WOOD_CSK_D` is `CSK_D + 0.4` = **6.4**. It is a 90° cone. On a Ø3.4 hole
  it is 1.5 deep.
- Wood left under the cone, measured along the milling axis by the
  generator (it prints the figure): **2.80** on plate2, **2.93 / 2.92** on
  plate1, and **3.80** on the keystone, whose notch floor is 1.0 lower since
  the fixed centre mount (below).
- **plate1's holes are Ø3.6** (`WOOD_BOLT_LEAN_D`). A hole gets that size
  when its bolt leans more than `WOOD_BOLT_LEAN_MAX` = 2° off the milling
  axis. Each hole runs along the milling axis and crosses the bolt's true
  axis at mid-wood. `cover_check.py` puts a Ø3.0 shank on the true axis and
  finds 0 mm³ of it in the wood, on every bolt.
- **Where the head seats** (DIN 7991 head, Ø6.0, slid down its own axis
  until it touches):

  | cover | head |
  |---|---|
  | keystone | rim 0.14–0.20 under the face |
  | plate2 | rim 0.12–0.15 under |
  | plate1, θ 48 | rim **0.35–0.40 proud** |
  | plate1, θ 62 | rim **0.29–0.33 proud** |

  plate1's heads stand proud because a cone cut along the milling axis
  takes a head that leans 6–7°. The proposal said "~0.4 proud on one
  side", so this was expected.

  A wider countersink on plate1 only would sink the head. **Estimate, not
  built or checked:** about Ø7.2 would bring it flush. The other route is to
  wedge the stock for each hole, as in 3a.

**Correction to 3a: the bolt is an M3 × 12, not an M3 × 14.**

- 3a's stack counts the nut as an extra 1.8 mm. The nut actually sits inside
  the band's 4.0. The lane is cut 1.8 into the band's inner face
  (`build_band_v3`, `ring_face(..., dout=-(BAND_T - NUT_T))`). The table in
  the code's comment adds up to 8.0 for the same reason.
- So, from the roof's face to the skin: wood 4.3 + boss 4.0 + band 4.0 =
  12.3. The head sits 0.2 down, so an **M3 × 12 countersunk ends 0.1 mm
  short of the skin face**. An M3 × 14 would stand **1.9 mm proud on the
  forehead**.
- The generator now prints this bolt row. The pad cap's stack is the same
  (4.3 + 4.0 + 4.0) and takes the same M3 × 12, except at the fixed centre
  station, which has no boss: it gets its own 5.3 cap (b).
- `covers_and_fabric.py`'s "stack under a csk head 14.1" line still carries
  the old sum. I left it, because it belongs to the analysis.
- The master's `SADDLE_ROOF` comment makes the same mistake ("with the nut
  that is 14.1: an M3 × 14").

### b. Pad cap

- `PAD_CAP_T` changed from 3.0 to **4.3**. It has a Ø3.4 through hole and the
  same 6.4 countersink, which leaves **2.80** under the cone.
- `PAD_CAP_RELIEF_D/T` are gone.
- The cap is clamped by the M3 × 12, not glued.
- **Centre cap** (added 2026-11-28): pod_bias has no boss now, so a 4.3 cap
  there stands on 3.0 of pad and its M3 × 12 would stand 0.9 proud at the
  skin. `pad_cap_centre.stl` is the same cap at `PAD_CAP_CENTRE_T` =
  `PAD_CAP_T + PIVOT_BOSS_T − CENTRE_PAD_T` = **5.3**, so its face is at 12.3
  like every other station and the same M3 × 12 ends 0.1 short of the skin,
  with 3.80 under the cone (997.7 mm³). It is exported only while
  `CENTRE_FIXED`. An M3 × 10 with the 4.3 cap was the other route; it ends
  1.1 short, which leaves only 0.7 of thread in the 1.8 nut, so it was not
  taken. So it is six 4.3 caps and one 5.3.
- Its volume went from 560.6 to 805.8 mm³.
- The rim fillet (`PAD_CAP_R` 0.6) is cut before the hole, so it lands on
  the outer edge.

### c. The cover the arm pivots under

- **The section is now an L.** The roof runs from z −8.7 up to the top of
  the flange at +11.7. The top flange is unchanged: radial 1–4, z 8.7–11.7.
  There is **nothing below the band's bottom edge**: no bottom flange and no
  skirt. The channel runs out through the bottom.
- **The notch is `WOOD_PIVOT_NOTCH` = 26.** `WOOD_NOTCH` stays 20 for the
  master's saddle and is no longer used by the covers. The notch runs from
  the bottom up to z +8.7, the band's top edge plus the gap. The roof and
  top flange run unbroken over every arm.
- **The notch walls are parallel to the milling axis.** They are placed so
  the 26 mm clear width holds in the arm's own plane, over the arm's whole
  depth (4 to 8 out from the skin line).
- **The notch floor is the boss's own flat plane**, 8.0 out along the arm's
  normal. This differs from the proposal, where the floor was the curved
  8.0 offset. The curved floor dropped toward the flat arm away from the
  bolt: on the keystone it sits about 1.2 mm lower at the notch walls (an
  estimate, 13² / 2(R + 8) with R = 61.5, the ellipse's radius there), which
  is under the 3 mm clamp plate's top (7.0) once the arm turns. The flat
  floor also bears on the whole boss instead of along one line. The cost is
  wood: at the notch walls the flat floor lies 8.84 / 8.73 out on plate1 and
  8.65 on plate2. The keystone's floor is the bare pad's plane, 7.0, since
  the fixed centre mount, and lies 8.22 out at its walls.
- **End runs.** A run of roof left under the band that is shorter than
  `WOOD_RUN_MIN` = 3.0 is cut away, out to the boss height, because it would
  be a cross-grain sliver.
  - plate1's two notches overlap; one also runs 0.9 mm past the lo end of
    the cover. Its hi-end run (1.25 mm) is removed.
  - plate2's hi-end run (1.73) is removed. Its 4.40 mm lo run stays.
  - The keystone keeps 10.2 on each side.
  - These lengths are measured along the chord at the band's face.
- **Arm turn**, with 3D booleans: the flat `_petg` arm on its bolt, against
  the cover. Overlap is 0.000 mm³ at 0° and at ±20° for both the `_petg` and
  `_pla` arms.

  | arm | free to (+ / −) |
  |---|---|
  | `pod_forehead` | 25.8° / more than 45° |
  | `arm_rim` | 38.8° / more than 45° |
  | `pod_bias` | 23.6° / 23.6° |
  | `arm_mastoid` | 23.4° / more than 45° |

  The 2D model in `covers_and_fabric.py` gives 18.6 / 25.4, 22.5 / 24.3,
  23.7 / 23.7 and 23.4 / 24.0. It treats the cover above the band as endless.
  So its 18.6° for `pod_forehead` is the brow leg rising above the band's top
  edge past the end of plate1, where there is no cover. That is the "~20°
  whatever the cover does" in 3b. Against the real cover the leg is free.
- Nothing here checks the arm against the band itself, or against the
  neighbouring cover when it turns.

### d. Fabric tuck rebate

At both ends of every cover, over the last `WOOD_TUCK_L` = **4.0 mm**, the
channel is opened by `WOOD_TUCK_T` = **0.6**. That is 0.6 into the roof's
underside (out to 4.6) and 0.6 into the top flange's underside (up to z 9.3).
The inner wall is parallel to the milling axis.

The rebate is cut at every end, including plate2's end at the elastic anchor
and plate1's lo end, where the notch already runs out. Both are harmless.

### e. Lead groove, top route

The groove is cut from the channel side, from z +3.9 up to the band's top
edge at +8.7.

- **Along the band's face** it sits in the roof's underside, 4.0 to 5.8 out.
- **Over each notch** it steps out into the roof, from the notch floor's
  plane to 1.8 beyond it (8.0 to 9.8; on the keystone, 7.0 to 8.8), between
  the notch walls. The lead climbs from one level to the
  other in the free 4.5 mm beside the pad.
- `WIRE_GROOVE_D` = `WIRE_LEAD_D` + `WIRE_CLEAR` = **1.8 deep** (one lead).
  `WIRE_GROOVE_H` = `WIRE_LEADS` × `WIRE_LEAD_D` + `WIRE_CLEAR` = **4.8
  tall**. The default is three 1.5 mm leads, side by side up the groove's
  height. Change the constants once the lead is measured.

**This differs from 3e.** 3e's groove was 2.0 tall, with its depth set by
lead count × diameter. Three leads stacked in depth over a notch would run
from 8.0 out to 12.5, which is through the 12.3 face. So the leads lie side
by side up the height instead, and the depth stays one lead.

**The lead's diameter has NOT been measured. 1.5 is a guess.**

Checked (`cover_check.py`):

- The arm at −20°, 0° and +20° puts 0.000 mm³ in the over-notch groove, on
  all four arms. So the groove clears the pad (≤ 7) and the boss (≤ 8).
- The bolt head and shank put 0.000 mm³ in the groove. The head sits at
  10.8 out and beyond, |z| ≤ 3.2.
- Wood left behind the groove, sampled along the normal every 0.05 mm of
  arc at z 6.3: **1.64 on plate1**, at s 81.55, the ridge between its two
  overlapping notches (1.67 / 1.78 at the outer notch walls); 1.86 on
  plate2; 2.31 on the keystone (floor 7.0); 1.66 on `plate1_short`.

Not checked: the lead's path down the fork and through the lead-through,
and the step at the notch walls with a real lead.

Tool: **T15** (2.0 × 12 flute, 2F), in 3 passes across the 4.8. The
groove's top wall is level with the top flange's underside, so the 3.175
shank would rub the flange unless the flute reaches from the flange's inner
face to the groove's floor. Along the milling axis that is up to **9.69**
(plate1; 9.65 plate1_short, 9.49 plate2, 9.15 keystone; `cover_check.py`).
T15 has 2.3 to spare, T9 (2.0 × 10.5) 0.8, T16 (2.0 × 10) only 0.3, so T16
is not the one to use. The groove's inside corners at the notch walls take
the tool's r1.0. They are modelled sharp.

### f. Hood kerf (3c, option B's fastening)

- `WOOD_KERF_W` = **1.0**, which is T5 (Genmitsu corn cob 1.0 × 7.0 flute).
  `WOOD_KERF_D` = **2.0** deep. It runs the full length along the outer face,
  open at both ends, at z −6.7 to −5.7.
- That leaves a **2.0 mm lip** (`WOOD_KERF_LIP`) above the cover's bottom
  edge, including the 1.5 edge round.
- The walls are planes of constant band z, so they stand vertical in either
  setup, whatever the curve.
- The depth is set by the notch. Sampled every 0.05 mm of arc at z −6.2,
  the wood between the kerf's floor and the notch floor is at least **1.45
  on plate1**, at the same ridge between its notches (s 81.55; 1.46 / 1.57
  at the outer walls), 1.66 on plate2, 2.08 on the keystone and 1.46 on
  `plate1_short`.
- Not chosen or tested: the cord's size and the fabric's thickness. A cord
  of about 1 mm is a guess.
- The sock (option A) is still possible. Nothing here gets in its way.

### Things not done

- The notch's inside corners at z 8.7 take the cutting tool's radius. They
  are modelled sharp, and no arm comes near them in the checks.
- No engraving has been added; that work belongs to the other agent. The
  roof's face is still clear, apart from the countersinks and, low on the
  face, the kerf.
- A small fix inside the generator: `wood_covers` returns arm angles that
  come back 0.05° off after the arc round trip (48.05 for 48.0). The notch
  floor and the bolt now use the `ARMS` angle (`_arm_theta`). With the old
  angle, the flat floor grazed the boss by 0.07 mm³. The exported `covers`
  lists are untouched.

### Fixed centre mount (pod_bias)

Kai: "that electrode's probably fixed ... you can probably lower some height".
The design is `master/docs/eye-back.md`; this is the headband half of it.

**What was built.** `CENTRE_FIXED = True`. pod_bias is now clamped flat on its
bare pad instead of pivoting on a boss.
- `build_arm`: an arm with `fixed` in its spec (only pod_bias) gets no boss
  and no countersink. The pad (`PAD_T` 3.0), the Ø3.2 hole and everything
  else are unchanged. The arm is now 3.0 thick at the bolt instead of 4.0.
- `build_wood_cover`: the notch floor at a fixed station is the pad's plane,
  `BAND_T + CENTRE_PAD_T` = 7.0 off the skin line, instead of the boss's 8.0
  (`_floor_w`). Only the keystone has such a station. Its face, its
  countersink and its bolt are unchanged, so the M3 x 12 still fits. It now
  has 3.80 mm of wood under the cone (was 2.80).
- New exported keys: `PAD_T` 3.0, `CENTRE_FIXED` true, `CENTRE_PAD_T` 3.0,
  `CENTRE_NOTCH_W` 17.4 (the pad's 17.0 plus 0.2 a side, for the master
  saddle's notch). No existing key changed.

**What it costs and keeps** (from `next-pass/centre_force.py`, run before and
after the edit, and a volume and bounding-box record of every STL):
- Contact force does not change, because `spring_force` reads only the spring
  length, `halfw[-1]` and `PLATE_T`. It is 1.252 N at 3 mm for the `_petg` and
  `_pla` sets, and 2.190 N for the `_petg_dry` set (the `_petg` geometry in PLA
  also gives 2.190). The electrode lands where it did: `head_position` gives
  (0, 103.0, 8.0).
- In the crown the saddle's floor moves from y 107.0 to 106.0. That is 1.0 mm
  of the 3.3 mm the eye comes back; the other 2.3 come from the master's roof,
  4.3 down to 2.0.
- Changed files: `pod_bias_petg/pla/petg_dry` (−116.5 mm³ each, top face now
  z 3.0, was 4.0), `wood_keystone` (+443 mm³, the 1.0 of notch it no longer
  cuts) and `assembly_preview` (+327, the sum of the two). The other 32 STLs
  have the same volume and bounding box as before.
- `cover_check.py` rerun: the keystone is still one valid solid; pod_bias
  touches it nowhere at 0 and ±20° in either filament (0.000 mm³) and turns
  ±23.6° as before; the groove and bolt still clear; no undercut.

**Checked in the design, and a correction to it.** These numbers in eye-back.md
hold up against the code:
- the boss stands only 1.0 above the 3.0 pad;
- `yf0` goes from 111.3 to 108.0;
- the band bolts' heads: a 5.5 x 3.0 cap head with 4.0 under it reaches
  y 108.51, and a countersunk head with its top 4.0 off the band reaches
  105.66 (`next-pass/centre_bolts.py`);
- the master's band bolts are M3 x 8, not M3 x 10, because the nut lane is
  inside the band's 4.0.

Its countersink edit (B7) is wrong. It cuts the cone 3.41 wide at 4.01, so a
nominal 6.0 head sinks 0.40 below 4.0 and an M3 x 8 stands **0.40 proud on
the forehead**. The corrected cone puts radius 3.0 at exactly `BOLT_UNDER`.
It is given in the hand-off, not here.

**Not done or not checked.**
- Pad caps without covers: on pod_bias a 4.3 cap now sits on 3.0 of pad, so
  the M3 x 12 would stand about 0.9 proud at the skin. Since 2026-11-28 that
  station has its own 5.3 cap (`pad_cap_centre`, section b).
- Arms already printed: file the Ø14 boss down 1.0 to the pad. The
  countersink that is left in the pad is harmless.
- How the saddle grips the pad, and the about 1° of twist the 17.4 notch
  allows (my estimate from the saddle's height, not modelled), wait for the
  master rebuild.
- With `CROWN_LUG` (False today) back on, the lug would rise through the
  saddle's closed notch top. That has not been looked at.

### Fixes, 2026-11-28

A check of the two jobs above found defects. What changed:

- **The short band now has its own plate1 cover.** The long band's plate1
  cover runs to θ 70.55, but on `band_v3_short` the elastic anchor starts at
  θ 68.15. The old cover got away with it because its short flange runs were
  cut off; the continuous top flange runs into the 28.5 mm anchor, 26.46 mm³
  each side. `wood_covers(False)` already ended plate1 at the anchor;
  `main()` just never exported it. It now exports every short-band cover
  that differs from the long band's: `wood_plate1_short_R/L` (4408.2 mm³).
  The keystone is shared. Its bolts lean 5.6° and 7.0°, its heads sit 0.27 to
  0.41 proud, the arms turn as on plate1 (pod_forehead 25.7 / over 45,
  arm_rim 38.8 / over 45) and nothing is undercut.
- **Each cover is now checked against its band** (`cover_check.py`).
  Overlap: keystone and plate1 0.000, plate2 0.005 / 0.012 on the long band;
  keystone 0.000 and plate1_short 0.013 / 0.019 on the short band. The last
  cover's end face lies exactly on the anchor's face (`end_s − END_BOSS_ARC`),
  so those few thousandths are the boolean at a shared face; there is no
  clearance there. That was so before these jobs too. Not changed.
- **Centre pad cap**, `pad_cap_centre`, 5.3: section b.
- The numbers in a, c, e and f were updated for the keystone's 7.0 floor,
  plate1's ridge and plate1's 5.9° bolt, and the groove's tool is T15 (e).

`v4_params.json` gains `PAD_CAP_CENTRE_T` only; no other key and no `covers`
list changed. Three STLs are new (`pad_cap_centre`, `wood_plate1_short_R/L`);
the other 37 have the same volume and bounding box as before the fixes.

## Built 2026-11-29: band covers E

Kai asked for the band covers to "not be just rectangles", "not be stepped",
and to have "cooler shapes". The pick was **E, "crown points"**: a rounded
crest over each arm's bolt, a 4 mm overhang with round corners at each end
that faces open band, and rounded edges. The design is
[`../../master/docs/cap-shapes.md`](../../master/docs/cap-shapes.md), "Band
covers, E", with its geometry in `master/caps_design.json` → `band_covers`.
The second agent's defects are in `master/docs/cap-shapes-check.md`. This
section is what was built, where it differs from the design, and why.

### Files

- `headband.py`: the dial `WOOD_SHAPE = "E"` and the cover E code
  (`cover_E_plan`, `_wood_cover_E` and their helpers). `""` builds the plain
  covers of 2026-11-27/28. **Checked: with `""` all seven cover STLs come out
  byte-identical to the old ones.**
- Backups: `docs/headband_before_cover_E.py`, and the seven old cover STLs in
  `stl/before_cover_E/`.
- Only the seven `stl/wood_*.stl` were rebuilt, by
  [`next-pass/regen_covers.py`](next-pass/regen_covers.py), which runs
  `wood_cover_parts()`, the cover part of `main()`. No other STL was written,
  and neither was `v4_params.json`: its new keys (below) arrive on the next
  full run. Its `covers` lists do not change, because `wood_covers()` still
  returns five items unless asked for the ends (`with_ends=True`), which keeps
  the master's `software/utilities/cap_shapes.py` working.
- New in `next-pass/`: `regen_covers.py`, `saddle_gap.py`,
  `covers_E_pictures.py` (writes `covers_E_2026-11-29.png`). `cover_check.py`
  is extended (below) and takes `--shape ""` and `--stl DIR`.

New constants, all exported on the next full run:

| constant | value | what |
|---|---|---|
| `WOOD_SHAPE` | `"E"` | `""` for the plain covers |
| `WOOD_OVERHANG` | 4.0 | outline past the plate's end, at the band face, at an arch end |
| `WOOD_END_R` | (4.0, 3.0) | the outline's top and bottom corners at an arch end |
| `WOOD_ROLL` | 3.0 | the face's round on the top, the ends and the corners |
| `WOOD_CREST` | (5.5, 10.0, 2.5, 5.0) | crest height, base half width, tip r, valley r |
| `WOOD_ANCHOR_GAP` | 0.3 | an anchor end stops this far short of the anchor, on the skin arc |
| `WOOD_CREST_ROLL` | 2.4 | the round on the crests (why below) |
| `WOOD_KERF_OPEN` | `"hi"` | the end the hood kerf runs out of, on every cover |
| `WOOD_KERF_STOP` | 3.5 | a stopped kerf's clearance to the outline |
| `WOOD_OPEN_END_R` | 1.6 | bottom corner of an arch end the kerf runs out of |
| `WOOD_ANCHOR_R` | 1.5 | the anchor end's top and bottom corners |
| `WOOD_FRONT_OVERHANG` | 4.0 | plate1's front end, toward the crown's saddle |

### How E is built

1. **Sweep.** Today's bar, swept `WOOD_OVERHANG` + 2 mm of arc further at an
   arch end. At the elastic anchor it ends `WOOD_ANCHOR_GAP` short on the skin
   arc. It is built 6.5 taller at the top for the crests, and 3 lower at the
   bottom so that the outline makes the bottom edge.
2. **Outline.** The bar is intersected with a prism along the milling axis d,
   whose section in (u, z) is the outline drawn as lines and arcs. It
   reproduces `caps_design.json` to 0.09 mm at most and 0.02 mm on average
   (the JSON is traced on a 0.05 grid), except at an open end's corner
   (below). One thing in the JSON is easy to miss. Its crests are a triangle
   rounded at all three corners, so the triangle's base corners are R2.5 too,
   and the R5 valleys meet those rounds, not the flank. Each crest therefore
   leaves the top line 17.0 wide, and near its foot it is about 0.5 narrower
   each side than a triangle rounded only at its tip (18.0) would be. It is
   built as the JSON has it.
3. **Rounds.** One fillet on the outer face's outline with the radius set
   edge by edge: R3 on the top, the ends and the top corners; R2.4 on the
   crests; R1.5 along the bottom. The radius runs linearly from R3 to R1.5
   round a stopped end's bottom corner, and from R3 to R2.4 along each
   valley. On the channel side, every outline edge of the top flange's inner
   face gets R1.5, as today's profile did.
4. **Anchor end.** This is today's radial end face, 0.3 off the anchor on the
   skin arc. Its top and bottom corners are rounded R1.5 in the end face's
   own plane.
5. **Everything else.** The channel, the lead groove and the kerf run 2° past
   the new ends, so the band runs on under each overhang. The tuck rebate's
   inner wall stays 4.0 inside the plate's end, and the rebate now runs out to
   the new end. The notches and bolts are unchanged. End runs are measured to
   the new ends.

### Where it differs from the design, and why

- **The crests take R2.4, not R3.** A round of radius r cannot run along a
  convex edge whose own radius is under r. The crest's tip and its base
  rounds are R2.5, so the most a fillet takes there is just under 2.5. The
  design's face formula (drop by distance in from the outline) is not a
  fillet there, and no CAD fillet reproduces it. **Measured as built: R2.40
  to 2.45 at the tips.**
- **A stopped end's bottom corner runs from R3 to R1.5** across its arc. The
  design takes the larger drop of an R3 roll and an R1.5 roll, which leaves a
  crease and a pinch where the arc meets the bottom.
- **The flange's inside edges are rounded R1.5.** The design says nothing
  about the channel side. Today's profile rounded them, and they sit in hair.
- **The kerf is open at one end of every cover** (the design stopped it at
  every arch end). See "The kerf" below.
- **plate1's front end run goes.** The design keeps the 3.1 of roof under the
  band between the front end and pod_forehead's notch. With it,
  **the PLA pod_forehead at +20° hit it: 1.26 mm³ (1.29 on plate1_short),
  from 15° up**. The PETG arm cleared it. The design had reasoned, not run,
  that the arms stay inside the walls. The rule in the code is this: where a
  notch already runs past the plate's end, the overhang adds no roof under
  the band, so the notch runs out through the new end as it did through the
  old one. It applies only to plate1's and plate1_short's front ends. plate1's
  back end run (5.25) and the others stay.
- **The anchor end's corners are rounded R1.5.** This is defect 2 of the
  check, where the design left them square.
- **The stock is a little deeper along d**: 16.4 / 14.9 / 12.6 / 14.4
  (keystone, plate1, plate2, plate1_short), against 15.3 / 14.3 / 12.3 / 13.8
  today. The design said "unchanged", but the overhangs carry the curved face
  further round. It is 25.3 tall, against 20.4 today.

### The kerf

It runs out through each cover's back end (`WOOD_KERF_OPEN = "hi"`, the end
with the larger θ) and stops at the front end.

- **plate2 and plate1_short**: the back end is the elastic anchor's radial
  face, with no overhang and no round corner to cut, so the kerf leaves it as
  it does today. The anchor is only 3.8 out from the skin line and the kerf is
  10.3 to 12.3 out, so the anchor does not cover its mouth. That is geometry;
  it was not tried with the webbing on.
- **plate1**: in the crown, the front end faces the saddle's lobe a few mm
  away (below), with no room to feed a cord. Its roof there is also thinned
  by pod_forehead's notch. The back end faces open band (arch 2) on both
  bands.
- **keystone**: in the crown the saddle replaces it, so only the plain band
  matters, and its two ends are alike. Opening the back (+x, the wearer's
  right) end keeps one rule for all four covers. This is a free choice; flip
  `WOOD_KERF_OPEN` to change every cover.
- **The open arch end** (plate1, keystone) has its bottom corner at R1.6, not
  R3. The kerf is z −6.7 to −5.7, and an R3 corner reaches up to z −5.7, so
  the kerf would come out through the corner's curve, with its top edge
  exactly on the line where the corner meets the end wall. At R1.6 the corner
  stops 0.4 under the kerf, and the kerf leaves through the flat end wall,
  square to it. The round on that end runs from R1.5 at the foot to R3 at the
  top corner. This is the one place the outline is off the JSON by more than
  0.09: 0.55, at that corner.
- **The stopped end** ends in the T5's own round, 5.6 inside the outline (the
  round keeps `WOOD_KERF_STOP` = 3.5 clear of the outline, the straight
  bottom edge not counted). The JSON's raster puts it at 5.3.

### plate1's gap to the saddle lobe

**Measured: 4.58 mm** (plate1_L 4.59; plate1_short R and L 4.62), with
[`next-pass/saddle_gap.py`](next-pass/saddle_gap.py). The saddle is
`fusion_master.py`'s own `saddle_body()`, replayed headless as
`software/utilities/cap_shapes.py` does it (read only), with the cover's STL in the same
band frame. The script finds the saddle's surface with its inside test on a
0.25 mm grid, then on 0.05 and 0.01 mm grids round the nearest candidates,
against the cover's triangles sampled every 0.03 and then 0.01 mm. So the figure is a true
3D least distance, good to about 0.01 mm. The nearest points are the front
end's corner under the top flange (z 9.3, the tuck rebate's top, x 49.7) and
the inner edge of the lobe's end face (x 47.5, z 9.3). It takes 25 s.

The same script gives **today's plate1 8.51 mm**, against the design's 6.46
(point sets) and 6.08 (plane estimate). The design modelled today's radial
end as a wall along d at its outer-face position, which puts it about 2 mm
too close at the band face. Its E figures (4.51 and 3.29) used an end that
really is along d, but coarse point sets and an end-face plane the lobe does
not fully have. **4.58 is over the 3.0 asked, so plate1's front overhang
stays 4.0.** `WOOD_FRONT_OVERHANG` is kept as a dial in case the saddle moves:
rerun `saddle_gap.py` after any change to either part.

### Checks, today against E

All measured by `cover_check.py` (today's run: `--shape "" --stl
../../stl/before_cover_E`), `saddle_gap.py` and the probes named.

Four figures in a cell are keystone / plate1 / plate2 / plate1_short.

| check | today | E |
|---|---|---|
| one valid solid each | yes | yes |
| volume, mm³ | 6658 / 4836 / 3390 / 4414 | 7759 / 6405 / 4226 / 5438 |
| stock along d; height | 15.3 / 14.3 / 12.3 / 13.8; 20.4 | 16.4 / 14.9 / 12.6 / 14.4; 25.3 |
| bolt shank in the wood | 0.0000 mm³ | 0.0000 mm³ |
| head rim (+ proud) | −0.20 to −0.14; +0.29 to +0.40; −0.15 to −0.12; +0.27 to +0.41 | the same |
| wood under the countersink | 3.80; 2.93, 2.92; 2.80; 2.92, 2.93 | the same |
| overlap with its own band, mm³ | 0; 0; 0.005, 0.012; 0.013, 0.019 | 0 everywhere |
| least gap to the elastic anchor (BRepExtrema) | 0.000 (plate2, plate1_short) | 0.258, 0.253 (0.3 on the skin arc) |
| arms at 0 and ±20°, PETG and PLA, overlap | 0.000 | 0.000 (1.26 / 1.29 for PLA pod_forehead before plate1's front end run went) |
| arm turn before contact, PETG: pod_bias, pod_forehead, arm_rim, arm_mastoid | 23.6/23.6, 25.8/>45, 38.8/>45, 23.4/>45 (run of 2026-11-27) | 23.6/23.6, 29.4/>45, **38.8/24.8**, 23.4/>45; on plate1_short 29.2/>45, 38.8/>45 |
| arm and bolt in the lead groove | 0.000 | 0.000 |
| wood behind the groove, least | 2.31 / 1.64 / 1.86 / 1.66 | the same |
| wood behind the kerf, least | 2.08 / 1.45 / 1.66 / 1.46 | the same |
| flute the groove's 2.0 cutter needs | 9.15 / 9.69 / 9.49 / 9.65 | 9.14 / 9.88 / 9.50 / 9.85 |
| undercut along d (points hidden both ways) | 0 | 0 |
| reach past the plate's end at the band face, lo / hi | 2.82/2.95, 2.02/1.95, 1.02/1.11, 1.87/1.84 | 4.00/4.02, 4.00/4.02, 4.05/0.83, 4.00/1.56 (hi: the anchor) |
| top over the band's top edge | 3.20 | 8.10 |
| outline along d against the design's | (rectangles) | 0.09 max, 0.03 mean; 0.55 at the open end's R1.6 corner (keystone, plate1) |
| tips under 2.5 across, mm² (of it at the kerf's mouth) | 2.58 / 1.69 (1.09) / 1.06 (0.60) / 1.71 (1.09) | 0.03 / 0.07 / 0.17 (0.15) / 0.46 (0.40) |
| inside corners under R1.6, mm² (of it at the kerf's mouth) | 1.16 (1.16) / 0.74 (0.74) / 0.31 (0.31) / 0.73 (0.73) | 0.06 / 0.10 / 0.20 (0.18) / 0.48 (0.38) |
| least angle, outline across the channel ceiling, groove floor or kerf (45° asked) | 90° | 70.5° (an R3 bottom corner across the kerf's lip) |
| hood kerf | open both ends; 50.8 / 53.5 / 33.8 / 49.2 long | stopped at the front 5.6 short of the end, open at the back; 48.8 / 52.9 / 31.1 / 45.9 |
| rounds, read back from the face | R1.5 on the long edges, square ends | R3.00 top, R2.40 to 2.45 crest tips, R1.50 bottom, R1.50 inside |
| plate1's gap to the saddle lobe (`saddle_gap.py`) | 8.51 | 4.58 |

`arm_rim` on plate1 now meets plate1's back overhang at −24.8°, where today
it turned past 45°. It is still clear at ±20° in both filaments. Its notch
does not run past the plate's end, so the rule above keeps that roof.

### Judged, not measured

- The look. That the crests read as a crown's points and the overhangs as
  part of the band.
- The crests' strength: short grain if the grain runs along the band, 4.9
  tall on a base 17 wide, with an R2.5 tip. Judged sound, as in the design,
  and the same goes for hair catching on them.
- That fabric tucks under the overhang and into the rebate. Not tried.
- That a spline cord can be fed from the open end and stopped at the other.
  Not tried.
- The silhouette check flags 0.15 mm² (plate2) and 0.40 mm² (plate1_short)
  of "tips under 2.5 across" at the anchor end. They sit at the kerf's mouth,
  not at the corners. An open kerf leaving a radial face that leans 9° to 14°
  off d nicks the silhouette by 0.25 to 0.45 mm. Today's covers have the same
  nick at all eight ends.
- Milling. The variable fillets are judged a ball-end 3D finish like the rest
  of the face, and the outline a T1 profile along d with the crests in the
  same pass (undercut check: none). The outline's only inside corners are
  the R5 valleys, well over the 1/8 in cutter's R1.6.

### Not done

- ~~**Fusion.** `EEG Headband v1` still holds the old covers. Re-importing the
  seven covers with the other pending parts (`handoff.md`) needs Kai's word to
  save.~~ Superseded 2026-12-01: the covers were re-imported as shape A, not E,
  and saved on Kai's word.
- ~~`v4_params.json` has the new keys only after the next full `main()` run.~~ Done by the full
  `main()` run of 2026-12-01 (it now has `WOOD_SHAPE` "A" and `WOOD_ARC_*`).
- `fabric_arch1/2.svg` were not redrawn. Each arch now shows 8 mm less, and
  the fabric tucks 4 mm further under at each end.
- `ear_dock.py` builds a stub cover at the anchor end for a clash check. It
  now gets an E stub 0.3 shorter; not rerun.
- The hub covers (option A) are the master's, and were not touched.

## Built 2026-12-01: sewing holes in the arms

Kai, 2026-12-01 (line 5 of [`../../master/docs/kai-dictated-2026-12-01.md`](../../master/docs/kai-dictated-2026-12-01.md)):
"make it easy for me to cover the electrode arms up with something in the future like fabric, or
just like add the holes that are needed". Built as small stitching holes in each arm's rigid parts,
so a fabric sleeve can be sewn or laced on later. It suits the sock of 3c, option A: its mouth is
sewn to the clamp plate, and the rib holes hold it along the arm. Nothing touches the springs.

### Files

- `headband.py`: `ARM_SEW_HOLES` and its four constants, `sew_hole_plan()`, `sew_holes()` (called
  at the end of `build_arm`), and a "sewing holes" block in `main()`'s report.
  **`ARM_SEW_HOLES = False` rebuilds today's arms exactly. Checked: run with `False`, all 40 STLs
  and `v4_params.json` came out byte-identical to the ones on disk before the change.**
- Backups: `docs/headband_before_sew_holes.py`, and the 21 arm STLs plus `assembly_preview.stl` in
  `stl/before_sew_holes/`.
- New in `next-pass/`: `sew_holes_check.py` (the checks below; it writes
  `arm_sew_holes_2026-12-01.json`) and `arm_sew_holes_picture.py`, which draws
  [`arm_sew_holes_2026-12-01.png`](next-pass/arm_sew_holes_2026-12-01.png) from that JSON and the STLs.
- **STLs changed: the 21 arms** (`pod_forehead`, `arm_rim`, `arm_mastoid` R and L, and `pod_bias`, in
  `_petg`, `_pla` and `_petg_dry`) **and `assembly_preview`**, which carries the `_pla` arms. The other
  18 STLs and `v4_params.json` came out byte-identical. The new constants are not in
  `v4_params.json`: the Fusion port builds no v4 arms (the document's arms are meshes placed by
  `next-pass/placed_for_fusion.py`).
- ~~**The arm plates are stale**: `print/v4_arms_dry_pla_a1` and `print/v4_arms_dry_petg_a1` were sliced
  from the arms without holes. They were not re-sliced here.~~ Both were re-sliced from the holed arms
  the same day: `v4_arms_dry_petg_a1` 1 h 35 m 9 s and `v4_arms_dry_pla_a1` 1 h 22 m 11 s. The
  hole-less ones are in `print/superseded/*.NO-SEW-HOLES.*`.

| constant | value | what |
|---|---|---|
| `ARM_SEW_HOLES` | `True` | `False` for the arms of 2026-12-01 without holes |
| `ARM_SEW_D` | 1.4 (**2.0 since 2026-12-10**, below) | drawn. This printer makes holes about 0.2 small (the snap coupon: 4.2 / 4.5 / 4.8 drawn, 4.03 / 4.26 / 4.63 measured), so about 1.2, which a sewing needle with doubled thread wants |
| `ARM_SEW_EDGE` | 1.2 (**1.0 since 2026-12-10**) | plastic kept round every hole, at the full 3.0 thickness, to any edge, step or other hole: three 0.4 perimeters |
| `ARM_SEW_PAD_V` | 4.0 | the clamp plate's pair, either side of the lash hole |
| `ARM_SEW_PITCH` | 8.0 | the rib's stations, centred on the rib |

### Where they go

- **Clamp plate, every arm: one pair** on the lash hole's own line (s = 10.8), 4.0 either side of
  it, 2.3 below the band's bottom edge. With the lash hole they make a row of three. The sleeve's
  mouth is stitched through them: down one hole, up the other.
- **Rib: a pair per station**, near the rib's two long edges, where the rib is long enough to keep
  1.2 of plastic to the bend zone and to the spring root. That needs 3.8 of rib, so a 3.0 rib gets
  none. Stations are 8.0 apart, centred on the rib.
- **Tip: none.** The dome is r8.35 and the land r7.0, so with the electrode at the slot's far end the
  dome covers the whole land. All the plastic past the slot carries the dome at some slot position,
  so a hole anywhere there would be under the electrode, and the paddle's land must not change. The
  sock of 3c closes over the land's round end like a finger cot, so it needs no anchor there.

| arm | `_petg` (rib) | `_pla` (rib) | `_petg_dry` (rib) |
|---|---|---|---|
| `pod_forehead` | 2 + 2 (6.0) | 2 + 0 (3.0) | 2 + 2 (9.0) |
| `arm_rim` | 2 + 2 (11.3) | 2 + 2 (6.5) | 2 + 4 (15.3) |
| `arm_mastoid` | 2 + 6 (26.0) | 2 + 6 (21.0) | 2 + 8 (30.2) |
| `pod_bias` | 2 + 0 (3.0) | 2 + 0 (3.0) | 2 + 2 (5.5) |

Clamp plate + rib, with the rib's length. The rib changes with the set because `spring_plan` takes the
spring's change of length out of the rib.

### How it is built

1. `sew_hole_plan` lists the candidates in the arm's flat frame. A rib hole sits 1.9 (r + 1.2) inside
   the raised rib's edge, less 0.3 more, because the rib's outline is straight between the centreline's
   vertices and so runs up to about 0.2 narrower than `halfw` interpolated. Without that 0.3, 21 rib
   candidates grazed the edge and the test in step 2 dropped them.
2. `sew_holes` cuts a candidate only where a disc of r 1.9 is solid plastic through z 0.05 to 2.95.
   That one test keeps every hole out of the springs (0.8), the bend zones (1.6), the land (0.8) and
   the 0.8 wings beside the rib. Every candidate passed: none left out.
3. **The holes are cut after `soften()`.** A hole's seam is a short vertical edge that the plan-corner
   pick would take, and adding edges to that set can change which fillets OCC accepts. Cut after, the
   fillets are the same: the fillet report is identical with and without the holes.
4. `arm_rim` `_petg` is the invalid solid of 2026-12-01. `sew_holes` runs `.fix()` on it before the
   cut, as `main()` does when the holes are off.

### Checks

All by `next-pass/sew_holes_check.py`, `cover_check.py` and two `main()` runs (one with `False` into a
scratch folder, one with `True` into `stl/`; about 70 s each).

| check | result |
|---|---|
| `False` against the STLs on disk before | all 40 STLs and `v4_params.json` byte-identical |
| `True`: what changed | the 21 arm STLs and `assembly_preview` only |
| arm STLs, unpaired edges (exact vertex keys) | 0 on all 21, before and after |
| edges shared by more than two triangles | 0, except `arm_rim_R/L_petg`: 1, before and after (the known one) |
| `spring_force` (slot back / nominal / forward, as printed) and `slot_travel`, 12 arm-and-material pairs | identical, largest difference 0.0 |
| volume the holes took | exactly n × 4.618 mm³ (a Ø1.4 hole through 3.0) on every arm and set; the reverse boolean (with holes less without) is 0 on all but `arm_rim_petg`, whose invalid solid it cannot take |
| least plastic round a hole (largest solid disc, less r) | 1.33 (`pod_forehead_petg_dry`, a rib hole); clamp-plate holes 1.61 to 1.71 |
| least gap, along the centreline, to a bend zone / a spring root | 1.50 (every clamp-plate hole) / 1.78 (`arm_mastoid_pla`) |
| least gap to the 16.7 dome at its nearest slot position | 4.75 (`pod_bias_petg_dry`, a rib hole); the next least 7.86 |
| `cover_check.py`: arms at 0 and ±20° against the covers, turn limits, groove | output identical to the run before the change: overlaps 0.000, limits the same |

`spring_force` is beam theory on the spring alone, so it would not see a hole anyway. What says the
springs did not change is the volume check: the arm with holes is the arm without them, less exactly
the hole cylinders, and every hole stands in 3.0 plastic.

### Judged, not measured

- That 1.2 printed takes a needle with doubled thread and that 1.2 of plastic is enough for a
  stitch pulled snug. If a hole prints closed, a needle opens it.
- The holes take some of the section. By section over moment (load at the electrode, the rib's 0.8
  wings ignored), each rib station with its holes keeps 1.9 to 3.3 times the bending strength of the
  arm's own bend zone and 6.2 to 11.6 times the spring root's; the clamp plate's row keeps about 2.6
  times the bend zone's. So the holes make no new weakest place. Beam arithmetic, not modelled.
- **The clamp-plate pair and the arm's turn.** The pair clears the band's bottom edge until the arm
  turns about 16.6°; at 20° one hole's edge sits 0.42 behind the band, so a stitch round it would be
  pinched between the pad and the band. Sew with the arm off the band, and run the thread from the
  hole down the arm, not up under the pad.
- The sleeve itself (fabric, pattern, the dome's and the snap's windows) is 3c, option A, and is not
  made or tried. Form the bend zones before the sleeve goes on.

## Built 2026-12-10: bigger sewing holes

Kai, 2026-12-10: "on the pet G arms, can you make the holes bigger? Because I don't think I could fit a
sewing needle through there." The holes of 2026-12-01 (above) were Ø1.4 drawn, about 1.2 printed.

**Now `ARM_SEW_D` = 2.0 drawn (about 1.8 printed, by the same 0.2 shrink as the snap coupon) and
`ARM_SEW_EDGE` = 1.0** (was 1.4 and 1.2). The holes stay where they were (clamp plate pair, rib pairs),
never in a spring, bend zone or land: the same solid-disc test, now r 2.0 (1.0 + 1.0) where it was r 1.9.

### How the size was picked

The aim was 2.2 drawn (about 2.0 printed), with the rule: keep 2.2 with the 1.2 edge if no arm loses a hole
it has today; else drop the edge to 1.0 (not lower); if arms still lose holes, 2.0 drawn with the 1.0 edge.
Every arm in every set, counted by `SEW_REPORT` (clamp plate / rib; no candidate was ever skipped by the
solid test, the losses are all in the plan, where a rib too narrow for a pair takes one centre hole):

| arm | set | 1.4 / 1.2 (was) | 2.2 / 1.2 | 2.2 / 1.0 | **2.0 / 1.0 (built)** |
|---|---|---|---|---|---|
| `pod_forehead` | `_petg` | 2 / 2 | 2 / 1 | 2 / 2 | **2 / 2** |
| `pod_forehead` | `_pla` | 2 / 0 | 2 / 0 | 2 / 0 | **2 / 0** |
| `pod_forehead` | `_petg_dry` | 2 / 2 | 2 / 1 | 2 / 1 | **2 / 1** |
| `arm_rim` | all three | 2 / 2, 2 / 2, 2 / 4 | same | same | **same** |
| `arm_infraorbital` | all three | 2 / 24 | 2 / 23 | 2 / 23 | **2 / 23** |
| `pod_bias` | all three | 2 / 0 | 2 / 0 | 2 / 0 | **2 / 0** |
| `arm_mastoid` | `_petg` / `_pla` | 2 / 6, 2 / 4 | same | same | **same** |
| `arm_mastoid` | `_petg_dry` | 2 / 8 | 2 / 5 | 2 / 8 | **2 / 8** |

2.2 / 1.2 lost holes on three arms, so the edge went to 1.0; 2.2 / 1.0 still lost two, and 2.0 / 1.0 loses
the same two, so by the rule it is **2.0 / 1.0**. What is lost, each a pair that becomes one centre hole:

- **`pod_forehead_{R,L}_petg_dry`** (the PETG plate): the one rib station's 2 rib holes
  become 1. The arm is 9.9 mm wide there, which leaves the pair 1.45 off the centreline where it needs
  1.5 (`_rib_sew`: r + edge / 2). The arm has 3 holes where it had 4 (the clamp pair plus one on the
  rib's centreline).
- **`arm_infraorbital_{R,L}`, every set**: the one station on the tip-end rib (the short one, s 127.5 to
  138.2), where the arm is 9.8 mm wide: the pair would sit 1.38 off the centreline, needs 1.5, and becomes
  one hole. 25 holes where it had 26.

Nothing else moved. 2.2 / 1.0 would have given the same counts with a bigger hole; the rule asked for 2.0.

### Files

- `headband.py`: the two constants, with a pointer here. Before: `superseded/headband_before_sew_2mm.py`.
- **STLs changed: the 27 arms** (`pod_forehead`, `arm_rim`, `arm_infraorbital`, `arm_mastoid` R and L,
  and `pod_bias`, in `_petg`, `_pla` and `_petg_dry`) **and `assembly_preview`**. The other 18 STLs and
  `v4_params.json` came out byte-identical. The old ones are in `stl/superseded/before_sew_2mm_2026-12-10/`.
- `stl/placed_for_fusion/`: rebuilt by `next-pass/placed_for_fusion.py petg_dry` (the seven arms, the
  under-eye pair and `assembly_v4`; `band_v4_long_display` byte-identical) and
  `next-pass/formed_arm.py arm_infraorbital --mesh` (the two `_formed` meshes). Old ones in
  `stl/placed_for_fusion/superseded/before_sew_2mm_2026-12-10/`. **In Fusion since 2026-12-11, unsaved on `EEG Headband v1` v13:** ten components swapped in place with `next-pass/fusion_reimport.py` (`pod_forehead_{R,L}`, `pod_bias`, `arm_rim_{R,L}`, `arm_mastoid_{R,L}`, `arm_infraorbital_{R,L}`, `assembly_v4`), every box 0.0000 off its file, timeline still 153 items, nothing unhealthy, visibility as before. The `_formed` pair is not in the document and never was, so it was left out. Kai said "Yes, save both" (2026-12-11, 02:24); the headband save was sent at 02:25:01, Fusion logged only "Workflow start: save", and seconds later he said "Stop. Just make changes to the master. You don't need to." Read as: leave the headband document alone and work in the master only. So nothing was saved or re-linked: `EEG Headband v1` is still v13 with the re-import unsaved in the open document, and the master (v23) links v13. Do not save the headband or move the link unless he asks again.
- `under_eye_arms.py` still reports 148.9 mm, the electrode at (33, 87.7, −22), 0.80 N.

### Plates, re-sliced the same day

Same profiles as before (`a1_process_arms_nobrim`, `petg`, Textured PEI, flow 13, no brim, no support,
no ironing). Every part's first layer is at z 0.2 over its whole footprint. The `_bbs` file is the one to print.

| plate | was | now |
|---|---|---|
| `v4_arms_dry_petg_a1_bbs.gcode.3mf` (six `_petg_dry` arms, `pod_bias_petg`, 2 clips) | 1 h 22 m 27 s, 18.70 g | **1 h 22 m 15 s, 18.52 g** |
| `v4_undereye_pair_petg_a1_bbs.gcode.3mf` (the two under-eye arms) | 50 m 10 s, 10.67 g | **50 m 44 s, 10.60 g** |
| `v4_undereye_bias_petg_a1_bbs.gcode.3mf` (the pair and `pod_bias_petg`) | 54 m 48 s, 11.90 g | **55 m 22 s, 11.81 g** |
| `v4_arms_dry_undereye_petg_a1_bbs.gcode.3mf` (the full set plus the pair) | 2 h 5 m 7 s, 29.27 g | **2 h 5 m 43 s, 29.01 g** |

The old plates are in `print/superseded/*.PRE-SEW-2MM.*`. `v4_arms_dry_pla_a1` (the `_petg` arms in PLA)
was not re-sliced: it was already stale, from 2026-12-04.

## Built 2026-12-01: band covers A, the hub covers' style

Kai, 2026-12-01 (line 4 of [`../../master/docs/kai-dictated-2026-12-01.md`](../../master/docs/kai-dictated-2026-12-01.md)):
"I really like the new hub covers. If you could do that, something more like that, but for the other
caps along the band". He said it looking at the master in Fusion, where the band covers were still the
old plain rectangles (the headband's Fusion document was then the old version 8), so he had not seen E.

The hub covers are shape A, the corona arc (master README, "Shape A, the corona arc (2026-11-29)";
`master/docs/cap-shapes.md`, "As built"). Their language, read as a band cover: one face, every outer
edge rolled, an outline made only of arcs and straight lines with R4 corners, no points and no steps.
**Built as `WOOD_SHAPE = "A"`, now the default.** E and `""` still build, byte for byte. Later the same
day every cover was made 2 mm taller: "Built 2026-12-01: taller band covers", below.

![band covers A](next-pass/covers_A_2026-12-01.png)

### What A is

- **E's ends, corners and everything under them, unchanged**: the 4.0 overhang at an arch end with
  corners R4 top and R3 bottom (R1.6 at the open arch end's bottom), the elastic-anchor end 0.3 off the
  anchor with its R1.5 corners, the channel, notches, lead groove, kerf, tuck rebate and bolts.
- **The crests go. The top is one convex arc**, R 90 (`WOOD_ARC_R`) on every cover, tangent to E's
  own R4 top corner circles. Between two arch ends it peaks midway between them.
- **At an elastic-anchor end** (plate2, plate1_short) the arc comes down through a hollow of R6
  (`WOOD_ARC_HOLLOW`) onto the flange's top line, z 11.7, which then runs level for
  `WOOD_ARC_SHOULDER` = 4.0 before the anchor's end face (measured at the flange's inner face, where the
  radial face is furthest from the outline's end). The arc is laid out as if a corner stood, mirrored,
  where the shoulder starts.
- The face is the swept surface E has, rolled R3 on the top and the ends and R1.5 along the bottom,
  R1.5 on the flange's inside edges. It is flat across and clear of everything but the countersinks
  and, low down, the kerf, so it is ready for an engraving. No engraving is cut: that is proposed as a
  depth map first, separately.

| cover | rise of the arc over z 11.7 | peak | arc from u to u | then |
|---|---|---|---|---|
| keystone | 3.19 | z 14.89 at u 0.00 (its bolt) | −24.29 to 24.29 | R4 corners both ends |
| plate1 | 3.80 | z 15.50 at u −18.03 (between its bolts) | −44.47 to 8.41 | R4 corners both ends |
| plate2 | 1.11 | z 12.81 at u 3.62 | −10.79 to 17.26 | hollow to u 18.17, level to the anchor end |
| plate1_short | 2.55 | z 14.25 at u −20.92 | −42.67 to −0.32 | hollow to u 1.05, level to the anchor end |

**Why one radius, and why 90.** With the eye's centre at band z 8.0 (`software/utilities/cap_shapes.py`'s `Eye()`),
hub A's outline tops out at native x 7.5, which is band z 15.5. R 90 puts plate1's peak at z 15.50, so
from the front of the crown plate1's crown lines up with the hub covers' top corners
(the first row of the picture). One radius makes the four tops pieces of one circle, so the rise
follows each cover's length. The other rule, the same rise on every cover, was drawn too (3.8 each):
plate2 became a dome of R 31 with a ledge beside the anchor. Not built. Both are judgements of the look.

**Why the anchor end is level.** The first try peaked plate2 and plate1_short at the anchor's face,
so the anchor end could stay E's cap. That put 3.8 mm of wood over E's top right beside the anchor,
where `ear_dock.py`'s front finger sits (from z 11.9 up, 1.4 thick on the anchor's front face). An R4
corner at the anchor end instead would have cut the top flange at the end face down to z 10.4 to 10.7,
leaving 0.8 to 1.4 of wood over the tuck rebate. So the top comes back to 11.7 before the anchor, and the
anchor end is E's to the last digit.

**Why the ends stay straight.** A gently arced end (the hub's outer arc) inside E's footprint would cost
overhang at the band's edges, and an end leaning out at the top (the hub's radii) would bring plate1's
front corner nearer the saddle's lobe. Kept straight, every check at the ends comes out as E's.

### Files

- `headband.py`: `WOOD_SHAPE = "A"`, `WOOD_ARC_R`, `WOOD_ARC_SHOULDER`, `WOOD_ARC_HOLLOW`;
  `_arc_rise()` and `_cover_outline_A()`. `cover_E_plan()` draws A's outline when the shape is A and
  now also returns `z_peak`; `_wood_cover_E()` builds both E and A (the bar's height comes from
  `z_peak`, and the hollow is rolled R3). The three constants are added to `main()`'s
  `v4_params.json` keys. **Checked: with `"E"` the seven cover STLs come out byte-identical to the E
  covers (now in `stl/before_cover_A/`), and with `""` byte-identical to `stl/before_cover_E/`.**
- Backups: `docs/headband_before_cover_A.py`; the seven E cover STLs in `stl/before_cover_A/`.
- **STLs changed: only the seven `stl/wood_*.stl`**, rebuilt by
  [`next-pass/regen_covers.py`](next-pass/regen_covers.py). The other 33 STLs and `v4_params.json`
  came out byte-identical (hashes before and after). Full `main()` was not run in this step, so
  `assembly_preview.stl` still carried the E covers and `v4_params.json` lacked the three new keys;
  nothing else would change in it. A full run later the same day brought both up to date (the old two
  are in `stl/before_full_run_2026-12-01/`).
- New in `next-pass/`: [`covers_A_pictures.py`](next-pass/covers_A_pictures.py) (gaze venv, 80 s;
  writes `covers_A_2026-12-01.png`) and [`covers_A_footprint.py`](next-pass/covers_A_footprint.py)
  (gaze venv, about 4 min; footprint, ear-dock zone, crown clearances). Both import
  `master/tools/cap_shapes.py` read only for the crown's parts and hub cover A.
  [`cover_check.py`](next-pass/cover_check.py) now checks A's outline against its own plan and reads back
  the arc and rounds (`--shape E --stl ../../stl/before_cover_A` checks E as it was).
  `covers_E_pictures.py` reads `stl/` as "after", so rerun now it would draw A under E's labels.

| constant | value | what |
|---|---|---|
| `WOOD_SHAPE` | `"A"` | `"E"` for crown points, `""` for the plain covers |
| `WOOD_ARC_R` | 90.0 | the top's arc, every cover |
| `WOOD_ARC_SHOULDER` | 4.0 | level run at the flange's top before an elastic-anchor end |
| `WOOD_ARC_HOLLOW` | 6.0 | the hollow where the arc comes down onto that run |

### Checks, E against A

`cover_check.py --shape A` (run on the scratch build, which is byte-identical to `stl/`),
`saddle_gap.py` on both sets, `covers_A_footprint.py`, and the probes named. Four figures in a cell are
keystone / plate1 / plate2 / plate1_short.

| check | E | A |
|---|---|---|
| one valid solid each | yes | yes |
| volume, mm³ | 7759 / 6405 / 4226 / 5438 | 8485 / 7018 / 4025 / 5382 |
| stock along d; height | 16.43 / 14.91 / 12.60 / 14.42; 25.27 | the same along d; 23.59 / 24.19 / 21.51 / 22.94 |
| bolt shank in the wood | 0.0000 mm³ | 0.0000 mm³ |
| head rim (+ proud); wood under the cone | as E's table above | the same: −0.20 to −0.14; +0.29 to +0.40; −0.15 to −0.12; +0.27 to +0.41; 3.80 / 2.93, 2.92 / 2.80 / 2.92, 2.93 |
| overlap with its own band | 0 | 0.000 everywhere |
| least gap to the elastic anchor (BRepExtrema) | 0.258, 0.253 | 0.258, 0.253 |
| arms at 0 and ±20°, PETG and PLA, overlap | 0.000 | 0.000 |
| arm turn before contact, PETG: pod_bias, pod_forehead, arm_rim, arm_mastoid; on plate1_short | 23.6/23.6, 29.4/>45, 38.8/24.8, 23.4/>45; 29.2/>45, 38.8/>45 | the same |
| arm and bolt in the lead groove | 0.000 | 0.000 |
| wood behind the groove / the kerf, least | 2.31 / 1.64 / 1.86 / 1.66; 2.08 / 1.45 / 1.66 / 1.46 | the same |
| flute the groove's 2.0 cutter needs | 9.14 / 9.88 / 9.50 / 9.85 | the same |
| undercut along d (points hidden both ways) | 0 | 0 (0.59 to 0.95 million points a cover) |
| hood kerf | stopped 5.60 short at the front, open at the back; 48.8 / 52.9 / 31.1 / 45.9 | the same: 48.81 / 52.91 / 31.10 / 45.92 |
| reach past the plate's end at the band face, lo / hi | 4.00/4.02, 4.00/4.02, 4.05/0.83, 4.00/1.56 | the same |
| top over the band's top edge | 8.10 (crest tips) | 6.40 / 7.00 / 4.35 / 5.75 |
| outline along d against its reference | 0.09 max against the design | against its own plan: 0.057 / 0.061 / 0.061 / 0.064 max, 0.019 to 0.022 mean, 95th percentile 0.030 to 0.033 |
| tips under 2.5 across, mm² (of it at the kerf's mouth) | 0.03 / 0.07 / 0.17 (0.15) / 0.46 (0.40) | 0.043 / 0.050 / 0.180 (0.150) / 0.450 (0.408); reach 0.05 / 0.05 / 0.18 / 0.36 |
| inside corners under R1.6, mm² (of it at the kerf's mouth) | 0.06 / 0.10 / 0.20 (0.18) / 0.48 (0.38) | 0.108 / 0.100 / 0.213 (0.178) / 0.450 (0.375) |
| rounds, read back | R3.00 top, R2.40 to 2.45 crests, R1.50 bottom, R1.50 inside | R3.00 / 3.00 at the arc's peak, R1.50 bottom, R1.50 inside, on all four |
| arc as built (from the plan) | | R 90.00 on all four; hollow R 6.00 |
| plate1's gap to the saddle lobe (`saddle_gap.py`, today's saddle) | 4.581 / 4.592 (L) / 4.622 / 4.624 (L) | 4.582 / 4.592 / 4.622 / 4.624 |

The saddle changed in the master today; the gap did not, because its nearest point is still the front
end's corner under the top flange (z 9.3, the tuck rebate's top), which A shares with E.

**The inside-corner and tip flags are raster noise, not corners.** Away from the kerf's mouth they
are 1 to 3 pixel blobs (largest 0.0075 mm², three 0.05 pixels) strung along the top arc, the grid's
staircase on a sloping edge; E's 0.06 to 0.10 are the same on its flanks. A's only real inside corner is
the R6 hollow, over the 1/8 in cutter's R1.6. The kerf's-mouth figures are E's nick (next section up).

### Footprint: where A reaches past E

`covers_A_footprint.py`: each outline seen along d on one 0.05 grid for A, E and the plain cover.

| cover | A outside E | most it reaches | within 6 mm of the lo / hi end | below z 11.6 |
|---|---|---|---|---|
| keystone | 70.5 mm² | 2.81 | 0.97 / 0.93 mm², reaching 0.70 / 0.65 | 0.06 mm², reaching 0.05 |
| plate1 | 72.2 | 3.80 | 1.05 / 1.03, reaching 0.75 / 0.75 | 0.04, 0.05 |
| plate2 | 8.7 | 1.00 | 0.51 / 0.42, reaching 0.35 / 0.30 | 0.05, 0.05 |
| plate1_short | 37.1 | 2.55 | 0.79 / 0.02, reaching 0.60 / 0.05 | 0.04, 0.05 |

- **Near every end A stays inside E's outline.** Where it reaches past by more than 0.1, that is only
  3.70 to 5.96 mm in from an end, at z 11.83 to 12.43: the arc leaving E's R4 corner circle and rising
  over E's straight top line. Within 3.7 mm of every end (where the saddle's lobe, the anchor and the
  next arch are) the two outlines are the same; below z 11.6 they differ by raster noise (0.05).
- **At the anchor end A is E exactly**: the highest point within 1.6 of the anchor's front face, along
  the band, is z 11.691 on A and on E, for plate2 and plate1_short. So `ear_dock.py`'s front finger
  (from z 11.9) has the room it was drawn with.
- What A adds is the arc's cap over E's top line between the ends, up to 3.80 over it on plate1; E's
  crests, 6.6 to 41.6 mm² a cover, go.
- **In the crown** (plate1 against the master's four arms with their rings and a cylinder round each
  cup and stone, both hub covers A, and the saddle as 0.25 mm voxels): E and A both 8.14 to the arms,
  16.19 to the hub covers and 4.82 to the saddle (coarse; `saddle_gap.py` has it to 0.01), with the
  same nearest points, all on the front end. plate2 is over 30 mm from all of them.

### Judged, not measured

- The look: that one R 90 arc a cover reads as the hub covers' family from the front of the crown,
  plate1's peak level with the hub covers' top corners, and that plate2's low arc (1.11) reads as the
  same family rather than as flat.
- The hollow and shoulder at the anchor ends read as part of the arc, not as a step: the hollow
  takes the top down only the last 0.07 (plate2) and 0.16 (plate1_short) to the shoulder.
- Milling. As E: the outline is a T1 profile along d (the arc in the same pass; undercut check: none),
  the rolls a ball-end 3D finish, the hollow R6 over the cutter's R1.6.
- Short grain: none of E's crests, so nothing stands up off the top line narrower than the cover; the
  arc is the full length of the cover.

### Not done

- ~~**Fusion.** `EEG Headband v1` still holds the old plain covers. Re-importing the seven covers with the
  other pending parts (`handoff.md`) needs Kai's word to save. Until then the master shows the old ones.~~
  Done 2026-12-01: the A covers were re-imported into `EEG Headband v1` and saved on Kai's word, and the
  master's link was moved, so it shows them.
- ~~`assembly_preview.stl` and `v4_params.json` catch up on the next full `main()` run.~~ Done by a full
  `main()` run the same day (the old two are in `stl/before_full_run_2026-12-01/`).
- No engraving: proposed as depth-map pictures first, a separate step. The face is clear for it.
- `fabric_arch1/2.svg` were not redrawn (the arches are as under E). `ear_dock.py` was not rerun; its
  stub cover builds as A (tried: one valid solid, 2195.1 mm³, against E's 2192.5).

## Built 2026-12-01: taller band covers

Kai, 2026-12-01 (line 3 of [`../../master/docs/kai-dictated-2026-12-01b.md`](../../master/docs/kai-dictated-2026-12-01b.md)),
looking at the master with the band covers A: "You can make them a bit taller even still" ... "I think you
have made the tops of the things a bit bigger". Read as about 2 mm more at each cover's peak than A had,
with every cover visibly arched, and done before the engravings (his line 2) so those are drawn on the
final faces. **Built as `WOOD_ARC_LIFT = 2.0`.** `0` rebuilds A as first built byte for byte.

![taller band covers](next-pass/covers_A_taller_2026-12-01.png)

### What changed

- **Each cover's arc rises 2.0 more than R 90 gave it**, and its radius follows. Still one convex arc,
  still tangent to E's R4 top corner circles, still rolled R3 on the top and ends, R1.5 along the bottom
  and inside; the face is still flat across for an engraving.
- **At an arch end** the steeper arc leaves the R4 corner circle sooner: 2.30 mm from the end on the
  keystone (was 2.92), 2.26 on plate1 (was 2.82), 2.20 on plate2 (was 3.36), 2.29 on plate1_short (was
  3.03). Nearer the end than that the outline is A's.
- **At an elastic-anchor end the hollow lands where it did** (u 18.17 on plate2, u 1.05 on plate1_short),
  so the level run at z 11.7 and everything from there to the anchor is A's exactly. The hollow is the
  same R6 circle, only longer: it takes the top down 0.48 (plate2) and 0.47 (plate1_short) to the
  level run, where A's took 0.07 and 0.16. To touch both the corner and the hollow, the peak moves
  away from the anchor, toward the arch end: 0.71 on plate2, 0.47 on plate1_short. The 0.48 drop shows
  as a small ledge at plate2's anchor end in the three-quarter view, which strains A's no-steps rule.
- Nothing else: ends, corners, channel, notches, groove, kerf, tuck rebate, bolts and countersinks, wood
  thicknesses and the stock along d are A's.

| cover | rise over z 11.7, A → taller | peak z | peak at u | arc R | arc from u to u | then |
|---|---|---|---|---|---|---|
| keystone | 3.19 → 5.19 | 14.89 → 16.89 | 0.00 | 90 → 58.49 | −24.92 to 24.92 | R4 corners both ends |
| plate1 | 3.80 → 5.80 | 15.50 → 17.50 | −18.03 | 90 → 61.97 | −45.03 to 8.98 | R4 corners both ends |
| plate2 | 1.11 → 3.11 | 12.81 → 14.81 | 3.62 → 2.91 | 90 → 32.99 | −11.95 to 15.82 | hollow to u 18.17, level to the anchor end |
| plate1_short | 2.55 → 4.55 | 14.25 → 16.25 | −20.92 → −21.39 | 90 → 51.63 | −43.41 to −1.29 | hollow to u 1.05, level to the anchor end |

**Why one rise rule, not one smaller radius.** The radius that puts plate1's peak at z 17.5 is R 62. On
plate2 that gives a 1.66 rise, and plate2 would still read nearly flat. A radius tight enough for 2.5 on
plate2 (R 40 gives 2.74) puts plate1's peak at z 22.1; R 50 gives z 19.3 and still only 2.11 on plate2.
So every cover gets the same 2.0 on top of its R 90 rise: each keeps A's proportions plus one equal
step, plate1 lands on z 17.5, and plate2 gets 3.11. What it costs is A's reason for one radius: the four
tops are no longer pieces of one circle (R 33 to 62). A plate2 arched by 2.5 or more needs a radius of
about 43 or less under any rule, because its length fixes the rest.

**Why the hollow stays put.** The first attempt (stopped part-way, kept as
`headband_cover_A_taller_UNFINISHED.py`) raised the arc with the level run's start fixed instead. The
steeper arc then landed the hollow 1.9 before the anchor's face where A's lands 3.2 (plate2) and 2.8
(plate1_short), so the outline changed in the last 3.7 mm before the anchor. Holding the landing keeps
that end A's, and the ear dock's front finger keeps the room it was drawn with.

### Files

- `headband.py`: `WOOD_ARC_LIFT = 2.0`, `_arc_lifted()`, and seven lines in `_cover_outline_A()` that run
  only when the lift is not 0. The key is added to `main()`'s `v4_params.json`. **Checked: with
  `WOOD_ARC_LIFT = 0` the seven covers come out byte-identical to `stl/before_cover_A_taller/`; with
  `"E"` and `""` byte-identical to `stl/before_cover_A/` and `stl/before_cover_E/`** (scratch builds).
- [`next-pass/regen_covers.py`](next-pass/regen_covers.py) takes `--lift` (`--lift 0` for A as first built).
- Backups: `docs/headband_before_cover_A_taller.py`; `stl/before_cover_A_taller/` holds the seven A covers,
  `assembly_preview.stl`, `v4_params.json` and `placed_for_fusion/assembly_v4.stl` as they were;
  `next-pass/superseded/regen_covers_before_cover_A_taller.py`. The stopped attempt's edits are
  `docs/headband_cover_A_taller_UNFINISHED.py` and `next-pass/superseded/regen_covers_cover_A_taller_UNFINISHED.py`;
  this build keeps their constant and `--lift`, not their anchor end.
- **STLs changed: the seven `stl/wood_*.stl`, `assembly_preview.stl` and `v4_params.json`.** A full
  `main()` into a scratch folder first showed by hashes that only those nine differ; the real run then
  changed only those (the other 32 STLs byte-identical, hashes before and after).
  `next-pass/placed_for_fusion.py petg_dry` was rerun: of `stl/placed_for_fusion/` only `assembly_v4.stl`
  changed (323,654 triangles, was 323,570; box the same, the band's lug is its top).
- New: [`next-pass/covers_A_taller_pictures.py`](next-pass/covers_A_taller_pictures.py) (gaze venv, about
  80 s; writes `covers_A_taller_2026-12-01.png`). `covers_A_pictures.py` and `covers_A_footprint.py` read
  `stl/` as A, so rerun now they show the taller covers under A's labels;
  `covers_A_2026-12-01.png` stays as drawn.

| constant | value | what |
|---|---|---|
| `WOOD_ARC_LIFT` | 2.0 | each cover's arc stands this much over its R `WOOD_ARC_R` rise; 0 is A as first built |

### Checks, A against the taller A

`cover_check.py --shape A`, `saddle_gap.py` on both sets, `covers_A_footprint.py` (once as it stands, once
with `--e ../../stl/before_cover_A_taller` to measure against A). Four figures in a cell are keystone /
plate1 / plate2 / plate1_short.

| check | A | taller A |
|---|---|---|
| one valid solid each | yes | yes |
| volume, mm³ | 8485 / 7018 / 4025 / 5382 | 9254 / 7847 / 4452 / 6031 |
| stock along d; height | 16.43 / 14.91 / 12.60 / 14.42; 23.59 / 24.19 / 21.51 / 22.94 | the same along d; 25.59 / 26.19 / 23.51 / 24.95 |
| top over the band's top edge | 6.40 / 7.00 / 4.35 / 5.75 | 8.40 / 9.00 / 6.35 / 7.75 |
| bolt shank in the wood; head rim; wood under the cone | 0.0000; as A's table above | the same |
| overlap with its own band | 0.000 | 0.000 everywhere |
| least gap to the elastic anchor (BRepExtrema) | 0.258, 0.253 | 0.258, 0.253 |
| arms at 0 and ±20°, PETG and PLA, overlap | 0.000 | 0.000 |
| arm turn before contact, PETG | 23.6/23.6, 29.4/>45, 38.8/24.8, 23.4/>45; 29.2/>45, 38.8/>45 | the same |
| arm and bolt in the lead groove | 0.000 | 0.000 |
| wood behind the groove / the kerf, least | 2.31 / 1.64 / 1.86 / 1.66; 2.08 / 1.45 / 1.66 / 1.46 | the same |
| flute the groove's 2.0 cutter needs | 9.14 / 9.88 / 9.50 / 9.85 | the same |
| undercut along d (points hidden both ways) | 0 | 0 (0.61 to 0.98 million points a cover) |
| hood kerf | 48.81 / 52.91 / 31.10 / 45.92, stopped 5.60 short at the front, open at the back | the same |
| reach past the plate's end at the band face, lo / hi | 4.00/4.02, 4.00/4.02, 4.05/0.83, 4.00/1.56 | the same, but plate2's lo 4.00: one 0.05 pixel; the plan's end did not move |
| outline along d against its own plan | 0.057 / 0.061 / 0.061 / 0.064 max | 0.061 / 0.063 / 0.054 / 0.056 max, 0.019 to 0.022 mean, 95th percentile 0.030 to 0.032 |
| tips under 2.5 across, mm² (of it at the kerf's mouth) | 0.043 / 0.050 / 0.180 (0.150) / 0.450 (0.408) | 0.058 / 0.085 / 0.208 (0.150) / 0.495 (0.405) |
| inside corners under R1.6, mm² (of it at the kerf's mouth) | 0.108 / 0.100 / 0.213 (0.178) / 0.450 (0.375) | 0.095 / 0.140 / 0.268 (0.178) / 0.478 (0.373) |
| rounds, read back | R3.00 / 3.00 at the arc's peak, R1.50 bottom, R1.50 inside | the same, on all four |
| arc as built (from the plan) | R 90.00 on all four; hollow R 6.00 | R 58.49 / 61.97 / 32.99 / 51.63; hollow R 6.00 |
| plate1's gap to the saddle lobe (`saddle_gap.py`) | 4.582 / 4.592 (L) / 4.622 / 4.624 (L) | 4.582 / 4.592 / 4.622 / 4.624, the same nearest points (front end's corner, z 9.3) |

The tip and inside-corner flags grew only by raster noise: away from the kerf's mouth the largest blob is
still three 0.05 pixels (0.0075 mm²), now strung along a steeper arc, so there are more of them (29 to 44
inside-corner blobs a cover, was 9 to 30). The only real inside corner is still the R6 hollow.

Footprint, the taller A against A (`covers_A_footprint.py --e ../../stl/before_cover_A_taller`):

| cover | taller outside A | most it reaches | within 6 mm of the lo / hi end | reaches past A by over 0.1 only from |
|---|---|---|---|---|
| keystone | 66.8 mm² | 2.00 | 0.94 / 0.90 mm², reaching 0.50 / 0.54 | 3.40 / 3.25 in from the ends |
| plate1 | 72.9 | 2.00 | 0.94 / 0.94, reaching 0.49 / 0.49 | 3.35 / 3.25 |
| plate2 | 37.8 | 2.00 | 1.50 / 0.16, reaching 0.84 / 0.25 | 3.15 / 5.46 (from the anchor's front face) |
| plate1_short | 57.2 | 2.00 | 1.10 / 0.13, reaching 0.60 / 0.20 | 3.20 / 5.28 (from the anchor's front face) |

- **Anchor ends:** from the hollow's old start to the end, the last 4.38 (plate2) and 4.44 (plate1_short)
  before the anchor's front face, the outline is A's. The highest point within 1.6 of the anchor's front
  face is z 11.691 on the taller A, A and E, for plate2 and plate1_short, so `ear_dock.py`'s front finger
  (from z 11.9) has its room.
- **Arch ends:** within 2.20 of an end the outline is A's; out to 3.15 it is within 0.1.
  `cover_check.py` has no `--lift`, so it always checks against the current `WOOD_ARC_LIFT`: to recheck
  A as first built against its own plan, set the constant to 0 for that run. Against E, the
  taller A reaches past by more than 0.1 from 3.15 to 3.25 in from an arch end (A: 3.70), at z 11.78 to
  12.93, and never below z 11.6 beyond raster noise (0.05).
- **In the crown:** plate1 is 8.14 from the master's arms, 16.19 from the hub covers A and 4.82 from the
  saddle (coarse), as A was, with the same nearest points, all on the front end. plate2 is over 30 from
  all of them. The hub covers here are `cap_shapes.py`'s rounded ones; the chamfer the main session is
  giving them is not in this figure.

### Judged, not measured

- That 2 mm reads as "a bit taller" and still as the hub covers' family. From the front, plate1's peak now
  stands 2.0 over the hub covers' top corners, where A had it level with them.
- plate2 is now a tighter arc, R 33, close to the "same rise" dome drawn and not built for A (R 31). Its
  hollow takes the top down 0.48 to the level run, so the anchor end reads more as a step than A's 0.07.
  Kai should look at plate2 before the engravings are drawn on it.
- Milling as A: the arc is in the T1 profile pass along d (no undercut), the rolls a ball-end finish, the
  hollow R6 over the cutter's R1.6. Each blank needs 2.0 more height across the grain: 25.6 / 26.2 /
  23.5 / 25.0.

### Not done

- **Fusion.** `EEG Headband v1` holds A as first built. The main session re-imports the seven covers and
  `stl/placed_for_fusion/assembly_v4.stl`.
- No engraving: depth maps first, on these faces (Kai's line 2).
- `fabric_arch1/2.svg` were not redrawn (the arches did not change); `ear_dock.py` was not rerun.
