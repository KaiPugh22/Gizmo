// TI ADS1299, an eight-channel 24-bit biopotential front end on SPI.
//
// Ours, written from the data sheet - SBAS499C, and the section numbers quoted below are
// its. No other ADS1299 code is in it; see ../../../CREDITS.md.
//
// The montage is the caller's: which channel is which electrode, what gain each runs at,
// which are in the bias loop and which are powered down all arrive in the register table
// through Ads1299Config. What this driver owns is the part - its start-up order, its
// timing requirements, and getting every conversion off it.
//
// Three things here are deliberately not the shortcuts in common circulation, and each one
// is a silent failure if skipped:
//
//  * VCAP1 has to reach 1.1 V before the reset pulse (SBAS499C 11.1), which with 100 uF
//    through the internal 9.8 k is seconds, not the delay(50) that widely-copied code
//    uses and that works by luck.
//  * Every byte of a register command needs a tSDECODE gap after it - about 2 us at the
//    internal oscillator. Without it, in mode 1 above roughly 4 MHz, writes fail silently.
//  * Registers are read back after they are written, and register traffic drops to
//    reg_hz once if the read-back disagrees.
//
// DRDY is served from an interrupt that does the SPI read and queues the frame. This is
// not an optimisation: the part has no FIFO, a conversion not read before the next DRDY is
// gone, and any caller that computes something between reads would lose samples and
// quietly stretch its own timebase. Reading SPI in an interrupt is safe where the SPI
// instance is initialised with no handler, so transfer() is a busy wait on DMA, and where
// nothing else touches that instance while a stream runs.
#pragma once

#include <Arduino.h>
#include <SPI.h>
#include <stdint.h>

// Properties of the part, not of any board.
constexpr uint8_t ADS1299_CHANNELS = 8;
constexpr uint8_t ADS1299_FRAME_BYTES = 3 + 3 * ADS1299_CHANNELS;  // status + 8 channels

// One entry of the register table the caller supplies. LOFF_STATP, LOFF_STATN and GPIO
// must not appear in it: the first two are status rather than settings, and GPIO reads
// back its pins' actual levels, so none of the three can be read-back checked.
struct Ads1299Reg {
  uint8_t reg;
  uint8_t value;
};

struct Ads1299Config {
  // Control pins. All of RESET, PWDN and START should have pull-downs so the part stays
  // in reset until this driver runs.
  int cs_pin = -1;
  int drdy_pin = -1;
  int reset_pin = -1;
  int pwdn_pin = -1;
  int start_pin = -1;

  // The bus. Mode 1, and data_hz must stay at or below about 4 MHz for register traffic
  // to decode; reg_hz is the fallback tried once if a read-back disagrees.
  SPIClass *spi = &SPI;
  uint32_t data_hz = 4000000;
  uint32_t reg_hz = 2000000;

  // Timings, in milliseconds. powerup_ms is the wait for VCAP1 and depends on the
  // capacitor fitted; reference_ms is the internal reference's settling time, which is
  // 150 ms with 10 uF and longer with more.
  uint32_t rails_settle_ms = 50;
  uint32_t powerup_ms = 3000;
  uint32_t reference_ms = 200;
  uint32_t settle_ms = 16;
  // No baseline until this long after PWDN rose, however settled the part looks.
  uint32_t baseline_holdoff_ms = 10000;

  // The montage. CONFIG3 is written first and on its own, because the reference needs its
  // settling time before anything else is believable.
  uint8_t config3 = 0xEC;
  const Ads1299Reg *table = nullptr;
  uint8_t table_len = 0;
  // Per-channel gain, in channel order, for ads_to_microvolts(). Eight entries.
  const uint8_t *gain = nullptr;

  // Which channels may be in the bias loop, as a BIAS_SENSP/N mask. The supervisor never
  // taps a channel outside it, and ads_bias_set_mask() and ads_bias_exclude() will not
  // touch one. A mask and not a count of low channels, because a fitted montage need not
  // be contiguous: the caller's README, "The reference is the left mastoid".
  uint8_t bias_allowed = 0x0F;

  // Lead-off: the LOFF_SENSP mask to raise for an impedance step, and the current code
  // that LOFF must already hold for one to be allowed at all. Code 0x02 is 6 nA AC; the
  // 6 uA and 24 uA codes are refused, because 6 uA across a 100 k leg is 0.6 V.
  uint8_t lead_off_sensp = 0x3F;
  uint8_t lead_off_current_code = 0x02;

  // The two channels the rail self-test taps, as channel indices. On a split supply the
  // first reads (AVDD + AVSS)/2 and the second DVDD/4.
  uint8_t rails_test_channel_a = 0;
  uint8_t rails_test_channel_b = 2;
};

struct AdsFrame {
  uint32_t seq;      // frames since the stream started
  uint32_t t_us;     // micros() at the DRDY edge
  uint32_t status;   // 24-bit status word; the top nibble must be 0xC
  int32_t ch[ADS1299_CHANNELS];  // sign-extended 24-bit counts
};

enum AdsResult : uint8_t {
  ADS_OK = 0,
  ADS_ERR_ID,         // the ID register did not read 0x1E in its low five bits
  ADS_ERR_READBACK,   // a register did not hold what was written
  ADS_ERR_NO_DRDY,    // no DRDY after tSETTLE
  ADS_ERR_BUSY,       // a stream is running and the call would reconfigure under it
  ADS_ERR_GAIN,       // not a gain the PGA has
};

// The whole start-up: rails settle, PWDN and RESET high, the wait for VCAP1, the reset
// pulse, the ID check, CONFIG3 and its settling time, then the table and a read-back.
// Leaves the part converting but not streaming. Blocking, and takes seconds - it is meant
// to run once at boot, inside whatever hold-off keeps other loads quiet.
AdsResult ads_begin(const Ads1299Config &config);

// Write the table again and compare every register in it. Falls back to reg_hz register
// traffic if the first attempt disagrees.
AdsResult ads_verify_registers();

// START high, then RDATAC. Waits tSETTLE and confirms a first DRDY.
AdsResult ads_start_stream();
void ads_stop_stream();
bool ads_streaming();

// Pops the oldest queued frame, or returns false when there is nothing new. Cheap: the
// interrupt already did the SPI read, so this stays correct even when the caller has been
// busy for several sample periods.
bool ads_read_frame(AdsFrame *out);

// Counts of frames whose status word did not start with 0xC and of conversions lost
// because the queue was full when DRDY fired. Both should stay at zero; either moving
// means the sample path is losing data.
uint32_t ads_bad_status_count();
uint32_t ads_missed_count();

// The deepest the DRDY queue has been, and how big it is. A peak close to the size means
// the caller is only just keeping up and is about to start losing samples.
uint8_t ads_fifo_peak();
uint8_t ads_fifo_size();

// 4.5 / gain / (2^23 - 1) volts per count: 0.134 uV at gain 4, 0.067 at gain 8.
float ads_to_microvolts(int32_t raw, uint8_t channel);

// The same, at a gain given explicitly rather than the channel's configured one. Needed
// wherever a test has overridden the gain: converting at the configured gain instead would
// misreport the result by the ratio of the two.
float ads_to_microvolts_at(int32_t raw, uint8_t gain);

// True once baseline_holdoff_ms has passed since PWDN rose.
bool ads_settled_for_baseline();

// Self-test with the electrodes unplugged: gain 1 with MVDD on the two channels named in
// the config, a stand-in for a rail check where no power-good signal is available.
// Restores the table afterwards.
AdsResult ads_self_test_rails(float *mv_a_out, float *mv_b_out);

// The internal test signal at +/-1.875 mV, 0.98 Hz, on every channel the table does not
// have powered down - at whatever gain the table gives that channel. Restores the table.
AdsResult ads_self_test_signal();

// Hold the internal test signal on across a stream, so amplitudes can be checked and not
// just frame delivery. Pass false to put the register table back.
AdsResult ads_test_signal_route(bool on);

// Every live channel's PGA inputs tied to the internal short, at `gain` - 1, 2, 4, 6, 8,
// 12 or 24, or 0 to keep each channel's configured gain. This is the datasheet's own noise
// condition: nothing outside the part can reach the amplifier, so what comes out is the
// part and its supply and nothing else. A channel powered down in the table stays down.
// Pass false to put the table back. Refuses while a stream is running.
//
// A caller must NOT tick ads_bias_supervise() while this is routed: with the inputs
// shorted every channel reads near zero, so nothing looks off-range and the supervisor
// would silently restore every tap it had dropped.
AdsResult ads_short_inputs_route(bool on, uint8_t gain);

// Lead-off impedance. Refuses unless LOFF already holds the configured current code. Any
// series resistance in the electrode leg has to be subtracted from the result, and the
// whole thing needs calibrating per channel on a resistor phantom.
//
// Leaves LOFF_SENSP and LOFF_SENSN cleared, because no injection is allowed during a
// measurement.
AdsResult ads_lead_off_begin();

// The two-step form. A referential montage wants the electrodes injected together and then
// the reference electrode on its own: hardware/electronics/external-designs-review.md, "Lead-off and
// bias management", and SBAS499C 9.3.2.5 ("only use one lead-off current source with the
// reference electrode").
AdsResult ads_lead_off_begin_custom(uint8_t sensp, uint8_t sensn);
void ads_lead_off_end();

// Take a railed or lead-off-flagged channel out of the bias loop, and put it back when it
// recovers. A lifted electrode on a tapped channel drags the bias amplifier and can take
// every channel with it, which is the rule external-designs-review asks for. Never lets
// the set go empty.
//
// NOTE: written and compiled, but nothing calls it yet - no code watches LOFF_STATP /
// LOFF_STATN or a railed channel and decides to act. So the rule is implemented here and
// not yet enforced anywhere. See README.md, "Known gaps".
void ads_bias_exclude(uint8_t channel, bool exclude);
uint8_t ads_bias_mask();

// Replaces the whole tap set, masked to the configured channels. Refuses an empty set.
// PINS the set: ads_bias_supervise() will not touch it again until ads_bias_auto(). An
// operator naming a tap set knows which electrodes are fitted, which the supervisor can
// only infer - and infers backwards when the fitted channel is the one that stands out.
bool ads_bias_set_mask(uint8_t mask);

// Hand the tap set back to the supervisor.
void ads_bias_auto();
bool ads_bias_pinned();

// Reads BIASOUT with the ADC itself, via the BIASIN strap and BIAS_MEAS on CH8, and
// restores CH8SET and CONFIG3 afterwards. Near mid-supply means the bias amplifier is in
// control; near a rail means it is not. Refuses while a stream is running.
AdsResult ads_read_bias_drive(float *mv_out);

// Call freely from loop(): rate-limited to 1 Hz internally, and does nothing unless a
// stream is running. Drops tapped channels that have gone off-range in the last second and
// restores those that have come back; if every tapped channel is off-range, bounces
// PD_BIAS instead. Rationale: software/firmware/bc_eye/README.md, "The bias supervisor".
//
// "Off-range" is 10% of full scale, NOT railed - an open electrode parks at a few hundred
// mV rather than pegging the PGA, so a rail test misses it. See ADS_OFFRANGE_RAW.
//
// IMPORTANT: it needs a stream to judge, so it must also be called from any loop that
// collects frames while blocking loop() - cmd_stream() does. A caller that blocks without
// calling it leaves the supervisor unreachable for the whole run.
void ads_bias_supervise();

// PD_BIAS low for 1 s, then back to the configured CONFIG3. Non-blocking: the bounce is
// finished by a later ads_bias_supervise() call.
void ads_bias_recover();

// Register-level access, for a console and the self-tests.
uint8_t ads_read_register(uint8_t reg);
void ads_write_register(uint8_t reg, uint8_t value);
const char *ads_result_name(AdsResult result);
