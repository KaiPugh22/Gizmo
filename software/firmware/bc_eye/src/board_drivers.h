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

#include <Wire.h>
#include <ads1299.h>
#include <crown_epd.h>
#include <lsm6ds3.h>
#include <pca9685.h>
#include <pin_servo.h>

#include "board_pins.h"
#include "config.h"

// U16, an LSM6DS3TR-C at 0x6A on the main I2C bus. Its CS is tied high to 3V3_MCU in
// copper, which is what puts it in I2C mode.
inline Lsm6ds3Config board_imu_config() {
  Lsm6ds3Config config;
  config.address = LSM6DS3_ADDR;
  config.who_am_i = LSM6DS3_WHO_AM_I_VALUE;
  config.int1_pin = PIN_ACC_INT1;
  config.wire = &Wire;
  return config;
}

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

// U22, a PCA9685 at 0x40 on the same I2C bus, running the five servos and four stones.
// PWM_OE's direction is set by power.cpp, which owns the hard kill and puts the pin high
// before anything else runs; this driver only drives it.
inline Pca9685Config board_pca9685_config() {
  Pca9685Config config;
  config.address = PCA9685_ADDR;
  config.wire = &Wire;
  config.sda_pin = PIN_I2C_SDA;
  config.scl_pin = PIN_I2C_SCL;
  config.oe_pin = PIN_PWM_OE;
  config.frame_hz = SERVO_FRAME_HZ;
  config.servo_min_us = SERVO_MIN_US;
  config.servo_max_us = SERVO_MAX_US;
  return config;
}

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
