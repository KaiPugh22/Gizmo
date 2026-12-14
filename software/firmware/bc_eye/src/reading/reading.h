// The reading session: contact, baseline, reading, seal, reveal.
//
// A port of software/crown/session.py onto the board, driving crown_dsp. The steps of a session
// and every threshold in them come from config.yaml through dsp_params.h; what is added here is the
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
#include "crown_state.h"

// A word on names: "state" in this file means the crown's CrownState (crown_state.h) - CONTACT,
// BASELINE, READING, REVEAL. dsp::StateFeatures is something else: crown_dsp's summary of the
// wearer's band powers during the READING state, which is what the card is chosen from.

// What one step of a state reports back to the state machine in main.cpp.
enum StepResult : uint8_t {
  STEP_RUNNING = 0,  // stay in this state and call the step again next loop pass
  STEP_DONE,         // this state has finished: move on to the next one
  STEP_FAILED,       // the reading cannot go on; the reason is already logged and the
                     // actuators are already quiet, so the crown can go back to idle
};

// Numbers about the session so far, for the console's `status` command.
struct ReadingStatus {
  float elapsed_s = 0.0f;    // in the current state
  float remaining_s = 0.0f;  // ...and what is left of it, where it is bounded
  float clean_share = 0.0f;  // the contact gate's rolling share of usable windows
  uint16_t clean_windows = 0;
  uint16_t total_windows = 0;
  float quality = 0.0f;  // the last window's mean contact score
  uint32_t missed_samples = 0;
  uint32_t blinks = 0;   // blinks seen since the session started
  uint32_t doubles = 0;  // ...and how many of them paired into the seal gesture
  float blink_rate_per_min = 0.0f;
  const char *failure = nullptr;  // why the last reading stopped early, if it did
};

// Purpose: set up the signal pipeline and the blink detector, once at boot.
// Inputs: ADS_SAMPLE_RATE_HZ and the montage in config.h.  Outputs: true if a reading can run.
//
// Sets up the pipeline for the ADS1299's sample rate. False when there are no generated
// filter coefficients for it, or the window does not fit the fixed buffers - both of
// which would otherwise give plausible, wrong numbers.
bool reading_begin();

// ---------------------------------------------------------------- one function per state
//
// main.cpp owns the state (g_state) and is the only place it changes. For each state it
// calls the matching reading_*_step() once per loop pass; when a step returns STEP_DONE
// it calls the next state's reading_enter_*() and then moves the state on. Nothing in
// reading.cpp changes the state itself.
//
//   IDLE --enter_contact--> CONTACT --enter_baseline--> BASELINE --enter_measure-->
//   READING --enter_reveal--> REVEAL --> IDLE         (any STEP_FAILED --> IDLE)

// IDLE -> CONTACT. Brings the actuators down, clears the last session and starts the EEG
// stream. False (and nothing started) if the pipeline or the front end is not there.
bool reading_enter_contact();

// CONTACT: waits until enough recent windows are clean. DONE when contact has settled,
// FAILED after config.yaml's quality_timeout_s.
StepResult reading_contact_step();

// CONTACT -> BASELINE: starts collecting the wearer's own resting band powers.
void reading_enter_baseline();

// BASELINE: DONE after baseline_seconds (or when the collector is full), FAILED if too
// few windows were clean to make a baseline from.
StepResult reading_baseline_step();

// BASELINE -> READING: starts accumulating the reading's band powers against the baseline.
void reading_enter_measure();

// READING: DONE when the reading is sealed - by the timer at reading_seconds, or earlier
// by reading_request_seal(). The EEG stream is stopped before it returns DONE.
StepResult reading_measure_step();

// READING -> REVEAL: turns the accumulated features into a card. False (and the reason
// logged) if there were no clean windows or no card could be chosen.
bool reading_enter_reveal();

// REVEAL: one mechanism or panel action at a time - rail up, stones, wings, fans, eye,
// the card on the panel, a dwell, fold away, rail down, then the claim screen. DONE once
// the claim is on the panel and everything is powered down.
StepResult reading_reveal_step();

// Stop the session now, from any state, and say why. Brings the actuators down in the
// right order first. The caller (main.cpp) then returns the state to IDLE or FAULT.
void reading_stop(const char *why);

// Ask for the reading to be sealed early. Only accepted in the READING state and after
// config.yaml's min_reading_seconds; the next reading_measure_step() then returns DONE.
//
// Two blinks in quick succession call this - the deliberate gesture, from the
// reference-free detector in dsp_blinks - and so does the console's `seal`. Not from the
// amplitude detector in dsp_artefacts: that one is deliberately sensitive because its job
// is rejecting band power windows, and acting on it would let one loose electrode end a
// reading.
bool reading_request_seal(const char *source);

// The numbers above, for the console's `status`. Always valid; zeros before the first reading.
const ReadingStatus &reading_status();

// What each stage produced, for the console to print: the wearer's baseline, the reading's
// features, the chosen card and the most recent window. Null until the state that produces them.
const dsp::BaselineStats *reading_baseline();
const dsp::StateFeatures *reading_features();
const dsp::Reading *reading_card();
const dsp::Window *reading_last_window();

// Put the last reading's card, or the measurement behind it, back on the panel.
//
// The reveal shows the card. The claim - what the bands actually did, in dB - is a
// second screen rather than part of the card, because a 128 x 296 card fills a
// 128 x 296 panel and there is no margin left to put it in. False when there is no
// reading yet, or the panel may not refresh in this state. Each one costs a full
// refresh, about 33 s.
bool reading_show_card();
bool reading_show_claim();

// The blink detector, for the console's rate and rejection counts. Null when there are no
// detection-band coefficients for the sample rate.
const dsp::BlinkStream *reading_blinks();
