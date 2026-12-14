# BC-EYE firmware: reference and bench log

> The short overview is [README.md](README.md). This file is the long version. It has the
> reference sections at the end (from [Flashing](#flashing) on), and before them a dated log
> of what was found on the hardware, written as it happened. File names in the dated
> entries can predate the 2026-12-14 tidy, which moved `src/` into folders. For example,
> `src/reading.cpp` is now `src/reading/reading.cpp`.

The crown's own board: 45 x 35 mm, 4 layers, `U11` = HJSIP HJ-840 (nRF52840). This is not
the breadboard rig — [`../crown_test`](../crown_test) is an ESP32 and stays as it is.

**What is here:** board support, the drivers, the load-bearing supply and actuator rules,
and the reading itself. A whole session runs on the board — contact check, baseline,
reading, card, reveal — plus a console to exercise each part on its own.

A reading seals when the wearer blinks twice in quick succession - the deliberate gesture -
or on its timer if they do not.

**What is not here yet:** the 78 card images, the gaze channel and BLE. See
[Known gaps](#known-gaps).

Several numbers in [`src/config.h`](src/config.h) are marked `BENCH`. They are first
guesses from the design notes, and the notes say outright to measure them on the real
board. Nothing goes on a head before that pass.

Both builds are clean. On 2026-12-14 `bc_eye` (the crown) uses 34.1% of flash and 82.2% of
RAM; `bc_eye_debug` 40.5% and 85.8%. Nearly all of that RAM is the reading, and most of that
is the blink detector's thirty-second noise window: 33 s of two signals as int16 microvolts
(33 kB), and a buffer big enough to filter 30 s of it in one pass (31 kB). If something
later needs the space, those are the two levers - the window could be shortened, or that
buffer shared with the pipeline's filter buffers, which are never in use at the same moment.

## Layout

`src/` is this board and nothing else: the supply and actuator rules, the state machine
and the reading, the bench console, the generated pin map, the tunables, and
`board_drivers`. Seventeen files, about 4,900 lines.

The split that matters inside `src/` is **what a worn crown runs** against **what is bench
equipment**:

* [`src/main.cpp`](src/main.cpp) is the application: the boot order, the one state machine
  (`IDLE -> CONTACT -> BASELINE -> READING -> REVEAL`, plus `FAULT`), and the main loop.
  Its opening comment is the map of the whole firmware - start there.
* [`src/reading.cpp`](src/reading.cpp) is what happens inside each phase: one enter
  function and one step function per phase, called by `main.cpp`'s state machine.
* [`src/console.cpp`](src/console.cpp) is the bench console - every line behind
  `BRINGUP_CONSOLE`. The crown build (`env:bc_eye`) compiles it away and leaves the USB
  peripheral off, so what is left is `main.cpp`, `reading.cpp` and the drivers.
* The driver entry points that only the console calls - the ADS1299 self-tests, the
  lead-off step, the register dump - stay in their drivers, because moving them out would
  mean publishing those drivers' private state. The linker drops them from the crown build.

Code that was removed rather than moved, and the dated `superseded/` backups, were taken
out of the tree on 2026-12-14 (commit f655861); git history keeps every one of them. Who
wrote what, which algorithms are somebody else's, and where AI tools were used, is in
[`CREDITS.md`](CREDITS.md).

Everything else is a library under `lib/` - seven of them. One is Jean-Marc Zingg's panel
class; the IMU and the PCA9685 are driven by Adafruit's libraries straight from
[`src/board_drivers.cpp`](src/board_drivers.cpp); the FFT and the filter sections are
Arm's CMSIS-DSP. [`CREDITS.md`](CREDITS.md#upstream-libraries-what-was-swapped-in-and-why) has the record
of what was swapped in and what could not be:

**[`lib/crown_dsp`](lib/crown_dsp)** - the reading pipeline: zero-phase filters, Welch PSD,
band powers, contact quality, artefact gating, the robust baseline, the suit features, the
78-card deck and the reference-free double-blink seal. Its FFT and IIR sections are
CMSIS-DSP's, on the board and on the host alike, which is what lets
[`test/host`](test/host) compile the same code for a Mac and diff it against scipy with
`tools/check_dsp.py`.

The per-placement thresholds the laptop's blink and closure tools run on are **not** in
`config.yaml`. `tools/calibrate.py` fits them and saves them on the laptop, in
`data/capture/calibration.json` (until 2026-12-14 they were stored in the board's flash,
but the firmware never read them): [Calibration and the seat check](#calibration-and-the-seat-check).

`tools/make_app.sh` builds three clickable apps into `~/Applications`. **BC-EYE** is a
native window over both jobs and the one to use; **BC-EYE Calibrate** and **BC-EYE Flash**
are the Terminal-window versions, kept because the window runs the same Python underneath
and when that Python is what is being diagnosed, a shell is where you want to be.
[Flashing](#flashing) covers the one real trap: the board has no reset
button, so flashing the crown build `bc_eye` - which has USB off by design - locks it out
of USB uploads until a jumper is fitted at `J18`. That is why `bc_eye_debug` is the
default environment.

**[`lib/ads1299`](lib/ads1299)** - the eight-channel front end. It waits for VCAP1 rather
than a fixed 50 ms, keeps a tSDECODE gap after every register byte, reads back every
register it writes, and serves DRDY from an interrupt into a frame queue. The montage is
not its business: the register table, the gains and the channel roles arrive in a config.

**[`lib/crown_epd`](lib/crown_epd)** - the refresh wrapper, which owns the three panel
rules: every release of RST is a boot so the refresh is always full, RST goes back low
afterwards, and a refresh that returns implausibly fast is reported rather than believed.

**[`lib/GxEPD2_290c_FPC7519`](lib/GxEPD2_290c_FPC7519)** - the panel class for the
four-colour 2.9 inch e-ink on the FPC-7519 flex. The one library here that is **not ours**:
it is Jean-Marc Zingg's `GxEPD2_213c_GDEY0213F51` resized from 128x250 to 128x296, and it
carries GxEPD2's GPL-3.0. Upstream has no class for this module - its own 2.9 inch
four-colour panel is 168x384 on a different controller. The same class on the same GxEPD2
version runs on `crown_test`, which drove this panel on the bench. See
[`CREDITS.md`](CREDITS.md).

**[`lib/crown_log`](lib/crown_log)** - `LOG()`, which goes to USB CDC on the bench and
compiles away to nothing in anything worn.

### Where the board meets the libraries

No library under `lib/` knows a pin number. Pins, bus instances, clock rates and the
timings that depend on which components are fitted reach a driver through a config struct,
and [`src/board_drivers.h`](src/board_drivers.h) is the one place those are filled in -
from `board_pins.h`, which is generated, and `config.h`, which is the tunables. The IMU and
the PCA9685 (with the three boot-safety steps the netlist requires) are set up there
directly, on Adafruit's drivers.

The reading pipeline is reached through one header, `#include <crown_dsp.h>`, which is the
pipeline surface - push samples, take windows, accumulate a baseline and features, choose a
card, watch for the seal. The primitives beneath it (`dsp_math.h`, `dsp_filters.h`,
`dsp_spectrum.h`, `dsp_peaks.h`, `dsp_artefacts.h`, `dsp_rng.h`) are separate headers,
included directly by whatever needs them.

Two drivers are split from the rules that use them, and the split is worth knowing. A
PCA9685 does not care that wings and eye never move in the same frame; an e-ink panel does
not care what a reading is. So the parts are libraries and the rules are
[`src/actuators.cpp`](src/actuators.cpp) and [`src/phase.h`](src/phase.h) - which is also
why `epd_show()` takes a bool rather than a `Phase`: the caller states whether the phase
allows a refresh, and the driver still refuses if it does not.

The split throughout is by what the code depends on, not by what it does. The line falls
where it does because the pipeline has to be compilable off the board: that is the only
test it has until the board is in hand.


## Toolchain

PlatformIO with the Adafruit nRF52 Arduino core, the same setup as `crown_test`:
`hardware/electronics/external-designs-review.md` recommends the Adafruit nRF52 UF2 bootloader, and
the 2.9 inch panel driver in [`lib/GxEPD2_290c_FPC7519`](lib/GxEPD2_290c_FPC7519) is the one already proven on the
bench, copied across unchanged.

```bash
cd software/firmware/bc_eye && pio run            # the debug build (the default)
cd software/firmware/bc_eye && pio run -e bc_eye  # the crown build
```

The build folder is `~/.cache/crown-firmware-pio/bc_eye`, outside `~/Documents`, because
iCloud evicts files and `.pio` holds thousands of them.

Two environments:

| env | what it is |
|---|---|
| `bc_eye_debug` | the bench console on USB CDC (`BRINGUP_CONSOLE=1`): every part by hand, `read`, the servo sweeps (`sweep wings\|eye\|all\|off`) and assembly holds (`wings assemble`, `eye assemble`). Saves nothing to flash. **The default** |
| `bc_eye` | the crown (`BRINGUP_CONSOLE=0`): no USB, logging compiles away, starts a reading by itself after boot, retries 5 s after a failed one and rests 60 s after a card. For anything on a head |

### Getting the first image on

**Done, 2026-12-01.** The bootloader is on. One correction to what this said before: the
HJ-840 does **not** ship blank. It arrives with the MBR and a pre-loaded **S140 7.0.1**
(`FWID 0x00CA` in the SoftDevice info struct at `0x3000`), but with no bootloader at all —
`UICR.BOOTLOADERADDR` was erased and `0xF4000` was blank, which is why nothing enumerated
over USB. 7.0.1 is also the wrong SoftDevice for this firmware: `boards/bc_eye.json` is
built against 6.1.1 (`sd_fwid 0x00B6`, `nrf52840_s140_v6.ld`) and the two have different
application base addresses, so it had to go.

What was flashed, over SWD from an ESP32 (`../swd_flasher`, see its `docs/handoff.md`):
`feather_nrf52840_express_bootloader-0.9.2_s140_6.1.1.hex`, 186,376 bytes over 48 pages,
every page read back and compared, 0 errors. Verified afterwards: MBR vector table at
`0x0`, SoftDevice info `FWID 0x00B6` / `SD_ID 0x8C`, bootloader vector table at `0xF4000`,
and `UICR.BOOTLOADERADDR = 0x000F4000`.

So the crown now mounts as a drive over USB on `J1` and `pio run -t upload` works over
serial DFU. **The second board was done the same way on 2026-12-04** and also takes USB
uploads now. Its first attempt reported 35 errors across 48 pages: that was contact, not
the board. The pogo-style bent pins were re-seated and the retry read back 48 pages with
0 errors. If a flash reports scattered page errors, re-seat before suspecting anything
else.

`J18` also covers recovery, RTT and a locked debug port. Bootloader entry with no button
is a double reset: with USB in, tap `J18` pin 5 (nRESET) to pin 6 twice quickly ([Flashing](#flashing); the old "pin 10 to
pin 6" note was wrong, corrected 2026-12-14).

### Handling rules these builds assume

From netlist section 6, one rule everywhere: **with `J6` in, only a bank that is not
charging goes on `J1`, and nothing goes on `J18`.** Anything else means `J6` out and the
crown off the head first. Change servo plugs and `J18` leads with USB out. The console
here is bench equipment — it talks over USB on `J1`.

## The reading

[`src/reading.cpp`](src/reading.cpp) drives the phases — contact, baseline, reading, seal,
reveal — over [`lib/crown_dsp`](lib/crown_dsp), which is a port of the laptop pipeline in
`../../crown`: `processing/filters.py`, `bands.py`, `quality.py`, `artefacts.py` and
`pipeline.py`, then `state/baseline.py`, `state/features.py` and `cards/mapping.py`.

The claim it makes, and the only one: it measures how the wearer's own bands moved against
their own baseline a minute earlier, and how still they held. Every reading carries a line
saying in dB what that was — including when the honest answer is that nothing moved and the
suit was a narrow call. That wording comes straight across from `mapping.py`.

**The montage is three scalp channels**: CH1 AF7, CH2 AF8, CH4 TP10. Since 2026-12-11 the
left mastoid electrode, TP9's, is the reference in place of the ear clip, so CH3 has no
electrode: see [The reference is the left mastoid](#the-reference-is-the-left-mastoid-2026-12-11).
Every threshold in `config.yaml` was measured on the Muse's four (those three and TP9).
CH5 and CH6 sit on the orbital rim and CH7 is the bipolar gaze pair: they see eye movement,
not cortex, so they are deliberately not in a band power. Blinks are detected on AF7/AF8
and clenches on TP9/TP10, resolved by the channel names in `config.yaml` rather than by
row, so with TP9 gone a clench is read from TP10 alone.

**Wands is movement alone.** The laptop adds a heart-rate term from the Muse's PPG; this
board has no PPG, so `wands.hr_gain` has nothing to multiply. Movement is the RMS deviation
of the accelerometer magnitude from its own mean, taken as a change from the wearer's own
baseline stillness — otherwise Wands wins by default whenever every band drops.

**The seeded shuffle is not the laptop's.** `mapping.py` seeds numpy's PCG64 from a blake2b
digest; the board uses PCG32 over an FNV-1a hash of the same formatted numbers. The
property the brief asks for is unchanged — the draw is fixed by the reading's own
measurements, so two people in a similar state do not always draw the same card — but the
consequence is worth being plain about: **for one set of numbers the board and the laptop
draw different cards.** Everything that is evidence rather than chance does match: the suit
scores, the margin, the draw probability, the rank, and whether it is reversed.

### The parameters are generated too

`lib/crown_dsp/src/dsp_params.h` and `.cpp` are generated from `../../config.yaml` by
[`tools/gen_dsp.py`](tools/gen_dsp.py), and the build refuses to run once that file has
moved underneath them. `config.yaml` is the tuning of record — it is what the laptop
pipeline was measured with — and a second, hand-typed copy of it in firmware is exactly the
kind of drift that produces plausible, wrong numbers.

The same generator emits the filter coefficients, because `config.yaml` is what decides
them (`notch_hz`, `notch_q`, `bandpass`, `filter_order`) and there is no scipy on an
nRF52840. Two sample rates are emitted: 250 Hz for the ADS1299, and 256 Hz so the host
cross-check below can run over the Muse recordings.

```bash
PYTHONPATH=../.. ../../.venv/bin/python tools/gen_dsp.py
```

### The port is checked against the pipeline it came from

Nothing here can be tested on the crown yet, and a port that is only nearly right would
give plausible band powers, a plausible card and a wrong reading. So the same translation
units that run on the board are compiled for this Mac and run over the real recordings in
`../../recordings`, beside `crown`'s own pipeline on the same samples:

```bash
PYTHONPATH=../.. ../../.venv/bin/python tools/check_dsp.py
```

Compared per analysis window: each band's absolute and relative power per channel, the
contact score per channel, whether the window was accepted, and why it was not. Then over
the whole run: the baseline's medians and MADs per band and channel, the reading's
features, the stability, the dominant band and the four suit scores the card is chosen
from — the chain from a spectrum to a card, not only the spectrum. Then every blink the
reference-free detector found, field by field, and every double blink.

The band powers, the contact scores, the baseline and the features match on all 17
recordings at both sample rates, with no mismatch of any kind:

| run | windows | sessions | worst band power | worst baseline median | worst feature |
|---|---|---|---|---|---|
| at the Muse's 256 Hz | 6,470 | 9 | 0.21% | 4.7e-05 | 5.4e-05 dB |
| replayed at the board's 250 Hz (`--rate 250`) | 6,663 | 9 | 0.17% | 5.5e-05 | 7.2e-05 dB |

Eight of the recordings are too short or too dirty for a baseline and a reading, and both
sides agree about that too — which the checker treats as an answer, not a failure.

The residual is float32 against float64: the board computes a 2 s window's spectrum in
single precision. The 250 Hz pass matters separately — it is a different Butterworth, a
different notch, and a 128-point Welch segment instead of 256, so the band edges land on
different bins. That is the set the board actually runs.

**The blinks and the seal** are compared the same way, except that here the quantum is a
whole sample rather than a rounding error: a peak sits at the largest sample of a smooth
pulse, the samples around its top differ by very little, and float32 against float64 is
enough to make the other one largest. So what is asserted is the same blinks to within a
sample and a half, the same long/short call on each, and identical double-blink pairs.

| run | recordings | blinks | doubles | worst side amplitude | worst correlation |
|---|---|---|---|---|---|
| at the Muse's 256 Hz | 17/17 | 405/405 | 48/48 | 6.6 uV | 0.023 |
| replayed at 250 Hz | 16/17 | 409/410 | 47/48 | 0.3 uV | 0.009 |

At 256 Hz — the rate the recordings were made at, and the only rate the blink thresholds
were ever tuned against — every blink and every seal gesture matches. Replayed at 250 Hz
one recording disagrees: the board misses a 56 uV blink, and with it one double.

That one is not tuned away, on purpose. It is a blink just above the 40 uV floor whose
left/right correlation lands either side of the 0.85 gate, and `blinks.py`'s own notes
record that gate moving by as much as 0.13 under a perturbation this size. What it costs
is one seal: the reading ends on its timer instead, fifteen seconds later. Closing it would
mean filtering in double precision, which needs twice the RAM this board has spare.

Peak times agree to the sample everywhere except on a handful of events where they differ
by exactly one, which is what the sample-and-a-half match window is for. Getting there took
one real fix: the step grid is compared in double, because the grid's edges are exact
multiples of 50 ms and float32 resolves only 8 us at a hundred seconds. A peak landing on
the wrong side of an edge is judged at a different step, over a slightly different four
seconds of signal, and a few percent of a side amplitude comes with it. Before that fix,
three more recordings disagreed for exactly that reason.

Both sides are fed timestamps derived from the sample index, because the Muse's BLE
timestamps jitter and the window boundaries would not line up. On the crown the index *is*
the clock: the ADS1299 runs at exactly 250 SPS off its own crystal.

Nothing in `crown_dsp` includes an Arduino header, which is what makes this possible.
[`test/host`](test/host) holds a `Makefile` and a small driver that reads a recording's
`eeg.csv` and prints the same columns the laptop's recorder writes to `bands.csv`.

### The seal gesture

Two blinks in quick succession end a reading. Nothing else does, and no single blink does:
natural blinking would seal a reading in seconds.

[`lib/crown_dsp/src/dsp_blinks.h`](lib/crown_dsp/src/dsp_blinks.h) is the reference-free detector from
`software/crown/processing/blinks.py`, the one whose events are safe to act on. The problem it
solves: every referential channel is measured against the same reference electrode, so a
reference disturbance moves all of them together and looks exactly like a blink on any one
channel. The difference cancels it —

    (AF7 - ref) - (TP9 - ref) = AF7 - TP9

— so it carries the blink however the reference happens to be seated, and gives zero for a
pure reference disturbance. The two sides, AF7-TP9 and AF8-TP10, then have to agree in
size and in shape, which is what rejects a single popping electrode. On top of that: a
gentler 0.3-12 Hz detection band, because the 1-40 Hz analysis band sharpens a blink and
destroys its duration; a noise floor taken as the 25th percentile of half-second MADs over
30 s, so a blink train cannot inflate it; judging on an absolute 50 ms grid, so the answer
does not depend on when the stream started; and the gyro, because a head turn and a blink
look alike on the electrodes and rotation is what tells them apart.

Since 2026-12-11 the reference is TP9's own electrode, so CH1 is already AF7-TP9 and the
detector is fed a zero for TP9. The two sides are the same two differences as before:
[The reference is the left mastoid](#the-reference-is-the-left-mastoid-2026-12-11).

The amplitude detector in `dsp_artefacts` is a different thing and is **not** used for
this. It is deliberately sensitive because its job is throwing away spoiled band-power
windows; acting on it would let one loose electrode end a reading.

Three notes on this board specifically:

- **The gyro is on now.** `imu_read()` takes all twelve bytes — gyro and accelerometer are
  adjacent registers, so it is one transfer — at 52 Hz and +/-245 dps, for about half a
  milliamp.
- **The history is int16 microvolts.** 33 s of the two side signals costs 33 kB that way
  and twice that as floats. It adds about 0.3 uV RMS of quantisation, which shows up as a
  tenth of a microvolt on a 300 uV blink.
- **`min_d_uv` is a number to check, not to trust.** Every blink threshold was measured on
  a Muse, forehead-minus-ear. The crown's electrodes are in the same places but its
  amplitudes have not been measured, so the first worn run should run `blinks` and see
  whether the rate is anywhere near a resting 10-20 a minute.

### DRDY moved into an interrupt

A window takes tens of milliseconds to compute, and the ADS1299 has no FIFO of its own: a
conversion not read within one sample period is gone. A main loop that computed a window
between frame reads would lose a tenth of every hop's samples and quietly stretch its own
timebase. So the SPI read happens in the DRDY interrupt and queues 16 frames — 64 ms of
slack — for the loop to drain. `status` prints how deep that queue has ever been; a peak
near 16 means the loop is only just keeping up.

This is safe on this board: the core initialises its SPIM with no handler, so `transfer()`
is a busy wait on EasyDMA rather than anything that needs a scheduler, and nothing else
touches SPIM2 while a stream runs — register access only happens with the stream stopped,
and the panel has its own bus on SPIM1.

## The pin map is generated

`src/board_pins.h` is generated from `hardware/electronics/gpio_alloc.json`, the design of record, by
[`tools/gen_pins.py`](tools/gen_pins.py). Do not edit it. The build refuses to run if it
has gone stale, because a stale header means driving the previous board's pads.

```bash
python tools/gen_pins.py          # regenerate
python tools/gen_pins.py --check  # what the build runs
```

The generator also re-checks the allocation's own rules — no clocked line on a
low-frequency-only pin, analog only on an AIN pin, nothing on `P0.00`/`P0.01` or `P0.18`.
It currently reports two warnings, and both are now firmware constraints rather than
things to fix in copper:

- **`EPD_CS` is on `P1.04` and `EPD_DC` on `P1.03`**, both low-frequency-only pins,
  although `gpio_alloc.json`'s own `epd_spi` note asks for them to stay off one. The
  2026-11-04 HJ-840 re-pick put them there. They are only a problem if a driver toggles
  them fast, and GxEPD2 holds `CS` low for a whole block and changes `DC` once per command
  phase, so the board is fine as ordered — but a different panel driver would need
  checking against this.

Two build flags are not optional:

- `-DCONFIG_NFCT_PINS_AS_GPIOS` — **`ADS_CS` is on `P0.09`, which is NFC1 out of reset.**
  Without this flag chip select never moves and every ADS1299 transfer fails.
- `-DCONFIG_GPIO_AS_PINRESET` — `P0.18` is reset only when UICR `PSELRESET` says so.

The board has no 32 kHz crystal, so the variant sets `USE_LFRC`. The ADS1299 is on
**SPIM2**, not the core's default SPIM3, to sidestep erratum 198; the panel has its own
bus on SPIM1, which also keeps it clear of SPIM0, whose instance the I2C bus occupies.

## What the rules do, and where they come from

Every rule below is a *requirement*: the hardware does not enforce it. `R11` holds
`ACT_EN` low only while the MCU is unpowered, and `R40` holds `PWM_OE` up only until
firmware drives it.

| Rule | Where | Here |
|---|---|---|
| `ACT_EN` low for every reading | netlist §3 | `phase.h` gates it; `power_actuators_enable()` refuses in a measuring phase, and `reading_start()` brings the rail down rather than assuming it is down |
| Drop `ACT_EN` only after motion stops | netlist §3 | `power_actuators_disable()` returns false while motion runs |
| No actuator for 2–3 s after boot, V5 ≥ 4.8 V and steady | netlist §3 | `power_actuators_allowed()` |
| Sag guard during a move, ~4.6 V, debounced | design-decisions §9 | `power_tick()`; cuts pulses first, then the rail |
| Idle cutout, trip 4.5 V, release 4.8 V, latched | design-decisions §9 | `power_tick()`, `power_clear_idle_cutout()` |
| Uncommanded drop > 150 mV = fault, latch | netlist §3 | `power_tick()`; `loop()` also ends any reading in progress |
| POFCON, and reinitialise the PCA9685 after a dip | netlist §3 | `power_take_brownout_flag()` → `actuators_reinit()` |
| Boot order: OE high, SWRST, full-off + read back, `ACT_EN`, ramp, OE low | netlist §3 | `boot_sequence()` |
| Wings and eye never move in the same frame | netlist §3 | `actuators_move()` refuses; the reveal sequences the wings, then the eye |
| Wing starts ≥ 30 ms apart, at most two eye starts a frame | netlist §3 | `actuators_move()` staggering |
| Clamp every eye command: a servo has been broken past its limits | eye HANDOFF §8 | `actuators_eye_limits()`, in the one clamp the wings use; [The third eye as worn](#the-third-eye-as-worn) |
| Channel full-off after a move | netlist §3 | `actuators_release()`, automatic on completion |
| Stones full on or full off, never dimmed | netlist §3 | `actuators_stone()` only ever writes full-on/full-off |
| `PWM_OE` is the hard kill | netlist §3 | `actuators_outputs_disable()` |
| Refresh stays outside readings | netlist §7 | `phase_may_refresh_panel()`; the reveal refreshes only once motion has stopped |
| `EPD_RST` low between refreshes; every release is a boot, full refresh first | netlist §7 | `epd_show()` |
| Never a wing move during a refresh | design-decisions §9 | the reveal's `REVEAL_PANEL` step waits for motion to end; so does the console |
| ADS1299: 3 s for VCAP1, ID check, CONFIG3 + 200 ms, table + read-back | external-designs-review | `ads_begin()` |
| Register traffic ≤ 4 MHz with tSDECODE gaps, 2 MHz fallback | SBAS499C 9.5.3.1 | `lib/ads1299`, `reg_byte()` and `ads_verify_registers()` |
| 6 nA lead-off only; clear injection before a baseline | external-designs-review | `ads_lead_off_begin()` refuses other currents |
| Never empty the bias set | external-designs-review | `ads_bias_exclude()` refuses to - but see the gap below: nothing calls it yet |
| No baseline until 10 s after PWDN rose | external-designs-review | `ads_settled_for_baseline()`, which the contact gate also waits on |
| Delta and gamma vote for no suit | config.yaml, features.py | `dsp_features.cpp`, `SUIT_BANDS` |
| A suit may only claim a state it measured | mapping.py | `dsp_cards.cpp` keeps the three explanation forms and both honesty floors |
| Only a double blink seals a reading, and only after min_reading_seconds | session.py | `reading_seal_now()`; a single blink or a long one does not |
| A blink needs both sides to agree; the sensitive detector only rejects windows | blinks.py | `dsp_blinks` for the gesture, `dsp_artefacts` for the windows |

## Console

`pio device monitor`, then `?`. Bench only - it is all in
[`src/console.cpp`](src/console.cpp), behind `BRINGUP_CONSOLE`, and `env:bc_eye_worn`
does not have it.

```
v                    V5 in mV and the supply state
cal <mv>             suggest VBUS_SENSE_CAL_PPT against a measured V5
id / reg             ADS1299 ID, IMU WHO_AM_I / register dump
self                 rail check (MVDD near 0 mV, supply tap near 825 mV) and test signal
stream <s>           per-channel RMS in uV
loff                 lead-off step, 6 nA at 31.2 Hz
imu                  accelerometer in g
act on|off           ACT_EN            oe on|off   PCA9685 outputs (off = hard kill)
wing <rs> <ls> [<rf> <lf>]  raw wing angles (swings, then fans), clamped to the limits
wings in|spread|fold|out    one wing stage, in the safe order
wings assemble|release      hold all four at the assembly pose / let go
wings rest|limits           fold and swing out, then limp / print the angles and limits
eye <a> [<b> <c> <d>]  raw eye angles in plug order EYE_1..4, clamped to the limits
eye look <-1..1>     look to the wearer's left (-1) .. right (+1); up/down centred, lids open
eye centre|open|shut look ahead with the lids open / lids open / lids shut
eye roles            which plug does what as worn, each sign, the limits and the poses
stone <1-4> on|off   card [text]       full refresh, about 33 s
phase <idle|contact|baseline|reading|reveal>

read                 a whole session: contact, baseline, reading, card, reveal
seal                 close the reading early by hand; a double blink does it too
stop                 abort it, bringing everything down in order
status               where the session is, the last window, the DRDY queue
why                  the card, what was measured, and the baseline
blinks               blink rate, the noise it is judged against, and what it rejected
```

**The wings** (four servos: swings on LED3/LED4, fans on nRF pins `P0.02`/`P0.03` at `J18` pins 9/10 since 2026-12-14): the angles, the hard limits,
the assembly pose and the bench steps are in [Wings: angles, limits and assembly](#wings-angles-limits-and-assembly) (2026-12-11).
On each wing the swing and the fan turn opposite ways; which way a bigger number turns the servo is assumed, so
check each bare spline's direction (bench step 4) **before** any gear goes on.

**The eye** (four servos on `EYE_1`..`EYE_4`, J22 pins 7, 8, 10, 12) is mounted turned 90 deg, motors up, so the
design's pitch servo turns it left/right, its yaw up/down, and its "upper" and "lower" lids close from the wearer's
right and left. The roles, plug order, directions, limits, poses and the first-power bench check are in
[The third eye as worn](#the-third-eye-as-worn) (2026-12-12), with the picture
[`images/eye-worn-orientation.png`](images/eye-worn-orientation.png). The plug order and the directions are reasoned,
not measured: do that bench check before `eye look`, `eye shut` or a sweep.

`phase reading` is the one to try first with a meter on `VACT`: it should stop motion,
turn the stones off, disable the outputs and drop `ACT_EN`, in that order. While a session
is running it owns the phase, and `phase` refuses until `stop`.

## First bring-up, in the order that finds problems fastest

1. **Power only, no `J6`, no servos.** `v` — V5 should read near 5.0 V. Then `cal 5000`
   against a meter and paste the number into `config.h`.
2. **`id`** — the ADS1299's ID should read `0x1E` in its low five bits (`0x3E` whole), the IMU `0x6A`, and the PCA9685 should
   have initialised at boot.
3. **`self`** with electrodes unplugged — the stand-in rail check (CH1 near 0 mV, CH3 near 825 mV), since `PGOOD` cannot
   reach a GPIO on this board.
4. **`card`** — one full refresh, tens of seconds. Confirm whether `EPD_RST` low actually
   powers this 2.9 inch panel off: the notes say it did on the 1.54 inch module and call
   it unverified here.
5. **`oe on`, `act on`, then one servo at a time**, scope on V5. This is where the sag
   guard threshold and debounce get set for real: on a 1 m lead a wing start alone can dip
   V5 to about 4.5 V, so the 4.6 V guard as shipped would trip on every wing move.
6. **`stream 10`** with electrodes on, and the 50 Hz share, before trusting anything.
7. **`read`**, then `status` while it runs and `why` at the end. Two numbers matter more
   than the card: `missed` should stay at zero, and the DRDY queue peak should stay well
   under 16. Either moving means the loop is not keeping up with 250 SPS and the band
   powers are being computed over a stretched timebase.
8. **`blinks`**, after a reading. A resting adult blinks 10-20 times a minute; far outside
   that says something about the detector rather than the wearer, and the rejection counts
   say which test is doing it. This is where the Muse-measured thresholds most need
   checking against the crown's own amplitudes.

Also unverified and worth checking while a scope is out: `CPOUT` and the ±2.5 V rails,
since the LM27762 pulse-skips at the ADS1299's light load and the datasheet gives no rate
for it.

## Known gaps

- **The bias loop is never adjusted.** `ads_bias_exclude()` implements the rule that a
  railed or lifted channel comes out of the bias loop, and never calls the set empty, but
  it has no caller: nothing watches `LOFF_STATP` / `LOFF_STATN` or a railed channel and
  decides to act. The first time one loose electrode takes the whole montage down on the
  bench, this is the answer, and it is already written.
- **Nothing starts a reading in the worn build.** `reading_start()` has one caller, the
  console's `read`. Built as `bc_eye_worn` the board boots, homes the wings and then the eye, drops `VACT`
  and then idles for ever. What should start a session is undecided - the IMU's INT1 on
  being put on a head, a long blink, a button that does not exist on this board - so it is
  a decision rather than an omission, but it is the one thing between this firmware and a
  crown that does something when it is worn.
- **The 78 card images.** The reveal draws the card's name set large, with the measurement
  under it. The art is run-length coded images in internal flash and is its own job; the
  placeholder is in `draw_card()` in `reading.cpp`.
- **The blink thresholds are a Muse's.** `min_d_uv`, the left/right symmetry and
  correlation floors and the 25 deg/s motion gate were all measured on forehead-minus-ear
  from a Muse. The crown's electrodes are in the same places and the montage is the same
  shape, but its own amplitudes are unmeasured. `blinks` on the console is how to check,
  and the seal failing open - the reading ends on its timer - is the safe direction.
- **The gaze channel.** CH7 is wired, powered and read, and nothing on the board uses it. The laptop's
  `glance.py` is not validated either — 18/20 in sample, then 12/19 on frozen parameters —
  so there is nothing worth porting yet. **The eye's side is ready:** `actuators_eye_look(x)` turns the
  eye from the wearer's left (-1) to right (+1) with the lids held open and up/down centred, the same sign
  as CH7 (positive = the wearer looks right). The worn build does not call it; the console's `eye look`
  does. What is missing is a validated detector, and a phase that streams CH7 while the eye may move
  ([The third eye as worn](#the-third-eye-as-worn), "The look API").
- **No BLE.** The S140 SoftDevice is in the link layout but nothing enables it. Two things
  to know before it goes in. `power.cpp`'s POFCON register access stops working once it is
  enabled — POWER becomes a restricted peripheral — and has to move to
  `NRF_EVT_POWER_FAILURE_WARNING`. And RAM is at 83%, so whatever it needs comes out of
  39 kB; the levers for more are at the top of this file.
- **The board's FFT is not covered by the pipeline diff.** `real_fft()` is CMSIS-DSP's on
  the board and the portable transform on the host, so `check_dsp.py` no longer sees the
  code the board runs. `test/host/fft_check.cpp` covers the part of it that is ours,
  exactly, but the first spectrum off the real board should be compared against a
  recording through the laptop pipeline before any of it is believed.
- **DRDY timestamps.** The frame read is in the interrupt now, but the stamp is still
  `micros()` in that interrupt. The notes ask for DRDY on GPIOTE with PPI into a TIMER in
  counter mode, so a lost sample is visible in the frame's own stamp rather than inferred
  from an edge count. Better still, PPI into SPIM would read the frame with no CPU at all.
- **The main loop free-runs.** `power_tick()` takes a SAADC reading every pass, so the loop
  spins at whatever rate that allows. It is correct and it keeps the DRDY queue drained,
  but it is a waste of a battery; the supply watch wants a period of its own.
- **Logging is USB-only.** SEGGER RTT over SWD is the right answer for a worn board and is
  not wired up; `LOG_*` is the seam it lands behind.
- **`VBUS_SENSE` calibration is a constant.** It should be per board and stored on the
  board.
- **The wing directions and ends.** The wing angles and limits come from
  the wing model since 2026-12-11 ([Wings: angles, limits and assembly](#wings-angles-limits-and-assembly)), but
  each servo's direction is assumed and must be seen on the bench before meshing, and each end still
  needs trimming once its gears are meshed.
- **The eye's plug order and directions.** Since 2026-12-12 the eye's servos have worn roles, limits and a
  clamp ([The third eye as worn](#the-third-eye-as-worn)). But no document records which servo is on
  which J22 pin, so the order is a default, and each servo's direction is reasoned from the geometry, not
  seen. Both are settled by that page's bench check, which has to come before `eye look` or `eye shut`.
- **Every `BENCH` number in `config.h`.** Measured first, then trusted.


## Fixed 2026-12-01: the ADS1299 SPI had no pins

**Boot never reaches `console_begin()`.** It logs power, the IMU and the e-ink, then stops
forever inside `ads_begin()`. Proven over SWD, not inferred:

* Halting the core puts the pc in **`nrfx_spim_xfer`**, with `r3 = 0x40023000` — SPIM2's
  register block, which is what `config.spi = &SPI` resolves to in this variant.
* SPIM2 reads `ENABLE = 7` but **`PSEL.SCK`, `PSEL.MOSI` and `PSEL.MISO` are all
  `0xFFFFFFFF`** — disconnected. `TXD.PTR` is set and `TXD.MAXCNT = 1`, but
  **`TXD.AMOUNT = 0`**: one byte queued, none sent.
* With no SCK pin the SPIM cannot clock, so `EVENTS_END` never fires and the driver's
  blocking wait spins for ever.
* Writing the three PSELs by hand over SWD (`0x15`, `0x19`, `0x14` for P0.21, P0.25, P0.20)
  and re-triggering `TASKS_START` made `TXD.AMOUNT` go to 1 and the pc leave the spin. So
  the pins are the whole fault; the wiring and the part are not implicated.

So `g_config.spi->begin()` in `ads_begin()` step 1 is not writing the PSELs. The likely
reason is that `SPIClass::begin()` in the Adafruit core returns early when the instance is
already initialised, and the e-ink path at boot step 4 gets to the default `SPI` first —
`board_epd_spi` is its own `SPIClass` on `NRF_SPIM1`, but the GxEPD2 stack it wraps does
not necessarily use it.

**Root cause.** `SPIClass::begin()` in the Adafruit core sets its `initialized` flag
*before* calling `nrfx_spim_init` and throws the return value away:

```cpp
void SPIClass::begin() {
  if (initialized) return;
  initialized = true;          // set before the init that can fail
  ...
  nrfx_spim_init(&_spim, &cfg, NULL, NULL);   // result ignored
```

So a single init that loses the instance to another library is permanent, and
`nrfx_spim_uninit` is what leaves the PSELs disconnected. `NRFX_SPIM2_ENABLED` is 1, so
the instance itself was never the problem. The variant's choice of SPIM2 is deliberate and
correct — erratum 198 rules out SPIM3 for the sample path — so it stays.

**The fix**, in `ads_begin()` step 1: `end()` before `begin()`. `SPIClass::end()` runs
`nrfx_spim_uninit` (safe when it was never initialised) and clears the flag, so the
`begin()` that follows always really configures the pins. Two lines, no new object, and
nothing depends on boot order any more.

**Verified on the board.** PSELs now read `0x15 / 0x19 / 0x14` (P0.21, P0.25, P0.20), the
pc sits in the normal main loop instead of `nrfx_spim_xfer`, and `g_found` reads
`0x00010101` — `pca9685`, `imu` and `ads` all true. The front end initialises.

**What this does not affect:** the IMU, the PCA9685, the e-ink bus, the bootloader and USB
DFU are all confirmed working (see the bring-up note above). Nothing here is a hardware
fault.

### Also open: V5 reads about 25% high

`power: ACT_EN low, PWM_OE high, V5 6240 mV` at boot, on a rail that measures about 5.0 V.
`ADC_FULL_SCALE_MV = 3600` with `VBUS_SENSE_CAL_PPT = 1000` ("uncorrected"), so this is the
uncalibrated path and 6240/5000 is close to 1.25. The `cal` console command exists for it.
It matters because the sag guard and the idle cutout both read this number, and 25% high
means neither would ever fire.


## Console sweep, 2026-12-01, nothing plugged into J5/J6/J22/J24

| command | result | verdict |
|---|---|---|
| `id` | `ads ID 0x3E | imu WHO_AM_I 0x6A | pca9685 ok` | all three parts answer. ADS low five bits 0x1E as SBAS499C requires |
| `imu` | `0.324 -0.017 0.956 g`, movement 0.010 g | magnitude 1.009 g, so the scaling is right, not just the bus |
| `self` | CH3 (DVDD/4) **823.6 mV** against 825 expected | the front end's own ADC agrees with the 3.30 V measured on U5 |
| `self` | test signal **ok** | the internal +/-1.875 mV 0.98 Hz source works |
| `v` | `ACT_EN low | allowed yes | idle cutout clear | fault none` | the gates are where boot leaves them |
| `status` | `bad status 0`, no missed samples | no SPI framing errors |

### What still wants attention

**CH8 reads 0.0 uV because the table powers it down.** `reg` gives `CH8SET = 0x81`: bit 7
set (powered down) with MUX 001 (inputs shorted), so `ads_test_signal_route` correctly
skips it and 0.0 is the honest answer. But `hardware/electronics/netlist.txt` says CH8 exists to read
the bias drive through `BIAS_MEAS` "so a lifted ear clip shows in the data" - and a
powered-down channel cannot do that. Either the table or that intention needs to move
before electrode work relies on it.

**`self` CH1 reads 2499 mV where the code wants "about 0".** Probably the expectation, not
the board. CH3 reading 823.6 against 825 proves the conversion path is accurate, so CH1 is
genuinely at 2.499 V — which is exactly half of the 5 V span the +/-2.5 V rails make, i.e.
`(AVDD - AVSS)/2`, not `(AVDD + AVSS)/2`. Worth settling against SBAS499C's MUX = 011 row
before trusting either number as a pass criterion.

**V5 is now calibrated.** It read `6206 mV` against `5200 mV` measured at the bare R59
land, so `cal` suggested `VBUS_SENSE_CAL_PPT = 837`, which is now in `src/config.h`. After
reflashing, `v` reports `V5 5201 mV` — 1 mV from the meter. The sag guard (4.6 V) and the
idle cutout (4.5 V) are reading real volts from here on, which they were not before.

Note the rail itself sits at 5.2 V on this Mac's USB port, not 5.0 V. That is well inside
`U21`'s 6.0 V and the LDOs' limits, but it is the number the hot-plug margins in
`hardware/electronics/netlist.txt` section 1 were computed against, so it is worth knowing.

**`status` reports `DRDY queue peak 15 of 16`.** That is one sample off overflowing during
the short `self` run. It did not drop anything (`missed 0`), but a sustained reading has
less headroom than the buffer suggests, so watch it during the first real stream.

**`?` output corrupts after the first five lines** — the help text comes through as far as
`self` and then turns to binary. Cosmetic for now, but it looks like something overrunning
a buffer in `print_help()` rather than a serial problem, since every other command prints
cleanly.


## Stone chain tested on the bench, 2026-12-01

One LED walked across all four `J24` pins with its anode on pin 5, `act on` then `oe on`
then `stone N on`. **All four channels light.** That covers `U21` (its first conduction),
`ACT_EN`, the VACT bulk inrush, four PCA9685 channels, **both** halves of `Q1` *and* both of
`Q2`, and `R82`-`R85`.

`V5` barely moved: 5191 mV idle, **5204 mV after the VACT ramp**, 5184 mV with channels
driven. No sag, no brownout, no fault - the TPS22918's soft start with `C108` = 1 nF does
what section 7 says it should, which was never measured before.

Red and white LEDs both tested. Red draws about 21 mA and is the worst case for the 0402
series resistors at 66 mW of 100 mW; white sits near 14 mA.

Left safe afterwards: stones off, `OE off`, `ACT_EN low` - the state a reading expects.


## Amplitude verified end to end, 2026-12-01

`stream <seconds> test` was added (`ads_test_signal_route` in the lib) to hold the internal
+/-1.875 mV 0.98 Hz square wave on across a stream. A square wave's RMS equals its
amplitude, so every live channel should read about 1875 uV whatever gain it runs at.

| channel | gain | RMS | error |
|---|---|---|---|
| CH1-CH6 | 4 | 1866.5 - 1869.3 uV | under 0.5% |
| CH7 GAZE | **8** | 1862.7 uV | under 0.7% |
| CH8 | 1 | 0.0 uV | powered down in the table, see above |

1250 frames in 5 s is exactly 250 SPS, with 0 bad status and 0 missed. **CH7 matters most:**
it runs at gain 8 and reports the same microvolts as the gain-4 channels, so
`ads_to_microvolts` applies per-channel gain correctly - a gain bug would put it at half or
double. `CONFIG2` reads back `0xC0` afterwards, so the restore works and a test signal
cannot be left on by accident.

Without `test` the same command gives 785 mV-1.125 V RMS, which is not a fault: with J6
unwired every input floats and the PGAs rail. CH2's 1,125,000 uV is exactly full scale at
gain 4 (+/-VREF/gain = +/-4.5/4), i.e. a channel reporting its own clipping point.

**`DRDY queue peak 1 of 16`** under sustained streaming. The 15-of-16 seen earlier was a
burst during `self`, not a steady-state figure, so the FIFO has far more headroom than that
reading suggested.

## Analogue front end, 2026-12-02: three firmware defects and a measurement trap

A session attempting a first EEG reading with electrodes on J6. No reading was obtained. Full
hardware account, including the dry-electrode comfort arithmetic and the method mistakes, is in
`hardware/electronics/bring-up-rev1.md` §4. What belongs here is the firmware.

### `loff` reports a raw maximum, and its help text says otherwise

`cmd_lead_off()` keeps `fabsf()` of the largest single sample over one second:

```c
const float uv = fabsf(ads_to_microvolts(frame.ch[ch], ch));
if (uv > peak[ch]) peak[ch] = uv;
```

It is not the amplitude at the 31.2 Hz injection, not an RMS, and unfiltered — so it carries any
DC offset, is set by one spike in 250 samples, and reports exactly full scale (1,125,000.1 µV at
gain 4) for any clipped channel. But it prints

```
loff: 6 nA at 31.2 Hz on CH1-CH6. Contact = amplitude / 6 nA, minus the 100k leg;
```

which reads as a licence to compute an impedance. Doing so wasted most of a session: megohm
figures were derived from it and electrode conclusions drawn from those. **It is only a
clipped/not-clipped indicator as written.**

Fix it one of two ways. Either make it real — correlate against the injection frequency, or
subtract the mean and report peak-to-peak — or change the text to say it is a raw maximum.
Until then prefer `stream`, whose RMS over 1250 frames is honest. Note also that the loop
includes `R41`–`R46` as **six 100k in parallel** (16.7k), not one leg, so the "minus the 100k
leg" subtraction is wrong on the reference side regardless.

### Hangs on rapid console command sequences

Reproduced twice, both during a quick `reg` → `loff` → `stream` run with a fresh port open per
command. `loop()` stops; USB stays enumerated because TinyUSB runs in an interrupt, so
`/dev/cu.usbmodem*` persists and looks healthy while `id` never answers. Recovers fully on a USB
power cycle — correct `id`, ADS `0x3E`, IMU `0x6A`.

Prime suspect is the `ads_start_stream()` / `ads_stop_stream()` cycling that both `loff` and
`stream` do, possibly with DRDY interrupts arriving around the stop. Worth a watchdog as well as
a fix: a hung `loop()` that keeps USB alive is the worst failure mode for something worn.

### `?` help text still corrupts after about five lines

Previously recorded, still present. Confirmed again this session — the listing degrades into
binary after roughly five entries, so the console is effectively undiscoverable.

### CORRECTED: `CONFIG3` does not disagree with the netlist

An earlier version of this section claimed `BIASREF_INT` was 0 against the netlist's stated 1.
That was a bit-shift error on my part, not a firmware bug. SBAS499C Table 15 gives CONFIG3 as
bit 7 `PD_REFBUF`, 6:5 reserved, 4 `BIAS_MEAS`, 3 `BIASREF_INT`, 2 `PD_BIAS`, 1
`BIAS_LOFF_SENS`, 0 `BIAS_STAT`. So `0xEC` is `PD_REFBUF` 1, reserved 3h, `BIAS_MEAS` 0,
**`BIASREF_INT` 1**, `PD_BIAS` 1, `BIAS_LOFF_SENS` 0, `BIAS_STAT` 0.

**`ADS_TABLE`'s `CONFIG3` is correct and matches `netlist.txt:877`.** Leave it alone.

Two corrections that matter more:

- **`BIAS_STAT` polarity is inverted from how it was read.** Table 15: `0 : BIAS is connected`,
  `1 : BIAS is not connected`. It was quoted as "the bias lead is off" all session; it said the
  opposite.
- **`BIAS_STAT` is unusable here regardless.** `BIAS_LOFF_SENS` is 0 so the sense function is
  off, and §9.3.2.4.4 says the bias lead-off function "cannot be used because the BIAS amplifier
  must be powered off" during normal operation — and `PD_BIAS` is 1. The bit carries no
  information in this configuration.

### `BIAS_SENSP` enables eight inputs when one electrode is fitted

This is the live hypothesis for why no reading was obtained. `BIAS_SENSP = BIAS_SENSN = 0x0F`
routes CH1–CH4, both polarities, into the bias derivation — N = 8 in the datasheet's Equation 11,
`Vout/Vin = Rf x N / 330k`. The amplifier averages those eight to estimate the body's common-mode
voltage, then drives the wearer with the inverse.

With electrodes on CH1 only, seven of those eight inputs are floating 100k-terminated nodes, so
the estimate is formed from arbitrary potentials. That would push the common mode around rather
than control it — and Equation 4 shows how little room there is: at gain 4 with full differential
range the common-mode window is only about ±50 mV.

*Fix:* set `BIAS_SENSP`/`BIAS_SENSN` to match the channels actually wearing electrodes — `0x03`
for a CH1/CH2 forehead pair. Consider making it a runtime console command, since the right value
depends on the montage in use rather than on the board.

### `loff` also runs six current sources where TI says use one

§9.3.2.5: *"when configured in a referential montage, only use one lead-off current source with
the reference electrode."* CH1–CH6 are a referential montage and `cmd_lead_off()` enables
injection on all six. Second independent reason the `loff` numbers were never meaningful, on top
of the raw-maximum reporting above.

### Noise floor, measured

CH1 with its input **dead shorted**, no electrode and no body: **91.4 µV RMS** at gain 4,
unfiltered. The project's recorded floor is 3.6–6.4 µV, and `config.yaml` puts blink detection at
75 µV — so the floor currently sits above the threshold it has to detect against. The notch and
band-pass will cut it and `stream` cannot show the filtered figure, so get `line_noise_ratio` as
soon as a loop works. First real evidence that the unshielded, untwisted leads matter.

### New tool: `tools/watch.py`

Repeating per-channel readout for exactly this kind of work — one sample a second, each channel
named in words (`open`, `unwired`, `swamped`, `close`, `SIGNAL`, `silent`) with a MOVED flag, so
pressing an electrode is a test you read rather than arithmetic you do. Bands are in µV, not
percent of full scale: an earlier version banded on percent and labelled 281 µV "almost nothing,
suspect a short", which is the opposite of the truth. It is the **unfiltered** view by design —
that is what makes it a wiring test. For a biosignal use `read` then `blinks`.

## The bias supervisor was specified, half-built, and never wired up

Found 2026-12-02 by reading `hardware/electronics/external-designs-review.md` rather than theorising. That
document, written 2026-10-31 from the OpenBCI and Cerelog comparison and **before the board was
fabricated**, predicted the exact failure of the 2026-12-02 session:

> A lifted electrode on a tapped channel drags the bias amplifier and can take every channel
> with it (OpenBCI troubleshooting; Cerelog's "CH1 must always be connected"). Every second,
> take any sensed channel that is railed or has its LOFF_STATP bit set out of BIAS_SENSP and
> BIAS_SENSN (SDATAC, write, RDATAC); restore it when it recovers; never let the set go empty.
> If channels are railed at start, PD_BIAS off for about 1 s, then on. Cerelog's V2 runs a
> single tap pair, so one is enough if the loop is unstable.

**None of that supervisor exists.** The state of play:

- `ADS_TABLE` writes a **static** `BIAS_SENSP = BIAS_SENSN = 0x0F` — CH1 to CH4, always.
- `ads_bias_exclude(channel, exclude)` **is implemented**, `lib/ads1299/src/ads1299.cpp:457`.
  It maintains `g_bias_mask`, does the SDATAC / write / RDATAC dance, and logs the new set.
- **It is never called.** Nothing in `src/` references it; the only other mentions are its
  declaration and a comment in `ads1299.h`.
- There is no per-second check of railed channels or `LOFF_STATP`, no restore, no
  never-let-it-go-empty guard, and no `PD_BIAS` off/on recovery at start.

So on 2026-12-02, with electrodes on CH1 only, seven of the eight tapped inputs were floating and
nothing took them out of the loop. That is precisely the "drags the bias amplifier and can take
every channel with it" case, and it explains why dry cloth and wet gel failed identically.

### What to implement

1. **Per-second bias supervisor.** Any sensed channel that is railed, or whose `LOFF_STATP` bit
   is set, comes out via `ads_bias_exclude(ch, true)`; restore on recovery. Never empty the set —
   the review notes a single tap pair is sufficient, so clamp the floor at one channel.
2. **Railed-at-start recovery.** `PD_BIAS` low about 1 s, then high.
3. **Make the tap set match the montage.** A console command would be better than a table
   constant, since the right set depends on which electrodes are actually worn, not on the board.
   `g_config.bias_channels` already feeds `g_bias_mask`, so the plumbing is there.

### Related: `loff` does not follow the specified procedure either

The review specifies **two** steps, not one: `LOFF_SENSP 0x3F` for CH1–CH6 (every scalp and rim
electrode once, nothing on CH7/CH8 because the rim leads feed two pins each), then `LOFF_SENSP
0x00` with `LOFF_SENSN 0x01` alone for the reference clip. `cmd_lead_off()` does a single pass,
which also conflicts with SBAS499C §9.3.2.5: *"when configured in a referential montage, only use
one lead-off current source with the reference electrode."*

The review also records the ceiling that makes the session's megohm readings nonsense:
**"C89 to C95 cap the reading near 5 M at 31.2 Hz"**. Every figure above 5 MΩ last session —
17 MΩ, 19 MΩ, 117 MΩ — was above the measurable ceiling, i.e. saturation and nothing more.

### Test targets already written down, which nothing has been measured against

From `external-designs-review.md`:

| Test | Expected |
|---|---|
| Noise floor, inputs shorted **internally** (`CHnSET 0x21`), gain 24, 1–50 Hz | **0.09–0.14 µV RMS** |
| Test signal | ~1860 µV RMS |
| Simulated electrodes, 51k ∥ 47nF on CH1 and REF (Cerelog's method, IEC 80601-2-26) | **~0.56 µV RMS** |
| CMRR, 1 Vrms 50 Hz on all pins, `PD_BIAS` off | ~100–115 dB |

Note the first one: the proper noise-floor test shorts the inputs **inside the MUX** with
`CHnSET 0x21`. The 91.4 µV measured on 2026-12-02 was an *external* short with leads attached, so
it was measuring lead pickup, not the chip's floor. Run the internal version before concluding
anything about shielding.

### Implemented 2026-12-02 — built, NOT yet run on hardware

The supervisor above now exists. Board was not connected when this was written, so **none of
it has been exercised on silicon**: it compiles on `bc_eye`, `bc_eye_worn` and
`bc_eye_servo_sweep`, and that is all that is known.

**`lib/ads1299`**

- `ADS_RAILED_RAW` = 7549746, 90 % of full scale. The DRDY interrupt ORs a bit into
  `g_railed_seen` per channel on `|raw| >= ADS_RAILED_RAW` — an integer compare, no
  floating-point in the ISR.
- `apply_bias_mask()` factored out of `ads_bias_exclude()`, so every path through the tap
  set does the same SDATAC / write / RDATAC sequence.
- `ads_bias_supervise()`. Rate-limits itself to 1 Hz and returns immediately unless a stream
  is running, so `loop()` can call it unconditionally. Each pass recomputes the set as
  `limit & ~railed`, which drops a channel that railed in the last second **and** restores
  one that recovered — one expression for both halves of the review's requirement.
- `ads_bias_recover()`. PD_BIAS low, then back to `g_config.config3` a second later.
  **Non-blocking**: it sets a deadline and a later `ads_bias_supervise()` finishes the
  bounce. A `delay(1000)` here would have cost 250 samples and starved the console.
- `ads_bias_set_mask()`. Replaces the whole set, masked to `bias_channels` (since 2026-12-11
  `bias_allowed`, a mask and not a count), refusing empty.

**`src/main.cpp`** — `ads_bias_supervise()` runs in `loop()`, guarded on `g_found.ads`.

**`src/console.cpp`** — `bias` shows the set and which channels are in it, `bias <hex>`
replaces it, `bias bounce` cycles PD_BIAS by hand.

Why `LOFF_STATP` is not polled, against the review's wording: reading it needs SDATAC /
RDATAC, so a 1 Hz poll would interrupt the stream every second even when nothing is wrong.
The rail watch costs nothing and catches the same condition during a reading. `LOFF_STATP`
belongs in the impedance step, where injection is already on and the stream is already
stopped — that path can call `ads_bias_exclude()` directly.

**What to check first when the board is next on:**

1. `bias` — expect `0x0F (CH1 CH2 CH3 CH4), 4 channels in the loop`.
2. `bias 03`, then `bias` — confirm it takes and reports `CH1 CH2`.
3. `bias 00` — must be refused, not obeyed.
4. With electrodes on CH1/CH2 only and `bias 0F`, start a stream: within a second or two the
   log should show `ads: bias set now 0x03` as CH3 and CH4 are dropped for being railed.
   **That is the fix working.** If instead every channel rails, expect
   `ads: every tapped channel railed - PD_BIAS low for 1 s` followed by `PD_BIAS back on`.
5. Then the montage test: `bias 03`, electrodes on AF7/AF8 plus reference and bias, and
   `stream 10`. CH1 and CH2 should sit in the hundreds of µV rather than at the rail.
6. The noise floor properly this time: internal short via `CHnSET 0x21`, gain 24 — the
   review's figure is 0.09–0.14 µV RMS.

## Three more fixes, 2026-12-02 — all built, none run on hardware

### The console hang: SPI re-entrancy between the DRDY handler and register access

**Root cause found.** `drdy_isr()` clocks 27 bytes with
`spi->beginTransaction() / transfer() / endTransaction()`. So do `send_command()`,
`ads_read_register()` and `ads_write_register()`. `SPIClass::beginTransaction` is **not
re-entrant**, and nothing guarded the two against each other: a DRDY arriving inside a
register write hangs `loop()`, while TinyUSB carries on in its own interrupt — which is
precisely the signature seen twice, a live `/dev/cu.usbmodem*` and a console that never
answers `id`.

The trigger matches too. `cmd_lead_off()` and `cmd_stream()` each do register writes, start
a stream, then write again, so running them back to back walks straight into the window. And
`ads_bias_exclude()` holds it open across SDATAC, two writes and RDATAC.

**Worth noting that the new bias supervisor made this worse before it was fixed**, since it
adds a register write once a second while streaming. It would have turned an occasional hang
into a frequent one.

*Fix:* a `SpiLock` RAII counter, incremented only by the main context and read only by the
handler, so no critical section is needed. `send_command()`, `ads_read_register()` and
`ads_write_register()` each take it; the handler returns early and counts a miss when it is
held. A lost conversion is already a condition this code reports, so it costs a `missed`
count and nothing else.

### The `?` listing was truncated, not corrupted

`LOG_RAW` is `Serial.printf(...)`, and `Print::printf` formats into a fixed stack buffer of
about **256 bytes**, silently dropping the rest. The help text is **1495 characters**, so it
died at roughly a fifth of the way through — which is the "corrupts after about five lines"
symptom, five lines of ~50 characters being about 256.

*Fix:* a new `LOG_TEXT(s)` macro — `Serial.print(F(s))` — which streams through
`Print::write` with no intermediate buffer and no length limit, and cannot misread a stray
`%` as a conversion. `print_help()` now uses it and is also split into three blocks, so
neither mechanism can truncate it again. **Use `LOG_TEXT` for any fixed block over a line or
two.**

### `loff` now measures and reports something defensible

Three problems, all fixed:

1. **It reported a raw maximum and called it an impedance.** Now it tracks min, max and mean
   per channel and reports **peak-to-peak with the mean removed**, so a DC offset no longer
   masquerades as contact resistance.
2. **It subtracted the wrong resistance.** The loop is the 100k electrode leg plus the
   contact plus `R41`–`R46` as six 100k in **parallel** (16.7k), so the figure to subtract is
   **117k**, not 100k.
3. **It ran one step where the review specifies two**, and injected on six channels where
   SBAS499C 9.3.2.5 says a referential montage uses one source with the reference electrode.
   `ads_lead_off_begin_custom(sensp, sensn)` was added, and `cmd_lead_off()` now runs the
   electrodes (`LOFF_SENSP 0x3F`) and then the reference clip (`LOFF_SENSN 0x01`) separately.

It also now says what it cannot tell you: a channel at the rail is reported as `RAILED` with
no impedance figure, and anything at the 5 MΩ ceiling imposed by `C89`–`C95` at 31.2 Hz is
reported as `open` rather than as a number.

Incidental: the per-channel labels were a local array inside `cmd_stream()` and are now one
file-scope `ADS_NAME[]` shared with `cmd_lead_off()`.

## The bias drive can be read by the ADC itself — and now is

The netlist strapped BIASIN to BIASOUT on 2026-10-31 specifically for this (section 5):

> pin 62, a short stub to pin 63 as Cyton and Daisy do: **CH8 can then read the bias drive
> with BIAS_MEAS, so a lifted ear clip shows in the data**

The copper was laid, the intent was written down, and nothing used it. `CONFIG3` had
`BIAS_MEAS = 0` and `CH8SET = 0x81` — powered down with its inputs shorted.

**This is the measurement the 2026-12-02 session needed and never had.** SBAS499C Table 15:
`BIAS_MEAS = 1` routes the bias signal to whichever channel sits at `MUX 010`. So the ADC
can report BIASOUT directly: near mid-supply means the bias amplifier is in control, near a
rail means it is not and every referential channel is meaningless. No meter, no workshop.

`ads_read_bias_drive(float *mv)` saves `CH8SET` and `CONFIG3`, sets CH8 to gain 1 / MUX 010,
enables `BIAS_MEAS`, averages 200 ms, then restores both. It refuses while a stream is
running rather than reconfiguring under the caller. `bias` now prints the result with a
verdict against the ±2.5 V swing.

## `self` CH1 reading 2499 mV was always correct

Open since the first bring-up and recorded as an anomaly. SBAS499C 9.3.1.1.4 settles it:

> Setting CHnSET[2:0] = 011 sets the channel inputs to different supply voltages of the
> device. For channels 1, 2, 5, 6, 7, and 8, (MVDDP – MVDDN) is [0.5 × (AVDD + AVSS)].
> For channels 3 and 4, (MVDDP – MVDDN) is DVDD / 4.

The config taps CH1 and CH3 deliberately — one of each formula. CH1 reads **half the analog
supply span**, so 2499 mV on a 5 V span is exactly right, and CH3's 825 mV is DVDD/4 for
DVDD = 3.3 V. The code's comment wanted "about 0" on CH1, which is the bipolar reading of
the datasheet's formula, and that mistake kept a passing rail test filed as a fault.

`cmd_self_test()` now derives and reports the real quantities — **analog span = CH1 × 2**,
**DVDD = CH3 × 4** — with a PASS band of 4.75–5.25 V and 3.14–3.47 V. It is a quantitative
rail check, and it has been working all along.

Caveat worth keeping: as printed, `0.5 × (AVDD + AVSS)` gives 0 V on a true bipolar supply
and 2.5 V on a unipolar one. The hardware reports 2.5 V on a verified ±2.5 V supply, and
CH3 agrees with its own formula, so half-the-span is the behaviour to code against. The sign
convention in that sentence is not resolved from the text alone.

## The off-range threshold, not a rail test

Verified on hardware 2026-12-02, with one electrode clamped face-to-face against the
reference and bias leads (J6 pins 15, 3 and 1, about 1-2 ohm between faces) and the rest of
J6 open.

The supervisor's first implementation watched for a *railed* channel, at 90% of full scale
(`0.90 * 8388607`). On the bench it caught nothing on the channels it existed for:

| channel | J6 pin | state | RMS | reached 90% FS? |
|---|---|---|---|---|
| CH1 AF7 | 15, clamped | in contact | 171 uV | no |
| CH2 AF8 | 13, open | floating | 284 - 819 mV | **no** |
| CH3 TP9 | 11, open | floating | 533 - 968 mV | **no** |
| CH4 TP10 | 9, open | floating | 495 - 965 mV | **no** |
| CH5 LOR_L | 5, open | floating | 962 - 1125 mV | yes |
| CH6 LOR_R | 7, open | floating | 957 - 1125 mV | yes |

An open electrode does not peg the PGA. It parks at an arbitrary large offset and wanders -
the three tapped ones moved over a 2:1 range between consecutive 5 s streams - and only the
two orbital pins ever went all the way to the rail. So `BIAS_SENSP/N` kept all four taps
and the supervisor logged a correct no-op every second:

    ads: supervise seen 0x30 limit 0x0F railed 0x00 mask 0x0F

`external-designs-review.md` asked for "a railed **or lead-off-flagged** channel". Only the
rail half was built, and the rail half is the half that misses.

The threshold is now 10% of full scale (`ADS_OFFRANGE_RAW`, 838861 counts): 112 mV at
gain 4, 56 mV at gain 8. The measured separation either side of it is about 1600x - 171 uV
for a channel in contact against 284 mV for the quietest open pin - so the exact figure is
not delicate. It is a fraction of full scale rather than a voltage so that it needs no
per-channel gain arithmetic in the interrupt.

### What it is worth

With the threshold corrected, the supervisor drops CH2 to CH4 within a second of a stream
starting and holds CH1 alone in the loop:

    ads: supervise - off-range 0x0E of tapped 0x0F
    ads: bias set now 0x01

BIASOUT, read through the BIASIN strap with `BIAS_MEAS` (`bias`):

| tap set | BIASOUT |
|---|---|
| `0x0F`, three of four floating | +12.4, -167.8, -174.9, -353.5, -359.4, -412.4 mV |
| `0x01`, the supervisor's choice | **-0.2 mV, and -0.2 mV again 12 s later** |

That is the cost of a floating tap, measured: several hundred millivolts of common-mode
error, from channels that never railed and so never tripped the original watch. The
amplifier was in control throughout - this was never a latch-up - but it was being dragged,
and `0.5 * (AVDD + AVSS)` is where it belongs.

1500 frames over 6 s, 0 bad status, 0 missed, with the mask being rewritten mid-stream, so
the SPI re-entrancy lock holds while the supervisor works.

### Two reachability defects fixed at the same time

* `cmd_stream()` blocks in its own collection loop, so `loop()` does not turn and the
  supervisor - which does nothing unless a stream is running - was unreachable from the
  console. It is now ticked from inside that loop. Deliberately **not** from the lead-off
  loop: injection drives the inputs on purpose, so an off-range channel there is not a
  fault and dropping it would corrupt the measurement and the bias set together.
  `reading.cpp` drains frames non-blockingly from `reading_tick()`, so the worn path was
  always fine.
* `ads_read_bias_drive()`, `ads_self_test_rails()` and `ads_self_test_signal()` each stream
  briefly with the MUX moved, filling the off-range watch with bits that describe a
  configuration which no longer exists. `ads_start_stream()` and `ads_stop_stream()` now
  clear it, so a decision is only ever made on one configuration's data. Without this the
  first supervisory action of a session would have acted on leftovers from `bias`, which is
  the same incomparable-measurement error as reading a phantom with the socket jumper in.

## The noise floor: the part is at the datasheet figure

`noise` shorts every live channel's inputs inside the ADS1299 (`CHnSET` MUX 001) at a gain
given on the command line, default 24, and reports mean-removed RMS. Nothing outside the
part is connected, so the result is the part, its supply and its reference and nothing else.

Measured 2026-12-02, 1249 frames, gain 24:

| CH1 | CH2 | CH3 | CH4 | CH5 | CH6 | CH7 |
|---|---|---|---|---|---|---|
| 0.138 | 0.131 | 0.140 | 0.140 | 0.139 | 0.130 | 0.134 |

All in uV RMS, against the 0.09 to 0.14 uV that `external-designs-review.md` asks for and
that OpenBCI and Cerelog reach. **Every channel is inside the band.** The LM27762 split
rail, the internal reference, C21, the VCAP1 tantalum and the PGA are all good, on this
board, on USB power.

At gain 4 the same test gives 0.280 to 0.297 uV, which is the expected input-referred rise
as the ADC's own noise is divided by a smaller gain.

A check that the measurement is real rather than a stuck number: the shorted DC offset is
-20 to -30 uV at gain 24 and -117 to -174 uV at gain 4. Multiplied by the gain, both come to
about 700 uV, so this is one fixed offset after the PGA - an ADC offset - and not seven
separate input offsets. Two gains agreeing on one post-PGA figure is hard to fake.

### What this settles

`bring-up-rev1.md` section 4g, "The noise floor is 15-25x the project's recorded figure",
is **retracted**. That measurement shorted the *leads* at the electrode end, so it contained
the connector, both 100k legs, C89-C95, the ESD clamps and whatever the leads picked up. It
was never the part's floor. The part's floor is the datasheet's.

### And it settles the 171 uV, which was not pickup

CORRECTED 2026-12-02, same evening. For several hours this file and the session said CH1's
171 uV with its electrode clamped was coherent mains pickup at 590x the part's floor, and
that the leads needed twisting or shielding. **That was wrong.** `stream` reported a *plain*
RMS, DC included, and the figure was the ADC's own DC offset almost in its entirety:

    CH1 AF7  gain 4  RMS 173.3 uV   ac 0.950 uV   offset -173.3 uV

The offset matches the -174.1 uV that `noise 4` measures with the inputs shorted inside the
part, so it is the same fixed post-PGA ADC offset, arriving unchanged through the electrode
path. `stream` now prints the mean-removed figure as `ac` beside the plain one.

What the clamped channel actually carries, from `spec 1 6`:

| | CH1, electrode clamped |
|---|---|
| DC offset | -174.1 uV (the ADC's, not the electrode's) |
| **AC RMS, mean removed** | **1.133 uV** |
| 50 +/- 4 Hz | 0.162 uV, **6.7 %** of AC power |
| 1 to 45 Hz | 0.605 uV, 93.3 % of AC power |

Against the part's own 0.29 uV at gain 4, the whole external path - connector, two 100k
legs, C89-C95, the ESD clamps, a metre of unshielded untwisted lead and a silver-cloth
electrode in a vise next to a laptop - costs a factor of **3.3**, not 590. The review's
prediction for the J6 pins tied at the socket was about 0.48 uV, so this is roughly twice
that, with a real electrode in the loop instead of a short.

Mains is 6.7% of it. `config.yaml`'s `line_noise_ratio_max` is 0.40, so that gate passes
with six times the margin, before the 50 Hz notch has done anything.

**The analog path is good enough.** 0.605 uV of broadband noise in the band the reading
uses, against an EEG signal of 10 to 100 uV, is 16:1 to 165:1. Twisting the pairs is still
worth doing on a head, where the leads move and the source impedance is 20 to 120k rather
than 2 ohm, but it is not the blocker this session spent the evening believing it was.

Why the error survived so long: the 171 uV was stable to +/-1 uV across five separate runs,
which reads as a coherent interferer. A DC offset is stable for the same reason, and nothing
in a plain RMS distinguishes them. The lesson is the one this board keeps teaching - a
number is not a measurement until you know what it excludes.

## The table is the boot value

`Ads1299Config::table` holds the value every register takes **at boot**. After boot the bias
tap set belongs to `ads_bias_supervise()`, so `ads_verify_registers()` writes and checks
`REG_BIAS_SENSP` and `REG_BIAS_SENSN` against `g_bias_mask` rather than against the table.

Without that, this happened (observed on hardware before the fix):

    >>> bias 0x01     driver 0x01, BIASOUT -2.9 mV      one tap, true
    >>> noise 4       restores the register table
    >>> bias          reports 0x01, BIASOUT -119.3 mV
    >>> reg           0x0D = 0x0F, 0x0E = 0x0F          the chip has FOUR taps

Any restore path - `noise`, `loff`, `stream ... test`, `self` - calls
`ads_verify_registers()`, which rewrote the table's `0x0F` onto the chip while `g_bias_mask`
still said `0x01`. And `apply_bias_mask()` early-returns when the value is unchanged, so the
supervisor would compute `0x01`, believe it was already set, and never correct the register.
The chip would have stayed at four taps indefinitely while the console reported one.

This is the failure mode that cost the 2026-12-01 session: an instrument that disagrees with
the silicon and does not say so. After the fix the same sequence gives `0x0D = 0x01`,
`0x0E = 0x01` and BIASOUT -0.1 mV, so the register read-back, the driver's state and the
physical measurement all agree.

## Lead-off: the 6 nA source is uncalibrated, and that is now said out loud

`loff` used to print `about -25 k` for the clamped channel. No contact impedance can be
negative. The arithmetic is `(p-p / 2) / 6 nA - ADS_LOFF_SERIES_OHMS`, and the clamped
channel's 1105 uV p-p implies a 92k loop - *below* the 117k of series legs that is in the
path no matter what the contact does. The nominal 6 nA is simply not 6 nA, exactly as
`ads_lead_off_begin`'s header has always warned.

It now reports what it actually knows:

    CH1 AF7  p-p 1105 uV, offset -159 uV, CONNECTED - loop reads 92 k,
             under the 117 k of series legs, so the 6 nA is uncalibrated

The channel being connected and low is sound and useful. Turning it into ohms needs the
resistor phantom calibration, which has not been done.

### A controlled bias loop makes lead-off work

Same clamp, same leads, only the tap set different:

| tap set | CH3 | CH4 | CH5 | CH6 |
|---|---|---|---|---|
| `0x0F`, three of four floating | RAILED | RAILED | RAILED | RAILED |
| `0x01`, one real electrode | open at ceiling | open at ceiling | 1168 k | 1171 k |

With the bias amplifier dragged hundreds of millivolts off target, four of six channels
carried no impedance information at all. With it at -0.1 mV they do. Fixing the taps
improved a diagnostic that has nothing directly to do with them.

## Why CH7 looked like the only channel working

Asked during the 2026-12-01 session: with nothing reading sensibly, why was the gaze channel
the only one that seemed to respond? Answered on the bench 2026-12-02, with **no electrodes
on CH7 at all** - socket pins 5 and 7 open, nothing connected:

    CH7 GAZE   187 uV   0.033% FS   SIGNAL   biosignal range - a blink or glance shows here

CH7 is the true bipolar pair, `IN7P` from `E_LOR_R` and `IN7N` from `E_LOR_L`, with no
reference. Both inputs floating, it does not rail the way a referential channel does -
the two floating pins drift *together* and the difference between them stays small. What is
left is a few hundred microvolts of differential drift, which is numerically exactly the
biosignal range.

So CH7 reads "SIGNAL" when it is completely unwired, and its apparent responsiveness was
its own drift, not eye movement. Two consequences:

* `tools/watch.py` bands on amplitude alone, so it cannot tell CH7-with-no-electrode from
  CH7-working. On that channel the label means "the amplitude is plausible", never "this is
  connected". `loff` and the DC offset are what distinguish them.
* The reference-free montage that makes CH7 immune to a bad reference also makes it immune
  to the open-input test every other channel fails loudly. It needs its own check.

The same symmetry is why `config.h` leaves CH5 to CH7 out of `EEG_MONTAGE_ROWS`: they see
eye movement rather than cortex. It is also why CH7 is blind to blinks by design - a blink
is vertical and common to both orbital rims, so it subtracts out.

## The blink rig, and what it found (2026-12-02 evening)

`tools/blink_capture.py` records CH1 and the webcam together, labels blinks from the video
and averages the EEG around each onset. Averaging N blinks lifts the signal by sqrt(N),
which is the point: a blink is one 300 ms deflection of a few hundred microvolts, and
`stream`'s per-second RMS smears it into the contact noise. Labels come from the camera, not
from cues, so you blink when you blink.

It needs `raw <secs> [ch]`, added the same evening: every sample as `t_us,count` CSV.
751 samples in 3 s with `missed=0`, so per-sample printing does not cost frames.

**Run it from Terminal.app.** The camera needs a TCC grant a sandboxed agent cannot hold,
and ffmpeg otherwise hangs with no error at all.

### What worked

Webcam labelling, first time: 29 blink candidates, and **18 ms** of skew between the video
and the serial stream, measured by starting the clock on ffmpeg's first actual frame rather
than on the `Popen` call.

### What it caught about the sample rate

Three figures disagreed, and the resolution is reassuring:

| source | reads |
|---|---|
| `ADS_SAMPLE_RATE_HZ` | 250 Hz |
| `frame.t_us` spacing | 3906 us = 256.02 Hz |
| sample count over `raw 45` | 11248 / 45 s = **249.96 Hz** |

`millis()` and the sample count agree on 250 Hz, so **the ADS1299 is sampling exactly as the
pipeline assumes** and the 50 Hz notch is correctly placed. It is `micros()` that is wrong:
4000 / 3906.25 = **1.024**, the signature of an nRF52 `micros()` scaling the 32768 Hz RTC as
if it were 32000 Hz. Harmless to the DSP, which counts samples - but `frame.t_us` is 2.4 %
fast and must not be trusted for absolute timing.

### Three instruments that lied, and were fixed

* **The ROI picker.** It took the highest-variance pixels over the whole recording, so while
  an electrode was being adjusted it locked onto the moving hand, labelled 29 hand movements
  as blinks, and found almost nothing once the subject was still. It now picks the ROI from
  still frames only and vetoes any candidate taken during gross movement.
* **Analysing a railed recording.** The first capture averaged 28 blinks from a channel
  pinned at -1.02 V for its entire length. A railed channel carries no information and
  averaging creates none. The script now refuses to start unless the bias loop is in
  control, and aborts if more than 5 % of samples are past 90 % of full scale.
* **`bias`'s own verdict.** It compared BIASOUT against the full 5000 mV span rather than
  the +/-2500 mV the amplifier can actually swing, so -650 mV - a quarter of the way to the
  rail, with an electrode shorted - printed as `IN CONTROL`. It now prints the percentage
  and bands at 5 / 40 / 80 % of the real swing.

### The contact meter

`python3 tools/blink_capture.py contact` prints BIASOUT and CH1's offset, AC and railed
fraction about every two seconds, so an electrode can be positioned against live feedback
instead of by running a 45 s capture and reading the wreckage. A capture waits on it and
starts by itself once the loop holds control for three cycles.

Bands measured this evening, all at gain 4:

| BIASOUT | what it meant |
|---|---|
| -0.1 to +42 mV | three electrodes properly on skin, or a clamped phantom |
| -443 to -673 mV | on skin but poor, or one electrode bridged to another |
| -2492 mV (100 %) | nothing on skin: the amplifier drives into an open circuit and saturates |

### Where it stopped

No usable blink recording was obtained, for one reason: **electrode contact would not hold
for 45 seconds.** The board was never the limit. Within the same session the same hardware
gave `BIASOUT +42.3 mV` with `CH1 at 67 uV` when the electrodes were pressed properly, and
`CH1 offset -1125.0 mV, ac 0.0 uV, railed 100 %` - negative full scale with literally zero
variation, the signature of a short rather than a lift - a few minutes later.

The remaining problem is mechanical.

## It records EEG (2026-12-02, 14:36)

Three electrodes - BIAS right mastoid, REF left earlobe clip, AF7 left forehead held by
finger - with `bias` reading **+115 mV, 5 % of swing, IN CONTROL** at the start:

    quietest third : 51.9 uV RMS per second
    baseline noise : 77.6 uV per trial

That is a working channel. For comparison, the two attempts before it in the same session
gave 27,926 uV and 82,499 uV, and the one before that was pinned against the rail.

Welch PSD of the quietest 20 s, 2 s Hann segments at 50 % overlap - the same recipe as
`dsp_spectrum.cpp`:

| band | rms | share of 1-45 Hz |
|---|---|---|
| delta 1-4 Hz | 51.6 uV | 89.6 % |
| theta 4-8 Hz | 12.3 uV | 5.1 % |
| alpha 8-13 Hz | 7.1 uV | 1.7 % |
| beta 13-30 Hz | 8.7 uV | 2.5 % |
| gamma 30-45 Hz | 5.9 uV | 1.2 % |
| mains 48-52 Hz | 18.6 uV | - |

Two things settle it.

**Spectral slope over 2-40 Hz is -1.65.** Biological activity is 1/f, roughly -1 to -2.
Instrument noise is flat, slope 0. A railed or disconnected channel cannot produce this, and
neither can mains pickup. The signal has the shape of brain activity.

**Mains is 0.116 of the 1-45 Hz total.** `config.yaml`'s `line_noise_ratio_max` is 0.40, so
the quality gate passes with 3.4x margin, before the 50 Hz notch does anything. The shielding
and twisted-pair worry that took up most of 2026-12-01 was never the blocker.

Delta dominating at 51.6 uV is what a frontal electrode looks like when someone is blinking:
blinks and eye movement are delta-band. **The blinks are in this recording.** They are simply
not labelled, because the webcam detector was watching the wrong thing.

### Why the labelling failed, from the frame sheet

The saved frame sheet showed it immediately, which is what it was added for:

* The variance-picked ROI scattered across the whole frame - a desk lamp, a wall, and **a
  second person** sitting in shot, who was also moving.
* The subject was looking down at the screen with hands to the head, so the eyes were barely
  presented to the camera at all.

Variance-based ROI selection is not good enough. Either use a real face and eye detector
(opencv's cascades, which have wheels for this Python), with the subject facing the camera -
or drop labelling entirely and use a **block design**: 15 s still, 15 s blinking hard,
repeated, then compare 1-4 Hz power between the blocks. The block design needs no camera, no
face in shot and no per-blink timing, and with a 77.6 uV baseline a blinking block should
stand out enormously. That is the cheaper experiment and it should be tried first.

### Running the block design

    python3 tools/blink_capture.py blocks        # 3 x (10 s still, 10 s blink), 60 s

Pins the bias to CH1, waits on the contact meter until the loop holds control for three
cycles, then counts down and records `raw 60 1` straight through. Spoken cues (`say`) mark
each block, so the head can stay still and the screen does not need watching. The first 2 s
of every block is discarded for reaction time.

It reports 1-4 Hz power in blink windows against still windows, as a ratio and a two-sided
**permutation p-value** over 20000 shuffles of the condition labels - assumption-free, and
no scipy. Verdict needs p < 0.01 and a ratio above 1.5.

The statistics were checked against synthetic data first: white noise with a 2.5 Hz burst
injected only into the blink blocks returns 2981x at p = 0.0002. So a null result from this
is a statement about the recording, not about the test.

Unlike the webcam path it needs no face in shot, no eye detector, no per-blink timing and
tolerates other people in the room. Try it before putting any more effort into labelling.

## Blink detection: not demonstrated (2026-12-02, late)

Four captures with sticky disposable electrodes, bias right mastoid, reference left earlobe
clip, signal just above the left eyebrow. Best channel quality of the project:

| | |
|---|---|
| BIASOUT | +69 mV, 3 % of swing |
| CH1 quietest third | **28.3 uV RMS** |
| railed | 0.0 % |

And the webcam path worked: a face-cascade eye box of 123 x 42 px at 720p, 27 blinks at
13/min, 19 ms of skew against the serial stream.

**No blink response was established.** Every test, honestly reported:

| test | result |
|---|---|
| blink-locked average, 22 clean epochs | peak +37.9 uV at +0.76 s, peak/SEM 2.1 |
| sign test, blink window vs own baseline | 15/22 trials, p = 0.067 |
| EEG-led: deflections matched to video blinks | 7/44, p = 0.17 |
| block design, 3 x (10 s rest / 10 s blink) | rank-sum p = 0.089 |

### What the EEG-led test shows instead

Band-limiting to 0.5-8 Hz, where a blink lives:

    robust sigma           136.6 uV
    deflections > 546 uV   44 in 120 s = 22/min
    amplitudes             median 1085 uV, up to 12878 uV
    measured blink rate    13/min

**Nothing biological is 12.9 mV.** There are more large transients than blinks, they are an
order of magnitude too big, and they do not align with blinks. Meanwhile the quietest third
of the same recording is 28 uV. So the channel is capable of clean recording and is not
achieving it continuously - intermittent transients at roughly twice the blink rate, with
unshielded untwisted leads hanging loose from the face.

That is cable movement, not contact impedance and not pickup. The netlist's own prescription
has still never been tried: **twist each signal lead with its GND_EEG return**, and secure
the leads so they cannot swing. `netlist.txt` section 6 - "a twisted pair picks interference
up as common mode, which the CMRR rejects - this is what replaces the guard traces the flex
used to give".

### The labelling is also still weak

The frame sheet is what showed it: of twelve thumbnails at detected blink times, two had the
eyes plainly shut, two were a hand crossing the lens, and the rest had the eyes open. The
contrast-dip measure fires on head movement and lighting as readily as on a lid. Diluting an
average with 75 % non-blinks is enough on its own to turn a 300 uV response into 40 uV.

Before more captures, the detector needs real precision - per-frame eye detection, or
template matching against an open-eye reference, plus a veto on frames with no face. Judge it
by the frame sheet, not by the blink count.

## BLINKS DETECTED (2026-12-02, 15:33)

First unambiguous biosignal from BC-EYE. Three electrodes: bias right mastoid, reference
left earlobe clip, signal a sticky disposable just above the left eyebrow. `blocks` mode,
10 bursts, 100 s.

    windows: 66/66 kept (0 over 2 mV p-p)
    rest  median :    6.4 uV rms
    blink median :   96.4 uV rms        <- 15x
    P(blink > rest) : 0.954
    rank-sum p      : 0.00005

Ten bursts of blink spikes in the raw trace, each inside its shaded block, flat between.
Individual blinks are about 500 uV peak-to-peak on a 167,500 uV baseline. No statistics are
needed to see it; the numbers merely confirm what the plot shows.

Both pre-registered criteria (p < 0.01 AND P > 0.70) cleared by orders of magnitude, with
zero windows rejected for movement.

### What actually unlocked it

Not the electronics, not the analysis - **the instruction**. Every earlier block run gave a
marginal 2x because the subject was doing ONE blink per cue. At a natural rate of 13/min -
one blink every 4.6 s - a single cued blink in a 5 s block means the rest blocks contained
about the same number of blinks as the blink blocks. The two conditions were nearly
identical and there was almost nothing to detect.

The fix was one word: blink **repeatedly**, 10 to 15 times across the burst. Predicted
contrast about 8x; measured 15x. The cue text now spells this out, because "blink fast" was
read as "blink promptly".

Worth keeping in view: a 2x effect at p = 0.013 was being squeezed out of a comparison with
essentially no difference in blink count. The signal was there the whole time.

### The run order, for the record

| run | protocol | ratio | p |
|---|---|---|---|
| 1 | 6 s blocks, rest+blink cues, one blink | 2.06x | 0.058 |
| 2 | 5 s blocks, blink cue only, one blink | 1.91x | 0.099 |
| 1+2 pooled | | 1.7x | 0.0128 |
| 3 | **blink cue only, 10-15 blink burst** | **15x** | **0.00005** |

### Two analysis errors corrected on the way

* **Relative artefact rejection ate the signal.** A cut at 4x the median window power threw
  out blink windows three times more often than rest windows - run 2 read p = 0.50 purely
  because of it. Now an ABSOLUTE 2 mV p-p threshold: cable transients measured up to
  12.9 mV, a blink is a few hundred uV, and a fixed threshold cannot adapt onto the effect.
  In the successful run it rejected nothing at all.
* **Overlapping windows inflated significance.** 1.5 s windows at 0.5 s steps are 67 %
  overlapped and are not independent samples; the rank test read them as if they were. Now
  non-overlapping.

## GAZE DETECTED (2026-12-02, 15:45)

Horizontal EOG on CH7, the true bipolar pair, first attempt. Two sticky disposables added
at the lateral orbital rims - J6 pin 5 left, pin 7 right - alongside the existing bias,
reference and forehead electrodes. `gaze` mode, 10 x (3 s LEFT, 3 s RIGHT), 60 s.

    14994 samples on CH7, railed 0.0 %
    left  mean :    -507.4 uV
    right mean :    +540.1 uV
    step       :    1047.5 uV
    P(right > left) : 1.000
    rank-sum p      : 0.00010

**P = 1.000 is complete separation**: every one of the ten right blocks sits above every
one of the ten left blocks, with no overlap at all. The raw trace is a clean 2 mV square
wave - sharp saccade transitions, flat holds, symmetric about zero at -507 / +540 uV
exactly as a bipolar pair should be.

A 1048 uV step at the usual 15-20 uV per degree implies roughly 50-70 degrees of total
excursion, which is what a deliberate full look to each side gives.

### Why this was easier than blinks

Predicted in advance and borne out. Gaze is a SUSTAINED STEP, not a 300 ms spike, so it
needs no event detection, no labelling, no averaging and no camera - just the mean level
while the gaze is held. The enemy is half-cell drift, and alternating every 3 s outruns it
completely; a 15 s detrend window removes what is left without touching the step.

The bipolar montage also cancels blinks by symmetry - a blink is vertical and common to
both canthi - so no blink suppression was needed and none was asked for.

### What CH7 looks like connected vs floating

Worth recording, because CH7 read a convincing 187 uV "SIGNAL" earlier the same evening
with NOTHING attached (README, "Why CH7 looked like the only channel working"):

| | offset | ac | railed |
|---|---|---|---|
| nothing attached | wanders | 187-900 uV | 0 % |
| both orbital pads on | **+5.12 mV, steady** | **39.9 uV** | 0 % |

A floating bipolar pair drifts in the biosignal range and cannot be told from a working one
by amplitude. The steady offset and the low AC are what distinguish them, which is why
`gaze` checks CH7 before recording rather than trusting the channel.

## Vertical gaze: DEMONSTRATED after all (corrected 2026-12-02, offline)

**The section below is superseded.** Vertical gaze WAS captured, in
`multi-20261202-160945` - the recording dismissed at the time as a failure. It is on CH1
and CH2 REFERENTIALLY, and it was missed because the analysis insisted on deriving
CH2 - CH3 and CH3 was the channel with intermittent contact.

    CH1  down -129.6 uV  up +109.0 uV   step 238.6 uV   P 1.000   exact p 1.08e-05
    CH2  down -130.2 uV  up +105.3 uV   step 235.5 uV   P 1.000   exact p 1.08e-05

Complete separation - all ten up-blocks above all ten down-blocks - which is the minimum p
attainable with 10 v 10 and the same ceiling the horizontal pair reached. No realignment,
no blink excision, no tuning: a plain 15 s detrend, per-block means excluding the first
0.8 s, exact rank-sum. A background analysis using cue realignment puts the step higher
still, at 455-490 uV.

**The lesson is the expensive one.** A derived montage is only as good as its worst input,
and when one input fails the right move is to look at the raw channels, not to keep
re-seating the electrode. Both referential channels carried the answer the whole time.
CH1-CH2 correlation is 0.9886, and the signal correctly cancels in the horizontal bipolar
pair (CH7 -60 uV, p = 0.11), which is exactly what a vertical potential should do.

### Superseded: the original "not demonstrated" write-up

A fifth electrode on J6 pin 13 (E_AF8 -> CH2), supraorbital above the right eyebrow,
referenced to the left earlobe clip. `vgaze`, 10 x (3 s DOWN, 3 s UP).

CH2 itself is sound: offset +170.9 mV, ac 78.9 uV, 0 % railed, and the bias held at 3 % of
swing with both frontal channels tapped (`bias 0x03`).

| statistic | step | P(up>down) | p |
|---|---|---|---|
| mean | 861 uV | 0.670 | 0.218 |
| median, robust to spikes | 243 uV | 0.720 | 0.102 |
| blink samples excised | **142 uV** | 0.744 | 0.071 |

**The 861 uV step was mostly blinks.** Removing them collapses it to 142 uV, and the sign
flips to up-more-positive, which is the physiologically correct direction - so the residual
is probably the genuine vertical signal and it is small. 24 % of all samples sat inside a
fast transient.

### Why, and what would fix it

Structural, not a contact fault. CH2 is supraorbital against an EARLOBE: a reference
nowhere near the vertical axis of the eye, so it sees only part of the vertical gradient
while picking up every blink at full strength. The horizontal pair works because IN7P and
IN7N straddle the eyes symmetrically and blinks cancel as common mode.

This is a point in favour of the netlist's design decision. A referential channel is not
enough for an eye axis; the bipolar pair is what makes gaze clean.

Two ways to get vertical properly, neither tried:

* **Repurpose CH7** - move pin 5 above the right eye and pin 7 below it, giving a true
  vertical bipolar pair. Clean, but it costs the horizontal channel.
* **Derive it in software** - add an infraorbital electrode on pin 9 or 11 (CH4 or CH3).
  Both share REF_BUS with CH2, so CH2 minus that channel is a valid derived bipolar pair
  with no hardware change at all. This keeps horizontal gaze on CH7 and is the better
  option if a spare lead exists.

### Disposable electrode lifetime, measured

Worth knowing before planning a session. CH2, the same pad throughout 2026-12-02 evening:

| when | ac |
|---|---|
| freshly applied | 25 uV |
| ~1 h, undisturbed | 12-62 uV |
| ~2 h, after several repositionings | **65,000 uV sd, 99 % off its own median** |

It never railed at any point, so a rail-only check passes it. What fails is adhesion: the
hydrogel stops sticking once peeled and replaced a few times, and the pad then sits
mid-range and roars instead of disconnecting cleanly.

Two consequences, both now in the tooling:

* The pre-run check rejects on NOISE as well as railing - over 1500 uV AC aborts, where a
  seated pad on this montage gives 12-400 uV.
* Plan a session around roughly **one hour of usable electrode life**, and budget a fresh
  pad for each repositioning rather than moving one around.

### The montage got mechanically crowded

Each electrode added after the fourth disturbed the ones already placed: plugging CH3 in
made the bias rail (wrongly read at the time as a failed bias electrode), and re-seating
the infraorbital pad knocked CH1 from 12 uV to 45,000 uV. Six unshielded leads converging
on one face, with hands going in to press pads, is past what loose wires hold.

This is the same conclusion the transient analysis reached from the other direction, and it
is the netlist's own prescription: twist each signal lead with its GND_EEG return and
anchor them so they cannot be pulled. Still never tried.

### Reading the whole channel set tells you which electrode failed

A diagnostic rule earned the hard way on 2026-12-02, after twenty minutes spent re-seating
the wrong pads.

| what you see | what it means |
|---|---|
| ONE channel noisy, others fine | that channel's own electrode |
| ALL referential channels (CH1-CH6) equally noisy, **CH7 quiet** | the REFERENCE (pin 3) |
| All channels noisy **including CH7** | the BIAS (pin 1), or a reference so bad it has taken the bias loop with it |
| One channel near a rail, no AC | that electrode is disconnected, not merely poor |

CH7 is the built-in control: it is the only channel that does not use `REF_BUS`, so
comparing it against the others separates a reference fault from an electrode fault in one
`stream`. Measured example, same minute: CH1-CH6 all at 3700-4500 uV while CH7 sat at
555 uV - unambiguously the reference, not five electrodes failing identically.

**Why a bad reference also breaks the bias.** `BIAS_SENSP` taps a channel whose input is
measured against `REF_BUS`. A floating reference makes the common-mode estimate meaningless,
so the bias amplifier cannot hold the wearer anywhere, and then even the bipolar channel
picks up mains. A reference fault therefore presents as a bias fault one step later - which
is why CH7 degraded from 555 uV to 8000 uV after the reference was disturbed.

**Also: never diagnose from a reading taken while the leads are being handled.** Three
separate times this evening a reading taken mid-adjustment was read as a hardware failure -
once declaring a healthy bias electrode dead. Wait for the system to be still, then measure,
and if the numbers are getting steadily WORSE across repeated reads it is settling or
failing, not noisy.


## Offline analysis of the 2026-12-02 captures

Seven analyses run against the twelve saved recordings, each positive claim adversarially
re-checked. Outputs in `capture/analysis/`.

### Alpha is a confident null, and contact cannot fix it

Across 24 channel-recordings the spectra are clean 1/f power laws with **no 8-13 Hz bump**:
median excess over the fitted 1/f trend -0.33 dB, range -3.26 to +1.25 dB. Pooling across
independent recordings gives +0.06 dB, p = 0.76. Alpha is always BELOW theta (ratio 0.064
to 0.56) - the monotonic 1/f ordering, never a local maximum.

This is a real null, not a power failure: injecting a 9-11 Hz rhythm into the same data
is detected at **4 uV RMS in 10/10 runs**, and the measured value is -0.08 dB.

**Why, and what it would take.** Detection needs `alpha_RMS >= 1.31 x in-band(8-13 Hz)
noise RMS`, remarkably constant across floors. In p-p terms:

| noise floor | smallest alpha detected 80 % of the time |
|---|---|
| 8 uV | 10.7 uV p-p |
| **12 uV** (best achieved) | **15.9 uV p-p** |
| 20 uV | 26.6 uV p-p |
| 30 uV | 39.9 uV p-p |

Occipital alpha is 10-50 uV p-p and clears that line at the best contact. **Frontal alpha
is 5-15 uV p-p and sits below it at every floor ever achieved** - 15 uV p-p reaches only
0.72 detection at the single best 12 uV floor, and 0.12 at 20 uV. Every BC-EYE site is
frontal or periocular, so an alpha session on this montage would most likely return null
however good the contact. It needs an occipital electrode.

Doubling the protocol to 240 s shifts the curve left by 1.37x; bursty rather than
continuous alpha costs about 1.5x in amplitude.

### No heartbeat

Nineteen recording/channel targets, none positive. Three nominally significant results all
fail corroboration: the "103 bpm" in `blocks-153301` is the voluntary blink rhythm (present
in BLINK blocks, absent in REST), and the 74/78 bpm bumps have CV(RR) of 55-60 % where real
resting ECG is 2-8 % and white noise is 36 %. The common-mode test across CH1/2/5/6 - where
left-earlobe ECG would have to appear - gives p = 0.95. Injected QRS is detected down to
~30 uV, so any cardiac contamination is below that.

### Contact budget, measured

Both working measurements were re-run against progressively degraded real noise.

| measurement | achieved floor | tolerable (typical) | headroom |
|---|---|---|---|
| Blink burst vs rest | 14.2 uV | 61 uV | **3.4x** |
| Horizontal gaze L/R | 75.2 uV | 619 uV | **4.6x** |
| Vertical gaze U/D | 85 uV block-mean sigma | 80 % power at a 137 uV step | - |

Rule for step-type measurements: `step for 80 % power ~= 1.0 x block-mean sigma`, `95 %
power ~= 1.4 sigma`.

**Mains is essentially free.** Pure 50 Hz degradation never defeated either measurement, up
to 600 mV RMS added - P(detect) stayed at 1.000 throughout. So **broadband RMS is the wrong
session check**: notch 50 Hz first, then measure the in-band floor. The ratio of broadband
to in-band floor across twelve real degraded channels ranges from 3x to 85x with no fixed
relationship.

Noise CHARACTER matters as much as its RMS: the tolerable limit moves 2.6x (blink) and 5.5x
(gaze) between donor noise sets at the same measured floor, tracking kurtosis. Impulsive
noise is more survivable than it looks, because rank statistics ignore rare spikes while
RMS is dominated by them.

### A systematic cue-to-sample misalignment

Every protocol file carries a lag between the nominal block boundary and the subject's
actual response: 1.58 s (multi-160945 CH1), 1.62 s (CH2), 1.88 s (gaze-154540 CH7), ~1.0 s
(blocks-153301). Realigning raises the horizontal gaze step from 1170 to 1534 uV.

Likely sources: `say` takes a few hundred ms to start speaking, the subject needs reaction
time, and `t0` is taken when the host READS "raw begin" rather than when the board wrote it.
Worth measuring and compensating - it costs real amplitude on every block measurement, and
the effects have been large enough to survive it only by luck.

## The cue lag, measured and corrected (2026-12-03)

Every protocol file from 2026-12-02 carried a 1.58-1.88 s lag between the nominal block
boundary and the subject's actual response, against a 0.8 s discard window - so each block
was being measured partly in the PREVIOUS state.

Measured on this machine where the delay comes from:

| | wall time | spread | audio content |
|---|---|---|---|
| `say "blink"` | 1.278 s | 0.049 s | 0.404 s |
| `afplay blink.aiff` | 1.093 s | 0.012 s | 0.404 s |

Fixed overhead is about **0.6 s**, constant across clip length and unchanged by playing
something first, so it is per-process audio-device setup rather than a cold cache. `say`
adds 0.185 s of synthesis on top, with four times the jitter.

Three changes:

* **Cues are pre-rendered once** at the start of a run (`cue_prepare`) and played with
  `afplay`. Removes the synthesis cost and cuts dispatch jitter from 49 ms to 12 ms.
* **Cues fire `CUE_LEAD_S` = 0.5 s early**, so the SOUND lands on the block boundary rather
  than the function call.
* **`CUE_REACTION_S` = 1.4 s is discarded** at the start of each block. What remains after
  the dispatch fix is the subject hearing the word, disengaging the current fixation and
  moving - physiology, which is excluded rather than scheduled away.

Gaze blocks go from 3 s to 4 s, because a 1.4 s discard leaves too little of a 3 s block.

### What it was costing

Re-analysing 2026-12-02 with the wider window, same data, same test:

| | 0.8 s discard | 1.4 s discard | gain |
|---|---|---|---|
| horizontal CH7 | 1047 uV | **1440 uV** | 1.38x |
| vertical CH1 | 239 uV | **427 uV** | 1.79x |
| vertical CH2 | 236 uV | 416 uV | 1.77x |

A third to nearly half of every step was being averaged away. All three stay at P = 1.000
(CH2 0.990, having only 1.6 s of block left) - the effects were large enough to survive the
error, which is luck rather than design.

**Do not fit the shift to the data.** Choosing the offset that maximises an effect is how
you manufacture one. The discard is set from an independent latency measurement and the
known direction of reaction time, and is a fixed constant.

## Eye-closure detection and the live simulator (2026-12-03)

`tools/sim.py` watches CH1 and draws a tarot card when the eyes are held closed. The
rules below are referenced by short pointers in the code; the reasoning lives here.

### What the signal actually does when the eyes close

Bell's phenomenon rolls the eyeball upward on closure, which puts a sustained DC step on
a frontal electrode. On the labelled recording `capture/eyecal-20261203-180344.csv`
(120 s, 5 deliberate 12 s closures, webcam-labelled) the five steps measured:

| closure at | step |
|---|---|
| 12.0 s | +364 uV |
| 36.0 s | +291 uV |
| 60.0 s | +216 uV |
| 84.0 s | +325 uV |
| 108.0 s | +171 uV |

Feature AUCs over that recording: DC level vs the trailing baseline **0.981**, and
"quiet" (low p2p) only **0.325** — quiet is the *weakest* feature, not the strongest. An
earlier detector built on "5 s of quiet" was wrong in principle, and the user was right
to say it failed because he had to blink.

### The rule

1. **Edge** — median level rises more than `EYES_RISE_UV` (300 uV) over 1 s.
2. **Plateau** — the level stays more than `EYES_PLATEAU_UV` (200 uV) above where it was
   before the edge, for `EYES_HOLD_HALVES` (4) half-second chunks.
3. **Quiet** — the *mean* p2p across that hold is under `EYES_QUIET_P2P` (150 uV).

Scores **5/5 closures caught, 0 false alarms in 120 s**, firing +1.5 to +2.0 s after the
real closure.

### Four mistakes worth not repeating

**Quiet must be a mean over the hold, never a per-chunk gate.** Closing the eyes is
itself a movement transient, so the half-second right after the edge is always noisy. A
per-chunk `p2p > limit` disarm killed every single real closure; the mean absorbs that
one noisy chunk. This was a deviation from the validated rule introduced when porting it
to live code, and it is the reason the first live attempt never fired.

**Candidates must be a list, not one slot.** With a single `armed` slot the detector
scores 4/5 where the rule scores 5/5: it arms on a near-miss, the real edge arrives while
it is still armed, and the dip that drops the near-miss has already eaten the real one.

**The card needs 6 s of closed signal, not 3 s.** `pick_card` derives stability from the
spread of band power across 1 s chunks and guards on `len > 2`. The chunk count is
`size/n - 1`, so 3 s gives exactly **2** chunks — the guard fails, `spread` collapses to
0.0, `stability` pins at 1.0, and since 1.0 clears `MAJOR_MIN_STAB` *every reading returns
the same Major*. 6 s gives 5 chunks. `EYES_SEED_S` moves the confirmation hold's own
samples (which are eyes-closed too) into the closed buffer so a 6 s card still lands about
5 s after the eyes actually close.

**The card fires on a timer while the eyes are still closed, not on release.** Waiting for
the release lost a card outright: one episode released after 2.5 s, under the 3 s
`pick_card` needs, so it detected the closure and then had nothing to draw from. It also
matches what was asked for — hold for about 5 s and a card appears.

### Two latch bugs found on hardware, not in replay

`EYES_NEED_OPEN_S` — the detector must not fire until that much eyes-open signal is
banked. Without it, a closure in the first seconds of a run takes the whole of `openbuf`
as its seed and leaves nothing to compare against; `openbuf[:-seed]` on a list shorter
than `seed` returns **empty**, so the card branch reported "not enough eyes-open signal",
set `drawn = True` with `card = None`, and the release test (which required `drawn`) could
then never fire. Observed live: latched closed for 47 s and drew nothing.

`EYES_MAX_S` — a hard 20 s dwell cap, so no combination of states can leave it stuck
closed for the rest of a run. The longest *legitimate* latch in replay is 18.5 s, so the
cap does not clip real closures.

### Card selection

`ALLOWED_RANKS = {1, 11, 12, 13, 14}` restricts *selection* to Ace and the courts. This
deliberately leaves all 78 card indices and their art untouched, avoiding the trap
`cards/deck.json` warns about: two independent 0..77 numberings that must not be swapped.
Majors need `min_change_db` 1.2 and `min_stability` 0.45 — lowered from 4.0/0.75, which
measured readings (1.0-1.7 dB, stability 0.47-0.64) could never reach.

Note on wording: with the eyes closed **every band usually falls**, because the eyes-open
baseline carries blinks and movement the closed stretch does not. So `max()` picks the
band that held up best rather than one that rose, and the readout says so instead of
printing "up" regardless of sign.

## Rejecting a knocked electrode (2026-12-03)

A bumped electrode steps the DC level, settles, and goes quiet. That is the *exact*
signature the closure detector is built on, so the lower bounds (edge, plateau, quiet)
cannot tell the two apart — and did not. Observed live in
`capture/sim-20261203-184148.csv`, with the owner not even attempting a closure:

```
  8.5s  p2p 2737  rise +1395   movement starts, arms a candidate
  9.0s  p2p 3124  rise +1839   arms another
  9.5s  p2p  181               movement ENDS, level settled ~2300 uV higher
 10.0s  p2p  135
 10.5s  p2p   67
 11.5s  mean p2p 120 < 150     "quiet plateau" confirmed -> FIRED, drew a card
```

The magnitudes do separate them. Measured at the arming chunk:

| | real closures (n=5) | the false fire (n=1) |
|---|---|---|
| rise | 508 - 711 uV | **1839 uV** |
| p2p at the edge | 80 - 1380 uV | **2737 uV** |

So `EYES_RISE_MAX_UV = 1000` (1.4x above the largest real closure, 1.8x below the
artefact) and `EYES_EDGE_P2P_MAX_UV = 2000` (1.45x above the noisiest real edge, 1.37x
below the artefact). Re-running the labelled recording with both bounds in place still
gives **5/5 caught, 0 false alarms** — the bounds cost nothing on the real closures.

**How much to trust this.** The separation is clean but it rests on five real closures and
exactly one observed false fire. The bounds are a floor-and-ceiling sanity check, not a
characterised rejection rate, and a slower knock that steps the level by only ~400 uV
would still pass every test. The honest statement is that one specific, repeatedly
observed failure mode is now rejected with margin, not that movement artefacts are solved.
The run that produced it had p2p median 605 uV with 20 of 43 chunks over 1000 uV, i.e. far
noisier than the labelled recording — worth remembering when the detector seems worse on
a given day than the numbers here suggest.

## The latch that ate every second attempt (2026-12-03)

Reported as "the first attempt worked really well, but now kind of less so". It was not
the detector — it was the **release**. Measured in `capture/sim-20261203-190455.csv`:

```
  fired 11.5s -> released after 19.5 s   <-- hit the 20 s dwell cap
  21.5s  rise 404 uV  IGNORED - already "closed"
  fired 47.0s -> released after  4.4 s
  fired 81.1s -> released after  4.4 s
```

The first closure registered, then sat latched for 19.5 s and discarded a perfectly good
404 uV attempt at 21.5 s. The run spent 30% of its time in the closed state.

**Why.** Release required the level to come back within 100 uV of the pre-closure level.
Electrode drift runs 4-17 uV/s, which over a 10 s closure is 40-170 uV of lift that never
comes back, so the condition frequently never became true. Across the five labelled
closures that rule released **9.0 s, 33.0 s, 1.0 s, 1.5 s and never**. It was never going
to be reliable, and the 20 s dwell cap was doing most of the releasing.

**Fix.** Release on the downward step when the eyes open. Measured at the five labelled
openings: -397, -278, -260, -4201 and -0 uV. `EYES_DROP_UV = 150` catches 4 of 5 (the -0
is the last closure, which runs to the end of the recording and has no opening in it).
A symmetric -300 uV would catch only 2 of 5, so the release threshold must be *lower*
than the arming threshold, not equal to it. The old level test and the p2p burst are kept
as additional routes out, and `EYES_MAX_S` drops 20 s -> 10 s since the card is out by
about 3 s and nothing needs a longer hold.

Replay with the new rule: **5/5 caught, 0 false alarms, 0 attempts lost to latching**,
releasing 1.0 s after the eyes open in 3 of 5 cases, and never held closed longer than the
10 s cap.

### Also fixed: it asked for a closure it could not accept

`EYES_NEED_OPEN_S` means no closure can be accepted until that much eyes-open baseline is
banked, but the voice prompt fired from t=0 - so the first attempt of every run was
refused. Seen live: steps of 458 uV at 4.0 s and 335 uV at 4.5 s, both refused, and the
owner had to go again ("it did take 2 goes"). The prompt now waits for the baseline, and
the screen says "banking the baseline it compares against" instead of showing nothing.

## Why the card moved (2026-12-03)

Reported as "I keep getting Page of Pentacles". It was three separate defects, two of them
mine, and the headline one was **not** in the card rule at all.

### The measured window was never the closure

`EYES_SEED_S` moves the detector's confirmation hold into the closed buffer so a 6 s card
can be drawn without waiting 6 s. But the detector fires 1.5-2 s *after* the eyes close and
the seed reaches 3 s back from the fire, so the measured window **started before the eyes
were shut**. Measured against the webcam labels:

| fire | window started, relative to the real closure | labelled-open fraction of it |
|---|---|---|
| 14.0s | -1.0 s | 17% |
| 37.5s | -1.5 s | 25% |
| 62.0s | -1.0 s | 17% |
| 91.0s | +4.0 s | 0% |
| 109.5s | -1.5 s | 25% |

So up to a quarter of the "eyes closed" measurement was eyes-open signal, and worse, the
window straddled the closure's own DC step. A step is not removed by linear detrending —
it dumps its energy straight into 1-4 Hz, which swamped the band comparison and pinned the
result. Fixed by collecting 9 s and **measuring only the last 6 s** (`EYES_MEASURE_S`), so
the window begins at the fire. The seed is still collected, because the detector needs it;
it is simply no longer measured.

Cost: the card now arrives about 6 s after the detector fires, so roughly **8 s** after the
eyes close rather than 5 s. That is the price of measuring a window that is actually the
closure, and it is a deliberate trade.

### Comparing raw dB across bands measured the common fall, not the state

Every band falls when the eyes close, by a similar amount (median delta -4.1, theta -2.0,
alpha -3.6, beta -3.0 dB) and the four correlate at 0.98-1.00. So `max()` over raw changes
was mostly reading which band happens to fall least — theta — which is why Pentacles won
60% of readings. Each statistic now goes through its **own measured distribution** (a
hard-coded 10/30/50/70/90th-percentile table), which makes it roughly uniform, and the
card is cut from those uniform variables.

### Wands reads MOVEMENT, not delta

I instructed that Wands be given the unused delta band, since Wands had `band: None` and
was unreachable. **That instruction was wrong** and the design work was right to refuse it.
`deck.json` already says what Wands reads:

```
Wands   reads: MOVEMENT   meaning: movement and arousal up - restless energy
```

and every candidate design that gave Wands delta collapsed to Wands on live windows,
because the closure step's energy lands in delta. Wands is now EMG amplitude (30-45 and
55-70 Hz, skipping 45-55 to avoid 50 Hz mains) plus baseline wobble. Delta survives only
inside the common mode. `deck.json` is unchanged — this is selection, not renumbering.

### Result

Leave-one-closure-out, calibration tables rebuilt from four closures per fold: Majors
20.0-22.9% (target 20-35), 13 distinct cards, commonest card 20%, all four suits at
11-29%, zero pip cards. In-sample 25.7%, so the held-out/in-sample gap is small.

The number that matters is the one card per hold actually spoken aloud. Replaying the full
detector plus the new rule over the five labelled closures:

```
  20.0 s  Knight of Wands      movement led, restless; steadiness 0.58
  43.5 s  The Hanged Man       theta led clearly and the hold had a rhythm to it
  68.0 s  King of Pentacles    theta led, grounded, inward; steadiness 0.89
  97.0 s  The Hermit           theta led clearly and the hold had a rhythm to it
 115.5 s  Knight of Cups       alpha led, calm, settled; steadiness 0.53
```

Five holds, five distinct cards, three suits including Wands, two Majors. Before the fix
the same five holds gave Queen of Cups, Page of Pentacles, Death, Page of Pentacles, Page
of Pentacles — three distinct.

### What this still does not settle

Five real closures from one session. The percentile tables are measured, not fitted at run
time, and nothing reads the clock, so the mapping is deterministic — but the distribution
they encode is one evening's signal from one electrode placement. Expect the suit balance
to shift with placement, and re-derive the tables if `EYES_CARD_S`, `EYES_MEASURE_S` or
`EYES_SEED_S` change, since they are specific to this window geometry.

**The firmware has NOT been ported.** `config.yaml` and `lib/crown_dsp/src/dsp_cards.cpp`
still select by the old rule, so a standalone reading on the board will not agree with the
simulator.

## The noise floor test is only valid with the leads unplugged (2026-12-03)

`noise` sets the input MUX to its shorted mode and prints RMS per channel, and its own
output used to claim that anything above the floor "is the part or its supply, never the
leads or the electrodes". **That is wrong**, and it cost an evening.

Same board, same command, two minutes apart:

| | CH1 RMS | verdict it invites |
|---|---|---|
| electrodes on a head | **12.553 uV** | "the front end has regressed 100x" |
| leads unplugged from J6 | **0.136 uV** | at the datasheet floor |

All eight channels read 0.131-0.142 uV with the leads off. The MUX short does lift the
PGA inputs off the pins, but a body on the electrodes still couples mains into the
measurement, so the test says nothing about the part while anything is connected. The
console text now says so.

### What the socket phantom proved at the same time

With every electrode off and a jumper between J6 pin 3 and pin 15 (never pin 1 - that is
the driven bias output, and shorting it to the reference latches the input network to a
rail):

| | measured | recorded healthy value |
|---|---|---|
| `loff` CH1 | p-p 1157 uV, loop 96 k | 719.6 uV, against 117 k of series legs |
| `stream` CH1 | **RMS 145.8 uV** | **156.6 uV** |

So the board, both header joints and the reference fan-out are all good, and every fault
seen that evening was in the leads or on the skin. Run this BEFORE suspecting the board:
it takes one jumper wire and it is the only test that cleanly separates the two.

### The diagnostic order that would have saved the evening

1. `bias` - a bad bias drags every channel down at once and reads as a whole-system fault.
2. `loff` step 2 - isolates the reference leg. An open reference makes every referential
   channel float, which looks exactly like a dead signal electrode.
3. Socket phantom - separates board from leads and skin.
4. `noise` with the leads OFF - the part itself.
5. Only then start re-seating electrodes.

Re-seating first produced eight different answers from eight attempts and sent us after a
fresh pad and a replacement lead, neither of which was at fault. An offset that flips sign
and a p2p that moves 40x in ten seconds is an intermittent connection, not contact
quality - skin impedance cannot change that fast.

## Wet cloth electrodes beat worn disposables by 700x (2026-12-03, late)

After an evening fighting contact with disposable hydrogel pads, swapping to the
conductive **cloth** electrodes the crown is designed around fixed it immediately — and
the owner noted they were "not pushing that hard".

**These are WET cloth, not dry.** Conductive fabric wetted with water, held against the
head (here by elastic, not yet the sprung headband). Corrected after this section was
first written as "dry"; the distinction matters because the failure mode is evaporation,
not loss of contact force — see the degradation note below.

| | CH1 p2p floor | DC offset | bias | stability over 2 min |
|---|---|---|---|---|
| best hydrogel pads, 19:07 | 85 uV | +218 mV | 1-3% | n/a |
| worn hydrogel pads, 21:13 | 95,000 - 419,000 uV | wandering | 10-38% | 5-100x swings |
| **wet cloth, 21:35** | **136 uV** | **-5.5 mV** | **1-4%** | **1.05x, flat** |

`loff` called CH1 "CONNECTED - loop reads 111 k, under the 117 k of series legs", i.e. the
electrode contributes essentially nothing to the loop. Five closures detected in 120 s.

### Why it was not just "fresher"

**Stability, not amplitude, was the real win.** Every wet-pad run that evening oscillated
between good and terrible windows (floors of 1322, 7729, 1451, 3326, 1684, 4894 uV in one
run) while the DC offset stayed rock steady. Stable DC with unstable AC is a mechanical
contact making and breaking, and a hydrogel pad holds position by *adhesive* — which is
exactly what degrades with repeated peeling and re-sticking. A dry electrode held under
pressure has no adhesive in the load path, so it has no such failure mode. The dry run's
floor moved 1.05x across six windows.

**Matched electrodes cancel.** Offset went from +218 mV (hydrogel pad referenced against a
metal ear clip, two dissimilar interfaces) to -5.5 mV (two matched cloth electrodes). That
also matters for common-mode rejection: CMRR depends on the signal and reference
IMPEDANCES matching, so a low-impedance wet reference against a high-impedance dry signal
is worse than two matched dry ones. Mixing electrode types is itself a fault mode.

### They dry out, and that is the failure mode to watch

A later run degraded **monotonically** rather than episodically: floor 57, 54, 173, 182,
212, 210 uV across six 20 s windows — a 3.7x climb in two minutes, with no flapping. That
is the water evaporating out of the cloth, and it is a different signature from the
hydrogel pads' intermittency (which flaps between good and bad windows while the DC stays
steady). A monotonic climb means re-wet; an episodic one means a mechanical fault.

This was first written up as pressure decay on the assumption these were dry electrodes.
They are not, and the correction matters: pressure decay would not be fixed by re-wetting.

### What this means for the crown

The headband's sprung arms supply the constant pressure cloth electrodes need (see
`hardware/cad/` and the `_petg` arm sizing). This is the first direct evidence on this board
that the cloth-electrode design choice is not a compromise against disposables but better
than them for a session of any length. Expect the opposite of the usual advice: reach for
the cloth electrodes first, keep disposables for one-off bring-up, and budget for re-wetting
every few minutes until the session length is characterised.

Blinks were initially marked "not measurable" at a 136 uV floor on the old peak-to-peak
rule. They were recovered by detecting in a 2-8 Hz band instead - see "Blinks are detected
in a 2-8 Hz band" in `tools/sim.py`.

## Blink detection: the measure was wrong, not the signal (2026-12-03, late)

Blink detection used raw peak-to-peak over a 0.5 s chunk against a fixed 300 uV
threshold. At a good contact it worked; at a poor one it reported 67 blinks/min of pure
movement. The reason it could not be rescued by tuning:

| | eyes-open p90 | eyes-closed p90 | separability |
|---|---|---|---|
| raw p2p | 1312 uV | **1519 uV** | **1.10** |
| 2-8 Hz band | 625 uV | 348 uV | 1.80 |
| **2-8 Hz, measured** | **452 uV** | **162 uV** | **2.79** |

Eyes-CLOSED measured NOISIER than eyes-open on raw p2p. That is the tell: p2p counts
everything to 125 Hz, which here is dominated by noise, while a blink is a slow 1-8 Hz
deflection. The signal was always there; the statistic was wrong.

### The rule

1. Causal 2nd-order Butterworth band-pass, **2-8 Hz**, filter state carried across chunks
   so the validated figures are the ones it actually achieves live (not `filtfilt`).
2. Peak-to-peak of the filtered 0.5 s chunk.
3. Threshold = **4.5x the rolling median** of that amplitude over 30 s, so it follows the
   contact instead of assuming one.
4. **1.0 s refractory.** A blink lasts ~300 ms but is evaluated in 0.5 s chunks, so one
   straddling a boundary fires twice - the owner saw the eye blink twice for one blink,
   and it measured 32% of all detections.

Validated on `capture/eyecal-20261203-214236.csv`: **12 blinks/min eyes-open against
2.0/min eyes-closed**, a 17% false rate, where a real rate is 10-25/min. Without the
refractory the open rate reads 19/min, inflated by duplicates.

### A second discriminator that does NOT work

People stop blinking when their eyes shut (12/min vs 2/min here), so "no blink during the
hold" looks like free, orthogonal evidence for a closure. Tested: it costs a catch on both
recordings (4/5 to 3/5) and removes no false alarms. **Closing your eyes is itself a lid
movement**, so the closure registers as a blink in the 2-8 Hz band and the gate rejects
the very thing it is meant to confirm. Do not re-try this.

## Why the closure hold is 3 s and the card takes 9 s

The arming edge cannot discriminate a closure from drift. On a good-contact run, 10% of
ALL chunks exceeded the 300 uV arming threshold and the p90 rise (639 uV) was LARGER than
a real closure's 419 uV. Only duration separates them. Swept over both labelled
recordings:

| hold | caught | false |
|---|---|---|
| 2.0 s | 9/10 | 1 |
| 3.0 s | 8/10 | 1 |
| 5.0 s | 8/10 | 0 |

5.0 s is the best on this data but felt too slow to hold, and the owner chose 3.0 s. Note
those recordings contain a single false alarm across four minutes of sitting still
following cues, so the sweep very likely understates the false rate in real use.

A step-vs-ramp "flatness" test was tried first on the theory that a closure is a step and
drift is a ramp. It does **not** work: real closures carry 379-561 uV of residual rise
during the hold against drift's median of 259, so they are not flatter.

**The 9 s total is the measurement, not the detection** — 3 s to confirm plus 6 s to
measure. The 6 s cannot be shortened below 4 s: `pick_card` derives stability from 1 s
chunks and needs more than two of them, so at 3 s the spread collapses to zero, stability
pins at 1.0, and every reading returns the same Major. Offered the trade of a ~7 s hold
for a noisier three-chunk stability estimate, the owner kept 9 s.

## The reference is the left mastoid (2026-12-11)

Kai: "stop using the ear clip and just use the mastoid". The ear clip is retired. The left
mastoid electrode is the reference for CH1 to CH6.

**The board does not change.** `REF_BUS` is pin 3 of the electrode socket, and any lead
can go in it.

| lead | was on J6 pins | now on J6 pins |
|---|---|---|
| left mastoid, `arm_mastoid_L` | 11 / 12 (`E_TP9`, CH3) | **3 / 4 (`REF_BUS`)** |
| ear clip | 3 / 4 (`REF_BUS`) | unplugged, retired |
| everything else, `pod_bias` included | | unchanged |

Pins 11 / 12 stay empty, so CH3 has no electrode.

### What each channel reads now

| channel | reads |
|---|---|
| CH1 | AF7 minus left mastoid |
| CH2 | AF8 minus left mastoid |
| CH3 | nothing: a floating input, ignore it |
| CH4 | right mastoid minus left mastoid |
| CH5, CH6 | each rim minus left mastoid |
| CH7 | right rim minus left rim, as before: it never used the reference |

### What it costs

- **One band-power channel.** The full montage is three, AF7, AF8 and TP10. TP9 cannot be
  listed as a channel of zeros: a channel with nothing on it scores zero quality and
  drags the session under `min_accepted_share`.
- **A noisier reference.** An earlobe has almost no muscle or brain signal under it. A
  mastoid sits by the neck and jaw muscles and picks up alpha of its own, and whatever the
  reference picks up lands on every one of CH1 to CH6. A jaw clench should now show on all
  six. None of this has been measured on this board yet.
- **Every referential channel now hangs on a mastoid arm**, the station that was least
  comfortable (`hardware/electronics/bring-up-rev1.md`, 4h). If it lifts, CH1 to CH6 all
  go. CH7 survives, as it did with the clip.

### What it buys

- Nothing hangs off the ear, and there is no clip to park. The ear caps and the ear dock
  are not needed.
- **Matched electrodes.** Signal and reference are the same dry cloth electrode under the
  same kind of spring. [Wet cloth electrodes](#why-it-was-not-just-fresher) measured what
  that is worth: the offset went from +218 mV against the metal clip to -5.5 mV between two
  matched electrodes.
- A spare input. Pins 11 / 12 (`E_TP9`, CH3) are free for one more referential electrode.

### What changed in the firmware

- **`src/config.h`**: the full montage is rows `{0, 1, 3}`, names `AF7`, `AF8`, `TP10`. It
  still boots with the two forehead channels, because `EEG_MONTAGE_N` says what is fitted.
- **The bias supervisor's limit is a mask.** It was a count of low channels, and a count
  of three would have tapped the empty CH3 and never CH4. `Ads1299Config::bias_allowed`
  replaces `bias_channels`, set from `EEG_MONTAGE_MASK`.
- **The seal gesture** needs AF7, AF8 and TP10. The detector takes two differences, AF7-TP9
  and AF8-TP10. CH1 is AF7-TP9 already, and CH2 minus CH4 is AF8-TP10, so `reading.cpp`
  hands it a zero for TP9. Checked on this Mac: three Muse recordings replayed through
  `dsp_check` as recorded, and again re-referenced to TP9 with the TP9 column zeroed, give
  the same blinks (17 and 17, 4 and 4, 0 and 0; the largest difference in any field is
  0.005). One thing does change. A disturbance of the reference electrode used to cancel on
  both sides. Now it cancels on the right and shows on the left, so it is the rule that
  the two sides must agree that rejects it.
- **`loff`**: step 2 measures the mastoid reference. Step 1 reports CH3 open, which is
  correct.
- The off-range threshold is unchanged. Its bench figures (150 to 230 mV on a connected
  electrode) were taken against the ear clip, so expect smaller offsets with matched
  electrodes.

### Not yet run on hardware

Both builds compile, and the three-channel montage was compiled once as a trial. Nothing
has run on the board with the mastoid as reference. On the first worn run: `loff`, then
`bias`, then compare CH1 and CH2 with the jaw relaxed and clenched.

To go back: clip on pins 3 / 4, left mastoid lead on 11 / 12, and the four-channel montage
from `src/config.h` as it was before 2026-12-11 (in git history; the `superseded/` copy was
removed on 2026-12-14).


# Reference

Flashing, calibration, and assembling and bench-checking the wings and the third eye. Code comments point at these
sections by heading.

## Flashing

**BC-EYE has no reset button.** An upload needs a running application with USB up, or the bootloader.

There are two PlatformIO environments (`platformio.ini`):

- **`bc_eye_debug`**, the default: the same firmware plus the bench console on USB. `ver`, `read`, `sweep`, `jog` and
  the rest work, the laptop tools talk to it, and the next upload is one click. It never starts a reading by itself;
  `read` does.
- **`bc_eye`**, the crown as worn: no USB, no console (netlist section 7). It starts a reading by itself about 6 s
  after boot, again 60 s after a card, and 5 s after a failed attempt. **Flashing it turns USB off**, so the next
  upload needs the bootloader route below. That is why it is not the default.

| what is running | upload over USB? |
| --- | --- |
| `bc_eye_debug` | yes, one click |
| `bc_eye` | **no**: USB is off by design |
| the bootloader | yes: it presents its own port |
| a blank module | no: the bootloader goes on once over SWD at `J18` |

The servo sweeps that used to be separate builds are console commands in `bc_eye_debug`: `sweep wings|eye|all|off`
and `eye assemble`. For a sweep from boot with no laptop, build with `-DBENCH_SWEEP_AT_BOOT=<mode>` (see
`console.cpp`). A sweep moves the moment it starts, so keep the mechanism clear, and never put one on a head.

### Getting into the bootloader without USB

**With USB plugged in, tap `J18` pin 5 (nRESET) to pin 6 (GND) twice within about half a second.** The Feather
nRF52840 Express bootloader treats a double reset as "stay in DFU": it comes up as "Feather nRF52840 Express" (USB
PID 0x0029) and mounts `FTHR840BOOT`, and an upload then works. Tested 2026-12-14.

The old "jumper `J18` pin 10 to pin 6" does nothing: pin 10 is `P0.03` (now the left fan's signal), which this
bootloader does not read. Its DFU button is believed to be `P1.02`, `EPD_RST` on BC-EYE; not checked against the
bootloader source.

### Uploading

`tools/flash.py` (or **BC-EYE** in Launchpad, or **BC-EYE Flash** for the Terminal version):

```bash
python3 tools/flash.py
```

It reads what is on the board, builds, uploads and then proves the result. It does not rely on the 1200-baud touch:
it sends the running console `dfu` (the core's `enterUf2Dfu()`: GPREGRET 0x57, then a soft reset), waits for the
`FTHR840BOOT` drive, and copies a UF2 of the build onto it (`uf2conv.py` from the core, family 0xADA52840). If the
drive is already up from a double reset, it copies straight away. The PlatformIO serial upload is the last resort.
Tested twice on the board: once from a double reset, once from `dfu`.

| flag | what it does |
| --- | --- |
| `--env <name>` | skip the menu |
| `--build-only` | compile and stop; touches no hardware |
| `--verify` | just report what is on the board now |
| `--yes` | skip the ordinary confirmation. Does **not** cover `bc_eye` |

Flashing `bc_eye` is a one-way door, so `flash.py` makes you type the environment name, `--yes` or not. The app
feeds the typed name to the same gate on stdin, so there is one gate. A refused confirmation exits **2**, not 0, so a
caller cannot read "no flash happened" as success.

`flash.py` is stdlib-only, and the Terminal app falls back to the system Python if the virtualenv is broken: the way
out of a bad flash is another flash, and that must not depend on numpy.

**When an upload does nothing.** On 2026-12-14 the old build took the 1200-baud touch, reset and came back as the
application in 3 s; `nrfutil` timed out ("Target is not in DFU mode") while PlatformIO still printed SUCCESS. The
double reset got round it.

**One tool on the serial port at a time.** Nothing takes `TIOCEXCL` or a lock, so a second open succeeds and the two
interleave, and a status read is not passive (it writes `ver`). The app treats its own status read as busy and skips
it while a tool runs; two shells driving the Python get no such protection. A console listener left open broke one
upload this way.

Closing the app's window does not orphan a flash, and Cmd-Q stops the tool before quitting. The app bundle carries
absolute paths, so it is generated, not committed: rebuild it with `tools/make_app.sh` after moving the project.

### Verifying a flash

The boot banner goes out before the host has the port open, so the console has `ver`:

```
ver
[   12345] ver: built Dec  4 2026 15:11:50 | pins <sha256 of gpio_alloc.json>
```

`flash.py` compares the answer with the string in the `firmware.elf` it just built, not with the board's previous
answer (`__DATE__`/`__TIME__` change only when `console.cpp` recompiles, so a `lib/`-only change carries the old
stamp). It is positive evidence, not proof: if the string did not change between builds, a failed upload also
matches. Stamping every build (`-DBUILD_STAMP`) would close that; not done.

A board that answers nothing is a **failure**, not silence. `flash.py` also tells the UF2 bootloader (a drive with
`INFO_UF2.TXT`) from a running application, since both present a serial port. Nothing in the verify path resets the
board. A serial DFU upload never touches the bootloader, the SoftDevice or `UICR`; those change only over SWD.

### The first flash of a blank module

A module from the reel has no bootloader. It goes on once over SWD at `J18`, from an ESP32 running `../swd_flasher`
(its `docs/handoff.md` has the wiring; "Getting the first image on" above has what was flashed). Both boards have had
this (2026-11-02 and 2026-12-04). Scattered page errors (35 across 48 pages on the second board) are contact on the
bent pins: re-seat and retry before suspecting anything else.

**Handling:** from netlist section 6, with `J6` in, only a bank that is not being worn. Uploads are bench-only, with
the crown off a head.

## Calibration and the seat check

The laptop's blink and closure detectors (`tools/sim.py`, `tools/seat.py`) run on thresholds that depend on where the
electrodes sit, not on the hardware. `tools/calibrate.py` fits them and saves them on the laptop, in
`data/capture/calibration.json`, where `sim.py` and `seat.py` read them. **The firmware does not use them**: its own
`read` pipeline (`reading.cpp`) is separate and uses none of this. (Until 2026-12-14 the set was also written into the
board's flash through a `tune` console command; the firmware never read it, and both are gone.)

A **seat** is one putting-on of the crown: where the electrodes happen to land that time. A re-seat needs a
twenty-second check, not a calibration: fitted on every capture together, one closure set holds on a seat it never
saw.

**None of the seat-check work has run on the board.** It was built and checked against the six labelled captures in
`data/capture/` and against `tools/fake_board.py`, which replays them as the board.

### After the crown goes back on

Wear it, eyes open, blinking normally. Then `.venv/bin/python3 tools/seat.py`, or the **Seat check (20 s)** button in
the BC-EYE app, or just start `tools/sim.py` (its first twenty seconds are the same check; the verdict is on its
`seat` line). No cues, no webcam, nothing written anywhere but the laptop.

| it says | meaning | what to do |
|---|---|---|
| **ok**, with the leading channel and the blink size | this seat reads like the ones the calibration was fitted on | nothing |
| a fault: railed, making and breaking, poor, or bias | a contact problem, and which pad to look at first | fix that pad, look again |
| **new seat**: blinks under half or over twice their calibrated size | the electrodes sit where no capture on record covers | `tools/calibrate.py --quick --no-camera`, about a minute; the capture joins the fit |
| too few blinks to size | contact is fine, size not judged yet | `sim.py` looks again every 10 s for up to a minute |

### Running a calibration

**BC-EYE** in Launchpad: its calibration section records and fits, then shows the scores and a field-by-field diff,
and nothing is saved until you confirm. Or **BC-EYE Calibrate**, or:

```bash
.venv/bin/python3 tools/calibrate.py
```

About four minutes: finds the board, checks the electrodes make contact, records two captures, fits, shows what would
change, and saves after you confirm. Run it when the seat check says the seat is new, after a hardware change, or when
a webcam capture is wanted for the blink fit. Every closure capture is kept and fitted with the ones before it.

| flag | what it does |
| --- | --- |
| `--quick` | 3 reps and 40 s of camera instead of 5 and 60 |
| `--no-camera` | closure only; blinks are **not** fitted (no ground truth without the webcam) |
| `--fit-only` | re-fit the captures in `data/capture/`, record nothing |
| `--newest-only` | fit the newest closure capture alone (the pre-2026-12-14 behaviour) |
| `--since 20261211` | leave closure captures older than that date out of the fit |
| `--read` | print the saved set and stop |
| `--reset` | delete the saved set (back to the tools' defaults) |
| `--yes` | do not ask before saving |

All three tools honour `BCEYE_PORT`, so they run with nothing plugged in:

```bash
.venv/bin/python3 tools/fake_board.py ../../../data/capture/eyecal-20261204-014923.csv
# it prints a device path; in another shell:
BCEYE_PORT=/dev/ttys00X .venv/bin/python3 tools/sim.py 120 --json
```

Logs from such a run land in `data/capture/`; delete them afterwards.

### Closure: `eyes_*`

Fitted from `eyecal-*.csv`: alternating 12 s OPEN / 12 s CLOSED blocks, labelled by the voice cue the wearer followed.
The cue is the only honest ground truth for a closure.

The detector looks for Bell's phenomenon: on closing, the eyeball rolls up and puts a **sustained DC step** on the
frontal electrodes. Three gates in order:

- `eyes_rise_uv` / `eyes_rise_max_uv`: the step that arms a candidate. Above the upper bound it was a knocked
  electrode, not an eye.
- `eyes_plateau_uv`: the elevation that must hold for the whole hold, judged on the median across it.
- `eyes_quiet_uv`: a ceiling on peak-to-peak during the hold, as a mean over it, floor-relative so a noisy session
  raises it rather than failing.
- `eyes_hold_s`: **a choice, not a measurement**, 3 s, picked after trying 5 and 2. The fitter tries 3 s first and
  says so if it has to use another value.

Every gate on a noisy statistic is an aggregate over the hold, never per chunk: per-chunk plateau and quiet tests
each cost real closures, because closing the eyes is itself a movement transient and electrode drift dips
constantly. A miss costs the wearer another 10 s attempt; a false fire draws a card nobody asked for, so falses are
weighted twice as heavily (a hit scores one, a false fire costs two).

### One fit for every seat

`fit.fit_closure_pooled`: the grid search, scored

- **summed over every usable forehead channel of every capture**, the newest eight at most (`POOL_MAX`);
- **at five alignments** of the half-second grid (`ALIGN_S`), because where the grid falls moves the score more than
  most threshold changes: the old defaults caught 36, 33, 34, 38 and 35 of 40 closures with the grid started 0 to
  0.4 s in. (A related bug, a 124-sample chunk where `sim.py` uses 125, drifted a second against the labels over two
  minutes; fixed in `chunk_len`.)
- taking the **middle of every setting within one closure in forty of the best** (`POOL_TIE_SHARE`), because a lone
  winner off a coarse grid sits on an edge of the region that works.

Two guards:

- A channel that **no** setting catches 80% of closures on is left out and named (`POOL_MIN_CATCH`): that is a
  contact making and breaking. On record, `eyecal-20261204-010001`, both channels, best 52%.
- If the pooled set would cost the **newest** capture more than one closure against its own best, the older captures
  no longer describe the crown: it says so and fits the newest alone. After a deliberate hardware change, `--since
  YYYYMMDD` keeps older captures out.

Why pooled, measured over the five usable captures, each scored with thresholds that never saw it:

![Held-out closure results](images/seat-check-held-out.png)

| thresholds from | closures caught | false fires per 100 closures |
|---|---|---|
| one other capture, each in turn | 86.5% (692 of 800) | 8.2 |
| **all the other captures together** | **90.0% (180 of 200)** | **0.5** |
| the old defaults, 300 / 200 / 185 | 88.0% (176 of 200) | 4.5 |
| the capture itself (the ceiling, not a fair test) | 97.5% (195 of 200) | 0.0 |

A one-capture fit overfits its seat and lets through about sixteen times the false fires on the next. A set fitted
on the very seat it is used on catches about seven in a hundred more, which is what the "new seat" route is for.
Reproduce with `data/capture/analysis/reseat_transfer.py`.

On the five usable captures together the fit gives **rise 350, plateau 80, quiet 125**: 186 of 200 caught, no false
fires, fourteen settings tying. The plateau came down from 200; on record that catches more and costs nothing, but
the captures are someone sitting still following cues, which understates false fires in real use. If it fires on
drift, 200 is the old plateau.

### Mains is taken out first

`fit.demains`: a causal boxcar one mains cycle long (five samples at 250 SPS). It nulls 50 and 100 Hz, costs 8 ms and
keeps four samples of state. The medians, peak-to-peak, floor and blink band all read the filtered signal, in
`fit.py` and `sim.py` alike. Before it, mains was most of what the quiet test measured: the 25th-percentile floor
fell from 39-48 uV to 22-30 uV on good captures, and from **947 to 77 uV** on the hum-ridden 12-03 21:42 one; the
pooled fit with mains left in still let through 4.0 false fires per 100 closures, against 0.5 without.

**The card does not read the filtered signal.** `pick_card`'s percentile tables were measured on the raw samples,
and the boxcar takes about three quarters of the amplitude out at 40 Hz, where Wands is read.

Checked: `sim.py` against the stand-in board on three captures logged medians and peak-to-peaks matching
`fit.chunk_stats` to the log's rounding (0.05 uV) on all 239 chunks, and caught 15 of 15 closures with no false fire.

**Keep in step:** `fit.py` holds a second copy of `sim.py`'s closure state machine (lifting it out of `sim.py`'s
serial loop would mean refactoring the one tool that works on the bench). If you change the detector in one, change
it in the other. Their release rules still differ, so the replay can fire twice inside one long closure where the
live tool fires once.

### `frontal_primary`

Which forehead channel leads: 0 for CH1 (AF7), 1 for CH2 (AF8). Averaging the two is **worse**: correlation 0.6622,
and on two blocks the step went opposite ways on the two channels. The fit sets a starting point; the seat check
confirms or changes it for each seat, and `sim.py` still hands over mid-run with hysteresis.

### Blinks: `blink_*`

Fitted from `gazecal-*.csv`, webcam-aligned with eye aspect ratio frame by frame, by maximising F1 against
camera-seen blinks matched one for one. **Not from the eyecal blocks**: "blink normally for 15 s" is not a per-blink
label, and scoring against an assumed 10-25/min is how K=6.0 was once chosen when the real rate was 32; it caught
about 40%.

- `blink_band_lo_hz` / `blink_band_hi_hz`: causal Butterworth, state carried across chunks (a zero-phase `filtfilt`
  would flatter the result by using the future).
- `blink_k`: threshold as a multiple of a rolling median of band amplitude, so it tracks contact quality.
- `blink_refractory_s`: one blink is about 300 ms; without this the closing and the opening count as two. The camera
  truth needs one too (without it, 46/min with 25 gaps under half a second).

The current numbers (3-10 Hz, K 3.5) came from CH2 median-filtered to the camera's 30 frames a second, which the
detector never sees. `gazecal.py` now saves the raw samples with the video's clock and the fit uses them when present;
no capture on record has them yet. It matters less than it looked: on the one capture with camera truth (22 blinks),
F1 runs 0.69-0.78 across every band from 1-6 to 5-15 Hz at K 2.6-3.5, and one blink is worth about 0.04, so "the band
moved from 2-8 to 3-10 Hz with the headband" is inside the noise.

### Gaze: `gaze_*`, unfitted

Fitted from the same capture against iris position normalised between the eye corners. Absolute level cannot be
used (CH7 carries a wandering half-cell offset of tens of mV against a signal of a few hundred uV; reading the level
pegged gaze at +-1.00), so the detector integrates level **changes** with a leak: `gaze_step_uv` (a change this big is
a saccade; the geometric midpoint between still and moving), `gaze_leak_s` (decay time constant), `gaze_full_uv`
(full deflection, from the median sweep).

**These are unfitted.** On `gazecal-20261204-020051` CH7 moved 135 uV with the eyes still and 17 uV when they moved,
so there was nothing to separate and the fitter refused. Hand-set 120 / 4 / 340 stand. Re-record with the canthi pair
confirmed connected.

### What it measures

The seat check, per forehead channel over the window (`tools/seat.py`):

| it reports | how | the line | where the line comes from |
|---|---|---|---|
| railed | median offset past 35% of full scale | no electrode, or shorted | the firmware's `ADS_OFFRANGE_RAW` |
| making and breaking | half-second jumps over 2500 uV, two or more | loose pad or lead | the closure detector's "no eye does this" ceiling; the one broken capture has several, the good ones none |
| poor | median peak-to-peak over 1000 uV | dry pad | `sim.py`'s `CONTACT_POOR_UV` |
| mains | the 50 Hz component alone, each half-second fitted to one mains sinusoid | over 200 uV on every channel: the reference or the bias | **a guess from two points**: good captures 7-30 uV, the hum-ridden one 737 |
| blinks | `sim.py`'s own detector | fewer than four is not sized | so the median is not one blink |
| blink size | top of the blink's half-second above the median of the one before | under 0.5x or over 2x the anchor is a new seat | the anchor, below |

Both forehead channels bad at once points at what they share: the reference, then the bias ("Reading the whole
channel set tells you which electrode failed", above). The lead is the calibrated primary unless it is out, or the
other channel's median peak-to-peak is 1.4 times lower: the same statistic and ratio `sim.py` switches on mid-run, so
the two cannot disagree about the same twenty seconds.

### The anchor

`data/capture/seat-anchor.json`, rewritten by every `calibrate.py` fit: the median blink size over the OPEN blocks of
the captures the fit used. Today **321 uV**, from six channel-captures ranging **239 to 389**. Every seat on record
sits well inside 0.5x-2x, so outside it is somewhere new. It is **not** a measured decision boundary, and two things
are unknown:

- Whether the closure step scales with blink size. It should (same eye, same electrode), but no seat on record moved
  either. That is why a new seat records a capture rather than being rescaled automatically.
- How much a twenty-second median wanders on one seat: the first twenty seconds of two captures inside the anchor
  read 0.61x and 1.40x.

`sim.py` leaves a `sim-<stamp>-seat.json` beside every log, so the record that answers both builds up by itself.

### Not covered yet

- **The board.** The stand-in does not model USB back-pressure or dropped lines.
- **The mastoid reference.** Every capture was taken against the ear clip; the reference moved to the left mastoid on
  2026-12-11 and has not been worn since. Expect the first seat check to be the interesting one; if sizes moved,
  record a capture and fit with `--since 20261211`.
- More than one wearer, more than two evenings, and false fires in ordinary (uncued) use.

**First time on a head**, in this order:

1. `tools/calibrate.py --read`: is there a saved set?
2. `tools/seat.py`: both forehead channels, a believable blink count, a size near 321 uV? Also the first look at the
   mastoid reference.
3. `tools/calibrate.py --fit-only`: fits the captures on record and offers to save 350 / 80 / 125. Say no if step 2
   called it a new seat.
4. `tools/sim.py`: the first line says which thresholds it is on; the `seat` line fills in at twenty seconds. Then
   close your eyes as usual.
5. Take it off, put it back on, and repeat 2 and 4 **without** calibrating.

To go back: `calibrate.py --newest-only` is the old fit, and the old closure numbers are 300 / 200 / 185.

### Where the code is

| file | what it does |
| --- | --- |
| `tools/calibrate.py` | record, fit, confirm, save to `data/capture/calibration.json` |
| `tools/fit.py` | the replay, the grid search, the pooled fit, mains removal |
| `tools/seat.py` | the twenty-second seat check and its anchor |
| `tools/sim.py` | the live tool; reads `calibration.json` at start, runs the seat check on its first 20 s |
| `tools/blink_capture.py` | `eyecal`: the labelled OPEN/CLOSED capture |
| `tools/gazecal.py` | the webcam-aligned capture |
| `tools/fake_board.py` | replays a capture as the board |
| `tools/make_app.sh`, `tools/mac_app/` | builds the clickable apps |
| `data/capture/` | every capture, `calibration.json` and `seat-anchor.json` |

## Wings: angles, limits and assembly

Each of the four wing servos has end angles and hard limits from the wing model; no command drives a servo past its
limit. `wings assemble` holds all four at the assembly pose so the horns, the 24T and the 16T go on at a known angle.
The fan's spread end is set for the printed (PETG) follower sleeve, which reaches less far than brass.

The numbers come from `hardware/cad/wings/wings.py` (`SWING`, `BETA_IN`, `beta_of`, `RACK_DEG`, `TRAVEL`, `RIB_OPEN`,
`RIB_SPAN`, `pinion24_mat` / `pinion16_mat`), `check.json` (`overshoot`, `mech.drive`), the wings README ("How it
moves", "Drive", "Assembly", "Checks") and `hardware/cad/wings/docs/servo-angles.md`. That table agrees on every end
and margin except the right swing's folded end, which it gives as 11; it is 169 here, because the swing and the fan
must turn opposite ways (below), and the table does not say which way each servo turns.

**Nothing here has run on real servos.** It compiles and the host check passes.

### Wiring

The swings are on U22 (the PCA9685); the fans are on two nRF pins at `J18` (since 2026-12-14). Every servo takes its
power from `J22` (VACT and GND_MAIN).

| servo | driven by | firmware id | connection |
|---|---|---|---|
| right swing (turntable) | U22 LED4 | `SERVO_WING_R` = 4 | `J22.2` |
| left swing | U22 LED3 | `SERVO_WING_L` = 3 | `J22.1` |
| right fan (cam stack) | nRF `P0.02` (AIN0) | `SERVO_WING_R_FAN` = 16 | `J18.9`, **grey** jumper, signal only |
| left fan | nRF `P0.03` (AIN1) | `SERVO_WING_L_FAN` = 17 | `J18.10`, **green** jumper, signal only |

Only each fan's signal goes to J18. Its red and brown are spliced into the same wing's swing lead, so its power comes
from J22. **A servo brown never goes on J18**: pins 2 and 6 there are `GND_EEG`. (Before 2026-12-14 the fans were
U22's LED10/LED11, which rev1 does not bring out, so each needed a wire soldered to U22 pin 17 or 18.)

The fans are pulsed by `lib/pin_servo`: one nRF PWM module each, 50 Hz in 1 us steps, the same 500-2400 us map as U22.
A fan that goes limp finishes its last pulse, then holds low. Ids 16 and 17 sit past U22's sixteen channels, so a
slip cannot send a fan pulse to a U22 output. The PCA9685's OE kill does not reach these pins, so the firmware does
it:

- a fan pin that is not pulsing is driven **low** from `actuators_begin()` on (before that, after reset, it floats with
  the servo rail still off);
- the hard kill (`actuators_outputs_disable()`, also the sag guard's hook) and a brownout reinit stop both fans at
  once;
- if U22 does not come up, a reinit fails or a U22 write fails mid-session, nothing moves until a good reinit, fans
  included, so they cannot spread with the swings dead;
- a fan is pulsed only while U22's outputs are enabled **and** `VACT` is up, and `actuators_tick()` stops a pulsing
  fan the moment `VACT` reads down.

`wings limits` prints the fans as `P0.02 J18.9` and `P0.03 J18.10`. The bench picture is
`hardware/cad/wings/docs/assembly/lego/servo_wiring_board.png`; the same table is in
`hardware/electronics/gpio-allocation.md`.

### Which way each servo turns

On each wing the swing and the fan must turn **opposite ways**. Seen from the spline end:

- **swing: clockwise** from folded to in (`pinion24_mat`: the 24T turns by minus the turntable angle, which rises from
  folded to in);
- **fan: counter-clockwise** from folded to spread (`pinion16_mat`: the 16T turns by minus 85.94 deg per 12 mm, and the
  travel falls from 12 to 0).

The left wing is the mirror: swing counter-clockwise to in, fan clockwise to spread.

Both are MG90S. TowerPro's SG90 and MG90S sheets show a longer pulse (a bigger number) turning the horn
counter-clockwise; that is the assumption in `config.h`. So on the right wing the fan's number goes **up** to spread
(47 to 123) and the swing's goes **down** to in (169 to 11); on the left, the opposite.

**This is an assumption, not a measurement.** Meshing at the assembly pose fixes where folded is, not which way the
next move turns. A servo turning the wrong way drives straight into a stop (a swing past folded into the 24T, a fan
into its cam slot ends), and the clamp cannot catch it because the move is inside the limits in command degrees. So
bench step 4 checks each bare spline's direction **before** any gear goes on.

### Angles and limits

`config.h` holds the numbers; `actuators.cpp` clamps every wing move to the limits in one place (the stages, the raw
`wing` command, boot homing, the reveal, the sweeps). A clamped command still moves, stops at the limit, and the
console says so (`wing LED4 asked 180, held to its limit 172`). The left wing is the right mirrored about 90.

| servo | folded | other end | hard limits | why |
|---|---|---|---|---|
| right swing, LED4 | **169** | in **11** | **11 to 172** | 157.5 deg from folded to in, 1:1 through the 24T and sector; 158 whole degrees centred on 90, so each end is 0.25 past the model. 3 past folded, none past in. |
| left swing, LED3 | **11** | in **169** | **8 to 169** | The mirror. |
| right fan (`P0.02`) | **47** | spread **123** (printed sleeve); full **133** (brass) | **47 to 133** | 85.94 deg of servo is the 12 mm of rack, centred on 90. Spread goes 76 from folded (below); the limits are the ends of the full travel. |
| left fan (`P0.03`) | **133** | spread **57**; full **47** | **47 to 133** | The mirror. |

**All angles are command degrees.** The firmware maps 0-180 onto 500-2400 us; whether that is one degree of shaft is
unmeasured. A servo with 10% less range would leave a swing 16 deg short of in, which is why each end is trimmed on the
bench.

- **Swing, 3 past folded.** Past folded the head's oak block swings toward the 24T: 3.66 mm clear at the end, 2.79 at
  3 deg past, 1.76 at 6, 0.67 at 10 (`check.json` `overshoot`). The crown itself gets no closer (the green stone's
  cradle stays 4.2 mm or more away).
- **Swing, none past in.** The sector has only 7.5 deg of teeth beyond in; past that the 24T runs off and the wing is
  free. The wing table treats in as a stop at nominal.
- **Fan, none past either end.** The cam plates' slot ends are hard stops; the leading follower reaches its slot end
  0.14 mm (1.0 deg of servo) past each end of the 12 mm, and the whole-degree ends (47, 133) are already 0.03 deg past
  the model's. A stalled fan servo can put 60 to 570 N on one M2 follower, and an M2 bends at about 150 to 236 N.
- **Fan spread target, 76 from folded.** The follower is an M2 screw with a sleeve rolling in the slot, no bearing.
  Near full spread the slot drives it at a shallow angle, and too much friction locks the cam stack (wings README
  "Drive", `mech.drive`):

  | sleeve | friction | leading blade stops at | rack short of full | servo short of full |
  |---|---|---|---|---|
  | brass, greased | 0.08 to 0.10 | 33.6 deg (full) | 0 | 0 |
  | **printed PETG, greased** | 0.13 to 0.17 | **32.5 to 28.4 deg** | 0.27 to 1.30 mm | 1.9 to 9.3 deg |
  | either, dry | about 0.23 | 22.5 deg | | |

  Blade angle is linear in rack travel (33.554 deg less 47.55 deg per 12 mm); the servo turns 85.94 deg per 12 mm. The
  worst greased PETG case locks 9.3 deg of servo short, so 86 - 10 = **76**, where the fan stops at 28.0 deg. Asked
  further, the servo just presses on a locked follower and buzzes. **Brass sleeve:** set `WING_FAN_SPREAD_REACH_DEG`
  to **86**. A well-greased PETG sleeve may run further: trim on the bench.

### The assembly pose

The wings README meshes both pinions **with the servo at its folded end** (Assembly step 6 for the 16T, step 9 for the
24T). So the assembly pose is every servo folded, which is also rest:

| | right | left |
|---|---|---|
| swing | 169 | 11 |
| fan | 47 | 133 |

A built wing needs no holding at rest (the turntable's 16 deg lean puts it near its lowest point), but during assembly
the servos are held so pushing a horn or gear on cannot turn the shaft.

| command | what it does |
|---|---|
| `wings assemble` | Fans fold, then swings go out (left first), as boot homing does. Then **all four stay powered** at the folded ends, until `wings release`, any other wing command, `act off`, or a phase change into a reading. |
| `wings release` | Ends the hold; the servos go limp. |
| `wings rest` | The same moves as `wings assemble`, then limp. |
| `wings limits` | Each servo's ends, the fan spread target and the hard limits, as the firmware has them. |
| `wings in` / `spread` / `fold` / `out` | One stage. Spread goes to the printed-sleeve target. |
| `wing <rs> <ls> [<rf> <lf>]` | Raw angles, for trimming. Clamped to the limits. |

While the wings are held:

- **The eye will not move**; an eye move is refused until `wings release`.
- **The supply is judged as if the wings were moving**: a pushed, held servo draws current with nothing commanded,
  and the idle check would call a 150 mV drop a fault and latch the rail off. The debounced sag guard watches instead.
- **`oe off` still cuts every pulse**; `oe on` brings the held pulses back.
- **If the sag guard cuts the pulses**, the servos go limp but the hold stays on; the supply is judged idle again
  meanwhile. `oe on` restores, `wings release` ends.

### Bench steps

1. Wire the four servos as in "Wiring". Leave the horns, the 24T and the 16T **off**.
2. Power the board on `bc_eye_debug`, open the console (`pio device monitor`), `act on`.
3. `wings limits`: check the numbers match "Angles and limits".
4. **Check each servo's direction, gears off.** Push a bare horn onto each spline as a pointer. Creep each servo a few
   degrees from folded with raw `wing` and watch from the spline end. `wing` takes right swing, left swing, right fan,
   left fan, and moves only the servos given an angle, so repeat the earlier ones at their folded angles:

   | servo | commands (folded, then a small step toward in / spread) | should turn |
   |---|---|---|
   | right swing | `wing 169`, then `wing 160` | clockwise |
   | left swing | `wing 169 11`, then `wing 169 20` | counter-clockwise |
   | right fan | `wing 169 11 47`, then `wing 169 11 56` | counter-clockwise |
   | left fan | `wing 169 11 47 133`, then `wing 169 11 47 124` | clockwise |

   Wrong way: swap that servo's two numbers in `config.h` (folded with in, or folded with full), build, flash, repeat
   this step. Do not go on until all four are right; swapping after a gear is on means re-meshing it. Take the pointer
   horns off.
5. `wings assemble`. The servos turn to folded and stay stiff.
6. With the servos held:
   - **Each fan** (Assembly step 6): push the cam stack to the folded ends of its slots, and press the 16T onto the
     spline in mesh with the rack. Spline (18 deg a tooth) and rack (22.5 deg of pinion a tooth) only line up every
     4.5 deg: pick the position that leaves the stack **just off the slot ends, on the spread side**, never pressed
     into them. Fit the horn screw. If the held servo hums, the stack is on the slot end: move the gear one spline
     tooth toward spread.
   - **Each swing** (Assembly step 9): fit the 24T, then mesh the sector with the wing folded. **Folded is the 24T one
     tooth in from the sector's last tooth at the folded end** (15 deg of teeth past folded is one tooth on a 1:1 24T).
     Never mesh on the last tooth. Spline and teeth give about 3 deg steps: pick the one closest to folded on the
     **in** side, never past folded.
7. `wings release`.
8. **Creep through each end with raw `wing` first**, 5 to 10 degrees a step: right swing `wing 160`, `wing 150`, ...
   `wing 11`; left swing `wing 169 20`, ... `wing 169 169`; the fans likewise with the swings repeated folded. Stop at
   once if anything binds, hums or heads for the wrong end. The stage commands and `sweep wings` move at full servo
   speed: only after every direction and end has been seen creeping.

### Trimming an end

The ends assume a perfect mesh and one shaft degree per command degree. Trim **each end on its own, by watching**; each
limit is worked out from its end and moves with it. Do not keep the two ends a fixed distance apart.

- **Swing, folded:** creep toward folded; put the angle where the wing is exactly folded in `WING_SWING_FOLDED_DEG`.
  At folded or short of it, never past (the 3 deg is a margin, not a target).
- **Swing, in:** likewise into `WING_SWING_IN_DEG`, at nominal in or short. The limit is the end itself, so to look
  further, edit the number first.
- **Fan, folded:** at `wings fold` the stack should reach the folded slot ends without humming. If it hums, move
  `WING_FAN_FOLDED_DEG` 1 deg toward spread, and recheck full spread with a brass sleeve before trusting
  `WING_FAN_FULL_DEG`.
- **Fan, spread:** at `wings spread`, if the servo hums the follower has locked: lower `WING_FAN_SPREAD_REACH_DEG` by
  2-3. If it stops cleanly with slot travel left, raise by 2 until it hums, then back off 2. Never above 86. One number
  serves both wings: trim for the stiffer. The wing table expects a greased printed sleeve at 124-131 right (49-56
  left).
- **A servo turns the wrong way:** swap its two numbers and re-mesh its gear (step 4).

After an edit: build, flash on the bench, `wings limits`.

**Host check:** `test/host/wings_check.cpp` (`make wings_check && ./wings_check`) runs the shipped `actuators.cpp`
and `config.h` against a recorded PCA9685: directions and mirroring, every limit and target, the clamp, the hold and
everything that ends it, phase refusals, and the servo jog (section 11). Not host-checked: `main.cpp`'s idle
judgement while held wings have their pulses off. Not checked: anything on real servos.

### Servo jog

Hobby servos report no position, and the board cannot sense a stall (on the 2 g eye servos the V5 dip is lost in the
noise). So the real ends of each mechanism are found by eye: creep one servo toward an end, watch, listen for the buzz,
stop just before.

```bash
python3 tools/jog.py     # then open http://localhost:8779
```

- Pick a servo (`look`, `tilt`, `lidr`, `lidl`, `swingr`, `swingl`, `fanr`, `fanl`). It moves to its start: the eye at
  rest, a wing servo at its folded end.
- -5 / -1 / +1 / +5, or CREEP (1 deg every 0.4 s). STOP or the space bar halts it, held where it is.
- MARK LOW / MARK HIGH writes the angle to `servo-jog-marks.json` (path set by `MARKS` in `jog.py`). Nothing on the
  board changes: the marks go into `config.h` (`EYE_CENTRE_DEG`, `EYE_*_MAX_DEG`, `WING_*_DEG`) by hand.
- The page shows each servo's firmware limits and says OUTSIDE ITS LIMITS past them.

The board side is the console's `jog <servo> <deg>`, `jog off`, `jog list` (`actuators_jog()` in `actuators.cpp`):

- ONE servo, a raw angle 0-180, **not clamped to its limits** (finding the real ends is the point). Creep, with a
  finger on STOP.
- Idle phase only; needs `act on` and `oe on` (the page sends them); refused while something moves or the wings are
  held. The other group is let go first.
- Held until `jog off`, another servo, any move, `act off`, the hard kill, or 20 s with no new step (the page re-sends
  every 10 s).

The tool holds the serial port: stop it (Ctrl-C) before flashing or running `servo_check.py`.

## The third eye as worn

The eye sits on the crown turned 90 deg from the frame it was designed in, motors at the top. So the servo the design
calls "pitch" turns it left/right, "yaw" turns it up/down, and the "upper" and "lower" lids close from the wearer's
right and left. The gaze channel (CH7) sees only left/right, so only the look servo follows gaze; up/down stays
centred. The lids close from the sides the iris moves toward, so whenever the eye may look sideways they are held open.

**Nothing here has run on the eye.** It compiles and the host check passes. The directions are reasoned from the
geometry, **not measured**: do the bench check before anything else.

![The third eye as worn, seen from the front at full left, rest and full right](images/eye-worn-orientation.png)

### The worn frame

**+x up, +y the wearer's right, +z forward** out of the forehead, with no mirroring. The design source
(`~/Downloads/ThirdEye_v6_STL/v7/src/third_eye_compact.py`) draws X = viewer's right, Y = up; mounted vertically with
the motors up ("+x is up when worn", from 2026-11-20), the old +Y goes to the viewer's left, the wearer's right. The
crown master places it so (`class Eye` in `hardware/cad/master/fusion_master.py`). All four servo bodies sit at x 27.7
to 63.1, above the eye.

| role (firmware) | design name | where it sits | what it moves, worn | a bigger number (assumed) |
|---|---|---|---|---|
| `EYE_LOOK` | pitch | above the eye on the centreline, shaft along x, horn down | the gimbal ring, 1:1: eye **left/right** | toward the **wearer's right** |
| `EYE_TILT` | yaw | above the eye on the wearer's left (x 36, y -12), shaft along z, horn back | crank, rod, lever, yaw member: eye **up/down** | eye looks **down** |
| `EYE_LID_R` | upper lid | above the eye on the wearer's right (y 14.5), horn down | the lid on the **wearer's right**, 1:1 by a parallelogram; closes toward the wearer's left | lid **opens** |
| `EYE_LID_L` | lower lid | above, wearer's right, outboard (y 23.0), horn down | the lid on the **wearer's left**, 1:1; closes toward the wearer's right | lid **closes** |

Both lids turn about the look axis, so the lid the iris moves toward is always the one on that side.

### Roles

The four eye channels are `EYE_1` to `EYE_4` on U22 (`actuators.h`). As wired by Kai on 2026-12-14 (each signal to its
J22 pin; one shared +5 V / GND pair, spliced, about 5 cm of 28 AWG):

| plug | U22 | J22 pin | jumper | servo, as mounted | role |
|---|---|---|---|---|---|
| `EYE_1` | LED0 | 7 | **brown** | centre servo above the eye | `EYE_LOOK` |
| `EYE_2` | LED1 | 8 | **blue** | servo on the wearer's left | `EYE_TILT` |
| `EYE_3` | LED2 | 10 | **orange** | the lower lid servo, nearer the eye (design "upper lid", face x 35.03) | `EYE_LID_R` |
| `EYE_4` | LED9 | 12 | **purple** | the topmost lid servo, further out (design "lower lid", face x 44.28) | `EYE_LID_L` |
| +5 V | | 9 | **red** | all four reds spliced | |
| GND | | 11 | **black** | all four browns spliced | |

The lid servos cross: both sit on the wearer's right, and the topmost drives the left lid. The brown jumper on
`EYE_1` is a signal; on the servo leads brown is ground. This matches the default in `config.h`:

```cpp
constexpr uint8_t EYE_ROLE_PLUG[4] = {1, 2, 3, 4};   // {look, tilt, right lid, left lid}: which EYE_n each is on
```

The static check refuses two roles on one plug. `eye roles` prints the table as the firmware has it. The bench check
still confirms each one.

### Which way each servo turns

The eye HANDOFF (`~/Downloads/ThirdEye_v6_STL/HANDOFF.md`, section 8) assumes a **lower number turns the horn
clockwise, seen from the horn face**, the same as the wings' MG90S assumption. Nobody has checked it on the eye's
DM-S0020s. `config.h` holds one sign per servo in worn terms, **+1 if a bigger number turns it the worn way** (look
right, tilt up, lid opens):

```cpp
constexpr int8_t EYE_SIGN[4] = {+1, -1, +1, -1};   // {look, tilt, right lid, left lid}
```

- **The two lids run opposite ways, for certain**, whatever the servo convention: both lid servos face down, both
  drives are parallelograms, and the lids close in opposite senses about one axis. The host check fails if the lid
  signs match.
- **All four are one servo model**: if one runs the other way, expect all four. The other consistent set is
  `{-1, +1, -1, +1}`.
- **A correction to the HANDOFF.** It gives the lower lid "48-93, same as the upper lid", from the v11 design. On the
  crown both lid servos sit at the top facing down, so the left (lower) lid's range is the right lid's **mirrored about
  90: 87 to 132**, with 132 shut. Commanding it to 48 drives it 42 deg the open way, into the oak front.
  `hardware/cad/master/docs/eye-links-alu.md` repeats the slip.

**The clamp cannot catch a wrong sign**: with one, "shut" is inside the limits in command degrees but turns the lid
open, into the oak front. So the lid signs must be seen on the bench before `eye shut`. As shipped, nothing automatic
depends on a sign: boot and the reveal put every servo at its centre. That stops being true if
`EYE_LID_GAZE_OPEN_DEG` or `EYE_REVEAL_LOOK_DEG` is set non-zero; then boot and the reveal depend on the signs and the
plug order too.

### Limits

`config.h` holds the limits in worn degrees from each servo's centre; `actuators.cpp` turns them into command degrees
through the centre and sign and clamps every eye move in the same place as the wings (raw `eye`, `eye look`, `eye
centre`, `eye open`, `eye shut`, boot, the reveal, the sweeps). A clamped command still moves and the console says so
(`eye LED0 asked 120, held to its limit 112`).

| role | worn limits | command limits (as shipped) | basis |
|---|---|---|---|
| look | +-22 (`EYE_LOOK_MAX_DEG`) | **68 to 112** | HANDOFF 8. The oak build is checked clear to +-25 (`eye-back-split.md`: look +-25 x tilt +-30, nearest 0.13 mm; `yaw-rod-bolted.md` 0.11 mm; `eye_links_check.py` 0.68 mm), so 3 deg of margin. |
| tilt | +-28 (`EYE_TILT_MAX_DEG`) | **62 to 118** | HANDOFF 8. `yaw-rod-bolted.md`: the bolted rod over 62-118 x look +-25 is clear (0.11 mm); parts touch at 54 / 126. Aluminium yaw crank clear over +-36. |
| right lid | shut 42 (`EYE_LID_SHUT_DEG`) to 3 past open (`EYE_LID_PAST_OPEN_MAX_DEG`) | **48 (shut) to 93** | 42 of the 45-deg travel, so the lids do not squeeze and stall. The aluminium link meets the oak front's cavity about **8.9 deg** past open (0.35 mm at rest, 0.13 at 8); 3 past keeps about 6 deg. |
| left lid | the same | **87 to 132 (shut)** | The right lid mirrored about 90. Its link meets the oak front about **12 deg** past open. |

The lid shells never limit opening; the links do. **Unverified:** the tilt clearance is for the **bolted** rod, which
`yaw-rod-bolted.md` says has not been printed or fitted. The fitted printed v3 rod, in the same check over 62-118,
grazes the aluminium yaw crank (0.002 mm) and the oak back (0.066 mm). Gaze never moves tilt, but check on the bench.

**Command degrees are not shaft degrees.** 0-180 maps onto 500-2400 us, so 90 is 1450 us. Each horn was fitted "with
its servo at 90", at a pulse not recorded; if that was a servo tester's 1500 us, the firmware's 90 is about 5 deg off
the fitted rest. **Every clamp end moves with it**: until the centre is trimmed, look 68 could be 26.7 deg left (past
the +-25 checked) and the right lid's 48 could be 46.7 deg shut (past its 45 travel). Each centre is its own number,
and its limits move with it:

```cpp
constexpr int16_t EYE_CENTRE_DEG[4] = {90, 90, 90, 90};   // {look, tilt, right lid, left lid}
```

### Poses

Every pose is in worn degrees (`EyePose` in `actuators.h`) through the same clamp. Each moves the lids first and look
and tilt a frame later (at most two starts a frame, `EYE_MAX_SIMULTANEOUS_STARTS`), then the eye goes limp.

| pose | look | tilt | lids | used by |
|---|---|---|---|---|
| rest | 0 (ahead) | 0 | gaze-open | boot, after the wings; `eye centre`; `eye assemble` holds it |
| reveal | `EYE_REVEAL_LOOK_DEG` (0) | 0 | gaze-open | the reveal, after the wings and fans |
| look(x) | x times `EYE_LOOK_GAZE_DEG` (22), x from -1 to +1 | 0 | gaze-open | `eye look <x>`; the gaze hook |
| open | not moved | not moved | gaze-open | `eye open` |
| shut | not moved | not moved | shut, 42 | `eye shut` only |

**Gaze-open is rest (`EYE_LID_GAZE_OPEN_DEG = 0`, servos 90 / 90).** The lids must not cover much of the eye while it
looks sideways, and rest already covers none. A ray-cast of the iris (r 7.5) and pupil (r 3.2) against the printed lids
and the oak front as built:

- At rest over the whole +-22 range, the lids hide **0.00%** of iris and pupil, from the front and from 30 deg either
  side. The oak front hides nothing even at +-25.
- There is little room the other way. Straight on, the right lid may close 8 deg and the left 4 before the iris edge
  goes under; the pupil stays clear with each lid closed up to 12. The 0.00% from the side has **no margin**: a lid 2 /
  3 / 5 deg more closed than nominal hides 0.25 / 1.43 / 5.1% (right) or 1.15 / 2.65 / 6.5% (left) at +-22 from 30 deg
  off-axis. Deadband, the fit pulse and friction drag can all do that.
- At +-25 the iris would lose 0.61% (right lid) and 2.03% (left) seen 30 deg off. `EYE_LID_GAZE_OPEN_DEG` = 2 (servos
  92 / 88) clears that, absorbs a 2-3 deg centring error, and is inside the clamp. Keep it at 0 or above: the static
  check allows values down to shut, which would cover the iris.

**Shut** is 42 deg from rest: both lids hide 93.1% of the iris and 83.4% of the pupil straight on (full cover is 45).
Only `eye shut` uses it.

**The reveal looks straight ahead**, since nothing tells the eye where to look then. `EYE_REVEAL_LOOK_DEG` takes any
value within +-22 (the static check refuses more).

**Up/down is held centred.** With tilt held at 90, the yaw linkage tips the eye **3.0 deg down at full left** and at
most 0.53 deg up to the right (solved for the bolted rod). `EYE_LOOK_LEVEL_LEFT_DEG` tilts it back in proportion to
how far left it looks; **3** cancels the dip (tilt 87 at full left). It ships at 0: the dip is small, ball play blurs
it, and 0 moves one servo fewer. HANDOFF section 9's coupling numbers are from an older linkage; do not tune from them.

**The lids are powered while the eye turns.** They ride on the gimbal's stubs, so turning the eye drags them, about 1
to 2 deg, and with the servos holding always the harmless way (the lid the iris moves toward is dragged open). With
pulses off, a lid could be carried open into the oak front and jump on the next command. So every look moves the lids
too, first.

### The look API

```cpp
bool actuators_eye_look(float x, Phase phase);   // x from -1 (the wearer's left) to +1 (the wearer's right)
```

- `x` maps linearly onto +-`EYE_LOOK_GAZE_DEG`, rounded to whole degrees, through the look sign: as shipped -1 is
  servo 68, 0 is 90, +1 is 112. Past +-1 is held to +-1.
- Tilt stays centred (or levelled), both lids go to gaze-open in the same move.
- It obeys every move rule: wings and eye never together, two starts a frame, nothing in a measuring phase, the clamp.

**Which way.** The third eye copies the wearer's eyes. CH7 is LOR_R minus LOR_L and read **+540 uV looking right,
-507 uV looking left** (2026-12-02, "GAZE DETECTED" above), so positive CH7 is positive `x`. `tools/sim.py`'s
`gaze.x` (-1 to +1, positive right) can be passed straight in.

**Not wired.** The crown build never calls it: the gaze detector is not validated (`glance.py` 18/20 in sample, 12/19
frozen), and no phase streams CH7 while the eye may move (actuators run only in idle and the reveal, and the reading
stops the ADS stream before the reveal). Following gaze needs an idle-type state with the actuator rail up and the ADS
streaming, and a measurement of how much servo current on GND_MAIN disturbs CH7.

### Console

| command | what it does |
|---|---|
| `eye roles` | Each role's plug, U22 channel, J22 pin, centre, sign and limits; the look ends, lid angles, boot and reveal looks. |
| `eye <a> [<b> <c> <d>]` | Raw angles in **plug order**, `EYE_1` first. Only servos given an angle move, so to move `EYE_3` give `EYE_1` and `EYE_2` their current angles. Clamped to each plug's role limits. |
| `eye look <x>` | -1 (wearer's left) to +1. Lids gaze-open, up/down centred. **After the bench check.** |
| `eye centre` | The rest pose. `eye rest` and `eye center` work too. |
| `eye open` | Both lids to gaze-open; look and tilt not moved. |
| `eye shut` | Both lids shut; look and tilt not moved. **Only after bench check step 3.** |
| `eye assemble` | Sweeps the eye once end to end, then holds it at the rest pose (the angle the horns go on at). |
| `sweep eye` | All four eye servos end to end of their limits, for ever. **After the bench check.** |

All but `eye roles` need `act on`, and are refused while the wings move or are held, and in a measuring phase.
**Nothing in the firmware enforces "after the bench check"**: the console will run `eye shut`, `eye look` and the eye
sweeps before it, and with a wrong lid sign `eye shut` drives that lid 42 deg the open way. With the plug order
unverified, `sweep eye` and `eye assemble` can drive a lid up to 22 deg past open, well past its link contact.

### Bench check

At first power, with the eye assembled. Do it before any `eye look`, `eye shut`, `sweep eye`, `eye assemble` or
`tools/sweep.py` on the eye. Until it is done the plug order and the lid signs are guesses: a wrong plug puts a servo
under another role's limits, and a wrong lid sign turns "shut" into "open past the oak front". Boot and the reveal are
safe meanwhile (every servo at its centre, 90 as shipped).

The margins are small: the right lid's link touches about 9 deg past open, and the unrecorded fit pulse may already
put 90 about 5 deg off. So find the plug order and the signs **before** trimming anything, and nudge small.

1. Power the board on `bc_eye_debug`, open the console, `act on`, `eye centre`. **Only look.** The eye should face
   straight ahead and each lid sit at its open rest, edge clear of the iris. If anything is pressed against something,
   `oe off` and note which part; do not trim yet (a trim is indexed by role, and the role and direction are not known
   yet).
2. `eye roles`: check the table matches "Roles".
3. **Nudge one plug at a time** from 90 and write down what moves and which way. Watch from the front: the wearer's
   right is **your left**. Start with 2 deg (`eye 92`, `eye 90 92`, `eye 90 90 88`, `eye 90 90 90 92`) and stop at the
   first that heads somewhere it should not; only then the larger steps:

   | command | moves | expected, if as shipped | if not |
   |---|---|---|---|
   | `eye 95` | `EYE_1` | the **eye** turns toward the **wearer's right** (your left) | `EYE_SIGN[0]` to -1 |
   | `eye 90 95` | `EYE_2` | the **eye** tips **down** | `EYE_SIGN[1]` to +1 |
   | `eye 90 90 88`, then `eye 90 90 85` | `EYE_3` | the lid on the **wearer's right** starts to **close** | it opens at 88: stop (`eye centre`), `EYE_SIGN[2]` to -1 |
   | `eye 90 90 90 92`, then `eye 90 90 90 95` | `EYE_4` | the lid on the **wearer's left** starts to **close** | it opens at 92: stop, `EYE_SIGN[3]` to +1 |

   Back to `eye centre` after each. If a centre has been trimmed, use the centres in place of 90 for the other plugs.
   - **Something else moved** (say `eye 92` moved a lid): the plug order differs. Set `EYE_ROLE_PLUG` to `{plug of the
     look servo, plug of the tilt servo, plug of the right lid, plug of the left lid}`, build, flash, repeat. Until
     then each plug is clamped to the limits of the role it is assumed to have.
   - **One sign wrong:** expect all four. The lid signs must stay opposite; the consistent flip is `{-1, +1, -1, +1}`.
   - After any edit: build, host check, flash, `eye roles`, repeat this step.
4. **Now trim the centres**, with plug and sign known: find each servo's fitted rest with raw single-plug commands
   (eye looking straight ahead, each lid at its open rest), in steps of at most 2 deg, and write it into
   `EYE_CENTRE_DEG`.
5. Only now, in worn terms:
   - `eye look -1`: the eye turns to the **wearer's left** (your right), the whole iris in view, no lid touching it.
     `eye look 1` the same to the right; then `eye look -0.5`, `eye look 0.5`, `eye centre`.
   - `eye shut`: both lids close toward the middle and nearly meet (42 of 45 deg). Stop at once (`oe off`) if either
     heads the other way, hums or presses on something.
   - `eye open`: both back to rest.

### What to edit

All in `config.h`, in the eye block under the wings; each is one number, and the static checks refuse impossible
values. After an edit: host check, build, flash on the bench, `eye roles`.

| to change | edit |
|---|---|
| which plug a servo is on | `EYE_ROLE_PLUG` |
| a servo that turns the other way | its `EYE_SIGN` |
| where a servo's 90 really is | its `EYE_CENTRE_DEG` (its limits move with it) |
| how far gaze turns the eye | `EYE_LOOK_GAZE_DEG` (not above `EYE_LOOK_MAX_DEG`) |
| how open the lids stay while gazing | `EYE_LID_GAZE_OPEN_DEG` (0 = rest; 2 = clear to +-25 from the side) |
| where the reveal looks | `EYE_REVEAL_LOOK_DEG` (0 = ahead) |
| cancel the dip looking left | `EYE_LOOK_LEVEL_LEFT_DEG` (3) |

**Host check:** `test/host/eye_check.cpp` (`make eye_check && ./eye_check`, part of `make check`) runs the shipped
`actuators.cpp` and `config.h` against a recorded PCA9685: the role table, opposite lid signs, every limit inside the
geometry's envelope (look 25, tilt 35, lid 8 past open, 45 shut), `look(x)` from -1.2 to 1.2, the poses, the clamp on
every path, and the wing/eye interlocks and phase refusals. Not checked: anything on the real eye. The coverage
figures are a ray-cast on the v66 lid meshes and the oak front as built (`hardware/cad/master/ref/`), views turned
about the vertical axis only, a 2-deg lid grid (good to about 1 deg); the link contact angles come from a 2-deg
sweep.
