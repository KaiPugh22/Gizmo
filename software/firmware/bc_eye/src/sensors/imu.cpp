// The IMU, through Adafruit's LSM6DS library: see imu.h.
#include "sensors/imu.h"

#include <Adafruit_LSM6DS3TRC.h>
#include <Wire.h>
#include <crown_log.h>
#include <math.h>

#include "board_pins.h"
#include "config.h"

namespace {
Adafruit_LSM6DS3TRC g_imu;
bool g_imu_ready = false;
}  // namespace

bool imu_begin() {
  pinMode(PIN_ACC_INT1, INPUT);
  // begin_I2C() checks WHO_AM_I, resets the part and turns on block data update.
  if (!g_imu.begin_I2C(LSM6DS3_ADDR, &Wire)) {
    LOG("imu: no LSM6DS3TR-C at 0x%02X", LSM6DS3_ADDR);
    return false;
  }
  g_imu.setAccelDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setAccelRange(LSM6DS_ACCEL_RANGE_2_G);
  g_imu.setGyroDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setGyroRange(LSM6DS_GYRO_RANGE_250_DPS);
  g_imu_ready = true;
  LOG("imu: LSM6DS3TR-C at 0x%02X, 52 Hz, +/-2 g, +/-250 dps", LSM6DS3_ADDR);
  return true;
}

bool imu_read(ImuSample *out) {
  sensors_event_t accel, gyro, temp;
  if (!g_imu_ready || !g_imu.getEvent(&accel, &gyro, &temp)) {
    return false;
  }
  // Adafruit reports m/s^2 and rad/s; the reading thinks in g and degrees per second.
  out->ax_g = accel.acceleration.x / SENSORS_GRAVITY_STANDARD;
  out->ay_g = accel.acceleration.y / SENSORS_GRAVITY_STANDARD;
  out->az_g = accel.acceleration.z / SENSORS_GRAVITY_STANDARD;
  out->gx_dps = gyro.gyro.x / SENSORS_DPS_TO_RADS;
  out->gy_dps = gyro.gyro.y / SENSORS_DPS_TO_RADS;
  out->gz_dps = gyro.gyro.z / SENSORS_DPS_TO_RADS;
  return true;
}

float imu_movement_g(const ImuSample &s) {
  return fabsf(sqrtf(s.ax_g * s.ax_g + s.ay_g * s.ay_g + s.az_g * s.az_g) - 1.0f);
}
