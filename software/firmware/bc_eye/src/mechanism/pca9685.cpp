// Driving U22, the PCA9685: Adafruit_PWMServoDriver for the registers, plus the board's three boot steps
// (bus clear, general-call reset, full-off read back). pca9685.h has the why.
#include "mechanism/pca9685.h"

#include <Adafruit_PWMServoDriver.h>
#include <Arduino.h>
#include <Wire.h>
#include <crown_log.h>

#include "board_pins.h"
#include "config.h"

namespace {

constexpr uint16_t FULL_BIT = 0x1000;  // the full-on / full-off bit in LEDn_ON_H/OFF_H
constexpr uint16_t PWM_STEPS = 4096;   // counts per frame

Adafruit_PWMServoDriver g_pca(PCA9685_ADDR, Wire);
bool g_pca_outputs_enabled = false;

// Nine clocks with SDA released frees a part that is holding the line down mid-byte, which
// a reset of the nRF alone cannot do. Runs before Wire claims the pins.
void i2c_bus_clear() {
  pinMode(PIN_I2C_SDA, INPUT);
  pinMode(PIN_I2C_SCL, OUTPUT);
  if (digitalRead(PIN_I2C_SDA) == HIGH) {
    pinMode(PIN_I2C_SCL, INPUT);
    return;  // the bus is free
  }
  LOG("i2c: SDA stuck low, clocking the bus");
  for (uint8_t i = 0; i < 9 && digitalRead(PIN_I2C_SDA) == LOW; i++) {
    digitalWrite(PIN_I2C_SCL, LOW);
    delayMicroseconds(5);
    digitalWrite(PIN_I2C_SCL, HIGH);
    delayMicroseconds(5);
  }
  // Then a STOP: SDA rising while SCL is high.
  pinMode(PIN_I2C_SDA, OUTPUT);
  digitalWrite(PIN_I2C_SDA, LOW);
  delayMicroseconds(5);
  digitalWrite(PIN_I2C_SCL, HIGH);
  delayMicroseconds(5);
  pinMode(PIN_I2C_SDA, INPUT);
  delayMicroseconds(5);
  pinMode(PIN_I2C_SCL, INPUT);
}

// One channel's ON and OFF counts. Adafruit's setPWM returns 0 on success.
bool write_channel(uint8_t channel, uint16_t on, uint16_t off) {
  return g_pca.setPWM(channel, on, off) == 0;
}

// Reset, 50 Hz, then every channel full-off and READ BACK: a write that silently failed
// here would be a servo twitching the moment the outputs go live.
bool pca9685_setup() {
  // General-call software reset: 0x06 to address 0x00 (PCA9685 datasheet 7.6). Adafruit's
  // reset() only sets MODE1's RESTART bit, which is not the same thing.
  Wire.beginTransmission(0x00);
  Wire.write(0x06);
  Wire.endTransmission();
  delay(10);

  if (!g_pca.begin()) {
    LOG("pca9685: no answer at 0x%02X", PCA9685_ADDR);
    return false;
  }
  g_pca.setOscillatorFrequency(25000000);
  g_pca.setOutputMode(true);  // totem pole, which servo inputs want
  g_pca.setPWMFreq((float)SERVO_FRAME_HZ);

  for (uint8_t ch = 0; ch < 16; ch++) {
    if (!write_channel(ch, 0, FULL_BIT)) {
      LOG("pca9685: channel %u would not take full-off", ch);
      return false;
    }
  }
  for (uint8_t ch = 0; ch < 16; ch++) {
    const uint16_t off = g_pca.getPWM(ch, true);
    if ((off & FULL_BIT) == 0) {
      LOG("pca9685: channel %u did not take full-off (OFF=0x%04X)", ch, off);
      return false;
    }
  }
  return true;
}

}  // namespace

bool pca9685_begin() {
  i2c_bus_clear();
  Wire.begin();
  Wire.setClock(400000);
  return pca9685_setup();
}

bool pca9685_reinit() { return pca9685_setup(); }

void pca9685_outputs_enable() {
  digitalWrite(PIN_PWM_OE, LOW);
  g_pca_outputs_enabled = true;
}

void pca9685_outputs_disable() {
  digitalWrite(PIN_PWM_OE, HIGH);
  g_pca_outputs_enabled = false;
}

bool pca9685_outputs_enabled() { return g_pca_outputs_enabled; }

bool pca9685_channel_full_off(uint8_t channel) { return write_channel(channel, 0, FULL_BIT); }
bool pca9685_channel_full_on(uint8_t channel) { return write_channel(channel, FULL_BIT, 0); }

bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts) {
  // Each channel's pulse starts at a different point in the frame (311 is coprime with
  // 4096, so they spread out), so the servos' current draws do not all land at once.
  const uint16_t on = (uint16_t)((channel * 311u) % PWM_STEPS);
  const uint16_t off = (uint16_t)((on + width_counts) % PWM_STEPS);
  return write_channel(channel, on, off);
}

uint16_t pca9685_angle_to_counts(int16_t degrees) {
  degrees = constrain(degrees, 0, 180);
  const uint32_t us = SERVO_MIN_US + ((uint32_t)(SERVO_MAX_US - SERVO_MIN_US) * degrees) / 180u;
  const uint32_t frame_us = 1000000u / SERVO_FRAME_HZ;
  return (uint16_t)((us * PWM_STEPS) / frame_us);
}
