// NXP PCA9685, sixteen channels of PWM over I2C.
//
// A thin layer over Adafruit_PWMServoDriver (BSD). The bus clear, the general-call
// software reset and the full-off read-back stay here: that library has none of the three,
// and the boot order needs all three. See ../../../CREDITS.md.
//
// This is the part, not a policy. How many servos may start at once, which channel is
// which limb and when a load is allowed to move at all are the application's business -
// see src/actuators.cpp on the crown for what that looks like.
//
// What the driver does own is a start-up order that cannot leave an output live: a bus
// clear if SDA is stuck, a general-call software reset, the prescaler written with the
// oscillator asleep as the part requires, then every channel written full-off and read
// back before anything releases OE. A write that silently failed there would mean a servo
// twitching the moment the outputs come up.
//
// OE is driven but never configured here: its direction belongs to whoever owns the hard
// kill, which on a board with a supply watch is that watch, and it must already have put
// the pin high before this driver runs.
#pragma once

#include <Arduino.h>
#include <Wire.h>
#include <stdint.h>

struct Pca9685Config {
  uint8_t address = 0x40;
  TwoWire *wire = &Wire;
  uint32_t i2c_hz = 400000;
  // SDA and SCL, for the nine-clock bus clear before the bus is claimed. -1 skips it.
  int sda_pin = -1;
  int scl_pin = -1;
  // Active-low output enable. -1 if it is tied low in copper.
  int oe_pin = -1;
  uint32_t frame_hz = 50;
  // The servo pulse limits that map 0 to 180 degrees onto a frame.
  uint16_t servo_min_us = 500;
  uint16_t servo_max_us = 2400;
};

// Bus clear, Wire.begin(), the software reset, MODE2, the prescaler, all channels full
// off, and a read-back of all sixteen. Leaves the outputs still disabled.
bool pca9685_begin(const Pca9685Config &config);

// Writes the device registers again, without touching the bus pins. Needed after a
// brownout: the part only resets below 0.2 V, so a dip can leave it with stale registers
// and the outputs it had before.
bool pca9685_reinit();

// OE low. Every channel is full-off after begin(), so nothing moves until asked.
void pca9685_outputs_enable();

// OE high: the hard kill. It takes effect in the part's output stage, so it does not
// depend on I2C working.
void pca9685_outputs_disable();
bool pca9685_outputs_enabled();

// Full off and full on, through the LEDn full-off and full-on bits rather than a duty
// cycle, so a switched load is never dimmed.
bool pca9685_channel_full_off(uint8_t channel);
bool pca9685_channel_full_on(uint8_t channel);

// A servo pulse of `width_counts`, phase-shifted by channel so the pulses do not all rise
// on the same count: sixteen rising together is sixteen start surges on one edge.
bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts);

// Degrees to pulse counts, through servo_min_us/servo_max_us and frame_hz. Pure, so a
// caller may convert when it queues a move and fire the counts later.
uint16_t pca9685_angle_to_counts(int16_t degrees);

// Last I2C error, 0 if none. Wire's endTransmission() codes, plus 0xFF for a short read.
uint8_t pca9685_last_error();
