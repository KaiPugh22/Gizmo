// What the reading actually measured, relative to the wearer's own baseline.
// A port of software/crown/state/features.py. Honest units, no mysticism.
//
// Accumulated as the windows arrive rather than kept and condensed at the end: a 45 s
// reading is 180 windows, and nothing here needs more than running sums.
#pragma once

#include <stdint.h>

#include "dsp_baseline.h"
#include "dsp_window.h"

namespace dsp {

// Gamma is mostly jaw and scalp muscle, so it never votes on a card. Delta is measured
// and shown but votes for nothing either: on dry electrodes it is dominated by drift and
// eye movement, and the brief maps no suit to it.
//
// The bands that carry a suit: Cups = alpha, Swords = beta, Pentacles = theta.
constexpr uint8_t SUIT_BAND_COUNT = 3;
extern const uint8_t SUIT_BANDS[SUIT_BAND_COUNT];

struct StateFeatures {
  bool valid = false;
  uint8_t channels = 0;
  float change_db[DSP_BAND_COUNT];           // mean dB change in absolute power
  float relative_change_db[DSP_BAND_COUNT];  // ...in the band's share of the total band
  float z[DSP_BAND_COUNT];                   // robust z against the baseline spread
  float relative[DSP_BAND_COUNT];            // mean share during the reading
  float per_channel_db[DSP_BAND_COUNT][MAX_CHANNELS];
  float spread_db[DSP_BAND_COUNT];           // window-to-window SD: this reading's noise
  float stability = 0.0f;                    // 0..1, how steady the dominant band was
  float instability = 1.0f;
  float movement_g = 0.0f;
  float movement_change_g = 0.0f;
  float heart_rate_change_bpm = 0.0f;  // always 0: the crown has no PPG
  uint8_t dominant_band = 0;           // the suit-carrying band that led
  uint16_t n_windows = 0;
  uint16_t n_rejected = 0;
  float t_start = 0.0f;
  float t_end = 0.0f;

  // "44 clean windows, 18% discarded as artefact"
  void quality_note(char *out, uint16_t cap) const;
  // "theta+0.3dB alpha+2.1dB ... | stability 0.81 | movement +0.004g"
  void summary_line(char *out, uint16_t cap) const;
};

class FeatureAccumulator {
 public:
  void begin(const BaselineStats &baseline);

  // Every window of the reading, accepted or not: the rejected ones are themselves
  // evidence of an unsteady reading and they lower the stability.
  void add(const Window &w);

  uint16_t accepted() const { return n_; }
  uint16_t rejected() const { return n_rejected_; }

  // False when no window survived: too much movement or poor contact, and there is
  // nothing to build a reading from.
  bool finalize(StateFeatures &out, float movement_g, float baseline_movement_g) const;

 private:
  const BaselineStats *baseline_ = nullptr;
  uint16_t n_ = 0;
  uint16_t n_rejected_ = 0;
  float first_t_ = 0.0f;
  float last_t_ = 0.0f;
  double sum_change_[DSP_BAND_COUNT][MAX_CHANNELS];
  double sum_z_[DSP_BAND_COUNT][MAX_CHANNELS];
  double sum_rel_[DSP_BAND_COUNT][MAX_CHANNELS];
  // The per-window mean across channels of the relative change, and its square: the
  // spread the stability is measured from is the spread of exactly this quantity.
  double sum_relchange_[DSP_BAND_COUNT];
  double sumsq_relchange_[DSP_BAND_COUNT];
};

}  // namespace dsp
