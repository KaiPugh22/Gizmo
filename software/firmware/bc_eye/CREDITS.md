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

**Generative AI Usage:** Claude Code (Anthropic's coding agent).
* Claude Opus 5 was used during development (both firmware and laptop debug tools)
* Claude Opus 5.5 was used for the tidy for submission

Claude mostly helped debug the low level parts, especially those within lib, tools and the testing software. This enabled fast development from data sheets and a board netlist as well as implementing tuning and porting the python signal processing to C++ (crown_dsp). It also allowed us to implement lower level class level functions instead of having to use additional libraries. 

Our method behind prompting was to seperate the problem into many different threads, keeping the context for each as focussed as possible, keeping chats for the larger/architechture review and starting new ones using handoffs to solve individual problems. All datasheets/pin_maps/results were kept in the working folder (ignored from the repo) in order to give the best content possible. 

All architecture and design choices were made by us.