// The sliding window: samples in, band powers and quality out.
//
// A port of software/crown/processing/pipeline.py, with one deliberate difference. The laptop
// pushes BLE chunks and its window loop always filters the newest samples, so a late
// chunk can emit the same window twice; here samples arrive one DRDY at a time, so each
// hop is computed exactly once, over the data that existed at that hop.
#pragma once

#include <stdint.h>

#include "dsp_artefacts.h"
#include "dsp_spectrum.h"
#include "dsp_window.h"

namespace dsp {

// Sized from config.yaml at MAX_SAMPLE_RATE (dsp_window.h).
constexpr uint32_t MAX_PAD_SAMPLES = (uint32_t)(DSP_PAD_SECONDS * MAX_SAMPLE_RATE) + 8u;
constexpr uint32_t MAX_FILT_SAMPLES = MAX_WINDOW_SAMPLES + MAX_PAD_SAMPLES;
constexpr uint32_t RING_CAPACITY = MAX_FILT_SAMPLES + MAX_PAD_SAMPLES + (uint32_t)MAX_SAMPLE_RATE;

// One of these at a time. Its buffers are file statics in dsp_pipeline.cpp, about 55 kB
// of them, so a second instance would silently share them.
class Pipeline {
 public:
  // `names` is the channel name per row, which is how the blink and clench rows in
  // config.yaml are resolved - the same names, in the same place, as on the laptop.
  // `saturation_uv` is the amplifier's clipping level, which is not the Muse's.
  // False if the sample rate has no generated coefficients, or the window is longer than
  // the fixed buffers: both would otherwise produce plausible but wrong numbers.
  bool begin(const char *const *names, uint8_t channels, float sample_rate, float saturation_uv);

  // One sample per channel, in microvolts. Call once per DRDY.
  void push(const float *sample);

  // A window is due. Call compute() while this is true.
  bool window_ready() const { return written_ >= next_at_ && window_n_ > 0; }

  // Fill `out` from the newest window and advance by one hop. Up to `cap` events are
  // written and `n_events` says how many.
  bool compute(Window &out, Event *events, uint8_t cap, uint8_t &n_events);

  // Drop everything: a new session starts with no history and no clench reference.
  void reset();

  uint32_t window_samples() const { return window_n_; }
  uint32_t hop_samples() const { return hop_n_; }
  float sample_rate() const { return sample_rate_; }
  uint8_t channels() const { return channels_; }
  float now() const { return (float)written_ / sample_rate_; }
  uint32_t samples_pushed() const { return written_; }

  // The last window's spectra, for the console's line-noise and clench views.
  const Spectrum &spectrum(uint8_t row) const { return psd_[row]; }

 private:
  void extract(uint32_t n);

  const DspFilterSet *filters_ = nullptr;
  uint8_t channels_ = 0;
  float sample_rate_ = 0.0f;
  float saturation_uv_ = 0.0f;
  uint32_t window_n_ = 0;
  uint32_t pad_n_ = 0;
  uint32_t hop_n_ = 0;
  uint32_t capacity_ = 0;
  uint32_t written_ = 0;
  uint32_t next_at_ = 0;

  ArtefactDetector detector_;
  Spectrum psd_[MAX_CHANNELS];
};

}  // namespace dsp
