// The two objects that cannot be built from a config struct, because GxEPD2 and SPIClass
// both want their pins at construction time.
#include "board_drivers.h"

SPIClass board_epd_spi(NRF_SPIM1, PIN_SPI_EPD_MISO_PARK, PIN_SPI_EPD_SCK, PIN_SPI_EPD_MOSI);

CrownEpdDisplay board_epd_display(
    GxEPD2_290c_FPC7519(PIN_EPD_CS, PIN_EPD_DC, PIN_EPD_RST, PIN_EPD_BUSY));

// The ADS1299 register table. Every value is from hardware/electronics/external-designs-review.md,
// "ADS1299 register table and start-up (firmware)", whose comments say what each bit buys
// and which bits must never be set. That section also says why OpenBCI's initialize_ads()
// must not be ported: it closes SRB2, runs gain 24, breaks CH7's bipolar pair and would
// feed CH8's AVDD-tied inputs into the bias sum.
//
// LOFF_STATP, LOFF_STATN and GPIO are deliberately absent: the first two are status rather
// than settings, and GPIO reads back its pins' actual levels - the four ADS GPIOs go to
// floating test pads here - so none of the three can be read-back checked.
namespace {

const Ads1299Reg ADS_TABLE[] = {
    // 250 SPS, daisy off, CLK_EN 0 - no 2.048 MHz on TP5 beside the inputs.
    {0x01, 0x96},  // CONFIG1
    {0x02, 0xC0},  // CONFIG2: test signal off
    {0x04, 0x02},  // LOFF: 6 nA, AC at 31.2 Hz; only used in the impedance step
    {0x05, 0x20},  // CH1SET
    {0x06, 0x20},  // CH2SET
    {0x07, 0x20},  // CH3SET
    {0x08, 0x20},  // CH4SET
    {0x09, 0x20},  // CH5SET
    {0x0A, 0x20},  // CH6SET
    {0x0B, 0x40},  // CH7SET: gain 8, the bipolar gaze pair
    {0x0C, 0x81},  // CH8SET: powered down, input shorted
    // Boot value of the bias tap set, sized to the fitted montage for the same reason as
    // bias_allowed below. ads_bias_supervise() may narrow it further at run time.
    {0x0D, EEG_MONTAGE_MASK},  // BIAS_SENSP
    {0x0E, EEG_MONTAGE_MASK},  // BIAS_SENSN
    {0x0F, 0x00},  // LOFF_SENSP: off during readings
    {0x10, 0x00},  // LOFF_SENSN
    {0x11, 0x00},  // LOFF_FLIP
    {0x15, 0x00},  // MISC1: SRB1 open
    {0x16, 0x00},  // MISC2
    {0x17, 0x00},  // CONFIG4: continuous conversion, lead-off comparators off
};

}  // namespace

Ads1299Config board_ads1299_config() {
  Ads1299Config config;
  config.cs_pin = (int)PIN_ADS_CS;
  config.drdy_pin = (int)PIN_ADS_DRDY;
  config.reset_pin = (int)PIN_ADS_RESET;
  config.pwdn_pin = (int)PIN_ADS_PWDN;
  config.start_pin = (int)PIN_ADS_START;
  config.spi = &SPI;
  config.data_hz = ADS_SPI_HZ;
  config.reg_hz = ADS_SPI_REG_HZ;
  config.rails_settle_ms = ADS_RAILS_SETTLE_MS;
  config.powerup_ms = ADS_POWERUP_MS;
  config.reference_ms = ADS_REFERENCE_MS;
  config.settle_ms = ADS_SETTLE_MS;
  config.baseline_holdoff_ms = ADS_BASELINE_HOLDOFF_MS;
  // CONFIG3 is written first and on its own, because the internal reference needs its
  // 200 ms before anything else is believable.
  config.config3 = 0xEC;
  config.table = ADS_TABLE;
  config.table_len = (uint8_t)(sizeof(ADS_TABLE) / sizeof(ADS_TABLE[0]));
  config.gain = ADS_CHANNEL_GAIN;
  // Follows the fitted montage, not a constant. With EEG_MONTAGE_N = 1 and this left at
  // CH1-CH4 the supervisor taps all four, sees the three empty ones as off-range, bounces
  // PD_BIAS in a loop, and eventually drops the ONE real electrode in favour of three
  // dead ones. Observed 2026-12-03. The bias can only sense through channels that have
  // electrodes on them, which is exactly what the montage declares.
  //
  // The montage's own mask, not its count: the full montage is CH1, CH2 and CH4, because
  // CH3's electrode is the reference now, and a count of three would tap the empty CH3
  // and never CH4. README.md, "The reference is the left mastoid".
  config.bias_allowed = EEG_MONTAGE_MASK;
  // CH1 to CH6: every scalp and rim electrode once. Nothing on CH7 or CH8, because the
  // rim leads feed two pins each.
  config.lead_off_sensp = 0x3F;
  config.lead_off_current_code = 0x02;
  // CH1 reads (AVDD + AVSS)/2, near 0 V on a +/-2.5 V pair; CH3 reads DVDD/4, near
  // 0.825 V off 3.3 V. Those are the two numbers the notes expect.
  config.rails_test_channel_a = 0;
  config.rails_test_channel_b = 2;
  return config;
}
