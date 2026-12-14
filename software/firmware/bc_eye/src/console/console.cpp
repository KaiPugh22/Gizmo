// The bench console (debug build only - see console.h for why it exists and how the two builds differ).
//
// HOW A LINE IS HANDLED. console_tick() runs every loop pass. read_port() collects characters from
// USB until a newline, then handle_line() splits off the first word and calls the matching cmd_*()
// function with the rest of the line as its argument. Each command prints its result with LOG().
// The rules commands must obey are not restated here: each one asks power.cpp, actuators.cpp or
// crown_state.h and is refused if the answer is no - the same path the reading takes.
//
// THE COMMANDS, by part of the crown (type `?` on the board for the full list), and the file each is in:
//   supply / power   v, cal, act, oe, reboot, dfu, ver, id     this file
//   panel / cards    deal, why card|claim                      this file
//   the reading      read, seal, stop, status, why, blinks     this file (read/stop ask main.cpp)
//   EEG front end    reg, self, stream, noise, spec, raw,      eeg_commands.cpp
//                    loff, bias, and the IMU's imu
//   mechanism        wing, wings, eye, eye assemble, sweep,    mechanism_commands.cpp
//                    stone, jog
// commands.h lists the functions the other two files provide.
//
// Bench equipment only: nothing in the console runs on the worn crown.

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
#include "console/commands.h"

using namespace console_commands;

namespace {

// ==================================================================================== help

char g_line[96];
uint8_t g_line_len = 0;

// Split into blocks under the old printf buffer's limit as well as switched to LOG_TEXT,
// so neither path can truncate it again.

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
      "  deal [spec]       a card from the deck: \"deal 16\", \"deal cups 7\",\n"
      "                    \"deal swords king\"; \"deal mono\" / \"deal colour\"\n"
      "  why card|claim    the last reading's card, or its claim, on the panel\n");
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

// ================================================================= restarting into the bootloader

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
  const bool card = !strcasecmp(arg, "card");
  if (!card && strcasecmp(arg, "claim")) {
    LOG("why: `why card` or `why claim` (plain `why` prints the explanation)");
    return;
  }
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
      power_tick(true);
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
void cmd_explain() {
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
        g_parts_found.imu ? "ok" : "absent", g_parts_found.pca9685 ? "ok" : "absent");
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
  else if (!strcmp(line, "eye") && !strcmp(arg, "assemble")) cmd_eye_assemble();
  else if (!strcmp(line, "eye")) cmd_eye(arg);
  else if (!strcmp(line, "stone")) cmd_stone(arg);
  else if (!strcmp(line, "dfu")) cmd_dfu();
  else if (!strcmp(line, "sweep")) cmd_sweep(arg);
  else if (!strcmp(line, "jog")) cmd_jog(arg);
  else if (!strcmp(line, "deal")) cmd_deal(arg);
  else if (!strcmp(line, "why") && !arg[0]) cmd_explain();  // printed
  else if (!strcmp(line, "why")) cmd_why(arg);              // on the panel
  else if (!strcmp(line, "read")) request_reading_start();
  else if (!strcmp(line, "seal")) {
    if (!reading_request_seal("console")) {
      LOG("seal: not in a reading");
    }
  } else if (!strcmp(line, "stop")) request_reading_stop("stopped from the console");
  else if (!strcmp(line, "status")) cmd_status();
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
