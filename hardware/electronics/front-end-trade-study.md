# Front end — trade study

Why the ADS1299, written down. Added 2026-12-12 because the justification existed only as
scattered constraints across [design-decisions.md](design-decisions.md),
[external-designs-review.md](external-designs-review.md),
[eog-placement-research.md](eog-placement-research.md) and `netlist.txt`: nowhere did one
document compare the chosen converter against what it replaced. This file is that comparison.
It adds no new measurement. Where a figure is unsourced or unmeasured it says so, because the
portfolio page this feeds has to survive someone asking "how do you know?".

Scope: the biopotential signal chain only — electrodes to digital samples. The board's other
choices (grounds, layout, actuator rail) are in design-decisions.md §3, §7 and §9.

---

## 1. The requirements, and where each comes from

| # | Requirement | Where it comes from |
|---|---|---|
| R1 | Read a signal of tens of µV sitting on **hundreds of mV** of dry-electrode DC offset | measured dry offsets: 15.6–20.9 mV matched pair, 100–300 mV island-vs-reference (eog-placement-research.md) |
| R2 | Preserve a **held** level, not just the movement edge | the Muse failure, 2026-10-24: a gaze step decayed with a time constant of ~0.06–0.15 s, under 2 % left after 0.4 s, held level ~1 µV against a 100–150 µV pulse ([MUSE_TEST.md](../../software/MUSE_TEST.md)) |
| R3 | **Dry** contacts of 50 kΩ–2 MΩ, read passively, no buffer per channel | the headband is dry by choice; `R16`–`R23` 100 kΩ series legs are the only thing between lead and silicon |
| R4 | At least 7 channels: bilateral EOG, EEG bands, plus diagnostics | netlist §5: CH1–CH7 assigned, CH7 a true bipolar gaze pair, CH8 spare for `BIAS_MEAS` |
| R5 | Mains rejection on a battery-powered wearer with **no earth** | no mains reference anywhere; one-wearer rule (design-decisions.md, 2026-11-02) |
| R6 | Detect electrode contact quality **in situ**, no test pads | the crown is sealed once worn; contact is the dominant error term |
| R7 | Survive sharing a 45 × 35 mm board with six servos, four LED channels, an e-ink panel and a charge pump | design-decisions.md §9 |
| R8 | Tell a lifted reference from a real signal | the Phase 1 failure: a lifted ear clip faked a signal |

---

## 2. The candidates

| | What it is | Status |
|---|---|---|
| **Muse 2** | bought consumer EEG headband, 4 channels + reference, 12-bit words over BLE | tested 2026-10-21 and 2026-10-24, rejected |
| **AD8232 + ESP32 internal ADC** | single-lead ECG analog front end module, analog out into the ESP32's own SAR ADC | built as the breadboard rig (`software/firmware/crown_test`), still in use as a bench tool, never the product |
| **ADS1299** | TI 8-channel 24-bit simultaneously-sampling biopotential AFE, `ADS1299IPAGR`, TQFP-64 | chosen, on BC-EYE as `U10` |

Also considered and rejected before this stage, recorded in eog-placement-research.md: optical
gaze (PSOG / camera). Rejected on 67 mA of pulsed IR LED beside a 24-bit front end and on
putting hardware 1 cm from the face — not on accuracy, where it was better.

---

## 3. Requirements against candidates

| | Muse 2 | AD8232 + ESP32 | ADS1299 |
|---|---|---|---|
| R1 µV on hundreds of mV | fail | fail | **pass** |
| R2 held level | **fail, measured** | fail, observed | pass by architecture, **unproven on this board** |
| R3 dry contacts passive | n/a (own pads) | fail | **pass** |
| R4 ≥ 7 channels | fail (4) | fail (1) | **pass** (8) |
| R5 mains rejection, no earth | unknown | partial (right-leg drive) | **pass** (bias drive, selectable taps) |
| R6 contact quality in situ | fail | fail | **pass** (lead-off) |
| R7 coexist on this board | n/a | n/a | **pass** (+4.3–5 mW for the extra channel) |
| R8 lifted reference visible | fail | fail | **pass** (`BIAS_MEAS` on CH8) |

---

## 4. Why each alternative fails

### Muse 2 — fails R2, measured, not inferred

Two cued recordings, three independent analyses each challenged by a skeptic. The headset
removes slow signals **before digitising**, so a held gaze is invisible on every montage and at
any timing. Two earlier readings of mine — "the wearer moved ahead of the cues" and "held gaze
leans the right way 15/16" — were wrong and are withdrawn. The movement itself is clear: a
100–150 µV pulse on AF8−AF7, rightward positive, direction correct on 24/24 and 28/31 cued
moves. So the Muse supports a *glance event*, not a *gaze position*.

This is the measurement that set R2, and therefore the measurement that chose the ADS1299.
It is also thin: one wearer, one fit, one session, glances of unknown angle.

### AD8232 + ESP32 — fails R1, R3, R4, R6, R8

- **One channel.** R4 needs seven. Meeting it with AD8232s means seven parts, seven analog
  domains and seven sets of supply decoupling on a 45 × 35 mm board.
- **AC-coupled by topology.** It is an ECG front end: a high-pass in the signal path is a
  feature for a heartbeat and fatal for a held level. The rig's own runs agree with the Muse —
  "held gaze stayed near the noise in both runs" (crown_test/README.md), 18/20 with a rule
  chosen after seeing the run, then 12/19 with the rule frozen and noise doubled.
  *Open item: the module's actual corner frequency was never recorded, and the AD8232 datasheet
  figures in this file are architectural, not quoted — see §8.*
- **Analog output into a 12-bit SAR.** R1 wants a dry offset of hundreds of mV and a signal of
  tens of µV in the same word. BC-EYE's chain resolves 0.134 µV/LSB at gain 4
  (external-designs-review.md:95). The ESP32's own ADC is roughly four orders of magnitude
  coarser and cannot load a dry electrode without a buffer per channel, which fails R3.
- **No lead-off, no bias readback.** R6 and R8 have no answer on this part.

What it was good for, and still is: it proved the mechanism and the electrode positions on a
breadboard for the price of a module, and it is how the band gets read until BC-EYE has
firmware (headband/docs/build-guide.md).

---

## 5. Why the ADS1299 passes — the specs that decide it

Ranked by how much each one is load-bearing. Datasheet references are SBAS499C.

1. **No AC coupling and no high-pass anywhere in the part.** The signal path is DC from pin to
   code; there is no register for a high-pass. §10.2.2 and Table 29; the datasheet's own words:
   "The ADS1299 24-bit resolution allows the signal to be dc-coupled to the ADC because small
   EEG signal information can be measured in addition to a significant dc offset." This answers
   R1 and R2 together, and it is the one spec that rules out both alternatives on its own.
2. **DC input impedance ≥ 1000 MΩ** (500 MΩ with the lead-off sources on), input capacitance
   20 pF, §7.5. Answers R3: dry contacts read passively through the 100 kΩ legs, which is why
   the active buffers `U19`–`U25` stay DNP on the first build.
3. **Eight simultaneously-sampled channels; one more channel costs 4.3–5 mW** on a chip already
   running. Answers R4 and R7: the eye feature costs zero new parts and no new analog domain —
   the same argument that rejected the optical routes. Simultaneous sampling is also what makes
   `(LT−REF)−(RT−REF)` cancel the reference exactly; a multiplexed converter leaves sample-skew
   residue that does not cancel.
4. **Per-channel PGA**, `GAINn[2:0]` in each `CHnSET` register (05h–0Ch, bits 6:4), gains 1–24,
   §9.6.1.6. Full scale is ±VREF/gain = ±4.5 V/gain. So G4 (±1.125 V) carries referential
   channels with large offsets while G8 (±562 mV) carries the matched bipolar gaze pair, same
   chip, same instant. A fixed-gain part cannot hold two signal classes with incompatible DC
   headroom. Note G24 (±187.5 mV) is **unusable** against dry offsets — see §6.
5. **Integrated bias drive with selectable per-channel taps** (`BIAS_SENSP`/`BIAS_SENSN`,
   `CONFIG3` 0xEC as built, TI's loop network per Fig 38), and the drive readable back into a
   channel with `BIAS_MEAS`. Answers R5 and R8. The AD8232 also has a right-leg drive, so what
   discriminates here is the selectable taps and the readback, not the drive itself.
6. **Built-in lead-off**: `ILEAD_OFF` 6 nA / 24 nA / 6 µA / 24 µA, `FLEAD_OFF` DC / 7.8 Hz /
   31.2 Hz / f_DR÷4, §9.6.1.5. Answers R6 on a sealed wearable with no test pads. Run it at don
   time only — it halves input impedance and costs divider-limited CMRR at these electrode
   impedances.

**Noise, framed honestly.** 0.14 µVrms / 0.98 µVpp at gain 24 and 250 SPS (§7.5, Tables 1–4),
1.08 µVrms at gain 1; DC offset error 60 µV, offset drift 80 nV/°C, gain drift 3 ppm/°C. Against
this project's 3.6–6.4 µV system floor that is 10–45× of margin at every usable gain. The
conclusion the docs draw, and the one to present, is **sufficiency, not superiority**: the
converter can never be the limiting element, so the design effort belongs in contact and
placement. What disqualified the AD8232 was coupling and channel count, not noise.

---

## 6. What the choice costs

- **DC coupling does not hand you a held gaze.** The chain has no analog high-pass and the
  dominant error is slow, so the firmware must detect the **saccade step** (HP 0.1–0.5 Hz,
  LP 15 Hz, dwell ≥ 500 ms, gated around blinks), not the level. "What limits a held gaze is
  therefore never the converter."
- **The top of the gain range is unreachable.** Hundreds of mV of dry offset rails G24, so the
  board runs G4 and G8 and accepts the coarser LSB.
- **Lead-off is not free**: halves input impedance, costs CMRR against electrode imbalance, so
  it is a don-time step rather than a recording mode.
- **The datasheet CMRR is unreachable.** −110 dB min / −120 dB typ at 50/60 Hz (§7.5), but
  effective CMRR is set by source-impedance imbalance: with the chip's 20 pF, a 1 MΩ dry
  imbalance caps it near 44 dB. Mains rejection comes from left-right impedance matching, not
  from the part. Do not quote −110 dB as a property of this device.
- **Boot cost**: the front end blocks for over 3 s waiting on VCAP1 at every power-up, which the
  firmware runs inside the actuator hold-off (`src/main.cpp`, step 5).
- **Part cost and complexity**: a TQFP-64 AFE with ±2.5 V rails from an LM27762, six decoupling
  pairs and a tantalum on VCAP1, against a three-part ECG module. Unit prices for the three
  candidates are **not recorded anywhere in this repo** — see §8.

---

## 7. What is not proven

Do not present any of these as established:

- **R2 is unmet as evidence.** "A DC-coupled ADS1299 front end may keep a held level even at
  these sites" is marked **unmeasured** in eog-placement-research.md. CH7 on this board has
  never been read. The architecture answers R2; the device has not yet demonstrated it.
- **Every noise and CMRR figure in external-designs-review.md** (0.09–0.14 µVrms shorted,
  0.48 µVrms at the socket, 0.56 µVrms simulated, 100–115 dB) is a **pass/fail row on a bench
  checklist**, not a measurement of this board.
- **The 3.6–6.4 µV system floor**, on which the whole "a better converter buys nothing" argument
  rests, has no stated method or instrument.
- **All effective-CMRR derivations** (~44 dB, ~60 dB, −86 dB) are this project's own arithmetic
  from a 20 pF figure that two of the four source files leave uncited.
- **Input bias current consequences contradict each other** across eog-placement-research.md:
  "harmless at gain ≤ 4" versus "the dominant near-DC error, ~165 µV, 15–30° of false gaze". The
  term that settles it — dry-pad DC resistance and its 30-minute drift — is explicitly unmeasured.
- **5–12 µV/degree at a temple or orbital island** is interpolation. Only the 2.6–2.7 µV/deg
  periauricular figure is measured, and on someone else's head.
- **Every register value** in the firmware tables was spot-checked, not bit-checked, against
  SBAS499C.
- The **Muse rejection** is one negative result on one wearer. It is strong enough to set a
  requirement and not strong enough to call a law.

---

## 8. Open items, before this goes in front of a marker

1. **Measure a held gaze on BC-EYE.** The one test that converts R2 from architecture to
   evidence. Until it runs, say "designed to preserve a held level, not yet demonstrated".
2. **Quote the AD8232 from its datasheet.** This file argues from its architecture (single
   channel, AC-coupled ECG topology, analog output). The corner frequency of the rig's module
   was never recorded, and analog.com would not serve the datasheet on 2026-12-12.
3. **Get the ESP32 ADC figures** (bits, reference, nonlinearity, input impedance) from the
   technical reference manual rather than asserting "four orders of magnitude".
4. **Record unit prices** for the three candidates. A design-engineering rubric will ask why a
   TQFP-64 AFE beat a cheap ECG module; the answer is channel count and coupling, and it reads
   better with the price difference stated and accepted.
5. **Specs a reviewer may ask for that are absent from every source file**: channel-to-channel
   crosstalk, channel gain *matching* (only drift is recorded — software re-referencing cancels
   only to the gain match), PSRR with a number (the LM27762 may pulse-skip inside the EEG band),
   and ENOB in band at G4, since "24-bit" is the headline everywhere and the usable figure is
   lower.
