#include "actuators.h"

#include <Arduino.h>
#include <crown_log.h>

#include "board_drivers.h"
#include "config.h"

// The PCA9685 itself is lib/pca9685. What is left here is the part that is the crown's
// and not the part's: which channel is which limb, how many may start at once, and when
// anything is allowed to move at all.

namespace {

const uint8_t WING_SERVOS[] = {SERVO_WING_L, SERVO_WING_R};
const uint8_t EYE_SERVOS[] = {SERVO_EYE_1, SERVO_EYE_2, SERVO_EYE_3, SERVO_EYE_4};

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

}  // namespace

bool actuators_begin() { return pca9685_begin(board_pca9685_config()); }

bool actuators_reinit() {
  LOG("pca9685: reinitialising after a brownout");
  actuators_outputs_disable();
  g_moving = false;
  g_pending_count = 0;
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

  uint8_t group_count = 0;
  const uint8_t *channels = actuators_group_servos(group, &group_count);
  if (count > group_count) {
    count = group_count;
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
    g_pending[g_pending_count].channel = channels[i];
    g_pending[g_pending_count].width_counts = pca9685_angle_to_counts(angles[i]);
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
    actuators_release(g_moving_group);
    g_moving = false;
    g_pending_count = 0;
  }
}

bool actuators_motion_in_progress() { return g_moving; }

void actuators_release(ActGroup group) {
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
