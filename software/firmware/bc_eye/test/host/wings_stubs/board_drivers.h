// Host stand-in for src/board_drivers.h: only the PCA9685 and pin servo calls actuators.cpp makes. wings_check.cpp
// and eye_check.cpp record them.
#pragma once
#include <stdint.h>
#include "config.h"
struct Pca9685Config {};
inline Pca9685Config board_pca9685_config() { return Pca9685Config(); }
bool pca9685_begin(const Pca9685Config &config);
bool pca9685_reinit();
void pca9685_outputs_enable();
void pca9685_outputs_disable();
bool pca9685_outputs_enabled();
bool pca9685_channel_full_off(uint8_t channel);
bool pca9685_channel_full_on(uint8_t channel);
bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts);
uint16_t pca9685_angle_to_counts(int16_t degrees);
uint8_t pca9685_last_error();

// lib/pin_servo: the fans on J18 (actuators.h, SERVO_PIN_FIRST). The checks record pin servo i as channel 16 + i.
constexpr uint8_t PIN_SERVO_MAX = 4;
struct PinServoConfig {};
inline PinServoConfig board_pin_servo_config() { return PinServoConfig(); }
bool pin_servo_begin(const PinServoConfig &config);
bool pin_servo_pulse(uint8_t index, int16_t degrees);
void pin_servo_off(uint8_t index);
void pin_servo_stop(uint8_t index);
void pin_servo_all_stop();
bool pin_servo_active(uint8_t index);
