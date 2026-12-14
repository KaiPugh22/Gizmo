// The IMU: how much the wearer's head is moving.
//
// Why the crown needs it: how still the wearer kept is one of the things the reading
// measures. reading.cpp samples the IMU every IMU_SAMPLE_INTERVAL_MS, builds an RMS
// movement figure for the baseline and for the reading, and the change between the two is
// one of the features the card is chosen from (crown_dsp, StateFeatures::movement_change_g).
// The gyro also feeds the blink detector.
//
// How it works: Adafruit's LSM6DS library does the register work. imu_begin() finds the
// part and sets its rate and ranges; imu_read() takes one sample and converts it from the
// library's SI units (m/s^2, rad/s) to the g and degrees per second the reading uses.
//
// Inputs: the I2C bus. Outputs: ImuSample values. Called by main.cpp (begin), reading.cpp
// (every sample) and the debug console's `imu` command.
#pragma once

#include <stdint.h>

// U16, an LSM6DS3TR-C at 0x6A on the main I2C bus, driven by Adafruit's LSM6DS library.
// Its CS is tied high to 3V3_MCU in copper, which is what puts it in I2C mode.
//
// One sample of head movement, in the units the reading uses.
struct ImuSample {
  float ax_g, ay_g, az_g;        // acceleration, in g (1 g is gravity)
  float gx_dps, gy_dps, gz_dps;  // rotation, degrees per second
};

// Purpose: find the IMU and set it up for slow postural movement: 52 Hz, +/-2 g, +/-250 dps.
// Inputs:  none.  Outputs: false if nothing answers at LSM6DS3_ADDR.
bool imu_begin();

// Purpose: read one sample.
// Inputs:  where to put it.  Outputs: the sample in g and deg/s; false if the IMU did not
//          start or the read failed (the sample is then left unchanged).
bool imu_read(ImuSample *out);

// Purpose: one number for "how much is the head moving".
// Inputs:  a sample.  Outputs: how far the acceleration's size is from 1 g, in g - zero
//          when the head is perfectly still, whichever way it is tilted.
float imu_movement_g(const ImuSample &sample);
