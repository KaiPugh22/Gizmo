#include "lsm6ds3.h"

#include <Adafruit_LSM6DS3TRC.h>
#include <crown_log.h>
#include <math.h>

// Part-level register work is Adafruit_LSM6DS's. What stays here is the configuration
// this board wants, the units the crown uses, and the INT1 pin.
//
// Why the raw members and not readAcceleration()/readGyroscope(): those two ignore the
// configured range and hard-code +/-4 g and +/-2000 dps. See docs/upstream-libraries.md.

namespace {

constexpr uint8_t REG_WHO_AM_I = 0x0F;

// LSM6DS3TR-C datasheet table 3, at the full scales set below.
constexpr float ACCEL_MG_PER_LSB = 0.061f;  // +/-2 g
constexpr float GYRO_MDPS_PER_LSB = 8.75f;  // +/-245 dps

Lsm6ds3Config g_config;
Adafruit_LSM6DS3TRC g_imu;
bool g_ready = false;

}  // namespace

uint8_t lsm6ds3_who_am_i() {
  // Raw, so it answers before begin() and when begin() has failed.
  g_config.wire->beginTransmission(g_config.address);
  g_config.wire->write(REG_WHO_AM_I);
  if (g_config.wire->endTransmission() != 0) {
    return 0;
  }
  if (g_config.wire->requestFrom(g_config.address, (uint8_t)1) != 1) {
    return 0;
  }
  return (uint8_t)g_config.wire->read();
}

bool lsm6ds3_begin(const Lsm6ds3Config &config) {
  g_config = config;
  g_ready = false;

  // INT1 before anything else: whoever configures the pin last wins, and on some boards a
  // parked SPI pin sits near it.
  if (g_config.int1_pin >= 0) {
    pinMode(g_config.int1_pin, INPUT);
  }

  // begin_I2C() checks WHO_AM_I itself, resets the part and sets block data update.
  if (!g_imu.begin_I2C(g_config.address, g_config.wire)) {
    LOG("imu: no LSM6DS3TR-C at 0x%02X (WHO_AM_I 0x%02X, expected 0x%02X)",
        g_config.address, lsm6ds3_who_am_i(), g_config.who_am_i);
    return false;
  }

  // 52 Hz and the lowest full scales on both: this is slow postural movement, not taps.
  g_imu.setAccelDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setAccelRange(LSM6DS_ACCEL_RANGE_2_G);
  g_imu.setGyroDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setGyroRange(LSM6DS_GYRO_RANGE_250_DPS);

  // Accelerometer data-ready on INT1. Nothing waits on it; it means a sleeping build has
  // something to wake on.
  g_imu.configInt1(false, false, true);

  g_ready = true;
  LOG("imu: LSM6DS3TR-C at 0x%02X, 52 Hz, +/-2 g, +/-245 dps", g_config.address);
  return true;
}

bool lsm6ds3_read(Lsm6ds3Sample *out) {
  if (!g_ready) {
    return false;
  }
  // One 14-byte transfer, temperature through both sets of axes, with block data update
  // on so no sample is half old.
  sensors_event_t accel, gyro, temp;
  if (!g_imu.getEvent(&accel, &gyro, &temp)) {
    return false;
  }
  out->gx_dps = (float)g_imu.rawGyroX * GYRO_MDPS_PER_LSB / 1000.0f;
  out->gy_dps = (float)g_imu.rawGyroY * GYRO_MDPS_PER_LSB / 1000.0f;
  out->gz_dps = (float)g_imu.rawGyroZ * GYRO_MDPS_PER_LSB / 1000.0f;
  out->ax_g = (float)g_imu.rawAccX * ACCEL_MG_PER_LSB / 1000.0f;
  out->ay_g = (float)g_imu.rawAccY * ACCEL_MG_PER_LSB / 1000.0f;
  out->az_g = (float)g_imu.rawAccZ * ACCEL_MG_PER_LSB / 1000.0f;
  return true;
}

float lsm6ds3_movement_g(const Lsm6ds3Sample &sample) {
  const float magnitude = sqrtf(sample.ax_g * sample.ax_g + sample.ay_g * sample.ay_g +
                                sample.az_g * sample.az_g);
  return fabsf(magnitude - 1.0f);
}

bool lsm6ds3_int1_asserted() {
  if (g_config.int1_pin < 0) {
    return false;
  }
  return digitalRead(g_config.int1_pin) == HIGH;
}
