// Brain-state features -> a card. A port of software/crown/cards/mapping.py.
//
// The mapping only ever reads how this wearer's own bands moved against their own
// baseline a minute earlier, plus how still they held. It cannot read a thought, a mood
// or an intention, and the explanation it carries says in plain dB what it did measure -
// including when the answer is that nothing moved and the suit was a narrow call.
#pragma once

#include <stdint.h>

#include "dsp_deck.h"
#include "dsp_features.h"

namespace dsp {

struct Reading {
  bool valid = false;
  Card card;
  float scores[SUIT_COUNT];  // each suit's evidence, on a dB-like scale
  uint8_t drawn_suit = SUIT_COUNT;
  uint8_t leader_suit = SUIT_COUNT;  // the suit the measurement actually favoured
  float draw_probability = 1.0f;     // the chance the seeded shuffle had of this suit
  float margin_db = 0.0f;            // winning suit minus runner-up
  uint64_t seed = 0;
  char display[48] = {0};       // "Seven of Cups (reversed)"
  char explanation[320] = {0};  // what the reading can honestly claim
};

// Each suit's evidence. Cups reads alpha, Swords beta, Pentacles theta, and Wands reads
// movement - as a change from the wearer's own baseline stillness, exactly like the
// bands, because otherwise Wands wins by default whenever every band drops.
void suit_scores(const StateFeatures &f, float out[SUIT_COUNT]);

// The chance the seeded shuffle had of drawing this suit. This is how likely the draw
// was, not how strong the evidence was - margin_db is the evidence.
float draw_probability(const float scores[SUIT_COUNT], uint8_t suit, float temperature);

// Deterministic given the reading, apart from the seeded shuffle - see dsp_rng.h.
bool choose_card(const StateFeatures &f, Reading &out);

}  // namespace dsp
