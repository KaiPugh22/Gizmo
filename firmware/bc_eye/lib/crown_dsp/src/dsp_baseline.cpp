#include "dsp_baseline.h"

#include <math.h>

#include "dsp_math.h"

namespace dsp {
namespace {

// The accumulated windows, static so the collector itself stays small enough to hold in
// a session object. 128 windows x 5 bands x 4 channels x two values is 20 kB.
float g_log10[BASELINE_MAX_WINDOWS][DSP_BAND_COUNT][MAX_CHANNELS];
float g_relative[BASELINE_MAX_WINDOWS][DSP_BAND_COUNT][MAX_CHANNELS];
float g_column[BASELINE_MAX_WINDOWS];

}  // namespace

void BaselineStats::change_db(const Window &w, BandMatrix &out) const {
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels; c++) {
      out.v[b][c] = 10.0f * (log10_floored(w.absolute[b][c]) - median_log10.v[b][c]);
    }
  }
}

void BaselineStats::relative_change_db(const Window &w, BandMatrix &out) const {
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels; c++) {
      const float current = w.relative[b][c] > 1e-12f ? w.relative[b][c] : 1e-12f;
      const float med = median_relative.v[b][c] > 1e-12f ? median_relative.v[b][c] : 1e-12f;
      out.v[b][c] = 10.0f * log10f(current / med);
    }
  }
}

void BaselineStats::z(const Window &w, BandMatrix &out) const {
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels; c++) {
      const float spread = mad_log10.v[b][c] > 1e-3f ? mad_log10.v[b][c] : 1e-3f;
      out.v[b][c] = (log10_floored(w.absolute[b][c]) - median_log10.v[b][c]) / spread;
    }
  }
}

void BaselineCollector::begin(uint8_t channels) {
  channels_ = channels;
  n_ = 0;
  first_t_ = 0.0f;
  last_t_ = 0.0f;
}

bool BaselineCollector::add(const Window &w) {
  if (!w.accepted || n_ >= BASELINE_MAX_WINDOWS) {
    return false;
  }
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels_; c++) {
      g_log10[n_][b][c] = log10_floored(w.absolute[b][c]);
      g_relative[n_][b][c] = w.relative[b][c];
    }
  }
  if (n_ == 0) {
    first_t_ = w.t_end;
  }
  last_t_ = w.t_end;
  n_++;
  return true;
}

bool BaselineCollector::finalize(BaselineStats &out) {
  out.valid = false;
  if (n_ < DSP_BASELINE_MIN_WINDOWS) {
    return false;
  }
  out.channels = channels_;
  out.n_windows = n_;
  out.seconds = last_t_ - first_t_;

  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels_; c++) {
      for (uint16_t i = 0; i < n_; i++) {
        g_column[i] = g_relative[i][b][c];
      }
      out.median_relative.v[b][c] = median_inplace(g_column, n_);

      for (uint16_t i = 0; i < n_; i++) {
        g_column[i] = g_log10[i][b][c];
      }
      const float med = median_inplace(g_column, n_);
      out.median_log10.v[b][c] = med;

      // Refilled, because both calls reorder the column: the MAD is the median of the
      // absolute deviations from that median, not from anything this loop still holds.
      for (uint16_t i = 0; i < n_; i++) {
        g_column[i] = g_log10[i][b][c];
      }
      out.mad_log10.v[b][c] = mad_inplace(g_column, n_);
    }
  }
  out.valid = true;
  return true;
}

}  // namespace dsp
