// The servos and four stones, all through U22 (PCA9685, 0x40). Each wing (her "4646 Geared Swing",
// hardware/cad/wings/README.md) has two servos: the swing (turntable) on the wing channel and the fan (cam
// cassette) on a spare channel that rev1 does not bring out - see SERVO_WING_R_FAN.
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
  SERVO_WING_L = 3,  // LED3 -> J22.1: the left wing's swing (turntable) servo
  SERVO_WING_R = 4,  // LED4 -> J22.2: the right wing's swing servo
  SERVO_EYE_4 = 9,   // LED9 -> J22.12
  // The fans. LED10 and LED11 are spare and NOT brought out on rev1: each needs a wire from U22's pin (LED10 is
  // pin 17, LED11 pin 18 on the TSSOP-28) to the servo's signal, with the servo on VACT and GND_MAIN from J22.
  SERVO_WING_R_FAN = 10,  // LED10, hand-wired
  SERVO_WING_L_FAN = 11,  // LED11, hand-wired
};

// The wing moves, in the only orders the two wings may use (hardware/cad/wings/README.md, "Both wings"): the left
// wing sits 21 mm in front of the right, and the right (back) wing must never be swinging while the left is in.
enum WingStage : uint8_t {
  WINGS_SWING_IN = 0,  // both swing in from the side, the right first
  WINGS_FAN_SPREAD,    // then both fans open
  WINGS_FAN_FOLD,      // closing: both fans fold first
  WINGS_SWING_OUT,     // then both swing out, the LEFT first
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

// The same, for chosen channels of a group in a chosen order: the stagger follows that order.
bool actuators_move_channels(ActGroup group, Phase phase, const uint8_t *channels, const int16_t *angles,
                             uint8_t count);

// One stage of the wings, with the angles and orders in config.h. Call the stages in order, each once the
// last has finished moving: SWING_IN then FAN_SPREAD to open, FAN_FOLD then SWING_OUT to close.
// hold = true keeps every wing servo powered after the move instead of letting it go limp (the assembly pose,
// docs/wings-assembly.md). Any later wing move without hold, or actuators_wings_release(), ends the hold.
bool actuators_wings(WingStage stage, Phase phase, bool hold = false);

// Ends a hold and lets the wing servos go limp (once any wing move in progress has finished).
void actuators_wings_release();
bool actuators_wings_holding();

// The hard limits of a wing servo, from the ends and margins in config.h. Every wing move is clamped to them
// inside actuators_move_channels(), so no command can drive a wing past them. False for a channel that is not
// a wing servo.
bool actuators_wing_limits(uint8_t channel, int16_t *lo, int16_t *hi);

// The fan's spread-stage angle for one wing (0 right, 1 left): WING_FAN_SPREAD_REACH_DEG from folded, toward
// WING_FAN_FULL_DEG.
int16_t actuators_wing_fan_spread_deg(uint8_t side);

// Advances staggered starts and releases a group when its travel is done. Call every loop.
void actuators_tick();

// True from the first start of a move until the last servo's travel plus its current tail
// has elapsed. power_actuators_disable() refuses while this is true.
bool actuators_motion_in_progress();

// Channel full-off for a group: a wing held against gravity then draws no hold current
// while the eye moves. Done automatically when a move completes, except for the wings while they are held
// (actuators_wings with hold). Releasing the wings group by hand, or everything, also ends that hold.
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
