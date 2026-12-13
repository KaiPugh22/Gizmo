// Host stand-in for src/board_drivers.h: only the PCA9685 calls actuators.cpp makes. wings_check.cpp records them.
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
