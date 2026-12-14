// How this board wires the driver libraries.
//
// The libraries under lib/ know their parts and nothing about this board. Pins, bus
// instances, clock rates and the timings that depend on which components are fitted all
// reach them through a config struct, and this header is the one place those structs are
// filled in - from the generated pin map in board_pins.h and the tunables in config.h.
//
// Move a part to a different pad, or bring up a second board, and this is the file that
// changes. Nothing under lib/ should need to.
#pragma once

#include <Adafruit_LSM6DS3TRC.h>
#include <Adafruit_PWMServoDriver.h>
#include <Wire.h>
#include <ads1299.h>
#include <crown_epd.h>
#include <pin_servo.h>

#include "board_pins.h"
#include "config.h"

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
bool board_imu_begin();

// Reads one sample. False if the IMU did not start or the read failed.
bool board_imu_read(ImuSample *out);

// How far the acceleration's size is from 1 g: zero when the head is perfectly still.
float imu_movement_g(const ImuSample &sample);

// The panel's own SPIM and the GxEPD2 object for it. SPIM1 is free on this board (netlist
// section 5), which keeps the panel off SPIM3 - erratum 198 - and off SPIM0, whose
// instance the I2C bus's TWIM0 occupies. The MISO pin is parked on a spare port because
// the panel is write-only but an SPIM still needs a pin number for it.
//
// GxEPD2 wants its pins at construction, so these two live in board_drivers.cpp and the
// driver is handed pointers to them.
extern SPIClass board_epd_spi;
extern CrownEpdDisplay board_epd_display;

inline EpdConfig board_epd_config() {
  EpdConfig config;
  config.display = &board_epd_display;
  config.spi = &board_epd_spi;
  config.rst_pin = PIN_EPD_RST;
  config.spi_hz = EPD_SPI_HZ;
  config.min_full_ms = EPD_MIN_FULL_MS;
  config.max_full_ms = EPD_MAX_FULL_MS;
  config.rotation = 1;  // 296 wide, 128 tall - the card is landscape on the crown
  return config;
}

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

// The two wing fan servos, straight off the nRF on J18's spare ports (Kai, 2026-12-14): rev1 does not bring
// U22's LED10/LED11 out, and J18 pins 9 and 10 beat a wire soldered to a TSSOP leg. Index 0 is the right fan
// (P0.02, J18.9, grey jumper), index 1 the left (P0.03, J18.10, green). Only the signal goes to J18: each fan
// takes VACT and GND_MAIN from its wing's swing lead on J22, never J18's GND_EEG. Both are low-frequency-only
// ports, which a 50 Hz servo pulse is. docs/wings-assembly.md, "Wiring".
constexpr uint32_t PIN_FAN_R = PIN_BRK_P0_02;
constexpr uint32_t PIN_FAN_L = PIN_BRK_P0_03;

inline PinServoConfig board_pin_servo_config() {
  PinServoConfig config;
  config.pins[0] = (uint8_t)PIN_FAN_R;
  config.pins[1] = (uint8_t)PIN_FAN_L;
  config.count = 2;
  config.servo_min_us = SERVO_MIN_US;  // the same angle-to-pulse map as U22's servos
  config.servo_max_us = SERVO_MAX_US;
  return config;
}

// U10, the ADS1299 front end on SPIM2. Its register table is the montage and lives in
// board_drivers.cpp beside this, so there is one copy of it; everything else about the
// part is lib/ads1299's.
//
// Channel map (netlist.txt section 5). BC-EYE reads electrode minus reference, which is
// the opposite of OpenBCI, so do not copy their sign flips.
//
// The reference is the LEFT MASTOID electrode since 2026-12-11: its lead goes to J6 pin 3
// (REF_BUS) and the ear clip is retired. That is TP9's electrode, so CH3 has nothing on
// it. README.md, "The reference is the left mastoid".
//
//   CH1  AF7      frontal, blink      referential   gain 4
//   CH2  AF8      frontal, blink      referential   gain 4
//   CH3  TP9      no electrode: the left mastoid is the reference
//   CH4  TP10     alpha, right mastoid   referential   gain 4
//   CH5  LOR_L    left orbital rim    referential   gain 4
//   CH6  LOR_R    right orbital rim   referential   gain 4
//   CH7  LOR_R - LOR_L   the gaze channel, true bipolar, reference-free   gain 8
//   CH8  unused, powered down, inputs tied to AVDD
Ads1299Config board_ads1299_config();
