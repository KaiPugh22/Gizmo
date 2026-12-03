#include "crown_epd.h"

#include <crown_log.h>

namespace {

// The 10 ms reset pulse is the panel's, not the board's: it is what this module wants and
// what crown_test drove it with.
constexpr uint16_t RESET_PULSE_MS = 10;

EpdConfig g_config;
SPISettings g_settings(4000000, MSBFIRST, SPI_MODE0);

void (*g_busy_callback)() = nullptr;

// GxEPD2 hands the callback a user pointer, which this does not need.
void busy_tick(const void *) {
  if (g_busy_callback) {
    g_busy_callback();
  }
}

}  // namespace

void epd_begin(const EpdConfig &config) {
  g_config = config;
  g_settings = SPISettings(g_config.spi_hz, MSBFIRST, SPI_MODE0);

  // RST low holds the panel off, and is where it stays until epd_show() wants it.
  if (g_config.rst_pin >= 0) {
    pinMode(g_config.rst_pin, OUTPUT);
    digitalWrite(g_config.rst_pin, LOW);
  }

  if (g_config.spi) {
    g_config.spi->begin();
  }
  if (g_config.display) {
    g_config.display->epd2.setBusyCallback(busy_tick);
  }

  LOG("epd: bus up, panel held in reset");
}

void epd_set_busy_callback(void (*callback)()) { g_busy_callback = callback; }
uint16_t epd_width() { return g_config.display ? g_config.display->width() : 0; }
uint16_t epd_height() { return g_config.display ? g_config.display->height() : 0; }
Adafruit_GFX &epd_gfx() { return *g_config.display; }

bool epd_show(bool phase_allows, void (*draw)()) {
  if (!phase_allows) {
    LOG("epd: refresh refused - the phase forbids it");
    return false;
  }
  if (draw == nullptr || g_config.display == nullptr || g_config.spi == nullptr) {
    return false;
  }

  const uint32_t started = millis();

  // Releasing RST counts as a boot: the panel's previous-frame RAM is gone, so this is a
  // full refresh, never a partial one.
  g_config.display->init(0, true, RESET_PULSE_MS, false, *g_config.spi, g_settings);
  g_config.display->setRotation(g_config.rotation);

  g_config.display->setFullWindow();
  g_config.display->firstPage();
  do {
    draw();
  } while (g_config.display->nextPage());

  // Deep sleep after every refresh, then RST low again so the panel is off - and stays
  // off - through whatever comes next, a measurement included.
  g_config.display->hibernate();
  if (g_config.rst_pin >= 0) {
    digitalWrite(g_config.rst_pin, LOW);
  }

  const uint32_t took = millis() - started;

  if (took < g_config.min_full_ms) {
    // A refresh that finished this fast did not happen: the panel never answered.
    LOG("epd: refresh returned in %lu ms - the panel ignored us", (unsigned long)took);
    return false;
  }
  if (took > g_config.max_full_ms) {
    LOG("epd: refresh took %lu ms - BUSY ran long", (unsigned long)took);
  }

  LOG("epd: full refresh in %lu ms", (unsigned long)took);
  return true;
}
