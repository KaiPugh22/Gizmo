// Every tunable number for BC-EYE, in one place.
//
// How it is used: nothing here runs. Each section is a set of constants that one part of
// the crown reads - the supply thresholds (power/), the servo and stone rules and the wing
// and eye angles (mechanism/), the ADS1299 timings and montage (sensors/, reading/), the
// panel timings (display/) and the reading's own schedule (main.cpp). Change a number here
// and rebuild; no other file should need editing for a retune.
//
// What is NOT here:
//   - Pin numbers: board_pins.h, generated from the PCB's gpio_alloc.json so the firmware
//     always matches the board's wiring.
//   - The reading's signal-processing thresholds: ../../config.yaml, shared with the laptop
//     pipeline, which reaches the firmware as lib/crown_dsp/src/dsp_params.h.
//
// Several numbers here are marked BENCH. They are first guesses from the design notes and
// the docs say outright to set them against the real board - an undebounced sag guard at
// 4.6 V, for instance, trips on every wing move on a 1 m lead. Measure, then edit.
#pragma once

#include <stdint.h>

// ---------------------------------------------------------------------------- supply
//
// VBUS_SENSE is AIN4 behind the R7/R10 divider (100k/100k), so it reads half of V5. The
// divider taps V5 after the R78 damper, about 0.11 V below VBUS at 100 mA, so set every
// threshold below with any J18 or J24 add-ons fitted.

// SAADC counts to millivolts at the pin, then doubled for the divider. 12-bit at the
// internal 0.6 V reference with gain 1/6 gives 3.6 V full scale over 4096 counts.
constexpr uint32_t ADC_RESOLUTION_BITS = 12;
constexpr uint32_t ADC_FULL_SCALE_MV = 3600;

// Per-board correction, parts per thousand. SAADC plus divider error is about 4 %, so
// this has to be measured per board at a known 5.00 V (netlist section 3). The bring-up
// console's `cal 5000` command prints the value to paste in here.
constexpr int32_t VBUS_SENSE_CAL_PPT = 837;   // measured 2026-12-01: the ADC read
                                              // 6206 mV against 5200 mV on a meter at
                                              // the bare R59 land. 1000 = uncorrected

// Two separate checks, neither replacing the other (design-decisions.md section 9).
constexpr uint32_t V5_SAG_GUARD_MV = 4600;      // BENCH: during a move
constexpr uint32_t V5_IDLE_TRIP_MV = 4500;      // with ACT_EN low, nothing moving
constexpr uint32_t V5_IDLE_RELEASE_MV = 4800;   // hysteresis, latched for a card cycle
constexpr uint32_t V5_BOOT_MIN_MV = 4800;       // no actuator below this at boot
constexpr uint32_t V5_FAULT_DROP_MV = 150;      // uncommanded drop from the idle value

// BENCH: on a 1 m lead a wing start alone can dip V5 to about 4.5 V, so the sag guard has
// to outlast a legitimate surge without missing a real sag. Scope it and set this.
constexpr uint32_t V5_SAG_DEBOUNCE_MS = 40;

// No actuator for 2 to 3 s after boot, and only with V5 at or above V5_BOOT_MIN_MV and
// steady (netlist section 3, FIRMWARE RULES ADDED 2026-11-02).
constexpr uint32_t ACT_BOOT_HOLDOFF_MS = 2500;
constexpr uint32_t ACT_BOOT_STEADY_MS = 500;    // V5 has to hold the floor this long

// TPS22918 with CT = 1 nF ramps VACT in about 2.9 ms at 5 V (netlist, U21_CT). Wait for
// the ramp before enabling the PCA9685's outputs.
constexpr uint32_t VACT_RAMP_MS = 10;

// ---------------------------------------------------------------------------- actuators
//
// U22 PCA9685 at 0x40 on 3V3_MAIN. PWM_OE (active low) enables its outputs and is the
// hard kill; ACT_EN gates the VACT rail that the servos and stones run from.
constexpr uint8_t PCA9685_ADDR = 0x40;
constexpr uint8_t PCA9685_ALLCALL_ADDR = 0x70;
constexpr uint32_t SERVO_FRAME_HZ = 50;

// MG90S. Same numbers as crown_test, which drove them on the bench.
constexpr uint16_t SERVO_MIN_US = 500;
constexpr uint16_t SERVO_MAX_US = 2400;

// The rules that make a 5 V 2 A supply enough. Load-bearing, not advice.
constexpr uint32_t WING_START_STAGGER_MS = 30;  // one surge at a time
constexpr uint8_t EYE_MAX_SIMULTANEOUS_STARTS = 2;
constexpr uint32_t SERVO_MOVING_TAIL_MS = 150;  // current outlasts the last step
constexpr uint32_t SERVO_FULL_SWING_MS = 350;   // MG90S does 180 degrees in about 300 ms
constexpr uint32_t STALL_RELEASE_GAP_MS = 20;   // release stalled wings a frame apart

// ---------------------------------------------------------------------------- ADS1299
//
// Mode 1, 4 MHz or below: above that the nRF sends register bytes with no tSDECODE gap
// and writes fail silently (SBAS499C 9.5.3.1).
constexpr uint32_t ADS_SPI_HZ = 4000000;
constexpr uint32_t ADS_SPI_REG_HZ = 2000000;  // fallback if read-back ever disagrees
constexpr uint32_t ADS_SAMPLE_RATE_HZ = 250;
constexpr uint8_t ADS_CHANNELS = 8;
constexpr uint8_t ADS_FRAME_BYTES = 3 + 3 * ADS_CHANNELS;  // 1 status word + 8 channels

// VCAP1 charges 100 uF through the internal 9.8k, so 1.1 V arrives at about 2.4 s, 2.9 s
// with C16 at +20%. SBAS499C 11.1 wants tPOR and VCAP1 > 1.1 V before the reset, and
// OpenBCI's delay(50) resets too early and works by luck.
constexpr uint32_t ADS_POWERUP_MS = 3000;
constexpr uint32_t ADS_RAILS_SETTLE_MS = 50;   // BENCH: scope AVSS on the first board
constexpr uint32_t ADS_REFERENCE_MS = 200;     // 150 ms spec with 10 uF; C21 is 22 uF
constexpr uint32_t ADS_SETTLE_MS = 16;         // tSETTLE, first DRDY after START
constexpr uint32_t ADS_BASELINE_HOLDOFF_MS = 10000;  // no baseline until 10 s after PWDN

// Per-channel gain, in the order of the channel map in netlist section 5. CH7 is the
// true-bipolar gaze pair at gain 8; CH8 is powered down with its inputs tied to AVDD.
constexpr uint8_t ADS_CHANNEL_GAIN[ADS_CHANNELS] = {4, 4, 4, 4, 4, 4, 8, 1};

// ---------------------------------------------------------------------------- IMU
constexpr uint8_t LSM6DS3_ADDR = 0x6A;
constexpr uint8_t LSM6DS3_WHO_AM_I_VALUE = 0x6A;

// ---------------------------------------------------------------------------- e-ink
//
// 2.9 in 128 x 296 four-colour, JD7966x family, about 33 s a refresh. crown_test drives
// the same panel with the same driver, so these match its config.h.
constexpr uint32_t EPD_SPI_HZ = 4000000;
constexpr uint32_t EPD_MIN_FULL_MS = 800;    // finishing sooner means the panel ignored us
constexpr uint32_t EPD_MAX_FULL_MS = 45000;  // the driver gives up on BUSY after 50 s

// ---------------------------------------------------------------------------- reading
//
// The reading's own timings and thresholds are not here: they live in ../../config.yaml,
// the tuning the laptop pipeline was measured with, and reach the firmware through
// lib/crown_dsp/src/dsp_params.h, which tools/gen_dsp.py generates and the build checks. What is
// below belongs to this board rather than to the pipeline.

// The band-power montage, in ADS1299 channel order, and the names config.yaml knows them
// by. CH5 to CH7 are deliberately absent: the orbital-rim pair and the bipolar gaze
// channel see eye movement, not cortex, and a band power taken from them would move with
// the eyes rather than with the state being measured.
//
// CH3 (TP9) is absent as well, since 2026-12-11: the left mastoid electrode is the
// REFERENCE now, on J6 pin 3 in place of the ear clip, so CH3 has no electrode and "TP9
// minus reference" would be zero anyway. README.md, "The reference is the left mastoid".
//
// EEG_MONTAGE_N is how many of these are ACTUALLY FITTED with an electrode. It is not
// cosmetic: dsp::Window::overall_quality() averages the quality score across every channel
// in the montage, so a listed channel with nothing on it scores zero and drags the whole
// session below config.yaml's min_accepted_share. With four listed and one fitted the
// reading never starts, however good that one channel is.
//
// The full designed montage is the three in the comment under the mask. Set N to match
// what is on the head, and trim the two arrays to the same length.
constexpr uint8_t EEG_MONTAGE_N = 2;
constexpr uint8_t EEG_MONTAGE_ROWS[EEG_MONTAGE_N] = {0, 1};
constexpr const char *const EEG_MONTAGE_NAMES[EEG_MONTAGE_N] = {"AF7", "AF8"};

// The bias tap mask, built from the ROWS above and NOT from N. It used to be
// (1 << N) - 1, which silently assumes the fitted rows are 0..N-1 contiguous - so a
// perfectly reasonable montage of {0, 1, 4, 5} (two frontal plus the orbital pair)
// would have tapped rows 0-3 instead, two of which have nothing on them. Recursive
// rather than a loop so it stays constexpr under C++11.
constexpr uint8_t eeg_mask_from(uint8_t i) {
  return i >= EEG_MONTAGE_N
             ? (uint8_t)0u
             : (uint8_t)((1u << EEG_MONTAGE_ROWS[i]) | eeg_mask_from((uint8_t)(i + 1)));
}
constexpr uint8_t EEG_MONTAGE_MASK = eeg_mask_from(0);
// Full montage, restore when all three are fitted. Row 2 (CH3) is skipped on purpose, and
// the order matters: the double-blink seal in reading.cpp takes AF7, AF8, TP10. With N = 2
// (as now) the seal is off and every reading ends on its timer.
//   constexpr uint8_t EEG_MONTAGE_N = 3;
//   constexpr uint8_t EEG_MONTAGE_ROWS[EEG_MONTAGE_N] = {0, 1, 3};
//   constexpr const char *const EEG_MONTAGE_NAMES[EEG_MONTAGE_N] = {"AF7","AF8","TP10"};

// The ADS1299's own rail, where config.yaml carries the Muse's 1000 uV. Full scale is
// +/- 4.5 V / gain, so about +/- 1.125 V at gain 4 - a thousand times further out, which
// is why the saturation level is a parameter of the quality check and not a constant.
constexpr float ADS_SATURATION_UV = 4.5e6f / (float)ADS_CHANNEL_GAIN[0];

// AVDD - AVSS, the analog supply span the LM27762 makes (+2.5 and -2.5 about GND_EEG).
// The bias amplifier can only drive inside it, so it is what a BIASOUT reading is judged
// against, and `self` derives it from the CH1 MVDD tap rather than assuming it.
constexpr float ADS_ANALOG_SPAN_MV = 5000.0f;

// The series resistance in a lead-off loop: one 100k electrode leg, plus the six 100k
// reference legs in parallel (16.7k). Subtracted from a lead-off reading to leave the
// contact impedance, so a result at or below it means the nominal 6 nA is wrong rather
// than that the contact is negative. netlist section 5.
constexpr float ADS_LOFF_SERIES_OHMS = 116700.0f;

// How often the accelerometer is read while a reading runs. Movement is an RMS deviation
// over a stretch, so it needs samples spread through the stretch, not one at the end.
constexpr uint32_t IMU_SAMPLE_INTERVAL_MS = 50;  // 20 Hz

// The wings, each {right, left}. Every number here, where it comes from and how to trim it: README.md, "Wings:
// angles, limits and assembly". The model: hardware/cad/wings (its README "How it moves", "Checks";
// docs/servo-angles.md there; check.json "overshoot").
// DIRECTION: on each wing the swing and the fan turn opposite ways (seen from the spline end: swing clockwise folded
// -> in, fan counter-clockwise folded -> spread). Assumed: a bigger number turns an MG90S counter-clockwise from the
// spline end. CHECK ON THE BENCH BEFORE MESHING (README.md, "Wings: angles, limits and assembly"); a wrong one: swap
// its two numbers.
// Trim an end by editing its number; its hard limit moves with it.
//
// Swing: her 24T on her sector, 1:1, 157.5 deg folded to in, centred on 90 (whole degrees, 0.25 past each end).
constexpr int16_t WING_SWING_FOLDED_DEG[2] = {169, 11};
constexpr int16_t WING_SWING_IN_DEG[2] = {11, 169};
// Fan: her 16T on the rack, 85.94 deg for the 12 mm, centred on 90. FOLDED is travel 12 mm; FULL is travel 0, her
// full spread, which only a brass sleeve reaches. The stage target is WING_FAN_SPREAD_REACH_DEG from folded.
constexpr int16_t WING_FAN_FOLDED_DEG[2] = {47, 133};
constexpr int16_t WING_FAN_FULL_DEG[2] = {133, 47};
// How far the fan's spread stage turns from folded. 76 = the printed PETG sleeve, greased, worst case (the leading
// blade locks at 28.4 deg of its 33.6 at mu 0.17, 1.30 mm short of full travel). Brass sleeve, greased: 86.
constexpr int16_t WING_FAN_SPREAD_REACH_DEG = 76;
// Hard limits: how far past each end any command may go, in command degrees. actuators.cpp clamps every wing move.
constexpr int16_t WING_SWING_PAST_FOLDED_MAX_DEG = 3;  // the block nears the 24T: 2.79 mm at 3 deg past
constexpr int16_t WING_SWING_PAST_IN_MAX_DEG = 0;      // the in end is a stop: the teeth run out 7.5 deg past
constexpr int16_t WING_FAN_PAST_END_MAX_DEG = 0;       // the cam slot ends are hard stops, 1.0 deg past each end
// The pose the gears are meshed at, and that the console's `wings assemble` holds: every servo at its folded end.

static_assert(WING_FAN_SPREAD_REACH_DEG > 0 &&
                  WING_FAN_SPREAD_REACH_DEG <= (WING_FAN_FULL_DEG[0] > WING_FAN_FOLDED_DEG[0]
                                                    ? WING_FAN_FULL_DEG[0] - WING_FAN_FOLDED_DEG[0]
                                                    : WING_FAN_FOLDED_DEG[0] - WING_FAN_FULL_DEG[0]),
              "the fan's spread reach cannot pass its full travel");
static_assert(WING_FAN_SPREAD_REACH_DEG <= (WING_FAN_FULL_DEG[1] > WING_FAN_FOLDED_DEG[1]
                                                ? WING_FAN_FULL_DEG[1] - WING_FAN_FOLDED_DEG[1]
                                                : WING_FAN_FOLDED_DEG[1] - WING_FAN_FULL_DEG[1]),
              "the fan's spread reach cannot pass its full travel");

// The third eye: four DM-S0020 servos on the EYE_1..4 plugs. Every number here, where it comes from and how to change
// it: README.md, "The third eye as worn". It is mounted TURNED 90 DEG from the frame it was designed in (motors at
// the top): the design's pitch turns it left/right, its yaw up/down, and its "upper" / "lower" lids close from the wearer's RIGHT /
// LEFT. The gaze channel sees left/right only, so only `look` follows gaze; the lids stay open while it may.
// Every per-role array is in the order {look (left/right), tilt (up/down), right lid, left lid}; worn degrees count
// from the centre: look + = toward the wearer's right, tilt + = up, lid + = opens.
//
// Which plug each role is on, EYE_n (EYE_1..4 = J22 pins 7, 8, 10, 12). No document records it: a default, to be
// seen on the bench (README.md, "The third eye as worn", "Bench check"). A wrong one: swap the two numbers.
constexpr uint8_t EYE_ROLE_PLUG[4] = {1, 2, 3, 4};
// The command each horn was fitted at (eye HANDOFF section 8): eye centred, lids open. Trim one by editing it; its
// limits move with it.
constexpr int16_t EYE_CENTRE_DEG[4] = {90, 90, 90, 90};
// DIRECTION, per servo: +1 if a bigger number turns it the worn way (look right, tilt up, lid opens), -1 if the other.
// Reasoned from the geometry, NOT measured; the two lids run opposite ways. CHECK ON THE BENCH (README.md, "The
// third eye as worn", "Bench check"); a wrong one: flip its sign, and its limits mirror about its centre with it.
constexpr int8_t EYE_SIGN[4] = {+1, -1, +1, -1};
// Hard limits, in worn degrees from the centre. actuators.cpp clamps every eye move to them.
constexpr int16_t EYE_LOOK_MAX_DEG = 22;           // pitch 68..112 (HANDOFF 8); the oak build is checked clear to 25
constexpr int16_t EYE_TILT_MAX_DEG = 28;           // yaw 62..118 (HANDOFF 8); the rod's parts touch at 36
constexpr int16_t EYE_LID_SHUT_DEG = 42;           // closing: 42 of the 45-deg travel, so the lids do not squeeze
constexpr int16_t EYE_LID_PAST_OPEN_MAX_DEG = 3;   // opening past rest; the links meet the oak front at about 9 / 12
// The poses (README.md, "The third eye as worn", "Poses"). look(+-1) turns the eye EYE_LOOK_GAZE_DEG to either side.
constexpr int16_t EYE_LOOK_GAZE_DEG = 22;
// Each lid's opening whenever the eye may look sideways. 0 = rest, which already hides none of the iris out to 22 deg.
constexpr int16_t EYE_LID_GAZE_OPEN_DEG = 0;
// Where the reveal points the eye, worn degrees; 0 = centred. Its lids are at the gaze-open angle.
constexpr int16_t EYE_REVEAL_LOOK_DEG = 0;
// Tilt up this much at full left to cancel the yaw linkage's dip there (3 does it); 0 = up/down held centred.
constexpr int16_t EYE_LOOK_LEVEL_LEFT_DEG = 0;

// Compile-time checks that the eye numbers above are self-consistent: a bad edit fails the build
// instead of moving a servo past its stop.
constexpr bool eye_plugs_ok(uint8_t i = 0, uint8_t seen = 0) {
  return i >= 4 ? seen == 0x1E
                : (EYE_ROLE_PLUG[i] >= 1 && EYE_ROLE_PLUG[i] <= 4 && !(seen & (1u << EYE_ROLE_PLUG[i])) &&
                   eye_plugs_ok((uint8_t)(i + 1), (uint8_t)(seen | (1u << EYE_ROLE_PLUG[i]))));
}
static_assert(eye_plugs_ok(), "EYE_ROLE_PLUG must put the four roles on EYE_1..4, one each");
static_assert((EYE_SIGN[0] == 1 || EYE_SIGN[0] == -1) && (EYE_SIGN[1] == 1 || EYE_SIGN[1] == -1) &&
                  (EYE_SIGN[2] == 1 || EYE_SIGN[2] == -1) && (EYE_SIGN[3] == 1 || EYE_SIGN[3] == -1),
              "each EYE_SIGN is +1 or -1");
static_assert(EYE_LOOK_GAZE_DEG > 0 && EYE_LOOK_GAZE_DEG <= EYE_LOOK_MAX_DEG, "the gaze range stays inside the limits");
static_assert(EYE_REVEAL_LOOK_DEG >= -EYE_LOOK_GAZE_DEG && EYE_REVEAL_LOOK_DEG <= EYE_LOOK_GAZE_DEG,
              "the reveal looks inside the gaze range");
static_assert(EYE_LID_GAZE_OPEN_DEG >= -EYE_LID_SHUT_DEG && EYE_LID_GAZE_OPEN_DEG <= EYE_LID_PAST_OPEN_MAX_DEG,
              "the gaze-open lids are inside the lid limits");
static_assert(EYE_LOOK_LEVEL_LEFT_DEG >= 0 && EYE_LOOK_LEVEL_LEFT_DEG <= EYE_TILT_MAX_DEG,
              "the levelling tilt is inside the tilt limits");
static_assert(EYE_CENTRE_DEG[0] - EYE_LOOK_MAX_DEG >= 0 && EYE_CENTRE_DEG[0] + EYE_LOOK_MAX_DEG <= 180 &&
                  EYE_CENTRE_DEG[1] - EYE_TILT_MAX_DEG >= 0 && EYE_CENTRE_DEG[1] + EYE_TILT_MAX_DEG <= 180 &&
                  EYE_CENTRE_DEG[2] - EYE_LID_SHUT_DEG >= 0 && EYE_CENTRE_DEG[2] + EYE_LID_SHUT_DEG <= 180 &&
                  EYE_CENTRE_DEG[3] - EYE_LID_SHUT_DEG >= 0 && EYE_CENTRE_DEG[3] + EYE_LID_SHUT_DEG <= 180,
              "every eye limit is a command the servo can take, either sign");

// How long the stones stay lit and the wings stay open after the card is up. The card
// itself needs no power to stay on the panel, so this is only the lights and the pose -
// and, with REVEAL_CLAIM_AFTER_CARD, how long the card has the panel to itself.
constexpr uint32_t REVEAL_DWELL_MS = 20000;  // BENCH

// Whether the reveal ends by replacing the card with what the reading actually measured.
//
// The card and the claim cannot share a frame: a 128 x 296 card fills a 128 x 296 panel.
// So the reveal shows the card for REVEAL_DWELL_MS, closes the mechanism, and then puts
// the claim up - which costs a second full refresh, about 33 s, and leaves the claim as
// the resting screen rather than the card. The claim names the card at the top, so the
// name is not lost. Without this the crown build shows a card and says nothing about where
// it came from: there is no console on that build to ask. graphics/cards/STYLE.md, 'The reveal's
// two screens'.
constexpr bool REVEAL_CLAIM_AFTER_CARD = true;

// The crown build (no console) starts readings by itself: main.cpp's state machine leaves
// IDLE on its own once this long has passed since the last reading ended.
//   - after a failed attempt (nobody wearing it, poor contact): try again soon.
//   - after a card: rest, so the claim screen can be read and the crown passed on.
constexpr uint32_t READING_RETRY_MS = 5000;   // BENCH
constexpr uint32_t READING_REST_MS = 60000;   // BENCH
