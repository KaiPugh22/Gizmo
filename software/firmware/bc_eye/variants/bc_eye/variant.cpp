#include "variant.h"

#include "wiring_constants.h"
#include "wiring_digital.h"
#include "nrf.h"

// Identity map: Arduino pin n is nRF52840 pin n. P0.00 to P0.31 are 0 to 31, P1.00 to
// P1.15 are 32 to 47. hardware/electronics/gpio-allocation.md names ports; this keeps the numbers
// the same on both sides so nothing is translated by hand.
//
// Entries 0 and 1 are the module's own 32.768 kHz crystal pads, not bonded out. They are
// here only so the map stays an identity. Never drive them.
const uint32_t g_ADigitalPinMap[] = {
    // P0.00 .. P0.31
    0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  10, 11, 12, 13, 14, 15,
    16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31,
    // P1.00 .. P1.15
    32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
};

void initVariant() {
  // Nothing here needs to be true before the C++ constructors run. Every output that
  // matters on this board is dangerous to assert early, and each has hardware holding it
  // safe meanwhile: R11 (100k) holds ACT_EN low so VACT cannot come up, R40 pulls PWM_OE
  // up so the PCA9685's outputs are disabled, and R12/R13/R14 hold the ADS1299's START,
  // RESET and PWDN low. power_begin() in src/power.cpp takes them over in the right
  // order.
}
