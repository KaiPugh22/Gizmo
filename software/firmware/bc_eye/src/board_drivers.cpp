// The two objects that cannot be built from a config struct, because GxEPD2 and SPIClass
// both want their pins at construction time.
#include "board_drivers.h"

#include <crown_log.h>
#include <math.h>

// ------------------------------------------------------------------------------- the IMU

namespace {
Adafruit_LSM6DS3TRC g_imu;
bool g_imu_ready = false;
}  // namespace

bool board_imu_begin() {
  pinMode(PIN_ACC_INT1, INPUT);
  // begin_I2C() checks WHO_AM_I, resets the part and turns on block data update.
  if (!g_imu.begin_I2C(LSM6DS3_ADDR, &Wire)) {
    LOG("imu: no LSM6DS3TR-C at 0x%02X", LSM6DS3_ADDR);
    return false;
  }
  g_imu.setAccelDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setAccelRange(LSM6DS_ACCEL_RANGE_2_G);
  g_imu.setGyroDataRate(LSM6DS_RATE_52_HZ);
  g_imu.setGyroRange(LSM6DS_GYRO_RANGE_250_DPS);
  g_imu_ready = true;
  LOG("imu: LSM6DS3TR-C at 0x%02X, 52 Hz, +/-2 g, +/-250 dps", LSM6DS3_ADDR);
  return true;
}

bool board_imu_read(ImuSample *out) {
  sensors_event_t accel, gyro, temp;
  if (!g_imu_ready || !g_imu.getEvent(&accel, &gyro, &temp)) {
    return false;
  }
  // Adafruit reports m/s^2 and rad/s; the reading thinks in g and degrees per second.
  out->ax_g = accel.acceleration.x / SENSORS_GRAVITY_STANDARD;
  out->ay_g = accel.acceleration.y / SENSORS_GRAVITY_STANDARD;
  out->az_g = accel.acceleration.z / SENSORS_GRAVITY_STANDARD;
  out->gx_dps = gyro.gyro.x / SENSORS_DPS_TO_RADS;
  out->gy_dps = gyro.gyro.y / SENSORS_DPS_TO_RADS;
  out->gz_dps = gyro.gyro.z / SENSORS_DPS_TO_RADS;
  return true;
}

float imu_movement_g(const ImuSample &s) {
  return fabsf(sqrtf(s.ax_g * s.ax_g + s.ay_g * s.ay_g + s.az_g * s.az_g) - 1.0f);
}

// ------------------------------------------------------------------------- the PCA9685

namespace {

constexpr uint16_t FULL_BIT = 0x1000;  // the full-on / full-off bit in LEDn_ON_H/OFF_H
constexpr uint16_t PWM_STEPS = 4096;   // counts per frame

Adafruit_PWMServoDriver g_pca(PCA9685_ADDR, Wire);
bool g_pca_outputs_enabled = false;

// Nine clocks with SDA released frees a part that is holding the line down mid-byte, which
// a reset of the nRF alone cannot do. Runs before Wire claims the pins.
void i2c_bus_clear() {
  pinMode(PIN_I2C_SDA, INPUT);
  pinMode(PIN_I2C_SCL, OUTPUT);
  if (digitalRead(PIN_I2C_SDA) == HIGH) {
    pinMode(PIN_I2C_SCL, INPUT);
    return;  // the bus is free
  }
  LOG("i2c: SDA stuck low, clocking the bus");
  for (uint8_t i = 0; i < 9 && digitalRead(PIN_I2C_SDA) == LOW; i++) {
    digitalWrite(PIN_I2C_SCL, LOW);
    delayMicroseconds(5);
    digitalWrite(PIN_I2C_SCL, HIGH);
    delayMicroseconds(5);
  }
  // Then a STOP: SDA rising while SCL is high.
  pinMode(PIN_I2C_SDA, OUTPUT);
  digitalWrite(PIN_I2C_SDA, LOW);
  delayMicroseconds(5);
  digitalWrite(PIN_I2C_SCL, HIGH);
  delayMicroseconds(5);
  pinMode(PIN_I2C_SDA, INPUT);
  delayMicroseconds(5);
  pinMode(PIN_I2C_SCL, INPUT);
}

bool write_channel(uint8_t channel, uint16_t on, uint16_t off) {
  return g_pca.setPWM(channel, on, off) == 0;
}

// Reset, 50 Hz, then every channel full-off and READ BACK: a write that silently failed
// here would be a servo twitching the moment the outputs go live.
bool pca9685_setup() {
  // General-call software reset: 0x06 to address 0x00 (PCA9685 datasheet 7.6). Adafruit's
  // reset() only sets MODE1's RESTART bit, which is not the same thing.
  Wire.beginTransmission(0x00);
  Wire.write(0x06);
  Wire.endTransmission();
  delay(10);

  if (!g_pca.begin()) {
    LOG("pca9685: no answer at 0x%02X", PCA9685_ADDR);
    return false;
  }
  g_pca.setOscillatorFrequency(25000000);
  g_pca.setOutputMode(true);  // totem pole, which servo inputs want
  g_pca.setPWMFreq((float)SERVO_FRAME_HZ);

  for (uint8_t ch = 0; ch < 16; ch++) {
    if (!write_channel(ch, 0, FULL_BIT)) {
      LOG("pca9685: channel %u would not take full-off", ch);
      return false;
    }
  }
  for (uint8_t ch = 0; ch < 16; ch++) {
    const uint16_t off = g_pca.getPWM(ch, true);
    if ((off & FULL_BIT) == 0) {
      LOG("pca9685: channel %u did not take full-off (OFF=0x%04X)", ch, off);
      return false;
    }
  }
  return true;
}

}  // namespace

bool pca9685_begin() {
  i2c_bus_clear();
  Wire.begin();
  Wire.setClock(400000);
  return pca9685_setup();
}

bool pca9685_reinit() { return pca9685_setup(); }

void pca9685_outputs_enable() {
  digitalWrite(PIN_PWM_OE, LOW);
  g_pca_outputs_enabled = true;
}

void pca9685_outputs_disable() {
  digitalWrite(PIN_PWM_OE, HIGH);
  g_pca_outputs_enabled = false;
}

bool pca9685_outputs_enabled() { return g_pca_outputs_enabled; }

bool pca9685_channel_full_off(uint8_t channel) { return write_channel(channel, 0, FULL_BIT); }
bool pca9685_channel_full_on(uint8_t channel) { return write_channel(channel, FULL_BIT, 0); }

bool pca9685_channel_pulse(uint8_t channel, uint16_t width_counts) {
  // Each channel's pulse starts at a different point in the frame (311 is coprime with
  // 4096, so they spread out), so the servos' current draws do not all land at once.
  const uint16_t on = (uint16_t)((channel * 311u) % PWM_STEPS);
  const uint16_t off = (uint16_t)((on + width_counts) % PWM_STEPS);
  return write_channel(channel, on, off);
}

uint16_t pca9685_angle_to_counts(int16_t degrees) {
  degrees = constrain(degrees, 0, 180);
  const uint32_t us = SERVO_MIN_US + ((uint32_t)(SERVO_MAX_US - SERVO_MIN_US) * degrees) / 180u;
  const uint32_t frame_us = 1000000u / SERVO_FRAME_HZ;
  return (uint16_t)((us * PWM_STEPS) / frame_us);
}

// ------------------------------------------------------------------- the panel's objects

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
