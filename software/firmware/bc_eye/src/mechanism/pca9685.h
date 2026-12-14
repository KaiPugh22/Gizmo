// U22, a PCA9685 16-channel PWM chip at PCA9685_ADDR on the main I2C bus: it makes the pulses for the eye
// and wing-swing servos and switches the four stones. Only actuators.cpp calls this file.
//
// HOW IT WORKS
//   Adafruit's PWM Servo Driver library does the register work (CREDITS.md, "Upstream libraries: what was
//   swapped in and why"). The board's boot rules (netlist section 3) add three steps that library does not
//   have, so they are in pca9685_begin():
//     1. free a stuck bus: clock SCL until a part holding SDA low lets go;
//     2. reset the part with an I2C general-call reset, so no old outputs survive an nRF reset;
//     3. write every channel full-off and READ IT BACK, proving all 16 are off before the outputs can ever be
//        enabled.
//   Then 50 Hz frames (SERVO_FRAME_HZ), totem-pole outputs. A servo angle becomes a pulse width in counts of
//   4096 per frame (pca9685_angle_to_counts), and each channel's pulse starts at a different point in the
//   frame so their current draws do not all land together.
//
//   pca9685_begin() also starts the I2C bus itself (Wire.begin, 400 kHz), which the IMU shares, so it runs
//   before the IMU is set up (main.cpp, start_parts).
//
// PWM_OE is the hard kill: high turns every output off in the chip's output stage, whatever I2C is doing.
// Its direction is set by power.cpp, which owns the kill and puts the pin high before anything else runs;
// these functions only drive it.
//
// Inputs: channel numbers 0-15 and pulse widths. Outputs: I2C writes to U22, and the PWM_OE pin.
#pragma once

#include <stdint.h>

// Purpose: bus clear, start I2C, general-call reset, 50 Hz frames, every channel full-off and read back.
// Inputs:  none.  Outputs: false if the part does not answer or a channel will not stay off.
bool pca9685_begin();
// Purpose: the same again (without restarting the bus) after a brownout, which can leave the part holding
//          old outputs.  Inputs: none.  Outputs: as pca9685_begin().
bool pca9685_reinit();

void pca9685_outputs_enable();   // OE low: the channels drive their pins
void pca9685_outputs_disable();  // OE high: every output off at once (the hard kill)
bool pca9685_outputs_enabled();

// Purpose: set one channel. Inputs: a channel 0-15. Outputs: false if the I2C write failed.
bool pca9685_channel_full_off(uint8_t channel);  // a limp servo, or a dark stone
bool pca9685_channel_full_on(uint8_t channel);   // a lit stone
// A servo pulse `width_counts` long (of 4096 per frame), its start offset by channel.
bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts);
// Purpose: the pulse length for a servo angle. Inputs: 0 to 180 degrees (held to that range).
// Outputs: counts of 4096 per frame, mapped linearly from SERVO_MIN_US..SERVO_MAX_US.
uint16_t pca9685_angle_to_counts(int16_t degrees);
