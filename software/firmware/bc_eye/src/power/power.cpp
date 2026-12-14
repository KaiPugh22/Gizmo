// The supply watch: see power.h for what each check is for and the order they run in.
// Everything here is pin writes, one ADC channel and the nRF's POFCON register.
#include "power/power.h"

#include <Arduino.h>

#include "board_pins.h"
#include "config.h"
#include <crown_log.h>

namespace {

void (*g_output_kill)() = nullptr;
bool g_actuator_rail_on = false;
bool g_idle_cutout_latched = false;
bool g_brownout = false;
PowerFault g_fault = POWER_FAULT_NONE;

uint32_t g_boot_ms = 0;
uint32_t g_steady_since_ms = 0;  // 0 = V5 is not currently above the boot floor
uint32_t g_sag_since_ms = 0;     // 0 = not currently below the sag guard

// The V5 level with ACT_EN low and nothing commanded, used by the uncommanded-drop
// check. Re-learned whenever the rail is quiet, so it tracks a bank's own droop.
uint32_t g_idle_reference_mv = 0;

// Purpose: one ADC reading of VBUS_SENSE, turned into V5 millivolts.
uint32_t read_v5_once() {
  const uint32_t counts = analogRead(PIN_VBUS_SENSE);
  const uint32_t full_scale = 1u << ADC_RESOLUTION_BITS;
  // At the pin, then x2 for the R7/R10 divider.
  const uint32_t pin_mv = (counts * ADC_FULL_SCALE_MV) / full_scale;
  const uint32_t v5_mv = pin_mv * 2;
  return (v5_mv * (uint32_t)VBUS_SENSE_CAL_PPT) / 1000u;
}

// Stops every PCA9685 output at once, which is both halves of what the sag guard has to
// do: the servos stop and the stones go dark on the same edge.
void kill_outputs() {
  if (g_output_kill) {
    g_output_kill();
  } else {
    digitalWrite(PIN_PWM_OE, HIGH);
  }
}

// Purpose: drive ACT_EN and remember what it was set to.
void set_act_en(bool on) {
  digitalWrite(PIN_ACT_EN, on ? HIGH : LOW);
  g_actuator_rail_on = on;
}

// Purpose: record the first fault only; later ones do not overwrite it.
void latch_fault(PowerFault reason) {
  if (g_fault == POWER_FAULT_NONE) {
    g_fault = reason;
  }
}

// POFCON catches a dip too short or too deep for the SAADC to see. It watches VDD, which
// here is 3V3_MCU out of U4: V5 collapsing drops the LDO out and VDD follows, so the
// highest threshold gives the earliest warning.
//
// Polled rather than taken as an interrupt, to stay out of the way of the core's
// POWER_CLOCK_IRQHandler. Once the SoftDevice is enabled for BLE, POWER becomes a
// restricted peripheral and these registers stop answering: that build must ask for
// NRF_EVT_POWER_FAILURE_WARNING through the SoftDevice event handler instead.
void pofcon_begin() {
  NRF_POWER->POFCON = (POWER_POFCON_POF_Enabled << POWER_POFCON_POF_Pos) |
                      (POWER_POFCON_THRESHOLD_V28 << POWER_POFCON_THRESHOLD_Pos);
  NRF_POWER->EVENTS_POFWARN = 0;
}

// True once per brownout warning. An nRF event register is cleared by writing 0 to it
// (nRF52840 Product Specification, "Events"); writing 1 leaves it set, which made every
// later poll report the same brownout again.
bool pofcon_poll() {
  if (NRF_POWER->EVENTS_POFWARN) {
    NRF_POWER->EVENTS_POFWARN = 0;
    return true;
  }
  return false;
}

}  // namespace

void power_set_output_kill_hook(void (*kill)()) { g_output_kill = kill; }

void power_begin() {
  // Order matters. PWM_OE first: R40 pulls it up so the PCA9685's outputs are already
  // disabled, and driving it high keeps them that way while the rail is still down.
  pinMode(PIN_PWM_OE, OUTPUT);
  digitalWrite(PIN_PWM_OE, HIGH);

  // Then ACT_EN, which R11 holds low. Driving it low changes nothing in copper, which is
  // the point: the actuator rail must not come up as a side effect of booting.
  pinMode(PIN_ACT_EN, OUTPUT);
  digitalWrite(PIN_ACT_EN, LOW);
  g_actuator_rail_on = false;

  analogReference(AR_INTERNAL_3_0);
  analogReadResolution(ADC_RESOLUTION_BITS);

  pofcon_begin();

  g_boot_ms = millis();
  g_steady_since_ms = 0;
  g_idle_reference_mv = power_v5_mv_filtered();

  LOG("power: ACT_EN low, PWM_OE high, V5 %lu mV", (unsigned long)g_idle_reference_mv);
}

uint32_t power_v5_mv() { return read_v5_once(); }

// Lowest V5 seen since this was last read. A servo start surge lasts a few hundred
// milliseconds, so an after-the-fact reading never shows it - and V5_SAG_GUARD_MV is a
// BENCH guess precisely because the dip has never been measured. Reading clears it, so
// `v` before a move and `v` after gives the minimum *during* that move.
uint32_t g_v5_min_mv = 0xFFFFFFFF;

uint32_t power_v5_min_mv_and_clear() {
  const uint32_t m = g_v5_min_mv;
  g_v5_min_mv = 0xFFFFFFFF;
  return m == 0xFFFFFFFF ? 0 : m;
}

uint32_t power_v5_mv_filtered() {
  // Median of five. A mean would be dragged by the servo-frame ripple this rail carries.
  uint32_t s[5];
  for (uint32_t i = 0; i < 5; i++) {
    s[i] = read_v5_once();
  }
  for (uint32_t i = 1; i < 5; i++) {
    for (uint32_t j = i; j > 0 && s[j - 1] > s[j]; j--) {
      const uint32_t t = s[j - 1];
      s[j - 1] = s[j];
      s[j] = t;
    }
  }
  return s[2];
}

bool power_actuators_allowed() {
  if (g_fault != POWER_FAULT_NONE || g_idle_cutout_latched) {
    return false;
  }
  if ((millis() - g_boot_ms) < ACT_BOOT_HOLDOFF_MS) {
    return false;
  }
  return g_steady_since_ms != 0 && (millis() - g_steady_since_ms) >= ACT_BOOT_STEADY_MS;
}

bool power_actuators_enable(CrownState state) {
  if (!state_may_drive_actuators(state)) {
    LOG("power: refused ACT_EN in state %s", state_name(state));
    return false;
  }
  if (!power_actuators_allowed()) {
    return false;
  }
  if (g_actuator_rail_on) {
    return true;
  }

  g_idle_reference_mv = power_v5_mv_filtered();
  set_act_en(true);
  delay(VACT_RAMP_MS);  // TPS22918 with CT = 1 nF: about 2.9 ms at 5 V
  LOG("power: ACT_EN high, V5 %lu mV after ramp", (unsigned long)power_v5_mv());
  return true;
}

bool power_actuators_disable(bool motion_in_progress) {
  if (!g_actuator_rail_on) {
    return true;
  }
  if (motion_in_progress) {
    // U21 opening at 2 A from 5.5 V is the modelled case nothing clears. Wait.
    return false;
  }
  set_act_en(false);
  LOG("power: ACT_EN low");
  return true;
}

void power_actuators_emergency_off(PowerFault reason) {
  // The pulses first: that is the hard kill, and it stops them before the rail goes, so
  // the servos are not commanded into a collapsing supply.
  kill_outputs();
  set_act_en(false);
  latch_fault(reason);
  LOG("power: EMERGENCY OFF (%s), V5 %lu mV", power_fault_name(reason),
      (unsigned long)power_v5_mv());
}

bool power_actuators_enabled() { return g_actuator_rail_on; }
bool power_idle_cutout_latched() { return g_idle_cutout_latched; }
PowerFault power_fault() { return g_fault; }

void power_clear_idle_cutout() {
  if (g_idle_cutout_latched && power_v5_mv_filtered() >= V5_IDLE_RELEASE_MV) {
    g_idle_cutout_latched = false;
    LOG("power: idle cutout released");
  }
}

bool power_take_brownout_flag() {
  const bool was = g_brownout;
  g_brownout = false;
  return was;
}

const char *power_fault_name(PowerFault fault) {
  switch (fault) {
    case POWER_FAULT_NONE: return "none";
    case POWER_FAULT_SAG: return "sag";
    case POWER_FAULT_UNCOMMANDED: return "uncommanded drop";
    case POWER_FAULT_BROWNOUT: return "brownout";
  }
  return "?";
}

void power_tick(CrownState state, bool motion_in_progress) {
  const uint32_t now = millis();
  const uint32_t v5 = read_v5_once();
  if (v5 < g_v5_min_mv) {
    g_v5_min_mv = v5;
  }

  // POFCON. The PCA9685 only resets below 0.2 V, so a dip can leave it with stale
  // registers: whoever owns it has to reinitialise after this.
  if (pofcon_poll()) {
    g_brownout = true;
    LOG("power: POFWARN - brownout, PCA9685 registers may be stale");
    if (g_actuator_rail_on) {
      power_actuators_emergency_off(POWER_FAULT_BROWNOUT);
      return;
    }
  }

  // Boot gate: V5 at or above the floor, and holding.
  if (v5 >= V5_BOOT_MIN_MV) {
    if (g_steady_since_ms == 0) {
      g_steady_since_ms = now;
    }
  } else {
    g_steady_since_ms = 0;
  }

  if (g_actuator_rail_on && motion_in_progress) {
    // SAG GUARD. Debounced, because on a long lead a wing start alone can reach this
    // threshold - an undebounced guard would trip on every wing move.
    if (v5 < V5_SAG_GUARD_MV) {
      if (g_sag_since_ms == 0) {
        g_sag_since_ms = now;
      } else if ((now - g_sag_since_ms) >= V5_SAG_DEBOUNCE_MS) {
        // Stop the pulses first - that is the hard kill, and it is what lets the rail
        // recover. ACT_EN follows only if it does not. The outputs stay off afterwards
        // either way: bringing them back is a deliberate act, not an automatic one.
        kill_outputs();
        LOG("power: sag guard - pulses cut at %lu mV", (unsigned long)v5);
        delay(VACT_RAMP_MS);
        if (power_v5_mv_filtered() < V5_SAG_GUARD_MV) {
          power_actuators_emergency_off(POWER_FAULT_SAG);
        }
        g_sag_since_ms = 0;
      }
    } else {
      g_sag_since_ms = 0;
    }
    return;
  }

  g_sag_since_ms = 0;

  if (!g_actuator_rail_on) {
    // IDLE CUTOUT. With ACT_EN low the lead carries only 30 to 40 mA, so this really
    // sees the bank's own output - a weak or nearly empty bank - not cable sag.
    if (v5 < V5_IDLE_TRIP_MV) {
      if (!g_idle_cutout_latched) {
        g_idle_cutout_latched = true;
        LOG("power: idle cutout at %lu mV - finish this card, then actuators stay off",
            (unsigned long)v5);
      }
    }
    // Track the quiet level for the uncommanded-drop check below, but only upwards and
    // only while nothing is moving, so a real fault cannot teach it a low reference.
    if (v5 > g_idle_reference_mv) {
      g_idle_reference_mv = v5;
    }
    return;
  }

  // ACT_EN high with nothing commanded. A drop of more than about 150 mV from the quiet
  // value means a fault, not a load: drop the rail and latch.
  if (g_idle_reference_mv > v5 && (g_idle_reference_mv - v5) > V5_FAULT_DROP_MV) {
    LOG("power: uncommanded drop %lu -> %lu mV", (unsigned long)g_idle_reference_mv,
        (unsigned long)v5);
    power_actuators_emergency_off(POWER_FAULT_UNCOMMANDED);
  }
}
