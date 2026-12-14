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

// Finds the IMU and sets it up for slow postural movement: 52 Hz, +/-2 g, +/-250 dps.
// False if nothing answers at LSM6DS3_ADDR.
bool imu_begin();

// Reads one sample. False if the IMU did not start or the read failed.
bool imu_read(ImuSample *out);

// How far the acceleration's size is from 1 g: zero when the head is perfectly still.
float imu_movement_g(const ImuSample &sample);
