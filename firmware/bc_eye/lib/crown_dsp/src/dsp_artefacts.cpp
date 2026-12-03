#include "dsp_artefacts.h"

#include <math.h>

#include "dsp_math.h"
#include "dsp_peaks.h"

namespace dsp {
namespace {

// Static, not on the stack: the Arduino core's loop task has a few kilobytes.
float g_scratch[MAX_WINDOW_SAMPLES];    // a copy to reorder, for the median and the MAD
float g_magnitude[MAX_WINDOW_SAMPLES];  // |filtered|, which is what the peaks run over
uint16_t g_peaks[PEAKS_MAX];
uint16_t g_tall[PEAKS_MAX_TALL];
float g_heights[PEAKS_MAX_TALL];
uint16_t g_kept[PEAKS_MAX_TALL];

}  // namespace

void ArtefactDetector::begin(const uint8_t *blink_rows, uint8_t n_blink_rows,
                             const uint8_t *clench_rows, uint8_t n_clench_rows,
                             float sample_rate) {
  sample_rate_ = sample_rate;
  n_blink_rows_ = n_blink_rows > MAX_CHANNELS ? MAX_CHANNELS : n_blink_rows;
  for (uint8_t i = 0; i < n_blink_rows_; i++) {
    blink_rows_[i] = blink_rows[i];
  }
  n_clench_rows_ = n_clench_rows > MAX_CHANNELS ? MAX_CHANNELS : n_clench_rows;
  for (uint8_t i = 0; i < n_clench_rows_; i++) {
    clench_rows_[i] = clench_rows[i];
  }
  last_blink_ = 0.0f;
  last_clench_ = 0.0f;
  clench_active_ = false;
  clench_hot_ = false;
  hot_since_ = -1.0f;
  reset_reference();
}

void ArtefactDetector::reset_reference() {
  clench_ref_n_ = 0;
  clench_ref_at_ = 0;
}

float ArtefactDetector::deflection_seconds(const float *magnitude, uint32_t n, uint32_t peak,
                                           float floor) const {
  // How long the deflection around the peak stays above `floor`. The peak width at half
  // prominence badly under-reads a blink once the 1 Hz high-pass has sharpened it, and
  // the long-blink label depends on this number, so measure the run directly.
  uint32_t lo = peak;
  while (lo > 0 && magnitude[lo - 1] >= floor) {
    lo--;
  }
  uint32_t hi = peak;
  while (hi + 1 < n && magnitude[hi + 1] >= floor) {
    hi++;
  }
  return (float)(hi - lo + 1) / sample_rate_;
}

uint8_t ArtefactDetector::blinks(const float *const *filtered, uint32_t n, float t_start,
                                 Event *events, uint8_t cap, bool &present) {
  present = false;
  uint8_t written = 0;
  if (n > MAX_WINDOW_SAMPLES) {
    return 0;  // the pipeline refuses to start in this case, so it cannot happen quietly
  }
  float distance = (float)(uint32_t)(DSP_BLINK_MIN_INTERVAL_S * sample_rate_);
  if (distance < 1.0f) {
    distance = 1.0f;
  }

  for (uint8_t k = 0; k < n_blink_rows_; k++) {
    const float *x = filtered[blink_rows_[k]];
    for (uint32_t i = 0; i < n; i++) {
      g_magnitude[i] = fabsf(x[i]);
      g_scratch[i] = x[i];
    }
    // Adaptive floor: a quiet channel must not have its own noise called a blink, and a
    // noisy one must not be exempt. max(absolute threshold, 4 * MAD).
    const float adaptive = DSP_BLINK_MAD_MULTIPLIER * mad_inplace(g_scratch, n);
    const float threshold = adaptive > DSP_BLINK_THRESHOLD_UV ? adaptive : DSP_BLINK_THRESHOLD_UV;

    const uint16_t found = local_maxima(g_magnitude, n, g_peaks, PEAKS_MAX);
    uint16_t n_tall = 0;
    for (uint16_t i = 0; i < found && n_tall < PEAKS_MAX_TALL; i++) {
      if (g_magnitude[g_peaks[i]] >= threshold) {
        g_heights[n_tall] = g_magnitude[g_peaks[i]];
        g_tall[n_tall++] = g_peaks[i];
      }
    }
    if (n_tall == 0) {
      continue;
    }
    present = true;  // the window is spoiled whether or not an event comes out of it

    const uint16_t n_kept =
        select_by_distance(g_tall, g_heights, n_tall, distance, g_kept, PEAKS_MAX_TALL);
    for (uint16_t i = 0; i < n_kept; i++) {
      const uint16_t idx = g_tall[g_kept[i]];
      const float t = t_start + (float)idx / sample_rate_;
      if (t - last_blink_ < DSP_BLINK_MIN_INTERVAL_S) {
        continue;
      }
      last_blink_ = t;
      const float width = deflection_seconds(g_magnitude, n, idx, threshold * 0.5f);
      if (written >= cap) {
        continue;
      }
      events[written].kind = width >= DSP_BLINK_LONG_S ? EVENT_LONG_BLINK : EVENT_BLINK;
      events[written].channel = blink_rows_[k];
      events[written].t = t;
      events[written].magnitude = g_magnitude[idx];
      events[written].duration = width;
      written++;
    }
  }
  return written;
}

uint8_t ArtefactDetector::clench(const Spectrum *psd, uint8_t channels, float t_end,
                                 Event *events, uint8_t cap) {
  if (n_clench_rows_ == 0) {
    return 0;
  }
  float sum = 0.0f;
  uint8_t used = 0;
  for (uint8_t i = 0; i < n_clench_rows_; i++) {
    if (clench_rows_[i] >= channels) {
      continue;
    }
    sum += integrate_band(psd[clench_rows_[i]], DSP_CLENCH_BAND_LO_HZ, DSP_CLENCH_BAND_HI_HZ);
    used++;
  }
  if (used == 0) {
    return 0;
  }
  const float value = sum / (float)used;

  float reference = 0.0f;
  if (clench_ref_n_ >= 8) {
    for (uint16_t i = 0; i < clench_ref_n_; i++) {
      g_scratch[i] = clench_ref_[i];
    }
    reference = median_inplace(g_scratch, clench_ref_n_);
  }

  if (reference <= 0.0f) {
    push_reference(value);
    return 0;
  }

  const float ratio = value / reference;
  if (ratio < DSP_CLENCH_RATIO_THRESHOLD) {
    clench_active_ = false;
    hot_since_ = -1.0f;
    push_reference(value);
    return 0;
  }

  if (hot_since_ < 0.0f) {
    hot_since_ = t_end;
  }
  if (t_end - hot_since_ > DSP_CLENCH_MAX_EPISODE_S) {
    // Too long for a clench: a new level, such as held jaw tension or a noisier contact.
    // Let the reference take it in and stop excluding these windows - otherwise one step
    // in ear-channel noise rejects every window after it, for good.
    push_reference(value);
    return 0;
  }

  clench_hot_ = true;
  if (!clench_active_ && t_end - last_clench_ >= DSP_CLENCH_MIN_INTERVAL_S) {
    clench_active_ = true;
    last_clench_ = t_end;
    if (cap > 0) {
      events[0].kind = EVENT_CLENCH;
      events[0].channel = 0xFF;
      events[0].t = t_end;
      events[0].magnitude = ratio;
      events[0].duration = 0.0f;
      return 1;
    }
  }
  return 0;
}

void ArtefactDetector::push_reference(float value) {
  clench_ref_[clench_ref_at_] = value;
  clench_ref_at_ = (uint16_t)((clench_ref_at_ + 1) % DSP_CLENCH_REFERENCE_WINDOWS);
  if (clench_ref_n_ < DSP_CLENCH_REFERENCE_WINDOWS) {
    clench_ref_n_++;
  }
}

uint8_t ArtefactDetector::process(const float *const *filtered, const Spectrum *psd,
                                  uint8_t channels, uint32_t n, float t_start, Event *events,
                                  uint8_t cap, bool &contaminated) {
  bool blink_present = false;
  uint8_t written = blinks(filtered, n, t_start, events, cap, blink_present);

  // A blink is broadband enough to look like a clench, so only test for a clench in
  // windows with no blink anywhere in them.
  clench_hot_ = false;
  if (!blink_present && written < cap) {
    const float t_end = t_start + (float)(n - 1) / sample_rate_;
    written += clench(psd, channels, t_end, events + written, (uint8_t)(cap - written));
  }

  // Every window of a clench episode is muscle, not only the one that emitted the event.
  contaminated = blink_present || written > 0 || clench_hot_;
  return written;
}

bool window_is_clean(const float *const *filtered, uint8_t channels, uint32_t n,
                     float reject_peak_to_peak_uv, float *peak_to_peak, RejectReason &reason,
                     float &value) {
  float worst = 0.0f;
  bool finite = true;
  for (uint8_t c = 0; c < channels; c++) {
    const float *x = filtered[c];
    float lo = x[0], hi = x[0];
    for (uint32_t i = 0; i < n; i++) {
      if (!isfinite(x[i])) {
        finite = false;
      }
      if (x[i] < lo) {
        lo = x[i];
      }
      if (x[i] > hi) {
        hi = x[i];
      }
    }
    peak_to_peak[c] = hi - lo;
    if (peak_to_peak[c] > worst) {
      worst = peak_to_peak[c];
    }
  }
  value = worst;
  if (worst > reject_peak_to_peak_uv) {
    reason = REJECT_PEAK_TO_PEAK;
    return false;
  }
  if (!finite) {
    reason = REJECT_NON_FINITE;
    return false;
  }
  reason = REJECT_NONE;
  return true;
}

}  // namespace dsp
