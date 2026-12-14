// Host check of the eye's roles, limits, clamp and poses in src/actuators.cpp, built from the shipped source with the
// PCA9685 recorded instead of driven, as wings_check.cpp does. REFERENCE.md, "The third eye as worn".
//
//   make eye_check && ./eye_check
#include <math.h>
#include <initializer_list>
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
bool pca9685_channel_pulse(uint8_t ch, uint16_t counts) {
  if (ch >= 16) { g_pca_misrouted++; return false; }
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

// The envelope nothing in config.h may reach past, from the geometry (REFERENCE.md, "The third eye as worn", "Limits"): the oak
// build is checked clear to look 25 either way; HANDOFF 8 gives tilt 28 and the yaw rod's parts touch at 36; the lid
// links meet the oak front about 9 deg (right lid) and 12 deg (left) past open; the lid travel is 45 deg.
static const int ENVELOPE_LOOK = 25, ENVELOPE_TILT = 35, ENVELOPE_LID_OPEN = 8, ENVELOPE_LID_SHUT = 45;

static const EyeRole ROLES[EYE_ROLE_COUNT] = {EYE_LOOK, EYE_TILT, EYE_LID_R, EYE_LID_L};

// The worn angle a command means for a role: the inverse of actuators_eye_command().
static int worn_of(EyeRole r, int cmd) { return (cmd - EYE_CENTRE_DEG[r]) * EYE_SIGN[r]; }

static void limits_of(EyeRole r, int *lo, int *hi) {
  int16_t a = 0, b = 0;
  CHECK(actuators_eye_limits(actuators_eye_channel(r), &a, &b), "%s has limits", actuators_eye_role_name(r));
  *lo = a;
  *hi = b;
}

static void check_inside(const char *what) {
  for (EyeRole r : ROLES) {
    const int c = g_ch[actuators_eye_channel(r)];
    if (c < 0) continue;
    int lo, hi;
    limits_of(r, &lo, &hi);
    CHECK(c >= lo && c <= hi, "%s: %s at %d, outside %d..%d", what, actuators_eye_role_name(r), c, lo, hi);
  }
}

int main() {
  for (int &c : g_ch) c = -1;
  actuators_begin();  // U22 up, as at boot (moves are refused until it is)

  // 1. The role table: four roles on the four eye plugs, one each, and back again.
  printf("roles:\n");
  uint8_t group_count = 0;
  const uint8_t *eye = actuators_group_servos(ACT_GROUP_EYE, &group_count);
  CHECK(group_count == EYE_ROLE_COUNT, "four eye servos");
  int seen = 0;
  for (EyeRole r : ROLES) {
    const uint8_t ch = actuators_eye_channel(r);
    int slot = -1;
    for (int i = 0; i < group_count; i++) if (eye[i] == ch) slot = i;
    CHECK(slot >= 0, "%s is on an eye channel (LED%u)", actuators_eye_role_name(r), ch);
    if (slot >= 0) {
      CHECK(!(seen & (1 << slot)), "%s shares EYE_%d", actuators_eye_role_name(r), slot + 1);
      seen |= 1 << slot;
    }
    EyeRole back;
    CHECK(actuators_eye_role_of(ch, &back) && back == r, "role_of(channel_of(%d)) == %d", r, r);
    printf("  %-20s EYE_%d LED%-2u centre %d sign %+d\n", actuators_eye_role_name(r), slot + 1, ch,
           EYE_CENTRE_DEG[r], EYE_SIGN[r]);
  }
  CHECK(seen == 0xF, "every eye plug has a role");
  EyeRole none;
  for (uint8_t ch : {(uint8_t)SERVO_WING_L, (uint8_t)SERVO_WING_R, (uint8_t)SERVO_WING_R_FAN, (uint8_t)SERVO_WING_L_FAN,
                     (uint8_t)STONE_WANDS}) {
    int16_t lo, hi;
    CHECK(!actuators_eye_role_of(ch, &none) && !actuators_eye_limits(ch, &lo, &hi), "LED%u is not an eye servo", ch);
  }

  // 2. The signs. The two lids run opposite ways (both servos face down, both drives are parallelograms, the lids
  // close in opposite senses about the same axis). The rest is the servo's own direction, one unknown for all four.
  printf("signs: look %+d tilt %+d lid R %+d lid L %+d\n", EYE_SIGN[0], EYE_SIGN[1], EYE_SIGN[2], EYE_SIGN[3]);
  CHECK(EYE_SIGN[EYE_LID_R] == -EYE_SIGN[EYE_LID_L], "the two lids run opposite ways");
  const bool consistent = EYE_SIGN[EYE_LID_R] == EYE_SIGN[EYE_LOOK] && EYE_SIGN[EYE_TILT] == -EYE_SIGN[EYE_LOOK];
  if (!consistent) {
    printf("  NOTE: these signs are not one of the two sets the geometry allows ({+1,-1,+1,-1} or its flip).\n"
           "        Fine if the bench showed it; REFERENCE.md, \"The third eye as worn\", \"Bench check\".\n");
  }

  // 3. The limits: config.h's, and inside the geometry's envelope whatever the signs and centres.
  printf("limits:\n");
  for (EyeRole r : ROLES) {
    int lo, hi;
    limits_of(r, &lo, &hi);
    const int wlo = worn_of(r, EYE_SIGN[r] > 0 ? lo : hi), whi = worn_of(r, EYE_SIGN[r] > 0 ? hi : lo);
    printf("  %-20s %3d..%3d  (worn %+d..%+d)\n", actuators_eye_role_name(r), lo, hi, wlo, whi);
    CHECK(lo >= 0 && hi <= 180 && lo < hi, "%s limits %d..%d", actuators_eye_role_name(r), lo, hi);
    if (r == EYE_LOOK) {
      CHECK(wlo == -EYE_LOOK_MAX_DEG && whi == EYE_LOOK_MAX_DEG, "look limits are +-EYE_LOOK_MAX_DEG");
      CHECK(-wlo <= ENVELOPE_LOOK && whi <= ENVELOPE_LOOK, "look inside the checked +-%d", ENVELOPE_LOOK);
    } else if (r == EYE_TILT) {
      CHECK(wlo == -EYE_TILT_MAX_DEG && whi == EYE_TILT_MAX_DEG, "tilt limits are +-EYE_TILT_MAX_DEG");
      CHECK(-wlo <= ENVELOPE_TILT && whi <= ENVELOPE_TILT, "tilt inside +-%d", ENVELOPE_TILT);
    } else {
      CHECK(wlo == -EYE_LID_SHUT_DEG && whi == EYE_LID_PAST_OPEN_MAX_DEG, "lid limits are shut..past open");
      CHECK(-wlo <= ENVELOPE_LID_SHUT && whi <= ENVELOPE_LID_OPEN, "lid inside its travel and short of the oak front");
    }
  }
  // With the numbers as shipped, these are the eye HANDOFF's ranges, the left lid's mirrored (REFERENCE.md, "The third eye as worn").
  // Each is checked only while its inputs are the shipped ones, so a trim on the bench does not fail here.
  {
    int lo, hi;
    limits_of(EYE_LOOK, &lo, &hi);
    if (EYE_CENTRE_DEG[EYE_LOOK] == 90 && EYE_LOOK_MAX_DEG == 22) CHECK(lo == 68 && hi == 112, "look 68..112, got %d..%d", lo, hi);
    limits_of(EYE_TILT, &lo, &hi);
    if (EYE_CENTRE_DEG[EYE_TILT] == 90 && EYE_TILT_MAX_DEG == 28) CHECK(lo == 62 && hi == 118, "tilt 62..118, got %d..%d", lo, hi);
    const bool lids_shipped = EYE_LID_SHUT_DEG == 42 && EYE_LID_PAST_OPEN_MAX_DEG == 3;
    limits_of(EYE_LID_R, &lo, &hi);
    if (lids_shipped && EYE_CENTRE_DEG[EYE_LID_R] == 90 && EYE_SIGN[EYE_LID_R] > 0)
      CHECK(lo == 48 && hi == 93, "right lid 48..93, got %d..%d", lo, hi);
    limits_of(EYE_LID_L, &lo, &hi);
    if (lids_shipped && EYE_CENTRE_DEG[EYE_LID_L] == 90 && EYE_SIGN[EYE_LID_L] < 0)
      CHECK(lo == 87 && hi == 132, "left lid 87..132, got %d..%d", lo, hi);
  }

  // 4. look(x): inside the gaze range, the right way, tilt centred (or levelled), lids at gaze-open.
  printf("look:\n");
  int last_look = -1000;
  for (int i = -24; i <= 24; i++) {
    const float x = (float)i / 20.0f;  // -1.2 .. 1.2: past the ends too
    const EyePose p = actuators_eye_look_pose(x);
    const float xc = x < -1.0f ? -1.0f : (x > 1.0f ? 1.0f : x);
    CHECK(abs(p.look) <= EYE_LOOK_GAZE_DEG, "look(%.2f) = %d, outside the gaze range", x, p.look);
    CHECK(fabsf((float)p.look - xc * EYE_LOOK_GAZE_DEG) <= 0.5f + 1e-3f, "look(%.2f) = %d, want %.1f", x, p.look,
          xc * EYE_LOOK_GAZE_DEG);
    CHECK(p.look >= last_look, "look(%.2f) goes the wrong way", x);
    last_look = p.look;
    if (xc > 0) CHECK(p.look > 0, "look(%.2f) is toward the wearer's right", x);
    if (xc < 0 && xc * EYE_LOOK_GAZE_DEG <= -0.5f) CHECK(p.look < 0, "look(%.2f) is toward the wearer's left", x);
    const int want_tilt = xc < 0 ? (int)(-xc * EYE_LOOK_LEVEL_LEFT_DEG + 0.5f) : 0;
    CHECK(p.tilt == want_tilt, "look(%.2f): tilt %d, want %d", x, p.tilt, want_tilt);
    CHECK(p.lid_r == EYE_LID_GAZE_OPEN_DEG && p.lid_l == EYE_LID_GAZE_OPEN_DEG, "look(%.2f): lids at gaze-open", x);
  }
  CHECK(actuators_eye_look_pose(NAN).look == 0, "NaN looks ahead");
  const EyePose full_left = actuators_eye_look_pose(-1.0f), full_right = actuators_eye_look_pose(1.0f);
  printf("  look -1 -> servo %d, 0 -> %d, +1 -> %d (tilt %d / %d)\n", actuators_eye_command(EYE_LOOK, full_left.look),
         actuators_eye_command(EYE_LOOK, 0), actuators_eye_command(EYE_LOOK, full_right.look),
         actuators_eye_command(EYE_TILT, full_left.tilt), actuators_eye_command(EYE_TILT, full_right.tilt));
  if (EYE_SIGN[EYE_LOOK] > 0 && EYE_CENTRE_DEG[EYE_LOOK] == 90 && EYE_LOOK_GAZE_DEG == 22) {
    CHECK(actuators_eye_command(EYE_LOOK, full_left.look) == 68, "the wearer's left is pitch 68 as shipped");
    CHECK(actuators_eye_command(EYE_LOOK, full_right.look) == 112, "the wearer's right is pitch 112 as shipped");
  }

  // 5. The poses: rest, reveal, every look, open and shut - each lands inside the limits with nothing clamped, and the
  // eye goes limp afterwards. The lids start a frame before look and tilt, two starts a frame.
  printf("poses:\n");
  const EyePose rest = actuators_eye_rest_pose();
  CHECK(rest.look == 0 && rest.tilt == 0 && rest.lid_r == EYE_LID_GAZE_OPEN_DEG && rest.lid_l == EYE_LID_GAZE_OPEN_DEG,
        "rest: centred, lids gaze-open");
  const EyePose reveal = actuators_eye_reveal_pose();
  CHECK(reveal.look == EYE_REVEAL_LOOK_DEG && reveal.tilt == 0 && reveal.lid_r == EYE_LID_GAZE_OPEN_DEG &&
            reveal.lid_l == EYE_LID_GAZE_OPEN_DEG,
        "reveal: lids gaze-open, looking EYE_REVEAL_LOOK_DEG");
  struct { const char *name; EyePose pose; } poses[] = {{"rest", rest}, {"reveal", reveal},
                                                       {"look -1", full_left}, {"look +1", full_right},
                                                       {"look -0.5", actuators_eye_look_pose(-0.5f)}};
  for (auto &np : poses) {
    const int want[EYE_ROLE_COUNT] = {actuators_eye_command(EYE_LOOK, np.pose.look),
                                      actuators_eye_command(EYE_TILT, np.pose.tilt),
                                      actuators_eye_command(EYE_LID_R, np.pose.lid_r),
                                      actuators_eye_command(EYE_LID_L, np.pose.lid_l)};
    CHECK(actuators_eye_pose(np.pose, STATE_IDLE), "%s starts", np.name);
    CHECK(g_ch[actuators_eye_channel(EYE_LID_R)] == want[EYE_LID_R] &&
              g_ch[actuators_eye_channel(EYE_LID_L)] == want[EYE_LID_L],
          "%s: the lids start first", np.name);
    CHECK(g_ch[actuators_eye_channel(EYE_LOOK)] == -1 && g_ch[actuators_eye_channel(EYE_TILT)] == -1,
          "%s: look and tilt wait a frame (two starts a frame)", np.name);
    run_for(1000 / SERVO_FRAME_HZ);
    for (EyeRole r : ROLES) {
      CHECK(g_ch[actuators_eye_channel(r)] == want[r], "%s: %s at %d, want %d (clamped?)", np.name,
            actuators_eye_role_name(r), g_ch[actuators_eye_channel(r)], want[r]);
    }
    check_inside(np.name);
    printf("  %-9s look %3d tilt %3d lid R %3d lid L %3d\n", np.name, want[0], want[1], want[2], want[3]);
    settle();
    for (EyeRole r : ROLES) CHECK(g_ch[actuators_eye_channel(r)] == -1, "%s: limp after the move", np.name);
  }
  // Every look from -1 to +1 in 0.05 steps, through the move.
  for (int i = -20; i <= 20; i++) {
    CHECK(actuators_eye_look((float)i / 20.0f, STATE_IDLE), "look %d/20 starts", i);
    run_for(100);
    check_inside("look sweep");
    CHECK(g_ch[actuators_eye_channel(EYE_LID_R)] == actuators_eye_command(EYE_LID_R, EYE_LID_GAZE_OPEN_DEG) &&
              g_ch[actuators_eye_channel(EYE_LID_L)] == actuators_eye_command(EYE_LID_L, EYE_LID_GAZE_OPEN_DEG),
          "look %d/20: lids held at gaze-open while the eye turns", i);
    settle();
  }
  // Lids only: open and shut move the two lids and nothing else.
  CHECK(actuators_eye_lids(-EYE_LID_SHUT_DEG, STATE_IDLE), "shut starts");
  run_for(10);
  CHECK(g_ch[actuators_eye_channel(EYE_LID_R)] == actuators_eye_command(EYE_LID_R, -EYE_LID_SHUT_DEG) &&
            g_ch[actuators_eye_channel(EYE_LID_L)] == actuators_eye_command(EYE_LID_L, -EYE_LID_SHUT_DEG),
        "shut: both lids at their shut ends");
  CHECK(g_ch[actuators_eye_channel(EYE_LOOK)] == -1 && g_ch[actuators_eye_channel(EYE_TILT)] == -1,
        "shut leaves look and tilt alone");
  printf("  shut      lid R %3d lid L %3d\n", g_ch[actuators_eye_channel(EYE_LID_R)],
         g_ch[actuators_eye_channel(EYE_LID_L)]);
  check_inside("shut");
  settle();
  CHECK(actuators_eye_lids(EYE_LID_GAZE_OPEN_DEG, STATE_IDLE), "open starts");
  run_for(10);
  check_inside("open");
  settle();

  // 6. The clamp, through every path: raw actuators_move (the console's `eye`, the bench sweep), raw channels, a pose
  // and the lids with wild worn angles, and look past +-1.
  printf("clamp:\n");
  int lo[EYE_ROLE_COUNT], hi[EYE_ROLE_COUNT];
  for (EyeRole r : ROLES) limits_of(r, &lo[r], &hi[r]);
  const int16_t wild[][4] = {{0, 0, 0, 0}, {180, 180, 180, 180}, {250, -40, 250, -40}, {30, 150, 30, 150},
                             {120, 60, 120, 60}};  // the last two: the old bench sweep and the old reveal
  for (auto &w : wild) {
    CHECK(actuators_move(ACT_GROUP_EYE, STATE_IDLE, w, 4), "raw move starts");
    run_for(100);
    for (int i = 0; i < 4; i++) {
      EyeRole r;
      actuators_eye_role_of(eye[i], &r);
      const int want = w[i] < lo[r] ? lo[r] : (w[i] > hi[r] ? hi[r] : w[i]);
      CHECK(g_ch[eye[i]] == want, "raw %d on EYE_%d (%s): at %d, want %d", w[i], i + 1, actuators_eye_role_name(r),
            g_ch[eye[i]], want);
    }
    check_inside("raw");
    settle();
  }
  for (int i = 0; i < 4; i++) {
    const uint8_t one[1] = {eye[i]};
    const int16_t far[1] = {(int16_t)(i % 2 ? -500 : 500)};
    CHECK(actuators_move_channels(ACT_GROUP_EYE, STATE_IDLE, one, far, 1), "one channel starts");
    run_for(10);
    check_inside("one channel");
    settle();
  }
  CHECK(actuators_eye_pose(EyePose{90, -90, 90, -90}, STATE_IDLE), "wild pose starts");
  run_for(100);
  check_inside("wild pose");
  CHECK(g_ch[actuators_eye_channel(EYE_LOOK)] == actuators_eye_command(EYE_LOOK, EYE_LOOK_MAX_DEG),
        "a wild look is held at its limit");
  settle();
  CHECK(actuators_eye_lids(90, STATE_IDLE), "wild open starts");
  run_for(10);
  check_inside("lids far open");
  CHECK(g_ch[actuators_eye_channel(EYE_LID_R)] == actuators_eye_command(EYE_LID_R, EYE_LID_PAST_OPEN_MAX_DEG),
        "lids held at the open limit");
  settle();
  CHECK(actuators_eye_lids(-90, STATE_IDLE), "wild shut starts");
  run_for(10);
  check_inside("lids far shut");
  settle();
  for (float x : {-5.0f, 5.0f}) {
    CHECK(actuators_eye_look(x, STATE_IDLE), "look %.0f starts", x);
    run_for(100);
    CHECK(abs(worn_of(EYE_LOOK, g_ch[actuators_eye_channel(EYE_LOOK)])) == EYE_LOOK_GAZE_DEG, "look %.0f held to +-1", x);
    settle();
  }

  // 7. The rules: wings and eye never together, two eye starts a frame, a measuring state refuses, a channel that is
  // not an eye servo is refused in an eye move.
  printf("rules:\n");
  CHECK(actuators_wings(WINGS_SWING_OUT, STATE_IDLE), "a wing stage starts");
  CHECK(!actuators_eye_look(0.5f, STATE_IDLE), "the eye waits for the wings");
  settle();
  CHECK(actuators_wings(WINGS_FAN_FOLD, STATE_IDLE, true), "wings held");
  settle();
  CHECK(!actuators_eye_pose(rest, STATE_IDLE), "no eye move while the wings are held");
  actuators_wings_release();
  CHECK(actuators_eye_pose(rest, STATE_IDLE), "eye moves once the wings are released");
  CHECK(!actuators_wings(WINGS_SWING_IN, STATE_IDLE), "the wings wait for the eye");
  settle();
  for (CrownState ph : {STATE_CONTACT, STATE_BASELINE, STATE_READING, STATE_FAULT}) {
    CHECK(!actuators_eye_look(0.0f, ph), "refused in state %s", state_name(ph));
    CHECK(!actuators_eye_lids(0, ph), "lids refused in state %s", state_name(ph));
  }
  CHECK(actuators_eye_look(0.0f, STATE_REVEAL), "the reveal may move the eye");
  settle();
  const uint8_t stray[2] = {actuators_eye_channel(EYE_LOOK), (uint8_t)SERVO_WING_R};
  const int16_t stray_a[2] = {90, 90};
  CHECK(!actuators_move_channels(ACT_GROUP_EYE, STATE_IDLE, stray, stray_a, 2), "a wing channel in an eye move");
  CHECK(!actuators_motion_in_progress(), "the refused move left nothing running");
  g_oe = false;
  CHECK(!actuators_eye_look(0.0f, STATE_IDLE), "refused with the outputs off");
  g_oe = true;

  printf(g_fail ? "eye_check: %d FAILED\n" : "eye_check: all passed\n", g_fail);
  return g_fail ? 1 : 0;
}
