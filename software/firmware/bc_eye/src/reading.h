// The reading session: contact, baseline, reading, seal, reveal.
//
// A port of software/crown/session.py onto the board, driving crown_dsp. The five phases and every
// threshold in them come from config.yaml through dsp_params.h; what is added here is the
// hardware's own order of events - the front end's settling time, the actuator rail
// coming up only for the reveal, and the panel refreshing only once nothing is moving.
//
// The claim this makes, and the only one: it measures how the wearer's own bands moved
// against their own baseline a minute earlier, and how still they held. It does not read
// a thought, a mood or an intention, and every reading carries a line saying in dB what
// it did measure - including when the honest answer is that nothing moved.
#pragma once

#include <stdint.h>

#include <crown_dsp.h>
#include "phase.h"

enum ReadingState : uint8_t {
  READING_OFF = 0,  // nothing running
  READING_CONTACT,  // waiting for electrode contact to settle
  READING_BASELINE,
  READING_MEASURE,  // the reading itself
  READING_REVEAL,   // the card goes up and the mechanism moves
  READING_DONE,
  READING_FAILED,
};

const char *reading_state_name(ReadingState state);

struct ReadingStatus {
  ReadingState state = READING_OFF;
  float elapsed_s = 0.0f;    // in the current phase
  float remaining_s = 0.0f;  // ...and what is left of it, where it is bounded
  float clean_share = 0.0f;  // the contact gate's rolling share of usable windows
  uint16_t clean_windows = 0;
  uint16_t total_windows = 0;
  float quality = 0.0f;  // the last window's mean contact score
  uint32_t missed_samples = 0;
  uint32_t blinks = 0;   // blinks seen since the session started
  uint32_t doubles = 0;  // ...and how many of them paired into the seal gesture
  float blink_rate_per_min = 0.0f;
  const char *failure = nullptr;
};

// Sets up the pipeline for the ADS1299's sample rate. False when there are no generated
// filter coefficients for it, or the window does not fit the fixed buffers - both of
// which would otherwise give plausible, wrong numbers.
bool reading_begin();

// Start a session. False if one is already running, or the front end is not there.
bool reading_start();

// Stop now and say why. Safe at any point: it brings the actuators down in the right
// order first.
void reading_abort(const char *why);

// Call every loop pass. Drains the DRDY queue into the pipeline, advances the phases, and
// returns the phase the rest of the firmware must be in.
Phase reading_tick();

bool reading_active();
Phase reading_phase();
const ReadingStatus &reading_status();

// Null until the phase that produces them.
const dsp::BaselineStats *reading_baseline();
const dsp::StateFeatures *reading_features();
const dsp::Reading *reading_card();
const dsp::Window *reading_last_window();

// Put the last reading's card, or the measurement behind it, back on the panel.
//
// The reveal shows the card. The claim - what the bands actually did, in dB - is a
// second screen rather than part of the card, because a 128 x 296 card fills a
// 128 x 296 panel and there is no margin left to put it in. False when there is no
// reading yet, or the panel may not refresh in this phase. Each one costs a full
// refresh, about 33 s.
bool reading_show_card();
bool reading_show_claim();

// The blink detector, for the console's rate and rejection counts. Null when there are no
// detection-band coefficients for the sample rate.
const dsp::BlinkStream *reading_blinks();

// Close the reading now, if it has run for config.yaml's min_reading_seconds. Sealing is
// a transition rather than a phase: the reading goes straight to the reveal.
//
// Two blinks in quick succession call this - the deliberate gesture, from the
// reference-free detector in dsp_blinks. Not from the amplitude detector in
// dsp_artefacts: that one is deliberately sensitive because its job is rejecting band
// power windows, and acting on it would let one loose electrode end a reading.
bool reading_seal_now(const char *source);
