#include "mechanism/actuators.h"

#include <Arduino.h>
#include <crown_log.h>
#include <pin_servo.h>
#include <string.h>

#include "board_pins.h"
#include "config.h"
#include "mechanism/pca9685.h"

// The mechanism's rules: which channel is which limb, the one clamp, how many servos may start at once, the
// move timer, holds, the bench jog and the stones. actuators.h has the step-by-step of a move.
//
// The PCA9685 chip itself is in pca9685.cpp, and the two servos on nRF pins (the fans) are lib/pin_servo.
// What is left here is the part that is the crown's and not the parts'. Every output goes through
// out_pulse() / out_off(), which pick the right driver for the channel.
//
// File layout: private helpers, the limits and poses, start-up and the kill, moves (move_channels() is the
// one place a move is checked, clamped and queued), actuators_tick(), release, stones, then the bench jog.

namespace {

// The two wing fan servos, straight off the nRF on J18's spare ports (Kai, 2026-12-14): rev1 does not bring
// U22's LED10/LED11 out, and J18 pins 9 and 10 beat a wire soldered to a TSSOP leg. Index 0 is the right fan
// (P0.02, J18.9, grey jumper), index 1 the left (P0.03, J18.10, green). Only the signal goes to J18: each fan
// takes VACT and GND_MAIN from its wing's swing lead on J22, never J18's GND_EEG. Both are low-frequency-only
// ports, which a 50 Hz servo pulse is. README.md, "Wings: angles, limits and assembly", "Wiring".
PinServoConfig fan_servo_config() {
  PinServoConfig config;
  config.pins[0] = (uint8_t)PIN_BRK_P0_02;  // right fan
  config.pins[1] = (uint8_t)PIN_BRK_P0_03;  // left fan
  config.count = 2;
  config.servo_min_us = SERVO_MIN_US;  // the same angle-to-pulse map as U22's servos
  config.servo_max_us = SERVO_MAX_US;
  return config;
}

// Right before left in each pair: the stagger then starts the right (back) wing first.
const uint8_t WING_SERVOS[] = {SERVO_WING_R, SERVO_WING_L, SERVO_WING_R_FAN, SERVO_WING_L_FAN};
const uint8_t EYE_SERVOS[] = {SERVO_EYE_1, SERVO_EYE_2, SERVO_EYE_3, SERVO_EYE_4};
static_assert(sizeof(EYE_SERVOS) == EYE_ROLE_COUNT && sizeof(EYE_ROLE_PLUG) == EYE_ROLE_COUNT &&
                  sizeof(EYE_CENTRE_DEG) / sizeof(EYE_CENTRE_DEG[0]) == EYE_ROLE_COUNT &&
                  sizeof(EYE_SIGN) == EYE_ROLE_COUNT,
              "one plug, centre and sign per eye role");

// One servo start waiting for its turn in the stagger. A move fills g_queued_starts; actuators_tick() fires each
// entry when due_ms arrives.
struct PendingStart {
  uint8_t channel;
  int16_t angle;  // already clamped; turned into U22 counts or a pin pulse when it fires
  uint32_t due_ms;
  bool done;
};

PendingStart g_queued_starts[4];
uint8_t g_queued_starts_count = 0;
ActGroup g_moving_group = ACT_GROUP_WINGS;
bool g_moving = false;
uint32_t g_motion_ends_ms = 0;
uint32_t g_last_release_ms = 0;
bool g_wings_hold = false;  // the assembly pose: wings stay powered after their move
bool (*g_rail_up)() = nullptr;  // power_actuators_enabled on the board; unset = up (host checks)
// Whether U22 came up (begin, and the last reinit). The fans are not on U22, so without this a dead U22 would
// leave them moving while the swings stay put (review 2026-12-14): every servo follows U22 into the dead state.
bool g_servo_driver_ok = false;
// The bench jog: which channel is held (-1 none) and when it was last told where to be.
int16_t g_jog_channel = -1;
uint32_t g_jog_ms = 0;
constexpr uint32_t JOG_IDLE_RELEASE_MS = 20000;  // a forgotten jog goes limp on its own

// Whether VACT is up, per the query power.cpp gave us (always true on the host checks).
bool rail_up() { return g_rail_up == nullptr || g_rail_up(); }

// Channels 16 and up are pin servos (actuators.h, SERVO_PIN_FIRST); the rest are U22's.
bool is_pin_servo(uint8_t channel) { return channel >= SERVO_PIN_FIRST; }

// One pulse, to whichever driver owns the channel. A pin servo follows U22's OE: while the outputs are
// disabled (the hard kill), U22 is dead or the rail is down, it is not pulsed, and its pin stays low.
bool out_pulse(uint8_t channel, int16_t angle) {
  if (is_pin_servo(channel)) {
    if (!pca9685_outputs_enabled() || !g_servo_driver_ok || !rail_up()) {
      pin_servo_stop((uint8_t)(channel - SERVO_PIN_FIRST));
      return false;
    }
    return pin_servo_pulse((uint8_t)(channel - SERVO_PIN_FIRST), angle);
  }
  if (!pca9685_channel_pulse(channel, pca9685_angle_to_counts(angle))) {
    // U22 stopped taking writes mid-session (bus held, part dropped out). Count it dead until a reinit
    // succeeds, so a swing that never moved cannot be followed by the fans spreading (review 2026-12-14).
    if (g_servo_driver_ok) {
      LOG("actuators: U22 write failed on LED%u - every servo refused until a reinit", channel);
    }
    g_servo_driver_ok = false;
    pin_servo_all_stop();
    return false;
  }
  return true;
}

// Limp: U22's full-off bit, or a pin servo's pulses ended at its next period boundary (none cut short) and its pin
// held low.
void out_off(uint8_t channel) {
  if (is_pin_servo(channel)) {
    pin_servo_off((uint8_t)(channel - SERVO_PIN_FIRST));
  } else {
    pca9685_channel_full_off(channel);
  }
}

// The limits of the servo whose two ends are a and b, with past_a allowed beyond a and past_b beyond b.
void span_of(int16_t a, int16_t past_a, int16_t b, int16_t past_b, int16_t *lo, int16_t *hi) {
  if (a <= b) {
    *lo = a - past_a;
    *hi = b + past_b;
  } else {
    *lo = b - past_b;
    *hi = a + past_a;
  }
  if (*lo < 0) *lo = 0;
  if (*hi > 180) *hi = 180;
}

// Declared here, defined below the public move functions: the one place a move is checked, clamped and queued.
bool move_channels(ActGroup group, CrownState state, const uint8_t *channels, const int16_t *angles, uint8_t count);

// Each eye role's limits in worn degrees from its centre (config.h): {most negative, most positive}.
void eye_worn_span(EyeRole role, int16_t *lo, int16_t *hi) {
  switch (role) {
    case EYE_LOOK: *lo = -EYE_LOOK_MAX_DEG; *hi = EYE_LOOK_MAX_DEG; return;
    case EYE_TILT: *lo = -EYE_TILT_MAX_DEG; *hi = EYE_TILT_MAX_DEG; return;
    default: *lo = -EYE_LID_SHUT_DEG; *hi = EYE_LID_PAST_OPEN_MAX_DEG; return;  // the lids: + opens
  }
}

}  // namespace

// README.md, "Wings: angles, limits and assembly", "Angles and limits".
bool actuators_wing_limits(uint8_t channel, int16_t *lo, int16_t *hi) {
  switch (channel) {
    case SERVO_WING_R:
      span_of(WING_SWING_FOLDED_DEG[0], WING_SWING_PAST_FOLDED_MAX_DEG, WING_SWING_IN_DEG[0],
              WING_SWING_PAST_IN_MAX_DEG, lo, hi);
      return true;
    case SERVO_WING_L:
      span_of(WING_SWING_FOLDED_DEG[1], WING_SWING_PAST_FOLDED_MAX_DEG, WING_SWING_IN_DEG[1],
              WING_SWING_PAST_IN_MAX_DEG, lo, hi);
      return true;
    case SERVO_WING_R_FAN:
      span_of(WING_FAN_FOLDED_DEG[0], WING_FAN_PAST_END_MAX_DEG, WING_FAN_FULL_DEG[0], WING_FAN_PAST_END_MAX_DEG,
              lo, hi);
      return true;
    case SERVO_WING_L_FAN:
      span_of(WING_FAN_FOLDED_DEG[1], WING_FAN_PAST_END_MAX_DEG, WING_FAN_FULL_DEG[1], WING_FAN_PAST_END_MAX_DEG,
              lo, hi);
      return true;
    default:
      return false;
  }
}

int16_t actuators_wing_fan_spread_deg(uint8_t side) {
  const int16_t folded = WING_FAN_FOLDED_DEG[side ? 1 : 0];
  const int16_t full = WING_FAN_FULL_DEG[side ? 1 : 0];
  return full >= folded ? (int16_t)(folded + WING_FAN_SPREAD_REACH_DEG)
                        : (int16_t)(folded - WING_FAN_SPREAD_REACH_DEG);
}

bool actuators_wings_holding() { return g_wings_hold; }

// README.md, "The third eye as worn", "Roles" and "Limits".
uint8_t actuators_eye_channel(EyeRole role) {
  return EYE_SERVOS[EYE_ROLE_PLUG[role < EYE_ROLE_COUNT ? role : 0] - 1];
}

bool actuators_eye_role_of(uint8_t channel, EyeRole *role) {
  for (uint8_t r = 0; r < EYE_ROLE_COUNT; r++) {
    if (actuators_eye_channel((EyeRole)r) == channel) {
      *role = (EyeRole)r;
      return true;
    }
  }
  return false;
}

const char *actuators_eye_role_name(EyeRole role) {
  switch (role) {
    case EYE_LOOK: return "look (left/right)";
    case EYE_TILT: return "tilt (up/down)";
    case EYE_LID_R: return "lid, wearer's right";
    case EYE_LID_L: return "lid, wearer's left";
    default: return "?";
  }
}

int16_t actuators_eye_command(EyeRole role, int16_t worn_deg) {
  return (int16_t)(EYE_CENTRE_DEG[role] + EYE_SIGN[role] * worn_deg);
}

bool actuators_eye_limits(uint8_t channel, int16_t *lo, int16_t *hi) {
  EyeRole role;
  if (!actuators_eye_role_of(channel, &role)) {
    return false;
  }
  int16_t worn_lo, worn_hi;
  eye_worn_span(role, &worn_lo, &worn_hi);
  const int16_t a = actuators_eye_command(role, worn_lo);
  const int16_t b = actuators_eye_command(role, worn_hi);
  *lo = a < b ? a : b;
  *hi = a < b ? b : a;
  if (*lo < 0) *lo = 0;
  if (*hi > 180) *hi = 180;
  return true;
}

EyePose actuators_eye_rest_pose() {
  return EyePose{0, 0, EYE_LID_GAZE_OPEN_DEG, EYE_LID_GAZE_OPEN_DEG};
}

EyePose actuators_eye_reveal_pose() {
  EyePose pose = actuators_eye_rest_pose();
  pose.look = EYE_REVEAL_LOOK_DEG;
  return pose;
}

EyePose actuators_eye_look_pose(float x) {
  if (!(x >= -1.0f)) x = (x != x) ? 0.0f : -1.0f;  // NaN looks ahead
  if (x > 1.0f) x = 1.0f;
  const float deg = x * (float)EYE_LOOK_GAZE_DEG;
  EyePose pose = actuators_eye_rest_pose();
  pose.look = (int16_t)(deg < 0.0f ? deg - 0.5f : deg + 0.5f);
  // Looking left tips the eye down through the yaw linkage; EYE_LOOK_LEVEL_LEFT_DEG tilts it back (0 = off).
  const float level = x < 0.0f ? -x * (float)EYE_LOOK_LEVEL_LEFT_DEG : 0.0f;
  pose.tilt = (int16_t)(level + 0.5f);
  return pose;
}

bool actuators_eye_pose(const EyePose &pose, CrownState state) {
  // The lids first: they ride on the eye's stubs, so they are powered before it turns (eye HANDOFF section 9).
  const uint8_t ch[4] = {actuators_eye_channel(EYE_LID_R), actuators_eye_channel(EYE_LID_L),
                         actuators_eye_channel(EYE_LOOK), actuators_eye_channel(EYE_TILT)};
  const int16_t a[4] = {actuators_eye_command(EYE_LID_R, pose.lid_r), actuators_eye_command(EYE_LID_L, pose.lid_l),
                        actuators_eye_command(EYE_LOOK, pose.look), actuators_eye_command(EYE_TILT, pose.tilt)};
  return move_channels(ACT_GROUP_EYE, state, ch, a, 4);
}

bool actuators_eye_look(float x, CrownState state) { return actuators_eye_pose(actuators_eye_look_pose(x), state); }

bool actuators_eye_lids(int16_t open_deg, CrownState state) {
  const uint8_t ch[2] = {actuators_eye_channel(EYE_LID_R), actuators_eye_channel(EYE_LID_L)};
  const int16_t a[2] = {actuators_eye_command(EYE_LID_R, open_deg), actuators_eye_command(EYE_LID_L, open_deg)};
  return move_channels(ACT_GROUP_EYE, state, ch, a, 2);
}

void actuators_wings_release() {
  g_wings_hold = false;
  if (g_moving && g_moving_group == ACT_GROUP_WINGS) {
    return;  // actuators_tick() lets them go when the move finishes
  }
  actuators_release(ACT_GROUP_WINGS);
}

bool actuators_begin() {
  if (!pin_servo_begin(fan_servo_config())) {  // the fan pins low first: they have no OE of their own
    LOG("pin_servo: no free PWM module for every fan - those fans will not move");
  }
  g_servo_driver_ok = pca9685_begin();
  return g_servo_driver_ok;
}

void actuators_set_rail_query(bool (*rail_up_fn)()) { g_rail_up = rail_up_fn; }

bool actuators_reinit() {
  LOG("pca9685: reinitialising after a brownout");
  actuators_outputs_disable();
  g_moving = false;
  g_queued_starts_count = 0;
  g_wings_hold = false;  // the reinit writes every channel full-off
  pin_servo_all_stop();   // and the pin servos the same
  g_servo_driver_ok = pca9685_reinit();
  return g_servo_driver_ok;
}

void actuators_outputs_enable() { pca9685_outputs_enable(); }
void actuators_outputs_disable() {
  g_jog_channel = -1;  // the kill takes the jog with it
  pca9685_outputs_disable();
  pin_servo_all_stop();  // the fans have no OE: stop their pulses at once and hold the pins low
}
bool actuators_outputs_enabled() { return pca9685_outputs_enabled(); }

const uint8_t *actuators_group_servos(ActGroup group, uint8_t *count) {
  if (group == ACT_GROUP_WINGS) {
    *count = sizeof(WING_SERVOS);
    return WING_SERVOS;
  }
  *count = sizeof(EYE_SERVOS);
  return EYE_SERVOS;
}

const char *actuators_group_name(ActGroup group) {
  return group == ACT_GROUP_WINGS ? "wings" : "eye";
}

bool actuators_move(ActGroup group, CrownState state, const int16_t *angles, uint8_t count) {
  uint8_t group_count = 0;
  const uint8_t *channels = actuators_group_servos(group, &group_count);
  return actuators_move_channels(group, state, channels, angles, count < group_count ? count : group_count);
}

bool actuators_wings(WingStage stage, CrownState state, bool hold) {
  // Angles in config.h are {right, left}. Opening starts the right wing first, closing the left.
  uint8_t ch[2];
  int16_t a[2];
  switch (stage) {
    case WINGS_SWING_IN:
      ch[0] = SERVO_WING_R; ch[1] = SERVO_WING_L;
      a[0] = WING_SWING_IN_DEG[0]; a[1] = WING_SWING_IN_DEG[1];
      break;
    case WINGS_FAN_SPREAD:
      ch[0] = SERVO_WING_R_FAN; ch[1] = SERVO_WING_L_FAN;
      a[0] = actuators_wing_fan_spread_deg(0); a[1] = actuators_wing_fan_spread_deg(1);
      break;
    case WINGS_FAN_FOLD:
      ch[0] = SERVO_WING_R_FAN; ch[1] = SERVO_WING_L_FAN;
      a[0] = WING_FAN_FOLDED_DEG[0]; a[1] = WING_FAN_FOLDED_DEG[1];
      break;
    case WINGS_SWING_OUT:
    default:
      ch[0] = SERVO_WING_L; ch[1] = SERVO_WING_R;   // the left (front) wing leaves first
      a[0] = WING_SWING_FOLDED_DEG[1]; a[1] = WING_SWING_FOLDED_DEG[0];
      break;
  }
  const bool was_holding = g_wings_hold;
  g_wings_hold = hold;
  if (move_channels(ACT_GROUP_WINGS, state, ch, a, 2)) {
    return true;
  }
  g_wings_hold = was_holding;  // refused: nothing changed
  return false;
}

// Any wing move from outside (the console's `wing`, the bench sweep) ends a hold, as any wings command does.
bool actuators_move_channels(ActGroup group, CrownState state, const uint8_t *channels, const int16_t *angles,
                             uint8_t count) {
  if (group == ACT_GROUP_WINGS) {
    const bool was_holding = g_wings_hold;
    g_wings_hold = false;
    if (move_channels(group, state, channels, angles, count)) {
      return true;
    }
    g_wings_hold = was_holding;
    return false;
  }
  return move_channels(group, state, channels, angles, count);
}

namespace {

// The checks, in order: the state allows actuators; the outputs are on; U22 is alive; a jog is ended; the other
// group is not moving; the count is 1-4; every eye channel really is an eye servo; no eye move while the wings
// are held. Then the other group is released, each angle clamped, the starts queued with their stagger, and
// the end-of-move time set. Returns false (and changes nothing) at the first check that fails.
bool move_channels(ActGroup group, CrownState state, const uint8_t *channels, const int16_t *angles, uint8_t count) {
  if (!state_may_drive_actuators(state)) {
    LOG("actuators: refused a %s move in state %s", actuators_group_name(group),
        state_name(state));
    return false;
  }
  if (!pca9685_outputs_enabled()) {
    return false;
  }
  if (!g_servo_driver_ok) {
    LOG("actuators: U22 did not initialise, %s move refused", actuators_group_name(group));
    return false;
  }
  if (g_jog_channel >= 0) {
    actuators_jog_off();  // a real move ends a bench jog
  }
  if (g_moving) {
    // Wings and eye never move in the same frame. Finish one group, then the other.
    LOG("actuators: %s busy, %s move refused", actuators_group_name(g_moving_group),
        actuators_group_name(group));
    return false;
  }

  if (count == 0 || count > 4) {
    return false;
  }

  if (group == ACT_GROUP_EYE) {
    int16_t lo, hi;
    for (uint8_t i = 0; i < count; i++) {
      if (!actuators_eye_limits(channels[i], &lo, &hi)) {
        LOG("actuators: servo %u is not an eye servo, eye move refused", channels[i]);
        return false;
      }
    }
  }

  if (group == ACT_GROUP_EYE && g_wings_hold) {
    // An eye move would cut the held wings (below). Wings and eye never move together, and a held wing is
    // one being assembled, so the eye waits for `wings release`.
    LOG("actuators: wings held for assembly, eye move refused - `wings release` first");
    return false;
  }

  // Cut the pulses to the other group first, so a wing is not holding against gravity
  // while the eye moves.
  actuators_release(group == ACT_GROUP_WINGS ? ACT_GROUP_EYE : ACT_GROUP_WINGS);

  // Stagger the starts. Wings: one surge at a time, at least 30 ms apart - it still looks
  // simultaneous. Eye: at most two starting in the same frame.
  const uint32_t frame_ms = 1000u / SERVO_FRAME_HZ;
  const uint32_t step_ms =
      (group == ACT_GROUP_WINGS) ? WING_START_STAGGER_MS : frame_ms;
  const uint8_t per_step =
      (group == ACT_GROUP_WINGS) ? 1 : EYE_MAX_SIMULTANEOUS_STARTS;

  const uint32_t now = millis();
  g_queued_starts_count = 0;
  for (uint8_t i = 0; i < count; i++) {
    int16_t angle = angles[i];
    int16_t lo = 0, hi = 180;
    const bool wing = actuators_wing_limits(channels[i], &lo, &hi);
    if ((wing || actuators_eye_limits(channels[i], &lo, &hi)) && (angle < lo || angle > hi)) {
      // The one clamp every wing and eye move passes: config.h's hard limits (README.md, "Wings: angles,
      // limits and assembly" and "The third eye as worn").
      const int16_t held = angle < lo ? lo : hi;
      LOG("actuators: %s servo %u asked %d, held to its limit %d", wing ? "wing" : "eye", channels[i], angle, held);
      angle = held;
    }
    g_queued_starts[g_queued_starts_count].channel = channels[i];
    g_queued_starts[g_queued_starts_count].angle = angle;
    g_queued_starts[g_queued_starts_count].due_ms = now + (i / per_step) * step_ms;
    g_queued_starts[g_queued_starts_count].done = false;
    g_queued_starts_count++;
  }

  const uint32_t last_start = now + ((count - 1) / per_step) * step_ms;
  g_moving_group = group;
  g_moving = true;
  g_motion_ends_ms = last_start + SERVO_FULL_SWING_MS + SERVO_MOVING_TAIL_MS;

  actuators_tick();  // fire anything already due
  return true;
}

}  // namespace

void actuators_tick() {
  if (!rail_up()) {
    // VACT is down: no pin servo may be pulsing into it (actuators_set_rail_query). Cheap when they are off.
    for (uint8_t i = 0; i < PIN_SERVO_MAX; i++) {
      if (pin_servo_active(i)) {
        pin_servo_stop(i);
      }
    }
  }
  if (g_jog_channel >= 0 && (millis() - g_jog_ms) >= JOG_IDLE_RELEASE_MS) {
    LOG("jog: no new step for %lu s - servo %d let go", (unsigned long)(JOG_IDLE_RELEASE_MS / 1000), g_jog_channel);
    actuators_jog_off();
  }
  if (!g_moving) {
    return;
  }
  const uint32_t now = millis();

  for (uint8_t i = 0; i < g_queued_starts_count; i++) {
    PendingStart &p = g_queued_starts[i];
    if (!p.done && (int32_t)(now - p.due_ms) >= 0) {
      out_pulse(p.channel, p.angle);
      p.done = true;
    }
  }

  if ((int32_t)(now - g_motion_ends_ms) >= 0) {
    // Travel plus the tail has elapsed. These are open-loop hobby servos, so this is the
    // only notion of "stopped" available: there is no position feedback to wait on.
    // Held wings (the assembly pose) stay powered until `wings release` or the next wing move.
    if (!(g_moving_group == ACT_GROUP_WINGS && g_wings_hold)) {
      actuators_release(g_moving_group);
    }
    g_moving = false;
    g_queued_starts_count = 0;
  }
}

bool actuators_motion_in_progress() { return g_moving; }

void actuators_release(ActGroup group) {
  if (group == ACT_GROUP_WINGS) {
    g_wings_hold = false;
  }
  if (g_jog_channel >= 0) {
    uint8_t n = 0;
    const uint8_t *chs = actuators_group_servos(group, &n);
    for (uint8_t i = 0; i < n; i++) {
      if (chs[i] == (uint8_t)g_jog_channel) g_jog_channel = -1;  // released below with the rest of its group
    }
  }
  // Stalled servos are released a frame apart rather than all at once.
  uint8_t count = 0;
  const uint8_t *channels = actuators_group_servos(group, &count);
  for (uint8_t i = 0; i < count; i++) {
    const uint32_t since = millis() - g_last_release_ms;
    if (since < STALL_RELEASE_GAP_MS) {
      delay(STALL_RELEASE_GAP_MS - since);
    }
    out_off(channels[i]);
    g_last_release_ms = millis();
  }
}

void actuators_release_all() {
  actuators_release(ACT_GROUP_WINGS);
  actuators_release(ACT_GROUP_EYE);
}

bool actuators_stone(StoneId stone, bool on, CrownState state) {
  if (!state_may_drive_actuators(state)) {
    return false;
  }
  if (!pca9685_outputs_enabled()) {
    return false;
  }
  // Full on or full off only. Never a PWM value here: the stones sit on GND_MAIN beside
  // the front end, and dimming them would put a switching current on it.
  return on ? pca9685_channel_full_on((uint8_t)stone)
            : pca9685_channel_full_off((uint8_t)stone);
}

void actuators_stones_all_off() {
  pca9685_channel_full_off((uint8_t)STONE_WANDS);
  pca9685_channel_full_off((uint8_t)STONE_CUPS);
  pca9685_channel_full_off((uint8_t)STONE_SWORDS);
  pca9685_channel_full_off((uint8_t)STONE_PENTACLES);
}

// ---------------------------------------------------------------------------------------------- bench jog

namespace {

// The names tools/jog.py and the console's `jog` use for each servo.
struct JogName {
  const char *name;
  bool eye;
  uint8_t which;  // EyeRole, or the wing ServoId
};
const JogName JOG_NAMES[] = {
    {"look", true, EYE_LOOK},          {"tilt", true, EYE_TILT},
    {"lidr", true, EYE_LID_R},         {"lidl", true, EYE_LID_L},
    {"swingr", false, SERVO_WING_R},   {"swingl", false, SERVO_WING_L},
    {"fanr", false, SERVO_WING_R_FAN}, {"fanl", false, SERVO_WING_L_FAN},
};

}  // namespace

bool actuators_jog_channel(const char *name, uint8_t *channel) {
  for (const JogName &j : JOG_NAMES) {
    if (!strcmp(name, j.name)) {
      *channel = j.eye ? actuators_eye_channel((EyeRole)j.which) : j.which;
      return true;
    }
  }
  return false;
}

int16_t actuators_jog_start_deg(uint8_t channel) {
  EyeRole role;
  if (actuators_eye_role_of(channel, &role)) {
    const EyePose rest = actuators_eye_rest_pose();
    const int16_t worn[4] = {rest.look, rest.tilt, rest.lid_r, rest.lid_l};
    return actuators_eye_command(role, worn[role]);
  }
  switch (channel) {
    case SERVO_WING_R: return WING_SWING_FOLDED_DEG[0];
    case SERVO_WING_L: return WING_SWING_FOLDED_DEG[1];
    case SERVO_WING_R_FAN: return WING_FAN_FOLDED_DEG[0];
    case SERVO_WING_L_FAN: return WING_FAN_FOLDED_DEG[1];
    default: return 90;
  }
}

bool actuators_jog(uint8_t channel, int16_t angle, CrownState state) {
  if (state != STATE_IDLE) {
    LOG("jog: only in state idle");
    return false;
  }
  int16_t lo, hi;
  const bool wing = actuators_wing_limits(channel, &lo, &hi);
  if (!wing && !actuators_eye_limits(channel, &lo, &hi)) {
    LOG("jog: servo %u is not a wing or eye servo", channel);
    return false;
  }
  if (!pca9685_outputs_enabled() || !g_servo_driver_ok || !rail_up()) {
    LOG("jog: outputs, U22 or VACT not up - `act on` and `oe on` first");
    return false;
  }
  if (g_moving) {
    LOG("jog: a move is still running");
    return false;
  }
  if (g_wings_hold) {
    LOG("jog: wings are held for assembly - `wings release` first");
    return false;
  }
  if (angle < 0) angle = 0;
  if (angle > 180) angle = 180;
  if (g_jog_channel >= 0 && g_jog_channel != (int16_t)channel) {
    actuators_jog_off();  // one servo at a time
  }
  // Wings and eye never powered together: let the other group go first.
  actuators_release(wing ? ACT_GROUP_EYE : ACT_GROUP_WINGS);
  if (!out_pulse(channel, angle)) {
    LOG("jog: the pulse was refused");
    return false;
  }
  g_jog_channel = channel;
  g_jog_ms = millis();
  LOG("jog: servo %u at %d (its limits %d..%d)%s", channel, angle, lo, hi,
      (angle < lo || angle > hi) ? "  OUTSIDE ITS LIMITS" : "");
  return true;
}

void actuators_jog_off() {
  if (g_jog_channel < 0) {
    return;
  }
  const uint8_t ch = (uint8_t)g_jog_channel;
  g_jog_channel = -1;
  out_off(ch);
  LOG("jog: servo %u let go", ch);
}

bool actuators_jog_active() { return g_jog_channel >= 0; }
