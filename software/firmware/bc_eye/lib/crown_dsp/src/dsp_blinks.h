// Blink detection that requires both sides to agree, measured without the reference.
//
// A port of the reference-free detector in software/crown/processing/blinks.py, which is the one
// whose events are safe to act on - and acting on them is the point: two blinks in quick
// succession are the deliberate gesture that seals a reading.
//
// Why "reference-free": every referential channel is measured against the same reference
// electrode, so a reference disturbance moves all of them together and looks exactly like
// a blink on any single channel. The difference (forehead - ear) cancels the reference
//
//     (AF7 - ref) - (TP9 - ref) = AF7 - TP9
//
// so it carries the blink whichever way the reference happens to be seated, and gives zero
// for a pure reference disturbance. The two sides, AF7-TP9 and AF8-TP10, then have to
// agree in size and shape, which is what rejects a single popping electrode.
//
// The thresholds were measured on the Muse recordings in ../../../recordings, on a
// forehead-minus-ear montage. The crown's electrodes are in the same places, but its
// amplitudes have not been measured yet - so min_d_uv in particular is a number to check
// on the first worn run, not to trust.
//
// Filtering, peak finding, the noise estimate and the step grid are all the laptop's;
// software/utilities/check_dsp.py compares the events this produces against crown's own over the
// recordings.
#pragma once

#include <stdint.h>

#include "dsp_params.h"

namespace dsp {

struct Blink {
  float t;             // seconds since the stream started
  bool long_blink;     // held closed for long_blink_s or more
  float amplitude_uv;  // mean of the two sides' peaks
  float duration_s;
  float left_uv;       // AF7 - TP9 at its peak
  float right_uv;      // AF8 - TP10 at its peak
  float correlation;   // left against right over the deflection, -1..1
  float symmetry;      // smaller peak / larger peak, 0..1
  float confidence;    // 0..1, how blink-like this is
  float motion_dps;    // head rotation around it; 0 when there is no gyro
};

// Why a candidate was dropped. Counted and shown by the console, because when a montage
// yields nothing this is the only thing that says which test is doing it.
enum BlinkReject : uint8_t {
  BLINK_REJECT_NOT_POSITIVE = 0,  // a side went the wrong way
  BLINK_REJECT_TOO_SMALL,         // a side did not clear its own noise
  BLINK_REJECT_OPPOSITE,          // the sides disagreed in sign
  BLINK_REJECT_RAILING,           // bigger than a blink can be: the amplifier clipping
  BLINK_REJECT_UNEQUAL,           // one side much bigger than the other: a popping electrode
  BLINK_REJECT_TOO_FAST,
  BLINK_REJECT_TOO_SLOW,
  BLINK_REJECT_TOO_SHORT,         // not enough samples around it to correlate
  BLINK_REJECT_SHAPE,             // the sides disagreed in shape
  BLINK_REJECT_RIPPLE,            // the rebound lobe of the blink before it
  BLINK_REJECT_HEAD_MOTION,
  BLINK_REJECT_COUNT,
};

const char *blink_reject_name(BlinkReject reason);

// Feed it samples, get each blink once.
//
// One of these at a time: its history and scratch are file statics in dsp_blinks.cpp,
// about 80 kB of them, so a second instance would silently share them.
class BlinkStream {
 public:
  // False when there are no generated detection-band coefficients for this sample rate.
  bool begin(float sample_rate);
  void reset();

  // One sample of each montage channel, in microvolts, every DRDY. Only the two
  // differences are kept.
  void push(float af7, float af8, float tp9, float tp10);

  // Gyro in degrees per second, at whatever rate it arrives, with its own timestamp in
  // seconds on the same clock as the samples. Without it the head-motion test is simply
  // off, which is the laptop's behaviour too.
  void push_gyro(float t, float gx, float gy, float gz);

  // Judge whatever is now old enough. Writes up to `cap` blinks in time order and returns
  // how many. Call once a loop pass; it does nothing until a step comes due.
  uint8_t step(Blink *out, uint8_t cap);

  uint32_t count() const { return count_; }
  uint32_t long_count() const { return long_count_; }
  uint32_t rejections(BlinkReject reason) const { return rejections_[reason]; }
  float rate_per_minute(float now) const;
  // The last noise estimate: (difference, left, right) in uV. Thresholds scale with it.
  void noise(float *d, float *left, float *right) const;

 private:
  bool run_step(uint32_t lo, uint32_t hi, Blink *out, uint8_t cap, uint8_t &written);
  void update_noise(float until, uint32_t lo, uint32_t hi);
  bool measure_noise(uint32_t a, uint32_t b);
  bool motion_bias(float until);
  float motion_near(float t) const;

  const DspFilterSet *filters_ = nullptr;
  float sample_rate_ = 0.0f;
  uint32_t written_ = 0;   // samples pushed since reset
  uint32_t capacity_ = 0;
  int32_t step_ = -1;      // signal before step_ * COMMIT_STEP_S has been judged
  float start_ = 0.0f;     // first time worth judging, past the filter's start-up edge

  float noise_d_ = 0.0f;
  float noise_l_ = 0.0f;
  float noise_r_ = 0.0f;
  bool have_noise_ = false;
  int32_t noise_slot_ = -1;

  uint32_t gyro_n_ = 0;    // gyro samples written since reset
  bool have_bias_ = false;
  float bias_[3] = {0.0f, 0.0f, 0.0f};

  float judged_[16] = {0.0f};  // times of peaks already judged, the last ~2 s
  uint8_t judged_n_ = 0;

  bool have_last_ = false;
  float last_t_ = 0.0f;
  float last_amplitude_ = 0.0f;

  uint32_t count_ = 0;
  uint32_t long_count_ = 0;
  uint32_t rejections_[BLINK_REJECT_COUNT] = {0};
};

// Two blinks in quick succession, close together and of similar strength, are one
// deliberate act. The pair is consumed, so a triple blink is one double and a fresh
// single, not two doubles.
class DoubleBlinkTracker {
 public:
  void reset();
  // True when `b` completes a double; `first` and `second` are then filled.
  bool push(const Blink &b, Blink *first, Blink *second);
  uint32_t count() const { return count_; }

 private:
  bool pending_ = false;
  Blink held_ = {};
  uint32_t count_ = 0;
};

}  // namespace dsp
