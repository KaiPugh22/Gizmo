// Welch power spectral density and band integration, matching software/crown/processing/bands.py.
//
// Same segment length, same periodic Hann window, same 50% overlap, same per-segment
// constant detrend, same density scaling, same trapezoid integration over whichever bins
// fall in [lo, hi). The units are microvolts squared per hertz, so a band power is
// microvolts squared - which is what the baseline's dB changes are ratios of.
#pragma once

#include <stdint.h>

namespace dsp {

// The longest Welch segment: a power of two, and one CMSIS's real FFT supports.
constexpr uint16_t FFT_MAX = 256;

// nperseg is a power of two no larger than FFT_MAX, so bins is at most 129.
constexpr uint16_t PSD_MAX_BINS = FFT_MAX / 2 + 1;

struct Spectrum {
  uint16_t nperseg;
  uint16_t bins;  // nperseg/2 + 1
  uint16_t segments;
  float sample_rate;
  float psd[PSD_MAX_BINS];  // uV^2/Hz
};

// The segment length the laptop would choose: the largest power of two at or below the
// sample rate, floored at 64 and capped at the data length. 128 at 250 Hz (1.95 Hz per
// bin, so delta and theta each rest on two bins), 256 at the Muse's 256 Hz.
uint16_t welch_nperseg(float sample_rate, uint32_t n);

// Welch PSD of one channel. False if the buffer is too short or nperseg is unsupported.
bool welch_psd(const float *x, uint32_t n, float sample_rate, Spectrum &out);

// Trapezoid integral of the PSD over the bins with lo <= f < hi, in uV^2. Zero when
// fewer than two bins fall in the band - the same thing numpy's trapezoid returns, and a
// reason to keep an eye on the band edges against the bin spacing.
float integrate_band(const Spectrum &s, float lo, float hi);

}  // namespace dsp
