#include "cards_display.h"

#include <GxEPD2.h>

namespace {

CardTurn g_turn = CARD_TURN_CW;

struct Target {
  Adafruit_GFX *gfx;
  const CardSpec *spec;
  bool colour;
  CardTurn turn;
  int16_t w, h;
};

uint16_t colour_for(const CardSpec &spec, CardInk ink, bool colour) {
  if (ink == CARD_INK_LINE || !colour) return GxEPD_WHITE;
  switch (card_ink_colour(spec, ink)) {
    case 1: return GxEPD_RED;
    case 2: return GxEPD_YELLOW;
    default: return GxEPD_WHITE;
  }
}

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

void cards_set_turn(CardTurn turn) { g_turn = turn; }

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
