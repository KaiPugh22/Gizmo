#include "dsp_deck.h"

#include <stdio.h>

#include "dsp_params.h"

// The names, the meanings and each suit's band come from software/crown/cards/deck.json,
// which graphics/cards/cards.py reads too. software/utilities/gen_deck.py writes this header and the
// build refuses a stale one. graphics/cards/STYLE.md, 'One map', says why.
#include "dsp_deck_tables.h"  // NOLINT - definitions

namespace dsp {

void Card::display(char *out, uint16_t cap) const {
  const char *suffix = reversed ? " (reversed)" : "";
  if (major) {
    snprintf(out, cap, "%s%s", MAJOR_NAMES[index % MAJOR_COUNT], suffix);
    return;
  }
  const uint8_t rank = (uint8_t)(index < 1 ? 1 : (index > RANK_COUNT ? RANK_COUNT : index));
  snprintf(out, cap, "%s of %s%s", RANK_NAMES[rank - 1],
           SUIT_TITLES[suit < SUIT_COUNT ? suit : 0], suffix);
}

uint8_t Card::deck_index() const {
  if (major) {
    return (uint8_t)(index % MAJOR_COUNT);
  }
  const uint8_t rank = (uint8_t)(index < 1 ? 1 : (index > RANK_COUNT ? RANK_COUNT : index));
  const uint8_t s = suit < SUIT_COUNT ? suit : 0;
  return (uint8_t)(MAJOR_COUNT + s * RANK_COUNT + (rank - 1));
}

Card make_minor(uint8_t suit, int32_t rank_index, bool reversed) {
  Card c;
  c.major = false;
  c.suit = suit < SUIT_COUNT ? suit : 0;
  if (rank_index < 1) {
    rank_index = 1;
  }
  if (rank_index > RANK_COUNT) {
    rank_index = RANK_COUNT;
  }
  c.index = (uint8_t)rank_index;
  c.reversed = reversed;
  return c;
}

Card make_major(int32_t index, bool reversed) {
  Card c;
  c.major = true;
  c.suit = SUIT_COUNT;
  c.index = (uint8_t)(((index % MAJOR_COUNT) + MAJOR_COUNT) % MAJOR_COUNT);
  c.reversed = reversed;
  return c;
}

}  // namespace dsp
