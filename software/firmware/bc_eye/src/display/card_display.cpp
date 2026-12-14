// The panel's objects, and drawing a card onto it: see card_display.h for the steps.
#include "display/card_display.h"

#include <GxEPD2.h>

#include "board_pins.h"
#include "config.h"

// ---------------------------------------------------------------------------- the panel

SPIClass panel_spi(NRF_SPIM1, PIN_SPI_EPD_MISO_PARK, PIN_SPI_EPD_SCK, PIN_SPI_EPD_MOSI);

CrownEpdDisplay panel_display(GxEPD2_290c_FPC7519(PIN_EPD_CS, PIN_EPD_DC, PIN_EPD_RST, PIN_EPD_BUSY));

EpdConfig panel_config() {
  EpdConfig config;
  config.display = &panel_display;
  config.spi = &panel_spi;
  config.rst_pin = PIN_EPD_RST;
  config.spi_hz = EPD_SPI_HZ;
  config.min_full_ms = EPD_MIN_FULL_MS;
  config.max_full_ms = EPD_MAX_FULL_MS;
  config.rotation = 1;  // 296 wide, 128 tall - the card is landscape on the crown
  return config;
}

// ------------------------------------------------------------------------- the card

namespace {

// Which way the card turns onto the landscape panel. A guess until checked on the crown:
// card_display.h, ORIENTATION.
const CardTurn g_turn = CARD_TURN_CW;

// What plot() needs to know about the surface it is drawing on, passed through crown_cards'
// user pointer.
struct Target {
  Adafruit_GFX *gfx;
  const CardSpec *spec;
  bool colour;
  CardTurn turn;
  int16_t w, h;
};

// Purpose: the panel colour for one of the card's inks. White for line work (or for
// everything, with colour off); red or yellow for the accents crown_cards marks as such.
uint16_t colour_for(const CardSpec &spec, CardInk ink, bool colour) {
  if (ink == CARD_INK_LINE || !colour) return GxEPD_WHITE;
  switch (card_ink_colour(spec, ink)) {
    case 1: return GxEPD_RED;
    case 2: return GxEPD_YELLOW;
    default: return GxEPD_WHITE;
  }
}

// Purpose: crown_cards' pixel callback. Turns a card-space pixel onto the surface, drops it
// if it falls outside, and draws it in its ink's colour.
void plot(int16_t x, int16_t y, CardInk ink, void *user) {
  Target *t = static_cast<Target *>(user);
  int16_t gx = x, gy = y;
  if (t->turn == CARD_TURN_CW) {
    gx = (int16_t)(t->w - 1 - y);
    gy = x;
  } else if (t->turn == CARD_TURN_CCW) {
    gx = y;
    gy = (int16_t)(t->h - 1 - x);
  }
  if (gx < 0 || gy < 0 || gx >= t->w || gy >= t->h) return;
  t->gfx->drawPixel(gx, gy, colour_for(*t->spec, ink, t->colour));
}

}  // namespace

uint8_t cards_portrait_rotation(Adafruit_GFX &gfx) {
  const uint8_t base = gfx.getRotation();
  if (gfx.height() >= CARD_H && gfx.width() >= CARD_W) {
    return base;  // already portrait, and cards_draw turns nothing either
  }
  // One rotation step either side of the landscape base. Which side is the same
  // question CARD_TURN_CW answers, and it is still a guess - see the header - so the
  // two are derived from each other rather than chosen twice.
  return (uint8_t)((g_turn == CARD_TURN_CCW) ? ((base + 1) & 3) : ((base + 3) & 3));
}

void cards_draw(Adafruit_GFX &gfx, const CardSpec &spec, bool colour) {
  Target t;
  t.gfx = &gfx;
  t.spec = &spec;
  t.colour = colour;
  t.w = gfx.width();
  t.h = gfx.height();
  // A portrait surface takes the card as it is; anything else turns it.
  t.turn = (t.h >= CARD_H && t.w >= CARD_W) ? CARD_TURN_NONE : g_turn;
  gfx.fillScreen(GxEPD_BLACK);
  card_draw(spec, plot, &t);
}

// The two libraries must agree on how many suits, ranks and majors there are, and on the
// order of the suits, or the right shape would be drawn with another card's details.
static_assert(CARD_SUITS == dsp::SUIT_COUNT, "crown_cards and crown_dsp disagree on the suits");
static_assert(CARD_RANKS == dsp::RANK_COUNT, "crown_cards and crown_dsp disagree on the ranks");
static_assert(CARD_MAJORS == dsp::MAJOR_COUNT, "crown_cards and crown_dsp disagree on the majors");
static_assert(dsp::SUIT_CUPS == 0 && dsp::SUIT_SWORDS == 1 && dsp::SUIT_PENTACLES == 2 &&
                  dsp::SUIT_WANDS == 3,
              "suit order differs from software/crown/cards/deck.json");

CardSpec card_spec_of(const dsp::Card &card) {
  CardSpec spec;
  spec.major = card.major;
  if (card.major) {
    spec.index = (uint8_t)(card.index % CARD_MAJORS);
    return spec;
  }
  spec.suit = (uint8_t)(card.suit < CARD_SUITS ? card.suit : 0);
  spec.rank = (uint8_t)constrain(card.index, 1, CARD_RANKS);
  return spec;
}
