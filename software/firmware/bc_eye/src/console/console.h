// The bench console: a command line on USB that drives each part of the board on its own.
//
// WHICH BUILD. The console only exists in the debug build, env:bc_eye_debug (BRINGUP_CONSOLE=1).
// In the crown build, env:bc_eye (BRINGUP_CONSOLE=0), console.cpp compiles to nothing, the two
// functions at the bottom of this file become empty, and USB stays off.
//
// WHY THERE ARE TWO BUILDS. The worn crown must not have USB live: a laptop cable to someone's
// head is a wearer-safety risk (netlist section 6, the one wearer rule: J6 out and the crown off
// the head before USB goes in), and a running USB peripheral is noise beside the EEG front end
// (netlist section 7, FIRMWARE). But bench work - bring-up, servo limits, calibration captures -
// needs a way to talk to the board. So the debug build is the SAME firmware (same main.cpp,
// same state machine, same drivers) plus three things:
//   1. this console, read every loop pass by console_tick();
//   2. LOG() output over USB (lib/crown_log; it compiles away in the crown build);
//   3. readings start when `read` is typed, instead of automatically (main.cpp,
//      AUTO_START_READINGS).
//
// HOW IT TALKS TO MAIN. The console never sets the crown's state itself. It reads g_state and
// g_parts_found, and asks main.cpp's state machine to start or stop a reading through
// request_reading_start() / request_reading_stop(), which main.cpp defines. Every command that
// moves or powers something goes through the same power.cpp / actuators.cpp checks as the
// reading does, so the console cannot break a rule the crown build keeps.
#pragma once

#include <crown_log.h>  // for BRINGUP_CONSOLE, which defaults to 0 there

#include "crown_state.h"

// ------------------------------------------------------- what the console shares with main
//
// main.cpp owns these. The console reports what answered at boot, and asks the state
// machine to start or stop a reading; it never changes the state itself.

// Which of the three addressable parts answered at boot.
struct PartsFound {
  bool pca9685 = false;
  bool imu = false;
  bool ads = false;
};
extern PartsFound g_parts_found;

// Ask main.cpp's state machine to start a reading on its next pass. False (and the reason
// logged) if one is already running or the crown is in FAULT.
bool request_reading_start();

// Ask it to stop the running reading, for the reason given. Ignored when nothing is running.
void request_reading_stop(const char *why);

#if BRINGUP_CONSOLE

// Purpose: print the command list.  Inputs: none.  Outputs: the help text on USB.
// Call once, after the boot sequence.
void console_begin();

// Purpose: run whatever complete lines have arrived on the port, and step a running servo
// sweep.  Inputs: none (reads Serial).  Outputs: whatever the commands print or move.
// Call every loop pass.
void console_tick();

#else

// The crown build: no console, so these do nothing and main.cpp's calls cost nothing.
inline void console_begin() {}
inline void console_tick() {}

#endif  // BRINGUP_CONSOLE
