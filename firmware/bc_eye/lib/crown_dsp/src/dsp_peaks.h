// The two pieces of scipy.signal.find_peaks the blink detector actually uses.
//
// Kept separate, and kept faithful, because the blink threshold in config.yaml was tuned
// against this exact behaviour: every local maximum (plateaus by their midpoint), filtered
// by height, then thinned by keeping the tallest and dropping its neighbours.
#pragma once

#include <stdint.h>

namespace dsp {

constexpr uint16_t PEAKS_MAX = 256;      // all local maxima of one window
constexpr uint16_t PEAKS_MAX_TALL = 128; // ...after the height filter

// scipy.signal._peak_finding_utils._local_maxima_1d. Returns how many it wrote.
uint16_t local_maxima(const float *x, uint32_t n, uint16_t *out, uint16_t cap);

// scipy.signal._peak_finding_utils._select_by_peak_distance, as a list of kept indices
// into `peaks`. `distance` is in samples and is rounded up, as scipy does.
uint16_t select_by_distance(const uint16_t *peaks, const float *heights, uint16_t count,
                            float distance, uint16_t *out, uint16_t cap);

}  // namespace dsp
