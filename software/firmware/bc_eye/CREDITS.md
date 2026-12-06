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
| Adafruit Unified Sensor | 1.1.15 | Adafruit Industries | Apache-2.0 |
| Adafruit nRF52 Arduino core (`framework-arduinoadafruitnrf52`) | 1.7.0 | Arduino LLC, Sandeep Mistry, Adafruit Industries | LGPL-2.1-or-later |
| CMSIS (`framework-cmsis`) | 5.7.0 | Arm Limited | Apache-2.0 |
| CMSIS-DSP, linked from the prebuilt `libarm_cortexM4lf_math.a` in that package | 5.7.0 | Arm Limited | Apache-2.0 |

The last four arrived on 2026-11-20, when four hand-written drivers were checked against
what exists upstream and two of them were replaced. `docs/upstream-libraries.md` is the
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
| `lib/crown_dsp/src/dsp_fft.*` | Radix-2 decimation-in-time FFT | Cooley and Tukey, 1965. Textbook iterative form with a shared twiddle table. Still the host path and the fallback; the board now uses CMSIS-DSP's `arm_rfft_fast_f32` instead, with our own unpacking of its packed output. |
| `lib/crown_dsp/src/dsp_filters.*` | `sosfilt`, `sosfiltfilt`, odd extension | **SciPy**, BSD 3-clause. Direct form II transposed, and `scipy.signal._arraytools.odd_ext`, matched behaviour for behaviour including the padding length. |
| `lib/crown_dsp/src/dsp_peaks.*` | `_local_maxima_1d`, `_select_by_peak_distance` | **SciPy**, BSD 3-clause. The two pieces of `scipy.signal.find_peaks` the blink detector uses. |
| `lib/crown_dsp/src/dsp_spectrum.*` | Welch PSD, periodic Hann, band integration | **SciPy / NumPy**, BSD 3-clause. `scipy.signal.welch`, `get_window("hann", n)` in its periodic form, `numpy.trapezoid`. |
| `lib/crown_dsp/src/dsp_math.*`, `dsp_blinks.cpp`, `dsp_cards.cpp` | median, percentile with linear interpolation, MAD, `argmax`, `searchsorted` | **NumPy**, BSD 3-clause. Tie-breaking and interpolation follow NumPy's, deliberately, because `software/utilities/check_dsp.py` diffs this code against the laptop pipeline that uses them. |

No SciPy or NumPy source is in this tree. What is matched is their *behaviour*, because
the only test this code has until the board is in hand is `software/utilities/check_dsp.py`, which
diffs it against `../../crown` running on the real SciPy over the recordings.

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
leaves the board, `software/utilities/check_dsp.py` diffs the suit scores and not the card, and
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
| `lib/pca9685` | NXP PCA9685 | The PCA9685 data sheet, for what stayed ours after the swap to Adafruit's driver: the general-call software reset, the nine-clock bus clear, and the LEDn full-off bit the read-back checks. |
| `lib/lsm6ds3` | ST LSM6DS3TR-C | DS11336, for what stayed ours after the swap to Adafruit's driver: the 0.061 mg and 8.75 mdps per count scale factors, and the full scales they belong to. |
| `lib/crown_epd`, `lib/GxEPD2_290c_FPC7519` | Good Display GDEY0213F51, JD79661 | The panel specification and Good Display's demo example, through GxEPD2. |
| `src/power.cpp` | TI TPS22918 | The CT-to-ramp-time table, for `VACT_RAMP_MS`. |
| `src/board_drivers.*`, `variants/` | Nordic nRF52840 | The product specification, the errata (198, which keeps the panel off SPIM3), and UICR NFCPINS and PSELRESET. |

OpenBCI is named twice in the code - in `ads1299.h` and `config.h` - and both times as
something *not* followed: their `delay(50)` before the ADS1299 reset, and their electrode
sign convention. No OpenBCI code is here.

### The laptop pipeline

`lib/crown_dsp` is a port of `../../crown/processing` and `../../crown/state`, which are
ours, and `software/utilities/check_dsp.py` is what holds the two to each other.

---

## 4. Written here, when something upstream exists

Asked the other way round: what in this tree could be a dependency instead? All five were
checked on 2026-11-20, two were replaced, and `docs/upstream-libraries.md` has the detail,
the measured cost and the back-out for each.

| Ours | Upstream | Outcome |
| --- | --- | --- |
| `lib/pca9685` | `Adafruit_PWMServoDriver` 3.0.3 | **Swapped.** The register work is theirs now. Three things stayed, because that library has none of them and netlist §3 needs all three: the nine-clock bus clear, the general-call software reset, and writing every channel full-off and reading it back before OE is released. Cost: the I2C error code is no longer available, only pass or fail. |
| `lib/lsm6ds3` | `Adafruit_LSM6DS` 4.7.4 | **Swapped.** `begin_I2C()` does the WHO_AM_I check, the reset and the block-data-update bit. The board's configuration, the data sheet's scale factors and the INT1 pin stayed ours - and `readAcceleration()`/`readGyroscope()` are avoided deliberately: they ignore the configured range and would read 2x and 8x high. |
| `lib/crown_dsp/src/dsp_fft.*` | CMSIS-DSP `arm_rfft_fast_f32`, prebuilt in `framework-cmsis` | **Swapped on the board, behind `-DCROWN_DSP_CMSIS`.** The host still builds the portable transform, so the SciPy diff no longer covers the board's FFT. `test/host/fft_check.cpp` covers the part that is ours - unpacking CMSIS's packed output - exactly, at all three sizes the pipeline uses. Cost: about 124 kB of flash, because the prebuilt table object carries every size from 32 to 4096. |
| `lib/ads1299` | nothing | **Unchanged.** The only registry hit is OpenBCI's PIC32 application firmware; the rest are an ESP-IDF component, a SourceForge Due sketch and a Due shield's firmware. None is an nRF52 Arduino library, and none waits for VCAP1. |
| `lib/GxEPD2_290c_FPC7519` | GxEPD2's own four-colour classes | **Unchanged.** Checked against current master (1.6.9), not the pinned 1.6.2: there is still no 128x296 four-colour class. The 2.9 inch one is a 168x384 panel on a different controller. |

One duplication that is not a dependency question:
`lib/GxEPD2_290c_FPC7519/src/GxEPD2_290c_FPC7519.cpp` is byte-identical to
`../crown_test/src/GxEPD2_290c_FPC7519.cpp`, 971 lines twice. That is on purpose - the two
boards drive the panel with the same code and the same GxEPD2 version, which is why the
bench result transfers - but it is still one file in two places, and if one is ever patched
the other has to be.
