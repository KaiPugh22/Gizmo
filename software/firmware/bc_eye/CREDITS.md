# Credits & References

## Libraries
1. J.-M. Zingg, *GxEPD2*, v1.6.2, GPL-3.0. https://github.com/ZinggJM/GxEPD2
2. Adafruit Industries, *Adafruit GFX Library*, v1.11.11, BSD-3-Clause. https://github.com/adafruit/Adafruit-GFX-Library
3. Adafruit Industries, *Adafruit LSM6DS*, v4.7.4, BSD-3-Clause. https://github.com/adafruit/Adafruit_LSM6DS
4. Adafruit Industries, *Adafruit PWM Servo Driver Library*, v3.0.3, BSD-3-Clause. https://github.com/adafruit/Adafruit-PWM-Servo-Driver-Library
5. Adafruit Industries, *Adafruit BusIO*, v1.17.4, MIT. https://github.com/adafruit/Adafruit_BusIO
6. Adafruit Industries, *Adafruit Unified Sensor*, v1.2.0, Apache-2.0. https://github.com/adafruit/Adafruit_Sensor
7. Adafruit Industries, *Adafruit nRF52 Arduino core*, v1.7.0, LGPL-2.1, including its `HardwarePWM`, used by `lib/pin_servo`. https://github.com/adafruit/Adafruit_nRF52_Arduino
8. Arm Limited, *CMSIS and CMSIS-DSP*, v5.7.0, Apache-2.0. Provides the FFT and filter sections in `lib/crown_dsp`. https://github.com/ARM-software/CMSIS_5
9. PlatformIO Labs, *nordicnrf52 platform*, v11.1.0, Apache-2.0. https://github.com/platformio/platform-nordicnrf52

## Code from somewhere else

10. `lib/GxEPD2_290c_FPC7519` is J.-M. Zingg's `GxEPD2_213c_GDEY0213F51` class from GxEPD2 [1],
    which is based on Good Display's demo code. GPL-3.0. The only change in our code is the panel size, from
    128 x 250 to 128 x 296, to fit our 2.9" panel variant

## Algorithms written from someone other published algorithms

11. M. E. O'Neill, *PCG32* random number generator, in `lib/crown_dsp/src/dsp_rng.*`. https://www.pcg-random.org
12. G. Fowler, L. C. Noll, K.-P. Vo, *FNV-1a* 64-bit hash, in `dsp_rng.*`. http://www.isthe.com/chongo/tech/comp/fnv/
13. SciPy, `sosfiltfilt` padding, `find_peaks` and `welch`, matched in `dsp_filters.*`, `dsp_peaks.*` and `dsp_spectrum.*`. BSD-3-Clause. https://scipy.org
14. NumPy, median, percentile, `argmax` and `searchsorted`, matched in `dsp_math.*`. BSD-3-Clause. https://numpy.org

## AI use

Credited as the module's AI policy asks: which tools, used where and how, and with what
prompting strategy. No AI was used for the portfolio or video text.

**Tools:** Claude Code (Anthropic's coding agent).
* **Claude Opus 5:** development, up to 2026-12-13. It co-authored 14 of the 16 commits
  before the tidy.
* **Claude Opus 5.5:** the tidy for submission, on 2026-12-14, on the `tidy-firmware` branch.

Commits Claude made carry a `Co-Authored-By: Claude` line. Work done with Claude between
commits doesn't show in git, so the descriptions below cover it.

### Development (Claude Opus 5)

<!-- DEVELOPER: confirm or correct. This is reconstructed from what the repository records. -->

**Where:** Claude Code wrote much of the firmware from our descriptions, the data sheets
and the board's netlist. That covers:
* `src/` and the drivers in `lib/`
* the laptop tools in `tools/`
* the host checks in `test/`

It also ported our Python signal processing to C++ (`lib/crown_dsp`). We came up with the
idea, designed the board and the mechanism, tested everything on the hardware, and decided
what to keep.

**How we prompted:**
* **The hardware as context.** Claude was given the netlist and the pin allocation, and the
  pin map is generated from the allocation (`tools/gen_pins.py`), not typed by hand. This
  means the code can't drift from the PCB.
* **A working reference first.** The reading was prototyped in Python on a laptop, against
  a Muse headset and recorded EEG. Only then was it ported to the board.
  `tools/check_dsp.py` compares the C++ output with the Python one on every recording.
* **Real bench evidence.** Console output, captures and measurements from the board went
  back into the prompt, and the fixes came from those. Earlier versions of the README kept
  a dated log of what each bench session found.

### The tidy for submission (Claude Opus 5.5)

**Where:** Claude:
* moved `src/` into folders, one per part
* merged two state machines into one
* swapped hand-written code for libraries (CMSIS-DSP, `std::nth_element`, Adafruit drivers)
* split the console into three files
* renamed variables to say what they hold
* added purpose/inputs/outputs comments
* drafted the README and this file

The comments in `main.cpp` were rewritten by hand.

**How it was prompted:**
1. **The brief before any code.** The module handbook went in first, with the goals taken
   from its code criteria:
   * show the thought process
   * no micro-optimisations
   * use tested libraries
   * modular code, with every function's purpose, inputs and outputs stated

   Claude was then asked to explain the project and `main.cpp` before changing anything,
   and to propose a plan. Where the plan had a real choice, it asked, and we decided. For
   example, we chose one state machine, and having the worn build start readings by itself.
2. **Limits before autonomy.**
   * Work on a separate branch, commit locally and never push.
   * Keep the power safety sequence.
   * Nothing tied to one machine.
   * Its own test tools stayed out of git.
3. **Check, don't trust.** Every change was checked:
   * both builds compiled
   * the host checks passed
   * a simulation of the board, which is not submitted, ran the same scenarios before and
     after, and the pin and servo events had to match
4. **Review line by line.** We read the code and asked about specific lines, for example
   *"line 240 is it really needed to be int32_t or can it just be bool?"*. We had it
   explain the parts we didn't follow, such as the power watchdog and `std::nth_element`,
   then asked for the exact changes we wanted. It was also asked to check our own
   comments for facts only, keeping our wording.
5. **Context carried between sessions.** The work ran over several long sessions, and a
   written summary of the state so far carried it from each one into the next.

**What we'd do better:** our first prompts were short, and context came in over several
turns. Giving the full brief up front would have saved some rounds.

All architecture and design choices were ours.
