// Bench console commands for the mechanism (debug build only): single servo groups, the wings'
// stages and assembly hold, the eye's poses, the end-to-end sweeps, the stones and the bench jog.
// Called from console.cpp's handle_line(); see commands.h for the list. Every move still goes
// through actuators.cpp, so the limits, the staggered starts and the state rules all apply.
#include "console/console.h"

#if BRINGUP_CONSOLE

#include <Arduino.h>
#include <crown_dsp.h>
#include <crown_log.h>
#include <math.h>
#include <string.h>

#include "board_pins.h"
#include "config.h"
#include "console/commands.h"
#include "console/console.h"
#include "mechanism/actuators.h"
#include "power/power.h"
#include "reading/reading.h"
#include "sensors/eeg.h"
#include "sensors/imu.h"

namespace console_commands {

// ============================================================================== the servos

// Purpose: `wing a [b c d]` / `eye a [b c d]` - move a group's servos to raw angles, in plug order.
// Inputs: the group, and up to four angles in degrees.  Outputs: the servos move (clamped to their
// limits by actuators.cpp), or a refusal is printed. Needs `act on` first.
void cmd_move(ActGroup group, const char *args) {
  int16_t angles[4] = {90, 90, 90, 90};
  uint8_t count = 0;                        // only the servos given an angle move
  const char *p = args;
  while (count < 4 && *p) {
    angles[count++] = (int16_t)atoi(p);
    while (*p && *p != ' ') p++;
    while (*p == ' ') p++;
  }
  if (count == 0) {
    LOG("move: give at least one angle");
    return;
  }
  if (!power_actuators_enabled()) {
    LOG("move: ACT_EN is low - `act on` first");
    return;
  }
  if (!actuators_move(group, g_state, angles, count)) {
    LOG("move: refused");
    return;
  }
  LOG("move: %s started", actuators_group_name(group));
}

// Purpose: `eye roles` - print each eye servo's role, plug, centre, sign and limits, and the poses.
// Inputs: none.  Outputs: printed only; nothing moves. The eye as worn: REFERENCE.md, "The third eye as worn".
// Roles, signs and limits are config.h's; this only prints and asks.
void cmd_eye_roles() {
  static const uint8_t J22_PIN[4] = {7, 8, 10, 12};  // EYE_1..4
  LOG("eye: mounted turned 90 deg, motors up. Worn + = look to the wearer's right, tilt up, lid opens");
  for (uint8_t r = 0; r < EYE_ROLE_COUNT; r++) {
    const EyeRole role = (EyeRole)r;
    const uint8_t ch = actuators_eye_channel(role);
    int16_t lo = 0, hi = 0;
    actuators_eye_limits(ch, &lo, &hi);
    LOG("  %-20s EYE_%u (LED%u, J22.%u)  centre %3d  sign %+d  limits %3d..%3d", actuators_eye_role_name(role),
        EYE_ROLE_PLUG[r], ch, J22_PIN[EYE_ROLE_PLUG[r] - 1], EYE_CENTRE_DEG[r], EYE_SIGN[r], lo, hi);
  }
  const EyePose left = actuators_eye_look_pose(-1.0f);
  const EyePose right = actuators_eye_look_pose(1.0f);
  LOG("  look -1 (wearer's left): look %d, tilt %d | look +1 (right): look %d, tilt %d",
      actuators_eye_command(EYE_LOOK, left.look), actuators_eye_command(EYE_TILT, left.tilt),
      actuators_eye_command(EYE_LOOK, right.look), actuators_eye_command(EYE_TILT, right.tilt));
  LOG("  lids right / left: gaze-open %d / %d, shut %d / %d",
      actuators_eye_command(EYE_LID_R, EYE_LID_GAZE_OPEN_DEG), actuators_eye_command(EYE_LID_L, EYE_LID_GAZE_OPEN_DEG),
      actuators_eye_command(EYE_LID_R, -EYE_LID_SHUT_DEG), actuators_eye_command(EYE_LID_L, -EYE_LID_SHUT_DEG));
  LOG("  boot and `eye centre`: look %d; the reveal: look %d", actuators_eye_command(EYE_LOOK, 0),
      actuators_eye_command(EYE_LOOK, EYE_REVEAL_LOOK_DEG));
}

// Purpose: `eye ...` - drive the third eye by what it does as worn.
// Inputs: `roles`, raw angles, `look <-1..1>` (-1 = wearer's left), `centre`, `open` or `shut`.
// Outputs: the eye moves (or a refusal is printed). Needs `act on` first.
void cmd_eye(const char *args) {
  if (!strcmp(args, "roles")) {
    cmd_eye_roles();
    return;
  }
  if ((*args >= '0' && *args <= '9') || *args == '-' || *args == '+') {
    cmd_move(ACT_GROUP_EYE, args);  // raw angles, plug order; actuators.cpp clamps them
    return;
  }
  const bool look = !strncmp(args, "look", 4) && (args[4] == ' ' || args[4] == '\0');
  const bool centre = !strcmp(args, "centre") || !strcmp(args, "center") || !strcmp(args, "rest");
  const bool open = !strcmp(args, "open");
  const bool shut = !strcmp(args, "shut");
  if (!(look || centre || open || shut)) {
    LOG("eye: <a> [<b> <c> <d>], look <-1..1>, centre, open, shut or roles");
    return;
  }
  float x = 0.0f;
  if (look) {
    const char *p = args + 4;
    while (*p == ' ') p++;
    if (!*p) {
      LOG("eye: look <-1..1>, -1 = the wearer's left, +1 = right");
      return;
    }
    x = (float)atof(p);
    if (x < -1.0f || x > 1.0f) {
      LOG("eye: look %.2f is outside -1..1, held to %+d", (double)x, x < 0.0f ? -1 : 1);
    }
  }
  if (!power_actuators_enabled()) {
    LOG("eye: ACT_EN is low - `act on` first");
    return;
  }
  bool started;
  if (look || centre) {
    const EyePose pose = look ? actuators_eye_look_pose(x) : actuators_eye_rest_pose();
    started = actuators_eye_pose(pose, g_state);
    if (started) {
      LOG("eye: look %d, tilt %d, lids %d / %d (worn deg) = %d %d %d %d", pose.look, pose.tilt, pose.lid_r,
          pose.lid_l, actuators_eye_command(EYE_LOOK, pose.look), actuators_eye_command(EYE_TILT, pose.tilt),
          actuators_eye_command(EYE_LID_R, pose.lid_r), actuators_eye_command(EYE_LID_L, pose.lid_l));
    }
  } else {
    const int16_t opening = open ? EYE_LID_GAZE_OPEN_DEG : (int16_t)-EYE_LID_SHUT_DEG;
    started = actuators_eye_lids(opening, g_state);
    if (started) {
      LOG("eye: lids %s, right %d left %d", open ? "open" : "shut", actuators_eye_command(EYE_LID_R, opening),
          actuators_eye_command(EYE_LID_L, opening));
    }
  }
  if (!started) {
    LOG("eye: refused");
  }
}

// Blocks until the current servo move finishes, keeping the supply guard running meanwhile.
void wait_for_motion() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(true);
    delay(2);
  }
}

// Purpose: `wings limits` - print each wing servo's end angles and hard limits.
// Inputs: none.  Outputs: printed only.
void cmd_wing_limits() {
  static const struct {
    uint8_t channel;
    const char *name;
  } SERVOS[] = {{SERVO_WING_R, "right swing"}, {SERVO_WING_L, "left swing "},
                {SERVO_WING_R_FAN, "right fan  "}, {SERVO_WING_L_FAN, "left fan   "}};
  for (const auto &s : SERVOS) {
    int16_t lo = 0, hi = 0;
    actuators_wing_limits(s.channel, &lo, &hi);
    const bool fan = (s.channel == SERVO_WING_R_FAN || s.channel == SERVO_WING_L_FAN);
    const uint8_t side = (s.channel == SERVO_WING_L || s.channel == SERVO_WING_L_FAN) ? 1 : 0;
    if (fan) {
      // The fans are pin servos on J18 since 2026-12-14 (fan_servo_config), not U22 channels.
      LOG("  %s %s  folded %3d  spread %3d (full %3d)  limits %3d..%3d", s.name,
          side ? "P0.03 J18.10" : "P0.02 J18.9 ", WING_FAN_FOLDED_DEG[side], actuators_wing_fan_spread_deg(side),
          WING_FAN_FULL_DEG[side], lo, hi);
    } else {
      LOG("  %s LED%-2u        folded %3d  in %3d  limits %3d..%3d", s.name, s.channel,
          WING_SWING_FOLDED_DEG[side], WING_SWING_IN_DEG[side], lo, hi);
    }
  }
  LOG("  assembly pose = every servo at its folded end%s", actuators_wings_holding() ? " (held now)" : "");
}

// `wings rest` and `wings assemble`: the closing order from any pose (as boot homing does), so a built wing
// never swings with its fan open. REFERENCE.md, "Wings: angles, limits and assembly".
void wings_to_rest(bool hold) {
  const WingStage order[] = {WINGS_FAN_FOLD, WINGS_SWING_OUT};
  for (WingStage stage : order) {
    if (!actuators_wings(stage, g_state, hold)) {
      LOG("wings: refused");
      return;
    }
    wait_for_motion();
  }
  if (hold) {
    LOG("wings: HELD at the assembly pose - swings R %d L %d, fans R %d L %d. `wings release` lets go",
        WING_SWING_FOLDED_DEG[0], WING_SWING_FOLDED_DEG[1], WING_FAN_FOLDED_DEG[0], WING_FAN_FOLDED_DEG[1]);
  } else {
    LOG("wings: at rest, limp");
  }
}

// Purpose: `wings ...` - drive both wings through their named stages.
// Inputs: `in`, `spread`, `fold`, `out`, `rest`, `assemble` (rest, then held stiff), `release` or `limits`.
// Outputs: the wings move (or a refusal is printed). Needs `act on` first, except `limits` and `release`.
void cmd_wings(const char *args) {
  if (!strcmp(args, "limits")) {
    cmd_wing_limits();
    return;
  }
  if (!strcmp(args, "release")) {
    actuators_wings_release();
    LOG("wings: released, limp");
    return;
  }
  const bool rest = !strcmp(args, "rest");
  const bool assemble = !strcmp(args, "assemble");
  WingStage stage = WINGS_SWING_IN;
  if (rest || assemble) {
    // the stages are chosen in wings_to_rest()
  } else if (!strcmp(args, "in")) stage = WINGS_SWING_IN;
  else if (!strcmp(args, "spread")) stage = WINGS_FAN_SPREAD;
  else if (!strcmp(args, "fold")) stage = WINGS_FAN_FOLD;
  else if (!strcmp(args, "out")) stage = WINGS_SWING_OUT;
  else {
    LOG("wings: in, spread, fold, out, rest, assemble, release or limits");
    return;
  }
  if (!power_actuators_enabled()) {
    LOG("wings: ACT_EN is low - `act on` first");
    return;
  }
  if (rest || assemble) {
    wings_to_rest(assemble);
    return;
  }
  if (actuators_wings(stage, g_state)) {
    LOG("wings: started");
  } else {
    LOG("wings: refused");
  }
}

// ------------------------------------------------------------------ bench servo sweeps
//
// For watching a mechanism move with nobody typing: `sweep wings|eye|all` drives every
// servo in the group from one end of its limits to the other and back, for ever;
// `eye assemble` sweeps the eye once and then holds it at the rest pose, the angle the
// horns go on at; `sweep off` stops either and brings the rail down. Everything goes
// through power_actuators_enable() and actuators_move(), so the boot hold-off, the V5
// floor and the state rules still apply, and nothing moves outside IDLE.
//
// On a charger or the power bank there is no laptop to type into. Build with
// BENCH_SWEEP_AT_BOOT set to a SweepMode number and the sweep starts from boot instead:
//   PLATFORMIO_BUILD_FLAGS=-DBENCH_SWEEP_AT_BOOT=4 pio run -e bc_eye_debug -t upload

#ifndef BENCH_SWEEP_AT_BOOT
#define BENCH_SWEEP_AT_BOOT 0
#endif

enum SweepMode : uint8_t {
  SWEEP_OFF = 0,
  SWEEP_WINGS,         // 1: both wing swings end to end
  SWEEP_EYE,           // 2: all four eye servos end to end
  SWEEP_ALL,           // 3: wings, then eye, then both back
  SWEEP_EYE_ASSEMBLY,  // 4: the eye once end to end, then held at the rest pose
};

constexpr uint32_t SWEEP_STEP_MS = 700;  // a pause at each end, long enough to see

SweepMode g_sweep = (SweepMode)BENCH_SWEEP_AT_BOOT;
uint8_t g_sweep_step = 0;
uint32_t g_sweep_next_ms = 0;

void start_sweep(SweepMode mode) {
  g_sweep = mode;
  g_sweep_step = 0;
  g_sweep_next_ms = millis();
}

// Motion stops first, then the outputs, then the rail: the same order as everywhere else.
void stop_sweep() {
  g_sweep = SWEEP_OFF;
  wait_for_motion();
  actuators_release_all();
  actuators_outputs_disable();
  power_actuators_disable(false);
  LOG("sweep: off, rail down");
}

// Every servo of `group` to one end (0) or the other (180); actuators_move() clamps each
// request to that servo's own limits.
void move_group_to_end(ActGroup group, bool high_end) {
  uint8_t count = 0;
  actuators_group_servos(group, &count);
  int16_t angles[8];
  for (uint8_t i = 0; i < count && i < 8; i++) angles[i] = high_end ? 180 : 0;
  actuators_move(group, g_state, angles, count);
}

// Called every loop pass from console_tick(). Does nothing unless a sweep is running.
void sweep_tick() {
  if (g_sweep == SWEEP_OFF || (int32_t)(millis() - g_sweep_next_ms) < 0) return;
  if (g_state != STATE_IDLE) {
    g_sweep = SWEEP_OFF;  // a reading has started: it brought the rail down itself
    LOG("sweep: stopped - the crown is in %s", state_name(g_state));
    return;
  }
  if (power_fault() != POWER_FAULT_NONE) return;
  if (actuators_motion_in_progress()) return;  // each step waits for the last to finish
  if (!power_actuators_enabled()) {
    if (!power_actuators_enable(g_state)) {
      g_sweep_next_ms = millis() + 500;  // V5 has not settled yet: try again shortly
      return;
    }
    actuators_outputs_enable();
  }

  if (g_sweep == SWEEP_EYE_ASSEMBLY) {
    if (g_sweep_step < 2) {  // once to each end, so you can see it is alive
      move_group_to_end(ACT_GROUP_EYE, g_sweep_step == 1);
      g_sweep_step++;
      g_sweep_next_ms = millis() + SWEEP_STEP_MS;
    } else {  // then the rest pose, re-sent so the servos stay stiff while horns go on
      if (actuators_eye_pose(actuators_eye_rest_pose(), g_state) && g_sweep_step == 2) {
        LOG("sweep: eye at its assembly angles (rest pose), held");
        g_sweep_step = 3;
      }
      g_sweep_next_ms = millis();
    }
    return;
  }

  // Wings and eye never move together, so SWEEP_ALL takes them in turn.
  ActGroup group = ACT_GROUP_WINGS;
  bool high_end = (g_sweep_step & 1) != 0;
  if (g_sweep == SWEEP_EYE) group = ACT_GROUP_EYE;
  if (g_sweep == SWEEP_ALL) {
    group = (g_sweep_step & 1) ? ACT_GROUP_EYE : ACT_GROUP_WINGS;
    high_end = (g_sweep_step & 2) != 0;
  }
  move_group_to_end(group, high_end);
  g_sweep_step = (uint8_t)((g_sweep_step + 1) & 3);
  g_sweep_next_ms = millis() + SWEEP_STEP_MS;
}

// Purpose: `sweep wings|eye|all|off` - start or stop a continuous sweep.  Inputs: the group, or `off`.
// Outputs: starts or stops the sweep; sweep_tick() does the moving.
void cmd_sweep(const char *args) {
  if (!strcmp(args, "off")) stop_sweep();
  else if (!strcmp(args, "wings")) start_sweep(SWEEP_WINGS);
  else if (!strcmp(args, "eye")) start_sweep(SWEEP_EYE);
  else if (!strcmp(args, "all")) start_sweep(SWEEP_ALL);
  else LOG("sweep: wings | eye | all | off");
}

// ============================================================================== the stones

// Purpose: `stone <1-4> on|off` - light or darken one stone.
// Inputs: 1 wands, 2 cups, 3 swords, 4 pentacles, then on or off.  Outputs: the stone, or a refusal
// saying why (ACT_EN, OE, state).
void cmd_stone(const char *args) {
  const int which = atoi(args);
  const bool on = strstr(args, "on") != nullptr;
  if (which < 1 || which > 4) {
    LOG("stone: 1 wands, 2 cups, 3 swords, 4 pentacles");
    return;
  }
  static const StoneId IDS[] = {STONE_WANDS, STONE_CUPS, STONE_SWORDS, STONE_PENTACLES};
  if (!actuators_stone(IDS[which - 1], on, g_state)) {
    LOG("stone: refused (ACT_EN %s, OE %s, state %s)",
        power_actuators_enabled() ? "high" : "low",
        actuators_outputs_enabled() ? "on" : "off", state_name(g_state));
    return;
  }
  LOG("stone %d %s", which, on ? "on" : "off");
}

// `jog <servo> <deg>` / `jog off` / `jog list` - the bench jog (actuators_jog, tools/jog.py). One servo held at a raw
// angle, NOT clamped to its limits, for finding a mechanism's real ends by eye.
// Inputs: a servo name and an angle, `off` or `list`.  Outputs: that servo moves and holds. Only in IDLE.
void cmd_jog(const char *args) {
  if (!strcmp(args, "off")) {
    actuators_jog_off();
    LOG("jog: off");
    return;
  }
  static const char *const NAMES[] = {"look", "tilt", "lidr", "lidl", "swingr", "swingl", "fanr", "fanl"};
  if (!strcmp(args, "list")) {
    for (const char *n : NAMES) {
      uint8_t ch = 0;
      actuators_jog_channel(n, &ch);
      int16_t lo = 0, hi = 0;
      if (!actuators_wing_limits(ch, &lo, &hi)) actuators_eye_limits(ch, &lo, &hi);
      LOG("jog list: %s servo %u start %d limits %d..%d", n, ch, actuators_jog_start_deg(ch), lo, hi);
    }
    return;
  }
  char name[12] = {0};
  int deg = 0;
  if (sscanf(args, "%11s %d", name, &deg) != 2) {
    LOG("jog: `jog <look|tilt|lidr|lidl|swingr|swingl|fanr|fanl> <deg>`, `jog off` or `jog list`");
    return;
  }
  uint8_t ch = 0;
  if (!actuators_jog_channel(name, &ch)) {
    LOG("jog: no servo called %s", name);
    return;
  }
  actuators_jog(ch, (int16_t)deg, g_state);
}

void cmd_eye_assemble() { start_sweep(SWEEP_EYE_ASSEMBLY); }

}  // namespace console_commands

#endif  // BRINGUP_CONSOLE
