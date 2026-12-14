// The console's commands that live outside console.cpp, so console.cpp's dispatcher can call them.
// Debug build only. Each takes the rest of the typed line (after the command word) and prints its
// result; none of them changes the crown's state.
//
//   eeg_commands.cpp        the ADS1299 front end and the IMU
//   mechanism_commands.cpp  servos, wings, eye, sweeps, stones, the bench jog
#pragma once

#include "mechanism/actuators.h"

namespace console_commands {

// ---- eeg_commands.cpp
void cmd_registers();                 // `reg`: read every ADS1299 register back
void cmd_self_test();                 // `self`: the chip's internal rail and test-signal checks
void cmd_stream(const char *arg);     // `stream [s]`: raw samples for a few seconds
void cmd_noise(const char *arg);      // `noise [s]`: noise per channel, in uV
void cmd_spectrum(const char *arg);   // `spec <ch> [s]`: one channel's spectrum
void cmd_raw(const char *arg);        // `raw [s]`: every sample, for the laptop tools
void cmd_bias(const char *arg);       // `bias ...`: the bias drive and which channels feed it
void cmd_lead_off();                  // `loff`: which electrodes are touching skin
void cmd_imu();                       // `imu`: one IMU sample

// ---- mechanism_commands.cpp
void cmd_move(ActGroup group, const char *args);  // `wing` / raw angles for one group
void cmd_wings(const char *args);                 // `wings in|spread|fold|out|rest|assemble|limits|release`
void cmd_eye(const char *args);                   // `eye look|centre|open|shut|roles|<angles>`
void cmd_eye_assemble();                          // `eye assemble`: sweep once, then hold at rest
void cmd_sweep(const char *args);                 // `sweep wings|eye|all|off`
void cmd_stone(const char *args);                 // `stone <1-4> on|off`
void cmd_jog(const char *args);                   // `jog <servo> <deg>|off|list`
void sweep_tick();                                // runs a sweep's next step; console_tick() calls it

}  // namespace console_commands
