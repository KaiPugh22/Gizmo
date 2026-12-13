# Arm preload, raised 2026-12-04

Kai, 2026-12-04: "Can you make it so we bend the mastoid arms more than normally, because those are not
given enough pressure? Actually, all of them could do with a little bit more pressure, I would say, but
those especially."

`headband.py` gives each arm a `preload` and a `former` in `ARMS`, and the code points here for the why.

## What sets the force

An arm prints flat, and the bend zone is folded once, warm, over a cylinder (build guide, section 6). The
fold angle has two parts:

- `bend_hint`, the angle at which the electrode just **touches** the skin. Zero force.
- the **preload**, which is how far past the skin the electrode's free position ends up. The spring gives
  that back as force: `F = k × preload`.

The fold you get is `zone length / (former OD/2 + BEND_T/2)`. Each arm's extra angle is `preload / lever`,
where the lever is the in-plane distance from the middle of the bend zone to the electrode. Until today
every arm was sized for 3.0 mm of preload.

So "bend them more" means more preload. The spring itself (its length, width and thickness) is **not
touched**. That keeps the kitchen-scale figures in the build guide (section 5) and the spring stiffness
the same. Only the fold changes.

## What changed

| arm | preload | bend zone | former | fold |
|---|---|---|---|---|
| `pod_forehead` | 3.0 → **3.6 mm** (+20 %) | 9.0 → **10.0 mm** | 45 mm can | 22.1° → **24.6°** |
| `arm_rim` | 3.0 → **3.6 mm** (+20 %) | 8.7 → **9.1 mm** | 45 mm can | 21.4° → **22.4°** |
| `arm_mastoid` | 3.0 → **6.0 mm** (×2) | 10.0 → **11.0 mm** | 40 mm tube | 27.5° → **30.3°** |
| `pod_bias` | 3.0 → **3.45 mm** (+15 %) | 9.0, unchanged | **27 mm tube → 40 mm tube** | 24.8° (see below) |

Each bend zone was solved backwards from a former Kai already has, the way `arm_rim`'s 8.7 mm was: the zone
ends where the rigid rib begins, and only the rib's far end is the spring root, so a longer zone moves no
spring. Forming is the same as before: the same three formers, the same steps.

`pod_bias` could not get a longer zone, because its rib is already at `RIB_MIN` (3 mm). Its preload comes
from a bigger former instead. The 40 mm tube gives 3.45 of the 3.6 mm asked for.

The three paired arms are the same in all sets (`_petg`, `_petg_dry` and `_pla`) except `pod_forehead_*_pla`.
In the `_pla` set the rib clamps that zone to 8.36 mm, as it did before, so its STL is unchanged. A 40 mm tube
gives it 3.0 mm, which is why `former` can be a per-set dict. The `_pla` set is the wet set and is on no dry
plate.

Only one sewing hole moved. `pod_forehead_*_petg_dry` lost one of its two rib holes, because its rib is 1 mm
shorter. The generator still keeps every hole out of the bend zone.

## Contact force, old → new

These are Kai's PETG plate: the `_petg_dry` arms and `pod_bias_petg`, printed in PETG, with the electrode
in the middle of its slot. There are two models. They disagree, and the gap between them is the honest
error bar. [next-pass.md](next-pass.md), *Force and stiffness*, defines both.

| arm | generator (`spring_force`) | whole arm (bend zone and rib flex too) |
|---|---|---|
| `pod_forehead` | 1.32 → **1.59 N** | 1.26 → **1.47 N** |
| `arm_rim` | 0.93 → **1.11 N** | 0.69 → **0.82 N** |
| `arm_mastoid` | 0.81 → **1.63 N** | 0.43 → **0.83 N** |
| `pod_bias` | 1.25 → **1.44 N** | 1.59 → **1.83 N** |

**Why the mastoid gets twice the preload, not 20 %:** it was the weakest arm, and the whole-arm model shows
it was weaker than the docs said. It has the longest thin bend zone (11 mm of 1.6 mm plate) and a 26 mm rib,
both on a 55 mm lever. So of a 3 mm push at the electrode, about half went into bending the zone and the rib
instead of the spring: 0.43 N where the generator said 0.81. That fits what Kai felt. Doubling the preload
brings it level with the forehead pod in the generator's model (1.63 against 1.59 N). It also puts it at
about the 0.8 N the rim now gets in the whole-arm model. The 1–1.5 N target for dry silver cloth sits
between the two models.

Before today, the folds the build guide prescribed gave a little less than 3.0 mm: 2.6 on the forehead pods
(45 mm can), 2.9 on the rims, and 3.4 on the mastoids (40 mm tube). The new folds hit 3.6, 3.5 and 6.0.

## Does the material take it?

The material sees outer-fibre stress in the spring rails. For a fixed spring, stress goes up in proportion
to the preload. Stress = E × strain; E is 2.0 GPa for PETG and 3.5 GPa for PLA.

The three figures in each cell, all in MPa:

- **nominal:** spring-only model, electrode in the middle of its slot.
- **slot back:** spring-only model, electrode at the band end of its slot (the shortest spring, so the
  worst case).
- **whole arm:** the whole-arm model, which next-pass.md trusts most.

The spring-only model is an upper bound, because it makes the spring take the whole deflection.

**PETG (Kai's plate):** yield is about 45–50 MPa. PETG yields rather than cracks.

| arm | old, at 3.0 mm | new |
|---|---|---|
| `pod_forehead` | 33 / 43 / 21 | **40 / 51 / 24** |
| `arm_rim` | 18 / 23 / 11 | 21 / 28 / 13 |
| `arm_mastoid` | 17 / 22 / 7 | **33 / 43 / 14** |
| `pod_bias` | 33 / 39 / 24 | 38 / 45 / 28 |

- **The mastoid is fine.** At double the preload it is strained exactly as much as the forehead pod already
  was at its old design point (33 / 43 against 33 / 43). The whole-arm model has it at 14 MPa.
- **The forehead pods and `pod_bias` are at the edge, but only in the worst case.** With the electrode at
  the band end of its slot, the upper-bound model reaches PETG's yield (51 and 45 MPa). The whole-arm model
  has them at about half of yield. In practice, keep the pod electrodes in the middle or the outer half of
  their slots. The band end is the force trim upward, and with this preload it isn't needed. The warning sign
  is a spring that no longer springs back flat after the band comes off: that is yield, which is set, not a
  crack. If it shows, take a pod back to 3.0 mm (zone 9.0, `preload=3.0`).
- **Creep:** the load is on only while the band is worn, and PETG creeps far less than PLA at skin
  temperature. An hour on the kitchen scale at 6 mm, as next-pass.md's 24-hour test describes, would settle
  it for the mastoid.

**PLA (the other plate, `_petg` arms in PLA):** strength is about 50–60 MPa, lower for printed parts, and it
cracks rather than yields.

| arm | new |
|---|---|
| `pod_forehead` | **45 / 59 / 33** |
| `arm_rim` | 25 / 33 / 19 |
| `arm_mastoid` | **39 / 51 / 23** |
| `pod_bias_pla` (27 mm tube, 3.25 mm) | 41 / 47 / 35 |

**With this preload the PLA plate is past what PLA takes.** The pods and the mastoid reach PLA's strength in
the worst case, and every arm is well above the ~30 % of strength where PLA creeps. Print the arms in PETG, as
planned. The PLA plate is regenerated so that it stays consistent, not because it is advised.

## `pod_bias`: a build-guide error, corrected

Before today the build guide said to fold `pod_bias` over the **27 mm tube** to 24°. That is right for
`pod_bias_pla`, whose zone is 5.9 mm, but Kai's PETG plate carries `pod_bias_petg`, whose zone is 9.0 mm. The
27 mm tube folds that zone to **36°**: 7.9 mm of preload, about 3.3 N, and 87 / 103 / 63 MPa, which is past
PETG's yield in both models. The guide now says the 40 mm tube for `pod_bias_petg`. A `pod_bias_petg` that
was already folded over the 27 mm tube needs re-forming: warm it, flatten it, then fold it again over the
40 mm tube. Check it springs back flat first. If it has taken a set, reprint it.

## Arms already printed, with the old zones

The new zones change the printed arm only at the bend-zone/rib boundary. Arms already in hand can be
re-formed instead of reprinted (warm, flatten, fold again; never straighten one cold):

| arm, old zone | former | fold | preload |
|---|---|---|---|
| `pod_forehead`, 9.0 mm | **40 mm tube** | 24.8° | 3.7 mm, as good as new |
| `arm_rim`, 8.7 mm | 45 mm can | 21.4° | 2.9 mm, as before |
| | 40 mm tube | 24.0° | 4.6 mm, firmer than new (about 1.4 N generator), still 27 / 35 MPa in PETG |
| `arm_mastoid`, 10.0 mm | 40 mm tube | 27.5° | 3.4 mm, short of the new 6.0 |
| | a 36 mm former (35–37, calipered) | 30.3° | 6.0 mm, the new value |
| `pod_bias_petg`, 9.0 mm | 40 mm tube | 24.8° | 3.45 mm, the zone is unchanged |

If nothing round at 36 mm is to hand, the old mastoid arms need reprinting to get the new force.

## Checked

- `headband.py` was rerun on 2026-12-04. Its report prints, per arm and per set, the target fold, the fold
  the former gives, and the preload that results.
- The old arm STLs and `assembly_preview.stl` are in `stl/before_preload/`. `docs/headband_before_preload.py`
  is the generator from before this change.
- All 21 new arm STLs are closed meshes. The exception is `arm_rim_*_petg`, which has one open edge, the same
  one it had before; its fillet is refused, as before. The other 18 STLs are byte for byte the same.
- Both arm plates were re-sliced with `print/slice.sh` and the same commands as in the handoff:
  `v4_arms_dry_petg_a1` 1 h 34 m 32 s, 16.90 cm³, 21.13 g (was 1 h 35 m 9 s), and `v4_arms_dry_pla_a1`
  1 h 22 m 9 s, 17.23 cm³. The old plates are `print/superseded/*.PRELOAD-3MM.*`.
- Nothing was printed. The Fusion document still has the arms from before this change. They are shown
  flat, and the change is only where the bend zone ends on the outer face, 0.4 to 1.0 mm.

## Thicker springs, 2026-12-06

Kai, 2026-12-06: "Can you also make the spring, the actual spring bit of it, ... a little bit thicker to apply a bit
more pressure?" (The same day, arms had snapped at the springs while he peeled a brim off; the arm plates now print
with no brim.)

`SPRING_T` = 1.0 is the arms' base plate and springs: five 0.2 mm layers instead of four (`PLATE_T` 0.8 stays for
the test coupons). Stiffness goes as thickness cubed, ×1.95, and outer-fibre stress at a given deflection as
thickness, ×1.25. So every preload was eased to 0.8 of itself, and each bend zone re-solved for the **same former as
before**. The result is force ×1.56, bending stress the same as it was, and a spring 25 % thicker. The snap land is cut back to
its tested `LAND_T` 0.8, which was checked in the meshes (land top z 0.80, spring top 1.00 on every arm).

| arm (`_petg_dry` in PETG; `pod_bias_petg`) | preload | bend zone | former | fold | force, electrode mid-slot (generator) |
|---|---|---|---|---|---|
| `pod_forehead` | 3.60 → **2.88** | 10.00 → **9.28** | 45 mm can | 24.6° → **22.8°** | 1.59 → **2.48 N** |
| `arm_rim` | 3.60 → **2.88** | 9.10 → **8.69** | 45 mm can | 22.4° → **21.4°** | 1.11 → **1.74 N** |
| `pod_bias` | 3.60 → **2.88** | 9.00 → **8.44** | 40 mm tube | → **23.2°** | 1.50 → **2.35 N** |
| `arm_mastoid` | 6.00 → **4.80** | 11.00 → **10.53** | 40 mm tube | 30.3° → **29.0°** | 1.63 → **2.54 N** |
| `arm_infraorbital` (`../under_eye_arms.py`) | 3.66 → **2.82** | 7.4 → **7.1** | 45 mm can | 18.2° → **17.5°** | 1.06 → **1.65 N** |

Forming is unchanged: the same cans and tubes, the same steps. Arms printed before this change are 0.8 mm springs and
should be formed as before. Regenerated: the 21 arm STLs and the four under-eye ones (the old ones are in
`stl/before_spring_1mm/`), and both PETG arm plates. **Not regenerated:** the build guide's kitchen-scale figures (section 5)
describe the 0.8 spring's stiffness, and `assembly_preview.stl`, `v4_params.json` and the Fusion document still have the old arms.

## Wider necks on the short arms, 2026-12-06

Kai, 2026-12-06: "a lot of the smaller arms have really thin necks, so they've got like a massive weak point". Near the
electrode each spring splits into two rails round the slot, and each rail is as wide as the arm's `halfw` there
(`fork_profile`). On `arm_rim` and `arm_mastoid` that is 4.5-4.8 mm. On `pod_forehead` and `pod_bias` it tapered to
**2.75 mm**: those are the thin necks.

Both now taper only to **4.5**, the rims' width (`pod_forehead` halfw `..., 4.5, 3.4, 2.75` → `..., 4.5, 4.5, 4.5`; `pod_bias`
`..., 3.6, 2.75` → `..., 4.5, 4.5`). The spring is then 1.64× stiffer, so the preload was eased to hold the force Kai had just
set, and the bend zones were re-solved on the same formers:

| | rails | preload | bend zone | fold | force (mid-slot) | bending stress |
|---|---|---|---|---|---|---|
| `pod_forehead` (`_petg_dry`, 45 mm can) | 2.75 → **4.5** | 2.88 → **1.76** | 9.28 → **8.20** | 22.8° → **20.2°** | 2.48 → **2.48 N** | ×0.61 |
| `pod_bias_petg` (40 mm tube) | 2.75 → **4.5** | 2.88 → **1.76** | 8.44 → **7.38** | 23.2° → **20.3°** | 2.35 → **2.35 N** | ×0.61 |

The cost is that a smaller preload makes the force more sensitive to how accurately the fold is formed: ±0.5 mm of
preload is now ±28 % of force, where it was ±17 %. Measured in the new meshes, the rails are 4.5 mm or wider all
along the fork. The previous STLs are in `stl/before_wide_necks/`. Both PETG arm plates were re-sliced: `v4_arms_dry_petg_a1`
1 h 25 m 18 s and 19.07 g, `v4_arms_dry_undereye_petg_a1` 1 h 53 m 14 s and 25.66 g.

## One former, 2026-12-06

Kai, 2026-12-06: "I don't have a 40mm tube ... I've got 45. I've got 30. ... I've got like normal fizzy drink
cans."

`arm_mastoid` and `pod_bias_petg` were the two arms on the 40 mm tube. Both now fold on the **45 mm can**,
like every other PETG arm (the under-eye arms were already on it). Their bend zones were re-solved for it
at the **same preload**. So the fold, the force and the spring are what they were, and only the zone got
longer:

| arm | preload | bend zone | former | fold | force, mid-slot (generator / whole arm) |
|---|---|---|---|---|---|
| `arm_mastoid` | 4.8, unchanged | 10.53 → **11.82** | 40 mm tube → **45 mm can** | 29.0° → **29.1°** | 2.54 / 0.86 → 2.54 / **0.82 N** |
| `pod_bias_petg` | 1.76, unchanged | 7.38 → **8.30** | 40 mm tube → **45 mm can** | 20.3° → **20.4°** | 2.35 / 1.61 → 2.35 / **1.56 N** |

- **Why the 45 mm can and not the 30 mm tube:** the 30 mm tube would work too, but with zones of 8.0 and
  5.6 mm. A shorter zone is a tighter fold, which is harder to form evenly. The 45 mm can also leaves one
  former for every arm, so nothing can be folded on the wrong one.
- **Why not a drinks can (about 66 mm):** the mastoid would need a 17.3 mm zone. A longer thin zone flexes
  more, so it takes more force away in the whole-arm model, and it would be a second former.
- **The cost:** the longer zones flex a little more, so the whole-arm model loses 4–5 % (above). Peak stress
  falls a little, to 9.1 and 12.5 MPa in the whole-arm model. The generator's figures don't change.
- `pod_bias`'s rib is now 3.7 mm, still above `RIB_MIN` 3.
- `pod_bias_pla` (PLA plate only; its rib clamps the zone to 5.9) moves from the 27 mm tube to Kai's 30 mm
  tube. That gives it 2.30 mm of preload against its 1.76 target, about 1.3× its force. The PLA plate isn't
  advised and wasn't re-sliced. `pod_forehead`'s `_pla` entry moves from 40 to 45 mm, which hits its
  preload exactly.
- **Keep the 30 mm tube away from the PETG arms.** It folds a mastoid to about 43°, nearly four times the
  preload.

**Arms printed before this change:** an arm whose zone was solved for the 40 mm tube comes out short on the
45 mm can. The 2026-12-06 mastoid (10.5 mm zone) gives about 1.8 mm of its 4.8 mm preload, and the
2026-12-04 one (11.0 mm) about 2.9 mm of 6.0. Neither works on the 30 mm tube either: that gives 13 mm of
preload or more. Reprint them from the new files.

Checked: the nine changed STLs (`arm_mastoid_*`, `pod_bias_*`) are closed meshes. `pod_bias_pla` is byte for
byte the same, because its zone is clamped. The other STLs are unchanged except `assembly_preview.stl`, which
contains the arms. The old files are in `stl/before_45_can/`, and `docs/headband_before_45_can.py` is the
generator from before. The skin face is flat and only the outer face changes thickness, so the footprints on
the bed are unchanged. `pod_bias`'s fillet is refused, as it already was before this change. Both PETG
plates were re-sliced with `a1_process_arms_nobrim`: `v4_arms_dry_petg_a1` 1 h 23 m 50 s, 19.03 g, and
`v4_arms_dry_undereye_petg_a1` 1 h 51 m 45 s, 25.62 g. The old plates are
`print/superseded/*.40MM-TUBE.*` (the folder was cleared in the restructure, and re-made for these).
Nothing was printed.

## Eased, 2026-12-06

Kai, 2026-12-06: "the band, I think, has slightly too much pressure now ... the middle spring that comes down
on the front of the forehead, that needs to be shortened, and be really quite small. And then I think that
the ones for the under eye are going to need to be a lot bigger and a lot more curved."

How that was read:

- **"Slightly too much pressure"**: the three front arms ease to **0.85×** their preload. Force scales with
  preload, so they press 15 % less. The mastoids keep theirs (4.8 mm): they were the arms Kai said were short
  of pressure on 2026-12-04, and in the whole-arm model they are already the lightest.
- **The middle spring** is `pod_bias`, the single arm at the forehead centre. It goes from 40 to **28 mm**.
- **The under-eye arms** are rebuilt as a hook, 88 → 104.7 mm. Details in [under-eye-arms.md](under-eye-arms.md),
  "The hook".

| arm | preload | bend zone | former | fold | force, mid-slot (generator / whole arm) |
|---|---|---|---|---|---|
| `pod_forehead` | 1.76 → **1.50** | 8.20 → **7.95** | 45 mm can | 20.2° → **19.5°** | 2.48 / 1.19 → **2.11 / 1.03 N** |
| `arm_rim` | 2.88 → **2.45** | 8.69 → **8.42** | 45 mm can | 21.4° → **20.7°** | 1.74 / 0.97 → **1.48 / 0.83 N** |
| `pod_bias_petg` | 1.76 → **0.1** | 8.30 → **4.55** | 45 mm can → **30 mm tube** | 20.4° → **16.5°** | 2.35 / 1.56 → **1.21 / 0.69 N** |
| `arm_mastoid` | 4.8, unchanged | 11.82 | 45 mm can | 29.1° | 2.54 / 0.82 N |
| `arm_infraorbital` | 2.82 → **10.9** | 7.1 → **12.5** | 45 mm can | 17.5° → **30.7°** | 1.62 / 0.40 → 6.31 / **0.82 N** (see below) |

The PETG plate's arms, printed in PETG (`_petg_dry` shapes and `pod_bias_petg`). Only the zones moved on the
three eased arms: the spring root is the rib's end, which didn't move, so the springs and the electrodes are
where they were.

### `pod_bias` is a stub now

A straight arm's length is its drop, and 28 mm leaves room for very little spring: the clamp pad takes 13 mm,
the bend zone 4.6 and the 3 mm minimum rib, so 7.4 mm of spring is left, against 15 mm before. Stiffness goes
as 1/L³, so it is about eight times stiffer. In the whole-arm model **1° of fold is about 0.2 mm, about
1.2 N**. There is no point asking it for a preload: it is set to 0.1 mm, which is a fold to *just touching*,
and the band's own tension presses it on. The electrode now lands about 20 mm above the eye-corner line,
in the middle of the forehead (it was about 10 mm above the line, at the top of the nose bridge).

- **Why the 30 mm tube:** the 45 mm can would need a 6.7 mm zone, which leaves 5.3 mm of spring. The tube
  needs 4.6 mm.
- **Why not turn it sideways like `pod_forehead`, to keep a real spring:** an L-shaped bias arm with a
  14–22 mm sideways run lands 27–35 mm off the midline, which puts its dome 9–17 mm from the forehead pod's.
  The domes are 16.7–18 mm across, so they would touch or overlap.
- The spring is too short to fork, so it is a plain 9 mm strip. `spring_numbers.py` now handles an unforked
  spring (it read past the end of an empty list before).
- `pod_bias_pla` (PLA plate only, not advised): the PLA set lengthens the spring and leaves a 3.0 mm zone. On
  the 30 mm tube that gives 11°, short of the 16° it needs to touch. It would want a 20 mm former. Kai has
  none, so the PLA bias is not usable as it stands.

### The under-eye arm's force

The generator's `spring_force` treats everything before the spring as rigid. That is fine on a short arm,
but on the 104.7 mm hook the bend zone sits 55–67 mm from the electrode, and a thin zone that far back is the
softest part of the arm. The whole-arm model sees that, and it is the one Kai's mastoid report backed on
2026-12-04 (weak, where the generator said they were not). So the hook's preload was sized **on the
whole-arm model, to press like `arm_rim` (0.83 N)**, and the generator's 6.3 N for it should be read as a
rigid-rib bound that doesn't apply. The 88 mm arm it replaces pressed only 0.40 N in the whole-arm model,
half the rim's, which may be part of why it didn't make sense on the head. `under_eye_arms.py` prints both
figures.

### Does the material take it?

Peak stress in the whole-arm model, printed in PETG (yield about 45–50 MPa): `pod_forehead` 9.5 MPa,
`arm_rim` 8.6, `pod_bias` 3.4, `arm_infraorbital` 11.5 (in the bend zone), `arm_mastoid` 9.1. All are lower
than before, except the under-eye arm, which is still a quarter of yield.

![The old and new under-eye arms and pod_bias, as printed](arms-eased-2026-12-06.png)

### Checked

- The changed STLs Kai prints (`pod_forehead_*_petg_dry`, `arm_rim_*_petg_dry`, `pod_bias_petg`,
  `arm_infraorbital_*_petg_dry`) are closed meshes, with every edge shared by exactly two faces.
  `arm_infraorbital_*_petg` (the `_petg` set, on no plate) has one edge shared by four faces on the inside
  of the hook, where its longer forked spring meets the turn. `arm_rim_L_petg` had one such edge before this
  change too. Neither is on Kai's plates.
- `pod_bias`'s fillet is refused, as before. `arm_rim`'s is refused in one of its three sets; that wasn't compared with the old run. The fillet is cosmetic.
- Both PETG plates were re-sliced with `a1_process_arms_nobrim`, ironing off: `v4_arms_dry_petg_a1`
  1 h 22 m 55 s, 18.9 g, and `v4_arms_dry_undereye_petg_a1` 1 h 54 m 50 s, 26.8 g. The old plates are
  `print/superseded/*.PRE-EASE.*`. Nothing was printed. The Fusion master still links the 40 mm `pod_bias`;
  it was not touched.

Old files: `docs/headband_before_ease.py`, `docs/under_eye_arms_before_hook.py`, and the 19 arm STLs this
replaced in `stl/before_ease/`. **Arms printed before this:** the forehead pods and rims are fine; they just
press 15 % harder than the new ones. Reprint `pod_bias` and the under-eye pair, which are new shapes.

## Shorter bias, 2026-12-08

Kai, 2026-12-08, on the PETG reprint: "you should have shortened the top electrode as well". Asked which one, he
picked "Middle bias, shorter still". So `pod_bias` goes from **28 to 24 mm**.

**28 was the floor for the arm as it stood.** Along it run the 13 mm clamp pad (the saddle clamps it there),
the 4.6 mm bend zone, the 3 mm rigid rib (`RIB_MIN`), then the snap land, r 7 round the stud. The land is cut back
to `LAND_T`, so it must not reach the rib or the zone. Going shorter takes three per-arm overrides, which leave
every other arm unchanged:

- **`land_r = 5.0`.** The land at its floor, `SNAP_BEAR_R`, what the lead's snap housing bears on. The 16.7 mm
  dome still covers it.
- **`rib_min = 1.0`.** A 1 mm rib in place of 3. On a stub it carries no spring root worth the name. The lead
  hole is on the pad.
- **`slot = 0`.** No electrode travel. The bias position doesn't need adjusting.

The land then starts 0.41 mm past the rib's end in the PETG set the plate prints.

**Below 24 the land would cut into the rib.** And the electrode can't come much closer to the band anyway: the 18 mm
dome's top edge is now 6.5 mm below the band's lower edge, where it was 10.5 at 28 mm.

| | 28 mm | **24 mm** |
| --- | --- | --- |
| bend zone (30 mm tube) | 13–17.55 | **13–17.59**, fold 16.6° |
| rib | 17.55–20.55 | **17.59–18.59** |
| land | r 7, 1.86 travel | **r 5, no travel** |
| spring left (PETG) | 7.4 mm | **5.4 mm** |
| beam stiffness, PETG (`spring_numbers.py`) | 6.2 N/mm | **14.2 N/mm** |
| one degree of extra fold | about 0.2 mm, 1.2 N | **about 0.15 mm, 2.2 N** |
| electrode | about 20 mm above the eye corners | **about 4 mm higher** |

**Folding:** still the 30 mm tube, folded **just to touching**: it is a stub, and the band presses it. With this
stiffness, over-folding shows up fast.

**Other sets:**
- The `petg_dry` set stretches the rib 0.9 mm (spring scaling), so its land meets the rib 0.5 mm early. The mesh is
  still closed, and it isn't on any plate.
- `pod_bias_pla` still can't reach its fold on the 30 mm tube (12.6° of 16.6°), as before.

**Files.**
- STLs rebuilt: `pod_bias_{petg,petg_dry,pla}`. All are closed, every edge shared by two faces. The old ones are in
  `stl/before_bias_24/`, and the generator before this change is `docs/headband_before_bias_24.py`.
- Both PETG plates re-sliced with `a1_process_arms_nobrim`: `v4_arms_dry_petg_a1` 1 h 22 m, 18.7 g, and
  `v4_arms_dry_undereye_petg_a1` 1 h 54 m, 26.7 g. `bed_grip`: every part is held.
- The old plates are `print/superseded/*.PRE-BIAS24.*`.
- The Fusion master still has the 40 mm `pod_bias`.
