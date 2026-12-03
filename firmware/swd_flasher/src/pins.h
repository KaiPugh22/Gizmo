#pragma once

// ESP32 to BC-EYE J18, as wired on 2026-12-01.
//
//   GPIO 4  -> J18 pin 3 (SWDIO)    required
//   GPIO 16 -> J18 pin 4 (SWCLK)    required
//   any G   -> J18 pin 2 (GND_EEG)  required
//   GPIO 17 -> J18 pin 5 (NRESET)   optional; only rescues a failed connect
//
// Never wire J18 pin 1. That is U4's 3V3_MCU output, and BC-EYE powers itself from J1.
//
// These three numbers are the only thing to edit if the wiring moves. What to avoid:
//
//   classic ESP32  6-11 (SPI flash), 34-39 (input only), 0/2/12/15 (strapping),
//                  1/3 (UART0 console), and 16/17 on a WROVER or any -R2/-R8 part,
//                  where they belong to the PSRAM. The banner prints the chip model and
//                  warns if that applies, so check it on the first run.
//   ESP32-S3       19/20 (native USB D-/D+, which is why the GPIO 19 that other ESP32
//                  SWD tools use for SWDIO is wrong here), 0/3/45/46 (strapping),
//                  43/44 (UART0), 26-37 (SPI flash and PSRAM).
//
// Safe on both: 4, 5, 18, 21. docs/handoff.md.
static const int PIN_SWDIO = 4;
static const int PIN_SWCLK = 16;
static const int PIN_NRST  = 17;
