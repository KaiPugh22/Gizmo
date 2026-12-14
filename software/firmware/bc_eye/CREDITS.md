# Credits

## Libraries

Fetched by PlatformIO at build time (`platformio.ini`), not copied into this folder.

1. J.-M. Zingg, *GxEPD2*, v1.6.2, GPL-3.0. https://github.com/ZinggJM/GxEPD2
2. Adafruit Industries, *Adafruit GFX Library*, v1.11.11, BSD-3-Clause. https://github.com/adafruit/Adafruit-GFX-Library
3. Adafruit Industries, *Adafruit LSM6DS*, v4.7.4, BSD-3-Clause. https://github.com/adafruit/Adafruit_LSM6DS
4. Adafruit Industries, *Adafruit PWM Servo Driver Library*, v3.0.3, BSD-3-Clause. https://github.com/adafruit/Adafruit-PWM-Servo-Driver-Library
5. Adafruit Industries, *Adafruit BusIO*, v1.17.4, MIT. https://github.com/adafruit/Adafruit_BusIO
6. Adafruit Industries, *Adafruit Unified Sensor*, v1.2.0, Apache-2.0. https://github.com/adafruit/Adafruit_Sensor
7. Adafruit Industries, *Adafruit nRF52 Arduino core*, v1.7.0, LGPL-2.1, including its `HardwarePWM`, used by `lib/pin_servo`. https://github.com/adafruit/Adafruit_nRF52_Arduino
8. Arm Limited, *CMSIS and CMSIS-DSP*, v5.7.0, Apache-2.0. Provides the FFT and filter sections in `lib/crown_dsp`. https://github.com/ARM-software/CMSIS_5
9. PlatformIO Labs, *nordicnrf52 platform*, v11.1.0, Apache-2.0. https://github.com/platformio/platform-nordicnrf52

## Code from someone else

10. `lib/GxEPD2_290c_FPC7519` is J.-M. Zingg's `GxEPD2_213c_GDEY0213F51` class from GxEPD2 [1],
    which is based on Good Display's demo code. GPL-3.0. The only change is the panel size, from
    128 x 250 to 128 x 296, to fit our 2.9" panel. The file headers keep his authorship.

## Algorithms written from someone else's definition

These are our own code, written to match a published algorithm. No source was copied.

11. M. E. O'Neill, *PCG32* random number generator, in `lib/crown_dsp/src/dsp_rng.*`. https://www.pcg-random.org
12. G. Fowler, L. C. Noll, K.-P. Vo, *FNV-1a* 64-bit hash, in `dsp_rng.*`. http://www.isthe.com/chongo/tech/comp/fnv/
13. SciPy, `sosfiltfilt` padding, `find_peaks` and `welch`, matched in `dsp_filters.*`, `dsp_peaks.*` and `dsp_spectrum.*`. BSD-3-Clause. https://scipy.org
14. NumPy, median, percentile, `argmax` and `searchsorted`, matched in `dsp_math.*`. BSD-3-Clause. https://numpy.org

## AI use

Credited as the module's AI policy asks: which tools, used where and how, and with what
prompting strategy. No AI was used for the portfolio or video text, or for CAD.

**Tool:** Claude Code (Anthropic's coding agent).
* Claude Opus 5 was used during development, up to 2026-12-13.
* Claude Opus 5.5 was used for the tidy for submission, on 2026-12-14.
* Commits it helped with end in a `Co-Authored-By: Claude` line.

<!-- TEAM: check these and fix anything wrong. -->
**Where:**
* **Development.** Claude wrote most of `src/`, `lib/`, `tools/` and `test/` from our
  descriptions, the data sheets and the board's netlist, and ported our Python signal
  processing to C++ (`lib/crown_dsp`). We came up with the idea, designed the board and the
  mechanism, tested on the hardware, reported what went wrong, and decided on the fixes.
* **The tidy.** Claude:
  * moved `src/` into folders
  * merged two state machines into one
  * swapped hand-written code for libraries (CMSIS-DSP, `std::nth_element`, Adafruit drivers)
  * renamed variables and removed bench-only commands
  * added purpose/inputs/outputs comments, and drafted this README and CREDITS

  We set the goals, made the design choices, read every file and rewrote the comments in
  `main.cpp` ourselves.

**Prompting strategy:**
<!-- TEAM: add how you prompted during development. -->
* **Development:** *(to be written by the team)*
* **Tidy:** in five steps.
  1. We had Claude explain the project and `main.cpp` before anything changed.
  2. We gave it the handbook's code goals and our limits: a separate branch, keep the power
     safety sequence, and nothing tied to one machine.
  3. It proposed changes and asked where there was a choice, and we decided.
  4. Every change was checked:
     * both builds compiled
     * the host checks passed
     * a simulation of the board, which is not submitted, showed the same pin and servo
       events before and after
  5. We then reviewed line by line, asking things like *"line 240 is it really needed to be
     int32_t or can it just be bool?"* and *"what's going on with power_tick..."*, and asked
     for the changes we wanted.
