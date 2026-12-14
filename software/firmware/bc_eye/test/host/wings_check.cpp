// Host check of the wing limits, the clamp and the assembly hold in src/actuators.cpp, built from the shipped
// source with the PCA9685 recorded instead of driven. REFERENCE.md, "Wings: angles, limits and assembly".
//
//   make wings_check && ./wings_check
#include <stdio.h>
#include <stdlib.h>

#include "mechanism/actuators.h"
#include "mechanism/pca9685.h"
#include <pin_servo.h>
#include "config.h"

uint32_t g_fake_ms = 1000;

// What each U22 channel is doing: -1 off, otherwise the angle it was last pulsed to.
static int g_ch[18];  // U22's sixteen, then the two pin servos (16, 17)
static bool g_oe = true;

static bool g_pca_alive = true;  // false: U22 does not answer
bool pca9685_begin() { return g_pca_alive; }
bool pca9685_reinit() { for (int &c : g_ch) c = -1; return g_pca_alive; }
void pca9685_outputs_enable() { g_oe = true; }
void pca9685_outputs_disable() { g_oe = false; }
bool pca9685_outputs_enabled() { return g_oe; }
// A U22 call for channel 16 or up would be a pin servo's pulse sent to the wrong driver: counted, not recorded.
static int g_pca_misrouted = 0;
bool pca9685_channel_full_off(uint8_t ch) { if (ch >= 16) { g_pca_misrouted++; return false; } g_ch[ch] = -1; return true; }
bool pca9685_channel_full_on(uint8_t ch) { if (ch >= 16) { g_pca_misrouted++; return false; } g_ch[ch] = 999; return true; }
static bool g_pca_writes_fail = false;  // true: U22 stops taking writes mid-session
bool pca9685_channel_pulse(uint8_t ch, uint16_t counts) {
  if (ch >= 16) { g_pca_misrouted++; return false; }
  if (g_pca_writes_fail) return false;
  g_ch[ch] = counts - 1000;
  return true;
}
// The pin servos (the fans on J18), recorded as channels 16 + index, the numbers actuators.h gives them.
bool pin_servo_begin(const PinServoConfig &) { return true; }
bool pin_servo_pulse(uint8_t i, int16_t deg) { if (i >= 2) return false; g_ch[16 + i] = deg; return true; }
void pin_servo_off(uint8_t i) { if (i < 2) g_ch[16 + i] = -1; }
void pin_servo_stop(uint8_t i) { if (i < 2) g_ch[16 + i] = -1; }
void pin_servo_all_stop() { g_ch[16] = g_ch[17] = -1; }
bool pin_servo_active(uint8_t i) { return i < 2 && g_ch[16 + i] >= 0; }
uint16_t pca9685_angle_to_counts(int16_t deg) { return (uint16_t)(deg + 1000); }  // decoded above

static int g_fail = 0;
#define CHECK(cond, ...)                         \
  do {                                           \
    if (!(cond)) {                               \
      printf("FAIL line %d: ", __LINE__);        \
      printf(__VA_ARGS__);                       \
      printf("\n");                              \
      g_fail++;                                  \
    }                                            \
  } while (0)

static void run_for(uint32_t ms) {
  for (uint32_t t = 0; t < ms; t += 5) {
    g_fake_ms += 5;
    actuators_tick();
  }
}

static void settle() {
  int guard = 0;
  while (actuators_motion_in_progress() && guard++ < 1000) run_for(5);
}

int main() {
  for (int &c : g_ch) c = -1;
  actuators_begin();  // U22 up, as at boot (moves are refused until it is)

  // 0. The directions (REFERENCE.md, "Wings: angles, limits and assembly", "Which way each servo turns"): on each wing the swing and the fan
  // turn opposite ways, so their numbers run opposite ways; and the left is the right mirrored about 90.
  printf("directions:\n");
  for (int side = 0; side < 2; side++) {
    const int swing = WING_SWING_IN_DEG[side] - WING_SWING_FOLDED_DEG[side];
    const int fan = WING_FAN_FULL_DEG[side] - WING_FAN_FOLDED_DEG[side];
    printf("  %s: swing folded->in %+d, fan folded->full %+d\n", side ? "left " : "right", swing, fan);
    CHECK(swing * fan < 0, "%s wing: swing and fan must run opposite ways", side ? "left" : "right");
  }
  CHECK(WING_SWING_FOLDED_DEG[0] + WING_SWING_FOLDED_DEG[1] == 180 && WING_SWING_IN_DEG[0] + WING_SWING_IN_DEG[1] == 180 &&
            WING_FAN_FOLDED_DEG[0] + WING_FAN_FOLDED_DEG[1] == 180 && WING_FAN_FULL_DEG[0] + WING_FAN_FULL_DEG[1] == 180,
        "the left is the right mirrored about 90");

  // 1. The limits, from config.h's ends and margins, whichever way each servo runs.
  auto span = [](int a, int past_a, int b, int past_b, int *lo, int *hi) {
    if (a <= b) { *lo = a - past_a; *hi = b + past_b; } else { *lo = b - past_b; *hi = a + past_a; }
  };
  struct { uint8_t ch; int lo, hi; } want[4] = {{SERVO_WING_R, 0, 0}, {SERVO_WING_L, 0, 0},
                                                {SERVO_WING_R_FAN, 0, 0}, {SERVO_WING_L_FAN, 0, 0}};
  for (int side = 0; side < 2; side++) {
    span(WING_SWING_FOLDED_DEG[side], WING_SWING_PAST_FOLDED_MAX_DEG, WING_SWING_IN_DEG[side],
         WING_SWING_PAST_IN_MAX_DEG, &want[side].lo, &want[side].hi);
    span(WING_FAN_FOLDED_DEG[side], WING_FAN_PAST_END_MAX_DEG, WING_FAN_FULL_DEG[side], WING_FAN_PAST_END_MAX_DEG,
         &want[2 + side].lo, &want[2 + side].hi);
  }
  // The fan's slot ends are hard stops and the swing's in end is a stop: no limit may pass them.
  for (int side = 0; side < 2; side++) {
    CHECK(want[2 + side].lo == (WING_FAN_FOLDED_DEG[side] < WING_FAN_FULL_DEG[side] ? WING_FAN_FOLDED_DEG[side] : WING_FAN_FULL_DEG[side]) &&
              want[2 + side].hi == (WING_FAN_FOLDED_DEG[side] > WING_FAN_FULL_DEG[side] ? WING_FAN_FOLDED_DEG[side] : WING_FAN_FULL_DEG[side]),
          "fan %d: limits are its ends", side);
    const int in_limit = WING_SWING_IN_DEG[side] < WING_SWING_FOLDED_DEG[side] ? want[side].lo : want[side].hi;
    CHECK(in_limit == WING_SWING_IN_DEG[side], "swing %d: the in limit is the in end", side);
  }
  printf("limits:\n");
  for (auto &w : want) {
    int16_t lo = 0, hi = 0;
    CHECK(actuators_wing_limits(w.ch, &lo, &hi), "LED%u is a wing servo", w.ch);
    printf("  LED%-2u %3d..%3d\n", w.ch, lo, hi);
    CHECK(lo == w.lo && hi == w.hi, "LED%u limits %d..%d, want %d..%d", w.ch, lo, hi, w.lo, w.hi);
  }
  int16_t lo, hi;
  CHECK(!actuators_wing_limits(SERVO_EYE_1, &lo, &hi), "an eye servo has no wing limits");

  // 2. The fan's spread target is the reach from folded, toward full.
  printf("fan spread: R %d L %d\n", actuators_wing_fan_spread_deg(0), actuators_wing_fan_spread_deg(1));
  CHECK(abs(actuators_wing_fan_spread_deg(0) - WING_FAN_FOLDED_DEG[0]) == WING_FAN_SPREAD_REACH_DEG, "R reach");
  CHECK(abs(actuators_wing_fan_spread_deg(1) - WING_FAN_FOLDED_DEG[1]) == WING_FAN_SPREAD_REACH_DEG, "L reach");
  CHECK((actuators_wing_fan_spread_deg(0) - WING_FAN_FOLDED_DEG[0]) * (WING_FAN_FULL_DEG[0] - WING_FAN_FOLDED_DEG[0]) > 0,
        "R spreads toward full");
  CHECK((actuators_wing_fan_spread_deg(1) - WING_FAN_FOLDED_DEG[1]) * (WING_FAN_FULL_DEG[1] - WING_FAN_FOLDED_DEG[1]) > 0,
        "L spreads toward full");

  // 3. Every stage lands inside the limits, and each servo goes limp afterwards.
  printf("stages:\n");
  const WingStage stages[] = {WINGS_SWING_IN, WINGS_FAN_SPREAD, WINGS_FAN_FOLD, WINGS_SWING_OUT};
  for (WingStage s : stages) {
    CHECK(actuators_wings(s, STATE_IDLE), "stage %d starts", s);
    run_for(100);
    for (auto &w : want) {
      if (g_ch[w.ch] >= 0) CHECK(g_ch[w.ch] >= w.lo && g_ch[w.ch] <= w.hi, "stage %d LED%u at %d", s, w.ch, g_ch[w.ch]);
    }
    settle();
    for (auto &w : want) CHECK(g_ch[w.ch] == -1, "stage %d: LED%u limp after the move", s, w.ch);
  }

  // 4. A raw command past the limits is clamped, both ways.
  printf("clamp:\n");
  const uint8_t chs[] = {SERVO_WING_R, SERVO_WING_L, SERVO_WING_R_FAN, SERVO_WING_L_FAN};
  const int16_t wild_hi[] = {180, 180, 180, 180};
  const int16_t wild_lo[] = {0, 0, 0, 0};
  CHECK(actuators_move_channels(ACT_GROUP_WINGS, STATE_IDLE, chs, wild_hi, 4), "raw move starts");
  run_for(200);
  for (int i = 0; i < 4; i++) CHECK(g_ch[chs[i]] == want[i].hi, "LED%u held to %d, at %d", chs[i], want[i].hi, g_ch[chs[i]]);
  settle();
  CHECK(actuators_move_channels(ACT_GROUP_WINGS, STATE_IDLE, chs, wild_lo, 4), "raw move starts");
  run_for(200);
  for (int i = 0; i < 4; i++) CHECK(g_ch[chs[i]] == want[i].lo, "LED%u held to %d, at %d", chs[i], want[i].lo, g_ch[chs[i]]);
  settle();
  // and through actuators_move, as the console's `wing` and the bench sweep call it
  const int16_t two[] = {250, -40};
  CHECK(actuators_move(ACT_GROUP_WINGS, STATE_IDLE, two, 2), "actuators_move starts");
  run_for(100);
  CHECK(g_ch[SERVO_WING_R] == want[0].hi && g_ch[SERVO_WING_L] == want[1].lo, "actuators_move clamped");
  settle();

  // 5. The assembly hold: fold then out with hold, every servo stays powered at its folded end.
  printf("hold:\n");
  CHECK(actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true), "fold with hold");
  settle();
  CHECK(actuators_wings(WINGS_SWING_OUT, STATE_IDLE, true), "out with hold");
  settle();
  run_for(60000);
  CHECK(actuators_wings_holding(), "holding");
  CHECK(g_ch[SERVO_WING_R] == WING_SWING_FOLDED_DEG[0] && g_ch[SERVO_WING_L] == WING_SWING_FOLDED_DEG[1] &&
            g_ch[SERVO_WING_R_FAN] == WING_FAN_FOLDED_DEG[0] && g_ch[SERVO_WING_L_FAN] == WING_FAN_FOLDED_DEG[1],
        "held at folded: %d %d %d %d", g_ch[SERVO_WING_R], g_ch[SERVO_WING_L], g_ch[SERVO_WING_R_FAN],
        g_ch[SERVO_WING_L_FAN]);
  const int16_t eye[] = {90, 90, 90, 90};
  CHECK(!actuators_move(ACT_GROUP_EYE, STATE_IDLE, eye, 4), "eye refused while wings held");
  CHECK(g_ch[SERVO_WING_R] >= 0, "still held after the refused eye move");
  actuators_wings_release();
  CHECK(!actuators_wings_holding(), "release ends the hold");
  for (auto &w : want) CHECK(g_ch[w.ch] == -1, "LED%u limp after release", w.ch);

  // 6. The next wing command ends a hold: it moves, then goes limp.
  actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true);
  settle();
  CHECK(actuators_wings_holding(), "held again");
  CHECK(actuators_wings(WINGS_SWING_IN, STATE_IDLE), "a plain stage starts");
  CHECK(!actuators_wings_holding(), "a plain stage ends the hold");
  settle();
  for (auto &w : want) CHECK(g_ch[w.ch] == -1, "LED%u limp after the plain stage", w.ch);
  actuators_wings(WINGS_SWING_OUT, STATE_IDLE, true);
  settle();
  CHECK(actuators_move(ACT_GROUP_WINGS, STATE_IDLE, two, 2), "raw wing move starts");
  CHECK(!actuators_wings_holding(), "a raw wing move ends the hold");
  settle();

  // 7. A measuring state refuses, and leaves a hold as it was. Releasing everything ends it.
  actuators_wings(WINGS_SWING_OUT, STATE_IDLE, true);
  settle();
  CHECK(!actuators_wings(WINGS_SWING_IN, STATE_READING), "refused in a reading");
  CHECK(actuators_wings_holding(), "a refused move keeps the hold");
  actuators_release_all();
  CHECK(!actuators_wings_holding(), "release_all ends the hold");
  actuators_wings(WINGS_SWING_OUT, STATE_IDLE, true);
  settle();
  actuators_reinit();
  CHECK(!actuators_wings_holding(), "a reinit ends the hold");

  // 8. The fans are pin servos on J18 (2026-12-14): their pulses go to lib/pin_servo, never to U22, and they
  // obey the same kills - the hard kill (outputs disable), a reinit, and VACT down (the rail query).
  printf("fans on J18:\n");
  CHECK(SERVO_WING_R_FAN >= SERVO_PIN_FIRST && SERVO_WING_L_FAN >= SERVO_PIN_FIRST, "fans numbered as pin servos");
  CHECK(g_pca_misrouted == 0, "no pin servo call reached U22 so far (%d)", g_pca_misrouted);
  actuators_outputs_enable();  // the reinit above left them disabled, as a brownout would
  actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true);
  settle();
  CHECK(g_ch[SERVO_WING_R_FAN] == WING_FAN_FOLDED_DEG[0] && g_ch[SERVO_WING_L_FAN] == WING_FAN_FOLDED_DEG[1],
        "fans pulse on their pins: %d %d", g_ch[SERVO_WING_R_FAN], g_ch[SERVO_WING_L_FAN]);
  actuators_outputs_disable();
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "the hard kill stops the fan pins");
  actuators_release_all();
  actuators_outputs_enable();
  // A fan start still pending when the kill lands must not fire afterwards.
  CHECK(actuators_wings(WINGS_FAN_SPREAD, STATE_IDLE), "spread starts");
  actuators_outputs_disable();
  run_for(200);
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "no fan pulse after the kill: %d %d",
        g_ch[SERVO_WING_R_FAN], g_ch[SERVO_WING_L_FAN]);
  settle();
  actuators_outputs_enable();
  // VACT down: a held fan stops on the next tick, and no fan pulse starts.
  static bool s_rail = true;
  actuators_set_rail_query([]() { return s_rail; });
  actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true);
  settle();
  CHECK(g_ch[SERVO_WING_R_FAN] >= 0, "held fan pulsing with the rail up");
  s_rail = false;
  run_for(5);
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "rail down stops the fan pins");
  CHECK(actuators_wings(WINGS_FAN_SPREAD, STATE_IDLE), "a fan move with the rail down is queued");
  run_for(100);
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "but never pulses into a dead rail");
  settle();
  s_rail = true;
  actuators_set_rail_query(nullptr);
  actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true);
  settle();
  actuators_reinit();
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "a reinit stops the fan pins");
  CHECK(g_pca_misrouted == 0, "no pin servo call ever reached U22 (%d)", g_pca_misrouted);

  // 9. U22 dead (a failed begin or reinit): nothing moves, the fans included, though they are not on U22.
  printf("U22 dead:\n");
  g_pca_alive = false;
  CHECK(!actuators_reinit(), "the reinit reports U22 dead");
  actuators_outputs_enable();
  CHECK(!actuators_wings(WINGS_FAN_SPREAD, STATE_IDLE), "no fan move with U22 dead");
  run_for(100);
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "fan pins stay low with U22 dead");
  g_pca_alive = true;
  CHECK(actuators_reinit(), "U22 back");
  actuators_outputs_enable();
  CHECK(actuators_wings(WINGS_FAN_FOLD, STATE_IDLE), "moves again once U22 is back");
  settle();

  // 10. U22 stops taking writes mid-session: the swing that failed is not followed by the fans.
  printf("U22 writes fail:\n");
  g_pca_writes_fail = true;
  CHECK(actuators_wings(WINGS_SWING_IN, STATE_IDLE), "swing in queued");
  settle();
  CHECK(!actuators_wings(WINGS_FAN_SPREAD, STATE_IDLE), "no fan spread after a failed swing write");
  run_for(100);
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[SERVO_WING_L_FAN] == -1, "fan pins stay low");
  g_pca_writes_fail = false;
  CHECK(actuators_reinit(), "a good reinit clears it");
  actuators_outputs_enable();
  CHECK(actuators_wings(WINGS_FAN_FOLD, STATE_IDLE), "moves again after the reinit");
  settle();

  // 11. The bench jog: one servo, raw angle (not clamped), held; one at a time; ended by a move, the kill, a
  // timeout; refused outside state idle.
  printf("jog:\n");
  actuators_outputs_enable();
  uint8_t fan = 0, look = 0;
  CHECK(actuators_jog_channel("fanr", &fan) && fan == SERVO_WING_R_FAN, "fanr is the right fan");
  CHECK(actuators_jog_channel("look", &look) && look == actuators_eye_channel(EYE_LOOK), "look is EYE_LOOK's plug");
  CHECK(actuators_jog_start_deg(fan) == WING_FAN_FOLDED_DEG[0], "a fan jog starts folded");
  CHECK(actuators_jog(fan, 175, STATE_IDLE), "jog starts");
  CHECK(g_ch[SERVO_WING_R_FAN] == 175, "not clamped to the limits: %d", g_ch[SERVO_WING_R_FAN]);
  run_for(5000);
  CHECK(g_ch[SERVO_WING_R_FAN] == 175 && actuators_jog_active(), "held");
  CHECK(actuators_jog(look, 60, STATE_IDLE), "a second servo");
  CHECK(g_ch[SERVO_WING_R_FAN] == -1 && g_ch[look] == 60, "one at a time, the other group let go");
  CHECK(!actuators_jog(look, 70, STATE_READING), "refused in a reading");
  run_for(21000);
  CHECK(g_ch[look] == -1 && !actuators_jog_active(), "a forgotten jog lets go");
  CHECK(actuators_jog(look, 80, STATE_IDLE), "jog again");
  actuators_outputs_disable();
  CHECK(!actuators_jog_active(), "the hard kill ends the jog");
  actuators_outputs_enable();
  CHECK(actuators_jog(fan, 100, STATE_IDLE), "jog the fan");
  CHECK(actuators_wings(WINGS_FAN_FOLD, STATE_IDLE), "a real move");
  CHECK(!actuators_jog_active(), "a move ends the jog");
  settle();

  printf(g_fail ? "wings_check: %d FAILED\n" : "wings_check: all passed\n", g_fail);
  return g_fail ? 1 : 0;
}
