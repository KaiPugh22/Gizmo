// How a reading works, from the inside. The public API and the state diagram are in reading.h.
//
// SHAPE. main.cpp's state machine calls a pair of functions for each state of a reading:
// reading_enter_X() once on the way in (reset counters, start a clock, point the IMU at the
// right accumulator), then reading_X_step() once per loop pass until it returns STEP_DONE or
// STEP_FAILED. Nothing here blocks for long or changes g_state - it only reads it.
//
// INPUTS.
//   - ADS1299 frames: the DRDY interrupt queues 250 samples a second (sensors/eeg). pump() drains
//     that queue, converts the montage's channels to microvolts and pushes them into crown_dsp's
//     Pipeline, which hands back a Window (band powers + contact quality) four times a second.
//   - The IMU (sensors/imu): sampled by sample_imu() at IMU_SAMPLE_INTERVAL_MS. Its movement
//     goes into a Motion accumulator (how still the wearer held), its gyro into the blink detector.
//   - Seal requests: reading_request_seal(), from a double blink (pump()) or the console's `seal`.
//
// PROCESS. collect() = sample_imu() + pump() + time the state. pump() sends each finished window
// to whichever state is current:
//   CONTACT   on_window_contact(): a rolling list of "was this window usable?"; contact has
//             settled when enough of the last DSP_QUALITY_SETTLE_S are clean (contact_settled()).
//   BASELINE  on_window_baseline(): crown_dsp's BaselineCollector learns the wearer's own resting
//             band powers; finalize() gives g_baseline.
//   READING   on_window_measure(): the FeatureAccumulator measures each band against that
//             baseline. It seals on the timer (DSP_READING_SECONDS) or on an accepted seal request.
//   REVEAL    reading_enter_reveal() finalizes the features and asks dsp::choose_card() for a card;
//             reading_reveal_step() then walks RevealStep one action at a time: rail up and stones,
//             wings in, fans out, eye open, card on the panel, dwell, fold, rail down, claim screen.
//
// OUTPUTS. A StepResult for main.cpp; the chosen card (g_result) on the e-ink panel and then the
// claim (what the bands did, in dB); the stone for the card's suit, the wings and the eye during
// the reveal; LOG lines for the console; ReadingStatus for `status`.
//
// FAILING. fail() is the one exit for a reading that cannot finish: it logs why, stops the EEG
// stream and calls go_quiet(), which stops motion, then outputs, then the actuator rail, in that
// order. reading_stop() is the same thing called from outside (console `stop`, a supply fault).
#include "reading/reading.h"

#include <Arduino.h>
#include <crown_dsp.h>
#include <crown_log.h>
#include <math.h>
#include <string.h>

#include "config.h"
#include "display/card_display.h"
#include "mechanism/actuators.h"
#include "power/power.h"
#include "sensors/eeg.h"
#include "sensors/imu.h"

namespace {

// ------------------------------------------------------------------------- session data
//
// One session's worth of crown_dsp objects and counters. All of it is reset by
// reading_enter_contact(), so each reading starts from nothing.

// Which stone lights for each suit, in crown_dsp's suit order (cups, swords, pentacles,
// wands - the order card_display.cpp checks against deck.json).
const StoneId SUIT_STONE[dsp::SUIT_COUNT] = {STONE_CUPS, STONE_SWORDS, STONE_PENTACLES, STONE_WANDS};

dsp::Pipeline g_pipeline;              // samples in, windows of band powers out
dsp::BlinkStream g_blink_detector;             // finds single blinks (the seal gesture's input)
dsp::DoubleBlinkTracker g_double_blinks;     // pairs blinks into the deliberate double blink
bool g_blink_detector_ready = false;
dsp::BaselineCollector g_baseline_collector;    // BASELINE: gathers windows...
dsp::BaselineStats g_baseline;         // ...into the wearer's own resting band powers
dsp::FeatureAccumulator g_reading_accumulator; // READING: each window against that baseline...
dsp::StateFeatures g_reading_features;         // ...summed into what the card is chosen from
dsp::Reading g_result;                   // the chosen card, its name and explanation
dsp::Window g_latest_window;                  // the most recent window, for the console
dsp::Event g_events[8];
bool g_window_ready = false;

ReadingStatus g_status;
bool g_dsp_ready = false;              // reading_begin() succeeded
uint32_t g_state_started_ms = 0;  // when the current state was entered
const char *g_seal_source = nullptr;  // who asked for the seal; null until someone does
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
Recent g_recent_windows[RECENT_MAX];
uint8_t g_recent_windows_head = 0;
uint8_t g_recent_windows_count = 0;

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

// Purpose: empty a Motion accumulator.  Inputs: the accumulator.  Outputs: it, zeroed.
void motion_reset(Motion &m) {
  m.sum = 0.0;
  m.sumsq = 0.0;
  m.n = 0;
}

// Purpose: how much the wearer moved over a stretch.
// Inputs: an accumulator.  Outputs: RMS movement in g; 0 with fewer than 4 samples.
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

// Purpose: take one IMU sample if one is due, and feed it to the movement and blink measures.
// Inputs: the IMU, the millisecond clock.  Outputs: g_motion_target and the blink detector's gyro.
//
// Read whenever a reading is running, not only when a stretch is being measured: the
// blink detector wants the gyro from the first sample it judges, and the contact state is
// where the blink rate is worth watching. Only the accumulation is state-dependent.
void sample_imu() {
  const uint32_t now = millis();
  if (now - g_imu_last_ms < IMU_SAMPLE_INTERVAL_MS) {
    return;
  }
  g_imu_last_ms = now;
  ImuSample sample;
  if (!imu_read(&sample)) {
    return;
  }
  if (g_motion_target != nullptr) {
    const double v = (double)imu_movement_g(sample);
    g_motion_target->sum += v;
    g_motion_target->sumsq += v * v;
    g_motion_target->n++;
  }

  // The gyro before the samples of this pass, the way the laptop feeds it: a step that
  // judged a stretch with no gyro in it would read a turning head as a still one. The
  // clock is the sample count, which is the only clock the detector knows.
  if (g_blink_detector_ready) {
    g_blink_detector.push_gyro((float)g_pipeline.samples_pushed() / (float)ADS_SAMPLE_RATE_HZ,
                       sample.gx_dps, sample.gy_dps, sample.gz_dps);
  }
}

// -- the reveal's own steps -----------------------------------------------------------
//
// REVEAL is one CrownState, but inside it the mechanism moves one thing at a time. These are
// those sub-steps, in order; reading_reveal_step() runs one per call.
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
bool g_actuators_powered = false;

// ------------------------------------------------------------------------------ helpers

// Purpose: seconds since the current state was entered.  Inputs: none.  Outputs: seconds.
float state_elapsed_s() { return (float)(millis() - g_state_started_ms) / 1000.0f; }

// Purpose: bring every actuator down safely.  Inputs: none.  Outputs: stones off, servos limp,
//          PCA9685 outputs off, the actuator rail off. Blocks until any move in progress finishes.
//
// Everything off, in the order the rules require: motion stops first, then the outputs,
// then the rail. Dropping ACT_EN while a servo is moving is the one case U21's component
// values do not cover.
void go_quiet() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(g_state, true);
  }
  actuators_stones_all_off();
  actuators_release_all();
  actuators_outputs_disable();
  power_actuators_disable(false);
  g_actuators_powered = false;
}

// Purpose: start timing a new state.  Inputs: none.  Outputs: g_state_started_ms.
// Each state times itself from the moment it was entered.
void restart_state_clock() { g_state_started_ms = millis(); }

// Purpose: the one way a reading ends early: say why, stop measuring, bring everything down.
// Inputs: the reason, in words.  Outputs: g_status.failure; the EEG stream stopped; quiet.
// Returns STEP_FAILED so a step can end with `return fail("...")`.
StepResult fail(const char *why) {
  LOG("reading: failed - %s", why);
  g_status.failure = why;
  if (ads_streaming()) {
    ads_stop_stream();
  }
  g_motion_target = nullptr;
  go_quiet();
  return STEP_FAILED;
}

// Purpose: remember whether one more CONTACT window was usable, and update the clean share.
// Inputs: the window's end time (s) and whether it was usable.
// Outputs: g_recent_windows (only the last DSP_QUALITY_SETTLE_S kept) and g_status.clean_share.
void recent_push(float t, bool usable) {
  if (g_recent_windows_count == RECENT_MAX) {
    g_recent_windows_head = (uint8_t)((g_recent_windows_head + 1u) % RECENT_MAX);
    g_recent_windows_count--;
  }
  g_recent_windows[(g_recent_windows_head + g_recent_windows_count) % RECENT_MAX] = {t, usable};
  g_recent_windows_count++;

  // Keep only the last quality_settle_s of windows.
  while (g_recent_windows_count > 1) {
    const float newest = g_recent_windows[(g_recent_windows_head + g_recent_windows_count - 1) % RECENT_MAX].t;
    if (newest - g_recent_windows[g_recent_windows_head].t <= DSP_QUALITY_SETTLE_S) {
      break;
    }
    g_recent_windows_head = (uint8_t)((g_recent_windows_head + 1u) % RECENT_MAX);
    g_recent_windows_count--;
  }

  uint8_t good = 0;
  for (uint8_t i = 0; i < g_recent_windows_count; i++) {
    if (g_recent_windows[(g_recent_windows_head + i) % RECENT_MAX].usable) {
      good++;
    }
  }
  g_status.clean_share = g_recent_windows_count ? (float)good / (float)g_recent_windows_count : 0.0f;
}

// Purpose: has contact been good for long enough to start the baseline?
// Inputs: g_recent_windows, and the front end's own settling timer.
// Outputs: true once DSP_QUALITY_SETTLE_S of windows are mostly clean and the ADS1299 has settled.
bool contact_settled() {
  if (g_recent_windows_count == 0) {
    return false;
  }
  const float newest = g_recent_windows[(g_recent_windows_head + g_recent_windows_count - 1) % RECENT_MAX].t;
  if (newest - g_recent_windows[g_recent_windows_head].t < DSP_QUALITY_SETTLE_S * 0.9f) {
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

// Purpose: draw the chosen card on the panel's buffer. Passed to epd_show() as its draw callback.
// Inputs: g_result.  Outputs: the panel's frame buffer (epd_show() then refreshes it).
//
// The card itself, drawn by crown_cards; card_spec_of() (display/card_display.cpp) turns
// crown_dsp's card into crown_cards' drawing. White line on black, filling the panel: a
// 128 x 296 card on a 128 x 296 surface.
void draw_card() {
  cards_draw(epd_gfx(), card_spec_of(g_result.card), true);
}

// Purpose: draw the claim screen. Passed to epd_show() as its draw callback.
// Inputs: g_result (name, explanation) and g_reading_features (the dB summary).  Outputs: the frame buffer.
//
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
  gfx.print(g_result.display);

  const uint16_t accent = g_result.card.major ? GxEPD_RED
                                            : (g_result.card.reversed ? GxEPD_YELLOW : GxEPD_BLACK);
  gfx.fillRect(4, 64, w - 8, 4, accent);

  // 320 bytes of explanation is 16 lines at 20 characters; 128 px of budget to y 202.
  gfx.setTextSize(1);
  gfx.setCursor(4, 74);
  gfx.print(g_result.explanation);

  // The band numbers run to about 120 characters, so 6 lines; the window count to 3.
  char line[160];
  g_reading_features.summary_line(line, sizeof(line));
  gfx.setCursor(4, 212);
  gfx.print(line);
  g_reading_features.quality_note(line, sizeof(line));
  gfx.setCursor(4, 268);
  gfx.print(line);

  gfx.setRotation(was);
}

// --------------------------------------------------------------------------- the states
//
// What each measuring state does with one finished window. pump() picks one by g_state.

// Purpose: CONTACT - is this window usable? Every channel must be GOOD or FAIR, and the
//          window accepted by the artefact checks.
// Inputs: one window.  Outputs: one entry in the rolling contact list (recent_push()).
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

// Purpose: BASELINE - add the window to the baseline.  Inputs: one window.
// Outputs: g_baseline_collector, and the window counts in g_status.
void on_window_baseline(const dsp::Window &w) {
  g_baseline_collector.add(w);
  g_status.clean_windows = g_baseline_collector.accepted();
  g_status.total_windows++;
}

// Purpose: READING - measure the window against the baseline.  Inputs: one window.
// Outputs: g_reading_accumulator, and the window counts in g_status.
void on_window_measure(const dsp::Window &w) {
  g_reading_accumulator.add(w);
  g_status.clean_windows = g_reading_accumulator.accepted();
  g_status.total_windows = (uint16_t)(g_reading_accumulator.accepted() + g_reading_accumulator.rejected());
}

// Purpose: move everything the front end has sampled into the DSP.
// Inputs: the ADS1299's frame queue.  Outputs: the pipeline and blink detector fed, any
//          finished windows handed on, a seal requested on a double blink, g_status updated.
//
// Drains the DRDY queue into the pipeline, then computes whatever windows that completed
// and hands each to the current state's on_window_*().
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
    // reading seals on config.yaml's seal_timeout_s instead. With EEG_MONTAGE_N = 2, as
    // config.h ships, this line never runs: no blinks are found and nothing seals early.
    if (g_blink_detector_ready && EEG_MONTAGE_N == 3) {
      g_blink_detector.push(sample[0], sample[1], 0.0f, sample[2]);
    }
  }
  g_status.missed_samples = ads_missed_count();

  if (g_blink_detector_ready) {
    // One step judges 50 ms and a peak is never closer than 250 ms to the next, so a
    // handful is more room than a single call can need.
    dsp::Blink found[8];
    const uint8_t got = g_blink_detector.step(found, 8);
    for (uint8_t i = 0; i < got; i++) {
      g_status.blinks = g_blink_detector.count();
      dsp::Blink first, second;
      if (!g_double_blinks.push(found[i], &first, &second)) {
        continue;
      }
      LOG("blink: double at %.2f s, %.0f and %.0f uV, %.0f ms apart", (double)second.t,
          (double)first.amplitude_uv, (double)second.amplitude_uv,
          (double)((second.t - first.t) * 1000.0f));
      g_status.doubles = g_double_blinks.count();
      reading_request_seal("a double blink");
    }
    g_status.blinks = g_blink_detector.count();
    g_status.blink_rate_per_min =
        g_blink_detector.rate_per_minute((float)g_pipeline.samples_pushed() / (float)ADS_SAMPLE_RATE_HZ);
  }

  while (g_pipeline.window_ready()) {
    uint8_t n_events = 0;
    if (!g_pipeline.compute(g_latest_window, g_events, 8, n_events)) {
      continue;
    }
    g_window_ready = true;
    g_status.quality = g_latest_window.overall_quality();
    switch (g_state) {
      case STATE_CONTACT: on_window_contact(g_latest_window); break;
      case STATE_BASELINE: on_window_baseline(g_latest_window); break;
      case STATE_READING: on_window_measure(g_latest_window); break;
      default: break;
    }
  }
}

// Purpose: the work all three measuring states share on every pass, before each judges
//          whether it is finished.  Inputs: the IMU and the EEG.  Outputs: as sample_imu()
//          and pump(), and g_status.elapsed_s.
void collect() {
  sample_imu();
  pump();
  g_status.elapsed_s = state_elapsed_s();
}

}  // namespace

// ============================================================================ public API
//
// Each of these is described (purpose, inputs, outputs) where it is declared, in reading.h;
// the comments here only add how it does it.

bool reading_begin() {
  g_blink_detector_ready = g_blink_detector.begin((float)ADS_SAMPLE_RATE_HZ);
  if (!g_blink_detector_ready) {
    LOG("reading: no detection-band coefficients for %lu Hz - the seal gesture is off",
        (unsigned long)ADS_SAMPLE_RATE_HZ);
  }
  static_assert(EEG_MONTAGE_N >= 1 && EEG_MONTAGE_N <= dsp::MAX_CHANNELS,
                "EEG_MONTAGE_N must fit the pipeline's channel limit");
  g_dsp_ready = g_pipeline.begin(EEG_MONTAGE_NAMES, EEG_MONTAGE_N,
                             (float)ADS_SAMPLE_RATE_HZ, ADS_SATURATION_UV);
  if (!g_dsp_ready) {
    LOG("reading: no pipeline - no filter coefficients for %lu Hz, or the window does not "
        "fit (see tools/gen_dsp.py)", (unsigned long)ADS_SAMPLE_RATE_HZ);
    return false;
  }
  LOG("reading: pipeline ready, %lu-sample windows every %lu samples, config %s",
      (unsigned long)g_pipeline.window_samples(), (unsigned long)g_pipeline.hop_samples(),
      DSP_PARAMS_CONFIG_SHA256);
  return true;
}

// ------------------------------------------------------------------------------ CONTACT

// IDLE -> CONTACT: forget the last session, go quiet, start the EEG stream.
bool reading_enter_contact() {
  if (!g_dsp_ready) {
    LOG("reading: not set up");
    return false;
  }

  // Forget the last session.
  g_status = ReadingStatus();
  g_window_ready = false;
  g_baseline.valid = false;
  g_reading_features.valid = false;
  g_result.valid = false;
  g_recent_windows_head = 0;
  g_recent_windows_count = 0;
  g_seal_source = nullptr;
  g_said_too_early = false;
  motion_reset(g_motion_baseline);
  motion_reset(g_motion_reading);
  g_motion_target = nullptr;

  // Quiet first: the front end measures with the actuator rail down, and the state
  // itself only forbids it - something has to actually bring it down.
  go_quiet();

  g_pipeline.reset();
  g_blink_detector.reset();
  g_double_blinks.reset();
  if (ads_start_stream() != ADS_OK) {
    LOG("reading: no DRDY - cannot start");
    return false;
  }

  restart_state_clock();
  LOG("reading: contact check, up to %.0f s. Adjust the band until every channel is good.",
      (double)DSP_QUALITY_TIMEOUT_S);
  return true;
}

// CONTACT: DONE when contact_settled(), FAILED after DSP_QUALITY_TIMEOUT_S.
StepResult reading_contact_step() {
  collect();
  g_status.remaining_s = DSP_QUALITY_TIMEOUT_S - g_status.elapsed_s;
  if (contact_settled()) {
    LOG("reading: contact is good (%.0f%% of windows clean). Baseline next: %.0f s, "
        "eyes open, still, looking at one spot.",
        (double)(g_status.clean_share * 100.0f), (double)DSP_BASELINE_SECONDS);
    return STEP_DONE;
  }
  if (g_status.elapsed_s >= DSP_QUALITY_TIMEOUT_S) {
    return fail("contact never settled - re-wet the sensors, press the forehead band down, "
                "clear hair from behind the ears");
  }
  return STEP_RUNNING;
}

// ----------------------------------------------------------------------------- BASELINE

// CONTACT -> BASELINE: an empty collector, and the IMU now measures baseline movement.
void reading_enter_baseline() {
  g_baseline_collector.begin(4);
  g_status.clean_windows = 0;
  g_status.total_windows = 0;
  motion_reset(g_motion_baseline);
  g_motion_target = &g_motion_baseline;
  restart_state_clock();
}

// BASELINE: DONE after DSP_BASELINE_SECONDS (or a full collector) if enough windows were clean.
StepResult reading_baseline_step() {
  collect();
  g_status.remaining_s = DSP_BASELINE_SECONDS - g_status.elapsed_s;
  if (g_status.elapsed_s < DSP_BASELINE_SECONDS && !g_baseline_collector.full()) {
    return STEP_RUNNING;
  }
  if (!g_baseline_collector.finalize(g_baseline)) {
    static char why[128];
    snprintf(why, sizeof(why),
             "baseline got %u clean windows of the %d it needs in %.0f s - hold "
             "stiller, blink less, or improve contact",
             (unsigned)g_baseline_collector.accepted(), DSP_BASELINE_MIN_WINDOWS,
             (double)DSP_BASELINE_SECONDS);
    return fail(why);
  }
  LOG("reading: baseline from %u clean windows over %.1f s, movement %.4f g",
      (unsigned)g_baseline.n_windows, (double)g_baseline.seconds,
      (double)motion_rms(g_motion_baseline));
  return STEP_DONE;
}

// ------------------------------------------------------------------------------ READING

// BASELINE -> READING: the accumulator starts from the baseline; the IMU measures the reading.
void reading_enter_measure() {
  LOG("reading: now up to %.0f s, eyes closed, still. After %.0f s, open your eyes and "
      "double-blink to seal it; otherwise it seals on the timer.",
      (double)DSP_READING_SECONDS, (double)DSP_MIN_READING_SECONDS);
  g_reading_accumulator.begin(g_baseline);
  g_status.clean_windows = 0;
  g_status.total_windows = 0;
  motion_reset(g_motion_reading);
  g_motion_target = &g_motion_reading;
  restart_state_clock();
}

// READING: DONE once sealed - by the timer, or by a seal request accepted earlier.
StepResult reading_measure_step() {
  collect();
  g_status.remaining_s = DSP_READING_SECONDS - g_status.elapsed_s;
  if (g_seal_source == nullptr && g_status.elapsed_s >= DSP_READING_SECONDS) {
    g_seal_source = "timer";
  }
  if (g_seal_source == nullptr) {
    return STEP_RUNNING;
  }
  // Sealed: stop measuring before anything moves.
  ads_stop_stream();
  g_motion_target = nullptr;
  return STEP_DONE;
}

// Only records who asked; reading_measure_step() acts on it on its next pass.
bool reading_request_seal(const char *source) {
  if (g_state != STATE_READING) {
    return false;
  }
  if (state_elapsed_s() < DSP_MIN_READING_SECONDS) {
    if (!g_said_too_early) {
      g_said_too_early = true;
      LOG("reading: too early to seal - %.0f s of %.0f. Close your eyes and hold still.",
          (double)state_elapsed_s(), (double)DSP_MIN_READING_SECONDS);
    }
    return false;
  }
  if (g_seal_source == nullptr) {
    g_seal_source = source ? source : "seal";
  }
  return true;
}

// ------------------------------------------------------------------------------- REVEAL

// READING -> REVEAL: features from the accumulator, a card from dsp::choose_card(), logged.
bool reading_enter_reveal() {
  g_reading_features.valid = false;
  if (!g_reading_accumulator.finalize(g_reading_features, motion_rms(g_motion_reading),
                              motion_rms(g_motion_baseline))) {
    fail("no clean windows in the reading - too much movement or poor contact");
    return false;
  }
  if (!dsp::choose_card(g_reading_features, g_result)) {
    fail("the card could not be chosen");
    return false;
  }

  char line[192];
  g_reading_features.summary_line(line, sizeof(line));
  LOG("reading: %s", line);
  g_reading_features.quality_note(line, sizeof(line));
  LOG("reading: %s, sealed by %s", line, g_seal_source);
  LOG("card: %s", g_result.display);
  LOG("why: %s", g_result.explanation);

  g_reveal_step = REVEAL_POWER;
  g_reveal_step_ms = millis();
  restart_state_clock();
  return true;
}

// REVEAL: one RevealStep per call.
//
// Each case does one thing and moves to the next once its motion has finished, so the
// wings, the fans and the eye never move at the same time and nothing moves while the
// panel refreshes.
StepResult reading_reveal_step() {
  g_status.elapsed_s = state_elapsed_s();
  g_status.remaining_s = 0.0f;
  const bool moving = actuators_motion_in_progress();

  switch (g_reveal_step) {
    case REVEAL_POWER: {
      // The actuator rail only ever comes up here. If it may not - a weak bank, a latched
      // fault - the card still goes up: a reading is not lost because the mechanism
      // cannot move.
      if (power_actuators_allowed() && power_actuators_enable(g_state)) {
        actuators_outputs_enable();
        g_actuators_powered = true;
        // One stone for a suit; all four for a Major, which belongs to no suit.
        if (g_result.card.major) {
          for (uint8_t i = 0; i < dsp::SUIT_COUNT; i++) {
            actuators_stone(SUIT_STONE[i], true, g_state);
          }
        } else if (g_result.drawn_suit < dsp::SUIT_COUNT) {
          actuators_stone(SUIT_STONE[g_result.drawn_suit], true, g_state);
        }
        g_reveal_step = REVEAL_WINGS;
      } else {
        LOG("reveal: actuators not available (%s) - the card goes up anyway",
            power_fault_name(power_fault()));
        g_reveal_step = REVEAL_PANEL;
      }
      break;
    }
    case REVEAL_WINGS:
      if (moving || millis() - g_reveal_step_ms < WING_START_STAGGER_MS) {
        return STEP_RUNNING;
      }
      actuators_wings(WINGS_SWING_IN, g_state);  // the right wing first, the left 30 ms behind
      g_reveal_step = REVEAL_FANS;
      break;
    case REVEAL_FANS:
      // The fans open only once both wings are across the eye.
      if (moving) return STEP_RUNNING;
      actuators_wings(WINGS_FAN_SPREAD, g_state);
      g_reveal_step = REVEAL_EYE;
      break;
    case REVEAL_EYE:
      // Wings and eye never move in the same frame, so the eye waits for the wings.
      // Open, looking EYE_REVEAL_LOOK_DEG (centred): README.md, "The third eye as worn", "Poses".
      if (moving) return STEP_RUNNING;
      actuators_eye_pose(actuators_eye_reveal_pose(), g_state);
      g_reveal_step = REVEAL_PANEL;
      break;
    case REVEAL_PANEL:
      // Never a wing move during a refresh. epd_show() blocks for the whole refresh.
      if (moving) return STEP_RUNNING;
      LOG("reveal: refreshing the panel, about 33 s");
      if (!epd_show(state_may_refresh_panel(g_state), draw_card)) {
        LOG("reveal: the panel did not refresh");
      }
      g_reveal_step = REVEAL_DWELL;
      break;
    case REVEAL_DWELL:
      if (millis() - g_reveal_step_ms < REVEAL_DWELL_MS) {
        return STEP_RUNNING;
      }
      if (g_actuators_powered) {
        actuators_stones_all_off();
        actuators_wings(WINGS_FAN_FOLD, g_state);  // closing: the fans fold first
      }
      g_reveal_step = g_actuators_powered ? REVEAL_FOLD : REVEAL_CLOSE;
      break;
    case REVEAL_FOLD:
      if (moving) return STEP_RUNNING;
      actuators_wings(WINGS_SWING_OUT, g_state);  // then the left (front) wing swings out first
      g_reveal_step = REVEAL_CLOSE;
      break;
    case REVEAL_CLOSE:
      if (moving) return STEP_RUNNING;
      go_quiet();
      if (!REVEAL_CLAIM_AFTER_CARD) {
        LOG("reading: done. The card stays on the panel with no power at all.");
        return STEP_DONE;
      }
      g_reveal_step = REVEAL_CLAIM;
      break;
    case REVEAL_CLAIM:
      // The card has had the panel to itself and the mechanism is back at rest. What
      // the bands actually did is the only thing the crown can honestly state, and it
      // cannot sit under the card - the card fills the panel. So it replaces it, and is
      // what the pendant is still showing when someone picks it up later. The card's
      // name is at the top of it, so nothing about the draw is lost.
      //
      // Nothing is moving and the rail is down, so this refresh is as quiet as the
      // first one. If it fails, the card stays up, which is the better failure.
      LOG("reveal: the claim, refreshing - about 33 s");
      if (!epd_show(state_may_refresh_panel(g_state), draw_claim)) {
        LOG("reveal: the claim did not go up - the card stays");
      }
      LOG("reading: done. The claim stays on the panel with no power at all.");
      return STEP_DONE;
  }
  g_reveal_step_ms = millis();  // the step changed: time the next one from now
  return STEP_RUNNING;
}

// -------------------------------------------------------------------------------- abort

// From outside the state machine's steps: the console's `stop`, or main.cpp on a supply fault.
void reading_stop(const char *why) { fail(why ? why : "stopped"); }

// ------------------------------------------------------------------- for the console
//
// Read-only views of the session, for the console's `status` and friends.

const ReadingStatus &reading_status() { return g_status; }
const dsp::BaselineStats *reading_baseline() { return g_baseline.valid ? &g_baseline : nullptr; }
const dsp::StateFeatures *reading_features() { return g_reading_features.valid ? &g_reading_features : nullptr; }
const dsp::Reading *reading_card() { return g_result.valid ? &g_result : nullptr; }
const dsp::Window *reading_last_window() { return g_window_ready ? &g_latest_window : nullptr; }

const dsp::BlinkStream *reading_blinks() { return g_blink_detector_ready ? &g_blink_detector : nullptr; }

// -- the panel's two screens ----------------------------------------------------------
//
// The reveal puts the card up. The claim is the same reading said in dB, and it is a
// screen of its own because the card art fills the panel and leaves no margin for it.
// Both refresh in place and take about 33 s, and neither is allowed during a reading.

bool reading_show_card() {
  if (!g_result.valid) {
    return false;
  }
  return epd_show(state_may_refresh_panel(g_state), draw_card);
}

bool reading_show_claim() {
  if (!g_result.valid) {
    return false;
  }
  return epd_show(state_may_refresh_panel(g_state), draw_claim);
}
