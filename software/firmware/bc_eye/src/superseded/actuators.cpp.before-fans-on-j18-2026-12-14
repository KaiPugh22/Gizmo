#include "actuators.h"

#include <Arduino.h>
#include <crown_log.h>

#include "board_drivers.h"
#include "config.h"

// The PCA9685 itself is lib/pca9685. What is left here is the part that is the crown's
// and not the part's: which channel is which limb, how many may start at once, and when
// anything is allowed to move at all.

namespace {

// Right before left in each pair: the stagger then starts the right (back) wing first.
const uint8_t WING_SERVOS[] = {SERVO_WING_R, SERVO_WING_L, SERVO_WING_R_FAN, SERVO_WING_L_FAN};
const uint8_t EYE_SERVOS[] = {SERVO_EYE_1, SERVO_EYE_2, SERVO_EYE_3, SERVO_EYE_4};
static_assert(sizeof(EYE_SERVOS) == EYE_ROLE_COUNT && sizeof(EYE_ROLE_PLUG) == EYE_ROLE_COUNT &&
                  sizeof(EYE_CENTRE_DEG) / sizeof(EYE_CENTRE_DEG[0]) == EYE_ROLE_COUNT &&
                  sizeof(EYE_SIGN) == EYE_ROLE_COUNT,
              "one plug, centre and sign per eye role");

struct PendingStart {
  uint8_t channel;
  uint16_t width_counts;
  uint32_t due_ms;
  bool done;
};

PendingStart g_pending[4];
uint8_t g_pending_count = 0;
ActGroup g_moving_group = ACT_GROUP_WINGS;
bool g_moving = false;
uint32_t g_motion_ends_ms = 0;
uint32_t g_last_release_ms = 0;
bool g_wings_hold = false;  // the assembly pose: wings stay powered after their move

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

bool move_channels(ActGroup group, Phase phase, const uint8_t *channels, const int16_t *angles, uint8_t count);

// Each eye role's limits in worn degrees from its centre (config.h): {most negative, most positive}.
void eye_worn_span(EyeRole role, int16_t *lo, int16_t *hi) {
  switch (role) {
    case EYE_LOOK: *lo = -EYE_LOOK_MAX_DEG; *hi = EYE_LOOK_MAX_DEG; return;
    case EYE_TILT: *lo = -EYE_TILT_MAX_DEG; *hi = EYE_TILT_MAX_DEG; return;
    default: *lo = -EYE_LID_SHUT_DEG; *hi = EYE_LID_PAST_OPEN_MAX_DEG; return;  // the lids: + opens
  }
}

}  // namespace

// docs/wings-assembly.md, "Angles and limits".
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

// docs/eye-orientation.md, "Roles" and "Limits".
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

bool actuators_eye_pose(const EyePose &pose, Phase phase) {
  // The lids first: they ride on the eye's stubs, so they are powered before it turns (eye HANDOFF section 9).
  const uint8_t ch[4] = {actuators_eye_channel(EYE_LID_R), actuators_eye_channel(EYE_LID_L),
                         actuators_eye_channel(EYE_LOOK), actuators_eye_channel(EYE_TILT)};
  const int16_t a[4] = {actuators_eye_command(EYE_LID_R, pose.lid_r), actuators_eye_command(EYE_LID_L, pose.lid_l),
                        actuators_eye_command(EYE_LOOK, pose.look), actuators_eye_command(EYE_TILT, pose.tilt)};
  return move_channels(ACT_GROUP_EYE, phase, ch, a, 4);
}

bool actuators_eye_look(float x, Phase phase) { return actuators_eye_pose(actuators_eye_look_pose(x), phase); }

bool actuators_eye_lids(int16_t open_deg, Phase phase) {
  const uint8_t ch[2] = {actuators_eye_channel(EYE_LID_R), actuators_eye_channel(EYE_LID_L)};
  const int16_t a[2] = {actuators_eye_command(EYE_LID_R, open_deg), actuators_eye_command(EYE_LID_L, open_deg)};
  return move_channels(ACT_GROUP_EYE, phase, ch, a, 2);
}

void actuators_wings_release() {
  g_wings_hold = false;
  if (g_moving && g_moving_group == ACT_GROUP_WINGS) {
    return;  // actuators_tick() lets them go when the move finishes
  }
  actuators_release(ACT_GROUP_WINGS);
}

bool actuators_begin() { return pca9685_begin(board_pca9685_config()); }

bool actuators_reinit() {
  LOG("pca9685: reinitialising after a brownout");
  actuators_outputs_disable();
  g_moving = false;
  g_pending_count = 0;
  g_wings_hold = false;  // the reinit writes every channel full-off
  return pca9685_reinit();
}

void actuators_outputs_enable() { pca9685_outputs_enable(); }
void actuators_outputs_disable() { pca9685_outputs_disable(); }
bool actuators_outputs_enabled() { return pca9685_outputs_enabled(); }
uint8_t actuators_last_error() { return pca9685_last_error(); }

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

bool actuators_move(ActGroup group, Phase phase, const int16_t *angles, uint8_t count) {
  uint8_t group_count = 0;
  const uint8_t *channels = actuators_group_servos(group, &group_count);
  return actuators_move_channels(group, phase, channels, angles, count < group_count ? count : group_count);
}

bool actuators_wings(WingStage stage, Phase phase, bool hold) {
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
  if (move_channels(ACT_GROUP_WINGS, phase, ch, a, 2)) {
    return true;
  }
  g_wings_hold = was_holding;  // refused: nothing changed
  return false;
}

// Any wing move from outside (the console's `wing`, the bench sweep) ends a hold, as any wings command does.
bool actuators_move_channels(ActGroup group, Phase phase, const uint8_t *channels, const int16_t *angles,
                             uint8_t count) {
  if (group == ACT_GROUP_WINGS) {
    const bool was_holding = g_wings_hold;
    g_wings_hold = false;
    if (move_channels(group, phase, channels, angles, count)) {
      return true;
    }
    g_wings_hold = was_holding;
    return false;
  }
  return move_channels(group, phase, channels, angles, count);
}

namespace {

bool move_channels(ActGroup group, Phase phase, const uint8_t *channels, const int16_t *angles, uint8_t count) {
  if (!phase_may_drive_actuators(phase)) {
    LOG("actuators: refused a %s move in phase %s", actuators_group_name(group),
        phase_name(phase));
    return false;
  }
  if (!pca9685_outputs_enabled()) {
    return false;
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
        LOG("actuators: LED%u is not an eye servo, eye move refused", channels[i]);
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
  g_pending_count = 0;
  for (uint8_t i = 0; i < count; i++) {
    int16_t angle = angles[i];
    int16_t lo = 0, hi = 180;
    const bool wing = actuators_wing_limits(channels[i], &lo, &hi);
    if ((wing || actuators_eye_limits(channels[i], &lo, &hi)) && (angle < lo || angle > hi)) {
      // The one clamp every wing and eye move passes: config.h's hard limits, docs/wings-assembly.md and
      // docs/eye-orientation.md.
      const int16_t held = angle < lo ? lo : hi;
      LOG("actuators: %s LED%u asked %d, held to its limit %d", wing ? "wing" : "eye", channels[i], angle, held);
      angle = held;
    }
    g_pending[g_pending_count].channel = channels[i];
    g_pending[g_pending_count].width_counts = pca9685_angle_to_counts(angle);
    g_pending[g_pending_count].due_ms = now + (i / per_step) * step_ms;
    g_pending[g_pending_count].done = false;
    g_pending_count++;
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
  if (!g_moving) {
    return;
  }
  const uint32_t now = millis();

  for (uint8_t i = 0; i < g_pending_count; i++) {
    PendingStart &p = g_pending[i];
    if (!p.done && (int32_t)(now - p.due_ms) >= 0) {
      pca9685_channel_pulse(p.channel, p.width_counts);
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
    g_pending_count = 0;
  }
}

bool actuators_motion_in_progress() { return g_moving; }

void actuators_release(ActGroup group) {
  if (group == ACT_GROUP_WINGS) {
    g_wings_hold = false;
  }
  // Stalled servos are released a frame apart rather than all at once.
  uint8_t count = 0;
  const uint8_t *channels = actuators_group_servos(group, &count);
  for (uint8_t i = 0; i < count; i++) {
    const uint32_t since = millis() - g_last_release_ms;
    if (since < STALL_RELEASE_GAP_MS) {
      delay(STALL_RELEASE_GAP_MS - since);
    }
    pca9685_channel_full_off(channels[i]);
    g_last_release_ms = millis();
  }
}

void actuators_release_all() {
  actuators_release(ACT_GROUP_WINGS);
  actuators_release(ACT_GROUP_EYE);
}

bool actuators_stone(StoneId stone, bool on, Phase phase) {
  if (!phase_may_drive_actuators(phase)) {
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
