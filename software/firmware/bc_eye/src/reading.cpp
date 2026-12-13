#include "reading.h"

#include <Arduino.h>
#include <math.h>
#include <string.h>

#include "actuators.h"
#include "config.h"
#include <crown_dsp.h>
#include "board_drivers.h"
#include "cards_display.h"
#include <crown_log.h>
#include "deck_map.h"
#include "power.h"

namespace {

dsp::Pipeline g_pipeline;
dsp::BlinkStream g_blinks;
dsp::DoubleBlinkTracker g_doubles;
bool g_blinks_ready = false;
dsp::BaselineCollector g_collector;
dsp::BaselineStats g_baseline;
dsp::FeatureAccumulator g_accumulator;
dsp::StateFeatures g_features;
dsp::Reading g_card;
dsp::Window g_window;
dsp::Event g_events[8];
bool g_have_window = false;

ReadingStatus g_status;
Phase g_phase = PHASE_IDLE;
bool g_ready = false;
uint32_t g_phase_started_ms = 0;
const char *g_seal_source = "";
bool g_said_too_early = false;  // the hint is worth saying once a reading, not per blink

// -- the contact gate's rolling window ------------------------------------------------
//
// The gate has to predict what the baseline will accept, not merely report channels with
// a good label: a drifting headset scores GOOD and then fails every baseline window.
struct Recent {
  float t;
  bool usable;
};
constexpr uint8_t RECENT_MAX = 64;  // 8 s of settle window at four windows a second
Recent g_recent[RECENT_MAX];
uint8_t g_recent_head = 0;
uint8_t g_recent_count = 0;

// -- movement over a stretch ----------------------------------------------------------
//
// The RMS deviation of the acceleration magnitude from its own mean: zero when perfectly
// still, and the same number whether the magnitude or the magnitude less 1 g is fed in,
// since a constant offset cancels.
struct Motion {
  double sum;
  double sumsq;
  uint32_t n;
};
Motion g_motion_baseline;
Motion g_motion_reading;
Motion *g_motion_target = nullptr;
uint32_t g_imu_last_ms = 0;

void motion_reset(Motion &m) {
  m.sum = 0.0;
  m.sumsq = 0.0;
  m.n = 0;
}

float motion_rms(const Motion &m) {
  if (m.n < 4) {
    return 0.0f;
  }
  const double mean = m.sum / (double)m.n;
  double var = m.sumsq / (double)m.n - mean * mean;
  if (var < 0.0) {
    var = 0.0;
  }
  return (float)sqrt(var);
}

// Read whenever a reading is running, not only when a stretch is being measured: the
// blink detector wants the gyro from the first sample it judges, and the contact phase is
// where the blink rate is worth watching. Only the accumulation is phase-dependent.
void sample_imu() {
  const uint32_t now = millis();
  if (now - g_imu_last_ms < IMU_SAMPLE_INTERVAL_MS) {
    return;
  }
  g_imu_last_ms = now;
  Lsm6ds3Sample sample;
  if (!lsm6ds3_read(&sample)) {
    return;
  }
  if (g_motion_target != nullptr) {
    const double v = (double)lsm6ds3_movement_g(sample);
    g_motion_target->sum += v;
    g_motion_target->sumsq += v * v;
    g_motion_target->n++;
  }

  // The gyro before the samples of this pass, the way the laptop feeds it: a step that
  // judged a stretch with no gyro in it would read a turning head as a still one. The
  // clock is the sample count, which is the only clock the detector knows.
  if (g_blinks_ready) {
    g_blinks.push_gyro((float)g_pipeline.samples_pushed() / (float)ADS_SAMPLE_RATE_HZ,
                       sample.gx_dps, sample.gy_dps, sample.gz_dps);
  }
}

// -- the reveal's own steps -----------------------------------------------------------
enum RevealStep : uint8_t {
  REVEAL_POWER = 0,
  REVEAL_WINGS,
  REVEAL_FANS,
  REVEAL_EYE,
  REVEAL_PANEL,
  REVEAL_DWELL,
  REVEAL_FOLD,
  REVEAL_CLOSE,
  REVEAL_CLAIM,
};
RevealStep g_reveal_step = REVEAL_POWER;
uint32_t g_reveal_step_ms = 0;
bool g_mechanism_live = false;

// ------------------------------------------------------------------------------ helpers

float phase_elapsed_s() { return (float)(millis() - g_phase_started_ms) / 1000.0f; }

// Everything off, in the order the rules require: motion stops first, then the outputs,
// then the rail. Dropping ACT_EN while a servo is moving is the one case U21's component
// values do not cover.
void go_quiet() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(g_phase, true);
  }
  actuators_stones_all_off();
  actuators_release_all();
  actuators_outputs_disable();
  power_actuators_disable(false);
  g_mechanism_live = false;
}

void enter(ReadingState state) {
  g_status.state = state;
  g_phase_started_ms = millis();
}

void fail(const char *why) {
  LOG("reading: failed - %s", why);
  g_status.failure = why;
  if (ads_streaming()) {
    ads_stop_stream();
  }
  g_motion_target = nullptr;
  g_phase = PHASE_IDLE;
  go_quiet();
  enter(READING_FAILED);
}

void recent_push(float t, bool usable) {
  if (g_recent_count == RECENT_MAX) {
    g_recent_head = (uint8_t)((g_recent_head + 1u) % RECENT_MAX);
    g_recent_count--;
  }
  g_recent[(g_recent_head + g_recent_count) % RECENT_MAX] = {t, usable};
  g_recent_count++;

  // Keep only the last quality_settle_s of windows.
  while (g_recent_count > 1) {
    const float newest = g_recent[(g_recent_head + g_recent_count - 1) % RECENT_MAX].t;
    if (newest - g_recent[g_recent_head].t <= DSP_QUALITY_SETTLE_S) {
      break;
    }
    g_recent_head = (uint8_t)((g_recent_head + 1u) % RECENT_MAX);
    g_recent_count--;
  }

  uint8_t good = 0;
  for (uint8_t i = 0; i < g_recent_count; i++) {
    if (g_recent[(g_recent_head + i) % RECENT_MAX].usable) {
      good++;
    }
  }
  g_status.clean_share = g_recent_count ? (float)good / (float)g_recent_count : 0.0f;
}

bool contact_settled() {
  if (g_recent_count == 0) {
    return false;
  }
  const float newest = g_recent[(g_recent_head + g_recent_count - 1) % RECENT_MAX].t;
  if (newest - g_recent[g_recent_head].t < DSP_QUALITY_SETTLE_S * 0.9f) {
    return false;
  }
  if (g_status.clean_share < DSP_MIN_ACCEPTED_SHARE) {
    return false;
  }
  // The front end's own rule, on top of the contact one: no baseline until 10 s after
  // PWDN rose, however good the electrodes look.
  return ads_settled_for_baseline();
}

// ------------------------------------------------------------------------ the card panel

// The card itself, drawn by crown_cards from software/crown/cards/deck.json's map. White line
// on black, filling the panel: a 128 x 296 card on a 128 x 296 surface.
void draw_card() {
  cards_draw(epd_gfx(), card_spec_of(g_card.card), true);
}

// What the reading actually measured, in plain dB.
//
// This is not decoration and it is not the card: it is the only thing the crown can
// honestly claim. The card fills the panel - 128 x 296 on a 128 x 296 surface - so
// there is no margin to put this in, and it is a screen of its own rather than a
// footnote. The reveal ends here, and reading_show_claim() asks for it again.
//
// Portrait, the same way up as the card: cards_portrait_rotation() derives that from
// the card's own turn so the two cannot disagree. At 128 wide, size 1 text starting at
// x = 4 wraps at 20 characters, which is what the budgets below are counted in - every
// block has room for the longest string its source can produce, so nothing overlaps
// and nothing is clipped.
void draw_claim() {
  Adafruit_GFX &gfx = epd_gfx();
  const uint8_t was = gfx.getRotation();
  gfx.setRotation(cards_portrait_rotation(gfx));
  const int16_t w = gfx.width();
  const int16_t h = gfx.height();

  gfx.fillScreen(GxEPD_WHITE);
  gfx.setTextColor(GxEPD_BLACK);
  gfx.setTextWrap(true);
  gfx.drawRect(0, 0, w, h, GxEPD_BLACK);

  // The card's name, 10 characters a line at size 2. 48 px holds the longest of them
  // with "(reversed)" after it.
  gfx.setTextSize(2);
  gfx.setCursor(4, 10);
  gfx.print(g_card.display);

  const uint16_t accent = g_card.card.major ? GxEPD_RED
                                            : (g_card.card.reversed ? GxEPD_YELLOW : GxEPD_BLACK);
  gfx.fillRect(4, 64, w - 8, 4, accent);

  // 320 bytes of explanation is 16 lines at 20 characters; 128 px of budget to y 202.
  gfx.setTextSize(1);
  gfx.setCursor(4, 74);
  gfx.print(g_card.explanation);

  // The band numbers run to about 120 characters, so 6 lines; the window count to 3.
  char line[160];
  g_features.summary_line(line, sizeof(line));
  gfx.setCursor(4, 212);
  gfx.print(line);
  g_features.quality_note(line, sizeof(line));
  gfx.setCursor(4, 268);
  gfx.print(line);

  gfx.setRotation(was);
}

// --------------------------------------------------------------------------- the phases

void on_window_contact(const dsp::Window &w) {
  bool usable = w.accepted;
  for (uint8_t c = 0; c < w.channels && usable; c++) {
    const char *label = dsp::quality_label(w.quality[c]);
    if (strcmp(label, "GOOD") != 0 && strcmp(label, "FAIR") != 0) {
      usable = false;
    }
  }
  recent_push(w.t_end, usable);
}

void on_window_baseline(const dsp::Window &w) {
  g_collector.add(w);
  g_status.clean_windows = g_collector.accepted();
  g_status.total_windows++;
}

void on_window_measure(const dsp::Window &w) {
  g_accumulator.add(w);
  g_status.clean_windows = g_accumulator.accepted();
  g_status.total_windows = (uint16_t)(g_accumulator.accepted() + g_accumulator.rejected());
}

void start_reveal() {
  g_features.valid = false;
  if (!g_accumulator.finalize(g_features, motion_rms(g_motion_reading),
                              motion_rms(g_motion_baseline))) {
    fail("no clean windows in the reading - too much movement or poor contact");
    return;
  }
  if (!dsp::choose_card(g_features, g_card)) {
    fail("the card could not be chosen");
    return;
  }

  char line[192];
  g_features.summary_line(line, sizeof(line));
  LOG("reading: %s", line);
  g_features.quality_note(line, sizeof(line));
  LOG("reading: %s, sealed by %s", line, g_seal_source);
  LOG("card: %s", g_card.display);
  LOG("why: %s", g_card.explanation);

  g_phase = PHASE_REVEAL;
  g_reveal_step = REVEAL_POWER;
  g_reveal_step_ms = millis();
  enter(READING_REVEAL);
}

void tick_reveal() {
  switch (g_reveal_step) {
    case REVEAL_POWER: {
      // The actuator rail only ever comes up here. If it may not - a weak bank, a latched
      // fault - the card still goes up: a reading is not lost because the mechanism
      // cannot move.
      if (power_actuators_allowed() && power_actuators_enable(g_phase)) {
        actuators_outputs_enable();
        g_mechanism_live = true;
        // One stone for a suit; all four for a Major, which belongs to no suit. The
        // suit -> stone order is DECK_SUIT_STONE, generated from software/crown/cards/deck.json
        // so it cannot drift from the order the card art uses.
        if (g_card.card.major) {
          for (uint8_t i = 0; i < dsp::SUIT_COUNT; i++) {
            actuators_stone(DECK_SUIT_STONE[i], true, g_phase);
          }
        } else if (g_card.drawn_suit < dsp::SUIT_COUNT) {
          actuators_stone(DECK_SUIT_STONE[g_card.drawn_suit], true, g_phase);
        }
        g_reveal_step = REVEAL_WINGS;
      } else {
        LOG("reveal: actuators not available (%s) - the card goes up anyway",
            power_fault_name(power_fault()));
        g_reveal_step = REVEAL_PANEL;
      }
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_WINGS: {
      if (actuators_motion_in_progress()) {
        return;
      }
      if (millis() - g_reveal_step_ms < WING_START_STAGGER_MS) {
        return;
      }
      actuators_wings(WINGS_SWING_IN, g_phase);       // the right wing first, the left 30 ms behind
      g_reveal_step = REVEAL_FANS;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_FANS: {
      // The fans open only once both wings are across the eye.
      if (actuators_motion_in_progress()) {
        return;
      }
      actuators_wings(WINGS_FAN_SPREAD, g_phase);
      g_reveal_step = REVEAL_EYE;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_EYE: {
      // Wings and eye never move in the same frame, so the eye waits for the wings.
      if (actuators_motion_in_progress()) {
        return;
      }
      // Open, looking EYE_REVEAL_LOOK_DEG (centred): docs/eye-orientation.md, "Poses".
      actuators_eye_pose(actuators_eye_reveal_pose(), g_phase);
      g_reveal_step = REVEAL_PANEL;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_PANEL: {
      // Never a wing move during a refresh, and nothing is measured during one either.
      if (actuators_motion_in_progress()) {
        return;
      }
      LOG("reveal: refreshing the panel, about 33 s");
      if (!epd_show(phase_may_refresh_panel(g_phase), draw_card)) {
        LOG("reveal: the panel did not refresh");
      }
      g_reveal_step = REVEAL_DWELL;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_DWELL: {
      if (millis() - g_reveal_step_ms < REVEAL_DWELL_MS) {
        return;
      }
      if (g_mechanism_live) {
        actuators_stones_all_off();
        actuators_wings(WINGS_FAN_FOLD, g_phase);     // closing: the fans fold first
      }
      g_reveal_step = g_mechanism_live ? REVEAL_FOLD : REVEAL_CLOSE;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_FOLD: {
      if (actuators_motion_in_progress()) {
        return;
      }
      actuators_wings(WINGS_SWING_OUT, g_phase);      // then the left (front) wing swings out first
      g_reveal_step = REVEAL_CLOSE;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_CLOSE: {
      if (actuators_motion_in_progress()) {
        return;
      }
      go_quiet();
      g_phase = PHASE_IDLE;
      if (!REVEAL_CLAIM_AFTER_CARD) {
        LOG("reading: done. The card stays on the panel with no power at all.");
        enter(READING_DONE);
        return;
      }
      g_reveal_step = REVEAL_CLAIM;
      g_reveal_step_ms = millis();
      return;
    }
    case REVEAL_CLAIM: {
      // The card has had the panel to itself and the mechanism is back at rest. What
      // the bands actually did is the only thing the crown can honestly state, and it
      // cannot sit under the card - the card fills the panel. So it replaces it, and is
      // what the pendant is still showing when someone picks it up later. The card's
      // name is at the top of it, so nothing about the draw is lost.
      //
      // Nothing is moving and the rail is down, so this refresh is as quiet as the
      // first one. If it fails, the card stays up, which is the better failure.
      LOG("reveal: the claim, refreshing - about 33 s");
      if (!epd_show(phase_may_refresh_panel(g_phase), draw_claim)) {
        LOG("reveal: the claim did not go up - the card stays");
      }
      LOG("reading: done. The claim stays on the panel with no power at all.");
      enter(READING_DONE);
      return;
    }
  }
}

// Drains the DRDY queue into the pipeline, then computes whatever windows that completed.
void pump() {
  AdsFrame frame;
  float sample[dsp::MAX_CHANNELS];
  while (ads_read_frame(&frame)) {
    // EEG_MONTAGE_N, not MAX_CHANNELS: the two were equal only by coincidence, and
    // reading past the montage array would be an out-of-bounds read the moment they
    // differ. Unused slots are zeroed so nothing stale reaches the pipeline.
    for (uint8_t i = 0; i < dsp::MAX_CHANNELS; i++) {
      sample[i] = (i < EEG_MONTAGE_N)
                      ? ads_to_microvolts(frame.ch[EEG_MONTAGE_ROWS[i]], EEG_MONTAGE_ROWS[i])
                      : 0.0f;
    }
    g_pipeline.push(sample);
    // The double-blink seal works from two DIFFERENCES, AF7-TP9 and AF8-TP10, so it needs
    // the full montage fitted: AF7, AF8, TP10, in that order (config.h). TP9 is not a
    // channel. Its electrode, the left mastoid, is the reference, so CH1 is already
    // AF7-TP9 and the detector's TP9 input is zero by construction. README.md, "The
    // reference is the left mastoid". On a reduced montage the seal is simply off and the
    // reading seals on config.yaml's seal_timeout_s instead.
    if (g_blinks_ready && EEG_MONTAGE_N == 3) {
      g_blinks.push(sample[0], sample[1], 0.0f, sample[2]);
    }
  }
  g_status.missed_samples = ads_missed_count();

  if (g_blinks_ready) {
    // One step judges 50 ms and a peak is never closer than 250 ms to the next, so a
    // handful is more room than a single call can need.
    dsp::Blink found[8];
    const uint8_t got = g_blinks.step(found, 8);
    for (uint8_t i = 0; i < got; i++) {
      g_status.blinks = g_blinks.count();
      dsp::Blink first, second;
      if (!g_doubles.push(found[i], &first, &second)) {
        continue;
      }
      LOG("blink: double at %.2f s, %.0f and %.0f uV, %.0f ms apart", (double)second.t,
          (double)first.amplitude_uv, (double)second.amplitude_uv,
          (double)((second.t - first.t) * 1000.0f));
      g_status.doubles = g_doubles.count();
      reading_seal_now("a double blink");
    }
    g_status.blinks = g_blinks.count();
    g_status.blink_rate_per_min =
        g_blinks.rate_per_minute((float)g_pipeline.samples_pushed() / (float)ADS_SAMPLE_RATE_HZ);
  }

  while (g_pipeline.window_ready()) {
    uint8_t n_events = 0;
    if (!g_pipeline.compute(g_window, g_events, 8, n_events)) {
      continue;
    }
    g_have_window = true;
    g_status.quality = g_window.overall_quality();
    switch (g_status.state) {
      case READING_CONTACT: on_window_contact(g_window); break;
      case READING_BASELINE: on_window_baseline(g_window); break;
      case READING_MEASURE: on_window_measure(g_window); break;
      default: break;
    }
  }
}

}  // namespace

const char *reading_state_name(ReadingState state) {
  switch (state) {
    case READING_OFF: return "off";
    case READING_CONTACT: return "contact";
    case READING_BASELINE: return "baseline";
    case READING_MEASURE: return "reading";
    case READING_REVEAL: return "reveal";
    case READING_DONE: return "done";
    case READING_FAILED: return "failed";
  }
  return "?";
}

bool reading_begin() {
  g_blinks_ready = g_blinks.begin((float)ADS_SAMPLE_RATE_HZ);
  if (!g_blinks_ready) {
    LOG("reading: no detection-band coefficients for %lu Hz - the seal gesture is off",
        (unsigned long)ADS_SAMPLE_RATE_HZ);
  }
  static_assert(EEG_MONTAGE_N >= 1 && EEG_MONTAGE_N <= dsp::MAX_CHANNELS,
                "EEG_MONTAGE_N must fit the pipeline's channel limit");
  g_ready = g_pipeline.begin(EEG_MONTAGE_NAMES, EEG_MONTAGE_N,
                             (float)ADS_SAMPLE_RATE_HZ, ADS_SATURATION_UV);
  if (!g_ready) {
    LOG("reading: no pipeline - no filter coefficients for %lu Hz, or the window does not "
        "fit (see software/utilities/gen_dsp.py)", (unsigned long)ADS_SAMPLE_RATE_HZ);
    return false;
  }
  LOG("reading: pipeline ready, %lu-sample windows every %lu samples, config %s",
      (unsigned long)g_pipeline.window_samples(), (unsigned long)g_pipeline.hop_samples(),
      DSP_PARAMS_CONFIG_SHA256);
  return true;
}

bool reading_start() {
  if (!g_ready) {
    LOG("reading: not set up");
    return false;
  }
  if (reading_active()) {
    LOG("reading: already running (%s)", reading_state_name(g_status.state));
    return false;
  }

  g_status = ReadingStatus();
  g_have_window = false;
  g_baseline.valid = false;
  g_features.valid = false;
  g_card.valid = false;
  g_recent_head = 0;
  g_recent_count = 0;
  g_seal_source = "";
  g_said_too_early = false;
  motion_reset(g_motion_baseline);
  motion_reset(g_motion_reading);
  g_motion_target = nullptr;

  // Quiet first: the front end measures with the actuator rail down, and the phase
  // itself only forbids it - something has to actually bring it down.
  g_phase = PHASE_CONTACT;
  go_quiet();

  g_pipeline.reset();
  g_blinks.reset();
  g_doubles.reset();
  if (ads_start_stream() != ADS_OK) {
    g_phase = PHASE_IDLE;
    LOG("reading: no DRDY - cannot start");
    return false;
  }

  enter(READING_CONTACT);
  LOG("reading: contact check, up to %.0f s. Adjust the band until every channel is good.",
      (double)DSP_QUALITY_TIMEOUT_S);
  return true;
}

void reading_abort(const char *why) {
  if (!reading_active()) {
    return;
  }
  fail(why ? why : "aborted");
}

bool reading_seal_now(const char *source) {
  if (g_status.state != READING_MEASURE) {
    return false;
  }
  if (phase_elapsed_s() < DSP_MIN_READING_SECONDS) {
    if (!g_said_too_early) {
      g_said_too_early = true;
      LOG("reading: too early to seal - %.0f s of %.0f. Close your eyes and hold still.",
          (double)phase_elapsed_s(), (double)DSP_MIN_READING_SECONDS);
    }
    return false;
  }
  g_seal_source = source ? source : "seal";
  ads_stop_stream();
  g_motion_target = nullptr;
  start_reveal();
  return true;
}

Phase reading_tick() {
  if (!reading_active()) {
    return g_phase;
  }

  // Both only while the front end is streaming: during the reveal there is nothing to
  // judge and nothing to measure, and the I2C bus is wanted for the actuators.
  if (g_status.state != READING_REVEAL) {
    sample_imu();
    pump();
  }
  g_status.elapsed_s = phase_elapsed_s();

  switch (g_status.state) {
    case READING_CONTACT: {
      g_status.remaining_s = DSP_QUALITY_TIMEOUT_S - g_status.elapsed_s;
      if (contact_settled()) {
        LOG("reading: contact is good (%.0f%% of windows clean). Baseline next: %.0f s, "
            "eyes open, still, looking at one spot.",
            (double)(g_status.clean_share * 100.0f), (double)DSP_BASELINE_SECONDS);
        g_collector.begin(4);
        g_status.clean_windows = 0;
        g_status.total_windows = 0;
        motion_reset(g_motion_baseline);
        g_motion_target = &g_motion_baseline;
        g_phase = PHASE_BASELINE;
        enter(READING_BASELINE);
      } else if (g_status.elapsed_s >= DSP_QUALITY_TIMEOUT_S) {
        fail("contact never settled - re-wet the sensors, press the forehead band down, "
             "clear hair from behind the ears");
      }
      return g_phase;
    }
    case READING_BASELINE: {
      g_status.remaining_s = DSP_BASELINE_SECONDS - g_status.elapsed_s;
      if (g_status.elapsed_s < DSP_BASELINE_SECONDS && !g_collector.full()) {
        return g_phase;
      }
      if (!g_collector.finalize(g_baseline)) {
        static char why[128];
        snprintf(why, sizeof(why),
                 "baseline got %u clean windows of the %d it needs in %.0f s - hold "
                 "stiller, blink less, or improve contact",
                 (unsigned)g_collector.accepted(), DSP_BASELINE_MIN_WINDOWS,
                 (double)DSP_BASELINE_SECONDS);
        fail(why);
        return g_phase;
      }
      LOG("reading: baseline from %u clean windows over %.1f s, movement %.4f g",
          (unsigned)g_baseline.n_windows, (double)g_baseline.seconds,
          (double)motion_rms(g_motion_baseline));
      LOG("reading: now up to %.0f s, eyes closed, still. After %.0f s, open your eyes and "
      "double-blink to seal it; otherwise it seals on the timer.",
      (double)DSP_READING_SECONDS, (double)DSP_MIN_READING_SECONDS);
      g_accumulator.begin(g_baseline);
      g_status.clean_windows = 0;
      g_status.total_windows = 0;
      motion_reset(g_motion_reading);
      g_motion_target = &g_motion_reading;
      g_phase = PHASE_READING;
      enter(READING_MEASURE);
      return g_phase;
    }
    case READING_MEASURE: {
      g_status.remaining_s = DSP_READING_SECONDS - g_status.elapsed_s;
      if (g_status.elapsed_s >= DSP_READING_SECONDS) {
        g_seal_source = "timer";
        ads_stop_stream();
        g_motion_target = nullptr;
        start_reveal();
      }
      return g_phase;
    }
    case READING_REVEAL: {
      g_status.remaining_s = 0.0f;
      tick_reveal();
      return g_phase;
    }
    default:
      return g_phase;
  }
}

bool reading_active() {
  return g_status.state == READING_CONTACT || g_status.state == READING_BASELINE ||
         g_status.state == READING_MEASURE || g_status.state == READING_REVEAL;
}

Phase reading_phase() { return g_phase; }
const ReadingStatus &reading_status() { return g_status; }
const dsp::BaselineStats *reading_baseline() { return g_baseline.valid ? &g_baseline : nullptr; }
const dsp::StateFeatures *reading_features() { return g_features.valid ? &g_features : nullptr; }
const dsp::Reading *reading_card() { return g_card.valid ? &g_card : nullptr; }
const dsp::Window *reading_last_window() { return g_have_window ? &g_window : nullptr; }

const dsp::BlinkStream *reading_blinks() { return g_blinks_ready ? &g_blinks : nullptr; }

// -- the panel's two screens ----------------------------------------------------------
//
// The reveal puts the card up. The claim is the same reading said in dB, and it is a
// screen of its own because the card art fills the panel and leaves no margin for it.
// Both refresh in place and take about 33 s, and neither is allowed during a reading.

bool reading_show_card() {
  if (!g_card.valid) {
    return false;
  }
  return epd_show(phase_may_refresh_panel(g_phase), draw_card);
}

bool reading_show_claim() {
  if (!g_card.valid) {
    return false;
  }
  return epd_show(phase_may_refresh_panel(g_phase), draw_claim);
}
