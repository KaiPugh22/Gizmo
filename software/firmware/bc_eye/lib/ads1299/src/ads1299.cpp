#include "ads1299.h"

#include <crown_log.h>
#include <stdio.h>

namespace {

// Registers (SBAS499C table 14).
constexpr uint8_t REG_ID = 0x00;
constexpr uint8_t REG_CONFIG2 = 0x02;
constexpr uint8_t REG_CONFIG3 = 0x03;
constexpr uint8_t REG_LOFF = 0x04;
constexpr uint8_t REG_CH1SET = 0x05;
constexpr uint8_t REG_CH8SET = 0x0C;
constexpr uint8_t REG_BIAS_SENSP = 0x0D;
constexpr uint8_t REG_BIAS_SENSN = 0x0E;
constexpr uint8_t REG_LOFF_SENSP = 0x0F;
constexpr uint8_t REG_LOFF_SENSN = 0x10;

// Commands.
constexpr uint8_t CMD_RESET = 0x06;
constexpr uint8_t CMD_START = 0x08;
constexpr uint8_t CMD_STOP = 0x0A;
constexpr uint8_t CMD_RDATAC = 0x10;
constexpr uint8_t CMD_SDATAC = 0x11;
constexpr uint8_t CMD_RREG = 0x20;
constexpr uint8_t CMD_WREG = 0x40;

// CHnSET bits used by the self-tests. PD is the power-down bit; MUX 101 is the internal
// test signal and MUX 011 is the supply tap.
constexpr uint8_t CHSET_PD = 0x80;
constexpr uint8_t CHSET_MUX_SHORT = 0x01;
constexpr uint8_t CHSET_MUX_TEST = 0x05;
constexpr uint8_t CHSET_GAIN1_MVDD = 0x03;

Ads1299Config g_config;

SPISettings g_data_spi(4000000, MSBFIRST, SPI_MODE1);
SPISettings g_reg_spi(4000000, MSBFIRST, SPI_MODE1);

volatile uint32_t g_drdy_count = 0;

// The frame queue, filled by the DRDY interrupt and drained by the caller.
//
// 16 frames is 64 ms of slack at 250 SPS, which covers a heavy computation between reads
// with room to spare. Single producer, single consumer, byte indices: no lock needed on a
// Cortex-M.
constexpr uint8_t ADS_FIFO_FRAMES = 16;
AdsFrame g_fifo[ADS_FIFO_FRAMES];
volatile uint8_t g_fifo_head = 0;
volatile uint8_t g_fifo_tail = 0;
volatile uint8_t g_fifo_peak = 0;

// Off-range watch feeding the bias supervisor. Set in the DRDY interrupt, consumed and cleared
// by ads_bias_supervise(). 90% of full scale, compared against the raw code so the
// interrupt does no floating-point work. Why a supervisor at all, and why the rail rather
// than LOFF_STATP during a reading: software/firmware/bc_eye/REFERENCE.md, "The bias supervisor".
// 35% of each channel's own full scale: the threshold at which a tapped channel is
// treated as having no electrode on it. A fraction rather than a voltage, so the
// comparison in the interrupt needs no per-channel gain arithmetic and stays integer.
//
// This number has been wrong twice, in both directions, and the bench evidence for 35% is:
//
//   connected electrode on skin   150-230 mV offset  (half-cell of a disposable
//                                                     against an earlobe reference)
//   floating channel              284-1044 mV
//
// 90% of full scale (the first attempt) caught none of the floating channels it existed
// for. 10% (the second) flagged every HEALTHY electrode on skin, because a half-cell of
// 223 mV exceeds 112 mV - the supervisor then bounced PD_BIAS forever on a good channel.
// 35% is 394 mV at gain 4: above any plausible half-cell, below most floating levels.
//
// The honest limitation: a floating channel that happens to sit below 394 mV is missed.
// Instantaneous level cannot fully separate the two - a connected electrode is defined by
// a STABLE offset and low AC, not by a small offset - so this is a cheap approximation
// that the interrupt can afford. REFERENCE.md, "The off-range threshold".
constexpr int32_t ADS_OFFRANGE_RAW = 2936012;  // 0.35 * 8388607
volatile uint8_t g_offrange_seen = 0;
uint32_t g_bias_last_ms = 0;
// Set by ads_bias_set_mask(), the manual path. An operator who names a tap set KNOWS which
// electrodes are fitted; ads_bias_supervise() only infers it from amplitudes, and when the
// fitted channel is the odd one out it infers backwards - observed 2026-12-02 dropping the
// one real electrode and tapping three open pins. So an explicit set outranks the
// heuristic until it is handed back with ads_bias_auto().
bool g_bias_pinned = false;
uint32_t g_bias_bounce_until = 0;

// The DRDY handler clocks 27 bytes over the same SPIClass that register access uses, and
// SPIClass::beginTransaction is not re-entrant. A DRDY arriving inside a register write
// therefore hangs loop() while USB carries on in its own interrupt, which is the failure
// that looks like a live port and a dead console. Guard rather than stall: the lost
// conversion is counted like any other miss. See REFERENCE.md, "The console hang".
//
// Only the main context writes this and only the handler reads it, so a plain increment is
// safe without a critical section.
volatile uint8_t g_spi_lock = 0;
struct SpiLock {
  SpiLock() { g_spi_lock++; }
  ~SpiLock() { g_spi_lock--; }
  SpiLock(const SpiLock &) = delete;
  SpiLock &operator=(const SpiLock &) = delete;
};

uint32_t g_bad_status = 0;
uint32_t g_missed = 0;
bool g_streaming = false;
uint32_t g_pwdn_up_ms = 0;
uint8_t g_bias_mask = 0x0F;

// What the caller's table says a register should hold, or `fallback` if it does not say.
uint8_t table_value(uint8_t reg, uint8_t fallback) {
  for (uint8_t i = 0; i < g_config.table_len; i++) {
    if (g_config.table[i].reg == reg) {
      return g_config.table[i].value;
    }
  }
  return fallback;
}

// tSCCS and tCSH are a few hundred nanoseconds; 3 us covers both with room to spare.
inline void cs_low() {
  digitalWrite(g_config.cs_pin, LOW);
  delayMicroseconds(3);
}

inline void cs_high() {
  delayMicroseconds(3);
  digitalWrite(g_config.cs_pin, HIGH);
}

void drdy_isr() {
  g_drdy_count++;
  const uint32_t stamp = micros();
  if (!g_streaming) {
    return;  // attached but not in RDATAC yet: there is nothing to clock out
  }

  if (g_spi_lock != 0) {
    g_missed++;  // a register write owns the bus and SPIClass is not re-entrant
    return;
  }

  const uint8_t next = (uint8_t)((g_fifo_head + 1u) % ADS_FIFO_FRAMES);
  if (next == g_fifo_tail) {
    g_missed++;  // the caller is behind and this conversion is lost; say so, do not stall
    return;
  }

  // All 27 bytes, whatever the status word turns out to say, in one DMA burst: 54 us at
  // 4 MHz, against about 140 us for the same bytes one transfer at a time.
  uint8_t buf[ADS1299_FRAME_BYTES] = {0};
  g_config.spi->beginTransaction(g_data_spi);
  cs_low();
  g_config.spi->transfer(buf, ADS1299_FRAME_BYTES);
  cs_high();
  g_config.spi->endTransaction();

  if ((buf[0] & 0xF0) != 0xC0) {
    g_bad_status++;
    return;
  }

  AdsFrame &frame = g_fifo[g_fifo_head];
  frame.seq = g_drdy_count;
  frame.t_us = stamp;
  frame.status = ((uint32_t)buf[0] << 16) | ((uint32_t)buf[1] << 8) | (uint32_t)buf[2];
  for (uint8_t ch = 0; ch < ADS1299_CHANNELS; ch++) {
    const uint8_t *p = &buf[3 + 3 * ch];
    int32_t raw = ((int32_t)p[0] << 16) | ((int32_t)p[1] << 8) | (int32_t)p[2];
    if (raw & 0x00800000) {
      raw |= (int32_t)0xFF000000;  // sign-extend 24 bits
    }
    frame.ch[ch] = raw;
    if (raw >= ADS_OFFRANGE_RAW || raw <= -ADS_OFFRANGE_RAW) {
      g_offrange_seen |= (uint8_t)(1u << ch);
    }
  }
  g_fifo_head = next;

  const uint8_t depth = (uint8_t)((next + ADS_FIFO_FRAMES - g_fifo_tail) % ADS_FIFO_FRAMES);
  if (depth > g_fifo_peak) {
    g_fifo_peak = depth;
  }
}

// Each byte of a register command needs a tSDECODE gap after it - 4 tCLK, about 2 us at
// the internal 2.048 MHz oscillator. Without the gap, writes fail silently.
inline void reg_byte(uint8_t value) {
  g_config.spi->transfer(value);
  delayMicroseconds(2);
}

void send_command(uint8_t cmd) {
  const SpiLock lock;
  g_config.spi->beginTransaction(g_reg_spi);
  cs_low();
  reg_byte(cmd);
  cs_high();
  g_config.spi->endTransaction();
}

}  // namespace

uint8_t ads_read_register(uint8_t reg) {
  const SpiLock lock;
  g_config.spi->beginTransaction(g_reg_spi);
  cs_low();
  reg_byte(CMD_RREG | (reg & 0x1F));
  reg_byte(0x00);  // one register
  const uint8_t value = g_config.spi->transfer(0x00);
  cs_high();
  g_config.spi->endTransaction();
  return value;
}

void ads_write_register(uint8_t reg, uint8_t value) {
  const SpiLock lock;
  g_config.spi->beginTransaction(g_reg_spi);
  cs_low();
  reg_byte(CMD_WREG | (reg & 0x1F));
  reg_byte(0x00);  // one register
  reg_byte(value);
  cs_high();
  g_config.spi->endTransaction();
}

// The table holds the BOOT value of every register. After boot the bias tap set belongs to
// the supervisor, so rewriting the table's value would put all four taps back on the chip
// while g_bias_mask still said one - and apply_bias_mask() early-returns on an unchanged
// value, so nothing would ever correct it. REFERENCE.md, "The table is the boot value".
static uint8_t live_value(const Ads1299Reg &rv) {
  if (rv.reg == REG_BIAS_SENSP || rv.reg == REG_BIAS_SENSN) {
    return g_bias_mask;
  }
  return rv.value;
}

AdsResult ads_verify_registers() {
  for (uint8_t attempt = 0; attempt < 2; attempt++) {
    for (uint8_t i = 0; i < g_config.table_len; i++) {
      ads_write_register(g_config.table[i].reg, live_value(g_config.table[i]));
    }

    bool ok = true;
    for (uint8_t i = 0; i < g_config.table_len; i++) {
      const Ads1299Reg &rv = g_config.table[i];
      const uint8_t want = live_value(rv);
      const uint8_t got = ads_read_register(rv.reg);
      if (got != want) {
        LOG("ads: register 0x%02X reads 0x%02X, wrote 0x%02X", rv.reg, got, want);
        ok = false;
      }
    }
    if (ok) {
      return ADS_OK;
    }

    // The remedy the notes give: drop register traffic to the fallback clock and retry.
    if (attempt == 0) {
      LOG("ads: read-back disagreed, retrying register traffic at %lu Hz",
          (unsigned long)g_config.reg_hz);
      g_reg_spi = SPISettings(g_config.reg_hz, MSBFIRST, SPI_MODE1);
    }
  }
  return ADS_ERR_READBACK;
}

AdsResult ads_begin(const Ads1299Config &config) {
  g_config = config;
  g_data_spi = SPISettings(g_config.data_hz, MSBFIRST, SPI_MODE1);
  g_reg_spi = SPISettings(g_config.data_hz, MSBFIRST, SPI_MODE1);

  // The control pins first. They should have pull-downs, so the part is held in reset and
  // powered down until this runs - nothing of the front end wakes up as a side effect of
  // the processor booting.
  pinMode(g_config.pwdn_pin, OUTPUT);
  digitalWrite(g_config.pwdn_pin, LOW);
  pinMode(g_config.reset_pin, OUTPUT);
  digitalWrite(g_config.reset_pin, LOW);
  pinMode(g_config.start_pin, OUTPUT);
  digitalWrite(g_config.start_pin, LOW);
  pinMode(g_config.drdy_pin, INPUT);

  // Chip select idles high.
  pinMode(g_config.cs_pin, OUTPUT);
  digitalWrite(g_config.cs_pin, HIGH);

  // Step 1: SPI pins high-impedance while the rails come up.
  delay(g_config.rails_settle_ms);
  // end() before begin(): SPIClass::begin() sets its `initialized` flag before calling
  // nrfx_spim_init and ignores the result, so one init that loses the instance to another
  // library is permanent - the peripheral is left enabled with its PSELs disconnected and
  // every transfer here then waits for a clock that cannot exist. end() runs
  // nrfx_spim_uninit (safe when it was never initialised) and clears the flag, so the
  // begin() below always really configures the pins. ../swd_flasher/docs/handoff.md, "The SPI init trap".
  g_config.spi->end();
  g_config.spi->begin();

  // Step 2: PWDN and RESET high, then wait for VCAP1. SBAS499C 11.1 wants tPOR (128 ms)
  // and VCAP1 above 1.1 V, whichever is longer.
  digitalWrite(g_config.pwdn_pin, HIGH);
  digitalWrite(g_config.reset_pin, HIGH);
  g_pwdn_up_ms = millis();
  delay(g_config.powerup_ms);

  // Step 3: the reset pulse, then stop read-data-continuous so registers can be read.
  digitalWrite(g_config.reset_pin, LOW);
  delayMicroseconds(4);
  digitalWrite(g_config.reset_pin, HIGH);
  delayMicroseconds(20);
  send_command(CMD_SDATAC);
  delayMicroseconds(10);

  const uint8_t id = ads_read_register(REG_ID);
  if ((id & 0x1F) != 0x1E) {
    LOG("ads: ID reads 0x%02X, expected low five bits 0x1E", id);
    return ADS_ERR_ID;
  }
  LOG("ads: ID 0x%02X", id);

  // Step 4: the reference, then its settling time.
  ads_write_register(REG_CONFIG3, g_config.config3);
  delay(g_config.reference_ms);

  // The bias tap set must be seeded from the TABLE before the table is applied.
  // ads_verify_registers() writes live_value() for BIAS_SENSP/N, which returns
  // g_bias_mask - and at this point that is still its file-scope default. So the chip
  // was written with the default while the line further down then set g_bias_mask to
  // what the montage asked for, leaving the two permanently disagreeing: observed
  // 2026-12-03 with `bias` reporting 0x03 (CH1 CH2) while `reg` read 0x0F on silicon,
  // i.e. the loop was tapping CH3 and CH4 with nothing on them. live_value() itself is
  // correct and deliberate - see "The table is the boot value" - it just must not run
  // before g_bias_mask means anything.
  g_bias_mask = table_value(REG_BIAS_SENSP, g_bias_mask);

  // Step 5: the rest of the table, and read it back.
  const AdsResult verified = ads_verify_registers();
  if (verified != ADS_OK) {
    return verified;
  }

  // NOT recomputed from a channel count here. That assumed the fitted rows were 0..N-1
  // contiguous, so a montage of {0, 1, 4, 5} would have tapped rows 0-3. The table's
  // value, seeded above, is the one source of truth and it is built from the montage's
  // actual rows (EEG_MONTAGE_MASK in src/config.h). The supervisor's limit,
  // bias_allowed, is the same mask for the same reason.

  char gains[48];
  int at = 0;
  for (uint8_t ch = 0; ch < ADS1299_CHANNELS && at < (int)sizeof(gains) - 5; ch++) {
    at += snprintf(gains + at, sizeof(gains) - (size_t)at, ch == 0 ? "%u" : "/%u",
                   g_config.gain ? g_config.gain[ch] : 1u);
  }
  LOG("ads: configured, gains %s, bias set 0x%02X", gains, g_bias_mask);
  return ADS_OK;
}

AdsResult ads_start_stream() {
  g_drdy_count = 0;
  g_bad_status = 0;
  g_missed = 0;
  g_fifo_head = 0;
  g_fifo_tail = 0;
  g_fifo_peak = 0;

  // The rail watch describes ONE register configuration. ads_self_test_rails(),
  // ads_self_test_signal() and ads_read_bias_drive() each stream briefly with the MUX
  // moved - MVDD tap, test signal, BIAS_MEAS - and leave bits behind that describe a
  // configuration which no longer exists. Judging a channel on those is the same
  // incomparable-measurement error as reading a phantom with the socket jumper still in,
  // so a fresh stream starts the watch clean.
  g_offrange_seen = 0;
  // And the first supervisory decision lands a full second into THIS stream, rather than
  // immediately on whatever the clock happened to read when the last one ended.
  g_bias_last_ms = millis();

  // RDATAC before the interrupt is attached: the handler clocks the chip, so it must not
  // run until the chip is actually in continuous read mode. One DRDY may pass unread in
  // between, which costs a single sample and nothing else.
  digitalWrite(g_config.start_pin, HIGH);
  send_command(CMD_RDATAC);
  g_streaming = true;
  attachInterrupt(g_config.drdy_pin, drdy_isr, FALLING);

  // First DRDY after tSETTLE. Allow a few sample periods before giving up.
  const uint32_t deadline = millis() + g_config.settle_ms + 40;
  while (millis() < deadline) {
    if (g_drdy_count > 0) {
      return ADS_OK;
    }
    delay(1);
  }

  LOG("ads: no DRDY after tSETTLE");
  ads_stop_stream();
  return ADS_ERR_NO_DRDY;
}

void ads_stop_stream() {
  detachInterrupt(g_config.drdy_pin);
  g_streaming = false;  // before any register traffic: the handler owns the bus until here
  send_command(CMD_SDATAC);
  digitalWrite(g_config.start_pin, LOW);
  send_command(CMD_STOP);
  // The supervisor returns early when not streaming, so without this the bits from the
  // last window would sit here and be acted on at the start of the next one.
  g_offrange_seen = 0;
  // PWDN stays high between streams: dropping it means another wait for VCAP1 and
  // another baseline hold-off.
}

bool ads_streaming() { return g_streaming; }

bool ads_read_frame(AdsFrame *out) {
  if (!g_streaming || out == nullptr) {
    return false;
  }
  const uint8_t tail = g_fifo_tail;
  if (tail == g_fifo_head) {
    return false;  // nothing new since the last call
  }
  *out = g_fifo[tail];
  g_fifo_tail = (uint8_t)((tail + 1u) % ADS_FIFO_FRAMES);
  return true;
}

uint32_t ads_bad_status_count() { return g_bad_status; }
uint32_t ads_missed_count() { return g_missed; }
uint8_t ads_fifo_peak() { return g_fifo_peak; }
uint8_t ads_fifo_size() { return ADS_FIFO_FRAMES; }

float ads_to_microvolts_at(int32_t raw, uint8_t gain) {
  return (float)raw * (4.5e6f / (float)(gain ? gain : 1) / 8388607.0f);
}

float ads_to_microvolts(int32_t raw, uint8_t channel) {
  const uint8_t gain =
      (g_config.gain && channel < ADS1299_CHANNELS) ? g_config.gain[channel] : 1;
  return ads_to_microvolts_at(raw, gain);
}

bool ads_settled_for_baseline() {
  return g_pwdn_up_ms != 0 && (millis() - g_pwdn_up_ms) >= g_config.baseline_holdoff_ms;
}

AdsResult ads_self_test_rails(float *mv_a_out, float *mv_b_out) {
  const bool was_streaming = g_streaming;
  if (was_streaming) {
    ads_stop_stream();
  }

  // Gain 1, MUX 011 (MVDD) on both. Which supply that taps depends on the channel: on a
  // split supply one reads (AVDD + AVSS)/2, near 0 V, and the other DVDD/4. MUX 100 would
  // be the temperature sensor, which is not what this test is for.
  const uint8_t a = g_config.rails_test_channel_a;
  const uint8_t b = g_config.rails_test_channel_b;
  ads_write_register(REG_CH1SET + a, CHSET_GAIN1_MVDD);
  ads_write_register(REG_CH1SET + b, CHSET_GAIN1_MVDD);
  AdsResult result = ads_start_stream();
  if (result != ADS_OK) {
    ads_verify_registers();
    return result;
  }

  // Average a few frames: one sample of a supply tap is noise.
  double sum_a = 0, sum_b = 0;
  uint32_t taken = 0;
  const uint32_t deadline = millis() + 200;
  while (taken < 16 && millis() < deadline) {
    AdsFrame frame;
    if (ads_read_frame(&frame)) {
      sum_a += frame.ch[a];
      sum_b += frame.ch[b];
      taken++;
    }
  }
  ads_stop_stream();

  if (taken == 0) {
    ads_verify_registers();
    return ADS_ERR_NO_DRDY;
  }

  // Gain 1 here, whatever the table says, so scale by hand.
  const float per_count = 4.5e6f / 1.0f / 8388607.0f;  // uV per count
  if (mv_a_out) *mv_a_out = (float)(sum_a / taken) * per_count / 1000.0f;
  if (mv_b_out) *mv_b_out = (float)(sum_b / taken) * per_count / 1000.0f;

  result = ads_verify_registers();
  if (was_streaming && result == ADS_OK) {
    result = ads_start_stream();
  }
  return result;
}

// Route the internal +/-1.875 mV 0.98 Hz square wave to every channel the register table
// leaves powered up, or put the table back. Exposed separately from ads_self_test_signal
// so a caller can stream *through* it: frames arriving proves the path, but only a known
// amplitude proves the gain chain and ads_to_microvolts. A square wave's RMS equals its
// amplitude, so every live channel should read about 1875 uV whatever its gain.
AdsResult ads_test_signal_route(bool on) {
  if (!on) {
    return ads_verify_registers();  // rewrites the table, so CONFIG2 and every MUX go back
  }
  ads_write_register(REG_CONFIG2, 0xD0);
  for (uint8_t ch = 0; ch < ADS1299_CHANNELS; ch++) {
    const uint8_t base = table_value(REG_CH1SET + ch, CHSET_PD);
    if (base & CHSET_PD) {
      continue;  // powered down in the table: leave it that way
    }
    ads_write_register(REG_CH1SET + ch, (uint8_t)((base & 0xF0) | CHSET_MUX_TEST));
  }
  return ADS_OK;
}

AdsResult ads_short_inputs_route(bool on, uint8_t gain) {
  if (g_streaming) {
    return ADS_ERR_BUSY;
  }
  if (!on) {
    return ads_verify_registers();  // rewrites the table, so every MUX and gain goes back
  }
  uint8_t code = 0xFF;  // 0xFF: keep whatever gain the table gives each channel
  if (gain != 0) {
    switch (gain) {
      case 1:  code = 0x00; break;
      case 2:  code = 0x10; break;
      case 4:  code = 0x20; break;
      case 6:  code = 0x30; break;
      case 8:  code = 0x40; break;
      case 12: code = 0x50; break;
      case 24: code = 0x60; break;
      default: return ADS_ERR_GAIN;
    }
  }
  for (uint8_t ch = 0; ch < ADS1299_CHANNELS; ch++) {
    const uint8_t base = table_value(REG_CH1SET + ch, CHSET_PD);
    if (base & CHSET_PD) {
      continue;  // powered down in the table: leave it that way
    }
    const uint8_t keep = (code == 0xFF) ? (uint8_t)(base & 0xF0)
                                        : (uint8_t)((base & CHSET_PD) | code);
    ads_write_register(REG_CH1SET + ch, (uint8_t)(keep | CHSET_MUX_SHORT));
  }
  return ADS_OK;
}

AdsResult ads_self_test_signal() {
  const bool was_streaming = g_streaming;
  if (was_streaming) {
    ads_stop_stream();
  }

  // +/-1.875 mV at 0.98 Hz, internally generated. Every channel the table does not have
  // powered down gets MUX 101 at the gain the table already gives it.
  ads_write_register(REG_CONFIG2, 0xD0);
  for (uint8_t ch = 0; ch < ADS1299_CHANNELS; ch++) {
    const uint8_t base = table_value(REG_CH1SET + ch, CHSET_PD);
    if (base & CHSET_PD) {
      continue;  // powered down in the table: leave it that way
    }
    ads_write_register(REG_CH1SET + ch, (uint8_t)((base & 0xF0) | CHSET_MUX_TEST));
  }

  AdsResult result = ads_start_stream();
  if (result == ADS_OK) {
    delay(1200);  // a bit over one cycle of the 0.98 Hz square wave
    ads_stop_stream();
  }

  const AdsResult restored = ads_verify_registers();
  if (restored != ADS_OK) {
    return restored;
  }
  if (was_streaming && result == ADS_OK) {
    result = ads_start_stream();
  }
  return result;
}

AdsResult ads_lead_off_begin_custom(uint8_t sensp, uint8_t sensn) {
  const uint8_t loff = ads_read_register(REG_LOFF);
  if ((loff & 0x03) != (g_config.lead_off_current_code & 0x03)) {
    LOG("ads: LOFF reads 0x%02X - refusing a lead-off step at that current", loff);
    return ADS_ERR_READBACK;
  }
  ads_write_register(REG_LOFF_SENSP, sensp);
  ads_write_register(REG_LOFF_SENSN, sensn);
  return ADS_OK;
}

AdsResult ads_lead_off_begin() {
  return ads_lead_off_begin_custom(g_config.lead_off_sensp, 0x00);
}

void ads_lead_off_end() {
  // No injection during a measurement, so both registers are cleared beforehand.
  ads_write_register(REG_LOFF_SENSP, 0x00);
  ads_write_register(REG_LOFF_SENSN, 0x00);
}


// Register writes need read-data-continuous off, so stop, write, and start again.
static void apply_bias_mask(uint8_t next) {
  if (next == g_bias_mask) {
    return;
  }
  g_bias_mask = next;
  const bool was_streaming = g_streaming;
  if (was_streaming) {
    send_command(CMD_SDATAC);
    delayMicroseconds(10);
  }
  ads_write_register(REG_BIAS_SENSP, g_bias_mask);
  ads_write_register(REG_BIAS_SENSN, g_bias_mask);
  if (was_streaming) {
    send_command(CMD_RDATAC);
  }
  LOG("ads: bias set now 0x%02X", g_bias_mask);
}

static uint8_t bias_limit() {
  return g_config.bias_allowed;
}

// Writes CONFIG3 with PD_BIAS (bit 2) forced low or restored to the configured value.
static void set_bias_power(bool on) {
  const uint8_t value = on ? g_config.config3 : (uint8_t)(g_config.config3 & ~0x04u);
  const bool was_streaming = g_streaming;
  if (was_streaming) {
    send_command(CMD_SDATAC);
    delayMicroseconds(10);
  }
  ads_write_register(REG_CONFIG3, value);
  if (was_streaming) {
    send_command(CMD_RDATAC);
  }
}

void ads_bias_exclude(uint8_t channel, bool exclude) {
  if (channel >= ADS1299_CHANNELS || ((1u << channel) & bias_limit()) == 0) {
    return;  // only the fitted montage's channels are in the bias loop
  }
  const uint8_t bit = (uint8_t)(1u << channel);
  const uint8_t next =
      exclude ? (uint8_t)(g_bias_mask & ~bit) : (uint8_t)(g_bias_mask | bit);
  if (next == 0) {
    // Never let the set go empty: with no channel driving it the bias amplifier has no
    // reference at all.
    LOG("ads: refusing to empty the bias set");
    return;
  }
  apply_bias_mask(next);
}

uint8_t ads_bias_mask() { return g_bias_mask; }

AdsResult ads_read_bias_drive(float *mv_out) {
  if (g_streaming) {
    return ADS_ERR_BUSY;  // the caller owns the stream; do not reconfigure under it
  }
  // BIASIN is strapped to BIASOUT on this board for exactly this: netlist section 5,
  // "CH8 can then read the bias drive with BIAS_MEAS". BIAS_MEAS routes it to whichever
  // channel sits at MUX 010 (SBAS499C 9.6.1.5 and Table 15).
  const uint8_t ch8_saved = ads_read_register(REG_CH8SET);
  const uint8_t cfg_saved = ads_read_register(REG_CONFIG3);

  ads_write_register(REG_CH8SET, 0x02);  // PD low, gain 1, MUX 010
  ads_write_register(REG_CONFIG3, (uint8_t)(cfg_saved | 0x10u));  // BIAS_MEAS

  AdsResult result = ads_start_stream();
  double sum = 0.0;
  uint32_t n = 0;
  if (result == ADS_OK) {
    const uint32_t until = millis() + 200;
    while (millis() < until) {
      AdsFrame frame;
      if (ads_read_frame(&frame)) {
        sum += (double)ads_to_microvolts(frame.ch[7], 7);
        n++;
      }
    }
    ads_stop_stream();
  }

  ads_write_register(REG_CONFIG3, cfg_saved);
  ads_write_register(REG_CH8SET, ch8_saved);

  if (result != ADS_OK) {
    return result;
  }
  if (n == 0) {
    return ADS_ERR_NO_DRDY;
  }
  if (mv_out) {
    *mv_out = (float)(sum / (double)n) / 1000.0f;
  }
  return ADS_OK;
}

void ads_bias_auto() {
  g_bias_pinned = false;
  LOG("ads: bias set back under the supervisor");
}

bool ads_bias_pinned() {
  return g_bias_pinned;
}

bool ads_bias_set_mask(uint8_t mask) {
  const uint8_t next = (uint8_t)(mask & bias_limit());
  if (next == 0) {
    LOG("ads: bias set must hold at least one channel inside 0x%02X", bias_limit());
    return false;
  }
  apply_bias_mask(next);
  g_bias_pinned = true;
  return true;
}

void ads_bias_recover() {
  if (g_bias_bounce_until != 0) {
    return;  // already bouncing
  }
  set_bias_power(false);
  g_bias_bounce_until = millis() + 1000;
  g_offrange_seen = 0;
  LOG("ads: PD_BIAS low for 1 s");
}

void ads_bias_supervise() {
  const uint32_t now = millis();

  // Finish a bounce started earlier. Non-blocking on purpose: a 1 s stall in loop() would
  // cost samples and starve the console.
  if (g_bias_bounce_until != 0) {
    if ((int32_t)(now - g_bias_bounce_until) < 0) {
      return;
    }
    g_bias_bounce_until = 0;
    set_bias_power(true);
    g_offrange_seen = 0;
    g_bias_last_ms = now;
    LOG("ads: PD_BIAS back on, bias set 0x%02X", g_bias_mask);
    return;
  }

  // An in-flight bounce is finished above whatever happens, because leaving PD_BIAS low
  // would shut the bias amplifier off altogether. Past that, a pinned set is not ours.
  if (g_bias_pinned) {
    return;
  }

  // The rail watch only fills while frames arrive, so there is nothing to judge otherwise.
  if (!g_streaming || (now - g_bias_last_ms) < 1000) {
    return;
  }
  g_bias_last_ms = now;

  const uint8_t limit = bias_limit();
  const uint8_t offrange = (uint8_t)(g_offrange_seen & limit);
  g_offrange_seen = 0;
  if (offrange != 0) {
    LOG("ads: supervise - off-range 0x%02X of tapped 0x%02X", offrange, limit);
  }

  if (offrange == limit) {
    LOG("ads: every tapped channel off-range");
    ads_bias_recover();
    return;
  }

  // Recomputed from scratch each second, so this both drops a channel that has gone
  // off-range and restores one that has come back.
  apply_bias_mask((uint8_t)(limit & ~offrange));
}

const char *ads_result_name(AdsResult result) {
  switch (result) {
    case ADS_OK: return "ok";
    case ADS_ERR_ID: return "wrong ID";
    case ADS_ERR_READBACK: return "register read-back";
    case ADS_ERR_NO_DRDY: return "no DRDY";
    case ADS_ERR_BUSY: return "busy, a stream is running";
    case ADS_ERR_GAIN: return "not a gain the PGA has (1, 2, 4, 6, 8, 12, 24)";
  }
  return "?";
}
