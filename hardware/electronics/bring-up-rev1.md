# BC-EYE rev 1 — bring-up record and errata

First articles arrived **2026-12-01** and were powered up the same day on a current-limited
bench supply. This file is the test record and the change list for the next revision.
Design rationale stays in [design-decisions.md](design-decisions.md); the pass-or-fail bench
list is `netlist.txt` section 10. Interactive probe map (coordinates, search, back-side
mirror): https://claude.ai/artifact/Wd3kcgGZZGsCDGNhzY13VE

Coordinates below are **millimetres from the top-left corner of the board as seen from the
component side with the USB-C at the top**, matching the board file (origin 170, 20).

---

## 1. Result: the power tree passes, completely

All five regulators and the load switch behave as designed. Nothing was reworked and no part
was changed. The board is cleared for header soldering.

Supply 5.00 V, 100 mA limit, into J1 through a USB-A female breakout and an A-to-C lead.
No firmware on the board, nothing soldered into any header.

| rail | red probe | black probe | measured | expected |
|---|---|---|---|---|
| supply current | — | — | **0.16 W = 32 mA** (incl. USB meter) | 10–40 mA |
| D1 power LED | — | — | **lit** | lit |
| V5 | R59 pad 1 (18.36, 24.52) | R59 pad 2 (21.29, 24.52) | **+4.98 V** | ~4.98 V |
| 3V3_MCU | J18 pin 1 (17.68, 1.86) | J18 pin 2 (17.68, 4.40) | **3.30 V** | 3.30 V, < 3.6 V |
| VACT (must be off) | J24 pin 5 (26.56, 32.00) | J24 pin 6 (24.02, 32.00) | **0 V** | 0 V |
| PGOOD → both ±2.5 V rails | TP10 (11.45, 23.85) **back** | J18 pin 2 (17.68, 4.40) | **0 V = good** | low |
| DVDD_ADS | U5 pin 5 (22.91, 11.60) | J18 pin 2 (17.68, 4.40) | **3.30 V** | 3.30 V, < 3.6 V |
| 3V3_MAIN | U23 pin 5 (25.15, 23.44) | R59 pad 2 (21.29, 24.52) | **3.30 V** | 3.30 V, < 5.5 V |

Unpowered resistance, read both polarities. All climbed, none shorted:

| check | red | black | measured | reading |
|---|---|---|---|---|
| 3V3_MCU → GND_EEG | J18 pin 1 (17.68, 1.86) | J18 pin 2 (17.68, 4.40) | 5 kΩ / ~46 kΩ | R6 1k5 + D1, and R86 1k into U11's ESD diodes. Asymmetry is by design |
| V5 → GND_MAIN | R59 pad 1 (18.36, 24.52) | R59 pad 2 (21.29, 24.52) | ~5 kΩ rising, then MΩ | unreliable — 42 µF on V5. Confirms no short only |
| DVDD_ADS → GND_EEG | C6 pad 1 (21.43, 11.21) | J18 pin 2 (17.68, 4.40) | 28 kΩ | R75 100k into the ADS1299 CLKSEL ESD diode |
| AVDD → AVSS | C7 pad 1 (14.93, 24.77) | C16 pad 2 (16.19, 28.40) | no stable reading | abandoned — 0402 contact. Superseded by PGOOD |

### The whole tree is testable with no firmware, and that is deliberate

Every regulator's enable sits on its own input: `U4.EN`, `U5.EN`, `U23.EN` and the LM27762's
`EN+`/`EN-` are all tied to `V5`. So all five rails come up the instant V5 does. Meanwhile
`U21.ON` is held down by `R11` 100k and `U22.OE` is held up by `R40` 100k, so a blank MCU
leaves the servo rail dead and the PCA9685 outputs disabled. Confirmed on the real board.

### Two things that read as faults and are not

- **A brownout while probing is the bench supply current-limiting, not F1.** F1 is a 3 A hold
  PPTC; nothing at these currents comes near tripping it, and it does not protect U21 anyway
  (README item 8). Repeatedly bridging `C16`, the 100 µF AVSS tantalum at (17.72, 28.40),
  collapsed the analog rails and the supply folded back. Harmless, but it is the reason to
  probe the big pads.
- **Only AVSS should ever read negative.** A minus sign on any other rail means the leads are
  reversed at the pads or swapped at the meter's own jacks. With the USB-C upward, the **left**
  R59 pad is V5 and the right is GND_MAIN.

---

## 2. Errata for the next revision

### 2a. Nothing on the board is labelled

Reference designators are hidden on **130 of the 145 footprints**. Only F1, J1, J5, J6, J18,
J22, J24, Q1, R86, U4, U6, U10, U11, U21 and U22 carry a visible ref. Combined with 2c, the
only way to find a passive at the bench is to read its coordinate out of the `.kicad_pcb`.

*Fix:* show refs on at least every probe target and both DNP lands, or commit a fab drawing /
assembly PDF to the repo so there is something to look at away from KiCad.

### 2b. Pin 1 is not marked on any header

`netlist.txt:1862` (*"Silkscreen J5, J18 and J22 with what they are; mark pin 1 on each"*) and
`netlist.txt:1890` (*"Silkscreen the signal pin at every electrode socket"*) are both still
unticked, and J18 was genuinely ambiguous in use.

*Fix:* tick both. A pin-1 square or dot plus a function label on J5, J18 and J22. **J6 matters
most** — the plugs are not keyed and backwards bypasses the 100k limiter (`netlist.txt`
section 6), which is a wearer-safety item, not a convenience.

Until then, J18 can be identified from the board alone: pins 2 and 6 are both `GND_EEG` and sit
two positions apart, so the row holding two mutually shorted holes is the even row, and pin 1 is
the hole beside pin 2 in the outer row, at the end nearest the USB-C.

### 2c. There is no schematic

`hardware/electronics/pcb/EEG 1/EEG 1.kicad_sch` is 230 bytes — a blank A4 sheet with an empty `lib_symbols`. The
design is netlist-first: `parts.csv` + `nets.csv` → `import_to_kicad.py` → footprints placed
straight into the PCB. Eeschema's Find therefore returns nothing for any designator, which cost
real time during bring-up.

*Fix:* not worth back-filling for rev 1, but say so in the handoff. In the PCB editor, Find
needs **"Search hidden text"** enabled or it skips 130 of the 145 parts.

### 2d. "No power test pads" was right for noise and wrong for bench work

The decision is recorded in `netlist.txt` section 10 (*"No dedicated power test pads exist, and
that was decided on purpose: probe on capacitor pads with a ground spring"*). In practice,
freehanding a meter probe onto 0402 pads cost time and shorted C16 more than once.

*Fix for rev 2:* add 1 mm pads on V5, 3V3_MCU, DVDD_ADS, 3V3_MAIN, AVDD and AVSS, each with a
ground pad beside it, **on the back** where they are away from the front end and cannot act as
antennas near the electrode traces.

### 2e. R74 at 100k makes PGOOD fragile to probe

`R74` is 100k (chosen over the datasheet's 10k to draw 50 µA instead of 500 µA). That source
impedance is fine for a meter but floats on a marginal contact — TP10 gave 0.65 V, 1.2 V and
1.6 V against various references before settling at 0 V against ground.

*Fix:* optional. 10k would be more forgiving for 450 µA more. Either way, **always read TP10
against ground**, never against another rail.

---

## 3. What to keep

- **The R59 DNP land is the best probe pair on the board.** 1206, bare, V5 on pad 1 and
  GND_MAIN on pad 2, 2.9 mm apart, with no component to damage. Do not shrink it.
- **TP10 / PGOOD earned its place.** One 2 mm pad replaced two awkward 0402 probes for the
  ±2.5 V pass/fail, because the LM27762 asserts it only when both outputs are above 95%.
- **A through-hole ground post works both sides.** A scrap of solid-core wire pushed into J18
  pin 2 pokes out the back, so the same clip grounds front and back probing.
- **The first-power-up discipline held.** 5.00 V on a current-limited supply, no bank, nothing
  in the headers: the only two incidents were self-inflicted probe shorts and the limit caught
  both.

---

## 4. Session 2026-12-02: the analogue front end, and what the bench cannot tell you

A four-hour session that proved the signal path and failed to produce an EEG reading. The
failure is worth more than the proof, because most of it was measurement error rather than
hardware, and the same traps are waiting for the next person.

### 4a. What is now proven good

| Thing | Evidence |
|---|---|
| ADS1299, PGA, all gains | internal test signal read 1865–1871 µV against 1875 expected: under 0.5 % on all seven live channels |
| SPI link and DRDY timing | 2499 frames in 10 s, **0 bad status, 0 missed**, repeatedly |
| CH8 powered down | reads exactly 0.0 µV, as `CH8SET = 0x81` intends |
| J6 pin 3 and pin 15 solder joints | socket phantom (§4c) produced a quiet in-range channel |
| `R16`, and the whole `R41`–`R46` reference fan-out | same test — current flows through them |
| Electrode leads, snaps, silver cloth | meter continuity from each cloth face to `R16` pad 1 and `R46` pad 1 |
| Firmware recovers from the hang | clean boot and correct `id` after every power cycle |

### 4b. `loff` does not measure contact impedance. Do not read it as one.

**This cost the whole session.** `cmd_lead_off()` in `software/firmware/bc_eye/src/console.cpp` reports

```c
const float uv = fabsf(ads_to_microvolts(frame.ch[ch], ch));
if (uv > peak[ch]) peak[ch] = uv;
```

the **single largest absolute sample in one second**. Not the amplitude at the 31.2 Hz
injection frequency, not an RMS, and unfiltered. So it includes any DC offset, it is set by one
noise spike in 250, and a saturated channel reports exactly full scale — 1,125,000.1 µV at
gain 4 means only "this channel is clipped".

Its own help line says `Contact = amplitude / 6 nA, minus the 100k leg`, which invites exactly
the wrong reading. Hours were spent converting those peaks into megohms and reasoning about
electrode contact from the result. Every such figure in this session's notes was meaningless.

*Fix:* either make it a real measurement — correlate against the 31.2 Hz injection, or report
peak-to-peak after removing the mean — or change the help text to say it is a raw maximum and
useful only as a clipped/not-clipped indicator. `stream`'s RMS over 1250 frames is the honest
number and should be preferred for anything quantitative.

### 4c. The socket phantom works, and is the only bench test here that gave a clean result

A jumper wire between **J6 pin 3 and pin 15**, nothing on skin:

| | Unbridged | Bridged |
|---|---|---|
| `loff` CH1 peak | ~90,000 µV | **719.6 µV** |
| `stream` CH1 RMS | ~16,000 µV | **156.6 µV** |

That is the conduction proof for both header joints and the reference fan-out. Note the loop is
`R16` 100k in series with `R41`–`R46` **six 100k in parallel** (16.7k), about 117k, not the 200k
a single reference leg would give. A repeat of the identical bridge later read 418 µV, a 1.7×
spread, which is further reason not to treat the peak as calibrated.

This closes the first half of the netlist checklist item at `netlist.txt:1836`.

### 4d. Never short BIAS_ELECTRODE to REF_BUS

`BIAS_ELECTRODE` is an **actively driven output**, reaching J6 pin 1 through `R26` + `R68` +
`R69` (300k) with its own feedback loop via `BIAS_INV` and `C42`. Shorting it directly to the
reference node closes that loop on itself and latches the input network to a rail: with bias,
reference and signal all clamped together, CH1 sat at **1,071,750 µV RMS, 95 % of full scale,
sustained**. A body between those electrodes presents real impedance; a vise does not.

*The phantom must use resistors, not shorts* — which is what `netlist.txt:1836` always said:
"resistors for the contacts, a capacitor for the assumed body capacitance". Three resistors of
roughly 10k from pins 1, 3 and 15 to one common node is the test to run.

### 4e. CORRECTED 2026-12-02: the CONFIG3 reading was wrong in four places

The session repeatedly read `CONFIG3 = 0xEC` as "the chip says the bias lead is off", and built
several conclusions on it. **All of that was wrong.** The bit positions were guessed rather than
looked up. SBAS499C Figure 53 and Table 15 give:

| bit | field | 0xEC | meaning |
|---|---|---|---|
| 7 | `PD_REFBUF` | 1 | internal reference buffer enabled |
| 6:5 | reserved, always `3h` | 11 | correct |
| 4 | `BIAS_MEAS` | **0** | open — *not* enabled, as was claimed |
| 3 | `BIASREF_INT` | **1** | internal (AVDD+AVSS)/2 — *not* external |
| 2 | `PD_BIAS` | 1 | bias buffer enabled |
| 1 | `BIAS_LOFF_SENS` | **0** | bias sense **disabled** |
| 0 | `BIAS_STAT` | **0** | **"BIAS is connected"** |

Four separate errors, and the important one is the polarity: Table 15 says **`0 : BIAS is
connected`, `1 : BIAS is not connected`**. The bit was read backwards all evening.

It is moot anyway, twice over. `BIAS_LOFF_SENS` is bit 1 and reads 0, so the sense function is
off and `BIAS_STAT` is not being driven. And §9.3.2.4.4 is explicit:

> During normal operation, the ADS1299-x BIAS lead-off at power-up function cannot be used
> because the BIAS amplifier must be powered off.

`PD_BIAS` is 1, so the bias amplifier is on, so bias lead-off cannot work at all in this
configuration. **`BIAS_STAT` carries no information here and should never be quoted again.**

### 4f. RETRACTED: there is no `BIASREF_INT` disagreement

An earlier version of this section claimed the firmware set `BIASREF_INT = 0` against
`netlist.txt:877`'s stated intent of 1. That was the same bit-shift error. `BIASREF_INT` is
**bit 3**, and in `0xEC` it is **1** — internally generated mid-supply, exactly as the netlist
says and exactly as SBAS499C recommends for EEG:

> Set the BIASREF_INT bit in the CONFIG3 register to input the internally generated analog
> mid-supply voltage the noninverting input of the bias amplifier.

**The firmware's `CONFIG3` is correct.** No change wanted.

### 4g. RETRACTED 2026-12-02. The noise floor is 15-25x the project's recorded figure

**This section is wrong and is kept only so the error is not repeated.** The measurement
below shorted the LEADS at the electrode end, so it contained the connector, both 100k
legs, C89-C95, the ESD clamps and the leads' own pickup. It was never the part's floor.

Measured properly on 2026-12-02 with `noise` - inputs shorted inside the ADS1299, nothing
external connected - every live channel reads 0.130 to 0.140 uV RMS at gain 24, inside the
0.09 to 0.14 uV band this project asks for. The part, the LM27762 split rail and the
internal reference are all at the datasheet figure. See software/firmware/bc_eye/README.md, "The
noise floor: the part is at the datasheet figure".

The original text follows.

With CH1's input **dead shorted** — no electrode, no body — `stream` read **91.4 µV RMS** at
gain 4. The project's measured floor is 3.6–6.4 µV (`eog-placement-research.md`).

`config.yaml` sets blink detection at 75 µV, so the floor sits *above* the threshold it must
detect against. Unfiltered, so the 50 Hz notch and 1–40 Hz band-pass will cut it — and `stream`
cannot show the filtered figure — but this is the first hard evidence that the unshielded,
untwisted leads matter. Settle it with `line_noise_ratio` once a loop works.

Shielding is **not** what blocked this session, and a metal band is the wrong answer to it
(§4h). Twisted pairs with the shield landed at the board end only remain the netlist's plan.

### 4h. Dry-electrode comfort: it is contact area, not spring force

The mastoid arms were the only stations that hurt. The arithmetic says why: at the computed
0.46 N, a 4 mm snap stud alone is **36.6 kPa**, while the same force on a 12 mm pad is 4.1 kPa.
Capillary pressure is about **4 kPa**, and sustained contact above it occludes blood flow — the
standard threshold in seating and prosthetics. The mastoid is the worst site on the head for it:
bone under thin skin with no fat to spread the load. The forehead pods run a *higher* force,
0.76 N, and did not hurt, because the area is larger and better padded.

*So widen and flatten the pad; do not weaken the spring,* which would cost contact impedance and
halving 36 kPa still leaves 18. Check too that the silver cloth lies flat rather than doming over
its stud — domed, it loads through the stud and you get the 36 kPa case whatever the pad size.

This also supplies the missing data for headband open question 1 (`hardware/cad/headband/docs/handoff.md`),
which was waiting on exactly this: TP9/TP10 dry contact, and whether it forces the short band.
Dropping TP9/TP10 costs the two alpha sites, two of the four `EEG_MONTAGE_ROWS`, and jaw-clench
detection (a 20–40 Hz power ratio on TP9/TP10 in `config.yaml`). Open question 4, the
kitchen-scale force reading, still gates all of it: 0.46 / 0.53 / 0.76 / 1.25 N are computed,
never measured.

### 4i. Firmware defects found

1. **Hangs on rapid console sequences.** Twice, both during a quick `reg` → `loff` → `stream`
   run. USB stays enumerated because TinyUSB runs in an interrupt, so the port looks alive while
   `loop()` is dead — `id` simply never answers. Recovers on a USB power cycle. Suspect the
   repeated `ads_start_stream()` / `ads_stop_stream()` cycling.
2. **`?` help text corrupts after about five lines** (previously known, still present).
3. **`loff`'s misleading help line**, §4b.

### 4j. Method notes for next time

- **Remove the phantom before testing anything else.** A reading of 418 µV was attributed to the
  electrode leads while the socket jumper was still fitted. That one mistake produced an
  imaginary intermittent fault and cost an hour.
- **Identify a lead by net, not by counting holes.** Every electrode net has a reachable 0201
  pad, the J6-facing side of its 100k leg: `R69.2` = BIAS, `R46.1` = REF_BUS, `R20.1` = E_LOR_L,
  `R22.1` = E_LOR_R, `R19.1` = E_TP10, `R18.1` = E_TP9, `R17.1` = E_AF8, `R16.1` = E_AF7. Probing
  a cloth face against one of those names the net in seconds, and does not depend on errata 2b.
- **A meter and the ADS1299 do not agree about what conducts.** The meter pushes a volt or more
  and punches through surface films; lead-off uses 6 nA. Cloth-to-cloth read 2 Ω on the meter
  while the channel read full scale. Meter continuity is necessary and nowhere near sufficient.
- **CH7 is the only channel that does not share `REF_BUS`**, so it is the only one whose faults
  are its own. With the reference open, CH1–CH6 all read the same meaningless value — five
  channels agreeing within one percentage point is the signature of a shared open node, not of
  five bad electrodes.
- **CH7 is blind to blinks by design.** A symmetric lateral-orbital-rim pair has zero vertical
  crosstalk; blinks are vertical. Blinks live on AF7/AF8 (CH1/CH2). Do not hunt for them on CH7.

### 4k. What SBAS499C actually says, and what it changes

Read from the datasheet directly (Rev. C, January 2017) after the session, because guessing at
it had already cost two false findings (§4e, §4f).

**The common-mode window closes as gain × differential range opens.** §9.3.1.3.1, Equation 4:

```
AVDD - 0.2 V - (Gain x VMAX_DIFF)/2  >  CM  >  AVSS + 0.2 V + (Gain x VMAX_DIFF)/2
```

The PGA outputs saturate within 200 mV of either rail. On this board AVDD = +2.5 V, AVSS =
−2.5 V, gain 4. If you want the **full** ±1.125 V differential range, the common mode must stay
within **±50 mV of 0 V** — a 100 mV window. For real EEG at ±10 mV differential it opens up to
about ±2.28 V, so this is not a problem *when the bias loop is working*. It is the reason an
uncontrolled common mode rails a channel instantly, and it is why the bias amplifier is not
optional on a DC-coupled front end.

**The bias amplifier's first job is exactly this.** §9.3.2.5:

> The bias amplifier provides a bias voltage that, when applied to the patient, keeps the
> measurement electrode common-mode voltage within the rails of the ADS1299.

**Its DC gain depends on how many inputs are enabled.** Equation 11: `Vout/Vin = Rf x N / 330k`,
where N is the number of channel inputs routed into the derivation, and

> To enable an electrode as an input to the bias amplifier, set the corresponding bit in the
> BIAS_SENSP or BIAS_SENSN register.

So `BIAS_SENSP = BIAS_SENSN = 0x0F` enables **N = 8** (CH1–CH4, both polarities). Those eight
inputs are averaged to estimate the body's common mode. **With electrodes on only CH1, seven of
the eight are floating 100k-terminated nodes**, so the amplifier's estimate is formed mostly from
nodes at arbitrary potentials and then driven back into the wearer. This remains the leading
hypothesis for the session's failure, and it explains why wet gel and dry cloth failed
identically: electrode type is irrelevant if the loop is derived from unconnected inputs.

*Action:* set `BIAS_SENSP`/`BIAS_SENSN` to only the channels that have electrodes — `0x03` for a
CH1/CH2 forehead pair — or fit four electrodes so CH1–CH4 are all live.

**The firmware runs six lead-off current sources where TI says use one.** §9.3.2.5:

> Note that when configured in a referential montage, only use one lead-off current source with
> the reference electrode.

BC-EYE is a referential montage for CH1–CH6, and `loff` enables injection on all six. Six
sources sharing one reference return is not the measurement TI describes, which is a second
reason — on top of the raw-maximum reporting in §4b — that `loff`'s numbers were never
trustworthy.

**TI's own patient model gives the phantom values.** Figure 37's skin/electrode-contact model is
**51 kΩ in parallel with 47 nF**, behind a patient protection resistor. Build the phantom with
those, not the 10 kΩ guessed earlier: three 51 kΩ resistors from pins 1, 3 and 15 to a common
node, with 47 nF across each if you want the AC behaviour too. That is the concrete form of the
checklist item at `netlist.txt:1836`.

**Still not answered by the datasheet**, and worth a second pass: whether 300 kΩ (`R26`+`R68`+
`R69`) in the BIASOUT path is within the loop's stable range. §9.3.2.4.5 says only that

> Stabilizing the entire loop is specific to the individual user system based on the various
> poles in the loop.

A TI forum thread reportedly has a user seeing BIASOUT reach +3 V on ±2.5 V rails with a 4 kΩ
network, fixed by adding series resistance — but that page returned HTTP 403 and only its search
summary was available, so treat it as a lead and not a fact.

## Bench, 2026-12-14 (Kai at the board, laptop USB, J6 out)

- **Stones:** all four light, one at a time and all together; V5 moved 5.216 to 5.207 V with all four on. Swords
  (stone 3, J24 pin 3) was dark at first: 0 V on pin 3 with the stone on, V5 steady, so an open LED circuit; Kai
  fixed it at the lead and it lit.
- **E-ink, not working yet.** `card` returns in about 0.3 s ("the panel ignored us"). `epd probe` (bench build,
  draws nothing) first found BUSY undriven, no reaction to reset and no ID; Kai then cleared a short in the cable
  block, after which BUSY is driven (reads 1 under both pulls), so the panel has power. Refresh still ignored with
  clock/data as wired and swapped (`epd swap on`). Then found: module pin 6 (DC) wire was floating (reconnected, not
  yet retested), module pin 1 (GND) beeping to pin 4 (clock, by Kai's trace) and GND to VCC beeping; J5 pins 1-2
  read 3.3 V with the panel on, so not a hard supply short. Next: retest `card` with DC on; read GND-to-pin-4 in
  ohms. Module pins 3/4 order vs the 2026-11-24 silkscreen note is unresolved (Kai traced data on 3, clock on 4).
- **Flashing:** the 1200-baud touch upload stopped working (reset straight back into the app; PlatformIO still said
  SUCCESS). Fixed in software: `dfu` console command plus a UF2 drive copy in `tools/flash.py`; the J18 pin 10
  bootloader note was wrong, a double reset on J18 pin 5 to 6 is the manual way in. `software/firmware/bc_eye/docs/flashing.md`.
- **Firmware on the board:** `bc_eye` built 2026-12-14 13:59, with the wing fans on J18 (P0.02 right, P0.03 left).
