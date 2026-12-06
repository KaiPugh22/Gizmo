// The transform behind the band powers.
//
// Two entry points. real_fft() is the one the pipeline uses, and on the board it is
// CMSIS-DSP's; fft() is the portable complex transform, which is what the host test
// compiles and what real_fft() falls back to. docs/upstream-libraries.md covers what
// that split costs.
//
// Sized for what the pipeline actually asks for: Welch segments of 128 samples at 250 Hz
// and 256 at 256 Hz. One window costs six to eight transforms per channel, four times a
// second, which is well under a percent of the core at 64 MHz.
#pragma once

#include <stdint.h>

namespace dsp {

// 256 is the longest Welch segment the laptop's own rule ever asks for (it picks the
// largest power of two at or below the sample rate, and the ADS1299 runs at 250 SPS).
constexpr uint16_t FFT_MAX = 256;

// Radix-2 decimation in time, Cooley and Tukey's (1965) textbook iterative form, over a
// twiddle table shared by every transform size. See ../../../CREDITS.md.
//
// In-place forward transform, no scaling (as FFTW and numpy define it). `n` must be a
// power of two, 2 <= n <= FFT_MAX; returns false otherwise and leaves the input alone.
bool fft(float *re, float *im, uint16_t n);

// Unpacks CMSIS-DSP's real-FFT output into a full complex spectrum: `packed` holds n
// floats in arm_rfft_fast_f32's layout - X[0] and X[n/2] as the first two reals, then
// re/im pairs for bins 1..n/2-1 - and `re`/`im` take n bins each, the upper half filled
// by conjugate symmetry.
//
// Always compiled, CMSIS or not, so test/host can check the arithmetic: it is the one
// piece of the board's FFT path that the host diff would otherwise never see.
void unpack_rfft(const float *packed, uint16_t n, float *re, float *im);

// Forward transform of a real signal: `x` holds n samples, and `re`/`im` take n bins,
// the upper half filled by conjugate symmetry so the result is the same array fft()
// would leave. `x` may alias `re`. Built on CMSIS-DSP's arm_rfft_fast_f32 where
// CROWN_DSP_CMSIS is defined, and on fft() everywhere else.
bool real_fft(const float *x, uint16_t n, float *re, float *im);

}  // namespace dsp
