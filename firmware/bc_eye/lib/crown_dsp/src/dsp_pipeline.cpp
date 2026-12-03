#include "dsp_pipeline.h"

#include <math.h>
#include <string.h>

#include "dsp_filters.h"
#include "dsp_math.h"
#include "dsp_quality.h"

namespace dsp {
namespace {

// All static. Together these are the pipeline's whole memory cost, and keeping them out
// of the class means one copy whatever else gets built on top.
float g_ring[MAX_CHANNELS][RING_CAPACITY];
float g_filt[MAX_CHANNELS][MAX_FILT_SAMPLES];    // window plus its history pad, filtered
float g_raw_window[MAX_CHANNELS][MAX_WINDOW_SAMPLES];  // unfiltered, for the railing test
float g_work[MAX_FILT_SAMPLES + 256];            // filtfilt's odd-extension scratch
float g_scratch[MAX_WINDOW_SAMPLES];             // the quality median's reorderable copy

uint8_t resolve_rows(const char *const *names, uint8_t channels, const char *const *wanted,
                     uint8_t n_wanted, uint8_t *out) {
  uint8_t n = 0;
  for (uint8_t w = 0; w < n_wanted; w++) {
    for (uint8_t c = 0; c < channels; c++) {
      if (names[c] && strcmp(names[c], wanted[w]) == 0) {
        out[n++] = c;
        break;
      }
    }
  }
  if (n == 0) {
    // Unknown montage: fall back to everything, as ArtefactDetector does.
    for (uint8_t c = 0; c < channels; c++) {
      out[n++] = c;
    }
  }
  return n;
}

}  // namespace

bool Pipeline::begin(const char *const *names, uint8_t channels, float sample_rate,
                     float saturation_uv) {
  filters_ = dsp_filter_set(sample_rate);
  if (filters_ == nullptr || channels == 0 || channels > MAX_CHANNELS) {
    return false;
  }
  channels_ = channels;
  sample_rate_ = sample_rate;
  saturation_uv_ = saturation_uv;
  window_n_ = (uint32_t)(DSP_WINDOW_SECONDS * sample_rate);
  if (window_n_ < 32) {
    window_n_ = 32;
  }
  pad_n_ = (uint32_t)(DSP_PAD_SECONDS * sample_rate);
  hop_n_ = (uint32_t)(DSP_HOP_SECONDS * sample_rate);
  if (hop_n_ < 1) {
    hop_n_ = 1;
  }
  if (window_n_ > MAX_WINDOW_SAMPLES || window_n_ + pad_n_ > MAX_FILT_SAMPLES) {
    return false;
  }
  capacity_ = window_n_ + 2u * pad_n_ + (uint32_t)sample_rate;
  if (capacity_ > RING_CAPACITY) {
    capacity_ = RING_CAPACITY;
  }

  uint8_t blink_rows[MAX_CHANNELS];
  uint8_t clench_rows[MAX_CHANNELS];
  const uint8_t n_blink =
      resolve_rows(names, channels, DSP_BLINK_CHANNELS, DSP_BLINK_CHANNEL_COUNT, blink_rows);
  const uint8_t n_clench =
      resolve_rows(names, channels, DSP_CLENCH_CHANNELS, DSP_CLENCH_CHANNEL_COUNT, clench_rows);
  detector_.begin(blink_rows, n_blink, clench_rows, n_clench, sample_rate);

  reset();
  return true;
}

void Pipeline::reset() {
  written_ = 0;
  next_at_ = window_n_ + pad_n_;
  detector_.reset_reference();
  for (uint8_t c = 0; c < channels_; c++) {
    for (uint32_t i = 0; i < capacity_; i++) {
      g_ring[c][i] = 0.0f;
    }
  }
}

void Pipeline::push(const float *sample) {
  const uint32_t at = written_ % capacity_;
  for (uint8_t c = 0; c < channels_; c++) {
    g_ring[c][at] = sample[c];
  }
  written_++;
}

void Pipeline::extract(uint32_t n) {
  // The newest n samples, oldest first, unwrapped into g_filt. The window itself is the
  // last window_n_ of them; everything before it is history the filter needs and the
  // features throw away.
  const uint32_t start = written_ - n;
  for (uint8_t c = 0; c < channels_; c++) {
    for (uint32_t i = 0; i < n; i++) {
      g_filt[c][i] = g_ring[c][(start + i) % capacity_];
    }
  }
  const uint32_t offset = n - window_n_;
  for (uint8_t c = 0; c < channels_; c++) {
    for (uint32_t i = 0; i < window_n_; i++) {
      g_raw_window[c][i] = g_filt[c][offset + i];
    }
  }
}

bool Pipeline::compute(Window &out, Event *events, uint8_t cap, uint8_t &n_events) {
  n_events = 0;
  if (window_n_ == 0 || filters_ == nullptr) {
    return false;
  }
  uint32_t n = window_n_ + pad_n_;
  if (n > written_) {
    n = written_;
  }
  if (n < window_n_) {
    return false;
  }
  next_at_ += hop_n_;

  extract(n);
  for (uint8_t c = 0; c < channels_; c++) {
    filter_channel(*filters_, g_filt[c], n, g_work, sizeof(g_work) / sizeof(g_work[0]));
  }

  // From here on only the window matters; the pad has done its job.
  const uint32_t offset = n - window_n_;
  const float *rows[MAX_CHANNELS];
  for (uint8_t c = 0; c < channels_; c++) {
    rows[c] = &g_filt[c][offset];
  }

  out.channels = channels_;
  out.t_end = (float)(written_ - 1) / sample_rate_;
  const float t_start = (float)(written_ - window_n_) / sample_rate_;

  for (uint8_t c = 0; c < channels_; c++) {
    if (!welch_psd(rows[c], window_n_, sample_rate_, psd_[c])) {
      return false;
    }
  }

  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels_; c++) {
      out.absolute[b][c] = integrate_band(psd_[c], DSP_BAND_EDGES[b][0], DSP_BAND_EDGES[b][1]);
    }
  }
  for (uint8_t c = 0; c < channels_; c++) {
    const float total = integrate_band(psd_[c], DSP_TOTAL_BAND_LO_HZ, DSP_TOTAL_BAND_HI_HZ);
    for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
      // A share of nothing is nothing, not infinity: the laptop's nan_to_num(p/total).
      out.relative[b][c] = total > 0.0f ? out.absolute[b][c] / total : 0.0f;
    }
  }

  for (uint8_t c = 0; c < channels_; c++) {
    channel_quality(g_raw_window[c], rows[c], window_n_, psd_[c], saturation_uv_, DSP_NOTCH_HZ,
                    out.quality[c], g_scratch);
  }

  bool contaminated = false;
  n_events = detector_.process(rows, psd_, channels_, window_n_, t_start, events, cap, contaminated);

  RejectReason reason = REJECT_NONE;
  float value = 0.0f;
  const bool clean =
      window_is_clean(rows, channels_, window_n_, DSP_REJECT_P2P_UV, out.peak_to_peak, reason, value);
  out.accepted = clean;
  out.reject = reason;
  out.reject_value = value;
  if (clean && contaminated) {
    // Clean on amplitude but spoiled all the same. The cause is the first event if one
    // came out, and otherwise whatever the detector is sitting in.
    out.accepted = false;
    if (n_events > 0) {
      out.reject = events[0].kind == EVENT_CLENCH ? REJECT_CLENCH : REJECT_BLINK;
    } else {
      out.reject = detector_.clench_hot() ? REJECT_CLENCH : REJECT_BLINK;
    }
    out.reject_value = 0.0f;
  }
  return true;
}

}  // namespace dsp
