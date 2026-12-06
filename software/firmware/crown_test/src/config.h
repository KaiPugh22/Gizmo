// Tunables for the crown test rig. Pins live in pins.h.
#pragma once

#include <stdint.h>

#include "pins.h"

// E-ink driver, in src/. Sold as SSD1680Z, but the chip is JD7966x family: SSD1680 ID registers
// read FF, register 0x70 reads 83 02 01, and it only refreshes on this family's start-up.
#define EINK_DRIVER GxEPD2_290c_FPC7519

constexpr uint32_t EINK_SPI_HZ = 4000000;
constexpr int EINK_PARTIAL_STEPS = 1; // Every refresh on this chip takes about 33 s.
// Finishing too soon means the panel ignored us, and the driver gives up on BUSY after 50 s.
constexpr uint32_t EINK_MIN_FULL_MS = 800;
constexpr uint32_t EINK_MAX_FULL_MS = 45000;

// Servo roles are not confirmed yet: the intended set is Wing L, Wing R, third-eye look
// and third-eye blink. Edit role and limits here. Every command is clamped to min and max.
struct ServoConfig {
  const char *role;
  int pin;
  int minDeg;
  int centerDeg;
  int maxDeg;
};

// Full travel while the servos are off the crown. Narrow min and max before fitting a mechanism.
constexpr ServoConfig SERVO_CONFIG[] = {
    {"unassigned", PIN_SERVO_1, 0, 90, 180},
    {"unassigned", PIN_SERVO_2, 0, 90, 180},
    {"unassigned", PIN_SERVO_3, 0, 90, 180},
    {"unassigned", PIN_SERVO_4, 0, 90, 180},
};
constexpr int SERVO_COUNT = sizeof(SERVO_CONFIG) / sizeof(SERVO_CONFIG[0]);

constexpr int SERVO_MIN_US = 500;
constexpr int SERVO_MAX_US = 2400;
constexpr int SERVO_TIMER_BITS = 16; // 0.3 us per step. The library's 10-bit default steps about 2 degrees.
constexpr int SERVO_SWEEP_DEG = 15;              // Sweep span either side of centre.
constexpr uint32_t SERVO_STEP_MS = 15;           // 1 degree per step.
constexpr uint32_t SERVO_BOOT_STAGGER_MS = 300;  // Gap between servos centring at boot.
constexpr uint32_t SERVO_MOVING_TAIL_MS = 150;   // Motor current outlasts the last step.

// SERVO <n> LIMITS and SERVO SPEED change the limits and step time live, inside these bounds.
// The changes last until the next boot, which goes back to the values above.
constexpr int SERVO_ABS_MIN_DEG = 0;
constexpr int SERVO_ABS_MAX_DEG = 180;
constexpr int SERVO_MIN_STEP_MS = 1;   // Faster than the servo can follow, so effectively top speed.
constexpr int SERVO_MAX_STEP_MS = 50;

// SERVO ALL FULL ignores the limits above, so only use it with the mechanism clear.
constexpr int SERVO_FULL_MIN_DEG = 0;
constexpr int SERVO_FULL_MAX_DEG = 180;
constexpr uint32_t SERVO_FULL_SWING_MS = 350;   // MG90S manages 180 degrees in about 300 ms.
constexpr uint32_t SERVO_FULL_STAGGER_MS = 30;  // Spreads the start surge between servos.
constexpr int SERVO_FULL_MAX_CYCLES = 50;

constexpr uint32_t SAMPLE_RATE_HZ = 250;
constexpr int SAMPLE_QUEUE_LEN = 256; // About 1 s of samples.
