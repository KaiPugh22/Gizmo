/*
BC-EYE firmware - CROWN MAIN FIRMWARE

   Inputs:  EEG from electrodes (ADS1299 front end), head movement (LSM6DS3
            IMU), and  5 V supply voltage with power.cpp monitoring it
   Outputs: the card on the e-ink panel, the wings, fans and eye moved by servos, and
            one lit stone for the card's suit (actuators.cpp).

   Process: measure the wearer's resting brain-wave bands, then measure them again
            with eyes closed, and turn the change into a tarot card (reading.cpp,
            using the DSP in lib/crown_dsp)

 CODE SPLIT
   main.cpp            booting, state machine management, main loop operation
   crown_state.h       the states and what they let the rest of the system do
   config.h            all tunable parametres
   board_pins.h        the pin map, generated from the PCB's gpio_alloc.json
   i2c_bus             starts I2C bus for the servo driver and the IMU
   reading/            what happens inside each state of a reading
   sensors/eeg         the ADS1299 EEG front end's settings (driver: lib/ads1299)
   sensors/imu         head movement from the LSM6DS3 IMU
   mechanism/          actuators: which servo or stone is which;; pca9685: the servo driver chip and its safety steps to ensure boot
   display/            the e-ink panel and drawing the chosen tarot cards onto it
   power/              the 5 V supply manger the kill switch for actuator opwer rail, sag and brownout guards
   console/            the bench console - only in the debug build

 DIFFERENT BUILTS
   bc_eye        The 'in use' build without any USB interface, starts a readings by itself
   bc_eye_debug The same program but with USB and waits to recive 'read' before taking readings

 THE STATE MACHINE
   IDLE -> CONTACT -> BASELINE -> READING -> REVEAL -> IDLE
   CONTACT   wait until electrodes make good contact
   BASELINE  measure the wearer at rest, eyes open
   READING   measure again, eyes closed, until sealed (timer, or a double blink)
   REVEAL    show the card and move the servos accordingly
   FAULT     the 5V powerbank supply failed so turn everything off

*/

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

//global state for the crown (with set_state() to change it)
CrownState g_state = STATE_IDLE;

// Which parts responded at boot
PartsFound g_parts_found;

// The worn crown has no console to type `read` into, so it starts each reading by itself.
// Because worn crownd doesn't have a usb connection it starts reading by itself
#define AUTO_START_READINGS (!BRINGUP_CONSOLE)

//BOOT
namespace {
// Make sure to keep monitoring the power and keep sending the servo's 'ticks' when the processors busy (usually e-ink refreshing blocks)
void epd_busy_tick() {
  power_tick(actuators_motion_in_progress());
  actuators_tick();
}

// blocking function refreshing every 2ms waiting until servo's have reached their target position
void wait_for_motion() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(true);
    delay(2);
  }
}

//Start each part of the board one by one whiile the actuator rail stays off, to return which parts showed up (output: g_parts_found)
//any failed components are logged
void start_parts() {
  // Before anything else disable the servo driver to stop big current spikes (PWM_OE high and ACT_EN low)
  power_begin();
  power_set_output_kill_hook(actuators_outputs_disable);
  actuators_set_rail_query(power_actuators_enabled);

  // start up the I2C bus for PCA9685 and IMU
  i2c_bus_begin();

  // 3. The PCA9685 servo/stone driver. It is powered from the always-on 3.3 V, so it can
  //    be reset and every channel proven OFF before the servos have any power at all.

  //If the servo driver was found then starat the actuators/pin
  g_parts_found.pca9685 = actuators_begin();
  if (!g_parts_found.pca9685) {
    LOG("boot: PCA9685 did not initialise: actuators dead");
    //if the servo driver not found
  }

  // if IMU is found then start it
  g_parts_found.imu = imu_begin();

  // Initalise the e-ink panel SPI bus, however the panle stays dead until it's called/used
  epd_begin(panel_config());
  epd_set_busy_callback(epd_busy_tick);

  // 6. The ADS1299 EEG front end. Takes over three seconds (its internal reference has
  //    to charge), which conveniently overlaps the actuator hold-off (wait_for_steady_supply).

  //ADS1299 EEG front end, takes roughly 3s (same rough time for caps of the servo driver to charge)
  const AdsResult ads = ads_begin(eeg_config());


  g_parts_found.ads = (ads == ADS_OK);
  if (!g_parts_found.ads) {
    LOG("boot: ADS1299 failed: %s", ads_result_name(ads));
  }

  //Read DSP (digital signal processing) to check that the filter coefficients exist for the sample rate by starting a reading
  if (g_parts_found.ads) {
    reading_begin();
  }
}

// Purpose: wait (up to a deadline) until the 5 V supply is high enough and steady enough
//          for the servos: no actuator may run for 2-3 s after power-up.
// Inputs:  none.  Outputs: true if the actuators may now be powered.

//Blocking to wait until the 5V supply is above the 4.6V min and stable
bool wait_for_steady_supply() {
  const uint32_t deadline = millis() + ACT_BOOT_HOLDOFF_MS + 2000;
  //deadline is the time for it to stabilise

  while (!power_actuators_allowed() && millis() < deadline) {
    //while the 'power_actuators_allowed' is false and the system hasn't reached the deadline yet run this loop every 10ms
    power_tick(false);
    delay(10);
  }
  if (!power_actuators_allowed()) {
    //if it's after the deadline but power_actuators still not allowed then print the mV reading
    LOG("boot: V5 never settled above %lu mV - actuators stay off (V5 %lu mV%s)",
        (unsigned long)V5_BOOT_MIN_MV, (unsigned long)power_v5_mv(),
        power_idle_cutout_latched() ? ", idle cutout latched" : "");
    return false;
    //false because it failed to get a steady supply
  }
  return true;
  //otherwise true because everything's ready to go
}

//Processing for moving the mechanism to it's resting mode (resets after power cut/cycle)
void home_mechanism() {
  //Wings moving in safe order: fans fold first, then the wings swing out.
  LOG("boot: homing wings");
  actuators_wings(WINGS_FAN_FOLD, g_state);
  wait_for_motion();
  //wait for this motion before starting the swing
  actuators_wings(WINGS_SWING_OUT, g_state);
  wait_for_motion();

  // Then the eye - never at the same time as the wings: centred, lids open.
  // README.md, "The third eye as worn", "Poses".
  LOG("boot: homing eye");
  actuators_eye_pose(actuators_eye_rest_pose(), g_state);
  wait_for_motion();
}

// Purpose: the whole start-up: parts, supply check, then homing the mechanism.
// Inputs:  none.  Outputs: none. If the supply or the PCA9685 is not right, the
//          mechanism is simply left alone; a reading can still run and show its card.

/*
Entire startup process (using functions above):
- starts all of the parts
- make sure supply is level/steady
- home mechanism
*/

void boot_sequence() {
  start_parts();
  if (!wait_for_steady_supply() || !g_parts_found.pca9685) {
    return;
  }

  // Actuator rail on (and wait for its soft-start)
  if (!power_actuators_enable(g_state)) {
    return;
  }
  actuators_outputs_enable();

  //home; fan, swing and eyelid
  home_mechanism();

  // Rail off again once nothing is moving it only stays up during the revleaing of a card
  power_actuators_disable(actuators_motion_in_progress());

  //boot completed message with the power rail measurements
  LOG("boot: done. V5 %lu mV", (unsigned long)power_v5_mv());
}

// STATE MACHINE

uint32_t g_reading_ended_ms = 0;       // worn build only: when the last reading ended
uint32_t g_wait_before_next_ms = 0;    // worn build only: how long IDLE waits after that (0 at boot, so the first starts at once)
bool g_start_requested = false;        // debug build: the console asked to `read`
bool g_stop_requested = false;         // debug build: the console asked to `stop`


//Function to set the global crown state
void set_state(CrownState next) {
  LOG("state: %s -> %s", state_name(g_state), state_name(next));
  g_state = next;
}

//function for choosing good/bad reading and choose when the next one starts
//bad reading usually because of a reading failure (nobody wearing a crown) and then it goes for 'try again'

void finish_reading(bool got_a_card) {

  g_reading_ended_ms = millis();
  g_wait_before_next_ms = got_a_card ? READING_REST_MS : READING_RETRY_MS;
  //note when it ended, and how long to wait before the next one: a long rest after a card, a short retry after a failure
  
  //after the reading it goes back to the idle state
  set_state(STATE_IDLE);
}

/*
decidde whether a reading should start now:
- worn: if it's passed the amount of time required
- debug version: has it recived the command through usb
*/

bool start_wanted() {

#if AUTO_START_READINGS
  return millis() - g_reading_ended_ms >= g_wait_before_next_ms;
  //true once enough time has passed since the last reading ended (this subtraction stays right when millis() wraps after ~49 days)

#else

  const bool wanted = g_start_requested;

  g_start_requested = false;
  //reset the 'g_start_requested' flag 

  return wanted;
#endif
}

/*
STATE MACHINE

Run through each 'step' of the state machine to help it advance, check all console requests etc per tick.

Inputs:
- g_state
- console requrests

Outputs: 
- g_state (done through set_state)
- retursn STEP_RUNNING, STEP_DONE, STEP_FAILED 
*/

void run_state_machine() {

  if (g_stop_requested) {
    if (g_state != STATE_IDLE && g_state != STATE_FAULT) {
      reading_stop("stopped from the console");
      finish_reading(false);
    }
    g_stop_requested = false;
  }


  StepResult result = STEP_RUNNING;

  //switch case for: STATE_IDLE, STATE_CONTACT, STATE_BASELINE, STATE_READING, STATE_REVEAL for the readings/state of the entire system

  switch (g_state) {
    case STATE_IDLE:
      if (start_wanted()) {
        if (reading_enter_contact()) {
          set_state(STATE_CONTACT);
        } else {
          finish_reading(false);
          //if the reading wasn't requested then they didn't get a card so finish reading is doing the 'retry' delay
        }
      }
      return;

    case STATE_CONTACT:
      result = reading_contact_step();
      if (result == STEP_DONE) {
        //if the 'contact' step was complete then go forward to measure a basline
        reading_enter_baseline();
        set_state(STATE_BASELINE);
      }
      break;

    case STATE_BASELINE:
      result = reading_baseline_step();
      if (result == STEP_DONE) {
        //if the 'reading a baseline' step was complete then go forward to start a reading
        reading_enter_measure();
        set_state(STATE_READING);
      }
      break;

    case STATE_READING:
      result = reading_measure_step();
      if (result == STEP_DONE) {
        //if the reading was complete
        if (reading_enter_reveal()) {  // choose the card
          set_state(STATE_REVEAL);
        } else {
          result = STEP_FAILED;  
          // no clean data to choose a card from
        }
      }
      break;

    case STATE_REVEAL:
      result = reading_reveal_step();
      if (result == STEP_DONE) {
        //only when the reveal is finished then you can say that the reading has finished with a card (sets the next reading to the requetsed delay/reason)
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

}  
//END OF THE NAMESPACE

// CONSOLE REQUESTS

// called when the console requested a 'read'
bool request_reading_start() {
  if (g_state != STATE_IDLE) {
    //if it's currently doing something else delay it
    LOG("read: not now - the crown is in %s", state_name(g_state));
    return false;
  }
  g_start_requested = true;
  LOG("read: reading requested for next tick");
  //if in idle then set the flag for a reading next time around
  return true;
}

//called when the console receives a 'stop': the state machine stops the reading on its next pass
void request_reading_stop() { g_stop_requested = true; }

// ARDUINO ENTRY

void setup() {
  LOG_BEGIN(2000);
  LOG("BC-EYE, built " __DATE__ " " __TIME__);
  LOG("pin map sha256 " BOARD_PINS_ALLOC_SHA256);
  //begin the serial, give build date and the pin map (to ensure the wiring is what you'd expect)

  boot_sequence();
  console_begin();
  //call the main boot sequence and to start the console
}

// One pass of the main loop. Nothing here blocks for long (except a panel refresh, which
// keeps step 1 running through epd_busy_tick), so each pass takes well under a millisecond
// and the order below is the order things happen in.

/*
MAIN LOOP 
None of the calls are blocking/long except for the panel refresh (which keeps the epd_busy_tick running)

order:
- watch the power supply lines
- keep the EEG bias healthy
- advance/check the state machine
- check for a brownout 
- check if there was a supply fault/brownout

*/
void loop() {
  // 1. Watch the supply and advance any servo moves. Wings held for assembly draw current
  //    without moving, so they are judged like a move (README.md, "Wings: angles, limits and assembly").


  //watch the power supply and advance the servo moves by 1 if: actuators in process, jog active (wings are holding or the actuator outputs are active)

  power_tick(actuators_motion_in_progress() || actuators_jog_active() || (actuators_wings_holding() && actuators_outputs_enabled()));
  actuators_tick();

  // 2. Keep the EEG bias healthy: one floating electrode can otherwise drag every channel
  //    with it (hardware/electronics/external-designs-review.md, "Lead-off and bias
  //    management").

  //keeping the EEG bias healthy means 'supervise' the component per tick
  if (g_parts_found.ads) {
    ads_bias_supervise();
  }

  // Advance/check the state machine
  run_state_machine();

  // If a bronwout happened (the flag was raised) and the servo driver is still recognised it means it's holding old outptu so reinitialise it
  if (power_take_brownout_flag() && g_parts_found.pca9685) {
    actuators_reinit();
  }

  // if a supply fault (that also chnaged the state) then print out and hold the state as fault (undoo the loop before)
  if (power_fault() != POWER_FAULT_NONE && g_state != STATE_FAULT) {

    LOG("fault: %s - actuators latched off", power_fault_name(power_fault()));
    if (g_state != STATE_IDLE) {
      reading_stop("supply fault");
    }
    set_state(STATE_FAULT);
  }

  //Let the supply's idle cut-out go once it has recovered, then the bench console (which compiles to nothing in the worn build)
  power_clear_idle_cutout();
  console_tick();
}
