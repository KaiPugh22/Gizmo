// The crown's state: what it is doing right now, and what that forbids.
//
// How it works:
//   - CrownState lists the six states (idle, contact, baseline, reading, reveal, fault).
//   - g_state holds the current one. main.cpp owns it: set_state() there is the only place
//     it changes, and every change is logged.
//   - The state_may_*() helpers below turn "what state are we in" into "is this allowed
//     now". The power, actuator and panel code ask them before doing anything noisy, so the
//     rules live in one place instead of being remembered by each driver.
//
// Inputs: the current state. Outputs: yes/no answers. No .cpp file: it is small enough to
// be inline. Used by main.cpp, power/, mechanism/, reading/, display/ and console/.
//
// Why the rules exist: the servos, stones and e-ink panel all put switching noise on the
// grounds next to the EEG front end, so nothing may move or refresh while the EEG is being
// measured. The rules are spread across netlist.txt section 3, design-decisions.md section 9
// and external-designs-review.md; every one is a requirement the hardware does not enforce
// on its own.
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

// Purpose: a short name for a state, for log lines and the console.
// Inputs:  a state.  Outputs: "idle", "contact", ... ("?" if out of range).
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

// Purpose: is the EEG being measured in this state? Then GND_MAIN has to stay quiet beside
//          the front end.
// Inputs:  a state.  Outputs: true for CONTACT, BASELINE and READING.
inline bool state_is_measuring(CrownState state) {
  return state == STATE_CONTACT || state == STATE_BASELINE || state == STATE_READING;
}

// Purpose: may the servos and stones be powered and moved in this state?
// Inputs:  a state.  Outputs: true only in IDLE and REVEAL.
//
// VACT off and no servo or stone during a measurement: ACT_EN must be low for every
// reading. The stones are dark then for the same reason - they are full on or full off
// only, never PWM-dimmed, so nothing on the board shows a reading in progress.
inline bool state_may_drive_actuators(CrownState state) {
  return state == STATE_IDLE || state == STATE_REVEAL;
}

// Purpose: may the e-ink panel refresh in this state?
// Inputs:  a state.  Outputs: false while measuring and in FAULT.
//
// Refresh stays outside readings. The panel's own booster switches during a refresh and
// returns through J5 pin 2 on GND_EEG, the front end's own ground.
//
// The stronger rule - hold EPD_RST low through readings - is in the docs as a
// requirement, but whether RST low actually powers this 2.9 in panel off is unverified
// (it did on the 1.54 in module). lib/crown_epd follows it and treats every RST release
// as a boot, which is correct either way.
inline bool state_may_refresh_panel(CrownState state) {
  return !state_is_measuring(state) && state != STATE_FAULT;
}
