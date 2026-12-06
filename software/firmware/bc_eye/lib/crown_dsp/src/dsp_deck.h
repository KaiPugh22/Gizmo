// The 78-card deck. A port of software/crown/cards/deck.py.
#pragma once

#include <stdint.h>

namespace dsp {

enum Suit : uint8_t { SUIT_CUPS = 0, SUIT_SWORDS, SUIT_PENTACLES, SUIT_WANDS, SUIT_COUNT };

constexpr uint8_t RANK_COUNT = 14;   // Ace through King
constexpr uint8_t MAJOR_COUNT = 22;

extern const char *const SUIT_TITLES[SUIT_COUNT];
extern const char *const RANK_NAMES[RANK_COUNT];
extern const char *const MAJOR_NAMES[MAJOR_COUNT];

// What each suit is actually keyed to, for the honest explanation text.
extern const char *const SUIT_MEANING[SUIT_COUNT];

// The band a suit reads, so the explanation can quote that band's own noise. 0xFF for
// Wands, which comes from movement rather than a band.
extern const uint8_t SUIT_BAND[SUIT_COUNT];

struct Card {
  bool major = false;
  uint8_t index = 0;  // 0..21 for a Major, else the rank index 1..14
  uint8_t suit = SUIT_COUNT;
  bool reversed = false;

  // "The Tower (reversed)" or "Seven of Cups". Always NUL-terminated.
  void display(char *out, uint16_t cap) const;
  // 0..77, the position in a deck ordered majors first then the four suits in order.
  uint8_t deck_index() const;
};

Card make_minor(uint8_t suit, int32_t rank_index, bool reversed);
Card make_major(int32_t index, bool reversed);

}  // namespace dsp
