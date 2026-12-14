// Hobby servos driven straight from MCU pins, for servos that have no PCA9685 channel.
//
// A thin layer over the core's HardwarePWM (Adafruit nRF52). Each servo gets a PWM module of its own, set
// up once at begin() while that module is still disabled, and its pin is never moved on or off a running
// module afterwards. That is the point of the file: the core's own Servo library puts every servo on ONE
// shared module and adds/removes pins on it while it runs, and HardwarePWM restarts the module on every such
// change with the new channel's word at 0 (a constant-high output) - so starting or stopping one servo
// glitches every other one on that module (review 2026-12-14, CREDITS.md, "Upstream libraries").
//
// The pulse: 1 MHz (the /16 prescaler), top 20000, so 50 Hz in 1 us steps.
//
// Two ways to stop, because a pulse cut short mid-period is a short command - one frame of "go toward 0":
//   - pin_servo_off(): limp, cleanly. The word goes to 0, which takes effect at the next period boundary and
//     holds the pin low from then on; the module keeps running, so nothing is cut short.
//   - pin_servo_stop(): now. The module is disabled at once and the pin goes back to its GPIO latch, low.
//     For the hard kill, a brownout and a dead rail, where at once matters more than a clean edge.
// Either way a servo that is not being pulsed has its pin driven LOW: never floating, and never high into a
// servo whose rail is down.
//
// This is the part, not a policy: when a servo may move, and which servo is which limb, belong to the
// application (src/actuators.cpp on the crown).
#pragma once

#include <stdint.h>

constexpr uint8_t PIN_SERVO_MAX = 4;

struct PinServoConfig {
  uint8_t pins[PIN_SERVO_MAX] = {0, 0, 0, 0};
  uint8_t count = 0;
  // The pulse limits that map 0 to 180 degrees. Give the same pair as any other servo driver on the
  // board, so an angle means the same pulse whichever driver sends it.
  uint16_t servo_min_us = 500;
  uint16_t servo_max_us = 2400;
};

// Claims one free PWM module per servo and puts its pin on it, all while the modules are disabled. Every
// pin ends up an output driven LOW. False if there were not enough free modules (those servos never pulse).
bool pin_servo_begin(const PinServoConfig &config);

// Start (or change) the pulses on servo `index` at `degrees` (0 to 180, held to that). False if the index
// is out of range or begin() could not give it a module.
bool pin_servo_pulse(uint8_t index, int16_t degrees);

// Limp, cleanly: no more pulses from the next period on, pin low.
void pin_servo_off(uint8_t index);

// Limp, now: module disabled at once, pin low.
void pin_servo_stop(uint8_t index);
void pin_servo_all_stop();

// True while servo `index` is being pulsed.
bool pin_servo_active(uint8_t index);

// The pulse width for an angle, through servo_min_us/servo_max_us. Pure.
uint16_t pin_servo_angle_to_us(int16_t degrees);
