#pragma once

// Per-placement calibration, held in the board's own flash.
//
// These are the thresholds that are properties of where the electrodes SIT, not of the
// signal - so unlike dsp_params.h they cannot be compiled in and left. The compiled
// values below are only a starting point: a saved blob overrides them at boot, and if the
// flash is empty, corrupt or from an older layout the defaults stand and the console says
// so.
//
// docs/calibration.md has why each one is placement-dependent, how it is measured, and
// what goes wrong when it is not re-measured. Read it before changing a number here.

#include <stdint.h>

// Bumped whenever a field is added, removed or reinterpreted. A blob with a different
// version is ignored rather than misread - the fields are floats, and a shifted layout
// would otherwise load silently wrong numbers.
#define CAL_VERSION 1

struct Calibration {
  // -- blinks: a band-limited transient on the forehead channel --------------------
  float blink_band_lo_hz;     // 4-12 Hz on the headband; 2-8 on the elastic placement
  float blink_band_hi_hz;
  float blink_k;              // threshold as a multiple of a rolling median
  float blink_refractory_s;   // one blink is ~300 ms; below this it is counted twice

  // -- eye closure: a sustained DC step (Bell's phenomenon) ------------------------
  float eyes_rise_uv;         // edge that arms a candidate
  float eyes_rise_max_uv;     // above this it is a knocked electrode, not an eye
  float eyes_plateau_uv;      // median elevation that must hold across the hold
  float eyes_hold_s;          // how long it must hold. A choice, not a measurement
  float eyes_quiet_uv;        // mean p2p ceiling during the hold, floor-relative above

  // -- horizontal gaze: saccade integration on the bipolar pair --------------------
  float gaze_step_uv;         // a level change this big is a saccade, not drift
  float gaze_leak_s;          // accumulated position decays with this time constant
  float gaze_full_uv;         // accumulated position that counts as fully deflected

  // -- which forehead channel leads ------------------------------------------------
  uint8_t frontal_primary;    // 0 = CH1 (AF7), 1 = CH2 (AF8)
  uint8_t reserved[3];
};

// The compiled-in defaults. Fitted by software/utilities/fit.py on 2026-12-04 against the proper
// headband, from capture/eyecal-20261204-014923 and capture/gazecal-20261204-020051 -
// except the three gaze fields, which that capture could not fit and which are hand-set.
extern const Calibration CAL_DEFAULTS;

// The live set. Reads the saved blob at boot, falls back to CAL_DEFAULTS.
extern Calibration g_cal;

// true if a valid saved blob was loaded, false if the defaults are in use.
bool cal_begin();
bool cal_loaded_from_flash();

// Set one field by name. Returns false if the name is unknown or the value is not
// finite. Does NOT persist - cal_save() does that, so a bad experiment is one power
// cycle from being undone.
bool cal_set(const char *key, float value);

// Look one up by name. Returns false if unknown.
bool cal_get(const char *key, float *out);

// Write the live set to flash, or drop back to the compiled defaults.
bool cal_save();
bool cal_reset();

// Print every field as "name value", one per line, for the host to parse.
void cal_print();
