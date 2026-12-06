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

#include "phase.h"

// ------------------------------------------------------- what the console reads from main
//
// main.cpp owns both of these. The console reports them, and moves the phase by hand when
// no reading is running; nothing else crosses between the two files.

// Which of the three addressable parts answered at boot.
struct BringUp {
  bool pca9685 = false;
  bool imu = false;
  bool ads = false;
};
extern BringUp g_found;
extern Phase g_phase;

#if BRINGUP_CONSOLE

// Prints the command list. Call once, after the boot sequence.
void console_begin();

// Runs whatever complete lines have arrived on the port. Call every loop pass.
void console_tick();

#else

inline void console_begin() {}
inline void console_tick() {}

#endif  // BRINGUP_CONSOLE
