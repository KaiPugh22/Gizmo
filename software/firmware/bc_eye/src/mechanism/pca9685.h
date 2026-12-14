#pragma once

#include <stdint.h>

// U22, a PCA9685 at PCA9685_ADDR on the same I2C bus: the eye and wing-swing servos and
// the four stones. Adafruit's PWM Servo Driver library does the register work. The board's
// boot rules (netlist section 3) add three steps that library does not have, so they are
// in pca9685_begin(): free a stuck bus, reset the part, and prove every channel is off
// before the outputs can ever be enabled.
//
// PWM_OE's direction is set by power.cpp, which owns the hard kill and puts the pin high
// before anything else runs; these functions only drive it.

// Bus clear, general-call reset, 50 Hz frames, every channel full-off and read back.
// False if the part does not answer or a channel will not stay off.
bool pca9685_begin();
// The same again after a brownout, which can leave the part holding old outputs.
bool pca9685_reinit();

void pca9685_outputs_enable();   // OE low: the channels drive their pins
void pca9685_outputs_disable();  // OE high: every output off at once (the hard kill)
bool pca9685_outputs_enabled();

bool pca9685_channel_full_off(uint8_t channel);  // a limp servo, or a dark stone
bool pca9685_channel_full_on(uint8_t channel);   // a lit stone
// A servo pulse `width_counts` long (of 4096 per frame).
bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts);
// The pulse length for a servo angle, 0 to 180 degrees, from SERVO_MIN_US..SERVO_MAX_US.
uint16_t pca9685_angle_to_counts(int16_t degrees);
