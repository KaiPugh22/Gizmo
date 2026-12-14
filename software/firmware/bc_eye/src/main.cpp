// BC-EYE firmware: everything that has to be there, and nothing else.
//
// This file is the whole application. It brings the board up in the order the supply rules
// demand, then runs the reading. The bench console that drives each part by hand lives in
// console.cpp and compiles away to nothing in the worn build (env:bc_eye_worn,
// BRINGUP_CONSOLE=0), so this file plus the drivers under lib/ is what a crown on a head
// runs.
//
// The reading is reading.cpp over lib/crown_dsp, a port of the laptop pipeline in
// ../../crown that software/utilities/check_dsp.py checks against it.
//
// Several thresholds in config.h are marked BENCH and have to be measured on the real
// board before any of this goes on a head.
//
// Boot order is netlist.txt section 3, "FIRMWARE RULES ADDED 2026-11-02":
//   OE high, general-call SWRST after a bus clear, every channel written full off and
//   read back, ACT_EN high, wait for the ramp, OE low, then start channels a group at a
//   time with different phases.

#include <Arduino.h>

#include <crown_log.h>

#include "actuators.h"
#include "board_drivers.h"
#include "board_pins.h"
#include "config.h"
#include "console.h"
#include "phase.h"
#include "power.h"
#include "reading.h"

// The crown's phase (phase.h). Only set_phase() below changes it.
Phase g_phase = PHASE_IDLE;
// What answered at boot (console.h).
BringUp g_found;

// The crown build has no console to type `read` into, so it starts each reading by
// itself. The bench build waits to be asked.
#define AUTO_START_READINGS (!BRINGUP_CONSOLE)

namespace {

// Keeps the supply watch running while the panel holds BUSY for tens of seconds. There is
// nothing to drain from the front end here: a refresh only ever happens outside a
// measurement, so the stream is stopped.
void epd_busy_tick() {
  power_tick(g_phase, actuators_motion_in_progress());
  actuators_tick();
}

// --------------------------------------------------------------------------- boot

void boot_sequence() {
  // 1. The two gates, taken over from their pull resistors. Nothing else may come first.
  power_begin();
  // So a sag guard or a fault cuts the pulses through the actuator module rather than
  // behind its back.
  power_set_output_kill_hook(actuators_outputs_disable);
  // The fans on J18 have no OE: they pulse only while VACT is up (actuators_set_rail_query).
  actuators_set_rail_query(power_actuators_enabled);

  // 2. U22, on 3V3_MAIN and therefore always powered: it can be set up before VACT
  //    exists, which is the point of doing it now. Its outputs stay disabled.
  g_found.pca9685 = actuators_begin();
  if (!g_found.pca9685) {
    LOG("boot: PCA9685 did not initialise - actuators stay dead");
  }

  // 3. The IMU shares that bus.
  g_found.imu = board_imu_begin();

  // 4. The panel's bus. The panel itself stays in reset.
  epd_begin(board_epd_config());
  epd_set_busy_callback(epd_busy_tick);

  // 5. The front end. This blocks for over three seconds waiting on VCAP1, which runs
  //    inside the actuator hold-off rather than after it.
  const AdsResult ads = ads_begin(board_ads1299_config());
  g_found.ads = (ads == ADS_OK);
  if (!g_found.ads) {
    LOG("boot: ADS1299 failed: %s", ads_result_name(ads));
  }

  // 6. The reading pipeline. Nothing is measured yet: this only checks that generated
  //    filter coefficients exist for 250 SPS and that a window fits the fixed buffers.
  if (g_found.ads) {
    reading_begin();
  }

  // 7. No actuator for 2 to 3 s after boot, and only with V5 at 4.8 V or more and
  //    steady. Wait that out rather than assuming it has passed.
  const uint32_t deadline = millis() + ACT_BOOT_HOLDOFF_MS + 2000;
  while (!power_actuators_allowed() && millis() < deadline) {
    power_tick(g_phase, false);
    delay(10);
  }
  if (!power_actuators_allowed()) {
    LOG("boot: V5 never settled above %lu mV - actuators stay off (V5 %lu mV%s)",
        (unsigned long)V5_BOOT_MIN_MV, (unsigned long)power_v5_mv(),
        power_idle_cutout_latched() ? ", idle cutout latched" : "");
    return;
  }

  if (!g_found.pca9685) {
    return;
  }

  // 8. ACT_EN high, the TPS22918 ramp, then OE low. Every channel is full-off at this
  //    point, so nothing moves yet.
  if (!power_actuators_enable(g_phase)) {
    return;
  }
  actuators_outputs_enable();

  // 9. Home the wings, staggered like any other wing start, then let them rest: the fans fold first, then the
  //    wings swing out, the left (front) one first - right whatever pose a power cut left them in.
  LOG("boot: homing the wings");
  const WingStage homing[] = {WINGS_FAN_FOLD, WINGS_SWING_OUT};
  for (WingStage stage : homing) {
    actuators_wings(stage, g_phase);
    while (actuators_motion_in_progress()) {
      actuators_tick();
      power_tick(g_phase, true);
      delay(2);
    }
  }

  // 10. Then the eye, never with the wings: centred, lids open, then limp - whatever pose a power cut or a bench
  //     `eye shut` left it in. docs/eye-orientation.md, "Poses".
  LOG("boot: homing the eye");
  actuators_eye_pose(actuators_eye_rest_pose(), g_phase);
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(g_phase, true);
    delay(2);
  }

  // The actuator rail comes back down for anything that is not a reveal. Dropping it only
  // once motion has stopped is the rule that keeps U21 out of its one unclearable case.
  power_actuators_disable(actuators_motion_in_progress());
  LOG("boot: done. V5 %lu mV", (unsigned long)power_v5_mv());
}

// ------------------------------------------------------------------- the state machine
//
//   IDLE -> CONTACT -> BASELINE -> READING -> REVEAL -> IDLE
//
// Each measuring or reveal phase has a step function in reading.cpp, called once per loop
// pass. It returns STEP_RUNNING (stay), STEP_DONE (go to the next phase) or STEP_FAILED
// (back to IDLE). A supply fault sends any phase to FAULT, which only a power cycle leaves.

uint32_t g_next_start_ms = 0;        // when IDLE may start the next reading by itself
bool g_start_requested = false;      // the console's `read`
const char *g_stop_reason = nullptr; // the console's `stop`

void set_phase(Phase next) {
  LOG("phase: %s -> %s", phase_name(g_phase), phase_name(next));
  g_phase = next;
}

// A reading has ended, well or badly: back to IDLE, and decide when the next may start.
void finish_reading(bool got_a_card) {
  g_next_start_ms = millis() + (got_a_card ? READING_REST_MS : READING_RETRY_MS);
  set_phase(PHASE_IDLE);
}

bool start_wanted() {
#if AUTO_START_READINGS
  return (int32_t)(millis() - g_next_start_ms) >= 0;
#else
  const bool wanted = g_start_requested;
  g_start_requested = false;
  return wanted;
#endif
}

void run_state_machine() {
  if (g_stop_reason != nullptr) {
    if (g_phase != PHASE_IDLE && g_phase != PHASE_FAULT) {
      reading_stop(g_stop_reason);
      finish_reading(false);
    }
    g_stop_reason = nullptr;
  }

  StepResult result = STEP_RUNNING;
  switch (g_phase) {
    case PHASE_IDLE:
      if (start_wanted()) {
        if (reading_enter_contact()) {
          set_phase(PHASE_CONTACT);
        } else {
          finish_reading(false);
        }
      }
      return;

    case PHASE_CONTACT:
      result = reading_contact_step();
      if (result == STEP_DONE) {
        reading_enter_baseline();
        set_phase(PHASE_BASELINE);
      }
      break;

    case PHASE_BASELINE:
      result = reading_baseline_step();
      if (result == STEP_DONE) {
        reading_enter_measure();
        set_phase(PHASE_READING);
      }
      break;

    case PHASE_READING:
      result = reading_measure_step();
      if (result == STEP_DONE) {
        if (reading_enter_reveal()) {
          set_phase(PHASE_REVEAL);
        } else {
          result = STEP_FAILED;
        }
      }
      break;

    case PHASE_REVEAL:
      result = reading_reveal_step();
      if (result == STEP_DONE) {
        finish_reading(true);
      }
      break;

    case PHASE_FAULT:
      return;  // terminal: the actuators stay dead until a power cycle
  }

  if (result == STEP_FAILED) {
    finish_reading(false);
  }
}

}  // namespace

bool request_reading_start() {
  if (g_phase != PHASE_IDLE) {
    LOG("read: not now - the crown is in %s", phase_name(g_phase));
    return false;
  }
  g_start_requested = true;
  return true;
}

void request_reading_stop(const char *why) { g_stop_reason = why; }

void setup() {
  LOG_BEGIN(2000);
  LOG("BC-EYE, built " __DATE__ " " __TIME__);
  LOG("pin map sha256 " BOARD_PINS_ALLOC_SHA256);

  boot_sequence();

  console_begin();
}

void loop() {
  // Held wings (`wings assemble`) draw current with nothing moving, so the supply is judged as if they were
  // moving: the debounced sag guard, not the idle check's 150 mV fault (docs/wings-assembly.md). Only while the
  // pulses are on: after `oe off` or a sag-guard cut nothing is held, and the idle check watches again.
  power_tick(g_phase, actuators_motion_in_progress() || actuators_jog_active() ||
                          (actuators_wings_holding() && actuators_outputs_enabled()));
  actuators_tick();

  // A floating electrode on a tapped channel drags the bias amplifier and can take every
  // channel with it: hardware/electronics/external-designs-review.md, "Lead-off and bias management".
  if (g_found.ads) {
    ads_bias_supervise();
  }

  run_state_machine();

  // A brownout can leave the PCA9685 holding whatever it had: it only resets below 0.2 V.
  if (power_take_brownout_flag() && g_found.pca9685) {
    actuators_reinit();
  }

  // A latched supply fault ends whatever was running and holds the crown in FAULT.
  if (power_fault() != POWER_FAULT_NONE && g_phase != PHASE_FAULT) {
    LOG("fault: %s - actuators latched off", power_fault_name(power_fault()));
    if (g_phase != PHASE_IDLE) {
      reading_stop("supply fault");
    }
    set_phase(PHASE_FAULT);
  }

  power_clear_idle_cutout();
  console_tick();
}
