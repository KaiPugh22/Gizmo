// The wearer's own baseline, and every feature downstream as a change from it.
// A port of software/crown/state/baseline.py.
//
// Nothing here is a comparison against other people, or against a norm: the only
// reference is how this wearer's own bands sat a minute ago, with their eyes open and
// still. That is the whole claim the crown makes.
#pragma once

#include <stdint.h>

#include "dsp_params.h"
#include "dsp_window.h"

namespace dsp {

// 25 s of baseline at four windows a second is 100, and the collector stops at this many.
// The slack is for a hop or a baseline length tuned up a little in config.yaml; a big
// change there wants this raised, and it costs 400 bytes a window.
constexpr uint16_t BASELINE_MAX_WINDOWS = 112;

struct BandMatrix {
  float v[DSP_BAND_COUNT][MAX_CHANNELS];
};

struct BaselineStats {
  bool valid = false;
  uint8_t channels = 0;
  uint16_t n_windows = 0;
  float seconds = 0.0f;
  BandMatrix median_log10;    // median of log10(absolute power)
  BandMatrix mad_log10;       // its MAD, x1.4826, the spread a z-score divides by
  BandMatrix median_relative; // median share of the total band

  // Per-channel change from baseline in dB, 10*log10 of the power ratio.
  void change_db(const Window &w, BandMatrix &out) const;

  // Change in each band's SHARE of the total band, in dB. This is what chooses a suit:
  // unlike absolute power it is immune to the whole signal getting quieter or louder
  // between the baseline and the reading, which otherwise pushes every band negative at
  // once.
  void relative_change_db(const Window &w, BandMatrix &out) const;

  // Robust z-score of log power against the baseline's own spread.
  void z(const Window &w, BandMatrix &out) const;
};

// Accumulates clean windows, then condenses them.
//
// One of these at a time: the accumulated windows are file statics in dsp_baseline.cpp,
// about 40 kB of them, so a second instance would silently share them.
class BaselineCollector {
 public:
  void begin(uint8_t channels);
  bool add(const Window &w);  // ignores rejected windows; false if it was not taken
  uint16_t accepted() const { return n_; }
  bool full() const { return n_ >= BASELINE_MAX_WINDOWS; }

  // False when there are fewer than config.yaml's min_accepted_windows: too few clean
  // windows is a contact problem, and a baseline built from six of them is a fiction.
  bool finalize(BaselineStats &out);

 private:
  uint8_t channels_ = 0;
  uint16_t n_ = 0;
  float first_t_ = 0.0f;
  float last_t_ = 0.0f;
};

}  // namespace dsp
