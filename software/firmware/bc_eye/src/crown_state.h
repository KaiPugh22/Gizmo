// What the crown is doing, and what that forbids.
//
// The rules below are spread across netlist.txt section 3, design-decisions.md section 9
// and external-designs-review.md. They are collected here so no driver has to remember
// them: each one asks state_may_*() and gets a single answer. Every one of them is a
// requirement the hardware does not enforce on its own.
#pragma once

#include <stdint.h>

enum CrownState : uint8_t {
  // Nothing measured, nothing moving. Actuators and the panel are both free.
  STATE_IDLE = 0,
  // Judging electrode contact. The front end is live, so the quiet rules already apply.
  STATE_CONTACT,
  // Measuring the wearer's own baseline. Quiet.
  STATE_BASELINE,
  // The reading itself. Quiet.
  STATE_READING,
  // The card goes up and the mechanism moves. Nothing is being measured.
  STATE_REVEAL,
  // Something load-bearing failed and latched. Actuators stay dead until a power cycle.
  STATE_FAULT,
};

// The crown's one state. Defined in main.cpp, and only main.cpp's set_state() changes it:
// every other file reads it, to ask the rules below whether something is allowed now.
extern CrownState g_state;

// Inline, so this header needs no .cpp of its own: one switch over an enum is not worth
// a translation unit.
inline const char *state_name(CrownState state) {
  switch (state) {
    case STATE_IDLE: return "idle";
    case STATE_CONTACT: return "contact";
    case STATE_BASELINE: return "baseline";
    case STATE_READING: return "reading";
    case STATE_REVEAL: return "reveal";
    case STATE_FAULT: return "fault";
  }
  return "?";
}

// A measurement is in progress, so GND_MAIN has to stay quiet beside the front end.
inline bool state_is_measuring(CrownState state) {
  return state == STATE_CONTACT || state == STATE_BASELINE || state == STATE_READING;
}

// VACT off and no servo or stone during a measurement: ACT_EN must be low for every
// reading. The stones are dark then for the same reason - they are full on or full off
// only, never PWM-dimmed, so nothing on the board shows a reading in progress.
inline bool state_may_drive_actuators(CrownState state) {
  return state == STATE_IDLE || state == STATE_REVEAL;
}

// Refresh stays outside readings. The panel's own booster switches during a refresh and
// returns through J5 pin 2 on GND_EEG, the front end's own ground.
//
// The stronger rule - hold EPD_RST low through readings - is in the docs as a
// requirement, but whether RST low actually powers this 2.9 in panel off is unverified
// (it did on the 1.54 in module). epd.cpp follows it and treats every RST release as a
// boot, which is correct either way.
inline bool state_may_refresh_panel(CrownState state) {
  return !state_is_measuring(state) && state != STATE_FAULT;
}
