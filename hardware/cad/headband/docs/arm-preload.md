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
