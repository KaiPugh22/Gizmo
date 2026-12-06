#include "dsp_quality.h"

#include <math.h>
#include <stdio.h>

#include "dsp_math.h"

namespace dsp {
namespace {

// 1.0 inside [lo, hi], tailing off outside it.
float span_score(float value, float lo, float hi) {
  if (value >= lo && value <= hi) {
    return 1.0f;
  }
  if (value < lo) {
    return lo > 0.0f ? clampf(value / lo, 0.0f, 1.0f) : 0.0f;
  }
  const float over = 1.0f - (value - hi) / hi;
  return over > 0.0f ? over : 0.0f;
}

}  // namespace

const char *quality_label(const ChannelQuality &q) {
  if (q.railed) {
    return "OFF";
  }
  if (q.score >= DSP_QUALITY_GOOD) {
    return "GOOD";
  }
  if (q.score >= DSP_QUALITY_FAIR) {
    return "FAIR";
  }
  return "POOR";
}

void reject_detail(const Window &w, char *out, uint16_t cap) {
  if (w.accepted) {
    out[0] = '\0';
    return;
  }
  switch (w.reject) {
    case REJECT_PEAK_TO_PEAK:
      snprintf(out, cap, "peak-to-peak %.0f uV", (double)w.reject_value);
      return;
    case REJECT_BLINK:
      snprintf(out, cap, "blink in window");
      return;
    case REJECT_CLENCH:
      snprintf(out, cap, "clench in window");
      return;
    case REJECT_NON_FINITE:
      snprintf(out, cap, "non-finite samples");
      return;
    case REJECT_NONE:
    default:
      out[0] = '\0';
      return;
  }
}

float Window::mean_absolute(uint8_t band) const { return dsp::mean(absolute[band], channels); }
float Window::mean_relative(uint8_t band) const { return dsp::mean(relative[band], channels); }

float Window::overall_quality() const {
  if (channels == 0) {
    return 0.0f;
  }
  float sum = 0.0f;
  for (uint8_t i = 0; i < channels; i++) {
    sum += quality[i].score;
  }
  return sum / (float)channels;
}

void channel_quality(const float *raw, const float *filtered, uint32_t n, const Spectrum &psd,
                     float saturation_uv, float line_hz, ChannelQuality &out, float *scratch) {
  double sq = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    sq += (double)filtered[i] * (double)filtered[i];
  }
  out.rms_uv = n ? (float)sqrt(sq / (double)n) : 0.0f;

  // A dry electrode carries a DC offset of its own - measured up to +287 uV on the Muse's
  // AF8 - so an absolute threshold on |raw| marks a perfectly good channel as railed.
  // Judge the excursion from the channel's own level instead.
  for (uint32_t i = 0; i < n; i++) {
    scratch[i] = raw[i];
  }
  const float med = median_inplace(scratch, n);
  float worst = 0.0f;
  uint32_t clipped = 0;
  const float clip_at = saturation_uv * 0.99f;
  for (uint32_t i = 0; i < n; i++) {
    const float d = fabsf(raw[i] - med);
    if (d > worst) {
      worst = d;
    }
    if (fabsf(raw[i]) >= clip_at) {
      clipped++;
    }
  }
  out.saturated_fraction = n ? (float)clipped / (float)n : 0.0f;
  out.railed = (worst > DSP_RAIL_UV) || (out.saturated_fraction > DSP_SATURATION_FRACTION);

  const float line = integrate_band(psd, line_hz - 2.0f, line_hz + 2.0f);
  const float total = integrate_band(psd, 1.0f, 45.0f);
  out.line_noise_ratio = total > 0.0f ? line / total : 0.0f;

  const float amp = span_score(out.rms_uv, DSP_RMS_MIN_UV, DSP_RMS_MAX_UV);
  float noise = 1.0f;
  if (DSP_LINE_NOISE_RATIO_MAX > 0.0f) {
    noise = 1.0f - out.line_noise_ratio / DSP_LINE_NOISE_RATIO_MAX;
    if (noise < 0.0f) {
      noise = 0.0f;
    }
  }
  out.score = out.railed ? 0.0f : clampf(0.6f * amp + 0.4f * noise, 0.0f, 1.0f);
}

}  // namespace dsp
