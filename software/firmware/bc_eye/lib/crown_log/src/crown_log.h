// Logging. Two backends, picked at build time.
//
// On the bench, USB CDC on J1. Anything that goes on a head is built with
// BRINGUP_CONSOLE=0 (the bc_eye_worn env), where this compiles away to nothing: the
// application leaves the USB peripheral off, only the bootloader runs it (netlist
// section 7, FIRMWARE).
//
// The long-term answer for a worn board is SEGGER RTT over SWD on J18, which costs no
// pins and no USB. It is not wired up here yet; LOG_* is the seam it will land behind.
#pragma once

#include <Arduino.h>

#ifndef BRINGUP_CONSOLE
#define BRINGUP_CONSOLE 0
#endif

#if BRINGUP_CONSOLE

#define LOG_BEGIN(ms) log_begin(ms)
#define LOG(fmt, ...) Serial.printf("[%8lu] " fmt "\n", millis(), ##__VA_ARGS__)
#define LOG_RAW(fmt, ...) Serial.printf(fmt, ##__VA_ARGS__)

// Literal text, no formatting. Print::printf formats into a fixed stack buffer of about
// 256 bytes and silently truncates past it, which is what corrupted the help listing after
// roughly five lines. Print::write streams instead, so this has no length limit, and a
// stray % in the text cannot be read as a conversion. Use it for any fixed block longer
// than a line or two. See software/firmware/bc_eye/REFERENCE.md, "The ? listing was truncated".
#define LOG_TEXT(s) Serial.print(F(s))

// Waits up to `timeout_ms` for a host to open the port, so the first lines of a boot are
// not lost. Never blocks for ever: the crown has to boot with no host attached.
inline void log_begin(uint32_t timeout_ms) {
  Serial.begin(115200);
  const uint32_t started = millis();
  while (!Serial && (millis() - started) < timeout_ms) {
    delay(10);
  }
}

#else

#define LOG_BEGIN(ms) ((void)0)
#define LOG(fmt, ...) ((void)0)
#define LOG_RAW(fmt, ...) ((void)0)
#define LOG_TEXT(s) ((void)0)

#endif
