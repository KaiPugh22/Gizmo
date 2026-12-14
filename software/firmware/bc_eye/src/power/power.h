// The 5 V supply: switching the actuator rail on and off safely, and watching for the
// supply failing.
//
// What it controls: two pins. ACT_EN switches VACT, the rail the servos and stones run
// from (through U21, a TPS22918 load switch). PWM_OE enables the PCA9685's outputs and is
// the "hard kill" that stops every pulse at once.
//
// What it watches: V5, read through a divider on VBUS_SENSE, plus the nRF's own brownout
// warning (POFCON).
//
// How it works, step by step:
//   1. power_begin() at boot drives PWM_OE high and ACT_EN low - the states the pull
//      resistors already hold - so nothing can move while the rest of the board starts.
//   2. power_tick() runs every loop pass. It reads V5 and runs the checks below.
//   3. Boot gate: actuators are allowed only after a hold-off and once V5 has held above
//      V5_BOOT_MIN_MV for a while (power_actuators_allowed()).
//   4. Sag guard: while something moves, V5 below V5_SAG_GUARD_MV for longer than the
//      debounce cuts the pulses, and the rail too if V5 does not recover.
//   5. Idle cutout: with the rail off, V5 below V5_IDLE_TRIP_MV means a weak power bank.
//      The current card finishes, then the actuators stay off until V5 recovers.
//   6. Uncommanded drop: with the rail on and nothing moving, a fall of more than
//      V5_FAULT_DROP_MV below the quiet level is a fault.
//   7. Brownout: POFCON catches dips too fast for the ADC. The PCA9685 may then hold stale
//      registers, so the flag tells main.cpp to reinitialise it.
//   A fault in 4, 6 or 7 latches: the rail stays off until the power is cycled, and
//   main.cpp moves the crown to STATE_FAULT.
//
// Inputs: the crown's state and whether anything is moving. Outputs: the two pins, the
// fault latch and the V5 readings. Called by main.cpp (boot, the loop, the fault latch),
// reading.cpp (raising and dropping the rail around the reveal) and the debug console. The thresholds are in
// config.h, several marked BENCH because they still need measuring on the real board.
//
// This is the module the design notes keep calling load-bearing: the hardware holds
// ACT_EN low only while the MCU is unpowered (R11, 100k), and from the moment this code
// runs nothing but this code stops the actuator rail coming up during a reading, or
// staying up through a sag.
//
// Sources: netlist.txt section 3 (FIRMWARE RULES, and the 2026-11-02 additions),
// design-decisions.md section 9.
#pragma once

#include <stdint.h>

#include "crown_state.h"

enum PowerFault : uint8_t {
  POWER_FAULT_NONE = 0,
  POWER_FAULT_SAG,          // V5 sagged during a move and did not recover
  POWER_FAULT_UNCOMMANDED,  // V5 fell with nothing commanded: something is wrong
  POWER_FAULT_BROWNOUT,     // POFCON saw a dip the ADC cannot catch
};

// Purpose: take over ACT_EN and PWM_OE from their pull resistors, in that order, and start
//          the supply watch. Safe to call before anything else: it only ever drives them
//          to the states the resistors already hold.
// Inputs:  none.  Outputs: PWM_OE high, ACT_EN low, POFCON armed, the ADC set up.
void power_begin();

// Purpose: register the function that cuts the PCA9685's outputs (main.cpp passes
//          actuators_outputs_disable).
// Inputs:  that function.  Outputs: none.
//
// Registered by whoever owns the PCA9685. A supply event has to cut the pulses, and it
// cuts them through this rather than writing PWM_OE behind that module's back, so the two
// cannot end up disagreeing about whether the outputs are live. Without a hook the pin is
// driven directly, which is still safe but leaves the other module's idea of the state
// stale.
void power_set_output_kill_hook(void (*kill)());

// Purpose: the supply watch. Call every loop pass (and while anything blocks, through the
//          panel's busy callback). Runs the boot gate, the sag guard or the idle cutout
//          (whichever applies), the uncommanded-drop check and the POFCON poll.
// Inputs:  the crown's state, and whether a servo move is in progress.
// Outputs: may cut the pulses, drop the rail and latch a fault; updates the V5 minimum.
void power_tick(CrownState state, bool motion_in_progress);

// Purpose: one V5 reading.  Inputs: none.  Outputs: millivolts.
//
// V5 in millivolts, corrected by VBUS_SENSE_CAL_PPT. This is V5 after the R78 damper,
// which is what the divider taps - not VBUS.
uint32_t power_v5_mv();

// Purpose: the lowest V5 since the last call, then cleared - for catching a servo start
//          dip, which a settled reading cannot show.
// Inputs:  none.  Outputs: millivolts (0 if nothing was read since).
uint32_t power_v5_min_mv_and_clear();

// Purpose: a steadier V5 reading - the median of five - for decisions rather than display.
// Inputs:  none.  Outputs: millivolts.
uint32_t power_v5_mv_filtered();

// Purpose: may the actuator rail come up at all right now?
// Inputs:  none.  Outputs: true once the boot hold-off has passed and V5 has held at or
//          above V5_BOOT_MIN_MV steadily, with no fault or idle cutout latched. No actuator
//          may move before this.
bool power_actuators_allowed();

// Purpose: raise ACT_EN, powering the servos and stones.
// Inputs:  the crown's state.  Outputs: true if the rail is up when it returns.
// Refuses, and returns false, during a measurement, in a fault latch, or
// before power_actuators_allowed(). Waits out the TPS22918 ramp before returning.
bool power_actuators_enable(CrownState state);

// Purpose: drop ACT_EN once nothing is moving.
// Inputs:  whether a move is in progress.  Outputs: true if the rail is down.
// `motion_in_progress` must be false: U21 opening at 2 A from 5.5 V is the
// one modelled case no same-land part value clears, so the rail is only cut once motion
// has stopped. Returns false and leaves the rail up if motion is still running.
bool power_actuators_disable(bool motion_in_progress);

// Purpose: cut the pulses and the rail now, whatever is moving, and latch the fault.
// Inputs:  why.  Outputs: none. Only for a fault: this is the case the component values do
//          not cover.
void power_actuators_emergency_off(PowerFault reason);

bool power_actuators_enabled();  // is ACT_EN high?

// The idle cutout latches for a card cycle: the current card finishes, then the actuators
// stay off until V5 comes back above V5_IDLE_RELEASE_MV and this is cleared.
bool power_idle_cutout_latched();  // is the cutout latched?
void power_clear_idle_cutout();    // releases it, but only if V5 has recovered

PowerFault power_fault();                        // the latched fault, or NONE
const char *power_fault_name(PowerFault fault);  // "sag", "brownout", ... for log lines

// Purpose: has there been a brownout since the last call? Reading it clears it.
// True once between a brownout and this being read: the PCA9685 only resets below 0.2 V,
// so a dip can leave it with stale registers and it has to be reinitialised.
bool power_take_brownout_flag();
