// Blink and jaw-clench detection, ported from software/crown/processing/artefacts.py.
//
// Both are artefacts as far as the band powers are concerned: a window containing either
// is excluded, which is this module's main job. The events are also reported, because a
// blink rate is worth showing during the contact phase.
//
// What is NOT here: the reference-free blink detector in software/crown/processing/blinks.py, the
// one whose events are safe to act on. The double-blink seal gesture depends on it, so
// until it is ported a reading seals on its timer. See REFERENCE.md, "Known gaps".
#pragma once

#include <stdint.h>

#include "dsp_spectrum.h"
#include "dsp_window.h"

namespace dsp {

class ArtefactDetector {
 public:
  // Rows into the window's channel array, resolved from the channel names in
  // config.yaml: blinks on the frontal pair, clench on the ear pair.
  void begin(const uint8_t *blink_rows, uint8_t n_blink_rows, const uint8_t *clench_rows,
             uint8_t n_clench_rows, float sample_rate);

  // One window. `filtered[row]` is n samples; `psd[row]` is that row's spectrum.
  // `t_start` is the time of sample 0 in seconds since the stream began.
  //
  // Writes up to `cap` events and returns how many. `contaminated` comes back true when
  // the window may not be used for a band power - which is not the same as an event
  // having been emitted: overlapping windows all see the same blink, it is reported
  // once, and every one of them is still spoiled.
  uint8_t process(const float *const *filtered, const Spectrum *psd, uint8_t channels,
                  uint32_t n, float t_start, Event *events, uint8_t cap, bool &contaminated);

  bool clench_hot() const { return clench_hot_; }
  void reset_reference();

 private:
  uint8_t blinks(const float *const *filtered, uint32_t n, float t_start, Event *events,
                 uint8_t cap, bool &present);
  uint8_t clench(const Spectrum *psd, uint8_t channels, float t_end, Event *events, uint8_t cap);
  void push_reference(float value);
  float deflection_seconds(const float *magnitude, uint32_t n, uint32_t peak, float floor) const;

  float sample_rate_ = 250.0f;
  uint8_t blink_rows_[MAX_CHANNELS] = {0};
  uint8_t n_blink_rows_ = 0;
  uint8_t clench_rows_[MAX_CHANNELS] = {0};
  uint8_t n_clench_rows_ = 0;

  float last_blink_ = 0.0f;
  float last_clench_ = 0.0f;
  bool clench_active_ = false;
  bool clench_hot_ = false;
  float hot_since_ = -1.0f;  // < 0 = not currently over threshold

  // Rolling reference for the clench ratio: a median over the last N windows, so a
  // steady change in ear-channel noise becomes the new normal instead of a clench.
  float clench_ref_[DSP_CLENCH_REFERENCE_WINDOWS] = {0.0f};
  uint16_t clench_ref_n_ = 0;
  uint16_t clench_ref_at_ = 0;
};

// Peak-to-peak and finiteness, the first gate every window passes. `peak_to_peak` must
// hold `channels` floats.
bool window_is_clean(const float *const *filtered, uint8_t channels, uint32_t n,
                     float reject_peak_to_peak_uv, float *peak_to_peak, RejectReason &reason,
                     float &value);

}  // namespace dsp
