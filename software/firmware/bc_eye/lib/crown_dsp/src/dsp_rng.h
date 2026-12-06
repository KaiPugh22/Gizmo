// A seeded shuffle for the card draw, and the hash that seeds it from the reading.
//
// The laptop uses blake2b and numpy's PCG64. Neither is on this board, and porting them
// would be a lot of code to make two independent implementations agree on a shuffle
// nobody can check. So this is PCG32 over an FNV-1a hash of the same formatted numbers:
// the same property the brief asks for - the draw is fixed by the reading's own
// measurements, so the same state does not always give the same card - reached by a
// different route. The consequence is worth being plain about: for one set of numbers
// this board and the laptop draw different cards. What matches is everything that is
// measurement rather than chance: the suit scores, the margin, the rank and the softmax
// over the scores. The drawn suit does not, so neither does the card - nor the
// `draw_probability` field, which reports the softmax share of whichever suit was drawn
// and therefore moves with it.
//
// Neither algorithm is ours (../../../CREDITS.md):
//
//  * PCG32, in its PCG-XSH-RR form over 64 bits of state, is Melissa E. O'Neill's -
//    www.pcg-random.org, Apache-2.0. The multiplier, the xorshift and the rotate below
//    are that definition.
//  * FNV-1a is Glenn Fowler, Landon Curt Noll and Kiem-Phong Vo's, public domain. Both
//    its constants are as published, so this agrees with any other FNV-1a. It carried a
//    mistyped offset basis until 2026-11-20 - a digit short - which hashed perfectly well
//    but was not FNV-1a; correcting it changed which card a given reading draws, and
//    nothing had taken a reading on a board yet.
#pragma once

#include <stdint.h>

namespace dsp {

uint64_t fnv1a64(const char *text);

class Pcg32 {
 public:
  explicit Pcg32(uint64_t seed) : state_(0), inc_((seed << 1u) | 1u) {
    next();
    state_ += seed;
    next();
  }

  uint32_t next();

  // [0, 1), the half-open interval numpy's random() returns.
  float uniform();

  // A uniform integer in [lo, hi), rejecting to keep it unbiased.
  int32_t integers(int32_t lo, int32_t hi);

 private:
  uint64_t state_;
  uint64_t inc_;
};

}  // namespace dsp
