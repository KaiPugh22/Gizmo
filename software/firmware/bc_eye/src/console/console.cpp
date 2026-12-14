// The bench console (debug build only - see console.h for why it exists and how the two builds differ).
//
// HOW A LINE IS HANDLED. console_tick() runs every loop pass. read_port() collects characters from
// USB until a newline, then handle_line() splits off the first word and calls the matching cmd_*()
// function with the rest of the line as its argument. Each command prints its result with LOG().
// The rules commands must obey are not restated here: each one asks power.cpp, actuators.cpp or
// crown_state.h and is refused if the answer is no - the same path the reading takes.
//
// THE COMMANDS, by part of the crown (type `?` on the board for the full list):
//   supply / power   v, cal, act, oe, reboot, dfu, ver, id     cmd_supply, cmd_cal, cmd_dfu
//   EEG front end    reg, self, stream, noise, spec, raw,      cmd_registers, cmd_self_test, cmd_stream,
//                    loff, bias                                cmd_noise, cmd_spectrum, cmd_raw,
//                                                              cmd_lead_off, cmd_bias
//   IMU              imu                                       cmd_imu
//   servos           wing, wings, eye, jog, sweep,             cmd_move, cmd_wings, cmd_eye, cmd_jog,
//                    eye assemble                              cmd_sweep, start_sweep / sweep_tick
//   stones           stone                                     cmd_stone
//   panel            card, epd probe, epd swap                 cmd_card, cmd_epd_probe, cmd_epd_swap
//   cards            deal, why card|claim                      cmd_deal, cmd_why(arg)
//   the reading      read, seal, stop, status, why, blinks     request_reading_start/stop (main.cpp),
//                                                              cmd_status, cmd_why(), cmd_blinks
//
// Bench equipment only: nothing in this file runs on the worn crown.

#include "console/console.h"

#if BRINGUP_CONSOLE

#include <Arduino.h>

#include <crown_dsp.h>

#include "mechanism/actuators.h"
#include "board_pins.h"
#include "sensors/eeg.h"
#include "sensors/imu.h"
#include "config.h"
#include "display/card_display.h"
#include "power/power.h"
#include "reading/reading.h"

namespace {

char g_card_label[64] = "BC-EYE";
// ================================================================ help, and the bring-up card

// The bring-up card: what is on the board and what answered. Not the deck - that is
// display/card_display.h, drawn from a few hundred packed primitives rather than stored as
// images. Only `card` calls this.
void draw_bringup_card() {
  Adafruit_GFX &gfx = epd_gfx();
  gfx.fillScreen(GxEPD_WHITE);
  gfx.setTextColor(GxEPD_BLACK);
  gfx.drawRect(0, 0, (int16_t)epd_width(), (int16_t)epd_height(), GxEPD_BLACK);

  gfx.setCursor(8, 14);
  gfx.print(g_card_label);
  gfx.setCursor(8, 30);
  gfx.printf("ADS1299 %s  IMU %s  PCA9685 %s", g_found.ads ? "ok" : "--",
             g_found.imu ? "ok" : "--", g_found.pca9685 ? "ok" : "--");
  gfx.setCursor(8, 44);
  gfx.printf("V5 %lu mV  state %s", (unsigned long)power_v5_mv(), state_name(g_state));
  gfx.setCursor(8, 58);
  gfx.print("tarot crown - states, not thoughts");

  // The four suits, in the stones' channel order, as a colour check.
  gfx.fillRect(8, 74, 40, 24, GxEPD_RED);
  gfx.fillRect(56, 74, 40, 24, GxEPD_YELLOW);
  gfx.fillRect(104, 74, 40, 24, GxEPD_BLACK);
}

char g_line[96];
uint8_t g_line_len = 0;

// Split into blocks under the old printf buffer's limit as well as switched to LOG_TEXT,
// so neither path can truncate it again.
// Per-channel labels, matching the channel map in netlist section 5.
const char *const ADS_NAME[ADS_CHANNELS] = {"AF7",   "AF8",   "TP9",  "TP10",
                                            "LOR_L", "LOR_R", "GAZE", "CH8"};

// Purpose: print every command.  Inputs: none.  Outputs: the help text.
void print_help() {
  LOG_TEXT(
      "\ncommands\n"
      "  v                 V5 in mV, and the supply state\n"
      "  cal <mv>          suggest VBUS_SENSE_CAL_PPT against a measured V5\n"
      "  reboot            restart the board\n"
      "  dfu               restart into the UF2 bootloader, for tools/flash.py\n"
      "  jog <servo> <deg> hold ONE servo at a raw angle, unclamped (bench); jog off | jog list\n"
      "  ver               build date and time of what is running\n"
      "  id                ADS1299 ID and IMU WHO_AM_I\n"
      "  reg               dump the ADS1299 registers\n"
      "  self              ADS1299 rail check and test signal\n"
      "  stream <s>        per-channel RMS in uV for <s> seconds\n"
      "  noise [gain]      floor with the inputs shorted inside the part (default 24)\n"
      "  spec [ch] [secs]  DC vs mains vs broadband on one channel (default CH1, 4 s)\n"
      "  raw <secs> [ch]   every sample as CSV; ch 0 = all eight channels\n"
      "  bias [hex|auto|bounce]  tap set (hex pins it), hand back, or cycle PD_BIAS\n"
      "  loff              lead-off step: amplitudes with 6 nA at 31.2 Hz\n");
  LOG_TEXT(
      "  imu               accelerometer, in g\n"
      "  act on|off        ACT_EN\n"
      "  oe on|off         PCA9685 outputs (off = the hard kill)\n"
      "  wing <rs> <ls> [<rf> <lf>]  move the wings, degrees: right/left swing, then right/left fan\n"
      "  wings in|spread|fold|out    one wing stage, in the safe order (in, spread; fold, out)\n"
      "  wings rest        fans fold, then swing out (left first), then limp\n"
      "  wings assemble    the same, then HOLD all four powered at the folded ends\n"
      "                    for fitting horns and gears; `wings release` lets go\n"
      "  wings limits      each wing servo's ends, spread target and hard limits\n"
      "  sweep wings|eye|all|off  servos end to end for ever, to watch a mechanism\n"
      "  eye assemble      sweep the eye once, then hold it at the rest pose for fitting horns\n"
      "  eye <a> [<b> <c> <d>]  raw eye angles in plug order EYE_1..4, clamped to the limits\n"
      "  eye look <-1..1>  look to the wearer's left (-1) .. right (+1); up/down centred, lids open\n"
      "  eye centre        look ahead, up/down centred, lids open (the boot pose)\n"
      "  eye open|shut     both lids only: open (gaze-open) or shut\n"
      "  eye roles         which plug does what as worn, each sign, the limits and the poses\n"
      "  stone <1-4> on|off\n"
      "  card [text]       full e-ink refresh, tens of seconds\n"
      "  epd probe [swap]  is a panel there? BUSY, a reset pulse and its ID registers; draws nothing.\n"
      "                    swap = clock and data exchanged, for a crossed cable\n"
      "  epd swap on|off   every later refresh with clock and data exchanged (until a reboot)\n"
      "  deal [spec]       a card from the deck: \"deal 16\", \"deal cups 7\",\n"
      "                    \"deal swords king\"; \"deal mono\" / \"deal colour\"\n"
      "  why [card]        the last reading's claim on the panel, or its card\n");
  LOG_TEXT(
      "\nthe reading\n"
      "  read              run a whole session: contact, baseline, reading, card\n"
      "  seal              close the reading early by hand; a double blink does it too\n"
      "  stop              abort it and bring everything down in order\n"
      "  status            where the session is, and the last window\n"
      "  why               the card, what was measured, and the baseline\n"
      "  blinks            blink rate, the noise it is judged against, and what it rejected\n"
      "  ?                 this\n\n");
}

// ===================================================================== supply and power

// Purpose: `v` - the supply's state.  Inputs: none.
// Outputs: prints V5, ACT_EN, OE, the fault latch, and the lowest V5 since the last `v`.
void cmd_supply() {
  LOG("V5 %lu mV | ACT_EN %s | OE %s | allowed %s | idle cutout %s | fault %s",
      (unsigned long)power_v5_mv_filtered(), power_actuators_enabled() ? "high" : "low",
      actuators_outputs_enabled() ? "on" : "off",
      power_actuators_allowed() ? "yes" : "no",
      power_idle_cutout_latched() ? "latched" : "clear",
      power_fault_name(power_fault()));
  const uint32_t dip = power_v5_min_mv_and_clear();
  if (dip) {
    LOG("v: lowest V5 since the last `v` was %lu mV", (unsigned long)dip);
  }
}

// Purpose: `cal <mV>` - calibrate the V5 divider against a meter.  Inputs: the V5 you measured, in mV.
// Outputs: prints the VBUS_SENSE_CAL_PPT value to put in config.h. Changes nothing itself.
void cmd_cal(const char *arg) {
  const long measured = atol(arg);
  if (measured < 3000 || measured > 6000) {
    LOG("cal: give the measured V5 in mV, e.g. `cal 5000`");
    return;
  }
  // Read uncorrected, then say what the constant should be.
  const uint32_t reported = power_v5_mv_filtered();
  if (reported == 0) {
    LOG("cal: reading zero - check the divider");
    return;
  }
  const long suggested = (measured * (long)VBUS_SENSE_CAL_PPT) / (long)reported;
  LOG("cal: reads %lu mV, you measured %ld mV -> set VBUS_SENSE_CAL_PPT = %ld",
      (unsigned long)reported, measured, suggested);
}

// ======================================================================== the EEG front end

// Purpose: `reg` - dump the ADS1299's registers 0x00-0x17.  Inputs: none.  Outputs: one line each.
void cmd_registers() {
  for (uint8_t reg = 0; reg <= 0x17; reg++) {
    LOG_RAW("  0x%02X = 0x%02X\n", reg, ads_read_register(reg));
  }
}

// Purpose: `self` - the ADS1299's own supply and test-signal checks.  Inputs: none.
// Outputs: prints the measured rails with PASS / OUT OF BAND, and the test-signal result.
void cmd_self_test() {
  float ch1_mv = 0, ch3_mv = 0;
  AdsResult result = ads_self_test_rails(&ch1_mv, &ch3_mv);
  if (result != ADS_OK) {
    LOG("self: rail check failed: %s", ads_result_name(result));
    return;
  }
  // SBAS499C 9.3.1.1.4: with MUX 011, channels 1/2/5/6/7/8 read half the analog supply
  // span and channels 3/4 read DVDD/4. So this is a quantitative rail check, not a
  // pass/fail: CH1 x 2 is the analog span, CH3 x 4 is DVDD. An earlier comment here wanted
  // "about 0" on CH1, which is why a correct 2499 mV was recorded as an anomaly for weeks.
  const float analog_v = ch1_mv * 2.0f / 1000.0f;
  const float dvdd_v = ch3_mv * 4.0f / 1000.0f;
  LOG("self: analog span %.3f V (CH1 %.1f mV x2), DVDD %.3f V (CH3 %.1f mV x4)", analog_v,
      ch1_mv, dvdd_v, ch3_mv);
  LOG("self: rails %s - want 5.00 V across AVDD-AVSS and 3.30 V on DVDD",
      (analog_v > 4.75f && analog_v < 5.25f && dvdd_v > 3.14f && dvdd_v < 3.47f)
          ? "PASS"
          : "OUT OF BAND");

  result = ads_self_test_signal();
  LOG("self: test signal %s (expect +/-1.875 mV at 0.98 Hz on a stream)",
      ads_result_name(result));
}

// Purpose: `stream [secs]` - stream the live channels and print each one's RMS per second.
// Inputs: seconds (default 5).  Outputs: one line per second. Refused while the actuators are on.
void cmd_stream(const char *arg) {
  const long seconds = arg[0] ? atol(arg) : 5;
  if (!g_found.ads) {
    LOG("stream: no ADS1299");
    return;
  }
  if (state_is_measuring(g_state) && power_actuators_enabled()) {
    LOG("stream: ACT_EN is high in a measuring state - refusing");
    return;
  }
  // `stream 5 test` holds the internal square wave on for the run. Without it the MUX is
  // whatever the table says, which on an unwired J6 means floating inputs and railed PGAs.
  const bool use_test = strstr(arg, "test") != nullptr;
  if (use_test) {
    const AdsResult routed = ads_test_signal_route(true);
    if (routed != ADS_OK) {
      LOG("stream: could not route the test signal: %s", ads_result_name(routed));
      return;
    }
    LOG("stream: test signal routed - every live channel should read about 1875 uV RMS");
  }
  if (ads_start_stream() != ADS_OK) {
    LOG("stream: no DRDY");
    if (use_test) ads_test_signal_route(false);
    return;
  }
  if (!ads_settled_for_baseline()) {
    LOG("stream: note - less than %lu s since PWDN rose, so this is not baseline-grade",
        (unsigned long)(ADS_BASELINE_HOLDOFF_MS / 1000));
  }

  double sumsq[ADS_CHANNELS] = {0};
  double sum[ADS_CHANNELS] = {0};
  uint32_t taken = 0;
  const uint32_t until = millis() + (uint32_t)(seconds * 1000);
  while (millis() < until) {
    AdsFrame frame;
    if (ads_read_frame(&frame)) {
      for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
        const float uv = ads_to_microvolts(frame.ch[ch], ch);
        sumsq[ch] += (double)uv * uv;
        sum[ch] += uv;
      }
      taken++;
    }
    power_tick(g_state, false);
    // loop() does not turn while this blocks, and ads_bias_supervise() does nothing
    // unless a stream is running - so without this call the two conditions are mutually
    // exclusive and the supervisor never runs during the only console command that
    // streams. Rate-limited to 1 Hz inside the driver, so calling it per frame is cheap.
    //
    // Deliberately NOT done in the lead-off loop below: injection drives the inputs on
    // purpose, so a railed channel there is not a fault, and dropping it would corrupt
    // the measurement and the bias set at the same time.
    ads_bias_supervise();
  }
  ads_stop_stream();
  if (use_test) {
    const AdsResult restored = ads_test_signal_route(false);
    if (restored != ADS_OK) {
      LOG("stream: TEST SIGNAL NOT REMOVED (%s) - reset before trusting a reading",
          ads_result_name(restored));
    }
  }

  if (taken == 0) {
    LOG("stream: no frames");
    return;
  }
  LOG_RAW("  %lu frames, %lu bad status, %lu missed\n", (unsigned long)taken,
          (unsigned long)ads_bad_status_count(), (unsigned long)ads_missed_count());
  // RMS is plain, DC included, because tools/watch.py reads it and an open pin is only
  // obvious with its offset left in. `ac` is the same figure with the mean removed, which
  // is the one to compare against a noise floor: a steady offset is not noise.
  for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
    const double mean = sum[ch] / taken;
    const double var = sumsq[ch] / taken - mean * mean;
    LOG_RAW("  CH%u %-6s gain %u  RMS %8.1f uV  ac %9.3f uV  offset %9.1f uV\n", ch + 1,
            ADS_NAME[ch], ADS_CHANNEL_GAIN[ch], sqrt(sumsq[ch] / taken),
            sqrt(var > 0.0 ? var : 0.0), mean);
  }
}

// `noise` is the floor with nothing outside the part able to reach the amplifier: every
// live channel's inputs shorted inside the ADS1299 itself. Not the same test as shorting
// the leads at the electrode end, which is what was measured on 2026-12-01 and recorded as
// a noise floor - that one includes the connector, both 100k legs, the caps, the clamps and
// whatever the leads pick up. This one excludes all of it.
//
// Default gain 24: the datasheet's own noise condition, and the gain OpenBCI and Cerelog
// are quoted at, so the number is comparable to theirs. `noise 4` measures the montage's
// own gain instead. Mean-removed, because the DC offset of a shorted input is not noise.
// hardware/electronics/external-designs-review.md, "Noise floor on the real supply".
// Inputs: `noise [gain]` (default 24).  Outputs: each live channel's shorted-input noise, in uV RMS.
void cmd_noise(const char *arg) {
  if (!g_found.ads) {
    LOG("noise: no ADS1299");
    return;
  }
  const long gain = arg[0] ? atol(arg) : 24;
  const AdsResult routed = ads_short_inputs_route(true, (uint8_t)gain);
  if (routed != ADS_OK) {
    LOG("noise: %s", ads_result_name(routed));
    return;
  }
  if (ads_start_stream() != ADS_OK) {
    LOG("noise: no DRDY");
    ads_short_inputs_route(false, 0);
    return;
  }
  // The PGA has just changed gain. Throw the settling away rather than call it noise.
  const uint32_t settle_until = millis() + 300;
  while (millis() < settle_until) {
    AdsFrame drop;
    ads_read_frame(&drop);
  }

  double sum[ADS_CHANNELS] = {0};
  double sumsq[ADS_CHANNELS] = {0};
  float lo[ADS_CHANNELS];
  float hi[ADS_CHANNELS];
  for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
    lo[ch] = 1e30f;
    hi[ch] = -1e30f;
  }
  uint32_t n = 0;
  const uint32_t until = millis() + 5000;
  while (millis() < until) {
    AdsFrame frame;
    if (ads_read_frame(&frame)) {
      for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
        const float uv = ads_to_microvolts_at(frame.ch[ch], (uint8_t)gain);
        sum[ch] += uv;
        sumsq[ch] += (double)uv * uv;
        if (uv < lo[ch]) lo[ch] = uv;
        if (uv > hi[ch]) hi[ch] = uv;
      }
      n++;
    }
    power_tick(g_state, false);
    // Deliberately no ads_bias_supervise() here: see ads_short_inputs_route().
  }
  ads_stop_stream();
  const AdsResult restored = ads_short_inputs_route(false, 0);
  if (restored != ADS_OK) {
    LOG("noise: TABLE NOT RESTORED (%s) - reset before trusting a reading",
        ads_result_name(restored));
  }
  if (n == 0) {
    LOG("noise: no frames");
    return;
  }

  LOG_RAW("  %lu frames, inputs shorted inside the part, gain %ld\n", (unsigned long)n,
          gain);
  for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
    const double mean = sum[ch] / n;
    const double var = sumsq[ch] / n - mean * mean;
    LOG_RAW("  CH%u %-6s RMS %8.3f uV   pp %8.3f uV   offset %9.1f uV\n", ch + 1,
            ADS_NAME[ch], sqrt(var > 0.0 ? var : 0.0), (double)(hi[ch] - lo[ch]), mean);
  }
  if (gain == 24) {
    // The old wording here claimed anything above the floor "is the part or its supply,
    // never the leads or the electrodes". That is wrong and it cost an evening on
    // 2026-12-03: with electrodes on a head this read 12.5 uV RMS, and with the same
    // board two minutes later, leads off, it read 0.136 uV. The MUX short disconnects
    // the pins, but body-coupled mains still reaches the measurement. Only trust this
    // test with the leads OFF.
    LOG_TEXT("  want 0.09 to 0.14 uV RMS - the datasheet floor, which OpenBCI and Cerelog\n"
             "  both reach. VALID ONLY WITH THE LEADS UNPLUGGED: the MUX short lifts the\n"
             "  pins, but a body on the electrodes still couples mains in and can read\n"
             "  100x the floor. Leads off, a high figure is the part or its supply.\n");
  }
}

// How many seconds `spec` will buffer. One channel at a time: eight channels of 250 Hz
// floats would be 40 kB and this build is already at 83% of RAM.
constexpr long SPEC_MAX_SECONDS = 8;
static float g_spec_buf[SPEC_MAX_SECONDS * ADS_SAMPLE_RATE_HZ];

// `spec [ch] [secs]` - where a channel's amplitude actually lives. A plain RMS cannot tell
// a DC offset from mains from real broadband noise, and all three look identical in the
// `stream` column. This separates them: the offset, the mean-removed RMS, and then the
// mains band against 1 to 45 Hz.
//
// Uses dsp::welch_psd, the same Hann window, overlap and scaling as the laptop pipeline in
// software/crown/processing/bands.py, so the numbers are comparable to what that produces.
// Inputs: channel (1-8) and seconds.  Outputs: offset, RMS, and mains vs 1-45 Hz power, printed.
void cmd_spectrum(const char *arg) {
  if (!g_found.ads) {
    LOG("spec: no ADS1299");
    return;
  }
  long ch = 1;
  long secs = 4;
  if (arg[0]) {
    ch = atol(arg);
    const char *space = strchr(arg, ' ');
    if (space != nullptr) {
      secs = atol(space + 1);
    }
  }
  if (ch < 1 || ch > (long)ADS_CHANNELS) {
    LOG("spec: channel 1 to %u", ADS_CHANNELS);
    return;
  }
  if (secs < 2) secs = 2;
  if (secs > SPEC_MAX_SECONDS) secs = SPEC_MAX_SECONDS;
  const uint8_t index = (uint8_t)(ch - 1);
  const uint32_t want = (uint32_t)secs * ADS_SAMPLE_RATE_HZ;

  if (ads_start_stream() != ADS_OK) {
    LOG("spec: no DRDY");
    return;
  }
  uint32_t n = 0;
  double sum = 0.0;
  const uint32_t deadline = millis() + (uint32_t)(secs * 1000) + 2000;
  while (n < want && millis() < deadline) {
    AdsFrame frame;
    if (ads_read_frame(&frame)) {
      const float uv = ads_to_microvolts(frame.ch[index], index);
      g_spec_buf[n++] = uv;
      sum += uv;
    }
    power_tick(g_state, false);
    ads_bias_supervise();  // a real montage on real inputs: supervise as normal
  }
  ads_stop_stream();
  if (n < 128) {
    LOG("spec: only %lu samples, need 128", (unsigned long)n);
    return;
  }

  const float mean = (float)(sum / (double)n);
  double sumsq = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    const double d = (double)g_spec_buf[i] - (double)mean;
    sumsq += d * d;
  }
  const float ac_rms = sqrtf((float)(sumsq / (double)n));

  static dsp::Spectrum psd;
  if (!dsp::welch_psd(g_spec_buf, n, (float)ADS_SAMPLE_RATE_HZ, psd)) {
    LOG("spec: welch_psd refused %lu samples", (unsigned long)n);
    return;
  }
  const float bin_hz = psd.sample_rate / (float)psd.nperseg;
  const float line = dsp::integrate_band(psd, DSP_NOTCH_HZ - 4.0f, DSP_NOTCH_HZ + 4.0f);
  const float band = dsp::integrate_band(psd, 1.0f, 45.0f);
  const float total = line + band;

  LOG_RAW("  CH%ld %s, %lu samples, %u bins of %.2f Hz\n", ch, ADS_NAME[index],
          (unsigned long)n, psd.bins, (double)bin_hz);
  LOG_RAW("  DC offset    %10.1f uV   not noise - the ADC's own offset lives here\n",
          (double)mean);
  LOG_RAW("  AC RMS       %10.3f uV   mean removed: THIS is what a noise floor compares to\n",
          (double)ac_rms);
  LOG_RAW("  %.0f +/- 4 Hz   %10.3f uV   %5.1f %% of AC power - mains, and the notch takes it\n",
          (double)DSP_NOTCH_HZ, (double)sqrtf(line > 0.0f ? line : 0.0f),
          total > 0.0f ? (double)(100.0f * line / total) : 0.0);
  LOG_RAW("  1 to 45 Hz   %10.3f uV   %5.1f %% of AC power - the band the reading uses\n",
          (double)sqrtf(band > 0.0f ? band : 0.0f),
          total > 0.0f ? (double)(100.0f * band / total) : 0.0);
}

// `raw <secs> [ch]` - every sample of one channel as CSV on stdout, for a host that wants
// the waveform rather than a summary. `stream` gives an RMS over seconds, which smears a
// blink (one slow 300 ms deflection) into the noise floor; this gives the host enough to do
// blink-locked averaging instead, where N blinks aligned on their onsets improve the signal
// to noise by sqrt(N).
//
// Prints the board's own t_us per sample so the host can recover exact inter-sample spacing
// regardless of USB scheduling jitter, and the raw count rather than microvolts so the
// formatting stays cheap enough not to cost frames. The trailer reports missed frames: a
// non-zero count means this printing could not keep up and the series has gaps.
// Inputs: seconds, and a channel.  Outputs: CSV `t_us,count` lines, then a missed-frame trailer.
void cmd_raw(const char *arg) {
  if (!g_found.ads) {
    LOG("raw: no ADS1299");
    return;
  }
  long secs = 10;
  long ch = 1;
  if (arg[0]) {
    secs = atol(arg);
    const char *space = strchr(arg, ' ');
    if (space != nullptr) {
      ch = atol(space + 1);
    }
  }
  if (secs < 1) secs = 1;
  if (secs > 120) secs = 120;
  if (ch < 0 || ch > (long)ADS_CHANNELS) {
    LOG("raw: channel 1 to %u, or 0 for every channel", ADS_CHANNELS);
    return;
  }
  // Channel 0 dumps all eight. A derived montage - CH2 minus CH4 for a vertical pair, say -
  // needs both channels from the SAME conversion, which separate runs cannot give. One
  // all-channel recording also lets any montage be re-derived later without re-recording.
  const bool all = (ch == 0);
  const uint8_t index = all ? 0 : (uint8_t)(ch - 1);

  if (ads_start_stream() != ADS_OK) {
    LOG("raw: no DRDY");
    return;
  }
  // The host keys on these two lines, so they are fixed text: do not reword them without
  // updating tools/blink_capture.py.
  LOG_RAW("raw begin ch=%ld gain=%u rate=%u uv_per_count=%.6f\n", ch,
          ADS_CHANNEL_GAIN[index], (unsigned)ADS_SAMPLE_RATE_HZ,
          (double)ads_to_microvolts(1, index));
  if (all) {
    // Per-channel scale, because the gains differ: CH7 runs at 8 and CH8 at 1.
    LOG_RAW("raw scale");
    for (uint8_t c = 0; c < ADS_CHANNELS; c++) {
      LOG_RAW(" %.6f", (double)ads_to_microvolts(1, c));
    }
    LOG_RAW("\n");
  }
  uint32_t n = 0;
  uint32_t skipped = 0;
  // NO IMU IN THIS STREAM. Interleaving "imu ax ay az" at 2 Hz for head-tilt was tried
  // on 2026-12-04 and corrupted the sample stream: lines merged, producing a parsed
  // CH7 of 3.4e12 uV, and a lost newline on the scale line gave "0.134110imu". Adding
  // a second writer to a 17 kB/s stream that is already managing its own backpressure
  // through Serial.availableForWrite() is not safe for a feature nothing depends on.
  // If head tilt is wanted, give it its own command and read it between captures.
  const uint32_t until = millis() + (uint32_t)(secs * 1000);
  while (millis() < until) {
    // A host that stops reading - Ctrl-C, a crashed script, an unplugged cable - leaves
    // the CDC TX buffer full, and Serial's write then blocks for a drain that never comes.
    // That hangs loop() for ever while the USB interrupt keeps the port enumerated, so the
    // board looks present and answers nothing until it is physically reset. Observed
    // 2026-12-02. Never block on the host: give up the line, or the whole command.
    if (!Serial) {
      LOG_RAW("raw end n=%lu host-gone\n", (unsigned long)n);
      ads_stop_stream();
      return;
    }
    AdsFrame frame;
    if (ads_read_frame(&frame)) {
      if (Serial.availableForWrite() >= (all ? 96 : 32)) {
        if (all) {
          LOG_RAW("%lu", (unsigned long)frame.t_us);
          for (uint8_t c = 0; c < ADS_CHANNELS; c++) {
            LOG_RAW(",%ld", (long)frame.ch[c]);
          }
          LOG_RAW("\n");
        } else {
          LOG_RAW("%lu,%ld\n", (unsigned long)frame.t_us, (long)frame.ch[index]);
        }
        n++;
      } else {
        skipped++;  // host is behind; drop the line rather than stall the board
      }
    }
    power_tick(g_state, false);
    ads_bias_supervise();  // pinned during a labelled capture, so this is a no-op then
  }
  ads_stop_stream();
  LOG_RAW("raw end n=%lu skipped=%lu missed=%lu bad=%lu\n", (unsigned long)n,
          (unsigned long)skipped, (unsigned long)ads_missed_count(),
          (unsigned long)ads_bad_status_count());
}

// `bias` shows the tap set, `bias <hex>` replaces it, `bias bounce` cycles PD_BIAS. The
// right set depends on which electrodes are actually worn, not on the board, which is why
// this is a command and not only a table constant. See README.md, "The bias supervisor".
// Inputs: nothing, a hex channel mask, or `bounce`.  Outputs: the bias tap set, printed or changed.
void cmd_bias(const char *arg) {
  if (!g_found.ads) {
    LOG("bias: no ADS1299");
    return;
  }
  if (strstr(arg, "bounce")) {
    ads_bias_recover();
    return;
  }
  if (strstr(arg, "auto")) {
    ads_bias_auto();
  } else if (arg && arg[0]) {
    const uint8_t want = (uint8_t)strtoul(arg, nullptr, 16);
    if (!ads_bias_set_mask(want)) {
      return;
    }
  }
  const uint8_t mask = ads_bias_mask();
  char which[40] = {0};
  uint8_t n = 0;
  for (uint8_t ch = 0; ch < ADS_CHANNELS; ch++) {
    if (mask & (1u << ch)) {
      snprintf(which + strlen(which), sizeof(which) - strlen(which), "%sCH%u",
               n++ ? " " : "", ch + 1);
    }
  }
  LOG("bias: BIAS_SENSP/N 0x%02X (%s), %u channel%s in the loop - %s", mask,
      n ? which : "none", n, n == 1 ? "" : "s",
      ads_bias_pinned() ? "PINNED, the supervisor will not change it" : "supervised");

  // The board straps BIASIN to BIASOUT so the ADC can read the bias drive itself
  // (netlist section 5). Near mid-supply = the amplifier is in control; near a rail = it
  // is not, and every channel referenced through it is meaningless.
  float drive_mv = 0;
  const AdsResult got = ads_read_bias_drive(&drive_mv);
  if (got != ADS_OK) {
    LOG("bias: could not read the drive: %s", ads_result_name(got));
    return;
  }
  // Judged against the amplifier's ACTUAL swing, +/-span/2, not the whole span. The first
  // version compared to the full span, so -650 mV - a quarter of the way to the rail, with
  // an electrode shorted - was reported as IN CONTROL. Bands from the bench, 2026-12-02:
  // three electrodes properly on skin gave +42 mV and a clamped phantom -0.1 mV, a poor or
  // bridged electrode -443 to -673 mV, and nothing on skin at all -2492 mV.
  const float half = ADS_ANALOG_SPAN_MV / 2.0f;
  const float frac = fabsf(drive_mv) / half;
  const char *verdict = "IN CONTROL";
  if (frac > 0.80f) {
    verdict = "AT A RAIL - the loop is not controlling the common mode";
  } else if (frac > 0.40f) {
    verdict = "working hard - a lifted electrode or a lot of pickup";
  } else if (frac > 0.05f) {
    verdict = "POOR CONTACT - driving hard to hold the common mode";
  }
  LOG("bias: BIASOUT %+.1f mV, %.0f %% of its +/-%.0f mV swing - %s", drive_mv,
      (double)(frac * 100.0f), half, verdict);
}

// Purpose: `loff` - electrode contact (impedance) check by lead-off current injection.
// Inputs: none.  Outputs: a verdict per electrode. Refused while the actuators are on.
void cmd_lead_off() {
  if (power_actuators_enabled()) {
    LOG("loff: actuators are on - the impedance step runs with them off");
    return;
  }

  // Two steps, per hardware/electronics/external-designs-review.md "Lead-off and bias management":
  // the scalp and rim electrodes together, then the reference electrode alone (the left
  // mastoid since 2026-12-11; CH3 has no electrode and reads open in step 1). SBAS499C
  // 9.3.2.5 is explicit that a referential montage uses one source with the reference
  // electrode.
  struct Step { const char *what; uint8_t sensp; uint8_t sensn; };
  const Step steps[2] = {{"electrodes, CH1-CH6 (CH3 has none: its electrode is the reference)",
                          0x3F, 0x00},
                         {"reference alone, the left mastoid", 0x00, 0x01}};

  LOG("loff: 6 nA at 31.2 Hz, two steps. Figures are peak-to-peak with the mean removed;");
  LOG("loff: C89-C95 cap the reading near 5 M at 31.2 Hz, so anything at or above that is");
  LOG("loff: only 'open', and a RAILED channel carries no impedance information at all.");

  for (uint8_t step = 0; step < 2; step++) {
    if (ads_lead_off_begin_custom(steps[step].sensp, steps[step].sensn) != ADS_OK) {
      return;
    }
    if (ads_start_stream() != ADS_OK) {
      LOG("loff: no DRDY");
      ads_lead_off_end();
      return;
    }

    float lo[6], hi[6];
    double sum[6];
    uint32_t n = 0;
    for (uint8_t ch = 0; ch < 6; ch++) {
      lo[ch] = 1e30f;
      hi[ch] = -1e30f;
      sum[ch] = 0.0;
    }
    const uint32_t until = millis() + 1000;  // about 31 cycles of the injection
    while (millis() < until) {
      AdsFrame frame;
      if (ads_read_frame(&frame)) {
        for (uint8_t ch = 0; ch < 6; ch++) {
          const float uv = ads_to_microvolts(frame.ch[ch], ch);
          if (uv < lo[ch]) lo[ch] = uv;
          if (uv > hi[ch]) hi[ch] = uv;
          sum[ch] += uv;
        }
        n++;
      }
    }
    ads_stop_stream();
    ads_lead_off_end();

    LOG_RAW("  step %u: %s\n", step + 1, steps[step].what);
    if (n == 0) {
      LOG("loff: no frames");
      return;
    }
    for (uint8_t ch = 0; ch < 6; ch++) {
      const float full = 4.5e6f / (float)ADS_CHANNEL_GAIN[ch];
      const float pp = hi[ch] - lo[ch];
      const float offset = (float)(sum[ch] / (double)n);
      const bool railed = hi[ch] > full * 0.9f || lo[ch] < -full * 0.9f;
      // Amplitude is half the peak-to-peak. The loop is the 100k leg plus the contact plus
      // the six reference legs in parallel, so the series floor is ADS_LOFF_SERIES_OHMS.
      const float loop_ohms = (pp * 0.5f * 1e-6f) / 6e-9f;
      const float ohms = loop_ohms - ADS_LOFF_SERIES_OHMS;
      if (railed) {
        LOG_RAW("    CH%u %-6s RAILED, offset %+9.0f uV - no impedance from this\n", ch + 1,
                ADS_NAME[ch], offset);
      } else if (ohms <= 0.0f) {
        // Under the series resistance, which no contact impedance can be: the 6 nA source
        // is nominal and uncalibrated (ads_lead_off_begin's header says so). The channel
        // is connected and low - that much is sound - but the figure cannot be turned into
        // ohms until the resistor phantom calibrates the current.
        LOG_RAW("    CH%u %-6s p-p %8.0f uV, offset %+8.0f uV, CONNECTED - loop reads %.0f k,"
                " under the %.0f k of series legs, so the 6 nA is uncalibrated\n",
                ch + 1, ADS_NAME[ch], pp, offset, loop_ohms / 1000.0f,
                ADS_LOFF_SERIES_OHMS / 1000.0f);
      } else if (ohms > 4.9e6f) {
        LOG_RAW("    CH%u %-6s open (at the 5 M ceiling), p-p %8.0f uV\n", ch + 1,
                ADS_NAME[ch], pp);
      } else {
        LOG_RAW("    CH%u %-6s p-p %8.0f uV, offset %+8.0f uV, about %6.0f k\n", ch + 1,
                ADS_NAME[ch], pp, offset, ohms / 1000.0f);
      }
    }
  }
  LOG("loff: injection cleared on both registers");
}

// ================================================================================ the IMU

// Purpose: `imu` - one IMU sample.  Inputs: none.
// Outputs: prints acceleration in g, how far from still (movement, g) and the INT1 pin level.
void cmd_imu() {
  ImuSample sample;
  if (!imu_read(&sample)) {
    LOG("imu: read failed");
    return;
  }
  LOG("imu: %.3f %.3f %.3f g | movement %.3f g | INT1 %s", sample.ax_g, sample.ay_g,
      sample.az_g, imu_movement_g(sample), digitalRead(PIN_ACC_INT1) ? "high" : "low");
}

// ============================================================================== the servos

// Purpose: `wing a [b c d]` / `eye a [b c d]` - move a group's servos to raw angles, in plug order.
// Inputs: the group, and up to four angles in degrees.  Outputs: the servos move (clamped to their
// limits by actuators.cpp), or a refusal is printed. Needs `act on` first.
void cmd_move(ActGroup group, const char *args) {
  int16_t angles[4] = {90, 90, 90, 90};
  uint8_t count = 0;                        // only the servos given an angle move
  const char *p = args;
  while (count < 4 && *p) {
    angles[count++] = (int16_t)atoi(p);
    while (*p && *p != ' ') p++;
    while (*p == ' ') p++;
  }
  if (count == 0) {
    LOG("move: give at least one angle");
    return;
  }
  if (!power_actuators_enabled()) {
    LOG("move: ACT_EN is low - `act on` first");
    return;
  }
  if (!actuators_move(group, g_state, angles, count)) {
    LOG("move: refused");
    return;
  }
  LOG("move: %s started", actuators_group_name(group));
}

// Purpose: `eye roles` - print each eye servo's role, plug, centre, sign and limits, and the poses.
// Inputs: none.  Outputs: printed only; nothing moves. The eye as worn: README.md, "The third eye as worn".
// Roles, signs and limits are config.h's; this only prints and asks.
void cmd_eye_roles() {
  static const uint8_t J22_PIN[4] = {7, 8, 10, 12};  // EYE_1..4
  LOG("eye: mounted turned 90 deg, motors up. Worn + = look to the wearer's right, tilt up, lid opens");
  for (uint8_t r = 0; r < EYE_ROLE_COUNT; r++) {
    const EyeRole role = (EyeRole)r;
    const uint8_t ch = actuators_eye_channel(role);
    int16_t lo = 0, hi = 0;
    actuators_eye_limits(ch, &lo, &hi);
    LOG("  %-20s EYE_%u (LED%u, J22.%u)  centre %3d  sign %+d  limits %3d..%3d", actuators_eye_role_name(role),
        EYE_ROLE_PLUG[r], ch, J22_PIN[EYE_ROLE_PLUG[r] - 1], EYE_CENTRE_DEG[r], EYE_SIGN[r], lo, hi);
  }
  const EyePose left = actuators_eye_look_pose(-1.0f);
  const EyePose right = actuators_eye_look_pose(1.0f);
  LOG("  look -1 (wearer's left): look %d, tilt %d | look +1 (right): look %d, tilt %d",
      actuators_eye_command(EYE_LOOK, left.look), actuators_eye_command(EYE_TILT, left.tilt),
      actuators_eye_command(EYE_LOOK, right.look), actuators_eye_command(EYE_TILT, right.tilt));
  LOG("  lids right / left: gaze-open %d / %d, shut %d / %d",
      actuators_eye_command(EYE_LID_R, EYE_LID_GAZE_OPEN_DEG), actuators_eye_command(EYE_LID_L, EYE_LID_GAZE_OPEN_DEG),
      actuators_eye_command(EYE_LID_R, -EYE_LID_SHUT_DEG), actuators_eye_command(EYE_LID_L, -EYE_LID_SHUT_DEG));
  LOG("  boot and `eye centre`: look %d; the reveal: look %d", actuators_eye_command(EYE_LOOK, 0),
      actuators_eye_command(EYE_LOOK, EYE_REVEAL_LOOK_DEG));
}

// Purpose: `eye ...` - drive the third eye by what it does as worn.
// Inputs: `roles`, raw angles, `look <-1..1>` (-1 = wearer's left), `centre`, `open` or `shut`.
// Outputs: the eye moves (or a refusal is printed). Needs `act on` first.
void cmd_eye(const char *args) {
  if (!strcmp(args, "roles")) {
    cmd_eye_roles();
    return;
  }
  if ((*args >= '0' && *args <= '9') || *args == '-' || *args == '+') {
    cmd_move(ACT_GROUP_EYE, args);  // raw angles, plug order; actuators.cpp clamps them
    return;
  }
  const bool look = !strncmp(args, "look", 4) && (args[4] == ' ' || args[4] == '\0');
  const bool centre = !strcmp(args, "centre") || !strcmp(args, "center") || !strcmp(args, "rest");
  const bool open = !strcmp(args, "open");
  const bool shut = !strcmp(args, "shut");
  if (!(look || centre || open || shut)) {
    LOG("eye: <a> [<b> <c> <d>], look <-1..1>, centre, open, shut or roles");
    return;
  }
  float x = 0.0f;
  if (look) {
    const char *p = args + 4;
    while (*p == ' ') p++;
    if (!*p) {
      LOG("eye: look <-1..1>, -1 = the wearer's left, +1 = right");
      return;
    }
    x = (float)atof(p);
    if (x < -1.0f || x > 1.0f) {
      LOG("eye: look %.2f is outside -1..1, held to %+d", (double)x, x < 0.0f ? -1 : 1);
    }
  }
  if (!power_actuators_enabled()) {
    LOG("eye: ACT_EN is low - `act on` first");
    return;
  }
  bool started;
  if (look || centre) {
    const EyePose pose = look ? actuators_eye_look_pose(x) : actuators_eye_rest_pose();
    started = actuators_eye_pose(pose, g_state);
    if (started) {
      LOG("eye: look %d, tilt %d, lids %d / %d (worn deg) = %d %d %d %d", pose.look, pose.tilt, pose.lid_r,
          pose.lid_l, actuators_eye_command(EYE_LOOK, pose.look), actuators_eye_command(EYE_TILT, pose.tilt),
          actuators_eye_command(EYE_LID_R, pose.lid_r), actuators_eye_command(EYE_LID_L, pose.lid_l));
    }
  } else {
    const int16_t opening = open ? EYE_LID_GAZE_OPEN_DEG : (int16_t)-EYE_LID_SHUT_DEG;
    started = actuators_eye_lids(opening, g_state);
    if (started) {
      LOG("eye: lids %s, right %d left %d", open ? "open" : "shut", actuators_eye_command(EYE_LID_R, opening),
          actuators_eye_command(EYE_LID_L, opening));
    }
  }
  if (!started) {
    LOG("eye: refused");
  }
}

// Blocks until the current servo move finishes, keeping the supply guard running meanwhile.
void wait_for_motion() {
  while (actuators_motion_in_progress()) {
    actuators_tick();
    power_tick(g_state, true);
    delay(2);
  }
}

// Purpose: `wings limits` - print each wing servo's end angles and hard limits.
// Inputs: none.  Outputs: printed only.
void cmd_wing_limits() {
  static const struct {
    uint8_t channel;
    const char *name;
  } SERVOS[] = {{SERVO_WING_R, "right swing"}, {SERVO_WING_L, "left swing "},
                {SERVO_WING_R_FAN, "right fan  "}, {SERVO_WING_L_FAN, "left fan   "}};
  for (const auto &s : SERVOS) {
    int16_t lo = 0, hi = 0;
    actuators_wing_limits(s.channel, &lo, &hi);
    const bool fan = (s.channel == SERVO_WING_R_FAN || s.channel == SERVO_WING_L_FAN);
    const uint8_t side = (s.channel == SERVO_WING_L || s.channel == SERVO_WING_L_FAN) ? 1 : 0;
    if (fan) {
      // The fans are pin servos on J18 since 2026-12-14 (fan_servo_config), not U22 channels.
      LOG("  %s %s  folded %3d  spread %3d (full %3d)  limits %3d..%3d", s.name,
          side ? "P0.03 J18.10" : "P0.02 J18.9 ", WING_FAN_FOLDED_DEG[side], actuators_wing_fan_spread_deg(side),
          WING_FAN_FULL_DEG[side], lo, hi);
    } else {
      LOG("  %s LED%-2u        folded %3d  in %3d  limits %3d..%3d", s.name, s.channel,
          WING_SWING_FOLDED_DEG[side], WING_SWING_IN_DEG[side], lo, hi);
    }
  }
  LOG("  assembly pose = every servo at its folded end%s", actuators_wings_holding() ? " (held now)" : "");
}

// `wings rest` and `wings assemble`: the closing order from any pose (as boot homing does), so a built wing
// never swings with its fan open. README.md, "Wings: angles, limits and assembly".
void wings_to_rest(bool hold) {
  const WingStage order[] = {WINGS_FAN_FOLD, WINGS_SWING_OUT};
  for (WingStage stage : order) {
    if (!actuators_wings(stage, g_state, hold)) {
      LOG("wings: refused");
      return;
    }
    wait_for_motion();
  }
  if (hold) {
    LOG("wings: HELD at the assembly pose - swings R %d L %d, fans R %d L %d. `wings release` lets go",
        WING_SWING_FOLDED_DEG[0], WING_SWING_FOLDED_DEG[1], WING_FAN_FOLDED_DEG[0], WING_FAN_FOLDED_DEG[1]);
  } else {
    LOG("wings: at rest, limp");
  }
}

// Purpose: `wings ...` - drive both wings through their named stages.
// Inputs: `in`, `spread`, `fold`, `out`, `rest`, `assemble` (rest, then held stiff), `release` or `limits`.
// Outputs: the wings move (or a refusal is printed). Needs `act on` first, except `limits` and `release`.
void cmd_wings(const char *args) {
  if (!strcmp(args, "limits")) {
    cmd_wing_limits();
    return;
  }
  if (!strcmp(args, "release")) {
    actuators_wings_release();
    LOG("wings: released, limp");
    return;
  }
  const bool rest = !strcmp(args, "rest");
  const bool assemble = !strcmp(args, "assemble");
  WingStage stage = WINGS_SWING_IN;
  if (rest || assemble) {
    // the stages are chosen in wings_to_rest()
  } else if (!strcmp(args, "in")) stage = WINGS_SWING_IN;
  else if (!strcmp(args, "spread")) stage = WINGS_FAN_SPREAD;
  else if (!strcmp(args, "fold")) stage = WINGS_FAN_FOLD;
  else if (!strcmp(args, "out")) stage = WINGS_SWING_OUT;
  else {
    LOG("wings: in, spread, fold, out, rest, assemble, release or limits");
    return;
  }
  if (!power_actuators_enabled()) {
    LOG("wings: ACT_EN is low - `act on` first");
    return;
  }
  if (rest || assemble) {
    wings_to_rest(assemble);
    return;
  }
  if (actuators_wings(stage, g_state)) {
    LOG("wings: started");
  } else {
    LOG("wings: refused");
  }
}

// ------------------------------------------------------------------ bench servo sweeps
//
// For watching a mechanism move with nobody typing: `sweep wings|eye|all` drives every
// servo in the group from one end of its limits to the other and back, for ever;
// `eye assemble` sweeps the eye once and then holds it at the rest pose, the angle the
// horns go on at; `sweep off` stops either and brings the rail down. Everything goes
// through power_actuators_enable() and actuators_move(), so the boot hold-off, the V5
// floor and the state rules still apply, and nothing moves outside IDLE.
//
// On a charger or the power bank there is no laptop to type into. Build with
// BENCH_SWEEP_AT_BOOT set to a SweepMode number and the sweep starts from boot instead:
//   PLATFORMIO_BUILD_FLAGS=-DBENCH_SWEEP_AT_BOOT=4 pio run -e bc_eye_debug -t upload

#ifndef BENCH_SWEEP_AT_BOOT
#define BENCH_SWEEP_AT_BOOT 0
#endif

enum SweepMode : uint8_t {
  SWEEP_OFF = 0,
  SWEEP_WINGS,         // 1: both wing swings end to end
  SWEEP_EYE,           // 2: all four eye servos end to end
  SWEEP_ALL,           // 3: wings, then eye, then both back
  SWEEP_EYE_ASSEMBLY,  // 4: the eye once end to end, then held at the rest pose
};

constexpr uint32_t SWEEP_STEP_MS = 700;  // a pause at each end, long enough to see

SweepMode g_sweep = (SweepMode)BENCH_SWEEP_AT_BOOT;
uint8_t g_sweep_step = 0;
uint32_t g_sweep_next_ms = 0;

void start_sweep(SweepMode mode) {
  g_sweep = mode;
  g_sweep_step = 0;
  g_sweep_next_ms = millis();
}

// Motion stops first, then the outputs, then the rail: the same order as everywhere else.
void stop_sweep() {
  g_sweep = SWEEP_OFF;
  wait_for_motion();
  actuators_release_all();
  actuators_outputs_disable();
  power_actuators_disable(false);
  LOG("sweep: off, rail down");
}

// Every servo of `group` to one end (0) or the other (180); actuators_move() clamps each
// request to that servo's own limits.
void move_group_to_end(ActGroup group, bool high_end) {
  uint8_t count = 0;
  actuators_group_servos(group, &count);
  int16_t angles[8];
  for (uint8_t i = 0; i < count && i < 8; i++) angles[i] = high_end ? 180 : 0;
  actuators_move(group, g_state, angles, count);
}

// Called every loop pass from console_tick(). Does nothing unless a sweep is running.
void sweep_tick() {
  if (g_sweep == SWEEP_OFF || (int32_t)(millis() - g_sweep_next_ms) < 0) return;
  if (g_state != STATE_IDLE) {
    g_sweep = SWEEP_OFF;  // a reading has started: it brought the rail down itself
    LOG("sweep: stopped - the crown is in %s", state_name(g_state));
    return;
  }
  if (power_fault() != POWER_FAULT_NONE) return;
  if (actuators_motion_in_progress()) return;  // each step waits for the last to finish
  if (!power_actuators_enabled()) {
    if (!power_actuators_enable(g_state)) {
      g_sweep_next_ms = millis() + 500;  // V5 has not settled yet: try again shortly
      return;
    }
    actuators_outputs_enable();
  }

  if (g_sweep == SWEEP_EYE_ASSEMBLY) {
    if (g_sweep_step < 2) {  // once to each end, so you can see it is alive
      move_group_to_end(ACT_GROUP_EYE, g_sweep_step == 1);
      g_sweep_step++;
      g_sweep_next_ms = millis() + SWEEP_STEP_MS;
    } else {  // then the rest pose, re-sent so the servos stay stiff while horns go on
      if (actuators_eye_pose(actuators_eye_rest_pose(), g_state) && g_sweep_step == 2) {
        LOG("sweep: eye at its assembly angles (rest pose), held");
        g_sweep_step = 3;
      }
      g_sweep_next_ms = millis();
    }
    return;
  }

  // Wings and eye never move together, so SWEEP_ALL takes them in turn.
  ActGroup group = ACT_GROUP_WINGS;
  bool high_end = (g_sweep_step & 1) != 0;
  if (g_sweep == SWEEP_EYE) group = ACT_GROUP_EYE;
  if (g_sweep == SWEEP_ALL) {
    group = (g_sweep_step & 1) ? ACT_GROUP_EYE : ACT_GROUP_WINGS;
    high_end = (g_sweep_step & 2) != 0;
  }
  move_group_to_end(group, high_end);
  g_sweep_step = (uint8_t)((g_sweep_step + 1) & 3);
  g_sweep_next_ms = millis() + SWEEP_STEP_MS;
}

// Purpose: `sweep wings|eye|all|off` - start or stop a continuous sweep.  Inputs: the group, or `off`.
// Outputs: starts or stops the sweep; sweep_tick() does the moving.
void cmd_sweep(const char *args) {
  if (!strcmp(args, "off")) stop_sweep();
  else if (!strcmp(args, "wings")) start_sweep(SWEEP_WINGS);
  else if (!strcmp(args, "eye")) start_sweep(SWEEP_EYE);
  else if (!strcmp(args, "all")) start_sweep(SWEEP_ALL);
  else LOG("sweep: wings | eye | all | off");
}

// ============================================================================== the stones

// Purpose: `stone <1-4> on|off` - light or darken one stone.
// Inputs: 1 wands, 2 cups, 3 swords, 4 pentacles, then on or off.  Outputs: the stone, or a refusal
// saying why (ACT_EN, OE, state).
void cmd_stone(const char *args) {
  const int which = atoi(args);
  const bool on = strstr(args, "on") != nullptr;
  if (which < 1 || which > 4) {
    LOG("stone: 1 wands, 2 cups, 3 swords, 4 pentacles");
    return;
  }
  static const StoneId IDS[] = {STONE_WANDS, STONE_CUPS, STONE_SWORDS, STONE_PENTACLES};
  if (!actuators_stone(IDS[which - 1], on, g_state)) {
    LOG("stone: refused (ACT_EN %s, OE %s, state %s)",
        power_actuators_enabled() ? "high" : "low",
        actuators_outputs_enabled() ? "on" : "off", state_name(g_state));
    return;
  }
  LOG("stone %d %s", which, on ? "on" : "off");
}

// =============================================================================== the panel

// `epd probe` - is a panel there at all, without drawing anything (2026-12-14: `card` returned in 222 ms on the
// real board, and the panel is sealed in). Bit-banged on the panel's own pins with SPIM1 released:
//   1. BUSY with the nRF's weak pull-down, then pull-up: a line nobody drives follows the pull.
//   2. RST released and pulsed: a powered controller moves BUSY while it starts.
//   3. Registers read back over the bidirectional SDA line (4-wire, DC high for data). The rig's panel, the same
//      JD7966x module, answered 0x70 with 83 02 01 (crown_test/src/config.h); 0x2E reads FF on that chip.
// Ends with RST low again (the panel off), as every refresh does.
// Inputs: `swap` to exchange clock and data.  Outputs: printed pin levels and register bytes.
namespace {

// The two clocked pins, swappable: `epd probe swap` runs with clock and data exchanged, in case the cable crosses
// them (2026-12-14: the module silkscreen reading and the traced cable disagree on which of pins 3/4 is which).
uint32_t g_bb_sck = PIN_EPD_SCK;
uint32_t g_bb_sda = PIN_EPD_MOSI;

void epd_bb_write(uint8_t b) {
  pinMode(g_bb_sda, OUTPUT);
  for (int i = 7; i >= 0; i--) {
    digitalWrite(g_bb_sda, (b >> i) & 1);
    delayMicroseconds(5);
    digitalWrite(g_bb_sck, HIGH);
    delayMicroseconds(5);
    digitalWrite(g_bb_sck, LOW);
  }
}

uint8_t epd_bb_read() {
  uint8_t b = 0;
  for (int i = 0; i < 8; i++) {
    digitalWrite(g_bb_sck, HIGH);
    delayMicroseconds(5);
    b = (uint8_t)((b << 1) | (digitalRead(g_bb_sda) ? 1 : 0));
    digitalWrite(g_bb_sck, LOW);
    delayMicroseconds(5);
  }
  return b;
}

// One register read; `pull` is the weak pull on SDA while reading, so a floating line shows as all-ones with a
// pull-up and all-zeros with a pull-down, and a driven one reads the same either way.
void epd_bb_reg(uint8_t reg, uint8_t n, uint32_t pull, uint8_t *out) {
  digitalWrite(PIN_EPD_CS, LOW);
  digitalWrite(PIN_EPD_DC, LOW);
  epd_bb_write(reg);
  digitalWrite(PIN_EPD_DC, HIGH);
  pinMode(g_bb_sda, pull);
  delayMicroseconds(10);
  for (uint8_t i = 0; i < n; i++) out[i] = epd_bb_read();
  digitalWrite(PIN_EPD_CS, HIGH);
  pinMode(g_bb_sda, OUTPUT);
  digitalWrite(g_bb_sda, LOW);
}

}  // namespace

void cmd_epd_probe(bool swap) {
  if (g_state != STATE_IDLE) {
    LOG("epd probe: only in state idle");
    return;
  }
  g_bb_sck = swap ? PIN_EPD_MOSI : PIN_EPD_SCK;
  g_bb_sda = swap ? PIN_EPD_SCK : PIN_EPD_MOSI;
  LOG("epd probe: clock on J5.%d, data on J5.%d%s", swap ? 3 : 4, swap ? 4 : 3, swap ? " (SWAPPED)" : "");
  panel_spi.end();  // hand the pins back to GPIO
  pinMode(PIN_EPD_SCK, OUTPUT);
  digitalWrite(PIN_EPD_SCK, LOW);
  pinMode(PIN_EPD_MOSI, OUTPUT);
  digitalWrite(PIN_EPD_MOSI, LOW);
  pinMode(PIN_EPD_CS, OUTPUT);
  digitalWrite(PIN_EPD_CS, HIGH);
  pinMode(PIN_EPD_DC, OUTPUT);
  digitalWrite(PIN_EPD_DC, HIGH);
  pinMode(PIN_EPD_RST, OUTPUT);

  // 1. BUSY floating or driven, with the panel held in reset and then released.
  for (int rst = 0; rst < 2; rst++) {
    digitalWrite(PIN_EPD_RST, rst ? HIGH : LOW);
    delay(rst ? 50 : 5);
    pinMode(PIN_EPD_BUSY, INPUT_PULLDOWN);
    delay(2);
    const int with_down = digitalRead(PIN_EPD_BUSY);
    pinMode(PIN_EPD_BUSY, INPUT_PULLUP);
    delay(2);
    const int with_up = digitalRead(PIN_EPD_BUSY);
    LOG("epd probe: RST %s - BUSY reads %d with pull-down, %d with pull-up%s", rst ? "high" : "low ", with_down,
        with_up, with_down != with_up ? "  <- follows the pull: NOT driven" : "  (driven)");
  }

  // 2. A reset pulse, BUSY sampled every 0.5 ms for 300 ms, pull-down so a dead line reads 0 throughout.
  pinMode(PIN_EPD_BUSY, INPUT_PULLDOWN);
  digitalWrite(PIN_EPD_RST, LOW);
  delay(10);
  digitalWrite(PIN_EPD_RST, HIGH);
  int last = digitalRead(PIN_EPD_BUSY);
  int changes = 0;
  uint32_t first_change_us = 0;
  const uint32_t t0 = micros();
  while (micros() - t0 < 300000u) {
    const int now = digitalRead(PIN_EPD_BUSY);
    if (now != last) {
      if (changes == 0) first_change_us = micros() - t0;
      changes++;
      last = now;
    }
    delayMicroseconds(500);
  }
  LOG("epd probe: after a reset pulse BUSY changed %d time%s%s, ending at %d", changes, changes == 1 ? "" : "s",
      changes ? "" : " - no reaction", last);
  if (changes) LOG("epd probe: first change %lu us after RST rose", (unsigned long)first_change_us);

  // 3. The ID registers, each read twice: SDA pulled down, then pulled up.
  const uint8_t regs[] = {0x70, 0x71, 0x2E};
  for (uint8_t reg : regs) {
    uint8_t dn[3], up[3];
    epd_bb_reg(reg, 3, INPUT_PULLDOWN, dn);
    epd_bb_reg(reg, 3, INPUT_PULLUP, up);
    const bool driven = memcmp(dn, up, 3) == 0;
    LOG("epd probe: reg 0x%02X -> %02X %02X %02X (pull-down)  %02X %02X %02X (pull-up)%s", reg, dn[0], dn[1], dn[2],
        up[0], up[1], up[2], driven ? "" : "  <- follows the pull: nothing answering");
  }
  LOG("epd probe: the rig's working panel read 0x70 as 83 02 01");

  // 4. BUSY against RST directly: a BUSY that follows RST both ways is wired to it.
  pinMode(PIN_EPD_BUSY, INPUT_PULLDOWN);
  digitalWrite(PIN_EPD_RST, HIGH);
  delay(2);
  const int b_hi = digitalRead(PIN_EPD_BUSY);
  pinMode(PIN_EPD_BUSY, INPUT_PULLUP);
  digitalWrite(PIN_EPD_RST, LOW);
  delay(2);
  const int b_lo = digitalRead(PIN_EPD_BUSY);
  LOG("epd probe: BUSY with RST high (pull-down) %d, with RST low (pull-up) %d%s", b_hi, b_lo,
      (b_hi == 1 && b_lo == 0) ? "  <- BUSY FOLLOWS RST: shorted" : "  (not shorted to RST)");

  digitalWrite(PIN_EPD_RST, LOW);  // the panel off again, as after every refresh
  pinMode(PIN_EPD_BUSY, INPUT);
  g_bb_sck = PIN_EPD_SCK;
  g_bb_sda = PIN_EPD_MOSI;
}

// `epd swap on|off` - the panel's clock and data exchanged on the real SPI, for every refresh after it (until a
// reboot). For a cable that crosses J5 pins 3 and 4 (2026-12-14, the panel sealed in). Bench only.
// Inputs: on or off.  Outputs: panel_spi's pins are reassigned (display/card_display.cpp owns panel_spi).
void cmd_epd_swap(bool on) {
  panel_spi.end();
  if (on) {
    panel_spi.setPins(PIN_SPI_EPD_MISO_PARK, PIN_SPI_EPD_MOSI, PIN_SPI_EPD_SCK);
  } else {
    panel_spi.setPins(PIN_SPI_EPD_MISO_PARK, PIN_SPI_EPD_SCK, PIN_SPI_EPD_MOSI);
  }
  LOG("epd swap: %s - clock on J5.%d, data on J5.%d, until a reboot", on ? "ON" : "off", on ? 3 : 4, on ? 4 : 3);
}

// `dfu` - restart into the UF2 bootloader, so tools/flash.py can copy the next build onto its drive (2026-12-14).
// The 1200-baud touch reset the board straight back into this application every time, so PlatformIO's upload
// never reached the bootloader and the only way in was a double tap of J18 pin 5 to pin 6. This asks for the
// bootloader the same way the touch should, with the core's enterUf2Dfu() (GPREGRET = 0x57, then a soft reset),
// after bringing the actuators down in order. README.md, "Flashing".
// Inputs: none.  Outputs: the board restarts into the bootloader; the console port disappears.
void cmd_dfu() {
  if (actuators_motion_in_progress()) {
    LOG("dfu: something is moving - try again once it stops");
    return;
  }
  actuators_stones_all_off();
  actuators_release_all();
  actuators_outputs_disable();
  power_actuators_disable(false);
  LOG("dfu: restarting into the UF2 bootloader (FTHR840BOOT)");
  Serial.flush();
  delay(100);
  enterUf2Dfu();
}

// `jog <servo> <deg>` / `jog off` / `jog list` - the bench jog (actuators_jog, tools/jog.py). One servo held at a raw
// angle, NOT clamped to its limits, for finding a mechanism's real ends by eye.
// Inputs: a servo name and an angle, `off` or `list`.  Outputs: that servo moves and holds. Only in IDLE.
void cmd_jog(const char *args) {
  if (!strcmp(args, "off")) {
    actuators_jog_off();
    LOG("jog: off");
    return;
  }
  static const char *const NAMES[] = {"look", "tilt", "lidr", "lidl", "swingr", "swingl", "fanr", "fanl"};
  if (!strcmp(args, "list")) {
    for (const char *n : NAMES) {
      uint8_t ch = 0;
      actuators_jog_channel(n, &ch);
      int16_t lo = 0, hi = 0;
      if (!actuators_wing_limits(ch, &lo, &hi)) actuators_eye_limits(ch, &lo, &hi);
      LOG("jog list: %s servo %u start %d limits %d..%d", n, ch, actuators_jog_start_deg(ch), lo, hi);
    }
    return;
  }
  char name[12] = {0};
  int deg = 0;
  if (sscanf(args, "%11s %d", name, &deg) != 2) {
    LOG("jog: `jog <look|tilt|lidr|lidl|swingr|swingl|fanr|fanl> <deg>`, `jog off` or `jog list`");
    return;
  }
  uint8_t ch = 0;
  if (!actuators_jog_channel(name, &ch)) {
    LOG("jog: no servo called %s", name);
    return;
  }
  actuators_jog(ch, (int16_t)deg, g_state);
}

// Purpose: `card [label]` - draw the bring-up card (what answered at boot) on the panel.
// Inputs: an optional label to print on it.  Outputs: a full refresh, about 33 s. Waits for motion first.
void cmd_card(const char *arg) {
  if (arg[0]) {
    strncpy(g_card_label, arg, sizeof(g_card_label) - 1);
    g_card_label[sizeof(g_card_label) - 1] = '\0';
  }
  if (actuators_motion_in_progress()) {
    // Never a wing move during an e-ink refresh.
    LOG("card: something is moving - waiting for it to stop");
    while (actuators_motion_in_progress()) {
      actuators_tick();
      power_tick(g_state, true);
    }
  }
  LOG("card: refreshing, this takes about 33 s");
  if (!epd_show(state_may_refresh_panel(g_state), draw_bringup_card)) {
    LOG("card: refresh did not happen");
  }
}

// ================================================================================ the cards

// The real deck. `deal` with no argument draws the Fool; otherwise a major by number,
// or a suit and a rank - "deal cups 7", "deal 16", "deal swords king".
CardSpec g_deal;
bool g_deal_colour = true;

bool parse_rank(const char *s, uint8_t &out) {
  if (s[0] >= '1' && s[0] <= '9') {
    int v = atoi(s);
    if (v < 1 || v > CARD_RANKS) return false;
    out = (uint8_t)v;
    return true;
  }
  // dsp::RANK_NAMES, not a list of its own: the deck's names and its order come from
  // software/crown/cards/deck.json through tools/gen_deck.py, and nothing here may disagree.
  for (int i = 0; i < dsp::RANK_COUNT; i++)
    if (!strcasecmp(s, dsp::RANK_NAMES[i])) {
      out = (uint8_t)(i + 1);
      return true;
    }
  return false;
}

void draw_deal() { cards_draw(epd_gfx(), g_deal, g_deal_colour); }

// Purpose: `why card` / `why claim` - put the last reading's card, or its claim screen, on the panel.
// Inputs: `card` or `claim`.  Outputs: a full refresh, about 33 s.
void cmd_why(const char *arg) {
  const dsp::Reading *r = reading_card();
  if (!r) {
    LOG("why: no reading yet - run \"read\" first");
    return;
  }
  const bool card = arg && arg[0] && !strcasecmp(arg, "card");
  LOG("why: %s", r->display);
  if (!card) {
    LOG("why: %s", r->explanation);
  }
  LOG("why: %s to the panel, refreshing - about 33 s", card ? "the card" : "the claim");
  if (!(card ? reading_show_card() : reading_show_claim())) {
    LOG("why: refresh did not happen");
  }
}

// Purpose: `deal [major] | [suit rank] [mono]` - draw any card of the deck on the panel.
// Inputs: nothing (the Fool), a major's number, or a suit and a rank.  Outputs: a full refresh, about 33 s.
void cmd_deal(const char *arg) {
  char buf[64];
  strncpy(buf, arg, sizeof(buf) - 1);
  buf[sizeof(buf) - 1] = '\0';
  char *word = strtok(buf, " \t");
  char *rest = strtok(nullptr, " \t");

  g_deal = CardSpec();
  if (!word || !word[0]) {
    g_deal.major = true;
    g_deal.index = 0;
  } else if (!strcasecmp(word, "mono")) {
    g_deal_colour = false;
    LOG("deal: colour off");
    return;
  } else if (!strcasecmp(word, "colour") || !strcasecmp(word, "color")) {
    g_deal_colour = true;
    LOG("deal: colour on");
    return;
  } else if (word[0] >= '0' && word[0] <= '9') {
    int v = atoi(word);
    if (v < 0 || v >= CARD_MAJORS) {
      LOG("deal: majors are 0..%d", CARD_MAJORS - 1);
      return;
    }
    g_deal.major = true;
    g_deal.index = (uint8_t)v;
  } else {
    int suit = -1;
    for (int i = 0; i < dsp::SUIT_COUNT; i++)
      if (!strcasecmp(word, dsp::SUIT_TITLES[i])) suit = i;
    uint8_t rank = 1;
    if (suit < 0 || !rest || !parse_rank(rest, rank)) {
      LOG("deal: \"deal <major 0..21>\" or \"deal <suit> <rank>\"");
      return;
    }
    g_deal.suit = (uint8_t)suit;
    g_deal.rank = rank;
  }

  if (actuators_motion_in_progress()) {
    LOG("deal: something is moving - waiting for it to stop");
    while (actuators_motion_in_progress()) {
      actuators_tick();
      power_tick(g_state, true);
    }
  }
  if (g_deal.major)
    LOG("deal: major %u, refreshing - about 33 s", (unsigned)g_deal.index);
  else
    LOG("deal: %s rank %u, refreshing - about 33 s", dsp::SUIT_TITLES[g_deal.suit],
        (unsigned)g_deal.rank);
  if (!epd_show(state_may_refresh_panel(g_state), draw_deal)) {
    LOG("deal: refresh did not happen");
  }
}

// ============================================================================ the reading

// `read`, `seal` and `stop` are handled in handle_line(): they only ask main.cpp's state machine
// (request_reading_start / reading_request_seal / request_reading_stop).

// Purpose: `status` - where the reading is.  Inputs: none.
// Outputs: the state, time, clean windows, contact quality, missed samples, and the last window per channel.
void cmd_status() {
  const ReadingStatus &st = reading_status();
  LOG("session: %s | %.1f s elapsed%s | clean %u of %u | contact share %.0f%% | "
      "quality %.2f | missed %lu samples",
      state_name(g_state), (double)st.elapsed_s,
      st.remaining_s > 0.0f ? "" : " (over)", (unsigned)st.clean_windows,
      (unsigned)st.total_windows, (double)(st.clean_share * 100.0f), (double)st.quality,
      (unsigned long)st.missed_samples);
  if (st.failure) {
    LOG("session: last failure: %s", st.failure);
  }
  LOG("session: DRDY queue peak %u of %u, bad status %lu", ads_fifo_peak(), ads_fifo_size(),
      (unsigned long)ads_bad_status_count());

  const dsp::Window *w = reading_last_window();
  if (w == nullptr) {
    return;
  }
  char reason[32];
  dsp::reject_detail(*w, reason, sizeof(reason));
  LOG_RAW("  window at %.2f s: %s%s%s\n", (double)w->t_end,
          w->accepted ? "accepted" : "rejected", w->accepted ? "" : " - ", reason);
  for (uint8_t c = 0; c < w->channels; c++) {
    LOG_RAW("  %-5s %-4s score %.2f  RMS %6.1f uV  50 Hz %4.0f%%  p2p %6.1f uV\n",
            EEG_MONTAGE_NAMES[c], dsp::quality_label(w->quality[c]),
            (double)w->quality[c].score, (double)w->quality[c].rms_uv,
            (double)(w->quality[c].line_noise_ratio * 100.0f), (double)w->peak_to_peak[c]);
  }
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    LOG_RAW("  %-6s %9.2f uV^2  share %5.1f%%\n", DSP_BAND_NAMES[b],
            (double)w->mean_absolute(b), (double)(w->mean_relative(b) * 100.0f));
  }
}

// Purpose: `blinks` - what the blink detector has seen.  Inputs: none.
// Outputs: blink and double-blink counts, the rate, the threshold, and what it rejected and why.
void cmd_blinks() {
  const dsp::BlinkStream *stream = reading_blinks();
  if (stream == nullptr) {
    LOG("blinks: no detector - no detection-band coefficients for this sample rate");
    return;
  }
  const ReadingStatus &st = reading_status();
  LOG("blinks: %lu seen (%lu long), %lu doubles, %.1f a minute",
      (unsigned long)stream->count(), (unsigned long)stream->long_count(),
      (unsigned long)st.doubles, (double)st.blink_rate_per_min);

  float nd = 0.0f, nl = 0.0f, nr = 0.0f;
  stream->noise(&nd, &nl, &nr);
  const float threshold = DSP_RF_MIN_D_UV > DSP_RF_MAD_MULTIPLIER * nd
                              ? DSP_RF_MIN_D_UV
                              : DSP_RF_MAD_MULTIPLIER * nd;
  LOG("blinks: quiet noise %.2f uV on the difference (%.2f left, %.2f right), so the "
      "threshold is %.1f uV",
      (double)nd, (double)nl, (double)nr, (double)threshold);
  LOG("blinks: a resting adult blinks 10-20 a minute; far outside that is evidence about "
      "the detector, not the wearer");

  bool any = false;
  for (uint8_t r = 0; r < dsp::BLINK_REJECT_COUNT; r++) {
    const uint32_t n = stream->rejections((dsp::BlinkReject)r);
    if (n == 0) {
      continue;
    }
    any = true;
    LOG_RAW("  %-28s %lu\n", dsp::blink_reject_name((dsp::BlinkReject)r), (unsigned long)n);
  }
  if (!any) {
    LOG_RAW("  nothing rejected\n");
  }
}

// Purpose: `why` (no argument) - the last card, its scores, and the measurement behind it.
// Inputs: none.  Outputs: printed only.
// NOTE: handle_line() sends every `why` to cmd_why(arg) first, so this one is never reached.
void cmd_why() {
  const dsp::Reading *card = reading_card();
  const dsp::StateFeatures *f = reading_features();
  if (card == nullptr || f == nullptr) {
    LOG("why: no reading yet - `read` first");
    return;
  }
  LOG("card: %s", card->display);
  LOG("why: %s", card->explanation);
  LOG_RAW("  scores  cups %+.2f  swords %+.2f  pentacles %+.2f  wands %+.2f dB\n",
          (double)card->scores[dsp::SUIT_CUPS], (double)card->scores[dsp::SUIT_SWORDS],
          (double)card->scores[dsp::SUIT_PENTACLES], (double)card->scores[dsp::SUIT_WANDS]);
  LOG_RAW("  margin %.2f dB, draw chance %.2f, seed %llu\n", (double)card->margin_db,
          (double)card->draw_probability, (unsigned long long)card->seed);
  char line[192];
  f->summary_line(line, sizeof(line));
  LOG_RAW("  %s\n", line);
  f->quality_note(line, sizeof(line));
  LOG_RAW("  %s\n", line);
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    LOG_RAW("  %-6s change %+6.2f dB  share %+6.2f dB  z %+5.2f  spread %4.2f dB\n",
            DSP_BAND_NAMES[b], (double)f->change_db[b], (double)f->relative_change_db[b],
            (double)f->z[b], (double)f->spread_db[b]);
  }
  const dsp::BaselineStats *base = reading_baseline();
  if (base != nullptr) {
    LOG_RAW("  baseline: %u windows over %.1f s\n", (unsigned)base->n_windows,
            (double)base->seconds);
  }
}

// ============================================================================ the dispatcher

// Purpose: run one typed command.  Inputs: the line, without its newline (modified in place: the
// first space becomes the end of the command word).  Outputs: whatever that command does.
void handle_line(char *line) {
  char *arg = strchr(line, ' ');
  if (arg) {
    *arg++ = '\0';
    while (*arg == ' ') arg++;
  } else {
    arg = line + strlen(line);
  }

  if (!strcmp(line, "?") || !strcmp(line, "help")) print_help();
  else if (!strcmp(line, "v")) cmd_supply();
  else if (!strcmp(line, "cal")) cmd_cal(arg);
  // What is actually running, on demand. The boot banner says the same thing, but it is
  // printed before the host can open the port and is therefore unreadable in practice -
  // which made "did the upload take?" unanswerable. tools/flash.py asks this instead.
  else if (!strcmp(line, "ver"))
    LOG("ver: built " __DATE__ " " __TIME__ " | pins " BOARD_PINS_ALLOC_SHA256);
  else if (!strcmp(line, "reboot")) {
    LOG("reboot: restarting");
    delay(50);  // let the line reach the host before the port disappears
    NVIC_SystemReset();
  }
  else if (!strcmp(line, "id"))
    LOG("ads ID 0x%02X | imu %s | pca9685 %s", ads_read_register(0x00),
        g_found.imu ? "ok" : "absent", g_found.pca9685 ? "ok" : "absent");
  else if (!strcmp(line, "reg")) cmd_registers();
  else if (!strcmp(line, "self")) cmd_self_test();
  else if (!strcmp(line, "stream")) cmd_stream(arg);
  else if (!strcmp(line, "noise")) cmd_noise(arg);
  else if (!strcmp(line, "spec")) cmd_spectrum(arg);
  else if (!strcmp(line, "raw")) cmd_raw(arg);
  else if (!strcmp(line, "loff")) cmd_lead_off();
  else if (!strcmp(line, "bias")) cmd_bias(arg);
  else if (!strcmp(line, "imu")) cmd_imu();
  else if (!strcmp(line, "act")) {
    if (strstr(arg, "on")) {
      LOG("act: %s", power_actuators_enable(g_state) ? "ACT_EN high" : "refused");
    } else {
      if (!actuators_motion_in_progress()) {
        actuators_wings_release();  // a hold ends with the rail, so it cannot come back on by itself
        actuators_jog_off();        // and so does a bench jog
      }
      LOG("act: %s", power_actuators_disable(actuators_motion_in_progress())
                         ? "ACT_EN low"
                         : "refused, motion in progress");
    }
  } else if (!strcmp(line, "oe")) {
    if (strstr(arg, "on")) {
      actuators_outputs_enable();
      LOG("oe: outputs enabled");
    } else {
      actuators_outputs_disable();
      LOG("oe: outputs disabled - the hard kill");
    }
  } else if (!strcmp(line, "wing")) cmd_move(ACT_GROUP_WINGS, arg);
  else if (!strcmp(line, "wings")) cmd_wings(arg);
  else if (!strcmp(line, "eye") && !strcmp(arg, "assemble")) start_sweep(SWEEP_EYE_ASSEMBLY);
  else if (!strcmp(line, "eye")) cmd_eye(arg);
  else if (!strcmp(line, "stone")) cmd_stone(arg);
  else if (!strcmp(line, "epd") && !strncmp(arg, "probe", 5)) cmd_epd_probe(strstr(arg, "swap") != nullptr);
  else if (!strcmp(line, "epd") && !strncmp(arg, "swap", 4)) cmd_epd_swap(strstr(arg, "off") == nullptr);
  else if (!strcmp(line, "dfu")) cmd_dfu();
  else if (!strcmp(line, "sweep")) cmd_sweep(arg);
  else if (!strcmp(line, "jog")) cmd_jog(arg);
  else if (!strcmp(line, "card")) cmd_card(arg);
  else if (!strcmp(line, "deal")) cmd_deal(arg);
  else if (!strcmp(line, "why")) cmd_why(arg);
  else if (!strcmp(line, "read")) request_reading_start();
  else if (!strcmp(line, "seal")) {
    if (!reading_request_seal("console")) {
      LOG("seal: not in a reading");
    }
  } else if (!strcmp(line, "stop")) request_reading_stop("stopped from the console");
  else if (!strcmp(line, "status")) cmd_status();
  else if (!strcmp(line, "why")) cmd_why();
  else if (!strcmp(line, "blinks")) cmd_blinks();
  else if (line[0]) LOG("unknown: %s (try ?)", line);
}

// Purpose: collect characters from USB into g_line, and hand each complete line to handle_line().
// Inputs: none (reads Serial).  Outputs: none. Characters past the buffer's end are dropped.
void read_port() {
  while (Serial.available()) {
    const char c = (char)Serial.read();
    if (c == '\r') {
      continue;
    }
    if (c == '\n') {
      g_line[g_line_len] = '\0';
      handle_line(g_line);
      g_line_len = 0;
      continue;
    }
    if (g_line_len < sizeof(g_line) - 1) {
      g_line[g_line_len++] = c;
    }
  }
}

}  // namespace

void console_begin() { print_help(); }

void console_tick() {
  read_port();
  sweep_tick();
}

#endif  // BRINGUP_CONSOLE
