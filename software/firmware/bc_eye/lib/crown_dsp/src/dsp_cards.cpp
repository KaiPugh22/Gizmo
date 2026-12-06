#include "dsp_cards.h"

#include <math.h>
#include <stdio.h>

#include "dsp_params.h"
#include "dsp_rng.h"

namespace dsp {
namespace {

const float SUIT_WEIGHTS[SUIT_COUNT] = {DSP_SUIT_WEIGHT_CUPS, DSP_SUIT_WEIGHT_SWORDS,
                                        DSP_SUIT_WEIGHT_PENTACLES, DSP_SUIT_WEIGHT_WANDS};

// The same quantities the laptop hashes, formatted the same way, in the same order:
// every band's relative change by band name alphabetically, then stability, movement,
// the reading's start and its window count.
uint64_t seed_from(const StateFeatures &f) {
  char text[256];
  size_t at = 0;
  // Alphabetical by band name, which is what sorted() gives on the laptop.
  const uint8_t order[DSP_BAND_COUNT] = {DSP_BAND_ALPHA, DSP_BAND_BETA, DSP_BAND_DELTA,
                                         DSP_BAND_GAMMA, DSP_BAND_THETA};
  for (uint8_t i = 0; i < DSP_BAND_COUNT && at < sizeof(text) - 1; i++) {
    const int wrote = snprintf(text + at, sizeof(text) - at, "%.3f|",
                               (double)f.relative_change_db[order[i]]);
    if (wrote < 0) {
      break;
    }
    at += (size_t)wrote;
    if (at >= sizeof(text)) {
      at = sizeof(text) - 1;  // truncated; the hash is still a hash of the reading
      break;
    }
  }
  snprintf(text + at, sizeof(text) - at, "%.4f|%.5f|%.3f|%u", (double)f.stability,
           (double)f.movement_g, (double)f.t_start, (unsigned)f.n_windows);
  return fnv1a64(text);
}

void softmax(const float scores[SUIT_COUNT], float temperature, float *out) {
  float top = scores[0];
  for (uint8_t i = 1; i < SUIT_COUNT; i++) {
    if (scores[i] > top) {
      top = scores[i];
    }
  }
  float sum = 0.0f;
  for (uint8_t i = 0; i < SUIT_COUNT; i++) {
    out[i] = expf((scores[i] - top) / temperature);
    sum += out[i];
  }
  for (uint8_t i = 0; i < SUIT_COUNT; i++) {
    out[i] /= sum;
  }
}

uint8_t argmax(const float scores[SUIT_COUNT]) {
  uint8_t best = 0;
  for (uint8_t i = 1; i < SUIT_COUNT; i++) {
    if (scores[i] > scores[best]) {
      best = i;  // the first maximum wins, as numpy's argmax does
    }
  }
  return best;
}

uint8_t choose_suit(const float scores[SUIT_COUNT], Pcg32 &rng, float temperature) {
  if (temperature <= 0.0f) {
    return argmax(scores);
  }
  float p[SUIT_COUNT];
  softmax(scores, temperature, p);
  // numpy's choice: walk the cumulative distribution, take the first bin past a uniform.
  const float u = rng.uniform();
  float cum = 0.0f;
  for (uint8_t i = 0; i < SUIT_COUNT; i++) {
    cum += p[i];
    if (u < cum) {
      return i;
    }
  }
  return (uint8_t)(SUIT_COUNT - 1);
}

void why_reversed(const StateFeatures &f, char *out, uint16_t cap) {
  if (f.movement_change_g >= DSP_REVERSED_MOVEMENT_G) {
    snprintf(out, cap, "movement (%+.3f g vs baseline)", (double)f.movement_change_g);
    return;
  }
  snprintf(out, cap, "instability");
}

}  // namespace

void suit_scores(const StateFeatures &f, float out[SUIT_COUNT]) {
  // No PPG on this board, so heart_rate_change_bpm is zero and the hr term drops out.
  const float arousal =
      DSP_WANDS_MOVEMENT_GAIN * f.movement_change_g + DSP_WANDS_HR_GAIN * f.heart_rate_change_bpm;
  const float raw[SUIT_COUNT] = {f.relative_change_db[DSP_BAND_ALPHA],
                                 f.relative_change_db[DSP_BAND_BETA],
                                 f.relative_change_db[DSP_BAND_THETA], arousal};
  for (uint8_t i = 0; i < SUIT_COUNT; i++) {
    out[i] = raw[i] * SUIT_WEIGHTS[i];
  }
}

float draw_probability(const float scores[SUIT_COUNT], uint8_t suit, float temperature) {
  if (temperature <= 0.0f) {
    return 1.0f;  // the argmax: the draw was certain even when the measurement was not
  }
  float p[SUIT_COUNT];
  softmax(scores, temperature, p);
  return suit < SUIT_COUNT ? p[suit] : 0.0f;
}

bool choose_card(const StateFeatures &f, Reading &out) {
  out.valid = false;
  if (!f.valid) {
    return false;
  }
  suit_scores(f, out.scores);
  out.seed = seed_from(f);
  Pcg32 rng(out.seed);

  const uint8_t leader = argmax(out.scores);
  const float strongest = out.scores[leader];
  const bool reversed = f.instability >= DSP_REVERSED_INSTABILITY ||
                        f.movement_change_g >= DSP_REVERSED_MOVEMENT_G;

  char reversed_why[64];
  why_reversed(f, reversed_why, sizeof(reversed_why));
  out.leader_suit = leader;

  // A Major Arcana is reserved for an unusually strong and sustained state. The draws
  // happen in this order on the laptop too, and the order matters: the shuffle's later
  // numbers depend on how many were taken before them.
  if (strongest >= DSP_MAJOR_MIN_CHANGE_DB && f.stability >= DSP_MAJOR_MIN_STABILITY &&
      rng.uniform() < DSP_MAJOR_PROBABILITY) {
    out.card = make_major(rng.integers(0, MAJOR_COUNT), reversed);
    out.drawn_suit = SUIT_COUNT;
    out.draw_probability = 1.0f;
    out.margin_db = 0.0f;
    out.card.display(out.display, sizeof(out.display));
    snprintf(out.explanation, sizeof(out.explanation),
             "An unusually strong, steady state (%+.1f dB, stability %.2f) drew a Major Arcana.",
             (double)strongest, (double)f.stability);
    out.valid = true;
    return true;
  }

  const uint8_t suit = choose_suit(out.scores, rng, DSP_SOFTMAX_TEMPERATURE);
  out.drawn_suit = suit;

  // Rank tracks how steady the state was: steadier -> higher court cards.
  // Ranks the draw is allowed to use: Ace, Page, Knight, Queen, King. The pip cards
  // Two to Ten carry little meaning in a reading, and "Seven of Pentacles" is a dull
  // thing to be handed. Restricting the SELECTION leaves the deck itself untouched -
  // all 78 cards keep their indices and their art - which matters because deck.json
  // warns that the art and reading numberings are independent and must not be swapped.
  static const uint8_t ALLOWED_RANKS[] = {1, 11, 12, 13, 14};
  constexpr int32_t ALLOWED_N = (int32_t)(sizeof(ALLOWED_RANKS) / sizeof(ALLOWED_RANKS[0]));

  const float base = 1.0f + f.stability * (float)(RANK_COUNT - 1);
  const int32_t jitter =
      DSP_RANK_JITTER ? rng.integers(-DSP_RANK_JITTER, DSP_RANK_JITTER + 1) : 0;
  // rintf is round-half-to-even, which is what Python's round() does.
  int32_t rank = (int32_t)rintf(base) + jitter;
  if (rank < 1) {
    rank = 1;
  }
  if (rank > RANK_COUNT) {
    rank = RANK_COUNT;
  }
  // Map the 1..RANK_COUNT position onto the allowed set, keeping stability's ordering:
  // a steadier reading still gives a higher court card.
  int32_t slot = (int32_t)rintf((float)(rank - 1) / (float)(RANK_COUNT - 1) *
                                (float)(ALLOWED_N - 1));
  if (slot < 0) {
    slot = 0;
  }
  if (slot >= ALLOWED_N) {
    slot = ALLOWED_N - 1;
  }
  rank = (int32_t)ALLOWED_RANKS[slot];
  out.card = make_minor(suit, rank, reversed);
  out.card.display(out.display, sizeof(out.display));

  float sorted[SUIT_COUNT];
  for (uint8_t i = 0; i < SUIT_COUNT; i++) {
    sorted[i] = out.scores[i];
  }
  for (uint8_t i = 1; i < SUIT_COUNT; i++) {
    const float v = sorted[i];
    int8_t j = (int8_t)(i - 1);
    while (j >= 0 && sorted[j] < v) {
      sorted[j + 1] = sorted[j];
      j--;
    }
    sorted[j + 1] = v;
  }
  out.margin_db = sorted[0] - sorted[1];
  out.draw_probability = draw_probability(out.scores, suit, DSP_SOFTMAX_TEMPERATURE);

  // What the reading can honestly claim. SUIT_MEANING is all "up" phrasing, so it may
  // only be used when the suit both led and actually rose above the noise.
  char why[224];
  if (suit != leader) {
    snprintf(why, sizeof(why),
             "The measurement favoured %s (%+.2f dB); the seeded shuffle drew %s (%+.2f dB) "
             "instead, so the suit is chance, not evidence (draw chance %.2f)",
             SUIT_TITLES[leader], (double)out.scores[leader], SUIT_TITLES[suit],
             (double)out.scores[suit], (double)out.draw_probability);
  } else if (out.scores[suit] >= DSP_MIN_EFFECT_DB && out.margin_db >= DSP_MIN_MARGIN_DB) {
    snprintf(why, sizeof(why), "%s (%+.1f dB vs your baseline) chose the suit",
             SUIT_MEANING[suit], (double)out.scores[suit]);
  } else {
    const uint8_t band = SUIT_BAND[suit];
    const float swing = band < DSP_BAND_COUNT ? f.spread_db[band] : 0.0f;
    char noise[80] = {0};
    if (band < DSP_BAND_COUNT && swing != 0.0f) {
      snprintf(noise, sizeof(noise), ", inside %s's own %.1f dB window-to-window swing",
               DSP_BAND_NAMES[band], (double)swing);
    }
    snprintf(why, sizeof(why),
             "Nothing moved much this reading: %s led on %+.2f dB, only %.2f dB clear of the "
             "next suit%s. A narrow call, not a measured state",
             SUIT_TITLES[suit], (double)out.scores[suit], (double)out.margin_db, noise);
  }

  snprintf(out.explanation, sizeof(out.explanation),
           "%s; stability %.2f set the rank; %s made it %s.", why, (double)f.stability,
           reversed ? reversed_why : "a steady hold", reversed ? "reversed" : "upright");
  out.valid = true;
  return true;
}

}  // namespace dsp
