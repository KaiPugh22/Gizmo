// What the crown is doing, and what that forbids.
//
// The rules below are spread across netlist.txt section 3, design-decisions.md section 9
// and external-designs-review.md. They are collected here so no driver has to remember
// them: each one asks phase_may_*() and gets a single answer. Every one of them is a
// requirement the hardware does not enforce on its own.
#pragma once

#include <stdint.h>

enum Phase : uint8_t {
  // Nothing measured, nothing moving. Actuators and the panel are both free.
  PHASE_IDLE = 0,
  // Judging electrode contact. The front end is live, so the quiet rules already apply.
  PHASE_CONTACT,
  // Measuring the wearer's own baseline. Quiet.
  PHASE_BASELINE,
  // The reading itself. Quiet.
  PHASE_READING,
  // The card goes up and the mechanism moves. Nothing is being measured.
  PHASE_REVEAL,
  // Something load-bearing failed and latched. Actuators stay dead until a power cycle.
  PHASE_FAULT,
};

// The crown's one phase. Defined in main.cpp, and only main.cpp's set_phase() changes it:
// every other file reads it, to ask the rules below whether something is allowed now.
extern Phase g_phase;

// Inline, so this header needs no .cpp of its own: one switch over an enum is not worth
// a translation unit.
inline const char *phase_name(Phase phase) {
  switch (phase) {
    case PHASE_IDLE: return "idle";
    case PHASE_CONTACT: return "contact";
    case PHASE_BASELINE: return "baseline";
    case PHASE_READING: return "reading";
    case PHASE_REVEAL: return "reveal";
    case PHASE_FAULT: return "fault";
  }
  return "?";
}

// A measurement is in progress, so GND_MAIN has to stay quiet beside the front end.
inline bool phase_is_measuring(Phase phase) {
  return phase == PHASE_CONTACT || phase == PHASE_BASELINE || phase == PHASE_READING;
}

// VACT off and no servo or stone during a measurement: ACT_EN must be low for every
// reading. The stones are dark then for the same reason - they are full on or full off
// only, never PWM-dimmed, so nothing on the board shows a reading in progress.
inline bool phase_may_drive_actuators(Phase phase) {
  return phase == PHASE_IDLE || phase == PHASE_REVEAL;
}

// Refresh stays outside readings. The panel's own booster switches during a refresh and
// returns through J5 pin 2 on GND_EEG, the front end's own ground.
//
// The stronger rule - hold EPD_RST low through readings - is in the docs as a
// requirement, but whether RST low actually powers this 2.9 in panel off is unverified
// (it did on the 1.54 in module). epd.cpp follows it and treats every RST release as a
// boot, which is correct either way.
inline bool phase_may_refresh_panel(Phase phase) {
  return !phase_is_measuring(phase) && phase != PHASE_FAULT;
}
