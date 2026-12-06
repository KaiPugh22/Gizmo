// BC-EYE variant for the Adafruit nRF52 core.
//
// The pin map is the identity: Arduino pin n is nRF52840 pin n, with P0.x = x and
// P1.x = 32 + x. So a port named in hardware/electronics/gpio-allocation.md is the same number in
// the firmware, and nothing has to be translated by hand when the allocation moves.
// Signal names live in src/board_pins.h, which is generated from
// hardware/electronics/gpio_alloc.json - use those, not the numbers here.

#ifndef _VARIANT_BC_EYE_H_
#define _VARIANT_BC_EYE_H_

#define _PINNUM(port, pin) ((port) * 32 + (pin))

/** Master clock frequency */
#define VARIANT_MCK (64000000ul)

#include "WVariant.h"

// The HJ-840 has no 32.768 kHz crystal (hardware/electronics/gpio-allocation.md: "No 32 kHz crystal
// inside"). P0.00 and P0.01 are not bonded out, so the low-frequency clock runs from the
// internal RC oscillator. Getting this wrong hangs the SoftDevice at startup waiting for
// a crystal that is not there.
#ifndef USE_LFRC
#define USE_LFRC
#endif

/* ----------------------------------------------------------------------------
 *        Arduino objects
 * ---------------------------------------------------------------------------- */

#ifdef __cplusplus
extern "C" {
#endif

// All 48 ports, mapped 1:1. P0.00/P0.01 are present in the map for the sake of the
// identity, but they are the module's crystal pads and must never be driven.
#define PINS_COUNT (48u)
#define NUM_DIGITAL_PINS (48u)
#define NUM_ANALOG_INPUTS (8u)
#define NUM_ANALOG_OUTPUTS (0u)

// No GPIO-driven LED on this board. D1 is a power LED wired across 3V3_MCU through R6,
// and the on-board status LEDs went on 2026-11-01. The core wants these macros, so they
// point at P1.15, a spare port with no net, no via and nothing connected: writing it is
// a no-op in copper. Call Bluefruit.autoConnLed(false) so the stack does not blink it.
#define LEDS_COUNT (1u)
#define LED_PRIMARY_PIN (_PINNUM(1, 5))
#define LED_BUILTIN LED_PRIMARY_PIN
#define LED_CONN LED_PRIMARY_PIN
#define LED_STATE_ON (1)

// No buttons. SW1 and BTN both went; bootloader entry is a jumper from J18.10 to J18.6,
// fitted with USB out (hardware/electronics/external-designs-review.md, "USB programming on J1").
#define BUTTONS_COUNT (0u)

// Analog. VBUS_SENSE is the only signal that must be analog: AIN4 on P0.28, behind the
// R7/R10 100k/100k divider off V5. The two J18 breakout ports are analog-capable too.
#define PIN_A0 (_PINNUM(0, 28))  // AIN4, VBUS_SENSE
#define PIN_A1 (_PINNUM(0, 2))   // AIN0, BRK_P0_02 on J18.9
#define PIN_A2 (_PINNUM(0, 3))   // AIN1, BRK_P0_03 on J18.10
static const uint8_t A0 = PIN_A0;
static const uint8_t A1 = PIN_A1;
static const uint8_t A2 = PIN_A2;
#define ADC_RESOLUTION 14

// SPI. The core offers two instances, SPIM2 and SPIM3, and picks which one `SPI` gets
// from SPI_32MHZ_INTERFACE. Set it to 1 so `SPI` is SPIM2: the ADS1299 sample path must
// not sit on SPIM3, whose erratum 198 corrupts transfers when another master touches RAM
// (hardware/electronics/external-designs-review.md). 4 MHz is the ceiling here anyway, so the 32 MHz
// instance buys nothing.
#define SPI_32MHZ_INTERFACE 1
#define SPI_INTERFACES_COUNT 1

#define PIN_SPI_MISO (_PINNUM(0, 20))  // ADS_MISO
#define PIN_SPI_MOSI (_PINNUM(0, 25))  // ADS_MOSI
#define PIN_SPI_SCK (_PINNUM(0, 21))   // ADS_SCLK

// The e-ink panel gets its own bus on SPIM1, which netlist section 5 notes is free. That
// keeps it off SPIM3 as well, and off SPIM0, which shares its instance with the TWIM0 the
// I2C bus uses. src/epd.cpp builds that SPIClass; these are the pins it hands it.
#define PIN_SPI_EPD_MOSI (_PINNUM(0, 16))  // EPD_MOSI
#define PIN_SPI_EPD_SCK (_PINNUM(1, 0))    // EPD_SCK

// The panel is write-only, but an SPIM needs a MISO pin number. Park it on P1.14: a spare
// port with no net, no via and nothing connected (hardware/electronics/gpio-allocation.md, "Left
// free"), so the bus cannot disturb a real signal by reading it.
#define PIN_SPI_EPD_MISO_PARK (_PINNUM(1, 14))

// Arduino's conventional names for the default bus. Libraries reference them whether or
// not this board uses them that way - GxEPD2's multi-panel driver, for one, which this
// firmware never instantiates. They name the ADS1299 bus, so do not use them to talk to
// the panel: src/epd.cpp has its own bus.
static const uint8_t MOSI = PIN_SPI_MOSI;
static const uint8_t MISO = PIN_SPI_MISO;
static const uint8_t SCK = PIN_SPI_SCK;

// I2C: TWIM. U16 LSM6DS3TR-C at 0x6A and U22 PCA9685 at 0x40, with 10k pull-ups R37/R38
// on 3V3_MCU. Anything on J18 shares this bus and must not add pull-ups.
#define WIRE_INTERFACES_COUNT 1
#define PIN_WIRE_SDA (_PINNUM(0, 22))
#define PIN_WIRE_SCL (_PINNUM(0, 19))

// No UART on this board: no pins are spent on one, and debug is SEGGER RTT over SWD on
// J18 or USB CDC on the bench. The core instantiates Serial1 unconditionally
// (cores/nRF5/Uart.cpp), so it needs two pin numbers. Both are parked on spare ports with
// no net and nothing connected. Never call Serial1.begin(): it would configure them.
#define PIN_SERIAL1_RX (_PINNUM(1, 11))
#define PIN_SERIAL1_TX (_PINNUM(1, 15))


// No QSPI: U12 and the six QSPI nets went on 2026-11-02, and no external flash is
// fitted or fittable. The card art lives in internal flash.

#ifdef __cplusplus
}
#endif

#endif  // _VARIANT_BC_EYE_H_
