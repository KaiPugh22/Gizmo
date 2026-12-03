#include "dsp_rng.h"

namespace dsp {

uint64_t fnv1a64(const char *text) {
  // FNV-1a's published offset basis, 0xcbf29ce484222325, and its 64-bit prime below.
  uint64_t h = 14695981039346656037ull;
  while (*text) {
    h ^= (uint64_t)(uint8_t)*text++;
    h *= 1099511628211ull;
  }
  return h;
}

uint32_t Pcg32::next() {
  const uint64_t old = state_;
  state_ = old * 6364136223846793005ull + inc_;
  const uint32_t xorshifted = (uint32_t)(((old >> 18u) ^ old) >> 27u);
  const uint32_t rot = (uint32_t)(old >> 59u);
  return (xorshifted >> rot) | (xorshifted << ((32u - rot) & 31u));
}

float Pcg32::uniform() {
  // 24 bits is the whole mantissa: taking 32 would round to exactly 1.0 for the top
  // values and the interval has to stay half-open.
  return (float)(next() >> 8) * (1.0f / 16777216.0f);
}

int32_t Pcg32::integers(int32_t lo, int32_t hi) {
  if (hi <= lo) {
    return lo;
  }
  const uint32_t range = (uint32_t)(hi - lo);
  const uint32_t limit = (uint32_t)(0xFFFFFFFFu - (0xFFFFFFFFu % range) - 1u);
  uint32_t v = next();
  while (v > limit) {
    v = next();
  }
  return lo + (int32_t)(v % range);
}

}  // namespace dsp
