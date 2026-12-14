// Host check of the wing limits, the clamp and the assembly hold in src/actuators.cpp, built from the shipped
// source with the PCA9685 recorded instead of driven. docs/wings-assembly.md.
//
//   make wings_check && ./wings_check
#include <stdio.h>
#include <stdlib.h>

#include "actuators.h"
#include "board_drivers.h"
#include "config.h"

uint32_t g_fake_ms = 1000;

// What each U22 channel is doing: -1 off, otherwise the angle it was last pulsed to.
static int g_ch[16];
static bool g_oe = true;

bool pca9685_begin(const Pca9685Config &) { return true; }
bool pca9685_reinit() { for (int &c : g_ch) c = -1; return true; }
void pca9685_outputs_enable() { g_oe = true; }
void pca9685_outputs_disable() { g_oe = false; }
bool pca9685_outputs_enabled() { return g_oe; }
bool pca9685_channel_full_off(uint8_t ch) { g_ch[ch] = -1; return true; }
bool pca9685_channel_full_on(uint8_t ch) { g_ch[ch] = 999; return true; }
bool pca9685_channel_pulse(uint8_t ch, uint16_t counts) { g_ch[ch] = counts - 1000; return true; }
uint16_t pca9685_angle_to_counts(int16_t deg) { return (uint16_t)(deg + 1000); }  // decoded above
uint8_t pca9685_last_error() { return 0; }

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

  // 0. The directions (docs/wings-assembly.md, "Which way each servo turns"): on each wing the swing and the fan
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
    CHECK(actuators_wings(s, PHASE_IDLE), "stage %d starts", s);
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
  CHECK(actuators_move_channels(ACT_GROUP_WINGS, PHASE_IDLE, chs, wild_hi, 4), "raw move starts");
  run_for(200);
  for (int i = 0; i < 4; i++) CHECK(g_ch[chs[i]] == want[i].hi, "LED%u held to %d, at %d", chs[i], want[i].hi, g_ch[chs[i]]);
  settle();
  CHECK(actuators_move_channels(ACT_GROUP_WINGS, PHASE_IDLE, chs, wild_lo, 4), "raw move starts");
  run_for(200);
  for (int i = 0; i < 4; i++) CHECK(g_ch[chs[i]] == want[i].lo, "LED%u held to %d, at %d", chs[i], want[i].lo, g_ch[chs[i]]);
  settle();
  // and through actuators_move, as the console's `wing` and the bench sweep call it
  const int16_t two[] = {250, -40};
  CHECK(actuators_move(ACT_GROUP_WINGS, PHASE_IDLE, two, 2), "actuators_move starts");
  run_for(100);
  CHECK(g_ch[SERVO_WING_R] == want[0].hi && g_ch[SERVO_WING_L] == want[1].lo, "actuators_move clamped");
  settle();

  // 5. The assembly hold: fold then out with hold, every servo stays powered at its folded end.
  printf("hold:\n");
  CHECK(actuators_wings(WINGS_FAN_FOLD, PHASE_IDLE, true), "fold with hold");
  settle();
  CHECK(actuators_wings(WINGS_SWING_OUT, PHASE_IDLE, true), "out with hold");
  settle();
  run_for(60000);
  CHECK(actuators_wings_holding(), "holding");
  CHECK(g_ch[SERVO_WING_R] == WING_SWING_FOLDED_DEG[0] && g_ch[SERVO_WING_L] == WING_SWING_FOLDED_DEG[1] &&
            g_ch[SERVO_WING_R_FAN] == WING_FAN_FOLDED_DEG[0] && g_ch[SERVO_WING_L_FAN] == WING_FAN_FOLDED_DEG[1],
        "held at folded: %d %d %d %d", g_ch[SERVO_WING_R], g_ch[SERVO_WING_L], g_ch[SERVO_WING_R_FAN],
        g_ch[SERVO_WING_L_FAN]);
  const int16_t eye[] = {90, 90, 90, 90};
  CHECK(!actuators_move(ACT_GROUP_EYE, PHASE_IDLE, eye, 4), "eye refused while wings held");
  CHECK(g_ch[SERVO_WING_R] >= 0, "still held after the refused eye move");
  actuators_wings_release();
  CHECK(!actuators_wings_holding(), "release ends the hold");
  for (auto &w : want) CHECK(g_ch[w.ch] == -1, "LED%u limp after release", w.ch);

  // 6. The next wing command ends a hold: it moves, then goes limp.
  actuators_wings(WINGS_FAN_FOLD, PHASE_IDLE, true);
  settle();
  CHECK(actuators_wings_holding(), "held again");
  CHECK(actuators_wings(WINGS_SWING_IN, PHASE_IDLE), "a plain stage starts");
  CHECK(!actuators_wings_holding(), "a plain stage ends the hold");
  settle();
  for (auto &w : want) CHECK(g_ch[w.ch] == -1, "LED%u limp after the plain stage", w.ch);
  actuators_wings(WINGS_SWING_OUT, PHASE_IDLE, true);
  settle();
  CHECK(actuators_move(ACT_GROUP_WINGS, PHASE_IDLE, two, 2), "raw wing move starts");
  CHECK(!actuators_wings_holding(), "a raw wing move ends the hold");
  settle();

  // 7. A measuring phase refuses, and leaves a hold as it was. Releasing everything ends it.
  actuators_wings(WINGS_SWING_OUT, PHASE_IDLE, true);
  settle();
  CHECK(!actuators_wings(WINGS_SWING_IN, PHASE_READING), "refused in a reading");
  CHECK(actuators_wings_holding(), "a refused move keeps the hold");
  actuators_release_all();
  CHECK(!actuators_wings_holding(), "release_all ends the hold");
  actuators_wings(WINGS_SWING_OUT, PHASE_IDLE, true);
  settle();
  actuators_reinit();
  CHECK(!actuators_wings_holding(), "a reinit ends the hold");

  printf(g_fail ? "wings_check: %d FAILED\n" : "wings_check: all passed\n", g_fail);
  return g_fail ? 1 : 0;
}
