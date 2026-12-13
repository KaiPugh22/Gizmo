// Host stand-in for the two Arduino calls actuators.cpp makes. A fake clock the test winds on.
#pragma once
#include <stdint.h>
extern uint32_t g_fake_ms;
inline uint32_t millis() { return g_fake_ms; }
inline void delay(uint32_t ms) { g_fake_ms += ms; }
