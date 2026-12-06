// Small numerical helpers the rest of the DSP needs, and nothing more.
//
// Medians, not means, almost everywhere: the laptop pipeline uses medians and MADs for
// the baseline and for every adaptive threshold, because one blink or one lifted
// electrode moves a mean and barely moves a median.
#pragma once

#include <stdint.h>

namespace dsp {

// Median of `n` values. Reorders `x` (quickselect), so pass a scratch copy.
float median_inplace(float *x, uint32_t n);

// Median absolute deviation, scaled by 1.4826 so it estimates a Gaussian sigma - the
// same constant software/crown/processing/blinks.py uses. Reorders `x`.
float mad_inplace(float *x, uint32_t n);

float mean(const float *x, uint32_t n);

// log10 with the same floor the laptop applies (_EPS = 1e-12) before taking it, so a
// silent channel gives a very negative number instead of -inf.
float log10_floored(float v);

inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

}  // namespace dsp
