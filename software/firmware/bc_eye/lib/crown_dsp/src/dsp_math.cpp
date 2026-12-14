#include "dsp_math.h"

#include <math.h>

#include <algorithm>

namespace dsp {

// numpy.median, in place: the array is reordered. std::nth_element puts the k-th
// smallest value at x[k] with everything smaller before it, which is all a median needs.
float median_inplace(float *x, uint32_t n) {
  if (n == 0) {
    return 0.0f;
  }
  const uint32_t mid = n / 2;
  std::nth_element(x, x + mid, x + n);
  const float upper = x[mid];
  if (n % 2) {
    return upper;
  }
  // An even count: numpy averages the two middle values. The lower one is the largest
  // of the values nth_element left below the middle.
  const float lower = *std::max_element(x, x + mid);
  return 0.5f * (lower + upper);
}

float mad_inplace(float *x, uint32_t n) {
  if (n == 0) {
    return 0.0f;
  }
  const float med = median_inplace(x, n);
  for (uint32_t i = 0; i < n; i++) {
    x[i] = fabsf(x[i] - med);
  }
  return median_inplace(x, n) * 1.4826f;
}

float mean(const float *x, uint32_t n) {
  if (n == 0) {
    return 0.0f;
  }
  // Double accumulator: a 45 s reading is 180 windows and the values span decades.
  double sum = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    sum += x[i];
  }
  return (float)(sum / (double)n);
}

float log10_floored(float v) {
  const float floored = v > 1e-12f ? v : 1e-12f;
  return log10f(floored);
}

}  // namespace dsp
