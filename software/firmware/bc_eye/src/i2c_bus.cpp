#include "i2c_bus.h"

#include <Arduino.h>
#include <Wire.h>
#include <crown_log.h>

#include "board_pins.h"

namespace {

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

}  // namespace

void i2c_bus_begin() {
  i2c_bus_clear();
  Wire.begin();
  Wire.setClock(400000);
}
