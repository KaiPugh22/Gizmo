#include "dsp_peaks.h"

#include <math.h>

namespace dsp {
namespace {

// Static rather than stack: the Arduino core's loop task has a few kilobytes and these
// are a kilobyte between them.
bool g_keep[PEAKS_MAX_TALL];
uint16_t g_order[PEAKS_MAX_TALL];

}  // namespace

uint16_t local_maxima(const float *x, uint32_t n, uint16_t *out, uint16_t cap) {
  uint16_t m = 0;
  if (n < 3) {
    return 0;
  }
  const uint32_t i_max = n - 1;
  uint32_t i = 1;
  while (i < i_max) {
    if (x[i - 1] < x[i]) {
      uint32_t i_ahead = i + 1;
      while (i_ahead < i_max && x[i_ahead] == x[i]) {
        i_ahead++;
      }
      if (x[i_ahead] < x[i]) {
        if (m < cap) {
          out[m++] = (uint16_t)((i + i_ahead - 1) / 2);
        }
        i = i_ahead;  // nothing between here and there can be a maximum
      }
    }
    i++;
  }
  return m;
}

uint16_t select_by_distance(const uint16_t *peaks, const float *heights, uint16_t count,
                            float distance, uint16_t *out, uint16_t cap) {
  if (count > PEAKS_MAX_TALL) {
    count = PEAKS_MAX_TALL;
  }
  const float d = ceilf(distance);
  for (uint16_t i = 0; i < count; i++) {
    g_keep[i] = true;
    g_order[i] = i;
  }
  // Tallest first. After the height filter `count` is small, so an insertion sort beats
  // anything cleverer and is stable, which keeps ties in position order.
  for (uint16_t i = 1; i < count; i++) {
    const uint16_t v = g_order[i];
    int32_t j = (int32_t)i - 1;
    while (j >= 0 && heights[g_order[j]] < heights[v]) {
      g_order[j + 1] = g_order[j];
      j--;
    }
    g_order[j + 1] = v;
  }

  for (uint16_t k = 0; k < count; k++) {
    const uint16_t j = g_order[k];
    if (!g_keep[j]) {
      continue;
    }
    for (int32_t m = (int32_t)j - 1; m >= 0; m--) {
      if ((float)(peaks[j] - peaks[m]) >= d) {
        break;
      }
      g_keep[m] = false;
    }
    for (uint16_t m = (uint16_t)(j + 1); m < count; m++) {
      if ((float)(peaks[m] - peaks[j]) >= d) {
        break;
      }
      g_keep[m] = false;
    }
  }

  uint16_t n_out = 0;
  for (uint16_t i = 0; i < count && n_out < cap; i++) {
    if (g_keep[i]) {
      out[n_out++] = i;
    }
  }
  return n_out;
}

}  // namespace dsp
