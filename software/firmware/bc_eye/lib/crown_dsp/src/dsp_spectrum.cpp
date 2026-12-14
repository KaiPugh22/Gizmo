#include "dsp_spectrum.h"

#include <math.h>

#include <arm_math.h>  // CMSIS-DSP (Arm, Apache-2.0): the real FFT

namespace dsp {
namespace {

float g_segment[FFT_MAX];  // one windowed segment; CMSIS also uses it as scratch
float g_packed[FFT_MAX];   // its spectrum, in CMSIS's packed layout (see welch_psd)
float g_win[FFT_MAX];
uint16_t g_win_n = 0;

// Static, not on the stack: the Arduino core gives the loop task a few kilobytes and
// this is two of them on its own.
double g_acc[PSD_MAX_BINS];

// scipy.signal.get_window("hann", n) - the periodic form, not the symmetric one.
void build_window(uint16_t n) {
  if (g_win_n == n) {
    return;
  }
  for (uint16_t i = 0; i < n; i++) {
    g_win[i] = (float)(0.5 - 0.5 * cos(2.0 * M_PI * (double)i / (double)n));
  }
  g_win_n = n;
}

}  // namespace

uint16_t welch_nperseg(float sample_rate, uint32_t n) {
  const float fs = sample_rate > 32.0f ? sample_rate : 32.0f;
  uint16_t pow2 = 64;
  while ((uint32_t)pow2 * 2u <= (uint32_t)fs && pow2 < FFT_MAX) {
    pow2 = (uint16_t)(pow2 * 2u);
  }
  if (pow2 < 64) {
    pow2 = 64;
  }
  return (uint16_t)(n < (uint32_t)pow2 ? n : pow2);
}

bool welch_psd(const float *x, uint32_t n, float sample_rate, Spectrum &out) {
  const uint16_t nperseg = welch_nperseg(sample_rate, n);
  if (nperseg < 2 || nperseg > FFT_MAX || (nperseg & (uint16_t)(nperseg - 1)) != 0) {
    return false;
  }
  const uint16_t noverlap = (uint16_t)(nperseg / 2);
  const uint16_t step = (uint16_t)(nperseg - noverlap);
  if (n < nperseg) {
    return false;
  }
  const uint32_t segments = (n - noverlap) / step;
  if (segments == 0) {
    return false;
  }

  // CMSIS's real FFT for this length. Initialising only points it at CMSIS's own
  // constant tables, so it is cheap to do every call.
  arm_rfft_fast_instance_f32 rfft;
  if (arm_rfft_fast_init_f32(&rfft, nperseg) != ARM_MATH_SUCCESS) {
    return false;
  }

  build_window(nperseg);
  double win_energy = 0.0;
  for (uint16_t i = 0; i < nperseg; i++) {
    win_energy += (double)g_win[i] * (double)g_win[i];
  }
  const double scale = 1.0 / ((double)sample_rate * win_energy);

  const uint16_t bins = (uint16_t)(nperseg / 2 + 1);
  for (uint16_t k = 0; k < bins; k++) {
    g_acc[k] = 0.0;
  }

  for (uint32_t s = 0; s < segments; s++) {
    const float *seg = x + (uint32_t)s * step;
    double sum = 0.0;
    for (uint16_t i = 0; i < nperseg; i++) {
      sum += seg[i];
    }
    const float m = (float)(sum / (double)nperseg);  // detrend="constant", per segment
    for (uint16_t i = 0; i < nperseg; i++) {
      g_segment[i] = (seg[i] - m) * g_win[i];
    }
    arm_rfft_fast_f32(&rfft, g_segment, g_packed, 0);

    for (uint16_t k = 0; k < bins; k++) {
      // CMSIS packs the spectrum as [X0, X(n/2), re X1, im X1, re X2, im X2, ...]: DC
      // and Nyquist have no imaginary part, so they share the first pair.
      double re, im;
      if (k == 0) {
        re = g_packed[0];
        im = 0.0;
      } else if (k == bins - 1) {
        re = g_packed[1];
        im = 0.0;
      } else {
        re = g_packed[2 * k];
        im = g_packed[2 * k + 1];
      }
      double p = (re * re + im * im) * scale;
      // One-sided: every bin but DC and Nyquist carries its mirror image too.
      if (k != 0 && k != bins - 1) {
        p *= 2.0;
      }
      g_acc[k] += p;
    }
  }

  out.nperseg = nperseg;
  out.bins = bins;
  out.segments = (uint16_t)segments;
  out.sample_rate = sample_rate;
  for (uint16_t k = 0; k < bins; k++) {
    out.psd[k] = (float)(g_acc[k] / (double)segments);
  }
  return true;
}

float integrate_band(const Spectrum &s, float lo, float hi) {
  // The bin frequencies, the mask and the trapezoid all in double, so a band edge that
  // sits exactly on a bin falls the same side of the comparison as it does in numpy.
  const double df = (double)s.sample_rate / (double)s.nperseg;
  double total = 0.0;
  double prev_f = 0.0, prev_p = 0.0;
  bool have_prev = false;
  for (uint16_t k = 0; k < s.bins; k++) {
    const double f = (double)k * df;
    if (f < (double)lo || f >= (double)hi) {
      continue;
    }
    if (have_prev) {
      total += (f - prev_f) * (prev_p + (double)s.psd[k]) * 0.5;
    }
    prev_f = f;
    prev_p = (double)s.psd[k];
    have_prev = true;
  }
  return (float)total;
}

}  // namespace dsp
