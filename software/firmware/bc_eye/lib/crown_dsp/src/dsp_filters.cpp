#include "dsp_filters.h"

#include <algorithm>

#include <arm_math.h>  // CMSIS-DSP (Arm, Apache-2.0): the biquad cascade itself

namespace dsp {
namespace {

// One pass of the cascade over `x`, in place, starting from the state `zi`.
//
// This is scipy's sosfilt. CMSIS-DSP's arm_biquad_cascade_df2T_f32 is the same filter
// (direct form II transposed, two state values per section, the same order as scipy's
// zi), so it is used rather than a hand-written loop. The one difference is the sign
// convention: scipy stores the denominator as a1, a2 and subtracts; CMSIS adds, so it is
// given -a1, -a2.
void sosfilt(const DspCascade &c, float *x, uint32_t n, const float *zi) {
  float coeffs[DSP_MAX_SOS_SECTIONS * 5];
  for (uint8_t s = 0; s < c.sections; s++) {
    const float *sos = c.sos[s];  // b0 b1 b2 a0 a1 a2, with a0 == 1 (gen_dsp.py checks)
    coeffs[5 * s + 0] = sos[0];
    coeffs[5 * s + 1] = sos[1];
    coeffs[5 * s + 2] = sos[2];
    coeffs[5 * s + 3] = -sos[4];
    coeffs[5 * s + 4] = -sos[5];
  }
  float state[DSP_MAX_SOS_SECTIONS * 2];
  arm_biquad_cascade_df2T_instance_f32 filter;
  arm_biquad_cascade_df2T_init_f32(&filter, c.sections, coeffs, state);
  // The init clears the state to zero, so scipy's initial conditions go in after it.
  for (uint8_t i = 0; i < 2 * c.sections; i++) {
    state[i] = zi[i];
  }
  arm_biquad_cascade_df2T_f32(&filter, x, x, n);
}

// scipy's steady-state initial conditions, scaled by the first sample. Without this the
// first samples of each pass ring, and the ring lands inside the window once the padding
// is cut off.
void initial_state(const DspCascade &c, float first, float *zi) {
  for (uint8_t s = 0; s < c.sections; s++) {
    zi[2 * s + 0] = c.zi[s][0] * first;
    zi[2 * s + 1] = c.zi[s][1] * first;
  }
}

// Forwards, then backwards over the same buffer: the two phase shifts cancel.
void forward_backward(const DspCascade &c, float *buf, uint32_t total) {
  float zi[DSP_MAX_SOS_SECTIONS * 2];
  initial_state(c, buf[0], zi);
  sosfilt(c, buf, total, zi);

  std::reverse(buf, buf + total);
  initial_state(c, buf[0], zi);
  sosfilt(c, buf, total, zi);
  std::reverse(buf, buf + total);
}

}  // namespace

bool filtfilt_padded(const DspCascade &cascade, float *buf, uint32_t n, uint32_t capacity) {
  if (cascade.sections == 0 || cascade.sections > DSP_MAX_SOS_SECTIONS || n < 2) {
    return false;
  }
  // scipy caps the padding at n-1.
  const uint32_t edge = std::min<uint32_t>(cascade.padlen, n - 1);
  const uint32_t total = n + 2u * edge;
  if (capacity < total) {
    return false;
  }

  // Move the signal up to make room for the front padding (copy_backward, so nothing is
  // overwritten before it is read), then build scipy's odd extension around it:
  //   front  2*x[0]   - x[edge], ... 2*x[0]   - x[1]
  //   back   2*x[n-1] - x[n-2],  ... 2*x[n-1] - x[n-1-edge]
  std::copy_backward(buf, buf + n, buf + edge + n);
  const float first = buf[edge];
  const float last = buf[edge + n - 1];
  for (uint32_t i = 0; i < edge; i++) {
    buf[i] = 2.0f * first - buf[edge + edge - i];
    buf[edge + n + i] = 2.0f * last - buf[edge + n - 2 - i];
  }

  forward_backward(cascade, buf, total);

  // Cut the padding off again.
  std::copy(buf + edge, buf + edge + n, buf);
  return true;
}

bool filtfilt(const DspCascade &cascade, float *x, uint32_t n, float *work, uint32_t work_n) {
  if (work_n < n) {
    return false;
  }
  std::copy(x, x + n, work);
  if (!filtfilt_padded(cascade, work, n, work_n)) {
    return false;
  }
  std::copy(work, work + n, x);
  return true;
}

bool filter_channel(const DspFilterSet &set, float *x, uint32_t n, float *work, uint32_t work_n) {
  if (n == 0) {
    return false;
  }
  // Remove the mean first. FilterBank does the same, and for fewer than 12 samples that
  // is all it does: too short to filter sensibly.
  double sum = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    sum += x[i];
  }
  const float m = (float)(sum / (double)n);
  for (uint32_t i = 0; i < n; i++) {
    x[i] -= m;
  }
  if (n < 12) {
    return true;
  }

  bool ok = true;
  if (set.notch.sections) {
    ok = filtfilt(set.notch, x, n, work, work_n) && ok;
  }
  ok = filtfilt(set.band, x, n, work, work_n) && ok;
  return ok;
}

}  // namespace dsp
