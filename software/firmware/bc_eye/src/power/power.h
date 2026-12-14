// Supply sequencing and the two low-voltage checks.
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

// Takes over ACT_EN and PWM_OE from their pull resistors, in that order, and starts the
// supply watch. Safe to call before anything else: it only ever drives them to the states
// the resistors already hold.
void power_begin();

// Registered by whoever owns the PCA9685. A supply event has to cut the pulses, and it
// cuts them through this rather than writing PWM_OE behind that module's back, so the two
// cannot end up disagreeing about whether the outputs are live. Without a hook the pin is
// driven directly, which is still safe but leaves the other module's idea of the state
// stale.
void power_set_output_kill_hook(void (*kill)());

// Call often - every loop pass. Runs whichever of the two checks the current state calls
// for, the uncommanded-drop check, and the POFCON poll.
void power_tick(CrownState state, bool motion_in_progress);

// V5 in millivolts, corrected by VBUS_SENSE_CAL_PPT. This is V5 after the R78 damper,
// which is what the divider taps - not VBUS.
uint32_t power_v5_mv();

// Lowest V5 since the last call, then cleared. For catching a servo start dip,
// which a settled reading cannot show.
uint32_t power_v5_min_mv_and_clear();

// A median of several reads, for decisions rather than display.
uint32_t power_v5_mv_filtered();

// True once the boot hold-off has passed and V5 has held at or above V5_BOOT_MIN_MV
// steadily. No actuator may move before this.
bool power_actuators_allowed();

// Raise ACT_EN. Refuses, and returns false, during a measurement, in a fault latch, or
// before power_actuators_allowed(). Waits out the TPS22918 ramp before returning.
bool power_actuators_enable(CrownState state);

// Drop ACT_EN. `motion_in_progress` must be false: U21 opening at 2 A from 5.5 V is the
// one modelled case no same-land part value clears, so the rail is only cut once motion
// has stopped. Returns false and leaves the rail up if motion is still running.
bool power_actuators_disable(bool motion_in_progress);

// Cuts the rail now, whatever is moving. Only for a fault: this is the case the component
// values do not cover.
void power_actuators_emergency_off(PowerFault reason);

bool power_actuators_enabled();

// The idle cutout latches for a card cycle: the current card finishes, then the actuators
// stay off until V5 comes back above V5_IDLE_RELEASE_MV and this is cleared.
bool power_idle_cutout_latched();
void power_clear_idle_cutout();

PowerFault power_fault();
const char *power_fault_name(PowerFault fault);

// True once between a brownout and this being read: the PCA9685 only resets below 0.2 V,
// so a dip can leave it with stale registers and it has to be reinitialised.
bool power_take_brownout_flag();
