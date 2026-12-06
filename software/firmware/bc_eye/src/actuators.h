// The five servos and four stones, all through U22 (PCA9685, 0x40).
//
// The group rules here are what make a 5 V 2 A powerbank enough, and they are the
// owner's own allowance: wings and eye never move at the same time. Worst case with them
// kept is about 1.45 A for tens of milliseconds, against a 2 A supply. Without them, five
// servos starting together browns the whole crown out.
//
// Source: netlist.txt section 3 (FIRMWARE RULES), hardware/electronics/gpio-allocation.md
// ("PCA9685 channels").
#pragma once

#include <stdint.h>

#include "phase.h"

// Channel numbers are U22's, from the table in gpio-allocation.md. The eye servos are
// deliberately not LED0-3: EYE_4 is LED9, because J22 pin 12 was the pad left over.
enum ServoId : uint8_t {
  SERVO_EYE_1 = 0,   // LED0 -> J22.7
  SERVO_EYE_2 = 1,   // LED1 -> J22.8
  SERVO_EYE_3 = 2,   // LED2 -> J22.10
  SERVO_WING_L = 3,  // LED3 -> J22.1
  SERVO_WING_R = 4,  // LED4 -> J22.2
  SERVO_EYE_4 = 9,   // LED9 -> J22.12
};

enum StoneId : uint8_t {
  STONE_WANDS = 5,      // LED5 -> Q1.G1
  STONE_CUPS = 6,       // LED6 -> Q1.G2
  STONE_SWORDS = 7,     // LED7 -> Q2.G1
  STONE_PENTACLES = 8,  // LED8 -> Q2.G2
};

enum ActGroup : uint8_t {
  ACT_GROUP_WINGS = 0,
  ACT_GROUP_EYE = 1,
  ACT_GROUP_COUNT = 2,
};

// Starts the I2C bus and U22, in the boot order the notes set out: a bus clear if SDA is
// stuck, a general-call software reset, then every channel written full-off and read back.
// Leaves the outputs still disabled - PWM_OE stays high until actuators_outputs_enable().
bool actuators_begin();

// Re-runs that initialisation. Needed after a brownout: the PCA9685 only resets below
// 0.2 V, so a dip can leave it with stale registers and the outputs it had before.
bool actuators_reinit();

// PWM_OE low. Only valid once ACT_EN is up and the TPS22918 ramp has finished, which
// power_actuators_enable() waits out. Every channel is full-off at this point, so nothing
// moves until a move is asked for.
void actuators_outputs_enable();

// PWM_OE high: the hard actuator kill. Takes effect in the PCA9685's output stage, so it
// does not depend on I2C working.
void actuators_outputs_disable();
bool actuators_outputs_enabled();

// Queue a move. `angles` holds the group's servos in the order given by
// actuators_group_servos(). Returns false if the other group is still moving (wings and
// eye never move in the same frame), if the outputs are disabled, or in a phase where
// actuators may not run.
//
// Starts inside the group are staggered: the wings by at least 30 ms, and the eye two at
// a time. Call actuators_tick() to let that play out.
bool actuators_move(ActGroup group, Phase phase, const int16_t *angles, uint8_t count);

// Advances staggered starts and releases a group when its travel is done. Call every loop.
void actuators_tick();

// True from the first start of a move until the last servo's travel plus its current tail
// has elapsed. power_actuators_disable() refuses while this is true.
bool actuators_motion_in_progress();

// Channel full-off for a group: a wing held against gravity then draws no hold current
// while the eye moves. Done automatically when a move completes.
void actuators_release(ActGroup group);
void actuators_release_all();

// Stones are full on or full off, never dimmed: a switching current on GND_MAIN beside
// the front end is exactly what the quiet rules are protecting. Four stones at full draw
// 80 mA at most, set by R82 to R85, so no current cap is needed.
bool actuators_stone(StoneId stone, bool on, Phase phase);
void actuators_stones_all_off();

const uint8_t *actuators_group_servos(ActGroup group, uint8_t *count);
const char *actuators_group_name(ActGroup group);

// Last I2C error, 0 if none. Wire's endTransmission() codes.
uint8_t actuators_last_error();
