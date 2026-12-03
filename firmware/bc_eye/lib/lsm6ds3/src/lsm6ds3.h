// ST LSM6DS3TR-C, accelerometer and gyroscope, over I2C.
//
// A thin layer over Adafruit_LSM6DS (BSD): the configuration this board wants, the units
// the crown uses and the INT1 pin. See ../../../CREDITS.md.
//
// Set up for slow postural movement, not for taps: 52 Hz on both, the lowest full scales,
// block data update so a sample is never half old, and register auto-increment so the six
// axes come back in one transfer.
//
// The gyro has a particular job. On forehead electrodes a head turn and a blink look
// alike, and rotation is what separates them: resting is 1-3 deg/s, a deliberate turn is
// 30 and more.
//
// Which pins and which bus are the board's business, not this driver's - pass them in
// through Lsm6ds3Config. The part's CS line has to be tied high for I2C mode, which is a
// wiring matter and not something this code can do anything about.
#pragma once

#include <Arduino.h>
#include <Wire.h>
#include <stdint.h>

struct Lsm6ds3Config {
  uint8_t address = 0x6A;    // 0x6A with SDO/SA0 low, 0x6B with it high
  uint8_t who_am_i = 0x6A;   // WHO_AM_I reads 0x6A on the TR-C
  int int1_pin = -1;         // -1 when INT1 is not wired to anything
  TwoWire *wire = &Wire;
};

struct Lsm6ds3Sample {
  float ax_g;
  float ay_g;
  float az_g;
  // Head rotation, degrees per second.
  float gx_dps;
  float gy_dps;
  float gz_dps;
};

// Checks WHO_AM_I, then writes CTRL3_C, CTRL1_XL, CTRL2_G and INT1_CTRL. False if the
// part does not answer with the expected id or any write fails.
bool lsm6ds3_begin(const Lsm6ds3Config &config);

// Reads all six axes in one twelve-byte transfer. False on an I2C error.
bool lsm6ds3_read(Lsm6ds3Sample *out);

// Magnitude of the acceleration vector less 1 g: roughly "how much is this person
// moving", which is what a postural measure wants.
float lsm6ds3_movement_g(const Lsm6ds3Sample &sample);

// Accelerometer data-ready, when INT1 is wired. False when int1_pin is -1.
bool lsm6ds3_int1_asserted();

// 0 if the part does not answer. Safe to call before lsm6ds3_begin(), in which case it
// asks at the default address on the default bus.
uint8_t lsm6ds3_who_am_i();
