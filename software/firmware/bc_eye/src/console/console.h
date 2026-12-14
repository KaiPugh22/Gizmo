// The bench console: a command line on USB CDC that drives each part of the board on its
// own, the day the board arrives.
//
// None of this runs on a crown that anyone is wearing. The worn build - env:bc_eye_worn,
// BRINGUP_CONSOLE=0 - compiles the whole of console.cpp away and leaves the USB peripheral
// off (netlist section 7, FIRMWARE), so main.cpp and the drivers under lib/ are then the
// entire firmware. That is the point of the split: what is strictly necessary is in
// main.cpp, and everything here is bench equipment.
//
// Being bench equipment, the one wearer rule applies to it (netlist section 6): it talks
// over USB on J1, so J6 comes out and the crown comes off the head first.
#pragma once

#include <crown_log.h>  // for BRINGUP_CONSOLE, which defaults to 0 there

#include "crown_state.h"

// ------------------------------------------------------- what the console shares with main
//
// main.cpp owns these. The console reports what answered at boot, and asks the state
// machine to start or stop a reading; it never changes the state itself.

// Which of the three addressable parts answered at boot.
struct BringUp {
  bool pca9685 = false;
  bool imu = false;
  bool ads = false;
};
extern BringUp g_found;

// Ask main.cpp's state machine to start a reading on its next pass. False (and the reason
// logged) if one is already running or the crown is in FAULT.
bool request_reading_start();

// Ask it to stop the running reading, for the reason given. Ignored when nothing is running.
void request_reading_stop(const char *why);

#if BRINGUP_CONSOLE

// Prints the command list. Call once, after the boot sequence.
void console_begin();

// Runs whatever complete lines have arrived on the port. Call every loop pass.
void console_tick();

#else

inline void console_begin() {}
inline void console_tick() {}

#endif  // BRINGUP_CONSOLE
