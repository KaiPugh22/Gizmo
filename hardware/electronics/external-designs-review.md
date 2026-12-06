# BC-EYE against OpenBCI and Cerelog (2026-10-31)

Three public ADS1299 boards were read against the BC-EYE netlist: OpenBCI Cyton (V3
schematic, V4 copper, Cyton firmware library), OpenBCI Ganglion (KiCad files, a
different front end but the same wearable job, plus OpenBCI's documentation), and
Cerelog ESP-EEG (V1, V2 and 16-channel schematics, V2 firmware, their noise
characterisation). Each was read by its own reviewer; this file is the merged result.
What changed in the netlist is at the top; the rest is the firmware and bring-up plan,
the bench tests, and the choices that were checked and kept.

Licences: OpenBCI hardware files are CC BY-SA, the Cyton firmware MIT. Cerelog firmware
is MIT; its schematics and docs are CC BY-NC-SA 4.0 and its layouts are not published.
Nothing below copies a file. Fitting a standard TI part or using a datasheet SPI rate is
not copying a schematic. Do not paste their sheets or tables into these docs if the crown
might ever be used commercially.

## Netlist changes made today

| Change | Why | Source |
|---|---|---|
| **U25, U26: TPD4E1B06 ESD arrays on all 8 electrode lines**, right behind J6 on the electrode side of the 100k, return on GND_EEG. One new JLC line, C840093, about $0.37 each. | The ADS1299 is rated 1 kV HBM and a 0201 100k leg flashes over at about 1.3 kV, so the leg does not protect the chip. The array is 0.5 nA max leakage at 2.5 V (0.5 mV worst offset through a 1 M contact), 0.7 pF per line, 5.5 V stand-off: it never conducts inside the input range. README had this as an open decision since the DNP clamps were dropped. | Cyton (D2 to D7), Ganglion (U28 to U30) and Cerelog (D8 to D13) all fit this exact part on every lead. |
| **U10 BIASIN (pin 62) on BIAS_OUT**, a short stub to pin 63. | With CONFIG3 BIAS_MEAS, CH8 can read the bias drive against mid-supply during a reading. A drive sitting at a rail means the right ear clip is off, the failure class that faked a signal in Phase 1. No part, one stub. | Cyton and Daisy copper; TI SBAS499C Figure 34. |
| **U10 BIASREF (pin 60) on GND_EEG.** | CONFIG3 keeps BIASREF_INT = 1. On the bipolar rails mid-supply is 0 V, so grounding the pin agrees with the internal reference and is what Cyton does. | Cyton copper. |
| **SRB1 and SRB2 (pins 17, 18) left open** instead of on AVSS. | SBAS499C 10.1.1 allows either. Open, a wrong MISC1 or CHnSET bit joins inputs to a floating pin, not to the negative rail through the legs: the firmware mistake that would push about 16 uA into the wearer no longer exists in hardware. | Cyton firmware closes SRB2 by default, which is exactly the bit that would do it here. |
| **C116: DNP 1 nF C0G land across R26 and R68** (never across R69). | A high-frequency bypass of the 300k limiter reduces the phase lag the limiter forms with body capacitance, which is where the modelled 28 degree margin goes. DC stays limited, and R69 stays a pure resistive limiter. Fit only if BIASOUT rings on the body phantom with the crown off the head, before halving the BIAS_SENS taps. | Cyton R5 and C16, Ganglion R49 and C46. |
| **USB programming on J1** (U24, R76, R77, C115; pad 12 moved from GND to a 5R-fed VBUS_MCU). | See the USB section. | Cerelog V2 (ESP32 native USB on the same receptacle family), Nordic PS and DevZone. |
| **SPI reason corrected** in gpio_alloc.json and gpio-allocation.md. | The ADS1299 read needs about 4 MHz, not 32. Above about 4 MHz the nRF sends register bytes with no tSDECODE gap and writes fail silently. SPIM3 is no longer required, and avoiding it sidesteps nRF52840 erratum 198. | SBAS499C 9.5.3.1; both firmware readers. |

Not adopted, with the reason: 47 pF per leg to ground (Cerelog) would triple common-mode
conversion behind 100k legs; 2 k or 2.2 k legs (both) trade 25 uA single-fault current for
about 1 mA; gain 24 (both) rails on dry-contact offsets for 7% less noise; SRB2 as the
reference (Cyton) breaks the P and N RC match at 100k; feeding U6 from DVDD_ADS (Cerelog)
and a BIASIN fallback through two 100k (Cerelog) are recorded as options, not done;
Cyton's floating START, hard-tied PWDN and ceramic VCAP1 are datasheet deviations that
work on a desk and are not copied.

## ADS1299 register table and start-up (firmware)

Do not port OpenBCI's `initialize_ads()` defaults: they close SRB2, run gain 24, break
CH7's bipolar pair and would feed CH8's AVDD-tied inputs into the bias sum. Write in this
order, after the start-up sequence below. Values are from the reviewers; confirm each bit
against SBAS499C before the first flash.

| Register | Value | Meaning |
|---|---|---|
| CONFIG3 | 0xEC | internal reference on, BIASREF internal, bias amp on, BIAS_MEAS off |
| CONFIG1 | 0x96 | 250 SPS, daisy off, **CLK_EN 0** (no 2.048 MHz on TP5 beside the inputs) |
| CONFIG2 | 0xC0 | test signal off |
| LOFF | 0x02 | 6 nA, AC at 31.2 Hz; used only in the impedance step |
| CH1SET to CH6SET | 0x20 | gain 4, normal input |
| CH7SET | 0x40 | gain 8, normal input (bipolar gaze pair) |
| CH8SET | 0x81 | powered down, input shorted |
| BIAS_SENSP, BIAS_SENSN | 0x0F | CH1 to CH4 in the bias loop (netlist section 5) |
| LOFF_SENSP, LOFF_SENSN, LOFF_FLIP | 0x00 | off during readings |
| MISC1 | 0x00 | SRB1 open |
| CONFIG4 | 0x00 | continuous conversion, lead-off comparators off |

Never set CHnSET bit 3 (SRB2), MISC1 bit 5 (SRB1) or CONFIG1 bit 5 (CLK_EN) in normal
use. Bias monitoring: CONFIG3 0xFC and CH8SET 0x02 (gain 1, MUX 010) reads BIASOUT on
CH8; MUX 110 and 111 stay banned because IN8 is tied to AVDD.

PWM_OE polarity (passives audit, same day): R40 is now a pull-UP, so the PCA9685's outputs
are disabled whenever P0.28 is undriven: power-up, reset, DFU, a crashed MCU. Firmware
writes U22's registers first, then drives P0.28 low to enable the outputs, and raises it
as the hard kill. (P0.28 since the 2026-11-02 pin review; this said P1.07.) The QSPI pull-up
that stood here went with U12 and R81 on 2026-11-02: no external flash is fitted or fittable.

Start-up. SBAS499C 11.1 needs tPOR (2^18 tCLK = 128 ms) **and** VCAP1 above 1.1 V before
the reset, whichever is longer. VCAP1 charges 100 uF through the internal 9.8 k, so
tau is about 1 s and 1.1 V arrives at 2.4 s (2.9 s with C16 at +20%). OpenBCI's
`delay(50)` resets too early and works by luck.

1. SPI pins high-impedance; wait about 50 ms for the rails (scope AVSS on the first board
   and write down the real figure).
2. PWDN high, RESET high. Wait 3.0 s.
3. RESET low 4 us, high, wait 20 us. SDATAC, wait 10 us. Read the ID: `ID & 0x1F == 0x1E`.
4. CONFIG3, wait 200 ms (the reference start-up spec is 150 ms with 10 uF; C21 is 22 uF).
5. The rest of the table, then read registers 0x01 to 0x17 back (skip 0x12, 0x13) and
   compare. START, then RDATAC. First DRDY after tSETTLE = 16 ms.
6. No baseline until 10 s after PWDN rose. Leave PWDN high between readings.

Boot self-test, electrodes unplugged, copied from OpenBCI's test modes: gain 1 with MVDD
on CH1 reads near 0 V and DVDD/4 near 0.825 V on CH3 (a stand-in for the rail check,
since PGOOD cannot reach a GPIO); shorted inputs (CHnSET 0x21, CH7 0x41) near the
2.16 uVpp spec at gain 4; test signal (CONFIG2 0xD0, CHnSET 0x25, CH7 0x45) at
+/-1.875 mV, 0.98 Hz. Report over BLE on failure and restore the table.

SPI: SCLK 4 MHz or below, mode 1, any SPIM (SPIM1 is free). Overrun character 0x00. GPIO
chip select with a 3 us delay covers tSCCS and tCSH. If register read-back ever
disagrees, run register traffic at 2 MHz.

Sample path: DRDY on GPIOTE, PPI into a TIMER in counter mode, and stamp every frame with
the 32-bit count so a lost sample is visible. Reject frames whose status word does not
start with 0xC. Always clock all 27 bytes. Send per-channel gains and the measured rate
at stream start (the internal clock is +/-0.5%). Scale is 4.5 / gain / (2^23 - 1):
0.134 uV per LSB at gain 4, 0.067 at gain 8. BC-EYE reads electrode minus reference;
OpenBCI reads the reverse, so do not copy their sign flips.

## Lead-off and bias management (firmware)

The 100k legs change OpenBCI's arithmetic: 6 nA across 100k plus a 65 to 120 k dry contact
is 1.0 to 1.3 mV, easy to read, but the 100k must be subtracted. 6 uA would drop 0.6 V
across the leg and 24 uA exceeds the 10 uA figure, so only the 6 nA setting is allowed.

- Impedance step before each baseline, actuators off: LOFF 0x02, LOFF_SENSP 0x3F (CH1 to
  CH6, every scalp and rim electrode once), nothing on CH7 or CH8 (the rim leads feed two
  pins each). Then LOFF_SENSP 0x00 and LOFF_SENSN 0x01 alone for the reference clip.
  Contact = amplitude / 6 nA minus 100k, calibrated per channel on a resistor phantom
  (the source is +/-20%; C89 to C95 cap the reading near 5 M at 31.2 Hz). Clear both
  registers before the baseline. Refuse ILEAD codes 10 and 11.
- No injection during a reading. The live proxy stays the railed fraction and the 50 Hz
  ratio.
- A lifted electrode on a tapped channel drags the bias amplifier and can take every
  channel with it (OpenBCI troubleshooting; Cerelog's "CH1 must always be connected").
  Every second, take any sensed channel that is railed or has its LOFF_STATP bit set out
  of BIAS_SENSP and BIAS_SENSN (SDATAC, write, RDATAC); restore it when it recovers;
  never let the set go empty. If channels are railed at start, PD_BIAS off for about 1 s,
  then on. Cerelog's V2 runs a single tap pair, so one is enough if the loop is unstable.

## USB programming on J1

Yes, as a bench-only port. The nRF52840's USB is on module pads 8 (D+), 10 (D-) and 12
(VBUS). Pad 12 now takes VBUS through R76 and R77 in parallel (5R; the PS limits the source
to 6 ohm) with C115 (10 uF 0402, about 2.5 uF at 5 V, chosen to fit on the module side of the ground split). CORRECTED 2026-11-02: this said pad 12 takes V5, and that the pad held 5.0 V in the hot-plug model. R76 and R77 are on VBUS, ahead of R78, and with the installed parts pad 12 is modelled at up to 5.744 V from 5.25 V, and it does not always pass from 5.5 V (netlist section 1).
U24 (a third TPD4E1B06, 0.7 pF, same line as the electrode arrays) clamps the pair at J1, returned to the J1 ground pins and never through
NT1. J1's A6/B6 and A7/B7 are tied so the cable works either way up. Route the pair at
the panel's DIFF_90 geometry, matched within 2 mm, crossing the ground split within 2 mm
of NT1, no second join.

The chip ships blank, so the bootloader goes on once over SWD: J18 stays, and also covers
recovery, RTT and a locked debug port. Recommended bootloader: Adafruit nRF52 UF2. The
crown mounts as a drive; copy a `.uf2`. Zephyr's `nrf52840_partition_uf2_sdv7.dtsi`
reserves S140 (156 kB) and gives the application 788 kB. About 300 KB of firmware leaves
about 488 KB for art in that slot (netlist section 7). *[Measured 2026-11-24: the worn
build is 254 KB, not 300, and the board JSON enforces a 796 KiB slot, not 788 — so 548 KiB
is free and colour art needs 1.32:1, not 1.5:1. Figures in netlist section 7.]*, and U12 stays out, so colour art,
739 KB raw at 2 bits per pixel, is run-length coded. CORRECTED 2026-11-02: this used to cap
the firmware near 340 kB beside 390 kB of 200 x 200 1-bit art, and to offer MCUboot. That sum
was wrong, 788 less 390 is 398, and the art is no longer sized that way. Flat 1-bit art is
369 KB at 128 x 296, 319 KB at 128 x 256, 390 KB at 200 x 200. Entry
with no button: the application checks for a host at power-up and jumps to the
bootloader; recovery is a jumper from J18 pin 10 to pin 6, fitted with USB out, then USB
plugged in (SW1 is gone, corrected 2026-11-02), with J6 out and the crown off the head.
CORRECTED 2026-11-02: this also offered a double tap on nRESET. That can only be done live
on J18, which the handling rule forbids (J18 leads change with USB out), so it is dropped.
BLE OTA from the same bootloader is the route for a crown that is worn.

**Safety rule, CORRECTED 2026-11-02, one rule everywhere:** with J6 in, only a bank that is not
charging goes on J1, and nothing goes on J18. Anything else means J6 out and the crown off the
head first. J1 or J18 from anything else can tie GND_EEG to a computer's ground. This section
used to say the series resistance on each lead is the only barrier left, 2.3 mA through one
100k leg at 230 V and 13.8 mA through the six-leg reference. That is false above about 7 to
9.5 V. U25 and U26 sit on the skin side of the 100k legs (confirmed in nets.csv), so once they
conduct they bypass the series resistance, and every electrode behaves like a reversed plug.
A mains fault then meets only the skin contacts: an estimated 14 to 66 mA at 230 V (eight contacts
of 20 to 120k in parallel, 1k body), not measured. The application never enables USB except for
the power-up host check (enable, wait about 500 ms for a bus reset, disable; if a host
answered, no ADS start, no bias drive, ACT_EN low, jump to the bootloader). That check is a
convenience, not a barrier: it cannot see a wall charger, a charge-only cable, a bank on charge
or anything on J18, and no firmware exists yet to run it. Silkscreen by J1: "DATA: J6 OUT" and
"5 V ONLY", both on the board. An ADuM3160 isolator in the programming cable is not an
exception to the rule: no programming on a head.

## Bench tests to add to the checklist

Added 2026-11-02: the power items are in netlist section 10, and these rows are the short form.
They are pass or fail. No power test pads exist, on purpose: probe on capacitor pads with a
ground spring at that pin's own ground, 100 MHz or better. The first bring-up supply is 5.0 V, no
higher.

| Test | How | Expect |
|---|---|---|
| Bank and cable | Idle voltage, then voltage at 2 A | Compare with 5.29 V, the modelled source voltage that first reaches a limit when U21 opens at 2 A (1.45 A 5.40 V, re-plug 5.396 V, plug-in 5.474 V) |
| Hot-plug peaks | Shortest and longest cables, real bank | U21 VIN 6.0 V, U6 VIN 5.8 V, pad 12 at C115 5.8 V, DVDD_ADS and 3V3_MCU 3.6 V, 3V3_MAIN 5.5 V, AVSS against GND_EEG +0.2 V; record VACT. Also watch the bank for hiccup |
| Stall release | LCR-measure one MG90S winding, scope VACT during a stall release | Under 300 uH closes it. 1 mH or more needs up to 100 uF polymer or tantalum on VACT, keeping the total under 200 uF |
| Noise floor on the real supply | All inputs shorted internally (CHnSET 0x21), gain 24, 250 SPS, 1 to 50 Hz: (a) linear 5 V, (b) the powerbank at reading load, (c) the bank near empty. Then the 1x test signal. | 0.09 to 0.14 uVrms shorted (OpenBCI and Cerelog both reach the datasheet floor); test signal about 1860 uVrms. Bursts above that: scope CPOUT for U6 pulse-skipping. |
| Shorted at the socket | All 8 J6 signal pins tied, gain 4 | about 0.48 uVrms (3.2 uVpp); the two 100k legs set the floor at 0.40 uVrms |
| Simulated electrodes | 51 k parallel 47 nF on CH1 and REF (Cerelog's method, IEC 80601-2-26) | about 0.56 uVrms, under the 6 uVpp limit |
| CMRR | 1 Vrms 50 Hz on all pins, PD_BIAS off | about 100 to 115 dB, not Cerelog's 135: the 1% legs against 20 pF pin capacitance give about -98 dB. 0.1% parts would not help, dry-contact mismatch swamps them. |
| BLE on the SPI pins | Leads shorted at the electrode end, BLE at its shortest interval and highest power; and BLE packet error rate with the ADS SPI running against stopped, worst head orientation | No spectral lines at the connection-event rate. Nordic marks P1.10 to P1.15 "low frequency only" on the aQFN; the module is a different package, so measure. |
| Venue | A full reading in the real space, rig lit, bank strapped on | 50 Hz ratio per channel under the 0.40 gate |
| Electrode drying | Repeat the Phase 1 test with the electrode set below | contact under 20 k at 10 Hz |

## Harness and electrodes

The GND_EEG wire twisted with each signal lead is a one-end-grounded shield. It helps
against direct mains pickup and should stay, but it gives no CMRR: the ADC subtracts
signal from reference, never signal from its shield. It also adds about 15 to 30 pF per
input, so all eight leads must be the same wire and the same length, 0.3 m or less
(0.5 m at most), run as a left branch (AF7, TP9, LOR_L, REF) and a right branch (AF8,
TP10, LOR_R, BIAS) tied flat along the band, one strain relief at the plug, one 2x08
housing rather than eight plugs. OpenBCI binds all leads together with tape for the same
reason: cable movement is their first-listed noise source.

Electrodes: flat Ag/AgCl snaps at AF7, AF8, LOR_L and LOR_R (bare-skin sites); comb only
if TP9 or TP10 land in hair; ear clips on socket pins 1 (bias, right ear) and 3
(reference, left ear), which is what every OpenBCI kit does. Alcohol prep every wear, gel
or paste for a show. Target 20 k or less at 10 Hz; replace after about 10 uses. Going from
about 100 k to 20 k contact is 14 dB on common-mode conversion and mains pickup, more than
any layout change can give. OpenBCI's snap cables end in female contacts and will not plug
into J6.

## Placement and routing notes

- J6 parallel to U10's input side with pin 1 (bias) at the pin 60 to 64 corner and pin 15
  (AF7) at the IN1 end, so no input trace crosses another. The clamps U25 and U26 sit
  between J6's signal row and the resistors. Socket to ADS target about 12 mm pad to pad
  (Ganglion's header to first amplifier is 4 mm); the old 30 mm figure was for an FPC.
- Ground: the Ganglion cuts a 0.5 mm moat into its single ground on every layer, leaving a
  neck at the ADC. NT1 keeps servo current out of GND_EEG but not radio bursts or the
  e-ink switch-on on their way to NT1. Worth trying at routing: slits from two edges in
  every GND_EEG zone ending at U10, pins 33 to 52 on the digital side and 1 to 32 and 53
  to 64 on the analog side, nothing crossing a slit on any layer.
- Rails: Cyton gets clean results with 8 caps on the back because AVDD and AVSS are plane
  islands under the ADC. On a single-sided 45 mm board, an AVSS island on In1 under U10's
  body with AVDD beside it on the AVDD-pin side lets the rail pairs sit at 5 mm through
  the pour if 3 mm cannot be met everywhere; C20 stays within 2 mm.
- The USB pair and the SPI bundle stay off the input lanes. U6 and its caps go on U10's
  far side from J6, 5 mm or more from any input pad.

## Kept as is, now with a reason on record

100k legs (0.40 uVrms of thermal noise against a 3.6 to 6.4 uV dry-contact floor, in
exchange for 25 uA single-fault current instead of about 1 mA); the differential-only
1 nF C0G filter; gain 4 and 8 (OpenBCI's own docs say 24 is too high on dry headbands);
the six-resistor reference fan-out with SRB1 off; reference and bias on opposite ears; the
separate U5 for DVDD (Cyton shows it is not essential, so it is the first part to drop if
placement runs out of room); the bipolar LM27762 rails and the tantalum VCAP1; the bank
strapped to the wearer (OpenBCI mounts board and battery on the band, practice rather than
a measurement); the 2x08 pin order, which already follows the chip edge.

## Not verified

Schematic PDFs with no text layer were read as images, so some values come from part
numbers. Cerelog publishes no layout files and no noise data on USB power or with BLE on.
The ME6211 and nRF52840 VBUS absolute maximums and the ISP1807 D+/D- pads were taken from
the datasheets as quoted on DevZone and in gpio-allocation.md, not re-read from the
source. The register values above came from two reviewers and were spot-checked, not
bit-checked in full.
