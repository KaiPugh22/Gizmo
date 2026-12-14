// The main I2C bus, shared by U22 (the PCA9685 servo/stone driver) and U16 (the IMU).
//
// It is started once, in main.cpp's start_parts(), before either part is set up, so neither
// part's file has to know about the other. Starting it means two things: first free the bus if
// a part was left holding SDA low (an nRF reset does not reset the parts on the bus), then hand
// the pins to the Wire library at 400 kHz.
#pragma once

// Purpose: free a stuck bus, then start Wire at 400 kHz on PIN_I2C_SDA / PIN_I2C_SCL.
// Inputs:  none.  Outputs: the Wire library is ready for the PCA9685 and the IMU.
void i2c_bus_begin();
