# The eye's yaw link, bolted (2026-12-12)

![present rod and bolted link, in place](eye-yaw-link-bolted.png)

Kai, 2026-12-11: "Can you make a version of the on the gimbal, the long link, which makes it look across? Can you make
a version of that which that uses bolts instead of snap pins?" And 2026-12-12: "the crosslink, which it's the your
link. Could you print the new one of those and maybe a couple extra?"

**How that was read.** "The long link which makes it look across", "the crosslink" and "the your link" are the eye's
**yaw link** (the eye project calls it "Yaw link" / "Ball rod (printed)", print part `yaw_rod`). It runs from the yaw
servo's aluminium crank to the lever on the gimbal's yaw member, and turns the eye left and right. Today it has a
printed snap ball pin at each end. This version makes each joint with an **M2 cap screw** instead, and three are to be
printed (one to fit, two spare).

Built by `tools/eye_yaw_link_bolted.py`, checked by `tools/eye_yaw_link_bolted_check.py`, drawn by
`tools/eye_yaw_link_bolted_picture.py`. Files in `eye_links/`:
- `yaw_link_bolted.step`: link, crank button and both screws, in the eye's own frame, at rest;
- `yaw_link_bolted.stl`: the link, posed to print;
- `yaw_link_bolted_button.stl` and `yaw_link_bolted_button_tight.stl`: the crank button, two grades, posed to print;
- `yaw_link_bolted.json`: every number below, and the check's results.

**Why not `docs/yaw-rod-bolted.md`.** An earlier pass tonight (01:05) bolted the rod with an M2 nut pressed into each
end, a washer under each head, and an M2 x 8 at the lever. Kai has no M2 nuts, no M2 washers and no M2 x 8 on record,
and nothing can be bought. This version uses only M2 x 6 and M2 x 5 cap screws, which he has. That doc, its tools and
`hardware/print/yaw_rod_1212` are left as they were.

## What it is

| | present rod (v66, as printed) | bolted link |
| --- | --- | --- |
| lever end | ball Ø3.14 on a PLA neck r 1.0, split snap head | **the same Ø3.14 ball**, at the same place, with an **M2 x 6** run through it along y from the far (+y) side. The screw self-taps through the ball and neck into a 2.6 mm boss behind them and stops when its tip reaches the end of the blind hole. Its head floats 0.95 off the lever's far face |
| crank end | ball pin pointing −z, split head squeezed inside the 2 mm aluminium crank | **a printed button**: a flange under the crank and a crowned band (Ø3.22) through the crank's Ø3.30 hole. An **M2 x 5** from the front (+z) passes the link's Ø2.2 hole and self-taps into the button. It clamps the link to the button, never the crank |
| joint centres | lever (0, 0, −9.2), axis y; crank pin axis (36.32, −2.81), axis z | **the same.** The crank joint's centre is the aluminium crank's mid-plane, z −11.4. Length between centres 36.496 |
| bar | 1.6 (y) x 3.6 (z), 5.76 mm² | 2.61 (y) x 2.95 to 3.4 (z), at least 7.38 mm² |
| print | right-angled pins, tree supports | flat on its −y face, **no supports** |
| mass (PLA 1.24) | 0.40 g | link 0.45 g, button 0.03 g, plus two steel screws |

Nothing changes on the aluminium crank or the printed gimbal.

## Why each joint still has to tilt, and how far

The drive is an RSSR (`third_eye_compact.py`, header lines 47–70): the crank turns about z, the lever about the yaw
member's y, and that y tilts with pitch. The link's two screws are fixed in it at right angles, so when the gimbal
pitches the link has to twist between its ends. A ball takes that twist freely; a bolt in a hole takes it only as far
as its fit lets it tilt.

The source's "ball articulation needed 2.2 deg" is the swing at pitch 0. Over the whole range it is far more
(`eye_yaw_link_bolted_check.py`, yaw ±30 = `YAW_RANGE`, pitch ±25 = `PITCH_RANGE` in `compact_yawlink.py`, crank
−29.8 to +36.3):

| | degrees |
| --- | --- |
| crank joint, if the lever joint took everything | 3.1 |
| the lever joint then | 25.9 |
| the least the lever joint ever needs, whatever the crank does | 9.6 |
| lever joint needed if the crank joint is limited to 5 / 8 / 10 / 13 / 16 / 20 | 22.4 / 19.4 / 17.6 / 15.1 / 12.8 / 10.6 |

So the two joints share about 28° of twist, and no split leaves either one under 9.6°. A plain M2 shank in the 3.2
lever hole could tilt that far only with about 0.8 mm of slop, which is ±5° of gaze. That is why the lever end keeps the
ball and the crank end gets a crowned band. The screw holds each joint together; the printed ball or band is what
bears in the hole.

**What each joint is built to allow:** lever **20°**, crank **11°**, each with 0.15 kept off the tilted plate (lever
face cone, screw head, button neck and flange, link underside). The link's roll is free between those two limits. The
worst pose in the grid uses 0.89 of the allowance (balanced: crank 9.7°, lever 17.8°). Within the servo clamps in the
eye's `HANDOFF.md` §8 (pitch 68–112, yaw 62–118) it uses 0.59.

## The lever end

- **The ball is the present ball**: Ø3.14 at y 0, the lever plate's mid-plane, so it fits Kai's printed lever's Ø3.2
  hole exactly as the present rod does.
- **The screw runs through it.** M2 x 6 cap, along −y from the far side. Pilot Ø1.6, blind, ending at y −4.25:
  - it self-taps through the ball (2.4 of thread in a shell), the neck and 2.8 of solid boss;
  - its head's underside lands at y 1.75: 0.95 off the lever's far face;
  - the head is what keeps the lever on. With the length tolerance (±0.25) it still allows 18.5° before it touches.
- **Why the head floats instead of clamping something.** To bear on a shoulder, the shoulder would have to pass through
  the lever's hole, and at 18° of tilt the hole's edge comes within r 1.23 of the axis at y −1.3. There is no room for
  PLA round an M2 there. So the screw is held by its own thread in the PLA, and it stops where the blind hole ends.
  Nothing turns it: the lever turns on the printed ball, which is part of the link, not on the screw.
- **The neck** between ball and boss is r 1.05 (0.25 of PLA round the pilot). It is not a structural wall: the steel
  screw runs through it. That is below the 0.8 wall asked for, and it can't be more without losing the tilt.
- **The face toward the lever** is a cone (20° plus 0.15), so the tilted lever plate never meets the link. The ball's
  underside below 40° latitude is its tangent cone, so it prints without support.

## The crank end

- **The button** (a separate print, 0.03 g): flange r 2.3 under the crank, a crowned band Ø3.22 at the crank's
  mid-plane in its Ø3.30 hole, a neck r 1.25 above and below, and a flat top that bears on the link's underside.
- **The screw** is an M2 x 5 from the front (+z): head on the link's top (z −8.3), through a Ø2.2 hole in the link,
  self-tapping 3.3 into the button's Ø1.6 pilot. It pulls the button's top against the link. The crank sits between
  the link's underside and the flange with 0.49 each way at rest, so tightening can't clamp it.
- **It won't work loose**: the crank turns on the button's band, and the button is clamped to the link. The drag of the
  crank on the band (about 0.3 x 2.7 N x 1.6 mm ≈ 1.3 N·mm at a 2 g servo's stall) is far under what a snug M2 clamp
  holds by friction (about 30 N x 0.3 x 1 mm ≈ 9 N·mm).
- **The flange's bottom edge has a 0.45 x 45° chamfer**: with the link sat right down on the crank, the flange's
  outer corner comes nearest v66's printed cover bay.
- **Two grades:** `yaw_link_bolted_button.stl` (band Ø3.22, 0.04 a side in the Ø3.30 hole) and
  `yaw_link_bolted_button_tight.stl` (Ø3.27, 0.015 a side) in case the first prints loose. The band prints standing
  up, so it comes out close to size.
- **The flange's bottom is z −13.75**: clear of v66's printed cover bay and of the BC-EYE parts envelope (−15.72).
- **The neck** is r 1.25, 0.45 of PLA round the pilot, for the same reason as the lever's.
- The link's Ø2.2 hole lies along the bed in print, so its roof is a 45° teardrop pointing up (eye +y).

## Backlash

Gaze yaw moves 1/9.2 rad per mm along the link at either end (both arms are 9.2, ratio 1.00).

| joint | present rod | bolted link |
| --- | --- | --- |
| lever | ball Ø3.14 in Ø3.2: ±0.03 mm, **±0.19°** | the same ball: **±0.19°** |
| crank | split head squeezed in the Ø3.3 hole: no clearance, but a sprung fit along the rod | band Ø3.22 in Ø3.30: ±0.04 mm, **±0.25°**; tight grade Ø3.27: **±0.09°** |
| total | ±0.19° plus the head's spring | **±0.44°** (±0.28° with the tight button) |

Kai's printed lever hole probably comes out 0.1 small (3.1), which takes the lever's share to about zero, as now.

## Strength

The present rod's thinnest section is a pin neck: PLA r 1.0, 3.14 mm². Its bar is 1.6 x 3.6, 5.76 mm².

| section | present rod | bolted link |
| --- | --- | --- |
| bar, thinnest (sliced every 0.5 mm along x 4–33.5) | 5.76 mm² | **7.38 mm²** (+28 %), 2.61 thick everywhere |
| each joint's pin | PLA neck r 1.0: about 160 N in tension, 60 N·mm in bending | **a steel M2** (core Ø1.57, 1.93 mm²): over 1000 N, about 240 N·mm |
| what holds the joint together | the PLA split head's spring | the screw's head (lever) or a clamped M2 (crank) |

The printed collars round each screw (the lever ball's neck, the button's neck) are thinner than 0.8, but they carry
nothing the screw doesn't: the load goes from the hole into the ball or band, straight onto the steel.

## Printing

- **Link:** flat on its −y face (the face away from the lever), as `yaw_link_bolted.stl` is posed: z 0 to 6.06, the
  ball pointing up with its pilot vertical, the crank screw's Ø2.2 hole lying along the bed. Every downward face is at
  45° or steeper. 0.12 layers.
- **Button:** flange down, as posed. 3.76 tall, Ø4.6.
- **Supports none**, both. Outer brim 5 mm (nothing on either part is a print-in-place gap). 3 walls, 100 % infill
  (they are tiny and the ball and neck are all wall anyway), no ironing. Holes come out 0.1–0.15 small, which is what
  the self-tapping pilots want; the crank screw's Ø2.2 clearance hole may need a Ø2.2 drill turned by hand.
- Orca test slice (scratch, eye `process_thirdeye_smooth_0.12_noiron` with support off and 100 % infill, PLA Basic,
  Textured PEI): three links and five buttons (three standard, two tight), 11 m 51 s of model time, 1.50 g, no support. With tree supports on "auto" Orca
  still adds a few small trees, at the teardrop and near the ball; turn them off for these parts.

## Assembly

The order follows `eye-assembly-screws.md` and `eye-linkage-steps.png`. Only the yaw link's steps change.

**On the bench, first:**
1. Run an M2 x 6 into the link's ball from the top (the ball's end) until it stops, to cut the thread, and back it
   out. Run an M2 x 5 through the button from its top the same way. Turn by hand, slowly (PLA melts).
2. Check the M2 x 5 drops through the link's crank-end hole; if not, Ø2.2 drill by hand.

**Step 4 (servos and their drive parts), yaw servo out of the plate:**
1. Yaw servo at 90, the aluminium crank and horn on its spline, horn screw in (as now).
2. Push the button's band up through the crank's hole **from behind** (flange under the crank).
3. Lay the link on the crank from the front: its crank-end hole over the button, the ball pointing +y (toward the
   lever's side), its flat (−y) face toward −y.
4. **From the front (+z)**, M2 x 5 through the link into the button, 1.5 hex key, holding the flange. Snug: stop when
   the head seats and the link and button are one piece. The crank must turn freely between them and rock a little.

**Steps 5 and 6** as before: servo into its pocket with the link lying in its channel, plate onto cup.

**Step 7 (core in), before the back plate:**
1. Swing the link's lever end about 3 mm toward −y, drop the core in.
2. Push the ball into the lever's hole from the −y side.
3. **From the +y side**, through the eye hole from behind: M2 x 6 along −y into the ball's end, a 1.5 hex L-key with
   its short leg along y. Turn until it stops (the tip has reached the end of the hole). Don't force it past that. The
   head should stand about 1 mm off the lever. The earlier pass measured 24 mm clear on that side at this height
   (`yaw-rod-bolted.md`); turn the gimbal by hand for room.
4. Sweep yaw and pitch by hand and feel for binding. Then the back plate (step 8).

To take it apart: the lever screw with the back plate off; the crank screw only with the yaw servo out of its pocket.

## What was checked (`tools/eye_yaw_link_bolted_check.py`)

**Poses.** Yaw −30 to +30 in 7.5° steps and pitch −25 to +25 in 8.3° steps (63 poses), the crank angle solved from the
link's length at each. At every pose the link is checked at both ends and the middle of the roll its two tilt limits
allow (189 link poses), with the lids at three angles each (upper −5 / 22.5 / 50, lower −50 / −22.5 / 5, as
`eye_links_check.py`).

**Against.** The v66 solids (`Eye Mechanism Small` v66, the STEP in the eye's frame): yaw member and lever, gimbal ring,
eyeball pins, both lids, all four servos, the yaw horn (back stub filed, turning with the crank), the pitch horn, the
lid horns, sockets and links, and v66's printed front, back cover, hatch and board. And the master as Kai built it:
the oak front, oak plate and cup, the pitch seat, the 2 mm aluminium back plate, BC-EYE with its 4.5 parts envelope,
and the 2 mm aluminium yaw crank (`yaw_crank_flat.step`) in place of v66's printed one. Meshes are sampled about every
0.12 mm, the link every 0.05, so a figure can read up to about 0.06 high; an overlap is confirmed by a ray-parity test.

**The present rod** (v66 solid 28) runs through the same poses and rolls as a baseline.

Nearest approaches, mm (none overlap):

| pair | bolted link | where | present rod |
| --- | --- | --- | --- |
| ball in the lever's hole (the fit) | 0.028 | | 0.028 |
| band in the crank's hole (the fit) | 0.038 | | split head squeezed in it |
| link's face to the tilted lever | 0.141 | yaw 7.5, pitch −16.7 | **0.047** (rod body to the yaw member) |
| link's underside to the crank's top | 0.147 | yaw −22.5, pitch −8.3 | **0.000**: its bar sits on the aluminium crank |
| button flange / neck to the crank | 0.147 / 0.178 | yaw −30, pitch 25 | — |
| lever screw's head to the yaw member | 0.195 | yaw −15, pitch −25 | — |
| crank screw to the crank's hole | 0.427 | | — |
| **link to the gimbal ring** (nearest non-joint part) | **0.727** | yaw 30, pitch 25, x 26 | 1.198 |
| crank screw's head to the pitch horn | 0.891 | yaw −22.5, pitch 0 | — |
| link to the yaw servo | 1.026 | | 1.301 |
| button flange to the oak cup | 1.085 | yaw 30, pitch 25 | — |
| link to the upper / lower lid | 1.182 / 1.687 | yaw −30, pitch 25 | 1.244 / 1.730 |
| link to the oak plate | 1.210 | yaw 7.5, pitch −25 | **0.184** |
| crank screw's head to the oak plate | 1.275 | | — |
| button flange to BC-EYE's parts envelope | 1.662 | | — |
| v66's printed back cover (not in Kai's build): button flange / link / crank screw | 0.241 / 1.072 / 0.844 | | 0.082 |

**With each joint slid to its axial stops** (lever end ±: 0.78 toward the lever, 0.95 away; crank end 0.49 up or down;
yaw ±30 x pitch −25/0/25, both roll ends; the joint's own partner left out, since touching it is the stop):
- Kai's build: nearest 0.402 (link to the gimbal ring, crank end lifted, yaw 30, pitch 25), then the button flange to
  the oak cup 0.606 (link sat down on the crank), the crank screw to the pitch horn 0.694.
- v66's printed back cover: the button's flange **overlaps it by 0.24** when the link sits right down on the crank at
  yaw −30, pitch −25. Not an issue in the oak cup Kai has; only if the v66 printed cover came back.

**Kinematics** (`check.kinematics` in the json): link length 36.496 between centres, crank −29.8 to +36.3 for yaw ±30;
all 63 poses fit inside the two tilt limits, the worst using 0.89 of them (0.59 within the servo clamps).

**The STLs** (`stl` in the json, and re-read on their own): link 5616 triangles, buttons 3228 and 3348; each one
shell, every edge paired, no zero-area triangle (smallest 1.3e-4 mm²).

## Not done

- Nothing printed, fitted or tried. The ball and band fits are as designed, not as printed.
- The lever screw's in-place access (L-key from +y, through the eye hole) is from the earlier pass's mesh measurement,
  not tried. If it can't be reached, do that joint on the bench before the core goes in (same screw, same side) and
  put the link onto the crank with the core: the crank joint then needs the yaw servo out, so the yaw servo and core
  go in together.
- Holding the button while the M2 x 5 cuts its thread is fiddly; pre-cutting (step 1) is what makes it easy.
- Not put into the Fusion master, and the eye project's `third_eye_compact.py` still draws the snap-pin rod.
- The check takes the joints as points on each screw axis at the hole's mid-plane. The printed lever's real hole
  (its teardrop, its print shrink) and the real screw-length tolerance are not modelled.
