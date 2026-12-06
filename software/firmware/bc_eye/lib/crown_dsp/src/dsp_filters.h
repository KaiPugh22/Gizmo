// Zero-phase IIR filtering, the same way software/crown/processing/filters.py does it.
//
// The laptop filters each analysis window over a buffer with history padded onto it and
// then throws the padding away, which gives zero-phase output with no streaming filter
// state to get out of sync between windows. This does exactly that, including scipy's
// odd extension and its steady-state initial conditions, so the same samples give the
// same microvolts on the board as on the laptop. test/host checks that against real
// recordings, since nothing here can be checked on the crown yet.
#pragma once

#include <stdint.h>

#include "dsp_params.h"

namespace dsp {

// Zero-phase filter `x` (n samples, one channel) in place through one cascade.
//
// `work` is scratch of at least n + 2*padlen floats; the cascade's padlen is at most 27,
// so n + 64 is always enough. Matches
// scipy.signal.sosfiltfilt(sos, x, padtype="odd", padlen=min(3*(2*sections+1), n-1)).
// Returns false and leaves `x` untouched if the cascade is empty or the scratch is short.
bool filtfilt(const DspCascade &cascade, float *x, uint32_t n, float *work, uint32_t work_n);

// The whole chain for one channel: remove the mean, then the mains notch, then the
// band-pass - in that order, each as its own zero-phase pass, as FilterBank does.
bool filter_channel(const DspFilterSet &set, float *x, uint32_t n, float *work, uint32_t work_n);

// The same zero-phase filter with no second buffer: `buf` holds n samples at its start and
// has room for n + 2*padlen, and the padding is built and cut inside it. The blink
// detector's noise estimate filters thirty seconds at a time, and a separate scratch of
// that size would be another thirty kilobytes of RAM for nothing.
bool filtfilt_padded(const DspCascade &cascade, float *buf, uint32_t n, uint32_t capacity);

}  // namespace dsp
