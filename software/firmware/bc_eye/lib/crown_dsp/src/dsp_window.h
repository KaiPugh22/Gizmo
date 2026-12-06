// What one analysis window measured: band powers, contact quality, and whether the
// window may be used at all. The mirror of WindowFeatures in software/crown/types.py.
#pragma once

#include <stdint.h>

#include "dsp_params.h"
#include "dsp_spectrum.h"

namespace dsp {

// The band-power montage. Four scalp electrodes - AF7, AF8, TP9, TP10 - which is the
// montage every threshold in config.yaml was measured on.
//
// The crown's other channels are deliberately not in here: CH5 and CH6 sit on the
// orbital rim and see eye movement, not cortex, and CH7 is the bipolar gaze pair. Putting
// ocular channels into a band power would make alpha's share move with the eyes.
constexpr uint8_t MAX_CHANNELS = 4;

// The longest analysis window the fixed scratch buffers cover: 2.5 s at 250 SPS, and the
// same at the 256 SPS the host cross-check replays at. config.yaml asks for two seconds.
// The pipeline checks this at start-up and refuses rather than quietly truncating, because
// a half-length window would still produce plausible numbers.
constexpr uint32_t MAX_WINDOW_SAMPLES = 640;

// The highest sample rate this code runs at: the Muse's 256 Hz, which the host
// cross-check replays the recordings at. The board itself is 250. Every fixed buffer is
// sized from this.
constexpr float MAX_SAMPLE_RATE = 256.0f;

struct ChannelQuality {
  float rms_uv;
  float line_noise_ratio;   // 50 Hz power as a share of 1-45 Hz
  float score;              // 0..1
  float saturated_fraction;
  bool railed;
};

// "OFF" | "POOR" | "FAIR" | "GOOD", by the thresholds in config.yaml.
const char *quality_label(const ChannelQuality &q);

enum RejectReason : uint8_t {
  REJECT_NONE = 0,
  REJECT_PEAK_TO_PEAK,
  REJECT_NON_FINITE,
  REJECT_BLINK,
  REJECT_CLENCH,
};

// The rejection as the laptop's recorder writes it - "peak-to-peak 361 uV", "blink in
// window" - or an empty string when the window was accepted. Same wording on purpose:
// test/host diffs this against the recordings.
struct Window;
void reject_detail(const Window &w, char *out, uint16_t cap);

struct Window {
  float t_end;  // seconds since boot, the newest sample in the window
  uint8_t channels;
  bool accepted;
  RejectReason reject;
  float reject_value;  // the number behind the rejection, for the console
  float absolute[DSP_BAND_COUNT][MAX_CHANNELS];  // uV^2
  float relative[DSP_BAND_COUNT][MAX_CHANNELS];  // share of the total band
  float peak_to_peak[MAX_CHANNELS];
  ChannelQuality quality[MAX_CHANNELS];

  float mean_absolute(uint8_t band) const;
  float mean_relative(uint8_t band) const;
  float overall_quality() const;
};

enum EventKind : uint8_t { EVENT_BLINK, EVENT_LONG_BLINK, EVENT_CLENCH };

struct Event {
  EventKind kind;
  uint8_t channel;  // row index, or 0xFF when the event is not from one channel
  float t;
  float magnitude;
  float duration;
};

}  // namespace dsp
