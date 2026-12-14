// BC-EYE firmware - the crown's main program.
//
// WHAT THE CROWN DOES
//   Inputs:  EEG from forehead electrodes (ADS1299 front end), head movement (LSM6DS3
//            IMU), and the 5 V supply voltage (power.cpp watches it).
//   Process: measure the wearer's resting brain-wave bands, then measure them again
//            with eyes closed, and turn the change into a tarot card (reading.cpp,
//            using the DSP in lib/crown_dsp).
//   Outputs: the card on the e-ink panel, the wings, fans and eye moved by servos, and
//            one lit stone for the card's suit (actuators.cpp).
//
// HOW THE CODE IS SPLIT UP (src/, one folder per part of the crown)
//   main.cpp            this file: the boot order, the state machine, the main loop
//   crown_state.h       the states, and what each one allows (the "quiet rules")
//   config.h            every tunable number in one place
//   board_pins.h        the pin map, generated from the PCB's gpio_alloc.json
//   i2c_bus             starts the I2C bus the servo driver and the IMU share
//   reading/            what happens inside each state of a reading
//   sensors/eeg         the ADS1299 EEG front end's settings (driver: lib/ads1299)
//   sensors/imu         head movement from the LSM6DS3 IMU
//   mechanism/          actuators: which servo or stone is which, and when anything may
//                       move; pca9685: the servo driver chip and its boot-safety steps
//   display/            the e-ink panel, and turning the chosen card into a drawing
//   power/              the 5 V supply: the actuator rail switch, sag and brownout guards
//   console/            the bench console - only in the debug build
//
// TWO BUILDS (platformio.ini)
//   bc_eye        the crown that is worn. No USB; starts a reading by itself.
//   bc_eye_debug  the same program plus the bench console on USB. Waits for `read`.
//
// THE STATE MACHINE
//   IDLE -> CONTACT -> BASELINE -> READING -> REVEAL -> IDLE
//   CONTACT   wait until the electrodes make good contact
//   BASELINE  measure the wearer at rest, eyes open
//   READING   measure again, eyes closed, until sealed (timer, or a double blink)
//   REVEAL    show the card and move the mechanism
//   FAULT     the supply failed: everything stays off until the power is cycled
// While a state is measuring, nothing may move or refresh, because the motors and the
// panel are electrically noisy next to the EEG front end (crown_state.h).

#include <Arduino.h>

#include <crown_log.h>

#include "mechanism/actuators.h"
#include "display/card_display.h"
#include "sensors/eeg.h"
#include "sensors/imu.h"
#include "board_pins.h"
#include "config.h"
#include "console/console.h"
#include "crown_state.h"
#include "i2c_bus.h"
#include "power/power.h"
#include "reading/reading.h"

// The crown's current state (declared in crown_state.h). Only set_state() below changes it.
CrownState g_state = STATE_IDLE;
// Which parts answered at boot (declared in console.h).
PartsFound g_parts_found;

// The worn crown has no console to type `read` into, so it starts each reading by itself.
#define AUTO_START_READINGS (!BRINGUP_CONSOLE)

namespace {

// ================================================================================ boot

// Purpose: keep the supply guard and the servo timing running while something else holds
//          the processor - the e-ink panel's refresh blocks for tens of seconds.
// Inputs:  none.  Outputs: none.  Called by the panel driver while it waits.
void epd_busy_tick() {
  power_tick(g_state, actuators_motion_in_progress());
  actuators_tick();
}

// Purpose: block until the servos have finished their current move.
// Inputs:  none.  Outputs: none.  Only used during boot, before the main loop runs.
void wait_for_motion() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(g_state, true);
    delay(2);
  }
}

// Purpose: start each part of the board, in the order the supply rules require
//          (netlist.txt section 3). The actuator rail stays OFF throughout.
// Inputs:  none.  Outputs: g_parts_found records which parts answered.
void start_parts() {
  // 1. The power switches first, before anything else can drive them: the PCA9685's
  //    outputs disabled (PWM_OE high) and the actuator rail off (ACT_EN low).
  power_begin();
  // A supply fault must cut the servo pulses too, so power.cpp is given the off switch.
  power_set_output_kill_hook(actuators_outputs_disable);
  // The fans are driven from nRF pins with no output-enable, so they ask power.cpp
  // whether the rail is up before every pulse.
  actuators_set_rail_query(power_actuators_enabled);

  // 2. The I2C bus that the PCA9685 and the IMU share: freed if a part is holding it, then started.
  i2c_bus_begin();

  // 3. The PCA9685 servo/stone driver. It is powered from the always-on 3.3 V, so it can
  //    be reset and every channel proven OFF before the servos have any power at all.
  g_parts_found.pca9685 = actuators_begin();
  if (!g_parts_found.pca9685) {
    LOG("boot: PCA9685 did not initialise - actuators stay dead");
  }

  // 4. The IMU, on the same I2C bus.
  g_parts_found.imu = imu_begin();

  // 5. The e-ink panel's SPI bus. The panel itself stays in reset until it is used.
  epd_begin(panel_config());
  epd_set_busy_callback(epd_busy_tick);

  // 6. The ADS1299 EEG front end. Takes over three seconds (its internal reference has
  //    to charge), which conveniently overlaps the actuator hold-off (wait_for_steady_supply).
  const AdsResult ads = ads_begin(eeg_config());
  g_parts_found.ads = (ads == ADS_OK);
  if (!g_parts_found.ads) {
    LOG("boot: ADS1299 failed: %s", ads_result_name(ads));
  }

  // 7. The reading's DSP pipeline. Nothing is measured yet: this checks that filter
  //    coefficients exist for the ADS1299's sample rate.
  if (g_parts_found.ads) {
    reading_begin();
  }
}

// Purpose: wait (up to a deadline) until the 5 V supply is high enough and steady enough
//          for the servos: no actuator may run for 2-3 s after power-up.
// Inputs:  none.  Outputs: true if the actuators may now be powered.
bool wait_for_steady_supply() {
  const uint32_t deadline = millis() + ACT_BOOT_HOLDOFF_MS + 2000;
  while (!power_actuators_allowed() && millis() < deadline) {
    power_tick(g_state, false);
    delay(10);
  }
  if (!power_actuators_allowed()) {
    LOG("boot: V5 never settled above %lu mV - actuators stay off (V5 %lu mV%s)",
        (unsigned long)V5_BOOT_MIN_MV, (unsigned long)power_v5_mv(),
        power_idle_cutout_latched() ? ", idle cutout latched" : "");
    return false;
  }
  return true;
}

// Purpose: move the mechanism to its resting pose, whatever pose a power cut left it in.
// Inputs:  none (the actuator rail must already be on).  Outputs: none.
void home_mechanism() {
  // The wings close in their safe order: fans fold first, then the wings swing out.
  LOG("boot: homing the wings");
  actuators_wings(WINGS_FAN_FOLD, g_state);
  wait_for_motion();
  actuators_wings(WINGS_SWING_OUT, g_state);
  wait_for_motion();

  // Then the eye - never at the same time as the wings: centred, lids open.
  // README.md, "The third eye as worn", "Poses".
  LOG("boot: homing the eye");
  actuators_eye_pose(actuators_eye_rest_pose(), g_state);
  wait_for_motion();
}

// Purpose: the whole start-up: parts, supply check, then homing the mechanism.
// Inputs:  none.  Outputs: none. If the supply or the PCA9685 is not right, the
//          mechanism is simply left alone; a reading can still run and show its card.
void boot_sequence() {
  start_parts();
  if (!wait_for_steady_supply() || !g_parts_found.pca9685) {
    return;
  }

  // Actuator rail on (and wait for its soft-start), then the PCA9685's outputs. Every
  // channel is already OFF, so nothing moves until it is told to.
  if (!power_actuators_enable(g_state)) {
    return;
  }
  actuators_outputs_enable();

  home_mechanism();

  // Rail off again: it only stays up during a reveal. It is dropped only once nothing is
  // moving, because cutting it mid-move is the one case the switch's design cannot cover.
  power_actuators_disable(actuators_motion_in_progress());
  LOG("boot: done. V5 %lu mV", (unsigned long)power_v5_mv());
}

// =================================================================== the state machine

uint32_t g_next_start_ms = 0;          // worn build: when IDLE may start the next reading
bool g_start_requested = false;        // debug build: the console asked to `read`
const char *g_stop_reason = nullptr;   // debug build: the console asked to `stop`

// Purpose: the ONE place the state changes, so every change is logged.
// Inputs:  the new state.  Outputs: g_state.
void set_state(CrownState next) {
  LOG("state: %s -> %s", state_name(g_state), state_name(next));
  g_state = next;
}

// Purpose: end a reading, well or badly, and decide when the next one may start.
// Inputs:  whether a card was shown.  Outputs: g_state = IDLE, g_next_start_ms.
void finish_reading(bool got_a_card) {
  // After a card, rest so the claim screen can be read; after a failure (nobody wearing
  // the crown, poor contact), try again soon.
  g_next_start_ms = millis() + (got_a_card ? READING_REST_MS : READING_RETRY_MS);
  set_state(STATE_IDLE);
}

// Purpose: decide whether IDLE should start a reading now.
// Inputs:  the clock (worn build) or the console's request (debug build).
// Outputs: true to start one.
bool start_wanted() {
#if AUTO_START_READINGS
  return (int32_t)(millis() - g_next_start_ms) >= 0;
#else
  const bool wanted = g_start_requested;
  g_start_requested = false;
  return wanted;
#endif
}

// Purpose: run one step of the current state and move to the next state when it is done.
// Inputs:  g_state, and any console request.  Outputs: g_state (through set_state()).
//
// Each state's work is a step function in reading.cpp, called once per loop pass. It
// returns STEP_RUNNING (stay in this state), STEP_DONE (go on to the next state) or
// STEP_FAILED (the reason is logged, everything is off: back to IDLE).
void run_state_machine() {
  if (g_stop_reason != nullptr) {
    if (g_state != STATE_IDLE && g_state != STATE_FAULT) {
      reading_stop(g_stop_reason);
      finish_reading(false);
    }
    g_stop_reason = nullptr;
  }

  StepResult result = STEP_RUNNING;
  switch (g_state) {
    case STATE_IDLE:
      if (start_wanted()) {
        if (reading_enter_contact()) {
          set_state(STATE_CONTACT);
        } else {
          finish_reading(false);
        }
      }
      return;

    case STATE_CONTACT:
      result = reading_contact_step();
      if (result == STEP_DONE) {
        reading_enter_baseline();
        set_state(STATE_BASELINE);
      }
      break;

    case STATE_BASELINE:
      result = reading_baseline_step();
      if (result == STEP_DONE) {
        reading_enter_measure();
        set_state(STATE_READING);
      }
      break;

    case STATE_READING:
      result = reading_measure_step();
      if (result == STEP_DONE) {
        if (reading_enter_reveal()) {  // choose the card
          set_state(STATE_REVEAL);
        } else {
          result = STEP_FAILED;  // no clean data to choose a card from
        }
      }
      break;

    case STATE_REVEAL:
      result = reading_reveal_step();
      if (result == STEP_DONE) {
        finish_reading(true);
      }
      break;

    case STATE_FAULT:
      return;  // terminal: the actuators stay dead until a power cycle
  }

  if (result == STEP_FAILED) {
    finish_reading(false);
  }
}

}  // namespace

// ============================================================ requests from the console

// Purpose: the console's `read`. Inputs: none.
// Outputs: true if a reading will start on the next loop pass.
bool request_reading_start() {
  if (g_state != STATE_IDLE) {
    LOG("read: not now - the crown is in %s", state_name(g_state));
    return false;
  }
  g_start_requested = true;
  return true;
}

// Purpose: the console's `stop`. Inputs: the reason to log. Outputs: none.
void request_reading_stop(const char *why) { g_stop_reason = why; }

// ===================================================================== Arduino entry

void setup() {
  LOG_BEGIN(2000);
  LOG("BC-EYE, built " __DATE__ " " __TIME__);
  LOG("pin map sha256 " BOARD_PINS_ALLOC_SHA256);

  boot_sequence();
  console_begin();
}

// One pass of the main loop. Nothing here blocks for long (except a panel refresh, which
// keeps step 1 running through epd_busy_tick), so each pass takes well under a millisecond
// and the order below is the order things happen in.
void loop() {
  // 1. Watch the supply and advance any servo moves. Wings held for assembly draw current
  //    without moving, so they are judged like a move (README.md, "Wings: angles, limits and assembly").
  power_tick(g_state, actuators_motion_in_progress() || actuators_jog_active() ||
                          (actuators_wings_holding() && actuators_outputs_enabled()));
  actuators_tick();

  // 2. Keep the EEG bias healthy: one floating electrode can otherwise drag every channel
  //    with it (hardware/electronics/external-designs-review.md, "Lead-off and bias
  //    management").
  if (g_parts_found.ads) {
    ads_bias_supervise();
  }

  // 3. The reading itself.
  run_state_machine();

  // 4. A brownout can leave the PCA9685 holding old outputs, so set it up again.
  if (power_take_brownout_flag() && g_parts_found.pca9685) {
    actuators_reinit();
  }

  // 5. A latched supply fault ends whatever was running and holds the crown in FAULT.
  if (power_fault() != POWER_FAULT_NONE && g_state != STATE_FAULT) {
    LOG("fault: %s - actuators latched off", power_fault_name(power_fault()));
    if (g_state != STATE_IDLE) {
      reading_stop("supply fault");
    }
    set_state(STATE_FAULT);
  }

  // 6. Let the supply's idle cut-out go once it has recovered, then the bench console
  //    (which compiles to nothing in the worn build).
  power_clear_idle_cutout();
  console_tick();
}
