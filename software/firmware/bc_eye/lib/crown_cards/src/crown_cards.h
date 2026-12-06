// Draws a tarot card, 128 x 296, one bit or four colours.
//
// The deck is not a pile of bitmaps. Forty of the seventy-eight cards are a
// rule - n points round a circle, joined by stepping round - and the frame,
// the eye, the ring, the foot tally and the scattered stars are the same on
// every card. Only the four courts and the twenty-two majors are drawings,
// and those live in crown_deck.h as a few hundred packed primitives.
//
//     as bitmaps, 1 bpp   369,408 B
//     as bitmaps, 2 bpp   738,816 B   - over the 561,340 B free
//     like this             4,527 B
//
// Why it is built this way, and what had to be got right, is in
// graphics/cards/STYLE.md. The generator that writes crown_deck.h is graphics/cards/export.py,
// and graphics/cards/cards.py is the other half of this file - the two draw the same
// deck and software/firmware/bc_eye/test/host/card_check proves it card by card.
//
// This library has no Arduino in it on purpose: the host check builds it
// unchanged, so what is verified is the code that ships. Pixels come out
// through a callback in CARD SPACE - 128 wide, 296 tall, origin top left.
// Mapping that onto a panel of whatever rotation, and turning an ink into a
// GxEPD colour, is the caller's job; src/cards_display.h does it for the
// board.
#pragma once

#include <stdint.h>

constexpr int16_t CARD_W = 128;
constexpr int16_t CARD_H = 296;
constexpr uint8_t CARD_SUITS = 4;   // cups, swords, pentacles, wands
constexpr uint8_t CARD_RANKS = 14;  // ace..king
constexpr uint8_t CARD_MAJORS = 22;

// What a pixel is drawn in. The card says which of its parts are accent;
// the palette that turns a slot into a colour is per card, and lives in
// crown_deck.h.
enum CardInk : uint8_t {
  CARD_INK_LINE = 0,  // white, always
  CARD_INK_A = 1,     // the card's accent
  CARD_INK_B = 2,     // its second accent, where it has one
};

struct CardSpec {
  bool major = false;
  uint8_t index = 0;  // major: 0..21
  uint8_t suit = 0;   // minor: 0..3, the order in software/crown/cards/deck.py
  uint8_t rank = 1;   // minor: 1..14
};

// Called once for every lit pixel. May be called more than once for the
// same pixel; the panel does not mind and deduplicating would cost more
// than it saves.
typedef void (*CardPlot)(int16_t x, int16_t y, CardInk ink, void *user);

void card_draw(const CardSpec &spec, CardPlot plot, void *user);

// Which real ink each slot is on this card: 0 white, 1 red, 2 yellow.
// Returns 0 for CARD_INK_LINE.
uint8_t card_ink_colour(const CardSpec &spec, CardInk slot);
