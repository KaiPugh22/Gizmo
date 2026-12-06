#include "dsp_filters.h"

namespace dsp {
namespace {

// scipy's sosfilt, direct form II transposed, one channel, in place.
// a0 is 1 for every section the generator emits, which it asserts at generation time.
void sosfilt(const DspCascade &c, float *x, uint32_t n, float zi[DSP_MAX_SOS_SECTIONS][2]) {
  for (uint32_t i = 0; i < n; i++) {
    float value = x[i];
    for (uint8_t s = 0; s < c.sections; s++) {
      const float *b = c.sos[s];
      const float cur = value;
      value = b[0] * cur + zi[s][0];
      zi[s][0] = b[1] * cur - b[4] * value + zi[s][1];
      zi[s][1] = b[2] * cur - b[5] * value;
    }
    x[i] = value;
  }
}

void reverse(float *x, uint32_t n) {
  for (uint32_t i = 0, j = n - 1; i < j; i++, j--) {
    const float t = x[i];
    x[i] = x[j];
    x[j] = t;
  }
}

}  // namespace

bool filtfilt(const DspCascade &cascade, float *x, uint32_t n, float *work, uint32_t work_n) {
  if (cascade.sections == 0 || cascade.sections > DSP_MAX_SOS_SECTIONS || n < 2) {
    return false;
  }
  // scipy caps the padding at n-1; FilterBank passes exactly this.
  uint32_t edge = cascade.padlen;
  if (edge > n - 1) {
    edge = n - 1;
  }
  const uint32_t total = n + 2u * edge;
  if (work_n < total) {
    return false;
  }

  // Odd extension, as scipy.signal._arraytools.odd_ext:
  //   front  2*x[0]   - x[edge], x[edge-1], ... x[1]
  //   back   2*x[n-1] - x[n-2],  x[n-3],    ... x[n-1-edge]
  for (uint32_t i = 0; i < edge; i++) {
    work[i] = 2.0f * x[0] - x[edge - i];
  }
  for (uint32_t i = 0; i < n; i++) {
    work[edge + i] = x[i];
  }
  for (uint32_t i = 0; i < edge; i++) {
    work[edge + n + i] = 2.0f * x[n - 1] - x[n - 2 - i];
  }

  // Steady-state initial conditions scaled by the first sample, forwards and then
  // backwards. Without this the first samples of each pass ring, and the ring lands
  // inside the window once the padding is cut off.
  float zi[DSP_MAX_SOS_SECTIONS][2];
  const float x0 = work[0];
  for (uint8_t s = 0; s < cascade.sections; s++) {
    zi[s][0] = cascade.zi[s][0] * x0;
    zi[s][1] = cascade.zi[s][1] * x0;
  }
  sosfilt(cascade, work, total, zi);

  reverse(work, total);
  const float y0 = work[0];
  for (uint8_t s = 0; s < cascade.sections; s++) {
    zi[s][0] = cascade.zi[s][0] * y0;
    zi[s][1] = cascade.zi[s][1] * y0;
  }
  sosfilt(cascade, work, total, zi);
  reverse(work, total);

  for (uint32_t i = 0; i < n; i++) {
    x[i] = work[edge + i];
  }
  return true;
}

bool filtfilt_padded(const DspCascade &cascade, float *buf, uint32_t n, uint32_t capacity) {
  if (cascade.sections == 0 || cascade.sections > DSP_MAX_SOS_SECTIONS || n < 2) {
    return false;
  }
  uint32_t edge = cascade.padlen;
  if (edge > n - 1) {
    edge = n - 1;
  }
  const uint32_t total = n + 2u * edge;
  if (capacity < total) {
    return false;
  }

  // Shift the signal up to make room for the front padding, then build both extensions
  // around it. Backwards, so the move cannot overwrite what it has not read yet.
  for (uint32_t i = n; i-- > 0;) {
    buf[edge + i] = buf[i];
  }
  const float first = buf[edge];
  const float last = buf[edge + n - 1];
  for (uint32_t i = 0; i < edge; i++) {
    buf[i] = 2.0f * first - buf[edge + edge - i];
    buf[edge + n + i] = 2.0f * last - buf[edge + n - 2 - i];
  }

  float zi[DSP_MAX_SOS_SECTIONS][2];
  const float x0 = buf[0];
  for (uint8_t s = 0; s < cascade.sections; s++) {
    zi[s][0] = cascade.zi[s][0] * x0;
    zi[s][1] = cascade.zi[s][1] * x0;
  }
  sosfilt(cascade, buf, total, zi);

  reverse(buf, total);
  const float y0 = buf[0];
  for (uint8_t s = 0; s < cascade.sections; s++) {
    zi[s][0] = cascade.zi[s][0] * y0;
    zi[s][1] = cascade.zi[s][1] * y0;
  }
  sosfilt(cascade, buf, total, zi);
  reverse(buf, total);

  for (uint32_t i = 0; i < n; i++) {
    buf[i] = buf[edge + i];
  }
  return true;
}

bool filter_channel(const DspFilterSet &set, float *x, uint32_t n, float *work, uint32_t work_n) {
  if (n < 12) {
    // FilterBank's own short-buffer path: de-mean only. Too short to filter sensibly.
    double sum = 0.0;
    for (uint32_t i = 0; i < n; i++) {
      sum += x[i];
    }
    const float m = n ? (float)(sum / (double)n) : 0.0f;
    for (uint32_t i = 0; i < n; i++) {
      x[i] -= m;
    }
    return n > 0;
  }

  double sum = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    sum += x[i];
  }
  const float m = (float)(sum / (double)n);
  for (uint32_t i = 0; i < n; i++) {
    x[i] -= m;
  }

  bool ok = true;
  if (set.notch.sections) {
    ok = filtfilt(set.notch, x, n, work, work_n) && ok;
  }
  ok = filtfilt(set.band, x, n, work, work_n) && ok;
  return ok;
}

}  // namespace dsp
