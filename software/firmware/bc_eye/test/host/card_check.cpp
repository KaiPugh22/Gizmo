// Renders every card with the firmware's own renderer and writes one PGM
// each, so the result can be put next to the generator's SVGs.
//
// The point is that this builds lib/crown_cards unchanged - what is checked
// is the code that ships, not a copy of it. compare_cards.py does the
// comparing; see graphics/cards/STYLE.md for what the numbers mean.
#include <stdio.h>
#include <string.h>

#include "../../lib/crown_cards/src/crown_cards.h"

namespace {
uint8_t g_page[CARD_H][CARD_W];

void plot(int16_t x, int16_t y, CardInk ink, void *user) {
  (void)user;
  if (x < 0 || y < 0 || x >= CARD_W || y >= CARD_H) return;
  // 1 line, 2 accent a, 3 accent b. The comparison only needs lit or not,
  // but keeping the slot makes a wrong-ink bug visible in the PGM.
  g_page[y][x] = (uint8_t)(1 + (uint8_t)ink);
}

bool write_pgm(const char *path, bool mono) {
  FILE *f = fopen(path, "wb");
  if (!f) return false;
  fprintf(f, "P5\n%d %d\n255\n", CARD_W, CARD_H);
  for (int y = 0; y < CARD_H; y++)
    for (int x = 0; x < CARD_W; x++) {
      uint8_t v = g_page[y][x];
      uint8_t out = v ? (mono ? 255 : (uint8_t)(v * 80)) : 0;
      fputc(out, f);
    }
  fclose(f);
  return true;
}
}  // namespace

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  const char *suits[4] = {"cups", "swords", "pentacles", "wands"};
  char path[512];
  int written = 0;

  for (uint8_t s = 0; s < CARD_SUITS; s++) {
    for (uint8_t r = 1; r <= CARD_RANKS; r++) {
      memset(g_page, 0, sizeof(g_page));
      CardSpec spec;
      spec.major = false;
      spec.suit = s;
      spec.rank = r;
      card_draw(spec, plot, nullptr);
      snprintf(path, sizeof(path), "%s/%s-%02d.pgm", dir, suits[s], r);
      if (!write_pgm(path, true)) {
        fprintf(stderr, "cannot write %s\n", path);
        return 1;
      }
      written++;
    }
  }
  for (uint8_t i = 0; i < CARD_MAJORS; i++) {
    memset(g_page, 0, sizeof(g_page));
    CardSpec spec;
    spec.major = true;
    spec.index = i;
    card_draw(spec, plot, nullptr);
    snprintf(path, sizeof(path), "%s/major-%02d.pgm", dir, i);
    if (!write_pgm(path, true)) {
      fprintf(stderr, "cannot write %s\n", path);
      return 1;
    }
    written++;
  }
  printf("%d cards rendered into %s\n", written, dir);
  return 0;
}
