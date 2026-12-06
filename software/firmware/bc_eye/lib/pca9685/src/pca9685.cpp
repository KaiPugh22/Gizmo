#include "pca9685.h"

#include <Adafruit_PWMServoDriver.h>
#include <crown_log.h>

// The register work is Adafruit_PWMServoDriver's. Three things are not, and they are the
// three the boot order needs: the nine-clock bus clear, the general-call software reset,
// and the full-off read-back. docs/upstream-libraries.md says why each one stays.

namespace {

constexpr uint16_t FULL_BIT = 0x1000;  // the full-on / full-off bit in LEDn_*_H
constexpr uint16_t PWM_STEPS = 4096;
constexpr uint32_t PCA9685_OSC_HZ = 25000000;

// Adafruit's writes report pass or fail, not Wire's code. 0xFE means "the transfer failed
// and the code is not available"; 0 means it worked.
constexpr uint8_t ERR_OPAQUE = 0xFE;

Pca9685Config g_config;
Adafruit_PWMServoDriver *g_pwm = nullptr;
bool g_outputs_enabled = false;
uint8_t g_last_error = 0;

bool write_channel(uint8_t channel, uint16_t on, uint16_t off) {
  if (g_pwm == nullptr) {
    g_last_error = ERR_OPAQUE;
    return false;
  }
  const bool ok = g_pwm->setPWM(channel, on, off) == 0;
  g_last_error = ok ? 0 : ERR_OPAQUE;
  return ok;
}

// Nine clocks with SDA released frees a slave that is holding the line down mid-byte.
// Runs before the bus is claimed.
void i2c_bus_clear() {
  if (g_config.sda_pin < 0 || g_config.scl_pin < 0) {
    return;
  }
  pinMode(g_config.sda_pin, INPUT);
  pinMode(g_config.scl_pin, OUTPUT);
  if (digitalRead(g_config.sda_pin) == HIGH) {
    pinMode(g_config.scl_pin, INPUT);
    return;
  }
  LOG("i2c: SDA stuck low, clocking the bus");
  for (uint8_t i = 0; i < 9 && digitalRead(g_config.sda_pin) == LOW; i++) {
    digitalWrite(g_config.scl_pin, LOW);
    delayMicroseconds(5);
    digitalWrite(g_config.scl_pin, HIGH);
    delayMicroseconds(5);
  }
  // A STOP: SDA released while SCL is high.
  pinMode(g_config.sda_pin, OUTPUT);
  digitalWrite(g_config.sda_pin, LOW);
  delayMicroseconds(5);
  digitalWrite(g_config.scl_pin, HIGH);
  delayMicroseconds(5);
  pinMode(g_config.sda_pin, INPUT);
  delayMicroseconds(5);
  pinMode(g_config.scl_pin, INPUT);
}

// General-call software reset: byte 0x06 to address 0x00. Resets every PCA9685 on the
// bus; parts that are not PCA9685s ignore it. Adafruit's reset() is MODE1 RESTART, which
// is a different thing.
bool general_call_reset() {
  g_config.wire->beginTransmission(0x00);
  g_config.wire->write(0x06);
  const uint8_t err = g_config.wire->endTransmission();
  delay(10);
  return err == 0;
}

bool init_device() {
  general_call_reset();

  if (!g_pwm->begin()) {
    LOG("pca9685: no answer at 0x%02X", g_config.address);
    g_last_error = ERR_OPAQUE;
    return false;
  }
  g_pwm->setOscillatorFrequency(PCA9685_OSC_HZ);
  g_pwm->setOutputMode(true);  // totem pole, which servo inputs want
  g_pwm->setPWMFreq((float)g_config.frame_hz);

  // Every channel full off before the outputs are ever enabled, then read back: a write
  // that silently failed here means a servo twitching the moment the outputs go live.
  for (uint8_t ch = 0; ch < 16; ch++) {
    if (!write_channel(ch, 0, FULL_BIT)) {
      LOG("pca9685: channel %u would not take full-off", ch);
      return false;
    }
  }
  for (uint8_t ch = 0; ch < 16; ch++) {
    const uint16_t off = g_pwm->getPWM(ch, true);
    if ((off & FULL_BIT) == 0) {
      LOG("pca9685: channel %u did not take full-off (OFF=0x%04X)", ch, off);
      return false;
    }
  }
  return true;
}

}  // namespace

bool pca9685_begin(const Pca9685Config &config) {
  g_config = config;
  i2c_bus_clear();
  // Constructed once, here, because the address and the bus arrive with the config.
  if (g_pwm == nullptr) {
    g_pwm = new Adafruit_PWMServoDriver(g_config.address, *g_config.wire);
  }
  g_config.wire->begin();
  g_config.wire->setClock(g_config.i2c_hz);
  return init_device();
}

bool pca9685_reinit() { return g_pwm != nullptr && init_device(); }

void pca9685_outputs_enable() {
  if (g_config.oe_pin >= 0) {
    digitalWrite(g_config.oe_pin, LOW);
  }
  g_outputs_enabled = true;
}

void pca9685_outputs_disable() {
  if (g_config.oe_pin >= 0) {
    digitalWrite(g_config.oe_pin, HIGH);
  }
  g_outputs_enabled = false;
}

bool pca9685_outputs_enabled() { return g_outputs_enabled; }
uint8_t pca9685_last_error() { return g_last_error; }

bool pca9685_channel_full_off(uint8_t channel) {
  return write_channel(channel, 0, FULL_BIT);
}

bool pca9685_channel_full_on(uint8_t channel) {
  return write_channel(channel, FULL_BIT, 0);
}

bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts) {
  // 311 is coprime with 4096, so consecutive channels land far apart in the frame.
  const uint16_t on = (uint16_t)((channel * 311u) % PWM_STEPS);
  const uint16_t off = (uint16_t)((on + width_counts) % PWM_STEPS);
  return write_channel(channel, on, off);
}

uint16_t pca9685_angle_to_counts(int16_t degrees) {
  if (degrees < 0) degrees = 0;
  if (degrees > 180) degrees = 180;
  const uint32_t span_us = g_config.servo_max_us - g_config.servo_min_us;
  const uint32_t us = g_config.servo_min_us + (span_us * (uint32_t)degrees) / 180u;
  // One frame is 1e6 / frame_hz microseconds across PWM_STEPS counts.
  const uint32_t frame_us = 1000000u / g_config.frame_hz;
  return (uint16_t)((us * PWM_STEPS) / frame_us);
}
