# Tarot Crown — design decisions

Living record of the decisions that are settled, with the measurement or source behind each.
Written 2026-10-09. Brought in line with netlist v2 (single rigid board) and the 2026-10-26
Tentacle sync, including that day's six-servo / 5 V 2 A power budget, the breadboard
headers `J27` / `J28`, and the user's later call that every wire connector is a hand-fitted
2.54 mm header (electrodes on female sockets, male headers for everything else), the
2026-10-30 call that the four eye servos share one 6-pin header, `J22`, and the same day's
call to use 0201 wherever possible (§11): superseded statements are marked as such, not
deleted.

**2026-11-01: stones are plain on/off LEDs on a 6-pin header.** Four PCA9685 channels each drive half of a dual N-FET (`Q1`, `Q2`), with a 150R on the board for each LED, replacing the WS2812 chain, `U13`, `R15`, `C66` and the `P0.06` data line. The on-board status LEDs `D18`-`D20` and `R48`-`R50` are gone too, and `D1` stays as the power LED. The stone power figures and WS2812 notes further down this file are history. Nothing shows "reading in progress" now, because the stones are off with `VACT` during a reading.

**2026-11-02, latest: power input values adopted with one check failed (owner decision).** Installed at 19:55, same lands and same nets: `C12` and `C111` 22 µF 10 V X5R 0603 `C86295`; `C117` and `C118` 10 µF 6.3 V X5R 0402 `C15525`; `R78` 1.1 Ω 1% 250 mW 1206 `C17890`; `R79` 0.47 Ω 1% 250 mW 1206 `C327076` (backup `C168607`, 100 ppm; avoid `C28320`, 800 ppm); `R76` and `R77` 10 Ω 0402 `C25077`; `C115` 10 µF 6.3 V 0402. `C109` stays 1 µF. `F1` is BHFUSE BSMD1812-300-16V, `C883162`, 3 A hold, fit `JLC`. This replaces the entry of the same day that said "no part changes": its peaks came from one fixed loop and were not a ceiling, because peaks depend on the whole loop and not just the cable.

*Result, all modelled.* Everything modelled passes at 5.0 and 5.25 V. The tightest case is pad 12 at 5.744 V when `U21` opens at 2 A: 56 mV of margin, 53 mV with every part free in tolerance. At 5.5 V an ordinary bank (5.627 / 5.569 / 5.595 V) and a stiff bank (5.822 / 5.276 / 5.323 V) pass plug-in, but adverse capacitors with thick wire do not. Failing rows at 5.5 V, as `VBUS` / `V5` / pad 12 in volts against 6.0 / 5.8 / 5.8: plug-in on an ideal source 5.904 / 5.777 / 5.836 (pad 12 over by 36 mV in 7 of 18,000 configs); re-plug on a stiff bank with regulator 5.890 / 5.739 / 5.812 (pad 12 over by 12 mV in 2 of 7,776); re-plug on an ideal source 6.037 / 5.874 / 5.959; one contact bounce 6.038 / 5.872 / 5.958; two to four bounces 6.038 / 5.924 / 5.958; `U21` opening at 1.45 A 6.014 / 5.872 / 5.929, 20 AWG only; `U21` opening at 2 A 6.202 / 6.012 / 6.094, 20 AWG only, `VBUS` from 1.08 m (22 AWG passes at 5.938 V, pad 12 5.771 V). No same-land value clears the 2 A case. Firmware that drops `ACT_EN` only after motion stops would avoid it; no firmware exists yet, so this is a requirement. Bank models are assumed, not measured. The scope test on the real bank and cable stands, and it is pass or fail at the pins: `U21` VIN 6.0 V, `U6` VIN 5.8 V, pad 12 5.8 V. The full table is in netlist §1 under `VBUS_RAW`.

*Decision.* These values were adopted although the confirm check failed one of its three tests, "nothing realistic is worse". With a rebounding bank model `VBUS` rises by up to 104 mV in 18 % of 9,985 configs and falls in 16 %, but the highest peak in that set barely moves (5.480 to 5.483 V), far under every limit, and the values turn the 5.25 V `U21` 2 A case from a fail (6.099 V) into a pass (5.873 V). Costs accepted: inrush charge 238 µC nominal against 135 µC; one extra JLC line, $1.50; deeper droop on a weak bank (4.65 to 4.51 V, 4.10 to 3.69 V and 3.54 to 2.94 V on the 44 µF models); `R78` drop 0.11 V at 100 mA; about 25 µC of `C118` charge crossing NT1 per plug-in. `R78` and `R79` pulse ratings are estimated, not confirmed: 513 µJ and 258 µJ per plug-in at 5.5 V, worst corner, `R79` 305 µJ with up to three bounces. That is a bench item if plug-in cycling matters. The `R79` valley is wider but not gone: 1 % of `R79` still moves the stiff-bank peak 19 mV, so do not substitute `R79` casually. Pad 12 gets worse than the interim values by up to +156 mV on re-plug, and not only on an ideal source. The worst cable length moved again: the plug-in hump is at 1.18 m, and at 5.5 V the top is now 5 m.

**2026-11-02: one wearer rule.** With J6 in, only a bank that is not charging goes on J1, and nothing goes on J18. Anything else means J6 out and the crown off the head first. Confirmed in `nets.csv`: `U25` and `U26` sit on the skin side of the 100k legs, so above about 7 to 9.5 V they bypass the series resistance, and the legs are no barrier to a mains fault on `GND_EEG`. The firmware host check is a convenience, not a barrier. Netlist §6 has the figures.

**2026-11-02: USB sink capacitance.** The board does not meet the 10 µF limit these notes said it met: 21.5 µF effective at 5 V including `C115` (19.1 µF without), 75.1 µF nominal in total. Accepted for bank-only use when worn, plus bench programming with J6 out, where a computer port may show droop or an over-current event (netlist §10). A live USB-A port is the other place it could show. Try the real bank for hiccup on plug-in.

**2026-11-02: add-on limits.** `J18` pin 1: about 100 mA continuous, limited by `U4`'s heat, about 83 mA with `R59` fitted, on the SOT23-5 figures and `U4`'s real load, not the 250 mW and 60 mA of an earlier note. Heavier loads go on `VACT` and `GND_MAIN` at `J24` pins 5 and 6: §3c has the rule. Do not swap `U4` to a TLV755 or TLV757 without rechecking plug-in peaks: their input limit is 6.0 V against 6.5 V.

**2026-11-02: `U12` removed; card art in internal flash.** External flash is gone with QSPI. 78 flat 1-bit images fit in internal flash: 369 KB at 128 × 296, 319 KB at 128 × 256, 390 KB at 200 × 200. About 150 images fit if firmware takes about 300 KB of the 1 MB, about 100 in the 788 KB application slot of the UF2 layout. The panel is a 2.9 in 128 × 296 four-colour unit with a refresh of about 33 s, not the 1.54 in 200 × 200 these notes describe (netlist §7). At 2 bits per pixel 78 colour cards are 739 KB raw and do not fit, so colour art is run-length coded, about 1.5:1 or better into roughly 488 KB, and `U12` stays out. Flat art should manage that and dithered art may not. Not yet measured.

**2026-11-01: no power switch, and a shorter board.** `SW1` is deleted: the crown is on whenever USB is plugged in, and unplugging is the off switch. `R78` now sits straight on `VBUS`. Every plug-in therefore reaches `U6`, so the hot-plug scope test is a must, not a nice-to-have. Notes below that talk about `SW1` positions are history. The owner's manual pass aims at about 45 x 35 mm with H1 and H2 removed. *[2026-11-02: the board is 45 x 35 mm, and H1, H2 and H3 are all on it.]* The routing proof and the layout notes written for 45 x 45 no longer apply to that layout.

**2026-11-01: J22 pins moved so the two MG90S wing servos plug straight in** on stock 3-pin plugs, side by side on pins 1 to 6, in the hobby-servo order signal, +5 V, GND. The eye group takes pins 7 to 12. Still 3 +5 V, 3 GND and 6 signals. The four eye servos cannot do the same: six stock plugs need 18 pins.

**2026-10-31, later: BC-EYE.** 45 x 45 mm, single-sided assembly, one 2x08 electrode socket with the GND row at the edge, one 2x06 servo header, one 2x05 programming and expansion header, SW2 gone, right-angle SW1 on an edge. Electrode ESD arrays, BIASIN and BIASREF wiring, open SRB pins, the DNP bias bypass and USB programming came out of the OpenBCI and Cerelog comparison in [external-designs-review.md](external-designs-review.md), which also holds the firmware register table, the 3 s power-up wait, the lead-off step and the bench tests. Programming over J1 is bench-only. *Corrected 2026-11-02, one rule everywhere:* with J6 in, only a bank that is not charging goes on J1, and nothing goes on J18. Anything else means J6 out and the crown off the head first.

**2026-10-31, cut to size for a board under 50 x 50.** J18 is a real 1x05 programming header. J27, J28, J14 and the ERM drive (Q3, D21, R51, R52) are gone, as are J12 and the whole of CH8 (R24, R47, C96; the unused IN8 pins tie to AVDD). J25 is now 1x06: 3V3, GND, I2C and two analog-capable GPIOs (`BRK_P0_02`, `BRK_P0_03`). 15 spare MCU ports are no longer brought out. Earlier statements about `J12`, `J14`, `J27` and `J28` below are superseded by this note. `netlist.txt`, "DECISIONS MADE 2026-10-31", is the record.

---

## 1. Architecture (settled)

| Part | What it is | Why |
|---|---|---|
| **Third eye** | a **mechanical** eye. No display inside it. | An e-ink panel is flat, cabled and refreshes in hundreds of ms at best — it physically cannot be the moving part. A mechanical eye can move; a panel can't. |
| **E-ink panel** | displays the **tarot card**. Since 2026-10-26 it is a 1.54 in 200×200 e-paper **module** (it carries its own booster) wired to a hand-fitted 8-pin 2.54 mm header, `J5` — no FPC, no bare panel (netlist §7). *[Corrected 2026-11-02: confirmed by the owner, 2.9 in 128 × 296 four-colour, about 33 s refresh; the 1.54 in text and the 0.3–2 s beside this are history.]* *[Identified 2026-11-24: a WeAct Studio-style module, board ≈ 91.8 × 37.5 mm, four corner mounting holes. **Its silkscreen pin order is not `J5`'s** — a straight-through cable would put 3V3 on the module's GND pin, so the cable is crimped by signal name (netlist §7). Mechanical dimensions, and how far to trust them: `hardware/cad/pendant/README.md`.]* | A card changes once per reading, so a 0.3–2 s refresh is irrelevant. This is e-ink's ideal duty cycle: a static high-contrast image held with zero power. |
| **Wings** | swing out to obscure / reveal the eye, on **two MG90S** 9 g servos, one 3-pin header each: `J23` (left), `J31` (right) *[Corrected 2026-11-02: all six servos are on the 2x06 `J22`, wings on pins 1 to 6, eye group on pins 7 to 12.]* | Large motion, needs torque not precision. |
| **Eye motion** | **four DM-S0020** 2.1 g micro servos sharing +5 V and ground on one 6-pin header, `J22` (three servos until 2026-10-26, then two per JST socket, then one 3-pin header each — superseded 2026-10-30) *[Corrected 2026-11-02: all six servos are on the 2x06 `J22`, wings on pins 1 to 6, eye group on pins 7 to 12.]* | See §4 — these are much weaker than any published mechanism assumes. |

This split is the right one and resolves what was previously a contradiction. Nothing fast is
asked of the e-ink, and nothing static is asked of the mechanism.

*The converter choice itself — ADS1299 against the Muse 2 and against an AD8232 feeding the
ESP32's own ADC — is written up as a trade study in
[front-end-trade-study.md](front-end-trade-study.md) (added 2026-12-12). It records the
requirements each alternative fails and, in its §7, which of this file's figures must not be
presented as measured.*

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

The temple-to-temple idea sketched in the v1 netlist (`netlist-v1-flex.txt`) is rejected not because its central estimate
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
  **under 30 mm** of trace from the electrode connectors (the 2.54 mm 2-pin **female** sockets
  `J6`–`J11`, `J16`, `J17`, taking male-pin leads; *superseded: all 8 electrodes now share the 2x08 female `J6`*) to the series resistors. *[This said "from the
  FPC connector". The v1 electrode flex and its FPC (`J20`) are superseded by netlist v2: one
  rigid board, one connector per electrode. Those connectors were 2-pin JST-PH sockets until
  the user's 2.54 mm header decision, later on 2026-10-26 — superseded.]*
- Every on-board electrode trace keeps its **GND_EEG guard either side plus a plane beneath** for
  its whole length. A guarded 30 mm trace beats an unguarded 10 mm one. *[Superseded: "already
  specified in the netlist" was true of the v1 flex. Netlist v2 does not spell out on-board
  guards, so this is a layout rule now. Off the board, each electrode's signal + GND_EEG pair is
  twisted, which replaces the flex's guard traces (netlist §6).]*
- The series resistors (R16–R23) sit **at the ADS1299 end**, so the current limit is between
  the electrode lead and the silicon.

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

**3. Electrostatic.** Handled by the GND_EEG plane, guards on the on-board electrode runs, and
each lead's twisted signal + GND_EEG pair (netlist v2 §6 — the v1 flex's guard traces are gone).

### 3c. The strongest tool is TIME, not distance

**Servo PWM is 50 Hz with 1–2 ms pulses. Its current envelope sits squarely inside the EEG
band (DC–40 Hz).** It cannot be filtered out — there is no frequency to notch that is not also
signal. The 50 Hz mains notch does not help, because what couples is the low-frequency motion
envelope, not the pulse rate.

So the architectural decision already in the brief is the one that actually works: **the
actuators are silent during a reading.** Radio, LEDs, haptic and servos all stop for the
baseline and reading phases. That buys more than any amount of board separation, and it is free.
*[2026-10-26: the board's status LEDs are the exception. `D19` means "reading in progress", so
it is lit during one. During a reading the status LEDs are driven full-on or full-off only,
never PWM-dimmed (netlist §3 firmware rules; §9 below). Superseded 2026-11-01: D18-D20, U13 and the level shifter are gone; only D1 remains, and it is not PWM-dimmed.]*

Consequence: the firmware must enforce it, and `/crown/phase` already broadcasts the phase so
the actuator controller knows when to hold still. On this board it is enforced in *hardware*
too: every actuator sits on `VACT`, gated by the TPS22918. That includes any add-on powered
from `VACT` at `J24` pins 5 and 6 (`J28` did this from 2026-10-26 until it was cut on 2026-10-31).
*[Corrected 2026-11-02: `U21` cuts the rail in hardware once firmware drops `ACT_EN`, which is a
requirement until firmware exists. Hardware alone only holds `ACT_EN` low with the MCU unpowered
or in reset (`R11`).]*

The e-ink module follows the same rule (2026-10-26): it must refresh only outside a baseline or
reading. That one is firmware only — the module sits on `3V3_MCU`, not `VACT`. *[Corrected
2026-11-02: this also said firmware holds `EPD_RST` low through both, which switches the module
off. No firmware exists yet, so that is a requirement: firmware must hold `EPD_RST` low through
readings. Whether that powers the unit off on the 2.9 in panel is unverified (netlist §7). Until
that is checked, the only firm rule is that refresh stays outside readings.]*

**Update, 2026-10-16 — audio cut.** The bone-conduction whisper is gone, and with it the
MAX98357A. That removes the worst offender this section was written about: a class-D amplifier
is a switcher, and it was going to sit on `GND_MAIN` centimetres from a 24-bit front end with
microvolt inputs. Silencing it during a reading would have helped, but not having it at all is
strictly better. Audio remains possible as an off-board I2S module on the `J25` breakout.
*[Superseded 2026-10-31: `J25` is cut, and `J18` has no pins for it. Audio would need a board change.]*

**Add-ons, corrected 2026-11-02.** `J18` pin 1 takes about 100 mA continuous, limited by `U4`'s heat, about 83 mA with `R59` fitted. That is on the ME6211 SOT23-5 figures (0.60 W, 210 °C/W) and `U4`'s real load of about 5 to 12 mA, not 250 mW, which is the SOT353 row, and not the 60 mA quoted for the crown's whole logic, since corrected to ~82 mA peak. At 100 mA of add-on, 5.5 V and 50 °C, `U4` dissipates about 261 mW and reaches about 120 °C, modelled. That current returns on `GND_EEG` through NT1, and nothing gates it. `J18` add-ons are for J6-out, off-head use only, so nothing on `J18` is present during a reading. A heavier 5 V load takes `VACT` and `GND_MAIN` on `J24` pins 5 and 6: 0.1 A continuous while `VACT` is up, or 0.5 A clear of wing starts, about 130 µF maximum added capacitance, off at boot and during readings. Its ground must not also join `J18`. A data line to `J18` makes it a `J18` add-on: J6-out, off-head use only, and only through a power-off-safe buffer.

**Add-ons and the ground split (2026-10-26, history).** `J25`, `J27` and `J28` were cut on 2026-10-31, so this paragraph and its limits are history. `J25` is a logic-side header: `3V3_MCU` and
`GND_EEG`. Its pin 14 used to offer `VACT`, but with only `GND_EEG` beside it, an add-on drawing
actuator power would have returned that current through NT1 into the clean ground. Pin 14 is now
a second `GND_EEG`. Add-ons get two breadboard headers instead (netlist §7):

- `J27` (1×11, logic side, `GND_EEG`, like `J25`): `3V3_MCU`, the last six spare GPIOs and the
  crown's I2C bus. *[The add-on limit that stood here was wrong; see the corrected rule above.]* That current returns on `GND_EEG` through
  NT1, and `3V3_MCU` is **not** gated: a `J27` add-on stays powered during every reading. Keep
  `J27` loads quiet or unpowered during a reading; anything heavier, or switching, belongs on
  `J28`.
- `J28` (1×08): **the `GND_MAIN`-side connector for any add-on that needs actuator power.** Pin 1
  `VACT`, pin 2 `GND_MAIN`, pins 3–8 PCA9685 PWM10–15. Its current returns on `GND_MAIN` to the
  inlet and never crosses NT1. It is gated with the other actuators, so it is off during every
  reading, and whatever hangs off it counts in the §9 budget.

So an add-on that needs actuator power (a motor, an LED string, a 5 V amplifier) takes it from
`J28`, not from `J25` or `J27`.

One caution, now in the netlist too (§7, the `J28` bullets): **do not join a `J25`/`J27`
ground to the `J28` ground on the breadboard.** That makes a second `GND_EEG`–`GND_MAIN` join
off the board, in parallel with NT1, and part of the add-on's return current would then run
through the clean ground and NT1. A `J28` add-on driven by `J28`'s own PWM pins needs only
`J28`'s ground. Keep two separate ground rails on the breadboard. *[This said "of my own, not
yet in the netlist"; the netlist has carried it since the later 2026-10-26 revision.]*

### 3d. Practical layout rules

1. **Two ground domains, one tie.** `GND_EEG` and `GND_MAIN` meet only at NT1. Servo and LED
   return current must never cross into GND_EEG copper. (The review found 100 % of the EEG
   charge current returning through NT1 — size that tie or give the charger its own return.)
   *[Superseded 2026-10-16: the charger went with the cell. NT1 now sits next to the USB-C
   inlet, and netlist §4 sizes its copper for ~1.5 A.]* *[Corrected 2026-10-26: NT1 does
   **not** carry the actuator current. `VACT` is fed from `VBUS` and every actuator returns on
   `GND_MAIN` straight to `J1`. NT1 carries the `GND_EEG` side's supply return (MCU, ADS1299,
   e-ink, LDOs: tens of mA) and the small returns of signals that cross domains. The ~1.5 A
   sizing is margin, not need.]* *[Also 2026-10-26: whatever the `J27` breadboard header
   draws from `3V3_MCU` returns through NT1 too, and it stays powered during
   readings — keep `J27` loads quiet or unpowered then.]* *[Corrected 2026-11-02: `J27` and `J28` are gone. This
   path is now `J18` pin 1, about 100 mA continuous, but `J18` add-ons are for J6-out, off-head use
   only, so nothing on `J18` is present during a reading. Heavier or switching loads go on `VACT` at
   `J24` pins 5 and 6 (§3c). The tens of mA above is the steady current: the plug-in charge of
   `C111` and `C118` also crosses NT1 as a short pulse (netlist §1).]*
2. **ADS1299 within 30 mm of the electrode connectors** (2.54 mm female sockets since
   2026-10-26; JST-PH before that, and the v1 electrode FPC is superseded by netlist v2),
   guarded the whole way.
3. **Actuators ≥ 20–30 mm from electrode traces** (the boost is deleted — see §9), and never parallel
   to them. If the geometry forces proximity, cross at right angles.
4. **The eye sits on top of the electrodes — so put the eye's servos on their own bracket**,
   not on the electrode carrier. *[This said "the electrode flex or its stiffener" — v1. Netlist
   v2 has no flex; the electrodes hang on their own leads (JST until 2026-10-26, now male-pin
   leads into 2.54 mm female sockets).]*
5. **Keep the radio clear.** The nRF antenna needs its ground-free keep-out and should not be
   buried under a servo or behind a metal gear train.
6. **Keep the breakout headers away from the front end** (2026-10-26). `J25`, `J27` and `J28`
   are rows of unterminated stubs that end on a breadboard: place them away from the electrode
   traces and the ADS1299, and put `J28` (the `VACT` / `GND_MAIN` one) in the MAIN region.
   *[Corrected 2026-11-02: those three are gone. The rule now applies to `J18`; the `VACT` /
   `GND_MAIN` pins are `J24` pins 5 and 6.]*

---

## 4. Servos — a problem to resolve before printing

| | DM-S0020 | MG90S |
|---|---|---|
| Torque | **0.2 kg·cm** @ 5 V | ~1.8–2.2 kg·cm |
| Speed | 0.08 s/60° | 0.1 s/60° |
| Size | 16.2 × 8.2 × 16.5 mm | 22.5 × 12 × 22.5 mm |
| Mass | 2.1 g | 9 g |
| Gears | POM plastic | metal |
| Current | 35 mA run, 4 mA idle; stall **not published** (~150 mA is an estimate) | ~0.25 A moving, ~10 mA idle, **0.7–0.9 A** stall / start |
| Fitted (2026-10-30) | **4** (eye; all on the 6-pin `J22`) | **2** (wings; `J23` left, `J31` right) *[Corrected 2026-11-02: all six servos are on the 2x06 `J22`, wings on pins 1 to 6, eye group on pins 7 to 12.]* |
| Voltage | **4.8–6.0 V**, 5.0 V recommended | 4.8–6.0 V |
| Travel | 180°, PWM 500–2500 µs | 180° |

**Two problems:**

1. **Torque.** Every published animatronic eye mechanism is drawn around the SG90/MG90S 9 g
   class. The DM-S0020 has roughly **a tenth of the torque**, through plastic gears. Adequate
   for an eyelid; likely to stall or strip driving an eyeball through a pushrod linkage.
2. **Voltage — there is no 5 V rail any more.** Removing USB removed `VBUS`. `VSYS_MAIN` is
   the bare cell at **3.0–4.2 V**, below the servo's rated minimum. A digital servo
   under-driven loses torque roughly with voltage and can misread pulse timing entirely.
   *[Superseded 2026-10-16: 5 V arrives on USB-C as `VBUS`/`V5`, gated to `VACT` for the
   servos — §9.]*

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
- ~~Boost converter part choice and where it sits relative to the AFE.~~ *Closed 2026-10-16:
  the boost is deleted; 5 V arrives from the powerbank (§9).*
- The gaze montage still needs its go/no-go measurement: `crown eye --calibrate`, read as
  **double** the previously stated bar (the code reports half the bipolar differential).
- ~~**Open safety item (2026-10-26, user decision pending):** a 2-pin electrode plug can be forced
  offset into a 5-pin actuator socket and reach `VACT` (§8). Different connector families for
  electrodes and actuators, or accept it with labelled, colour-coded harnesses.~~ *Closed
  2026-10-26 by the gender split: every wire connector is now a 2.54 mm header, the electrodes
  on **female** sockets and everything else **male**, so an electrode lead cannot mate with an
  actuator header at any offset (§8). Still test-insert real parts both ways.*
- Bench-measure the MG90S and DM-S0020 run and stall currents (the DM-S0020 stall is an
  estimate) and re-check the §9 budget.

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
| AVDD-AVSS and AVDD1-AVSS1 pairs (C22-C33: six 1 uF + 100 nF, one pair per pin group) | ≤ 3 mm, same layer | per datasheet |
| DVDD decoupling (C6 10 uF + C112 100 nF) | ≤ 3 mm | C6 is also U5's output cap |
| VCAP2, VCAP4 (C17, C19: 2.2 uF); VCAP3 (C18 1 uF + C113 100 nF) | ≤ 5 mm | corrected 2026-11-02: C17 and C19 are 2.2 uF since 2026-10-30 |
| VCAP1 (100 µF **tantalum**) | ≤ 10 mm | not ceramic: class 2 is piezoelectric and noisy on VCAP1 on a moving head (SBAS499C §11) |
| electrode series R (R16-R23) | at the chip end | keeps the current limit between the electrode lead and silicon |

TI: place the decoupling capacitor **close to the device pin, in the same layer**, with short
wide traces or polygons and multiple vias to the plane - the objective is minimum parasitic
inductance. And explicitly: do **not** fit capacitors between the domains (AVDD-DGND or
DVDD-AVSS).

### Practical minima — keep these away, in priority order

| aggressor | keep away | the actual rule |
|---|---|---|
| **LM27762 charge pump (U6)** | ≥ 10 mm from VREF and the input traces | **loop area, not distance.** The flying cap C9 loop is the only switcher in the clean domain - keep that loop under ~5 mm of total path. C111, its own CIN (added 2026-10-26), sits at the VIN/GND pins |
| ~~servo/LED boost (MAIN)~~ | *deleted 2026-10-16* | no switching converter remains in the MAIN domain (the PCA9685's 25 MHz oscillator still runs, and the status LEDs must not be PWM-dimmed during a reading - section 9; superseded 2026-11-01, only D1 remains). The LM27762 charge pump is still in the clean domain - see section 9 |
| nRF52840 + SPI traces | ~10 mm is comfortable | the hard rule is **never route digital under or across the analog section**. *Waived 2026-11-02 for five nets only:* the test pad row at x = 11.45 was kept, so `ADS_GPIO1`–`ADS_GPIO4` and `ADS_CLK_TP` cross to it, routed on B.Cu. The owner moves the pads as they route. The GPIOs are 100k pull-downs, and CLK must stay off during readings (`CLK_EN` 0) |
| nRF antenna keep-out | ADS1299 not under it; 10-15 mm | the antenna needs ground-free area regardless |
| servo motors themselves | see section 3 - **mechanical** decoupling matters more than electrical |

### What actually protects the measurement, ranked

1. **The two ground domains meeting only at NT1.** This does more than every distance above
   combined. Place NT1 physically where the domains meet - next to the USB-C inlet - and size
   it as netlist §4 says (~1.5 A). *[This said "near the charger and connector ... for the charge
   current it carries"; the charger was deleted 2026-10-16.]* *[2026-10-26: the ~1.5 A is
   margin. NT1 carries only the `GND_EEG` side's tens of mA; the actuators return on `GND_MAIN`
   straight to `J1` (section 3d).]* *[Corrected 2026-11-02: that is the steady current. The plug-in
   charge of `C111` and `C118` also crosses NT1 as a short pulse (netlist §1). Add any `J18` add-on
   on `3V3_MCU` (about 100 mA continuous at most), which also returns through NT1. `J18` add-ons are
   for J6-out, off-head use only, so nothing on `J18` is present during a reading. Put heavier or
   switching loads on `VACT` at `J24` pins 5 and 6 (section 3c). `J27` and `J28` are gone.]*
2. **Guarded, short electrode traces.** A guarded 30 mm run beats an unguarded 10 mm one.
3. **Tight loops on anything that switches**, in both domains.
4. **Actuators silent during a reading** (section 3c). Servo PWM energy sits inside the EEG band
   and cannot be filtered out, so this is worth more than any layout choice.
5. Distance, last.

### The practical floor

Put the ADS1299 as close to the electrode connectors (2.54 mm female sockets since
2026-10-26; JST-PH from netlist v2 until then; the v1 FPC is superseded) as the mechanics
allow (target < 30 mm of trace),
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
| **pickup on electrode leads** | twisted signal + GND_EEG pairs, on-board guarding, and a **differential input filter** |
| return-path contamination | the GND_EEG / GND_MAIN split at NT1 |
| in-band interference (servo PWM, LED current) | **timing** - actuators silent during a reading |

### Connectors: 2.54 mm headers and hand-soldering are fine

*[This heading said "JST and hand-soldering". Since the user's call later on 2026-10-26
("then I have options") every wire connector is a hand-fitted 2.54 mm through-hole header; the
JST-PH SMD parts are superseded. The contact-resistance argument below holds for any of them.]*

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

**[SUPERSEDED by netlist v2 — the next sentence is about the v1 flex.]** The FPC (J20) is
preferable to discrete wires for exactly these reasons: mechanically stable, and the guard traces
run alongside the signals.

Netlist v2 has no flex and no electrode FPC. Each electrode has its own 2-pin connector
(`J6`–`J11`, `J16`, `J17`; `J12` DNP; *superseded: all 8 electrodes now share the 2x08 female `J6`*): signal on pin 1, a GND_EEG return on pin 2, so every lead
can be a **twisted pair**. The twist does the job the flex's guard traces did, and the bond-down
and strain-relief rule above now applies to every lead. Pin 2 is a cable shield: insulate it
inside the housing; it must never touch skin. Since 2026-10-26 (later the same day) each of
these is a **2.54 mm 1×02 female socket** on the board, and the lead ends in two male pins
(netlist §6). *[This said "its own 2-pin JST-PH" — superseded 2026-10-26.]*

**The electrode connector is for electrodes only (2026-10-26).** The ERM (`J14`) used to share
the electrodes' 2-pin part, with `VACT` on pin 1 — the pin an electrode lead puts on skin — so an
electrode lead plugged into `J14` put 5 V on the wearer. `J14` is now a **3-pin male header,
1 NC, 2 `VACT`, 3 `HAPTIC_DRIVE`**, in the same servo order as the servo and stone headers (the
ERM's two wires go on pins 2 and 3; netlist §8). *[This said "a 2-pin plug cannot mate with it",
then, corrected earlier on 2026-10-26, that `J14` was on the 5-pin JST-PH with pin 1 `VACT` and
pin 2 the ERM's low side. Both superseded by the 2.54 mm headers.]*

**Open by choice (user decision 2026-10-30): backwards electrode plugs.** The 2-pin plugs are not
keyed, so one can go in reversed, putting the skin contact on `GND_EEG` with no 100k in series. A
keyed 3-position socket was offered and declined; the mitigation is silkscreen at each socket plus
a matching mark on each lead.

**Closed 2026-10-26: offset insertion.** The barrier is now **gender**. Every electrode
connector on the board is a **female** socket taking a male-pin lead; every other header —
the actuator headers (`J14`, `J22`, `J23`, `J24`, `J31`; *superseded: all six servos now share the 2x06 male `J22`, and `J24` is 1-4 stones, 5 VACT, 6 GND_MAIN*), the display
header `J5` and the expansion header (`J18` since 2026-10-31; `J25`, `J27` and `J28` are gone) — is **male**. An electrode lead's
male pins cannot mate with a male header at any offset, and a servo or stone plug (female)
cannot go into an electrode socket. **This split is the safety feature, and it must survive
assembly:** fitting a male header in an electrode position, or a female socket in an actuator
position, reopens the 5 V-on-skin fault. Still test-insert real parts both ways before the
board is worn — an electrode lead on every male header and a servo plug on every electrode
socket, no contact at any offset (netlist §10 checklist).

*[Superseded 2026-10-26 — the open item this replaces, kept for the record:]* ~~The `J14` move
removes only the intended-mating case. A JST-PH header's shroud is an open box, and JST keys no
housing size against another, so a 2-pin electrode plug (PHR-2, 5.8 mm wide) can be forced in
**offset** onto pins 1–2 of any 5-pin actuator socket (`J14`, `J22`, `J23`, `J24`, `J26`;
S5B-PH-SM4-TB takes an 11.8 mm PHR-5). Pin 1 of every one of them is `VACT`, and pin 1 of an
electrode lead is the skin contact: the same 5 V-on-skin fault, now reachable on five sockets.
It is open until the user decides between different connector families for electrodes and
actuators, or accepting it with labelled, colour-coded harnesses.~~ The user's 2.54 mm decision
took the first option in effect: the two genders are the two families.

*Superseded: only `J22` and `J24` remain, and `J24` is 1-4 stones, 5 VACT, 6 GND_MAIN, so this paragraph is history. Netlist section 7 says what a misplaced plug does on them. The gender rule stands.* Cross-plugs among the actuator headers are harmless. Every one uses the hobby-servo order
(1 signal, 2 `VACT`, 3 `GND_MAIN`; `J14` has `HAPTIC_DRIVE` on pin 3), so a plug in the wrong
header lands signal on signal (or, in `J14`, on NC): a servo or the stones in `J14` are powered only when Q3 is on,
with their signal pin on NC, and the ERM in a servo or stone header just runs off `VACT`. With
+5 V in the middle, a plug turned round puts ground on signal and signal on ground, never 5 V
on signal.

### The LEDs: current, not data

WS2812 data is 800 kHz - far above the 1-40 Hz band and filtered out. The concern is **current**:
up to 60 mA per LED at full white, so ~240 mA for four, switching inside GND_MAIN. Any of that
sharing copper with GND_EEG appears as a differential error. That is a layout problem solved by
the NT1 split, not a decoupling problem. And the LEDs are dark during a reading regardless.
*[2026-10-26: that is the stones, which lose `VACT`. The board's status LEDs stay on
`3V3_MAIN`, and `D19` is lit during a reading — full-on, never PWM-dimmed (§9). Superseded 2026-11-01: D18-D20, U13 and the level shifter are gone; only D1 remains, and it is not PWM-dimmed.]*

Still: cross LED_D0 at right angles to electrode traces, never parallel.

### The one change to make: fit the input filter (done in netlist v2)

**[DONE — superseded by netlist v2.]** C34-C41 were v1's optional to-ground RC, all DNP. Netlist
v2 fits the differential filter below: `C89`–`C95` fitted, `C96` DNP along with the CH8 witness
channel. The original note follows.

**C34-C41 are currently DNP**, so electrode leads run unfiltered into the ADC. Fit the filter,
in the **differential** form TI prefers:

```
C89-C96   1 nF C0G         across INxP-INxN   (NOT to ground)   [4.7 nF until 2026-10-30, 2.2 nF before that; see netlist sec 5]
```

With 100 kOhm on both legs that is a 796 Hz differential pole at 1 nF (169 Hz at the 4.7 nF used until 2026-10-30, 360 Hz at the original 2.2 nF) - clear of the band, well below
f_MOD. The datasheet is explicit that a differential capacitor shunting the inputs is preferred
over individual capacitors shunting to ground, because mismatched to-ground capacitors convert
common mode into differential. Flagged independently by the pass-2 netlist review and the
electrode placement research.

*[2026-10-30: 1 nF is the largest C0G made in 0201 (§11). The review of that change found it
acceptable: about 62 dB of attenuation at f_MOD (1.024 MHz) against about 76 dB at 4.7 nF, and
less droop in band, about 0.05 dB against 1 dB at 40 Hz with 120 kOhm contacts. Calculated, not
measured.]*

---

## 9. The actuator power budget (rev 2026-10-16 — external powerbank; rev 2026-10-26 — six servos on a 5 V 2 A supply)

> Rev 1 of this section was written for a single Li-Po cell and a boost converter.
> The supply is now an **external USB powerbank**, so the boost, charger and
> protection chain are deleted. The binding constraint moved, and so did the
> failure modes. Rev 1 is recoverable from `netlist.pre-powerbank.txt`.
> *[Corrected 2026-10-26: `netlist.pre-powerbank.txt` never existed. The single-cell v2
> netlist that Rev 1 described was not kept; the nearest battery-era design is the v1
> netlist, `netlist-v1-flex.txt` (two cells, three boards).]*
>
> Rev 3 (2026-10-26) follows the user's requirement of **2 × 9 g + 4 × 2 g servos, four
> stones, the electrodes, and a 5 V 2 A supply**. Netlist §3,
> ">> POWER BUDGET FOR A 5 V 2 A SUPPLY <<", is the design of record. *[Corrected 2026-11-02:
> this said the budget below matches it. The tables below are the 2026-10-26 version, with
> 4 WS2812 stones at 0.24 A, the ERM on `J14`, ~2.8 A unmitigated and ~0.75 A for an eye move.
> Netlist §3 is current: plain stones at 0.08 A, no ERM, ~2.7 A and ~0.65 A. The ~1.45 A worst
> case is the same in both.]*

### The budget (rev 2026-10-26 — 5 V 2 A supply)

Load: 2 × MG90S wings (`J23` left, `J31` right), 4 × DM-S0020 eye (all on the 6-pin
`J22`, sharing +5 V and ground) *[corrected 2026-11-02: all six servos are on the 2x06 `J22`, wings on pins 1 to 6, eye group on pins 7 to 12]*,
4 WS2812 suit stones (off-board, `J24`), the ERM
(`J14`), and the logic (MCU + BLE + ADS1299 + electrodes +
e-ink). Anything on `VACT` at `J24` pins 5 and 6 comes out of the same budget (`J28` until 2026-10-31). Per-part
currents are the §4 figures. **The DM-S0020 stall is not published; ~150 mA is an
estimate. Bench-measure every servo current before show night.**

| load | each | all of them, worst case |
|---|---|---|
| MG90S wing, stalled / starting | 0.7–0.9 A | 1.8 A |
| MG90S wing, moving | ~0.25 A | |
| DM-S0020 eye, moving | 35 mA | 4 stalled ~0.6 A (estimated) |
| DM-S0020 / MG90S idle | 4 / ~10 mA | |
| WS2812 stone, full white | 60 mA | 0.24 A |
| ERM coin motor | ~80 mA | 0.08 A |
| logic, including an e-ink refresh | ~82 mA peak *[corrected 2026-11-02 from ~60 mA; it moves the totals by 20–40 mA at most]* | 0.08 A |
| **unmitigated, everything at once** | | **~2.8 A — over a 2 A supply** |

With the firmware rules below (the user's own allowance: wings and eye never move at
the same time):

| state | drawn from the supply |
|---|---|
| baseline / reading (`ACT_EN` low) | ~30–40 mA (MCU and IMU 5–12 mA, ADS1299 through `U6` and `U5` 16–18 mA, `3V3_MAIN` 6.5–12 mA, corrected 2026-11-02 from ~15 mA) *[was ~25 mA, which left out `3V3_MAIN`; corrected 2026-10-26]* |
| eye move: 2 eye servos starting at once, the other 2 idle, stones full, ERM on | ~0.75 A |
| wing move: one wing in its start surge, the other moving (starts 30 ms apart), eye servos idle, stones full | **~1.45 A for tens of ms**, ~0.8 A moving |

So the worst case is **~1.45 A for a few tens of milliseconds**: 0.5 A of headroom on a
2 A supply. Every part in the path is rated for it: the bank 2 A, `J1` 3 A, `F1` 3 A
hold, `U21` 2 A (treated as ~1.5 A continuous, and this is a transient), each 2.54 mm
header pin ~3 A (each wing has its own +5 V and GND pins on `J22`, corrected 2026-11-02 from
its own header, so no pin carries more than one stalled MG90S, 0.9 A; the eye group's +5 V and
ground pins carry all four eye servos, ~0.6 A if all stalled, estimated). *[This said "each PH contact 2 A (`J23` carries both wings: ~1.15 A
staggered, 1.8 A if both stall)" — superseded 2026-10-26 by the one-header-per-servo
2.54 mm layout.]* Unmitigated it would be ~2.8 A, so the rules are load-bearing, not advice. If the bank's own current
limit trips anyway, the whole crown browns out — that is the failure the rules exist to
prevent.

No boost means no conversion loss, so VACT current ≈ bank current. That part got
simpler and more efficient.

### The budget (rev 2026-10-16) — SUPERSEDED 2026-10-26

*[Superseded by the table above. This was the five-servo budget (three eye servos, two
wings). Its "realistic peak ~1.0 A", "firmware-enforced ceiling 1.2 A" and "unmitigated
2.98 A" no longer apply: the wing-start surge alone is ~1.45 A under the new rules, and
the unmitigated figure is ~2.8 A. Kept for the record.]*

| state | VACT @ 5 V | drawn from the bank |
|---|---|---|
| baseline / reading (`ACT_EN` low) | **0 mA** | ~20 mA (MCU + BLE + ADS1299) |
| rail live, nothing commanded | ~36 mA | ~56 mA |
| realistic peak — the design point *(superseded)* | ~1.0 A | ~1.05 A |
| firmware-enforced ceiling *(superseded)* | 1.2 A | ~1.25 A |
| unmitigated worst case *(superseded: now ~2.8 A)* | 2.98 A | ~3.0 A |

### The limits now, lowest first

1. **`U21` TPS22918 — now the binding part.** 2 A is `IMAX` in *absolute maximum
   ratings* at 70 °C, not a rating to design to, and the part has **no current
   limit, no short-circuit protection and no thermal shutdown**. Treat ~1.5 A as
   the continuous ceiling and keep the firmware budget at 1.2 A. *[Superseded
   2026-10-26: the 1.2 A budget is replaced by the rules below. Moves now run at
   ~0.75–0.8 A, with a ~1.45 A wing-start surge for tens of ms, which the ~1.5 A
   continuous treatment covers because it is a transient.]*
2. **The powerbank's own OCP** — typically 2–3 A per port, which sits *above* U21's
   2 A absolute maximum. So the bank will not save U21, and `F1` will not either; only
   the firmware budget would, and that is a requirement until firmware exists. *[Corrected
   2026-11-02: this said the firmware budget and `F1` have to.]*
   *[2026-10-26: the requirement is now a 5 V **2 A** supply, so the bank's
   limit may be as low as 2 A: ~0.5 A above the worst case. If it trips, the whole
   crown browns out.]*
3. **The USB-C connector and cable** — 3 A rated.

The DW01A/FS8205A trip that used to be the limit is gone, along with its worst
property: it took the *entire crown* dark when it opened.

**`F1` — decided 2026-10-18:** a low-resistance PPTC in the 3 A hold class, hand-fitted
on an 1812 land (`Fuse_1812_4532Metric`) — **buy an 1812 part; a 1206 does not fit it**.
*[Corrected 2026-11-02: `F1` is BHFUSE BSMD1812-300-16V, `C883162`, 3 A hold, 1812, fit `JLC`:
JLC reflows it because the maker advises against hand soldering. Not "low-resistance", and
that should not be chased: `F1` is part of the loop that sets the plug-in peaks.]*
*[Corrected 2026-10-26: this said "a footprint that takes both 1812 and 1206". The stock
1812 land's pads start ±1.575 mm from centre and a 1206 ends at ±1.6 mm, so its
terminations overlap the pads by only ~0.03 mm and will not solder. `F1` is the only
power path.]* A PPTC trips near 2x its hold current, so
any value that survives the 1.2 A firmware ceiling trips far above `U21`'s 2 A absolute
maximum: **`F1` protects the cable, connector and copper, not `U21`.** `U21` is protected
by the firmware budget, which is a requirement until firmware exists *[corrected
2026-11-02]*, by `PWM_OE`, and by a first bring-up on a **current-limited bench
supply** rather than a real bank. The alternative (a ≈1.1 A part) nuisance-trips inside
the ceiling and latches the whole crown dark mid-performance, which is worse. Its
resistance (≈40 mΩ for a 3 A part; corrected 2026-11-02: 10–50 mΩ for `C883162`) is a term in
the sag budget below. *[2026-10-26:
read "the 1.2 A firmware ceiling" as the new worst case, ~1.45 A for tens of ms. The
conclusion is unchanged: a 3 A-hold part survives it, and protects the cable, connector
and copper, not `U21`.]*

**`D22` TVS — decided 2026-10-18:** a 400 W SMA, 5.0 V standoff, unidirectional diode
(MDD "SMAJ 5.0 A", LCSC `C113952`, +$1.50), machine-placed at the inlet ahead of `F1`.
*[Corrected 2026-11-02: being ahead of `F1` means its current never passes through `F1`, so a
sustained overvoltage does not trip `F1`. A 9 V or 12 V source with a 1.5–3 A limit holds
`VBUS` at about 6.5–7.2 V cold, up to about 7.6 V hot, over `U6`, `U21`, pad 12 and the 6.3 V
capacitors, and puts 10–21 W in `D22`, which is estimated to fail in about 0.1–1 s, not
always short. A source stuck at 5.8–6.4 V is not clamped at all. Only a failed or
non-compliant source does this. '5 V ONLY' is on the silk by `J1`.]*
Honest limits: it soaks cable ESD and clamps a stuck or faulty higher-voltage source, and
caps a hot-plug ring at roughly 7–9 V on a board with no damping (breakdown 6.4–7.00 V, corrected 2026-11-02 from 7.07 V; 9.2 V at 43.5 A).
*[Corrected 2026-11-02: modelled with the installed parts `VBUS_RAW` peaks at 6.208 V, under
the 6.4 V minimum breakdown, so `D22` does not conduct on a plug-in.]* It
**cannot** hold the `LM27762` under its 5.8 V absolute maximum, because a clamp that low
would conduct at the 5.5 V USB allows. What really protects the `LM27762` is damping:
with `SW1` closed the `V5` bulk heavily damps the ring (since 2026-10-26 that is `C12` +
`C111`, 4.7 µF each then, not the single 10 µF `C12`), and with `SW1` open the
`LM27762` is not connected. So **plug in with `SW1` closed.** Part figures are from the
JLC parts library, not the MDD datasheet.

*[Corrected 2026-10-26 — the damping claim above is wrong, and so is the advice that
follows from it.]* `C12` and `C111` are X5R ceramics with milliohm ESR. They do not damp
the ring; they set its frequency with the cable inductance. The only damping is the
cable, bank, `F1` and `SW1` resistance, which puts ζ at roughly 0.15–0.35: 30–60 %
overshoot, so ~6.5–8 V peaks at `U6.VIN` were plausible on a board without `R78` and `R79` (an estimate from an assumed ~1 µH
of cable, not a measurement; the installed figures are in the 2026-11-02 entry at the top). With `SW1` open the `LM27762` is not connected, but `U21.VIN`
(6 V absolute maximum, SLVSD76C §6.1, as cited by the 2026-10-26 review) still sees the
`VBUS` ring on `C107` + `C109` (1.1 µF). **No `SW1` position
is known to be safe until it is measured.** Bench step (netlist §1 and §10): scope the
`U6` and `U21` VIN pins on hot-plug with the real bank and cable, at both `SW1` positions.
*[Corrected 2026-11-02: this said a peak above ~5.5 V means a snubber on `V5`. `R78` and the
`R79` + `C12` leg are already fitted, and that trigger is gone. The test is pass or fail at the
pins: `U21` VIN 6.0 V, `U6` VIN 5.8 V, pad 12 5.8 V. The bench list is in netlist §10. There is
no 10 µF budget left to count against: see the sink capacitance entry at the top.]*

**`3V3_MAIN` — decided 2026-10-18:** a third `ME6211C33M5` (`U23`, same LCSC code, no new
part number) off `V5`, referenced to `GND_MAIN`, powering the PCA9685, the level shifter's
A side and the status LEDs (*superseded 2026-11-01: the level shifter and status LEDs are gone, only D1 remains*). Previously their supply current returned through `GND_MAIN`
and crossed the `NT1` join into the clean domain. I2C pull-ups stay on `3V3_MCU`.

### There is no buffer behind the servos

Deleting the cell removed the thing that absorbed servo steps. They now pull straight
through the cable. **The 66 µF on `VACT` does not buffer them**: C·ΔV/I at 1 A and a
250 mV dip is only ~16 µs. It exists to tame turn-on inrush and fast edges; the
stagger rules below are what actually protect the rail.

**Sag budget** — *my estimates; the cable and fuse figures are the least certain*:

| term | at 1.0 A | at 1.5 A |
|---|---|---|
| bank output | typical 4.75–5.25 V (good banks sit at 5.0–5.2 V); USB `vSafe5V` allows up to 5.5 V, see the 2026-11-02 entry at the top | same |
| 1 m USB-C cable, round trip (100–250 mΩ) | 100–250 mV | 150–375 mV |
| `F1` polyfuse (10–50 mΩ, `C883162`; corrected 2026-11-02 from 40–120 mΩ, unspecified) | 10–50 mV | 15–75 mV |
| `U21` `R_ON` (52 mΩ typ, ~71 mΩ max hot) | 52–71 mV | 78–107 mV |
| `SW1` | **0** — moved out of the path, see below | 0 |
| **`VACT` lands at** | **≈ 4.4 – 5.1 V** | **≈ 4.2 – 5.0 V** |

*[Corrected 2026-10-26: this row said ≈ 4.5–5.0 V and ≈ 4.2–4.9 V, which the table's own
terms do not give. At 1.0 A: 4.75 − (0.25 + 0.12 + 0.071) ≈ 4.31 V up to 5.25 − (0.10 +
0.04 + 0.052) ≈ 5.06 V. At 1.5 A: 4.75 − (0.375 + 0.18 + 0.107) ≈ 4.09 V up to 5.25 −
(0.15 + 0.06 + 0.078) ≈ 4.96 V. The conclusions below only get stronger.]*

*[Corrected 2026-11-02 for `F1` at 10–50 mΩ. This row said ≈ 4.3–5.05 V and ≈ 4.1–4.95 V. At
1.0 A: 4.75 − (0.25 + 0.05 + 0.071) ≈ 4.38 V up to 5.25 − (0.10 + 0.01 + 0.052) ≈ 5.09 V. At
1.5 A: 4.75 − (0.375 + 0.075 + 0.107) ≈ 4.19 V up to 5.25 − (0.15 + 0.015 + 0.078) ≈ 5.01 V.
The conclusion below does not change.]*

**Read that plainly: at the 1.0 A design point `VACT` is not reliably inside the
4.8 V minimum.** An earlier version of this section said ~4.6–4.7 V "is fine"; it is
below the 4.8 V spec by the section's own arithmetic. It is in spec only with a bank
that holds ≥5.1 V, a short thick lead, and an `F1` low in its range (corrected 2026-11-02: `F1` is `C883162`; see above). Servos generally
keep turning down to about 4 V with reduced torque, and the vendor tables for the
DM-S0020 genuinely disagree (some list 3.7–5.0 V, others 4.8–6.0 V), so expect
*reduced torque, not failure* — but **measure it**, don't assume it.

*[2026-10-26: the 1.0 A "design point" is superseded by the new budget. Moves now run
at ~0.75–0.8 A, a little better than the 1.0 A column; the wing-start surge (~1.45 A
for tens of ms) lands in the 1.5 A column. The conclusion stands: in spec only with a
good bank and a short, thick lead.]*

What `VBUS_SENSE` sees during a surge is `V5`, i.e. the bank minus the cable, `F1` and
`R78` drops (`U21` taps `VBUS` ahead of `R78`, so the actuator current does not cross it).
*My estimate:* at 1.5 A on a 1 m lead that is ≈ 4.2–5.0 V across the bank range, ≈ 4.4–4.7 V
from a 5.0 V bank. *[Corrected 2026-11-02: recomputed with `R78`, 0.11 V at 100 mA (netlist §3),
and `F1` at 10–50 mΩ. This said the bank minus the cable and `F1` drops, ≈ 4.45–4.8 V from a
5.0 V bank.]* `C10` filters the divider at only ~5 ms, so a tens-of-ms wing surge shows up in
full. On a long, thin lead the wing start alone can cross the ~4.6 V sag guard (below);
set its threshold and any debounce on the bench, with the real bank and lead.

- **Use a short (~0.3 m), thick (20 AWG) USB-C lead.** The single biggest lever in the
  piece, and free. *[Corrected 2026-11-02: from the bank's USB-C port on a C-to-C lead, because
  Rd only reaches the bank that way. Thick and long has a limit: at 5.5 V, 20 AWG fails the
  `U21` 2 A case from 1.08 m, and 18 AWG breaks it even at 5.25 V. Thick and very short has one
  too: below about 50 nH of total loop, `VBUS` passes 6.0 V at 5.25 V. See the supply rule in
  netlist §1.]*
- Prefer a bank that holds 5.1–5.2 V over one that sags toward 4.8 V.
- **`U21.VIN` now taps `VBUS`, ahead of `SW1`**, so the slide switch carries only the
  logic rails (tens of mA) instead of the whole 1–1.5 A actuator current. Common bin
  slide switches are rated ~0.5 A. With `SW1` open and the bank plugged in, `VACT`
  still cannot come up: `R11` holds `ACT_EN` low while the MCU is unpowered.

### Firmware rules — now load-bearing twice over

*[Rev 2026-10-26: the first two rules were written for five servos and are superseded
by the six-servo rules after them. Netlist §3 is the design of record for the rules
that make a 5 V 2 A supply enough.]*

*[Corrected 2026-11-02: no crown firmware exists yet (`software/firmware/crown_test` is an ESP32
breadboard rig), so every rule here is a requirement, not a protection that exists. Netlist §3
adds the boot order, dropping `ACT_EN` only after motion stops, the sag guard dropping `ACT_EN`
if `V5` does not recover, the fault check at about 150 mV, stall release a frame apart,
`VBUS_SENSE` calibration, and POFCON.]*

- At most **two servos in motion** in any frame. *[Superseded 2026-10-26 by the group
  rules below.]*
- **Staggered starts** via the PCA9685 — never a simultaneous five-servo command.
  *[Superseded 2026-10-26: six servos now; staggering is per group, below.]*
- **Wings and eye never move in the same frame** (2026-10-26). Finish one group, then
  the other. This is the user's own allowance, and it is what makes 2 A enough.
- **Wing starts staggered by ≥ 30 ms** — one surge at a time; it still looks
  simultaneous. **At most two eye servos starting in the same frame.**
- **After a move, cut the pulses to the idle group** (PCA9685 channel full-off), so a
  wing held against gravity draws no hold current while the eye moves. Give the wings a
  rest position that needs no holding.
- A **brightness cap** on the LED chain holding it under ~250 mA. (Four stones at full
  white are 240 mA, so the cap only bites if stones are ever added.) *[Superseded 2026-11-01:
  the LED chain is gone. Stones draw 80 mA at most, set by `R82` to `R85`, and need no current
  cap (netlist §3).]*
- **Never a wing move during an e-ink refresh.**
- **Status LEDs full-on or full-off only during a reading** (2026-10-26, netlist §3) —
  never PWM-dimmed. `D19` is "reading in progress", so it is lit during one; dimming it
  would put a switching current on `GND_MAIN` beside the front end. The PCA9685's own
  oscillator keeps running on `3V3_MAIN`. *[Superseded 2026-11-01: `D19` is gone with the
  on-board status LEDs, so nothing on the board shows a reading in progress. The stones are
  dark during a reading, because `VACT` is off (netlist §3).]*
- `U22.OE` on `P0.28` (`PWM_OE`; corrected 2026-11-02 from `P1.07`, moved in the pin review) is the hard kill.
- **Full e-ink refresh on every boot**, never a partial update first: after a power
  cut (a tugged cable now kills the board instantly) the panel's previous-frame RAM
  is invalid and a partial refresh cannot repair it. Always issue deep-sleep after a
  refresh. **[Superseded 2026-10-26:** the display is now a module on a header (`J5`),
  and on that module `EPD_RST` low switches the whole module off. After each refresh,
  hold `EPD_RST` low, and keep it low through every baseline and reading; keep reset
  pulses short so a reset does not power it off. Switching it off loses its RAM just as
  a power cut does, so every `EPD_RST` release counts as a boot: full refresh first
  (netlist §7).**]** *[Corrected 2026-11-02: that is the 1.54 in module's behaviour. Firmware
  must hold `EPD_RST` low through readings once it exists, and whether that powers the unit off
  on the 2.9 in panel is unverified (netlist §7). Until that is checked, the only firm rule is
  that refresh stays outside readings.]*
- **Sweep the wings to a home position on boot**, and give them a gravity rest
  position that cannot foul the eye. *[Corrected 2026-11-02: not straight away. No actuator
  for 2 to 3 s after boot, only with `VBUS_SENSE` at 4.8 V or more and steady, and the sweep
  is staggered like any other wing start.]*
- **Two supply checks read `VBUS_SENSE` (`P0.04`).** They are separate checks; neither
  replaces the other, and netlist §3 now lists both (SAG GUARD and IDLE CUTOUT).
  1. **Idle cutout (2026-10-16).** The low-voltage cutout reads `VBUS_SENSE` and acts on
     **cable sag**, not state of charge. Hysteresis (trip 4.5 V, release 4.8 V, latched
     for a card cycle), sampled only while `ACT_EN` is low. *[2026-10-26: with `ACT_EN`
     low the lead carries only ~30–40 mA, so this check really sees the bank's own output —
     a weak or nearly empty bank — rather than cable sag. Sag under load is check 2's job.]*
  2. **Sag guard during a move (2026-10-26, netlist §3).** Sampled while a move is
     running (`ACT_EN` high): `VBUS_SENSE` below ~4.6 V means the supply is sagging —
     stop the servos and turn the stones off *[corrected 2026-11-02 from "dim the stones":
     they are full on or full off only]*. `PWM_OE` is the hard kill. See the sag-budget
     note above: on a long lead the wing-start surge itself can reach this threshold.

  `R7` now taps `V5`, so the divider dies with `SW1` — it used to hold `P0.04` at 2.5 V
  with the MCU unpowered, forward-biasing the pad's ESD diode and back-feeding
  `3V3_MCU` whenever the crown was switched off but still plugged in.

### What the measurement is, and isn't, protected from

**Corrected 2026-10-18.** An earlier version of this section said there was "no
switching converter anywhere on this board". That was wrong. The boost is gone, and
with it the worst offender — a converter idling in pulse-skip mode beside the front
end, whose bursts are low-frequency and broadband, landing in the EEG band. But the
**LM27762 is a switched-capacitor converter**, it sits in the *clean* domain feeding
the ADS1299's ±2.5 V rails, and it always was the one switcher. (One reviewer also
reports it enters a pulse-skipping mode at the ADS1299's light load; I have not
verified that against the datasheet.) **[Verified 2026-10-26:** SNVSAF7C §6.3.3 confirms
PFM / pulse-skipping at light load. The pulse rate is not limited: it can drop into the
sub-2 kHz range unloaded and rises with load until the part runs at its fixed 2 MHz.
The datasheet gives no rate for the ADS1299's load, so scope `CPOUT` and the ±2.5 V
rails at bring-up.**]** So keep section 7's discipline rather than
relaxing it: flying-cap loop under 5 mm, reservoir tight to the pin, and the part well
away from `VREFP` and the electrode input traces. What the powerbank change removed is
every switching **converter** in the **MAIN** domain. *[Narrowed 2026-10-26: this said
"every switcher". The PCA9685's 25 MHz oscillator still runs on `3V3_MAIN` during a
reading, and the status LEDs would switch if they were PWM-dimmed — hence the full-on /
full-off rule in the firmware list above. Superseded 2026-11-01: D18-D20, U13 and the level shifter are gone; only D1 remains, and it is not PWM-dimmed.]*

The e-ink module (2026-10-26) carries its own booster, off the board. Its current
returns through `J5` pin 2 on `GND_EEG`. *[Corrected 2026-11-02: this said it is switched off
(`EPD_RST` low) through every baseline and reading, so it never switches during a measurement.
That is not an existing protection. No firmware exists yet, so firmware must hold `EPD_RST` low
through readings, and whether that powers the unit off on the 2.9 in panel is unverified
(netlist §7). Until that is checked, the only firm rule is that refresh stays outside readings.]*

A powerbank is **mains-isolated**, so there is no mains leakage path to a wearer's
scalp. **Do not charge the powerbank while the crown is worn.** *[Corrected 2026-11-02, one
rule everywhere: with J6 in, only a bank that is not charging goes on J1, and nothing goes on
J18. Anything else means J6 out and the crown off the head first.]* It also floats exactly
as a cell does, but the floating island now includes the bank and its lead, so:
**strap the bank to the wearer** (inside the costume, lead short and bundled against
the body). A bank sitting on a table near mains wiring changes the common-mode
picture for the worse. *(One reviewer's argument; not measured.)*

### The one new problem the powerbank brings

**Auto-shutoff.** Banks cut off below roughly 30–200 mA; this crown draws ~30–40 mA
during a reading (`3V3_MAIN` 6.5–12 mA, corrected 2026-11-02 from ~15 mA). *[This said ~15–25 mA,
which left out `3V3_MAIN`; corrected 2026-10-26. It is still at or below most banks'
thresholds.]* The fix is `J1`'s **CC pull-downs** (Rd = 5.1 kΩ ±20%, built as
2k+2k+1k from shared reels, one per CC line — **[changed 2026-10-26:** now one 5.1 kΩ 1 %
resistor per CC line, `R53` and `R56`, LCSC `C25905`, already on the panel through the
GM4108 boards; the chain is the fallback if those boards leave the panel (this saves the
`C25905` line only if `R65`, the LM27762's 5.1k, changes too; the GM4108 leaving still
adds `C25792` and `C307331` — panel-shared-parts.md)**]** **[changed 2026-10-30:** still one
per CC line, now the 0201 `C270344`, a new line. The crown no longer uses `C25905`, `C25792`
or `C307331`, so nothing depends on the GM4108 boards (§11)**]**) so the bank detects an attached *sink*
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
*[2026-10-26: the requirement is now a 5 V 2 A supply (user), and the budget above is
sized to it. The specific bank and lead are still unchosen; the lead now also decides
whether a wing start trips the sag guard.]*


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
ceramics; the datasheet singles out VCAP1. ~~`C20` (0.1 µF) could go C0G cheaply.~~ *[Superseded
2026-10-30: the 2026-08-14 JLC snapshot has no in-stock 100 nF C0G from 0201 to 0805.]*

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

**Gate on head motion, not topography.** **[Superseded 2026-10-26:** the board has an LIS3DH; the
gyro-style rotation gate used here maps onto its accelerometer (a rotation gate needs a gyro, which the
LIS3DH lacks; use the accel derivative instead, and re-measure the threshold: the Muse's 25 °/s figure
does not transfer).**]** The board's IMU is now `U16`, an LSM6DS3TR-C — accelerometer **and gyro**, I2C
0x6A, `INT1` on `ACC_INT1`, the Polariser v2's part and already on the panel (netlist §7) — so the
Muse's rotation gate ports to it directly. Two cautions. The gyro powers up off, and when on it draws
from `3V3_MCU` right beside the front end: keep it off during a reading, or measure the noise floor
with it running before gating a reading on it (the accel derivative is the fallback). And re-measure
the threshold on the crown rather than assuming the Muse's 25 °/s.

**Gaze is a separate and so far negative result.** On the Muse, `(AF8 − AF7)/2` gave a 2.4 µV swing
against a 60 µV pass bar. `CH7` (the lateral-orbital-rim bipolar pair, in `netlist.txt`) is the one
untested route to gaze, and nothing about the Muse result says whether it works.

**What is still unvalidated** (see `MUSE_TEST.md`): precision on a real eyelid. A held closure turned out
not to measure as a *long* blink on the Muse (only the re-opening shows), so the seal is now a double
blink (13 of 14 cued doubles sealed, one wearer). The jaw clench is not validated and no longer seals.

---

## 11. 0201 wherever possible (user decision, 2026-10-30)

Decided to shrink the board. This replaces the rule "0201 only for the 100 nF decoupling, 0402
for the rest", whose reason was hand rework. 86 of the 108 resistors and capacitors are now
0201. `parts.csv` is the per-part record, and netlist.txt ("DECISIONS MADE 2026-10-30") lists
every change. Connectivity did not change, only values, packages and LCSC codes.

**What stays bigger, and why:**

| part | stays | why |
|---|---|---|
| R59 (DNP) | 1206 | 250 mW continuous if it is ever fitted, half a 500 mW part's rating |
| C22–C27, C109 | 1 µF 25 V 0402 | 0201 1 µF exists up to 16 V but keeps less of its value at 5 V of bias; C109 also sees the hot-plug ring |
| C18 | 1 µF 25 V 0402 | VCAP3 is reported about 6.9 V above AVSS, so never a 6.3 V part |
| C12, C111 | 22 µF 10 V 0603 | *corrected 2026-11-02:* were 4.7 µF 16 V. `C12` is on `VBUS_DAMP`, not `V5`; `C111` is on `V5` |
| C117, C118 | 10 µF 6.3 V 0402 | added 2026-11-02: on `V5`, whose modelled worst is 6.01 V against 6.3 V (netlist §1) |
| C15 | 10 µF 25 V 0805 | must keep 2 µF at 5 V of bias |
| C13, C14, C105, C21 | 22 µF 25 V 0805 | bulk at 4.5–5 V; no smaller part is proven to hold it |
| C6, C7, C8, C52, C114, C115, C117, C118 | 10 µF 6.3 V 0402 | no 10 µF 0201 exists |
| C16 | 100 µF tantalum, EIA-3528 | nonferroelectric, by datasheet (§9) |

The red LEDs are not recorded here yet: review of the change may still move them. `parts.csv`
has their current values.

**Values that changed:**

| what | was | now | effect |
|---|---|---|---|
| Input filter `C89`–`C96` | 4.7 nF C0G 0402 `C1518204` | 1 nF C0G 0201 `C161371` | pole 169 Hz → 796 Hz (§8) |
| Bias feedback `C42` | same 4.7 nF | same 1 nF | with R25 1 M, pole ~34 Hz → ~159 Hz |
| U21 CT `C108` | 4.7 nF X7R 0402 `C1538` | same 1 nF C0G | ramp ~13 ms → ~2.9 ms at 5 V (TI Eq. 3; Table 2 measures 2.54 ms) |
| `C5`, `C9`, `C17`, `C19`, `C51`, `C110` | 1 µF 25 V 0402 `C52923` | 2.2 µF 10 V 0201 `C335106` | smaller land; confirm the capacitance kept at bias on Murata's curve |
| LED resistors `R6`, `R48`–`R50` | 1k `C11702` | 1k5 `C270361` | LEDs about a third dimmer |
| Q3 gate `R51` | 1k `C11702` | 1k5 `C270361` | with `R52` 10k, the gate still reaches about 2.87 V |
| LED data `R15` | 22R `C25092` | 100R `C270366` | negligible at 800 kHz bit times |
| LM27762 divider | `R61` 2k, `R62` + `R63` 47k + 47k | `R61` 10k, `R62` + `R63` 100k + 1k5 | see below |

The divider: R1 = `R60` 100k + `R61` 10k, R2 = `R62` 100k + `R63` 1k5 gives +2.500 V. R3 = `R64`
100k + `R65` 5.1k, R4 = `R66` 100k gives -2.502 V. AVDD-AVSS is 5.003 V nominal, 4.88–5.13 V
worst case with the FB tolerance and 1 % resistors, inside the ADS1299's 4.75–5.25 V.

`C42` at 1 nF is stable but has less margin than 4.7 nF: modelled phase margin falls from about
59° to about 28°, with an assumed body capacitance. Scope `BIASOUT` for 1–3 kHz ringing on a body
phantom on `J6`, with the crown off the head and the electrode leads out. *[Corrected 2026-11-02:
this said "when the crown is first worn". A bench scope's ground clip ties `GND_EEG` to mains
earth, the path the wearer rule closes, so the check is done only on the body phantom, crown off
the head. Netlist §10 has the test.]*

**Cost:** 27 JLC codes, 17 on the panel, **10 new lines = $15.00** (28 codes, 6 new, $9.00
before). **Panel dependency:** nothing depends on the GM4108 boards now. `C967633`, `C473482`,
`C15525`, `C270361` and `C270366` depend on Polariser v2 (panel-shared-parts.md).
