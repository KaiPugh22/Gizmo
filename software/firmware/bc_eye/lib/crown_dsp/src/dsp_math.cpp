#include "dsp_math.h"

#include <math.h>

namespace dsp {
namespace {

// Quickselect with a Hoare partition and the middle element as pivot: a rolling buffer
// that barely changes between calls is the common input here, and that is a middle
// pivot's good case and a first-element pivot's worst one.
float select_kth(float *x, uint32_t n, uint32_t k) {
  uint32_t lo = 0, hi = n - 1;
  while (lo < hi) {
    const float pivot = x[lo + (hi - lo) / 2];
    uint32_t i = lo, j = hi;
    while (i <= j) {
      while (x[i] < pivot) i++;
      while (x[j] > pivot) j--;  // the pivot is in the array, so this cannot run past it
      if (i > j) {
        break;
      }
      const float t = x[i];
      x[i] = x[j];
      x[j] = t;
      i++;
      if (j == 0) {
        break;
      }
      j--;
    }
    if (k <= j) {
      hi = j;
    } else if (k >= i) {
      lo = i;
    } else {
      return x[k];  // k landed between the two parts: it is already in place
    }
  }
  return x[k];
}

}  // namespace

float median_inplace(float *x, uint32_t n) {
  if (n == 0) {
    return 0.0f;
  }
  if (n == 1) {
    return x[0];
  }
  if (n % 2) {
    return select_kth(x, n, n / 2);
  }
  // numpy averages the two middle values. select_kth leaves everything below k on its
  // left, so the lower middle is the largest of that part.
  const float hi = select_kth(x, n, n / 2);
  float lo = x[0];
  for (uint32_t i = 1; i < n / 2; i++) {
    if (x[i] > lo) {
      lo = x[i];
    }
  }
  return 0.5f * (lo + hi);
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
