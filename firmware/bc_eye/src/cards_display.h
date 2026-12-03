// Puts a card on the panel.
//
// crown_cards draws in card space - 128 across, 296 down, white line on
// black ground. This is the only place that knows the panel is four-colour,
// that "white line on black" means filling with GxEPD_BLACK and drawing in
// GxEPD_WHITE, and which way up the module is mounted.
//
// ORIENTATION, and why this is not settled: the card is portrait, 128 x 296,
// because the pendant hangs portrait. EpdConfig defaults to rotation 1,
// which gives a 296 x 128 surface. So the card is turned a quarter when it
// lands. Whether it should turn clockwise or anticlockwise depends on which
// way the module sits in the case, and that has not been checked against
// the real thing - CARD_TURN_CW is a guess. Hold a card up to the pendant
// and change it if it is upside down.
#pragma once

#include <Adafruit_GFX.h>
#include <crown_cards.h>

enum CardTurn : uint8_t {
  CARD_TURN_NONE = 0,  // the surface is already portrait
  CARD_TURN_CW = 1,    // a landscape surface, card turned clockwise
  CARD_TURN_CCW = 2,
};

// Picks NONE on a portrait surface and the stored turn on a landscape one.
void cards_set_turn(CardTurn turn);

// The rotation that makes this surface portrait the same way up as the card.
//
// Text cannot go through card_draw's pixel callback, so anything that writes with
// Adafruit_GFX - the claim screen - has to turn the surface instead. This pairs that
// turn with the card's: whichever way the module really sits, cards_set_turn() moves
// both together and they can never disagree. Pass the result to setRotation() and put
// the old one back afterwards. Returns the current rotation unchanged on a surface that
// is already portrait.
uint8_t cards_portrait_rotation(Adafruit_GFX &gfx);

// Fills the surface and draws the card. Does not refresh: hand this to
// epd_show() as the draw callback, or call it inside one.
//
// `colour` false draws every accent in the line colour, which is the deck
// as it was before the panel's other two inks were used.
void cards_draw(Adafruit_GFX &gfx, const CardSpec &spec, bool colour);
