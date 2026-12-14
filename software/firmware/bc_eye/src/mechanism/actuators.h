// The mechanism: the eye's four servos, the wings' four servos and the four stones.
//
// WHAT IS WHERE
//   Most outputs are channels on U22, a PCA9685 PWM chip at 0x40 (pca9685.cpp drives the chip). Each wing
//   (her "4646 Geared Swing", hardware/cad/wings/README.md) has two servos: the swing (turntable) on a U22
//   channel, and the fan (cam cassette) on an nRF pin on J18 (lib/pin_servo), since 2026-12-14 - see
//   SERVO_WING_R_FAN. The stones are LEDs switched by U22 channels too.
//
// HOW A MOVE WORKS (actuators.cpp)
//   1. A caller asks for a move: a pose of the eye, a stage of the wings, or raw angles for a group.
//   2. The move is refused unless the crown's state allows actuators (crown_state.h), the outputs are enabled,
//      U22 initialised, and the OTHER group is not still moving: wings and eye never move at the same time.
//   3. Every angle passes the one clamp: each wing and eye servo has hard limits built from config.h, and an
//      angle past them is held to the limit (and logged).
//   4. The starts are staggered so the servos' start-up current does not land at once: wings one at a time
//      30 ms apart, the eye two per 20 ms frame. They are queued and fired by actuators_tick().
//   5. Hobby servos give no position feedback, so "finished" is a timer: the last start plus a full swing plus
//      a tail. Then the group goes limp (full-off), unless the wings are held for assembly.
//
// WHY THE GROUP RULES MATTER
//   They are what make a 5 V 2 A powerbank enough, and they are the owner's own allowance. Worst case with them
//   kept is about 1.45 A for tens of milliseconds, against a 2 A supply. Without them, five servos starting
//   together browns the whole crown out.
//
// INPUTS AND OUTPUTS
//   In: move requests (from reading.cpp's reveal, main.cpp's boot homing, the console), the crown's state, and
//   whether the actuator rail VACT is up (power.cpp, through actuators_set_rail_query()).
//   Out: servo pulses and stone on/off, through pca9685.cpp and lib/pin_servo.
//   main.cpp calls actuators_begin() once and actuators_tick() every loop pass.
//
// Source: netlist.txt section 3 (FIRMWARE RULES), hardware/electronics/gpio-allocation.md
// ("PCA9685 channels").
#pragma once

#include <stdint.h>

#include "crown_state.h"

// Channel numbers 0 to 15 are U22's, from the table in gpio-allocation.md. The eye servos are
// deliberately not LED0-3: EYE_4 is LED9, because J22 pin 12 was the pad left over.
// 16 and up (SERVO_PIN_FIRST) are not U22 channels: they are servos pulsed straight from an nRF pin
// (fan_servo_config() in actuators.cpp, index = channel - SERVO_PIN_FIRST). They are numbered past U22's
// sixteen so that no slip can ever send one of their pulses to a U22 output.
enum ServoId : uint8_t {
  SERVO_EYE_1 = 0,   // LED0 -> J22.7
  SERVO_EYE_2 = 1,   // LED1 -> J22.8
  SERVO_EYE_3 = 2,   // LED2 -> J22.10
  SERVO_WING_L = 3,  // LED3 -> J22.1: the left wing's swing (turntable) servo
  SERVO_WING_R = 4,  // LED4 -> J22.2: the right wing's swing servo
  SERVO_EYE_4 = 9,   // LED9 -> J22.12
  // The fans, on J18 (Kai, 2026-12-14). Only the signal goes there; each fan takes VACT and GND_MAIN from its
  // wing's swing lead on J22. Until 2026-12-14 they were U22's LED10/LED11, hand-wired, which rev1 does not
  // bring out.
  SERVO_WING_R_FAN = 16,  // P0.02 -> J18.9 (grey jumper), pin servo 0
  SERVO_WING_L_FAN = 17,  // P0.03 -> J18.10 (green jumper), pin servo 1
};
constexpr uint8_t SERVO_PIN_FIRST = 16;

// The wing moves, in the only orders the two wings may use (hardware/cad/wings/README.md, "Both wings"): the left
// wing sits 21 mm in front of the right, and the right (back) wing must never be swinging while the left is in.
enum WingStage : uint8_t {
  WINGS_SWING_IN = 0,  // both swing in from the side, the right first
  WINGS_FAN_SPREAD,    // then both fans open
  WINGS_FAN_FOLD,      // closing: both fans fold first
  WINGS_SWING_OUT,     // then both swing out, the LEFT first
};

// The eye's four servos by what each does as WORN (REFERENCE.md, "The third eye as worn"): the eye is mounted
// turned 90 deg, motors up. Which EYE_n plug each role is on is EYE_ROLE_PLUG in config.h.
enum EyeRole : uint8_t {
  EYE_LOOK = 0,    // left/right: the design's PITCH servo. + = toward the wearer's right
  EYE_TILT = 1,    // up/down: the design's YAW servo. + = up. No input drives it: held centred
  EYE_LID_R = 2,   // the lid on the wearer's right: the design's "UPPER" lid. + = opens
  EYE_LID_L = 3,   // the lid on the wearer's left: the design's "LOWER" lid. + = opens
  EYE_ROLE_COUNT = 4,
};

// An eye pose in worn degrees from the centre, signs as in EyeRole.
struct EyePose {
  int16_t look;
  int16_t tilt;
  int16_t lid_r;
  int16_t lid_l;
};

// The four stones, one per suit, each a U22 channel driving a MOSFET gate.
enum StoneId : uint8_t {
  STONE_WANDS = 5,      // LED5 -> Q1.G1
  STONE_CUPS = 6,       // LED6 -> Q1.G2
  STONE_SWORDS = 7,     // LED7 -> Q2.G1
  STONE_PENTACLES = 8,  // LED8 -> Q2.G2
};

// The two groups that may never move at the same time.
enum ActGroup : uint8_t {
  ACT_GROUP_WINGS = 0,
  ACT_GROUP_EYE = 1,
  ACT_GROUP_COUNT = 2,
};

// ------------------------------------------------------------------------------------ start-up and the kill

// Purpose: start the fan pin servos (pins held low) and U22, in the boot order the notes set out: a bus clear
//          if SDA is stuck, a general-call software reset, then every channel written full-off and read back.
//          Leaves the outputs still disabled - PWM_OE stays high until actuators_outputs_enable().
// Inputs:  none.  Outputs: true if U22 answered and every channel is off. Called once by main.cpp at boot.
bool actuators_begin();

// Purpose: re-run that initialisation. Needed after a brownout: the PCA9685 only resets below 0.2 V, so a dip
//          can leave it with stale registers and the outputs it had before. Also drops any move and any hold.
// Inputs:  none.  Outputs: true if U22 came back. Called by main.cpp when power.cpp reports a brownout.
bool actuators_reinit();

// Purpose: PWM_OE low, so U22's channels drive their pins. Only valid once ACT_EN is up and the TPS22918 ramp
//          has finished, which power_actuators_enable() waits out. Every channel is full-off at this point, so
//          nothing moves until a move is asked for.
// Inputs:  none.  Outputs: none.
void actuators_outputs_enable();

// Purpose: PWM_OE high: the hard actuator kill. Takes effect in the PCA9685's output stage, so it does not
//          depend on I2C working. It also stops the pin servos (the fans) and drives their pins low; while the
//          outputs are disabled no pin servo is pulsed, the same as the PCA9685's. Ends any bench jog.
// Inputs:  none.  Outputs: none.
void actuators_outputs_disable();
bool actuators_outputs_enabled();

// --------------------------------------------------------------------------------------------- moving

// Purpose: queue a move of one group. `angles` holds the group's servos in the order given by
//          actuators_group_servos(). Every angle is clamped to its servo's hard limits first (wings and eye).
//          Starts inside the group are staggered: the wings by at least 30 ms, and the eye two at a time.
//          Call actuators_tick() to let that play out.
// Inputs:  the group, the crown's state, the angles (0-180 command degrees) and how many.
// Outputs: false if the other group is still moving (wings and eye never move in the same frame), if the
//          outputs are disabled or U22 is dead, or in a state where actuators may not run.
bool actuators_move(ActGroup group, CrownState state, const int16_t *angles, uint8_t count);

// Purpose: the same, for chosen channels of a group in a chosen order: the stagger follows that order. A wing
//          move made this way ends an assembly hold.
// Inputs:  as actuators_move(), plus the channels (ServoId) to move.  Outputs: as actuators_move().
bool actuators_move_channels(ActGroup group, CrownState state, const uint8_t *channels, const int16_t *angles,
                             uint8_t count);

// Purpose: one stage of the wings, with the angles and orders in config.h. Call the stages in order, each once
//          the last has finished moving: SWING_IN then FAN_SPREAD to open, FAN_FOLD then SWING_OUT to close.
// Inputs:  the stage, the crown's state, and hold: true keeps every wing servo powered after the move instead
//          of letting it go limp (the assembly pose, REFERENCE.md, "Wings: angles, limits and assembly"). Any
//          later wing move without hold, or actuators_wings_release(), ends the hold.
// Outputs: false if refused, for the same reasons as actuators_move(); a refused stage changes nothing.
bool actuators_wings(WingStage stage, CrownState state, bool hold = false);

// Purpose: end a hold and let the wing servos go limp (once any wing move in progress has finished).
// Inputs:  none.  Outputs: none.
void actuators_wings_release();
bool actuators_wings_holding();

// Purpose: the hard limits of a wing servo, from the ends and margins in config.h. Every wing move is clamped
//          to them inside actuators_move_channels(), so no command can drive a wing past them.
// Inputs:  a channel.  Outputs: lo and hi in command degrees; false for a channel that is not a wing servo.
bool actuators_wing_limits(uint8_t channel, int16_t *lo, int16_t *hi);

// Purpose: the fan's spread-stage angle for one wing: WING_FAN_SPREAD_REACH_DEG from folded, toward
//          WING_FAN_FULL_DEG.
// Inputs:  side, 0 right or 1 left.  Outputs: the command angle.
int16_t actuators_wing_fan_spread_deg(uint8_t side);

// ------------------------------------------------------------------------------------------------ the eye

// Purpose: map between the eye's roles and the U22 channels they are plugged into (EYE_ROLE_PLUG in config.h).
// Inputs/outputs: actuators_eye_channel: a role -> its channel. actuators_eye_role_of: a channel -> its role
//                 (false if it is not an eye servo). actuators_eye_role_name: a role -> a name for logs.
uint8_t actuators_eye_channel(EyeRole role);
bool actuators_eye_role_of(uint8_t channel, EyeRole *role);
const char *actuators_eye_role_name(EyeRole role);

// Purpose: turn a worn angle into the servo command: its centre plus its sign times the angle. Not clamped
//          here: the move is.
// Inputs:  a role and a worn angle in degrees (signs as in EyeRole).  Outputs: the command angle.
int16_t actuators_eye_command(EyeRole role, int16_t worn_deg);

// Purpose: the hard limits of an eye servo, in command degrees, from config.h's centre, sign and limits. Every
//          eye move is clamped to them inside actuators_move_channels(), as the wings are to theirs.
// Inputs:  a channel.  Outputs: lo and hi; false for a channel that is not an eye servo.
bool actuators_eye_limits(uint8_t channel, int16_t *lo, int16_t *hi);

// Purpose: the named poses (REFERENCE.md, "The third eye as worn", "Poses"). rest: centred, lids at gaze-open
//          (boot). reveal: the same, looking EYE_REVEAL_LOOK_DEG. look(x): looking across EYE_LOOK_GAZE_DEG,
//          tilt centred (or levelled when looking left), lids at gaze-open.
// Inputs:  look_pose takes x from -1 (the wearer's left) to +1 (right); outside -1..1 is held to it, NaN
//          looks ahead.  Outputs: the pose, in worn degrees.
EyePose actuators_eye_rest_pose();
EyePose actuators_eye_reveal_pose();
EyePose actuators_eye_look_pose(float x);

// Purpose: move all four eye servos to a pose: the lids start first, so they are powered before the eye
//          turns, then look and tilt a frame later (two starts a frame). Then limp, like every eye move.
//          actuators_eye_look() is the same for a look_pose(x).
// Inputs:  the pose (or x) and the crown's state.  Outputs: false if refused, as actuators_move().
bool actuators_eye_pose(const EyePose &pose, CrownState state);
bool actuators_eye_look(float x, CrownState state);

// Purpose: move both lids only, to an opening in worn degrees. Look and tilt are not touched.
// Inputs:  open_deg (0 = open, -EYE_LID_SHUT_DEG = shut) and the state.  Outputs: as actuators_move().
bool actuators_eye_lids(int16_t open_deg, CrownState state);

// ------------------------------------------------------------------------------------ bench jog (console)

// Purpose: bench jog (tools/jog.py; REFERENCE.md, "Wings: angles, limits and assembly", "Servo jog"): ONE servo
//          held stiff at a raw angle, NOT clamped to its limits - that is the point, it is how the real ends of
//          a mechanism are found by eye before the limits are set. It holds until actuators_jog_off(), any
//          move or release, the hard kill, or JOG_IDLE_RELEASE_MS with no new jog.
// Inputs:  a channel, an angle 0 to 180, the state. Only in state idle, with the outputs, U22 and VACT up,
//          nothing moving and no wing hold.  Outputs: false if refused.
bool actuators_jog(uint8_t channel, int16_t angle, CrownState state);
void actuators_jog_off();
bool actuators_jog_active();
// Purpose: the channel a jog name means. Inputs: "look", "tilt", "lidr", "lidl", "swingr", "swingl", "fanr" or
//          "fanl". Outputs: the channel; false if the name is none of those.
bool actuators_jog_channel(const char *name, uint8_t *channel);
// Purpose: where a jog should start for a channel. Inputs: a channel.
// Outputs: the eye at its rest pose, a wing servo at its folded end, 90 for anything else.
int16_t actuators_jog_start_deg(uint8_t channel);

// ------------------------------------------------------------------------------------ every loop pass

// Purpose: fire the staggered starts that are due, and release a group when its travel time is done. It also
//          stops the pin servos whenever the rail query (below) says VACT is down, and lets go of a forgotten
//          jog. Call every loop pass, and inside any wait that blocks the loop.
// Inputs:  the clock.  Outputs: servo pulses and releases.
void actuators_tick();

// Purpose: tell the actuators how to learn whether VACT is up (power_actuators_enabled on the board). A pin
//          servo is pulsed only while it answers true, and actuators_tick() stops any that are pulsing the
//          moment it answers false: a pin held high into a servo whose rail is down feeds that servo through
//          its signal wire. U22's outputs have their own kill (OE); the pins have only this.
// Inputs:  the query function. Unset (the host checks) means the rail counts as up.  Outputs: none.
void actuators_set_rail_query(bool (*rail_up)());

// Purpose: whether a move is under way. Outputs: true from the first start of a move until the last servo's
//          travel plus its current tail has elapsed. power_actuators_disable() refuses while this is true.
bool actuators_motion_in_progress();

// Purpose: channels full-off for a group (or both), a frame apart: a wing held against gravity then draws no
//          hold current while the eye moves. Done automatically when a move completes, except for the wings
//          while they are held (actuators_wings with hold). Releasing the wings group by hand, or everything,
//          also ends that hold, and a jog on that group.
// Inputs:  the group.  Outputs: none.
void actuators_release(ActGroup group);
void actuators_release_all();

// ------------------------------------------------------------------------------------------------ stones

// Purpose: light or darken one stone. Stones are full on or full off, never dimmed: a switching current on
//          GND_MAIN beside the front end is exactly what the quiet rules are protecting. Four stones at full
//          draw 80 mA at most, set by R82 to R85, so no current cap is needed.
// Inputs:  the stone, on or off, the state.  Outputs: false if the state or the outputs do not allow it.
bool actuators_stone(StoneId stone, bool on, CrownState state);
// Purpose: all four stones off, whatever the state (used when a reading ends or stops).
void actuators_stones_all_off();

// Purpose: a group's channels (in the order actuators_move() takes angles) and its name for logs.
// Inputs:  the group.  Outputs: the channel list and its length in *count; or the name.
const uint8_t *actuators_group_servos(ActGroup group, uint8_t *count);
const char *actuators_group_name(ActGroup group);
