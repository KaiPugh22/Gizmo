#include "pin_servo.h"

#include <Arduino.h>
#include <HardwarePWM.h>

// The register work is the core's HardwarePWM. What it does, from its source (cores/nRF5/HardwarePWM.cpp):
//   - addPin() on a DISABLED module only writes PSEL; the pin stays a GPIO until the module is enabled.
//   - writePin(pin, v) with the default polarity (bit 15 set) gives a pulse v counts long at the start of
//     each period; v = 0 is a constant low. If the module is disabled it is begun first, so the very first
//     period already carries v.
//   - stop() clears ENABLE: the pin goes back to its GPIO latch, which addPin() left LOW and output.
// What is not used: addPin()/removePin() on a RUNNING module, which restarts it with that channel's word
// at 0 without bit 15 - a constant high - and cuts every other channel's pulse short. Pins go on once, in
// begin(), while each module is still disabled, and never come off.

namespace {

constexpr uint16_t TOP_COUNTS = 20000;  // 1 MHz / 20000 = 50 Hz, 1 us a count
constexpr uint32_t TOKEN_BASE = 0x30534650;  // "PFS0".. one ownership token per servo index

PinServoConfig g_config;
HardwarePWM *g_pwm[PIN_SERVO_MAX] = {nullptr, nullptr, nullptr, nullptr};
bool g_active[PIN_SERVO_MAX] = {false, false, false, false};

void drive_low(uint8_t index) {
  pinMode(g_config.pins[index], OUTPUT);
  digitalWrite(g_config.pins[index], LOW);
}

}  // namespace

bool pin_servo_begin(const PinServoConfig &config) {
  pin_servo_all_stop();  // a second begin() starts from every module disabled
  g_config = config;
  if (g_config.count > PIN_SERVO_MAX) {
    g_config.count = PIN_SERVO_MAX;
  }
  bool all = true;
  for (uint8_t i = 0; i < g_config.count; i++) {
    g_active[i] = false;
    drive_low(i);
    if (g_pwm[i] != nullptr) {
      continue;  // already claimed by an earlier begin(); its pin is still on it
    }
    // takeOwnership() succeeds only on a module that is disabled, unowned and has no pins: a fresh one.
    for (uint8_t m = 0; m < HWPWM_MODULE_NUM; m++) {
      if (HwPWMx[m]->takeOwnership(TOKEN_BASE + i)) {
        g_pwm[i] = HwPWMx[m];
        break;
      }
    }
    if (g_pwm[i] == nullptr) {
      all = false;
      continue;
    }
    g_pwm[i]->setClockDiv(PWM_PRESCALER_PRESCALER_DIV_16);
    g_pwm[i]->setMaxValue(TOP_COUNTS);
    g_pwm[i]->addPin(g_config.pins[i]);  // module disabled: PSEL only, the pin stays a low GPIO output
  }
  return all;
}

uint16_t pin_servo_angle_to_us(int16_t degrees) {
  if (degrees < 0) degrees = 0;
  if (degrees > 180) degrees = 180;
  const uint32_t span_us = g_config.servo_max_us - g_config.servo_min_us;
  return (uint16_t)(g_config.servo_min_us + (span_us * (uint32_t)degrees) / 180u);
}

bool pin_servo_pulse(uint8_t index, int16_t degrees) {
  if (index >= g_config.count || g_pwm[index] == nullptr) {
    return false;
  }
  g_pwm[index]->writePin(g_config.pins[index], pin_servo_angle_to_us(degrees));
  g_active[index] = true;
  return true;
}

void pin_servo_off(uint8_t index) {
  if (index >= g_config.count) {
    return;
  }
  if (g_pwm[index] != nullptr && g_pwm[index]->enabled()) {
    g_pwm[index]->writePin(g_config.pins[index], 0);  // constant low from the next period on
  } else {
    drive_low(index);
  }
  g_active[index] = false;
}

void pin_servo_stop(uint8_t index) {
  if (index >= g_config.count) {
    return;
  }
  if (g_pwm[index] != nullptr) {
    g_pwm[index]->stop();
  }
  drive_low(index);
  g_active[index] = false;
}

void pin_servo_all_stop() {
  for (uint8_t i = 0; i < g_config.count; i++) {
    pin_servo_stop(i);
  }
}

bool pin_servo_active(uint8_t index) { return index < g_config.count && g_active[index]; }
