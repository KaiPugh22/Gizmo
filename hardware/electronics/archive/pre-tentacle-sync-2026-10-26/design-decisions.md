# Tarot Crown — design decisions

Living record of the decisions that are settled, with the measurement or source behind each.
Written 2026-10-09.

---

## 1. Architecture (settled)

| Part | What it is | Why |
|---|---|---|
| **Third eye** | a **mechanical** eye. No display inside it. | An e-ink panel is flat, cabled and refreshes in hundreds of ms at best — it physically cannot be the moving part. A mechanical eye can move; a panel can't. |
| **E-ink panel** | displays the **tarot card** | A card changes once per reading, so a 0.3–2 s refresh is irrelevant. This is e-ink's ideal duty cycle: a static high-contrast image held with zero power. |
| **Wings** | swing out to obscure / reveal the eye, on **MG90S** | Large motion, needs torque not precision. |
| **Eye motion** | **DM-S0020** 2.1 g micro servos | See §4 — these are much weaker than any published mechanism assumes. |

This split is the right one and resolves what was previously a contradiction. Nothing fast is
asked of the e-ink, and nothing static is asked of the mechanism.

---

## 2. Electrode placement — for seeing where the eyes look

### The answer

**Lateral orbital rim, bilateral, centred on the frontozygomatic suture.**

Palpable landmark: the bony ridge at the outer corner of the eye socket, where the zygomatic
process of the frontal bone meets the frontal process of the zygomatic bone. There is a small
notch you can feel with a fingertip.

| | |
|---|---|
| **Pad centre** | 10–15 mm **posterior** to the lateral canthus |
| **Height** | at canthus height, ±5 mm (z ≈ 0 relative to the interpupillary line) |
| **From midline** | x ≈ **±48 to ±53 mm** on an average adult head |
| **Landmark in practice** | where a spectacle hinge sits |

### Why there, and not the forehead or the temples

- **It is bone.** No orbicularis oculi (which the canthi sit on), no temporalis (which the
  temple sits on). It takes 2–3 N of preload without discomfort and does not move when the
  wearer talks or smiles. Muscle under an electrode means EMG in the signal and a pad that
  moves when the face does.
- **Hairless on essentially everyone.**
- It is the **IFCN clinical standard's own preferred variant** — "move posteriorly toward the
  temples" is in the guideline specifically to escape the orbicularis.
- **Its sensitivity is the only figure that does not depend on a disputed model.** It is
  0.79–0.96× the canonical outer-canthi pair across every plausible falloff exponent (n = 1.0
  to 2.5) — a 1.2× spread. Every other candidate position swings by 3× to 8× depending on which
  model you believe, because homogeneous dipole models are measurably wrong near the orbit
  (the orbit is a conductive aperture in the skull, and models under-predict forehead positions
  by ~6×).

### Expected sensitivity

**12–17 µV/deg differential** central estimate; full range 6.3–32 µV/deg. Against a 120 µV
differential detection bar that is **~8° of gaze** (4° best case, 19° worst). A comfortable
voluntary glance is 20–30°, and EOG is linear to ±30°, so the pessimistic case still fits
inside a comfortable glance. **This is the only crown-reachable position of which that is true.**

### Positions considered and rejected

| position | µV/deg (central) | angle needed | verdict |
|---|---|---|---|
| **lateral orbital rim** | **15** | **8°** | **chosen** |
| lateral brow tip | 8.0 | 15° | second choice |
| temporal fossa / F9–F10 | 5.7 | 21° | **rejected**: pessimistic case is 86°, physically impossible |
| current Muse-mirror pads (AF7/AF8) | ~3.5 (measured) | ~34° | marginal — this is what Phase 1 measured |
| TP9/TP10, mastoid, in-ear | 1.4–2.2 | 15–18° at best, far worse typically | EEG only |

The temple-to-temple idea sketched in the netlist is rejected not because its central estimate
is bad but because its **downside is a dead feature** and the rim's is not.

### Cross-head beats same-side

A bipolar pair with one electrode on each side of the head is strongly better than two
electrodes on the same side. Measured: a left-ear-to-right-ear pair reached r = 0.81 against a
gold-standard reference where the best within-one-ear pair reached r = 0.52; an FEM study found
cross-head 15 dB more sensitive. So the gaze channel must span the head.

### What this does NOT give you

- **Continuous gaze angle: no.** Output discrete left / centre / right with an abstain.
- **Vertical gaze: no.** It shares a channel with blinks and cannot be separated reliably.
- **A deliberate horizontal glance as a gesture: yes**, from this position.

---

## 3. Layout — how far from the amplifier?

The question has two halves pulling in opposite directions, and the answer is that **distance is
the weakest of the three tools available.**

### 3a. The amplifier wants to be CLOSE to the electrodes

Electrode leads are high-impedance (dry pin contacts measure **65–120 kΩ**) and are therefore
excellent antennas. Every millimetre of unguarded electrode trace is pickup. So:

- Put the **ADS1299 as close to the electrode entry point as the mechanics allow** — target
  **under 30 mm** of trace from the FPC connector to the series resistors.
- Every electrode trace keeps its **GND_EEG guard either side plus a plane beneath** for its
  whole length (already specified in the netlist). A guarded 30 mm trace beats an unguarded
  10 mm one.
- The series resistors (R16–R23) sit **at the ADS1299 end**, so the current limit is between
  the flex and the silicon.

### 3b. The actuators want to be FAR — but distance is not the real lever

Three coupling paths, in order of how much they matter here:

**1. Mechanical / vibration — the biggest risk, and the one people forget.**
Phase 1 measured dry contact failing within ~20 minutes as pads dried, with electrode drift
(delta share 336–575 %) as the dominant failure. A servo bolted to the same structure as the
electrodes injects motion artefact straight into the measurement — not through the air, through
the plastic. **Mechanically decouple the eye assembly from the electrode carrier**: separate
structure, compliant mount, no shared rigid path to the pads.

**2. Current loops (magnetic).** Loop area dominates, not distance. MG90S stall current is
~700–900 mA. Keep servo supply and return as a tight pair with minimum enclosed area, never
running parallel to an electrode trace. Order-of-magnitude: a 1 nH mutual inductance with a
0.5 A step in 1 ms induces ~0.5 µV — tolerable against the measured 3.6–6.4 µV noise floor;
a sloppy 20 nH coupling gives ~10 µV, which is not. So the rule is *tight loops*, and only
then *distance*.

**3. Electrostatic.** Handled by the guard traces and the GND_EEG plane, which are already
in the design.

### 3c. The strongest tool is TIME, not distance

**Servo PWM is 50 Hz with 1–2 ms pulses. Its current envelope sits squarely inside the EEG
band (DC–40 Hz).** It cannot be filtered out — there is no frequency to notch that is not also
signal. The 50 Hz mains notch does not help, because what couples is the low-frequency motion
envelope, not the pulse rate.

So the architectural decision already in the brief is the one that actually works: **the
actuators are silent during a reading.** Radio, LEDs, haptic and servos all stop for the
baseline and reading phases. That buys more than any amount of board separation, and it is free.

Consequence: the firmware must enforce it, and `/crown/phase` already broadcasts the phase so
the actuator controller knows when to hold still. On this board it is enforced in *hardware*
too: every actuator sits on `VACT`, gated by the TPS22918.

**Update, 2026-10-16 — audio cut.** The bone-conduction whisper is gone, and with it the
MAX98357A. That removes the worst offender this section was written about: a class-D amplifier
is a switcher, and it was going to sit on `GND_MAIN` centimetres from a 24-bit front end with
microvolt inputs. Silencing it during a reading would have helped, but not having it at all is
strictly better. Audio remains possible as an off-board I2S module on the `J25` breakout.

### 3d. Practical layout rules

1. **Two ground domains, one tie.** `GND_EEG` and `GND_MAIN` meet only at NT1. Servo and LED
   return current must never cross into GND_EEG copper. (The review found 100 % of the EEG
   charge current returning through NT1 — size that tie or give the charger its own return.)
2. **ADS1299 within 30 mm of the electrode FPC**, guarded the whole way.
3. **Actuators ≥ 20–30 mm from electrode traces** (the boost is deleted — see §9), and never parallel
   to them. If the geometry forces proximity, cross at right angles.
4. **The eye sits on top of the electrodes — so put the eye's servos on their own bracket**,
   not on the electrode flex or its stiffener.
5. **Keep the radio clear.** The nRF antenna needs its ground-free keep-out and should not be
   buried under a servo or behind a metal gear train.

---

## 4. Servos — a problem to resolve before printing

| | DM-S0020 | MG90S |
|---|---|---|
| Torque | **0.2 kg·cm** @ 5 V | ~1.8–2.2 kg·cm |
| Speed | 0.08 s/60° | 0.1 s/60° |
| Size | 16.2 × 8.2 × 16.5 mm | 22.5 × 12 × 22.5 mm |
| Mass | 2.1 g | 9 g |
| Gears | POM plastic | metal |
| Current | 35 mA run, 4 mA idle | ~700 mA stall |
| Voltage | **4.8–6.0 V**, 5.0 V recommended | 4.8–6.0 V |
| Travel | 180°, PWM 500–2500 µs | 180° |

**Two problems:**

1. **Torque.** Every published animatronic eye mechanism is drawn around the SG90/MG90S 9 g
   class. The DM-S0020 has roughly **a tenth of the torque**, through plastic gears. Adequate
   for an eyelid; likely to stall or strip driving an eyeball through a pushrod linkage.
2. **Voltage — there is no 5 V rail any more.** Removing USB removed `VBUS`. `VSYS_MAIN` is
   the bare cell at **3.0–4.2 V**, below the servo's rated minimum. A digital servo
   under-driven loses torque roughly with voltage and can misread pulse timing entirely.

**[SUPERSEDED 2026-10-16 — the supply is now an external powerbank, so 5 V arrives and the
boost is deleted. The gating argument below still stands; the converter does not.]**

**The same fix serves both actuator subsystems:** add a **boost converter to 5 V on the MAIN
domain**. The WS2812 LEDs need it too — they are already marginal at cell voltage, and `U13`
currently level-shifts LED data to a "5 V" that does not exist. MAIN is already the noisy
domain isolated behind NT1, so a switcher there costs nothing on the measurement side.

---

## 5. Open questions

- Which eye mechanism. Research in flight; the de-facto standard is Will Cogley's, free and
  open, but drawn for 9 g servos. Needs either modification or a stronger servo.
- Whether the eye should move at all, or only blink. If only lids move, the 2.1 g servos are
  fine and the torque problem disappears.
- Boost converter part choice and where it sits relative to the AFE.
- The gaze montage still needs its go/no-go measurement: `crown eye --calibrate`, read as
  **double** the previously stated bar (the code reports half the bipolar differential).

---

## 6. Eye mechanism — minimise DEPTH, width is free

The eye sits on the forehead above the electrodes. Depth is the binding constraint: it sets how
far the piece protrudes, and — more importantly — how far the mass is levered off the head.
A shallower eye rocks less, and rocking is what moves dry electrodes.

### Depth budgets, 30 mm visible eye

| architecture | depth | how |
|---|---|---|
| classic yoke, servos behind | **~50 mm** | 30 mm ball + ~5 mm rotation clearance + 17 mm of servo standing behind it |
| yoke, servos beside | **~35 mm** | same ball, but the servos move out to the sides where there is room |
| **spherical-cap shell on a ring track** | **~17 mm** | no ball at all — see below |
| lids only, flat iris | ~8 mm | if the eye does not need to point |

### The technique that wins: a spherical cap, not a ball

A full eyeball is mostly wasted volume. Only the front cap is ever visible, so replace the ball
with a **thin shell** - a spherical cap - riding on a concentric ring track behind it. The
rotation centre stays where the ball's centre would have been, so the motion looks identical,
but the material behind the visible surface is gone.

**The shell must be LARGER than the aperture.** A shell the same size as the hole would expose
its own edge as soon as it rotated. So:

```
pupil travel   = R * theta            = 40 mm * 15 deg = +-10.5 mm
shell chord    = aperture/2 + travel  = 15 + 10.5      = 25.5 mm  -> 51 mm shell
shell sagitta  = R - sqrt(R^2 - (chord/2)^2)
               = 40 - sqrt(1600 - 650)                 = 9.2 mm
```

Depth stack for a **30 mm visible aperture, R = 40 mm, +-15 deg**:

| layer | mm |
|---|---|
| shell sagitta (the only curved part) | 9.2 |
| shell wall | 1.5 |
| running clearance | 1.5 |
| ring track and bearing | 3.0 |
| backplate | 2.0 |
| **total** | **17.2** |

Rotation range is the dial that trades against depth:

| range | shell | depth |
|---|---|---|
| +-15 deg | 51 mm | 17.2 mm |
| +-10 deg | 44 mm | 14.6 mm |

Width is unconstrained here, so the shell being twice the aperture costs nothing.

CORRECTION to an earlier draft of this note: it claimed ~13 mm, derived from a 2.9 mm sagitta.
That arithmetic was for a 30 mm chord, which cannot rotate behind a 30 mm aperture. 17.2 mm is
the honest figure.

### Servo orientation matters as much as the mechanism

DM-S0020 is **16.2 × 8.2 × 16.5 mm**. Its thinnest dimension is **8.2 mm** — so lay it with that
face parallel to the forehead and it contributes 8.2 mm of depth, not 16.5. Mounted laterally,
out beside the eye where width is free, it fits inside the shell's own depth budget and adds
nothing.

Same for the MG90S on the wings: **22.5 × 12 × 22.5 mm**, so 12 mm is its thinnest axis. Lay
them flat and push them outboard.

### If keeping a yoke

It can still be made shallow: orient **both axes in the plane of the forehead** — pan vertical,
tilt horizontal, both lying parallel to the face — and drive each with a lever extending
sideways rather than a pushrod going backwards. Depth then reduces to ball plus bearing, ~35 mm.
The Enza3D design is a yoke built for small coreless servos; the question to answer from its
assembly video is whether its servos sit behind the ball or beside it.

### Cable/tendon drive — the escape hatch

If depth is still over budget, the servos do not have to be at the eye at all. Tendons let them
live on the crown band entirely, and the eye assembly collapses to shell plus track. Cost:
tendons need pretension, they stretch, and they only pull — so each axis needs either two
tendons or a return spring.

### Consequences for the rest of the design

- A shell eye cannot show the back of the eyeball, and its rotation range is bounded by the
  track. For a mystical third eye that reads better, not worse.
- Lids on a shell eye ride the **same spherical surface** — a rotating outer shell is the
  natural lid, adding ~2-3 mm, and it is exactly what the 2.1 g servos can drive.
- Shallower is also lighter and better balanced, which directly protects the EEG measurement.

---

## 7. PCB layout — how close can power and the MCU be to the ADS1299?

**There is no published minimum separation, and distance is not what protects the front end.**
TI's layout guidance gives *maxima* — get the support parts close — and says nothing about
keeping the MCU away, because the mechanism that ruins an EEG front end is a shared or
badly-routed return path, not proximity.

Calibration point: commercial 8-channel ADS1299 boards put the AFE, MCU and all supplies inside
roughly a 60 mm square and work. On a 45-55 mm board nothing is too close by distance alone.

### Maxima — these must be CLOSE (the real constraints)

| node | distance | why |
|---|---|---|
| **VREFP caps (C20, C21)** | **≤ 3 mm**, same layer | the most sensitive node on the chip; its noise multiplies into every channel |
| AVDD-AVSS 1 uF, AVDD1-AVSS1 1 uF | ≤ 3 mm, same layer | per datasheet |
| DVDD decoupling | ≤ 3 mm | |
| VCAP2-4 (1 uF) | ≤ 5 mm | |
| VCAP1 (100 µF **tantalum**) | ≤ 10 mm | not ceramic: class 2 is piezoelectric and noisy on VCAP1 on a moving head (SBAS499C §11) |
| electrode series R (R16-R23) | at the chip end | keeps the current limit between flex and silicon |

TI: place the decoupling capacitor **close to the device pin, in the same layer**, with short
wide traces or polygons and multiple vias to the plane - the objective is minimum parasitic
inductance. And explicitly: do **not** fit capacitors between the domains (AVDD-DGND or
DVDD-AVSS).

### Practical minima — keep these away, in priority order

| aggressor | keep away | the actual rule |
|---|---|---|
| **LM27762 charge pump (U6)** | ≥ 10 mm from VREF and the input traces | **loop area, not distance.** The flying cap C9 loop is the only switcher in the clean domain - keep that loop under ~5 mm of total path |
| ~~servo/LED boost (MAIN)~~ | *deleted 2026-10-16* | no switcher remains in the MAIN domain. The LM27762 charge pump is still in the clean domain - see section 9 |
| nRF52840 + SPI traces | ~10 mm is comfortable | the hard rule is **never route digital under or across the analog section** |
| nRF antenna keep-out | ADS1299 not under it; 10-15 mm | the antenna needs ground-free area regardless |
| servo motors themselves | see section 3 - **mechanical** decoupling matters more than electrical |

### What actually protects the measurement, ranked

1. **The two ground domains meeting only at NT1.** This does more than every distance above
   combined. Place NT1 physically where the domains meet - near the charger and connector - and
   size it for the charge current it carries.
2. **Guarded, short electrode traces.** A guarded 30 mm run beats an unguarded 10 mm one.
3. **Tight loops on anything that switches**, in both domains.
4. **Actuators silent during a reading** (section 3c). Servo PWM energy sits inside the EEG band
   and cannot be filtered out, so this is worth more than any layout choice.
5. Distance, last.

### The practical floor

Put the ADS1299 as close to the electrode FPC as the mechanics allow (target < 30 mm of trace),
then place its decoupling within 3 mm, then put everything else wherever it fits - keeping only
the charge pump's loop tight. (The boost converter that used to need the far end of
the board is deleted — see §9.)

---

## 8. Wiring the electrodes — what matters and what does not

**Decoupling does nothing for electrode noise.** Decoupling shunts supply-rail noise to local
ground; electrode noise arrives on the signal path. Four separate problems, four separate fixes:

| problem | fix |
|---|---|
| supply-rail noise | decoupling (already in the design) |
| **pickup on electrode leads** | guarding + a **differential input filter** |
| return-path contamination | the GND_EEG / GND_MAIN split at NT1 |
| in-band interference (servo PWM, LED current) | **timing** - actuators silent during a reading |

### Connectors: JST and hand-soldering are fine

The ADS1299 input impedance is of order **1 GOhm** and the series resistors are 100 kOhm. A
connector contributes a few hundred milliohms of contact resistance - a divider error of about
one part in 10^9. **Contact resistance is not a concern**, which is counter-intuitive for
anyone expecting electrode wiring to be delicate about it.

What does matter is mechanical:

- **Triboelectric / microphonic pickup.** A flexing cable generates charge; on a 100 kOhm
  source that is microvolts, i.e. at the measured 3.6-6.4 uV noise floor. This is the real
  reason electrode leads feel sensitive. Fix mechanically: bond the run down, strain-relieve at
  both ends, no loose flying wire inside the crown.
- **Thermoelectric EMF.** Dissimilar-metal junctions give ~1-3 uV/K. Slow, so the 8 s running
  median in the EOG path removes it. Not a problem.
- **Keep differential pairs together.** Route the two halves side by side so they see the same
  interference and the CMRR rejects it. Separating them converts common mode into differential,
  which cannot be recovered.

The FPC (J20) is preferable to discrete wires for exactly these reasons: mechanically stable,
and the guard traces run alongside the signals.

### The LEDs: current, not data

WS2812 data is 800 kHz - far above the 1-40 Hz band and filtered out. The concern is **current**:
up to 60 mA per LED at full white, so ~240 mA for four, switching inside GND_MAIN. Any of that
sharing copper with GND_EEG appears as a differential error. That is a layout problem solved by
the NT1 split, not a decoupling problem. And the LEDs are dark during a reading regardless.

Still: cross LED_D0 at right angles to electrode traces, never parallel.

### The one change to make: fit the input filter

**C34-C41 are currently DNP**, so electrode leads run unfiltered into the ADC. Fit the filter,
in the **differential** form TI prefers:

```
C89-C96   4.7 nF C0G       across INxP-INxN   (NOT to ground)   [was 2.2 nF; see netlist sec 5]
```

With 100 kOhm on both legs that is a 169 Hz differential pole at 4.7 nF (360 Hz at the original 2.2 nF) - clear of the band, well below
f_MOD. The datasheet is explicit that a differential capacitor shunting the inputs is preferred
over individual capacitors shunting to ground, because mismatched to-ground capacitors convert
common mode into differential. Flagged independently by the pass-2 netlist review and the
electrode placement research.

---

## 9. The actuator power budget (rev 2026-10-16 — external powerbank)

> Rev 1 of this section was written for a single Li-Po cell and a boost converter.
> The supply is now an **external USB powerbank**, so the boost, charger and
> protection chain are deleted. The binding constraint moved, and so did the
> failure modes. Rev 1 is recoverable from `netlist.pre-powerbank.txt`.

### The budget

| state | VACT @ 5 V | drawn from the bank |
|---|---|---|
| baseline / reading (`ACT_EN` low) | **0 mA** | ~20 mA (MCU + BLE + ADS1299) |
| rail live, nothing commanded | ~36 mA | ~56 mA |
| **realistic peak — the design point** | **~1.0 A** | ~1.05 A |
| **firmware-enforced ceiling** | **1.2 A** | ~1.25 A |
| unmitigated worst case | 2.98 A | ~3.0 A |

No boost means no conversion loss, so VACT current ≈ bank current. That part got
simpler and more efficient.

### The limits now, lowest first

1. **`U21` TPS22918 — now the binding part.** 2 A is `IMAX` in *absolute maximum
   ratings* at 70 °C, not a rating to design to, and the part has **no current
   limit, no short-circuit protection and no thermal shutdown**. Treat ~1.5 A as
   the continuous ceiling and keep the firmware budget at 1.2 A.
2. **The powerbank's own OCP** — typically 2–3 A per port, which sits *above* U21's
   2 A absolute maximum. So the bank will not save U21; the firmware budget and `F1`
   have to.
3. **The USB-C connector and cable** — 3 A rated.

The DW01A/FS8205A trip that used to be the limit is gone, along with its worst
property: it took the *entire crown* dark when it opened.

**`F1` — decided 2026-10-18:** a low-resistance PPTC in the 3 A hold class, hand-fitted
on a footprint that takes both 1812 and 1206. A PPTC trips near 2x its hold current, so
any value that survives the 1.2 A firmware ceiling trips far above `U21`'s 2 A absolute
maximum: **`F1` protects the cable, connector and copper, not `U21`.** `U21` is protected
by the firmware budget, `PWM_OE`, and a first bring-up on a **current-limited bench
supply** rather than a real bank. The alternative (a ≈1.1 A part) nuisance-trips inside
the ceiling and latches the whole crown dark mid-performance, which is worse. Its
resistance (≈40 mΩ for a 3 A part) is a term in the sag budget below.

**`D22` TVS — decided 2026-10-18:** a 400 W SMA, 5.0 V standoff, unidirectional diode
(MDD "SMAJ 5.0 A", LCSC `C113952`, +$1.50), machine-placed at the inlet ahead of `F1`.
Honest limits: it soaks cable ESD and clamps a stuck or faulty higher-voltage source, and
caps a hot-plug ring at roughly 7–9 V (breakdown 6.4–7.07 V; 9.2 V at 43.5 A). It
**cannot** hold the `LM27762` under its 5.8 V absolute maximum, because a clamp that low
would conduct at the 5.5 V USB allows. What really protects the `LM27762` is damping:
with `SW1` closed the 10 µF bulk heavily damps the ring, and with `SW1` open the
`LM27762` is not connected. So **plug in with `SW1` closed.** Part figures are from the
JLC parts library, not the MDD datasheet.

**`3V3_MAIN` — decided 2026-10-18:** a third `ME6211C33M5` (`U23`, same LCSC code, no new
part number) off `V5`, referenced to `GND_MAIN`, powering the PCA9685, the level shifter's
A side and the status LEDs. Previously their supply current returned through `GND_MAIN`
and crossed the `NT1` join into the clean domain. I2C pull-ups stay on `3V3_MCU`.

### There is no buffer behind the servos

Deleting the cell removed the thing that absorbed servo steps. They now pull straight
through the cable. **The 66 µF on `VACT` does not buffer them**: C·ΔV/I at 1 A and a
250 mV dip is only ~16 µs. It exists to tame turn-on inrush and fast edges; the
stagger rules below are what actually protect the rail.

**Sag budget** — *my estimates; the cable and fuse figures are the least certain*:

| term | at 1.0 A | at 1.5 A |
|---|---|---|
| bank output | 4.75–5.25 V (USB `vSafe5V`; good banks sit at 5.0–5.2 V) | same |
| 1 m USB-C cable, round trip (100–250 mΩ) | 100–250 mV | 150–375 mV |
| `F1` polyfuse (40–120 mΩ, unspecified) | 40–120 mV | 60–180 mV |
| `U21` `R_ON` (52 mΩ typ, ~71 mΩ max hot) | 52–71 mV | 78–107 mV |
| `SW1` | **0** — moved out of the path, see below | 0 |
| **`VACT` lands at** | **≈ 4.5 – 5.0 V** | **≈ 4.2 – 4.9 V** |

**Read that plainly: at the 1.0 A design point `VACT` is not reliably inside the
4.8 V minimum.** An earlier version of this section said ~4.6–4.7 V "is fine"; it is
below the 4.8 V spec by the section's own arithmetic. It is in spec only with a bank
that holds ≥5.1 V, a short thick lead, and a low-resistance `F1`. Servos generally
keep turning down to about 4 V with reduced torque, and the vendor tables for the
DM-S0020 genuinely disagree (some list 3.7–5.0 V, others 4.8–6.0 V), so expect
*reduced torque, not failure* — but **measure it**, don't assume it.

- **Use a short (~0.3 m), thick (20 AWG) USB-C lead.** The single biggest lever in the
  piece, and free.
- Prefer a bank that holds 5.1–5.2 V over one that sags toward 4.8 V.
- **`U21.VIN` now taps `VBUS`, ahead of `SW1`**, so the slide switch carries only the
  logic rails (tens of mA) instead of the whole 1–1.5 A actuator current. Common bin
  slide switches are rated ~0.5 A. With `SW1` open and the bank plugged in, `VACT`
  still cannot come up: `R11` holds `ACT_EN` low while the MCU is unpowered.

### Firmware rules — now load-bearing twice over

- At most **two servos in motion** in any frame.
- **Staggered starts** via the PCA9685 — never a simultaneous five-servo command.
- A **brightness cap** on the LED chain holding it under ~250 mA.
- **Never a wing move during an e-ink refresh.**
- `U22.OE` on `P1.07` is the hard kill.
- **Full e-ink refresh on every boot**, never a partial update first: after a power
  cut (a tugged cable now kills the board instantly) the panel's previous-frame RAM
  is invalid and a partial refresh cannot repair it. Always issue deep-sleep after a
  refresh.
- **Sweep the wings to a home position on boot**, and give them a gravity rest
  position that cannot foul the eye.
- The low-voltage cutout reads `VBUS_SENSE` (`P0.04`) and acts on **cable sag**, not
  state of charge. Hysteresis (trip 4.5 V, release 4.8 V, latched for a card cycle),
  sampled only while `ACT_EN` is low. `R7` now taps `V5`, so the divider dies with
  `SW1` — it used to hold `P0.04` at 2.5 V with the MCU unpowered, forward-biasing
  the pad's ESD diode and back-feeding `3V3_MCU` whenever the crown was switched off
  but still plugged in.

### What the measurement is, and isn't, protected from

**Corrected 2026-10-18.** An earlier version of this section said there was "no
switching converter anywhere on this board". That was wrong. The boost is gone, and
with it the worst offender — a converter idling in pulse-skip mode beside the front
end, whose bursts are low-frequency and broadband, landing in the EEG band. But the
**LM27762 is a switched-capacitor converter**, it sits in the *clean* domain feeding
the ADS1299's ±2.5 V rails, and it always was the one switcher. (One reviewer also
reports it enters a pulse-skipping mode at the ADS1299's light load; I have not
verified that against the datasheet.) So keep section 7's discipline rather than
relaxing it: flying-cap loop under 5 mm, reservoir tight to the pin, and the part well
away from `VREFP` and the electrode input traces. What the powerbank change removed is
every switcher in the **MAIN** domain.

A powerbank is **mains-isolated**, so there is no mains leakage path to a wearer's
scalp. **Do not charge the powerbank while the crown is worn.** It also floats exactly
as a cell does, but the floating island now includes the bank and its lead, so:
**strap the bank to the wearer** (inside the costume, lead short and bundled against
the body). A bank sitting on a table near mains wiring changes the common-mode
picture for the worse. *(One reviewer's argument; not measured.)*

### The one new problem the powerbank brings

**Auto-shutoff.** Banks cut off below roughly 30–200 mA; this crown draws ~15–25 mA
during a reading. The fix is `J1`'s **CC pull-downs** (Rd = 5.1 kΩ ±20%, built as
2k+2k+1k from shared reels, one per CC line) so the bank detects an attached *sink*
rather than inferring one from current draw. Dual Rd is correct for a receptacle.
This only works from the bank's **USB-C port with a C-to-C lead**; an A-to-C lead
presents no CC, so the bank is back to judging by current.

**Test the actual bank before show night:** 20 mA load, ten minutes, and again with the
bank near empty (some banks' timers change). **Fallback, corrected:** an earlier
version put a 100R keep-alive on `VACT`. That was wrong — `ACT_EN` is low for the
whole baseline and reading, so it drew 0 mA in the one window it exists for. The
footprint `R59` is now **100R from `V5` to `GND_MAIN`, permanently connected**
(DNP; fit by hand only if the bank test fails). A *constant* DC load returning
straight to the USB ground injects nothing into a microvolt measurement — what
corrupts it is a *changing* load, which is why a pulsed keep-alive stays rejected.
Cost: ~250 mW, and the bank empties a little faster.

### Still unspecified

The powerbank itself, and the cable. Both now affect servo torque directly.


### Correction: VCAP1 is a tantalum, not five ceramics (2026-10-18)

An earlier revision swapped the 100 µF tantalum for five 22 µF X5R ceramics to save a
part number and called it "better, not a compromise" because of lower ESR. **That was
wrong for this board.** SBAS499C §11: *"in systems where the board is subjected to high-
or low-frequency vibration, install a nonferroelectric capacitor, such as a tantalum or
class 1 capacitor (C0G or NPO). EIA class 2 and class 3 dielectrics such as (X7R, X5R,
X8R...) are ferroelectric. The piezoelectric property of these capacitors can appear as
electrical noise... When using internal reference, noise on the VCAP1 node results in
performance degradation."* This board sits on a moving head. `C16` is now an AVX
`TAJB107M010RNJ` (`C7196`, 100 µF, 10 V, case B), and `C101`–`C104` are deleted. Same
reasoning is why `C89`–`C96` are C0G. The other VCAP and VREF caps are also class 2
ceramics; the datasheet singles out VCAP1, and `C20` (0.1 µF) could go C0G cheaply.

---

## 10. Blink detection on the custom board (from the Muse tests, 2026-10-21)

The Muse is a stand-in, but its blink problem is a general one and the lesson transfers.

**A blink's electrode pattern depends on the reference, and cannot be used as a gate.** On one Muse
the same blink appeared as forehead +80 µV / ears ≈ 0 one day, and forehead +25 µV / ears −300 µV the
next, because the reference electrode (Fpz, between the eyebrows) itself sees the blink to a degree that
depends on how it is seated. A rule like "the forehead must dominate the ears" failed on a clean,
physically valid blink.

**Use a reference-free difference.** With every channel measured against one reference,
`(forehead) − (ear)` cancels it exactly. The channel map in `netlist.txt` already carries `E_AF7`,
`E_AF8`, `E_TP9` and `E_TP10`, so the same detector (`software/crown/processing/blinks.py`,
`detect_blinks_reference_free`) ports directly **provided the ear/temporal electrodes are kept**. Dropping
them for a forehead-only montage would remove the one thing that makes the blink trigger robust.

**Gate on head motion, not topography.** The board has an LIS3DH; the gyro-style rotation gate used
here maps onto its accelerometer (a rotation gate needs a gyro, which the LIS3DH lacks; use the accel
derivative instead, and re-measure the threshold: the Muse's 25 °/s figure does not transfer).

**Gaze is a separate and so far negative result.** On the Muse, `(AF8 − AF7)/2` gave a 2.4 µV swing
against a 60 µV pass bar. `CH7` (the lateral-orbital-rim bipolar pair, in `netlist.txt`) is the one
untested route to gaze, and nothing about the Muse result says whether it works.

**What is still unvalidated** (see `MUSE_TEST.md`): precision on a real eyelid. A held closure turned out
not to measure as a *long* blink on the Muse (only the re-opening shows), so the seal is now a double
blink (13 of 14 cued doubles sealed, one wearer). The jaw clench is not validated and no longer seals.
