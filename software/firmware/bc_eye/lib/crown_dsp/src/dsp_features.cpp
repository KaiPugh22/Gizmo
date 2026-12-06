#include "dsp_features.h"

#include <math.h>
#include <stdio.h>

#include "dsp_math.h"

namespace dsp {

const uint8_t SUIT_BANDS[SUIT_BAND_COUNT] = {DSP_BAND_THETA, DSP_BAND_ALPHA, DSP_BAND_BETA};

void FeatureAccumulator::begin(const BaselineStats &baseline) {
  baseline_ = &baseline;
  n_ = 0;
  n_rejected_ = 0;
  first_t_ = 0.0f;
  last_t_ = 0.0f;
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    sum_relchange_[b] = 0.0;
    sumsq_relchange_[b] = 0.0;
    for (uint8_t c = 0; c < MAX_CHANNELS; c++) {
      sum_change_[b][c] = 0.0;
      sum_z_[b][c] = 0.0;
      sum_rel_[b][c] = 0.0;
    }
  }
}

void FeatureAccumulator::add(const Window &w) {
  if (baseline_ == nullptr || !baseline_->valid) {
    return;
  }
  if (!w.accepted) {
    n_rejected_++;
    return;
  }
  BandMatrix change, zed, relchange;
  baseline_->change_db(w, change);
  baseline_->z(w, zed);
  baseline_->relative_change_db(w, relchange);

  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    double row = 0.0;
    for (uint8_t c = 0; c < w.channels; c++) {
      sum_change_[b][c] += change.v[b][c];
      sum_z_[b][c] += zed.v[b][c];
      sum_rel_[b][c] += w.relative[b][c];
      row += relchange.v[b][c];
    }
    row /= (double)w.channels;
    sum_relchange_[b] += row;
    sumsq_relchange_[b] += row * row;
  }

  if (n_ == 0) {
    first_t_ = w.t_end;
  }
  last_t_ = w.t_end;
  n_++;
}

bool FeatureAccumulator::finalize(StateFeatures &out, float movement_g,
                                  float baseline_movement_g) const {
  out.valid = false;
  if (baseline_ == nullptr || !baseline_->valid || n_ == 0) {
    return false;
  }
  const uint8_t channels = baseline_->channels;
  const double n = (double)n_;
  out.channels = channels;
  out.n_windows = n_;
  out.n_rejected = n_rejected_;
  out.t_start = first_t_;
  out.t_end = last_t_;

  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    double change = 0.0, zed = 0.0, rel = 0.0;
    for (uint8_t c = 0; c < channels; c++) {
      out.per_channel_db[b][c] = (float)(sum_change_[b][c] / n);
      change += sum_change_[b][c];
      zed += sum_z_[b][c];
      rel += sum_rel_[b][c];
    }
    const double cells = n * (double)channels;
    out.change_db[b] = (float)(change / cells);
    out.z[b] = (float)(zed / cells);
    out.relative[b] = (float)(rel / cells);
    out.relative_change_db[b] = (float)(sum_relchange_[b] / n);

    // Population standard deviation of the per-window channel means, which is numpy's
    // default (ddof 0). Clamped at zero: the sum-of-squares form can go a hair negative.
    const double mean = sum_relchange_[b] / n;
    double var = sumsq_relchange_[b] / n - mean * mean;
    if (var < 0.0) {
      var = 0.0;
    }
    out.spread_db[b] = (float)sqrt(var);
  }

  // Only a band that carries a suit may be called dominant. Delta moves most on dry
  // electrodes but votes for nothing, so naming it would credit the card to evidence it
  // was not built from.
  uint8_t dominant = SUIT_BANDS[0];
  for (uint8_t i = 1; i < SUIT_BAND_COUNT; i++) {
    if (out.relative_change_db[SUIT_BANDS[i]] > out.relative_change_db[dominant]) {
      dominant = SUIT_BANDS[i];
    }
  }
  out.dominant_band = dominant;

  // Stability: how tightly the dominant band's change held over the reading.
  const float scale = DSP_STABILITY_SCALE_DB > 1e-6f ? DSP_STABILITY_SCALE_DB : 1e-6f;
  float stability = expf(-out.spread_db[dominant] / scale);
  const uint16_t total = (uint16_t)(n_ + n_rejected_);
  const float reject_share = total ? (float)n_rejected_ / (float)total : 0.0f;
  stability = clampf(stability * (1.0f - 0.5f * reject_share), 0.0f, 1.0f);
  out.stability = stability;
  out.instability = 1.0f - stability;

  out.movement_g = movement_g;
  out.movement_change_g = movement_g - baseline_movement_g;
  out.heart_rate_change_bpm = 0.0f;  // no PPG on this board; Wands is movement alone
  out.valid = true;
  return true;
}

void StateFeatures::quality_note(char *out, uint16_t cap) const {
  if (n_windows == 0) {
    snprintf(out, cap, "no clean data");
    return;
  }
  const uint16_t total = (uint16_t)(n_windows + n_rejected);
  const int share = (int)lroundf(100.0f * (float)n_rejected / (float)(total ? total : 1));
  snprintf(out, cap, "%u clean windows, %d%% discarded as artefact", (unsigned)n_windows, share);
}

void StateFeatures::summary_line(char *out, uint16_t cap) const {
  // delta is shown but votes for nothing; gamma is left out entirely.
  int at = snprintf(out, cap, "delta%+.1fdB theta%+.1fdB alpha%+.1fdB beta%+.1fdB",
                    (double)relative_change_db[DSP_BAND_DELTA],
                    (double)relative_change_db[DSP_BAND_THETA],
                    (double)relative_change_db[DSP_BAND_ALPHA],
                    (double)relative_change_db[DSP_BAND_BETA]);
  if (at < 0 || (uint16_t)at >= cap) {
    return;
  }
  snprintf(out + at, (uint16_t)(cap - at),
           " | stability band %s | stability %.2f | movement %+.3fg", DSP_BAND_NAMES[dominant_band],
           (double)stability, (double)movement_change_g);
}

}  // namespace dsp
