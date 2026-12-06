// Every GPIO on the crown test rig. This is the breadboard ESP32 rig, not BC-EYE,
// which is an nRF board with its own map in hardware/electronics/gpio-allocation.md.
#pragma once

// E-ink. SCL is the SPI clock and SDA is MOSI: the header labels are not I2C.
constexpr int PIN_EINK_SCK = 14;
constexpr int PIN_EINK_MOSI = 32;
constexpr int PIN_EINK_RST = 33;
constexpr int PIN_EINK_DC = 25;
constexpr int PIN_EINK_CS = -1;   // Tied to GND on the rig.
constexpr int PIN_EINK_BUSY = 34; // Input only, fine for BUSY.

// Servo signals. Servo 2 on GPIO 12 is deliberate. It is a boot strapping pin that
// sets flash voltage at reset, so never add a pull-up to it. If the board boot-loops
// or prints "flash read err", unplug servo 2's signal and retest; the fix is GPIO 13.
constexpr int PIN_SERVO_1 = 26;
constexpr int PIN_SERVO_2 = 12;
constexpr int PIN_SERVO_3 = 17;
constexpr int PIN_SERVO_4 = 5; // Strapping pin, OK for a servo signal.

// AD8232. OUT is on ADC1 so it keeps working if Wi-Fi is ever turned on.
constexpr int PIN_AD8232_OUT = 39; // VN, input only.
constexpr int PIN_AD8232_LO_PLUS = 18;
constexpr int PIN_AD8232_LO_MINUS = 19;
constexpr int PIN_AD8232_SDN = 22; // HIGH runs, LOW sleeps.
