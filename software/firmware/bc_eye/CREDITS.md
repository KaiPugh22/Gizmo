# Credit, and where each piece came from

Three kinds of thing are listed here, and they are different kinds of thing:

1. **Libraries this firmware links against.** Not in this tree. PlatformIO fetches them
   into the build cache from the `lib_deps` in `platformio.ini`.
2. **Code in this tree that is someone else's work.** One library, and it carries their
   licence.
3. **Code in this tree that is ours, implementing a published definition.** Written from a
   data sheet, a paper or a reference implementation's specification rather than copied
   from it - but the definition is still someone's, and the point of naming it is that the
   code can be checked against it.

Then [section 5](#5-use-of-ai-tools) says where AI tools were used and how, as the module's
AI policy requires.

Paths that start `software/`, `hardware/`, `graphics/` or `data/` are in the team's full
repository, not in this folder.

Everything under `lib/` is in PlatformIO's *private* library folder, which by convention
holds the project's own libraries. Six of the seven are ours. The exception is in group 2.

---

## 1. Libraries linked from `lib_deps`, fetched to the build cache

| Package | Version | Author | Licence |
| --- | --- | --- | --- |
| [GxEPD2](https://github.com/ZinggJM/GxEPD2) | 1.6.2 | Jean-Marc Zingg | GPL-3.0 |
| [Adafruit GFX Library](https://github.com/adafruit/Adafruit-GFX-Library) | 1.11.11 | Adafruit Industries | BSD 3-clause |
| Adafruit BusIO | 1.17.4 | Adafruit Industries | MIT |
| [Adafruit LSM6DS](https://github.com/adafruit/Adafruit_LSM6DS) | 4.7.4 | Adafruit Industries | BSD 3-clause |
| [Adafruit PWM Servo Driver Library](https://github.com/adafruit/Adafruit-PWM-Servo-Driver-Library) | 3.0.3 | Adafruit Industries | BSD 3-clause |
| Adafruit Unified Sensor | 1.2.0 | Adafruit Industries | Apache-2.0 |
| PlatformIO `nordicnrf52` platform | 11.1.0 | PlatformIO Labs | Apache-2.0 |
| Adafruit nRF52 Arduino core (`framework-arduinoadafruitnrf52`), including `HardwarePWM` used by `lib/pin_servo` | 1.7.0 | Arduino LLC, Sandeep Mistry, Adafruit Industries | LGPL-2.1-or-later |
| CMSIS (`framework-cmsis`) | 5.7.0 | Arm Limited | Apache-2.0 |
| CMSIS-DSP, linked from the prebuilt `libarm_cortexM4lf_math.a` in that package | 5.7.0 | Arm Limited | Apache-2.0 |

The last four arrived on 2026-11-20, when four hand-written drivers were checked against
what exists upstream and two of them were replaced.
[Upstream libraries](#upstream-libraries-what-was-swapped-in-and-why), below, is the
record: what swapped, what stayed, what it cost, and how to back each one out.

GxEPD2 being GPL-3.0 is worth knowing before this firmware is ever distributed as a
binary: the panel class in group 2 is a derivative of it, and the image links against it.
Nothing about that is a problem for a one-off crown; it is a problem the day a built
`.uf2` is handed to someone else without the source.

---

## 2. Code in this tree that is someone else's

### `lib/GxEPD2_290c_FPC7519`

**Jean-Marc Zingg**, from [GxEPD2](https://github.com/ZinggJM/GxEPD2), **GPL-3.0**.

It is GxEPD2's own `GxEPD2_213c_GDEY0213F51` class - the four-colour JD79661 family -
with the panel resized from 128 x 250 to 128 x 296 for the DIYMORE FPC-7519 module, and
otherwise his code. Upstream's own 2.9 inch four-colour class, `GxEPD2_290c_GDEY029F51H`,
is a *different panel*: 168 x 384 on a JD79667. So there is no upstream class for this
module, which is why a local one exists, and the right base for it was the 213c.

The file headers carry his authorship, the Good Display demo example they are based on,
and the panel and controller links; `library.json` now carries the licence and says it is
derived rather than ours.

---

## 3. Ours, implementing someone else's definition

### Algorithms

| Where | What | Source |
| --- | --- | --- |
| `lib/crown_dsp/src/dsp_rng.*` | PCG32 (PCG-XSH-RR, 64-bit state) | **Melissa E. O'Neill**, [pcg-random.org](https://www.pcg-random.org/), Apache-2.0. The multiplier, the xorshift-high and the rotate are the `pcg32_random_r` definition. |
| `lib/crown_dsp/src/dsp_rng.*` | FNV-1a, 64-bit | **Glenn Fowler, Landon Curt Noll, Kiem-Phong Vo**, public domain. Both constants as published; checked against the standard test vectors, see the note below. |
| `lib/crown_dsp/src/dsp_filters.*` | `sosfiltfilt`, odd extension | **SciPy**, BSD 3-clause. `scipy.signal._arraytools.odd_ext` and the padding length, matched behaviour for behaviour. The biquad sections themselves are CMSIS-DSP's `arm_biquad_cascade_df2T_f32` (section 4). |
| `lib/crown_dsp/src/dsp_peaks.*` | `_local_maxima_1d`, `_select_by_peak_distance` | **SciPy**, BSD 3-clause. The two pieces of `scipy.signal.find_peaks` the blink detector uses. |
| `lib/crown_dsp/src/dsp_spectrum.*` | Welch PSD, periodic Hann, band integration | **SciPy / NumPy**, BSD 3-clause. `scipy.signal.welch`, `get_window("hann", n)` in its periodic form, `numpy.trapezoid`. |
| `lib/crown_dsp/src/dsp_math.*`, `dsp_blinks.cpp`, `dsp_cards.cpp` | median, percentile with linear interpolation, MAD, `argmax`, `searchsorted` | **NumPy**, BSD 3-clause. Tie-breaking and interpolation follow NumPy's, deliberately, because `tools/check_dsp.py` diffs this code against the laptop pipeline that uses them. |

No SciPy or NumPy source is in this tree. What is matched is their *behaviour*, because
the only test this code has until the board is in hand is `tools/check_dsp.py`, which
diffs it against the Python pipeline (`software/crown`) running on the real SciPy over the
recordings.

#### The FNV-1a offset basis in `dsp_rng.cpp`

Fixed on 2026-11-20. The multiplier was always FNV's 64-bit prime, `1099511628211`
(`0x100000001b3`), but the offset basis read `1469598103934665603` where FNV-1a's is
`14695981039346656037` (`0xcbf29ce484222325`) - a digit short. It hashed perfectly well,
and the card draw worked exactly as described, but it was not the algorithm it was named
after and would not have agreed with any other implementation.

`dsp::fnv1a64()` now returns the published vectors:

| input | FNV-1a 64 | ours |
| --- | --- | --- |
| `""` | `0xcbf29ce484222325` | `0xcbf29ce484222325` |
| `"a"` | `0xaf63dc4c8601ec8c` | `0xaf63dc4c8601ec8c` |
| `"foobar"` | `0x85944171f73967e8` | `0x85944171f73967e8` |

Correcting it changed which card a given reading draws, which is why it was worth doing
before a board exists rather than after. Nothing cross-checks the draw: the seed never
leaves the board, `tools/check_dsp.py` diffs the suit scores and not the card, and
`dsp_rng.h` says outright that the board and the laptop draw different cards for the same
numbers by design.

On `data/recordings/20260924-190528-demo` at 256 SPS, before and after:

| | before | after |
| --- | --- | --- |
| suit scores, dB (cups, swords, pentacles, wands) | 0.709, -0.311, -0.652, 0 | **identical** |
| margin, dB | 0.709 | **identical** |
| card | deck index 42 | deck index 26 - Five of Cups, reversed |
| `draw_probability` | 0.149 | 0.534 |

The scores and the margin are the measurement and do not move. The card moves because the
suit is *sampled* from a softmax over those scores, seeded from them. `draw_probability`
moves with it, because it reports the softmax share of whichever suit was drawn - 0.534 is
cups', the top-scoring suit; 0.149 belonged to a lower one. It is not a seed-independent
quantity, and `dsp_rng.h`'s list of what matches between board and laptop used to imply it
was.

### Data sheets and vendor documents the drivers follow

| Driver | Part | Document |
| --- | --- | --- |
| `lib/ads1299` | TI ADS1299 | SBAS499C. The start-up order, tSDECODE, tSETTLE, the VCAP1 threshold in 11.1 and the register map. |
| `src/mechanism/pca9685.*` | NXP PCA9685 | The PCA9685 data sheet, for what stayed ours after the swap to Adafruit's driver: the general-call software reset, the nine-clock bus clear, and the LEDn full-off bit the read-back checks. |
| `src/sensors/imu.*` | ST LSM6DS3TR-C | DS11336, for what stayed ours after the swap to Adafruit's driver: the 0.061 mg and 8.75 mdps per count scale factors, and the full scales they belong to. |
| `lib/crown_epd`, `lib/GxEPD2_290c_FPC7519` | Good Display GDEY0213F51, JD79661 | The panel specification and Good Display's demo example, through GxEPD2. |
| `src/power/power.cpp` | TI TPS22918 | The CT-to-ramp-time table, for `VACT_RAMP_MS`. |
| `variants/`, `src/display/card_display.h` | Nordic nRF52840 | The product specification, the errata (198, which keeps the panel off SPIM3), and UICR NFCPINS and PSELRESET. |

OpenBCI is named twice in the code - in `ads1299.h` and `config.h` - and both times as
something *not* followed: their `delay(50)` before the ADS1299 reset, and their electrode
sign convention. No OpenBCI code is here.

### The laptop pipeline

`lib/crown_dsp` is a port of the team's Python pipeline, `software/crown/processing` and
`software/crown/state` in the full repository, and `tools/check_dsp.py` is what holds the
two to each other.

---

## 4. Written here, when something upstream exists

Asked the other way round: what in this tree could be a dependency instead? All five were
checked on 2026-11-20, two were replaced, and [Upstream libraries](#upstream-libraries-what-was-swapped-in-and-why) has the detail,
the measured cost and the back-out for each.

| Ours | Upstream | Outcome |
| --- | --- | --- |
| `lib/pca9685` (removed) | `Adafruit_PWMServoDriver` 3.0.3 | **Swapped.** The register work is theirs now. Three things stayed, because that library has none of them and netlist §3 needs all three: the nine-clock bus clear, the general-call software reset, and writing every channel full-off and reading it back before OE is released. Cost: the I2C error code is no longer available, only pass or fail. |
| `lib/lsm6ds3` (removed) | `Adafruit_LSM6DS` 4.7.4 | **Swapped.** `begin_I2C()` does the WHO_AM_I check, the reset and the block-data-update bit. The board's configuration, the data sheet's scale factors and the INT1 pin stayed ours - and `readAcceleration()`/`readGyroscope()` are avoided deliberately: they ignore the configured range and would read 2x and 8x high. |
| `lib/crown_dsp/src/dsp_fft.*`, the `sosfilt` loop in `dsp_filters.cpp`, the quickselect in `dsp_math.cpp` | CMSIS-DSP `arm_rfft_fast_f32` and `arm_biquad_cascade_df2T_f32` (Arm, Apache-2.0, prebuilt in `framework-cmsis`); `std::nth_element` | **Swapped, 2026-12-14.** The hand-written FFT and filter loop are gone and CMSIS-DSP is used on the board *and* on the host (`test/host/Makefile` compiles the same CMSIS source), so `tools/check_dsp.py` now checks the maths the board actually runs: 17/17 recordings at 256 Hz, and the same 15/17 at 250 Hz as before the swap. The median uses the C++ standard library. Cost: about 124 kB of flash, because the prebuilt table object carries every FFT size from 32 to 4096. |
| `lib/ads1299` | nothing | **Unchanged.** The only registry hit is OpenBCI's PIC32 application firmware; the rest are an ESP-IDF component, a SourceForge Due sketch and a Due shield's firmware. None is an nRF52 Arduino library, and none waits for VCAP1. |
| `lib/GxEPD2_290c_FPC7519` | GxEPD2's own four-colour classes | **Unchanged.** Checked against current master (1.6.9), not the pinned 1.6.2: there is still no 128x296 four-colour class. The 2.9 inch one is a 168x384 panel on a different controller. |

One duplication that is not a dependency question:
`lib/GxEPD2_290c_FPC7519/src/GxEPD2_290c_FPC7519.cpp` is byte-identical to
`software/firmware/crown_test/src/GxEPD2_290c_FPC7519.cpp` (the ESP32 breadboard rig, in
the full repository), 971 lines twice. That is on purpose - the two
boards drive the panel with the same code and the same GxEPD2 version, which is why the
bench result transfers - but it is still one file in two places, and if one is ever patched
the other has to be.

---

## 5. Use of AI tools

The module's AI policy (handbook section 11) allows AI tools for code, if their use is fully
credited: **which tools, used where and how, with what prompting strategy**. This section
does that for the firmware. No AI was used for the portfolio or video text, or for CAD.

### Tools

| Tool | Model | When |
| --- | --- | --- |
| Claude Code (Anthropic's coding agent) | Claude Opus 5 | Development, up to 2026-12-13. Commits it helped with carry a `Co-Authored-By: Claude Opus 5` line. |
| Claude Code | Claude Opus 5.5 | The 2026-12-14 tidy for submission, on the `tidy-firmware` branch. Those commits carry `Co-Authored-By: Claude Opus 5.5`. |

### Where, and how

<!-- TEAM: check this table against what you remember, and change anything that is wrong. -->

| Area | What the AI did | What the team did |
| --- | --- | --- |
| Overall design: the reading (baseline, then eyes closed), the card mapping, the mechanism, the board | Discussed options when asked | Came up with the idea, chose the sensing and the actuation, designed the PCB and the mechanism |
| `src/`, `lib/` (drivers, state machine, power rules, signal processing) | Wrote most of the code from the team's descriptions, data sheets and the board's netlist | Gave the requirements and the hardware facts, ran it on the bench, reported what went wrong, and decided on fixes |
| `lib/crown_dsp` | Ported the team's Python pipeline (`software/crown`) to C++, and wrote `tools/check_dsp.py` to compare the two | Wrote or directed the Python pipeline; chose the features and the thresholds from recorded EEG |
| `tools/`, `test/host/` | Wrote the laptop scripts and the host checks | Used them on the bench |
| The 2026-12-14 tidy | Restructured `src/` into folders, merged two state machines into one, swapped hand-written code for libraries (CMSIS-DSP, `std::nth_element`, Adafruit drivers), renamed variables, removed bench-only commands, and added purpose/inputs/outputs comments | Set the goals, made every design choice, read every file, wrote their own comments in `main.cpp`, and asked for changes line by line |
| `README.md`, `REFERENCE.md`, `CREDITS.md` | Drafted them | Checked them |

### Prompting strategy

<!-- TEAM: describe how you prompted during development (before 2026-12-14). -->

**During development:** *(to be written by the team: how requests were phrased, what context
was given, such as data sheets, the netlist and bench logs, and how results were checked on
the hardware.)*

**For the 2026-12-14 tidy**, the prompts followed the same pattern each time:

1. **Understand before changing.** The first prompts asked the AI to explain the project,
   and then `main.cpp` and how it connects to the other files, before any change was made.
2. **Give the brief and the limits.** The goals came from the handbook's code criteria:
   show the thought process, remove micro-optimisations, use tested libraries where they
   exist, keep it modular, and give every function a purpose/inputs/outputs comment. The
   limits were:
   * work on a branch, and don't push
   * keep the safety-critical power sequencing
   * nothing may be tied to one machine
3. **Plan, then ask.** The AI proposed a list of changes and asked questions where there
   was a real choice. The team chose, for example: one state machine instead of two, the
   worn build starting readings by itself, and a separate debug build for the console.
4. **Prove behaviour is unchanged.** Every change was checked:
   * both builds compiled
   * the host checks passed
   * a simulation of the board, kept out of the submission, ran the same set of scenarios
     before and after. Each scenario's record of pin, servo and EEG-chip events had to be
     identical. The one intended difference was a brownout fix.
5. **Review line by line.** The team read the code and asked about specific lines, then
   asked for explanations of the parts they did not follow and directed the changes.

   Examples, as typed:
   * *"line 208 why isn't this in config? Can i get rid of the 210 pointer?"*
   * *"line 240 is it really needed to be int32_t or can it just be bool?"*
   * *"can you tell me what's going on with 'power_tick and the other power rail things, i
     don't understand what's so important with them and what they actually do'"*

   The comments in `main.cpp` were then rewritten by hand. The AI was asked only to
   correct their facts, in as few words as possible, keeping the writer's wording.

The team is accountable for all of this code, whatever wrote it.

---

## Upstream libraries: what was swapped in and why

On 2026-11-20 the hand-written drivers were checked against what exists upstream. Since then the PCA9685 and the IMU
are driven by Adafruit's libraries directly (`lib/pca9685` and `lib/lsm6ds3` are gone), the wing fans use the core's
`HardwarePWM`, and `lib/crown_dsp`'s FFT and filter sections are CMSIS-DSP. The ADS1299 and the panel class stay ours,
because nothing upstream fits.

| Part | Is now |
| --- | --- |
| PCA9685 | **Adafruit_PWMServoDriver 3.0.3**, used directly from the firmware's own driver code; three boot-safety steps stay ours |
| servos on nRF pins (the wing fans, 2026-12-14) | **the core's `HardwarePWM`** (`lib/pin_servo`), one module per servo; not its `Servo` library |
| LSM6DS3TR-C | **Adafruit_LSM6DS 4.7.4**, used directly; the units stay ours |
| FFT and filter sections | **CMSIS-DSP** `arm_rfft_fast_f32` and `arm_biquad_cascade_df2T_f32`, on the board and the host |
| ADS1299 | **ours**, from SBAS499C: nothing exists to swap to |
| 2.9" four-colour panel | **GxEPD2's 213c class, resized**: upstream has no 128x296 four-colour class |

Measured when CMSIS-DSP came in (2026-11-20): flash rose by about 130 kB, nearly all of it CMSIS-DSP, to a third of the
815 kB available; RAM by 1.2 kB. RAM is the number to watch: it was already above 80%, and the BLE stack has to come
out of what is left.

### PCA9685

`Adafruit_PWMServoDriver` does the register work: `setPWMFreq()` (which sleeps the oscillator before writing the
prescaler, as the part requires), `setPWM()`, `getPWM()`, `setOutputMode()`. Three things live in the firmware's own
PCA9685 code, because the library has none of them and netlist §3 asks for all three:

1. **The nine-clock bus clear**, raw pin bashing for an I2C slave holding SDA low mid-byte. It has to run before
   `Wire.begin()`.
2. **The general-call software reset**: byte `0x06` to address `0x00`, which resets every PCA9685 on the bus.
   Adafruit's `reset()` is the MODE1 RESTART bit, a different thing.
3. **The full-off read-back.** Every channel is written full-off and read back before OE is released, because a write
   that silently failed there means a servo twitching the moment the outputs go live. `getPWM(ch, true)` returns the
   whole OFF register including the full-off bit.

The per-channel phase shift (`on = channel * 311 % 4096`, so sixteen pulses do not rise together) is policy and stays
ours. **What got worse:** Adafruit goes through Adafruit_BusIO, which reports pass or fail but not Wire's
`endTransmission()` code, so an I2C failure is logged without its error number. `begin()` also sets 1000 Hz before the
firmware sets 50 Hz (the prescaler is written twice at boot) and allocates an `Adafruit_I2CDevice` once.

### LSM6DS3TR-C

`Adafruit_LSM6DS3TRC::begin_I2C()` checks WHO_AM_I, resets the part and sets block data update. The configuration is
this board's: 52 Hz on both, +/-2 g, +/-250 dps (the part's +/-245), accelerometer data-ready on INT1. The INT1 pin
stays ours: `pinMode()` first, because whoever configures the pin last wins.

**Do not use `readAcceleration()` or `readGyroscope()`.** They are the library's Arduino-compatibility shim and
hard-code the scale for +/-4 g and +/-2000 dps whatever range is configured: at our ranges acceleration would read 2x
and rotation 8x too large, and 8x on the rotation gate is the difference between rejecting a head turn and rejecting
every blink. The firmware calls `getEvent()`, which honours the configured range, takes the raw counts from
`rawAccX` / `rawGyroX`, and applies the data sheet's scale factors itself: one 14-byte transfer, exact counts.

### CMSIS-DSP in `lib/crown_dsp`

The FFT behind the Welch PSD is `arm_rfft_fast_f32` and the filter sections are `arm_biquad_cascade_df2T_f32`. The
board links the prebuilt `libarm_cortexM4lf_math.a` from `framework-cmsis` (the flags are in `platformio.ini`), so
there is nothing to fetch or compile. `test/host/Makefile` compiles the same CMSIS sources, so `tools/check_dsp.py`
diffs the maths the board actually runs against the laptop pipeline.

Flash is the sore point: about 124 kB, because the prebuilt table object carries twiddle and bit-reversal tables for
every transform size from 32 to 4096, and the linker cannot take half an object. Compiling the few CMSIS sources
directly with `ARM_DSP_CONFIG_TABLES` and only the 64, 128 and 256 tables would cut most of it; not done, because
flash is not short and the prebuilt library needs no build plumbing.

### ADS1299: nothing to swap to

Searched: the PlatformIO registry, the Arduino library list, GitHub and Espressif's component registry.

- **`openbci/OpenBCI_32bit_Library`**, the only PlatformIO hit, is the Cyton's application firmware for a
  PIC32MX250F128B, not a driver, and its start-up is what `lib/ads1299` documents not doing: `delay(50)` before the
  reset, where the data sheet wants VCAP1 above 1.1 V, which with the crown's 100 uF is seconds.
- **`carlos-lorenzo/ads1299`** is an ESP-IDF component, built on ESP-IDF's SPI master.
- **OpenBCI's `ADS1299.zip`** on SourceForge is an unmaintained Arduino Due sketch library.
- **HackEEG** is an Arduino Due shield's firmware with a Python client.

None is an Arduino library for an nRF52, and none does what `lib/ads1299` exists to do: wait for VCAP1, keep a
tSDECODE gap after every register byte, and read back every register it writes.

### The e-ink panel: no upstream class

Checked against GxEPD2 master 1.6.9, seven releases past the pinned 1.6.2, by listing `src/epd4c`. Its four-colour
classes are 154c_GDEM0154F51H, 213c_GDEY0213F51, 266c_GDEY0266F51H, 290c_GDEY029F51H, 300c, 350c_GDEM035F51,
397c_GDEM0397F81, 420c_GDEY0420F51, 437c, 579c_GDEY0579F51, 750c_GDEM075F52 and 1160c_GDEY116F51. The 2.9 inch one,
`GxEPD2_290c_GDEY029F51H`, is a 168x384 panel on a JD79667, so the resized 213c remains the right base for a 128x296
JD79661-family panel. An Arduino forum thread from February 2025 reached the same conclusion. Worth revisiting if
GxEPD2 adds `GxEPD2_290c_GDEY029F51` without the `H`.

### Servos on nRF pins: `HardwarePWM`, not `Servo` (2026-12-14)

The wing fans are on `P0.02` / `P0.03` (J18 pins 9 and 10). `lib/pin_servo` is a thin layer over the Adafruit nRF52
core's `HardwarePWM`: one PWM module per fan, the /16 prescaler and a top of 20000, so 50 Hz in 1 us steps (U22 has
4.9 us).

**Why not the core's `Servo` library.** It was the first version, and the 2026-12-14 review found it unsafe for two
servos at once. `Servo::attach()` puts every servo on one module, and `HardwarePWM::addPin()` / `removePin()` on a
running module disable it, zero that channel's word (a constant high), and restart it. Each fan stage starts the two
fans 30 ms apart, so it would have held the second fan's signal high for up to a frame (an over-long pulse, past its
end into the cam slot's hard stop) and cut the first fan's pulse short. So each fan has its own module, its pin goes
on in `begin()` while that module is still disabled, and it never comes off.

Also ours: **the angle map**, 500..2400 us (`SERVO_MIN_US` / `SERVO_MAX_US`), the same as U22's, so an angle is the same
pulse on either driver; and **the off state**. Limp after a move writes a word of 0 (low from the next period, so the
last pulse is never cut short) and leaves the module running. The hard kill, a brownout reinit and a dead rail disable
the module at once and the pin falls back to its GPIO latch, which is low: a high pin into a servo whose rail is down
feeds it through its signal wire.
