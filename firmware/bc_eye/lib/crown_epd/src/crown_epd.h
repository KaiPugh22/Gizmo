// The e-ink card panel: a 2.9 inch 128 x 296 four-colour module, JD7966x family, about
// 33 seconds a refresh.
//
// Three rules live here, and all three are requirements rather than protections:
//
//  * Refresh stays outside measurement. The module's own booster switches during a
//    refresh and returns through its ground pin, which on the crown is the front end's
//    own ground. This driver will not refresh unless the caller says the current phase
//    allows it - pass that in, because the phase rules are the application's.
//  * RST is held low between refreshes. On the 1.54 inch module that was also its power
//    switch; whether it powers this panel off is unverified, so every release of RST is
//    treated as a boot - a full refresh first, never a partial one, because the
//    previous-frame RAM cannot be trusted.
//  * Never a mechanism move during a refresh. The caller owns that one: it keeps the
//    mechanism still before it calls epd_show(), and the busy callback below is what
//    keeps its supply watch running while this driver waits.
//
// The display object and the SPI bus are the board's, not this driver's: GxEPD2 wants its
// pins at construction, so the board constructs it and passes it in through EpdConfig.
#pragma once

#include <Adafruit_GFX.h>
#include <Arduino.h>
#include <GxEPD2.h>  // GxEPD_BLACK, GxEPD_WHITE, GxEPD_RED, GxEPD_YELLOW
#include <GxEPD2_4C.h>
#include <SPI.h>
#include <stdint.h>

#include <GxEPD2_290c_FPC7519.h>

using CrownEpdDisplay = GxEPD2_4C<GxEPD2_290c_FPC7519, GxEPD2_290c_FPC7519::HEIGHT>;

struct EpdConfig {
  CrownEpdDisplay *display = nullptr;  // constructed by the board, with its own pins
  SPIClass *spi = nullptr;             // the panel's own bus, already constructed
  int rst_pin = -1;                    // held low whenever the panel is not refreshing
  uint32_t spi_hz = 4000000;
  // A refresh finishing sooner than this did not happen: the panel never answered.
  uint32_t min_full_ms = 800;
  // Longer than this and BUSY ran long. Logged, not failed.
  uint32_t max_full_ms = 45000;
  uint8_t rotation = 1;  // 1 puts the long axis across, which is how a card sits
};

// Brings up the panel's bus and leaves RST low: the panel stays off until something
// actually wants to draw.
void epd_begin(const EpdConfig &config);

// A full refresh with the panel brought up and put back to sleep around it. Blocks for
// the length of a refresh - tens of seconds - so it must not be called where a
// measurement could be running; `phase_allows` is how the caller states that. Returns
// false if the phase forbids it, or if the refresh finished implausibly fast.
//
// `draw` is called with the panel initialised and is expected to paint into the
// framebuffer; it may be called more than once if the driver pages the screen.
bool epd_show(bool phase_allows, void (*draw)());

// A callback run while the driver waits on BUSY, which it does for seconds at a time.
// Use it to keep the rest of the loop alive - a supply watch especially.
void epd_set_busy_callback(void (*callback)());

uint16_t epd_width();
uint16_t epd_height();

// The drawing surface, for use inside a `draw` callback. Adafruit_GFX, so the fonts and
// primitives are the usual ones. Outside a refresh there is nothing to draw into: the
// panel is in reset.
Adafruit_GFX &epd_gfx();
