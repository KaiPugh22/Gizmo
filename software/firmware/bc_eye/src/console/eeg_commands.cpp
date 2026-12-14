// Bench console commands for the EEG front end and the IMU (debug build only). Called from
// console.cpp's handle_line(); see commands.h for the list. Each one exercises the ADS1299 (or the
// IMU) by hand and prints what it found: register read-back, the built-in self-tests, raw sample
// streams, noise per channel, a spectrum, the bias drive and the electrode lead-off check.
#include "console/console.h"

#if BRINGUP_CONSOLE

#include <Arduino.h>
#include <crown_dsp.h>
#include <crown_log.h>
#include <math.h>
#include <string.h>

#include "board_pins.h"
#include "config.h"
#include "console/commands.h"
#include "console/console.h"
#include "mechanism/actuators.h"
#include "power/power.h"
#include "reading/reading.h"
#include "sensors/eeg.h"
#include "sensors/imu.h"

namespace console_commands {

// Per-channel labels, matching the channel map in netlist section 5.
const char *const ADS_NAME[ADS_CHANNELS] = {"AF7",   "AF8",   "TP9",  "TP10",
                                            "LOR_L", "LOR_R", "GAZE", "CH8"};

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
  if (!g_parts_found.ads) {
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
    power_tick(false);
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
  if (!g_parts_found.ads) {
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
    power_tick(false);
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
  if (!g_parts_found.ads) {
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
    power_tick(false);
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
  if (!g_parts_found.ads) {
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
    power_tick(false);
    ads_bias_supervise();  // pinned during a labelled capture, so this is a no-op then
  }
  ads_stop_stream();
  LOG_RAW("raw end n=%lu skipped=%lu missed=%lu bad=%lu\n", (unsigned long)n,
          (unsigned long)skipped, (unsigned long)ads_missed_count(),
          (unsigned long)ads_bad_status_count());
}

// `bias` shows the tap set, `bias <hex>` replaces it, `bias bounce` cycles PD_BIAS. The
// right set depends on which electrodes are actually worn, not on the board, which is why
// this is a command and not only a table constant. See REFERENCE.md, "The bias supervisor".
// Inputs: nothing, a hex channel mask, or `bounce`.  Outputs: the bias tap set, printed or changed.
void cmd_bias(const char *arg) {
  if (!g_parts_found.ads) {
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

}  // namespace console_commands

#endif  // BRINGUP_CONSOLE
