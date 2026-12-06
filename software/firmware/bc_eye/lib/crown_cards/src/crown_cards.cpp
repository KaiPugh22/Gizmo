#include "crown_cards.h"

#include <math.h>

#include "crown_deck.h"

namespace {

// Everything here mirrors graphics/cards/cards.py. Where a number appears in both, it
// appears here with the same name, so the two can be diffed by eye.

constexpr float FRAME_INSET = 7.0f;
constexpr float FRAME_CHAMFER = 12.0f;

constexpr float FAN_X = 64.0f, FAN_Y = 46.0f;
constexpr float FAN_R0 = 13.0f, FAN_R1 = 29.0f, FAN_R1_ALT = 24.0f;
constexpr int FAN_RAYS = 25;
constexpr float FAN_A0 = -166.0f, FAN_A1 = -14.0f;

constexpr float RING_X = 64.0f, RING_Y = 160.0f, RING_R = 48.0f;
constexpr float FIG_R = 33.0f;
constexpr float TALLY_X = 64.0f, TALLY_Y = 250.0f, TALLY_R = 11.0f;
constexpr float MAJOR_NUM_Y = 273.0f;

// gcd(n, k) == 1 keeps a figure one unbroken stroke. Six cannot, and is
// two triangles. Index by rank; 0..2 unused.
const uint8_t STEP[11] = {0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 3};

struct Ctx {
  CardPlot plot;
  void *user;
  CardInk ink;
  bool heavy;
};

inline void px(Ctx &c, int x, int y) {
  if (x < 0 || y < 0 || x >= CARD_W || y >= CARD_H) return;
  c.plot((int16_t)x, (int16_t)y, c.ink, c.user);
}

void bresenham(Ctx &c, float x0f, float y0f, float x1f, float y1f) {
  int x0 = (int)lroundf(x0f), y0 = (int)lroundf(y0f);
  int x1 = (int)lroundf(x1f), y1 = (int)lroundf(y1f);
  int dx = abs(x1 - x0), dy = -abs(y1 - y0);
  int sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
  int err = dx + dy;
  for (;;) {
    px(c, x0, y0);
    if (x0 == x1 && y0 == y1) break;
    int e2 = 2 * err;
    if (e2 >= dy) { err += dy; x0 += sx; }
    if (e2 <= dx) { err += dx; y0 += sy; }
  }
}

// A heavy stroke is the line drawn twice, half a pixel either side of where
// it runs. Offsetting it a whole pixel to one side instead is simpler and
// wrong: on the ring that pushes the right-hand edge out past where the
// generator puts it and pulls the left-hand edge in, and the comparison
// picks it up as a bulge.
void seg(Ctx &c, float x0f, float y0f, float x1f, float y1f) {
  if (!c.heavy) {
    bresenham(c, x0f, y0f, x1f, y1f);
    return;
  }
  float dx = x1f - x0f, dy = y1f - y0f;
  float m = sqrtf(dx * dx + dy * dy);
  if (m < 1e-6f) {
    bresenham(c, x0f, y0f, x1f, y1f);
    return;
  }
  const float nx = -dy / m * 0.5f, ny = dx / m * 0.5f;
  bresenham(c, x0f - nx, y0f - ny, x1f - nx, y1f - ny);
  bresenham(c, x0f + nx, y0f + ny, x1f + nx, y1f + ny);
}

void quad(Ctx &c, float x0, float y0, float cx, float cy, float x1, float y1) {
  const int n = 12;
  float px0 = x0, py0 = y0;
  for (int i = 1; i <= n; i++) {
    float t = (float)i / n, u = 1.0f - t;
    float x = u * u * x0 + 2 * u * t * cx + t * t * x1;
    float y = u * u * y0 + 2 * u * t * cy + t * t * y1;
    seg(c, px0, py0, x, y);
    px0 = x;
    py0 = y;
  }
}

void cubic(Ctx &c, float x0, float y0, float ax, float ay, float bx, float by,
           float x1, float y1) {
  const int n = 16;
  float px0 = x0, py0 = y0;
  for (int i = 1; i <= n; i++) {
    float t = (float)i / n, u = 1.0f - t;
    float x = u * u * u * x0 + 3 * u * u * t * ax + 3 * u * t * t * bx +
              t * t * t * x1;
    float y = u * u * u * y0 + 3 * u * u * t * ay + 3 * u * t * t * by +
              t * t * t * y1;
    seg(c, px0, py0, x, y);
    px0 = x;
    py0 = y;
  }
}

void ring_at(Ctx &c, float cx, float cy, float r) {
  int steps = (int)(r * 8.0f) + 8;
  float px0 = cx + r, py0 = cy;
  for (int i = 1; i <= steps; i++) {
    float a = 6.28318531f * i / steps;
    float x = cx + r * cosf(a), y = cy + r * sinf(a);
    seg(c, px0, py0, x, y);
    px0 = x;
    py0 = y;
  }
}

void oval_at(Ctx &c, float cx, float cy, float rx, float ry) {
  int steps = (int)((rx + ry) * 4.0f) + 8;
  float px0 = cx + rx, py0 = cy;
  for (int i = 1; i <= steps; i++) {
    float a = 6.28318531f * i / steps;
    float x = cx + rx * cosf(a), y = cy + ry * sinf(a);
    seg(c, px0, py0, x, y);
    px0 = x;
    py0 = y;
  }
}

void disc_at(Ctx &c, float cx, float cy, float r) {
  int y0 = (int)floorf(cy - r), y1 = (int)ceilf(cy + r);
  for (int y = y0; y <= y1; y++) {
    float dy = (float)y - cy;
    float t = r * r - dy * dy;
    if (t < 0.0f) continue;
    float half = sqrtf(t);
    int xa = (int)lroundf(cx - half), xb = (int)lroundf(cx + half);
    for (int x = xa; x <= xb; x++) px(c, x, y);
  }
}

// SVG endpoint arc: the two flags decide which of the four ways round.
void arc_at(Ctx &c, float x0, float y0, float x1, float y1, float r,
            bool large, bool sweep) {
  float mx = (x0 + x1) * 0.5f, my = (y0 + y1) * 0.5f;
  float dx = (x0 - x1) * 0.5f, dy = (y0 - y1) * 0.5f;
  float d2 = dx * dx + dy * dy;
  if (d2 < 1e-6f) return;
  float k = r * r / d2 - 1.0f;
  if (k < 0.0f) k = 0.0f;
  float s = sqrtf(k) * (large == sweep ? -1.0f : 1.0f);
  float cx = mx + s * dy, cy = my - s * dx;
  float a0 = atan2f(y0 - cy, x0 - cx), a1 = atan2f(y1 - cy, x1 - cx);
  float sweep_a = a1 - a0;
  if (sweep && sweep_a < 0.0f) sweep_a += 6.28318531f;
  if (!sweep && sweep_a > 0.0f) sweep_a -= 6.28318531f;
  int steps = (int)(fabsf(sweep_a) * r) + 4;
  float px0 = x0, py0 = y0;
  for (int i = 1; i <= steps; i++) {
    float a = a0 + sweep_a * i / steps;
    float x = cx + r * cosf(a), y = cy + r * sinf(a);
    seg(c, px0, py0, x, y);
    px0 = x;
    py0 = y;
  }
}

// The four-pointed texture mark, filled. Same outline as draw.py's star():
// four quadratics with their controls 0.26r in.
void star_at(Ctx &c, float cx, float cy, float r) {
  const int PER = 6;
  float xs[4 * PER], ys[4 * PER];
  const float w = r * 0.26f;
  const float kx[4][3] = {{0, w, r}, {r, w, 0}, {0, -w, -r}, {-r, -w, 0}};
  const float ky[4][3] = {{-r, -w, 0}, {0, w, r}, {r, w, 0}, {0, -w, -r}};
  int n = 0;
  for (int q = 0; q < 4; q++) {
    float sx = cx + kx[q][0], sy = cy + ky[q][0];
    float ax = cx + kx[q][1], ay = cy + ky[q][1];
    float ex = cx + kx[q][2], ey = cy + ky[q][2];
    for (int i = 1; i <= PER; i++) {
      float t = (float)i / PER, u = 1.0f - t;
      xs[n] = u * u * sx + 2 * u * t * ax + t * t * ex;
      ys[n] = u * u * sy + 2 * u * t * ay + t * t * ey;
      n++;
    }
  }
  int ymin = (int)floorf(cy - r), ymax = (int)ceilf(cy + r);
  for (int y = ymin; y <= ymax; y++) {
    float fy = (float)y + 0.0f;
    float xc[8];
    int hits = 0;
    for (int i = 0; i < n && hits < 8; i++) {
      int j = (i + 1) % n;
      float ya = ys[i], yb = ys[j];
      if ((ya <= fy && yb > fy) || (yb <= fy && ya > fy)) {
        float t = (fy - ya) / (yb - ya);
        xc[hits++] = xs[i] + t * (xs[j] - xs[i]);
      }
    }
    for (int a = 0; a < hits; a++)
      for (int b = a + 1; b < hits; b++)
        if (xc[b] < xc[a]) { float t = xc[a]; xc[a] = xc[b]; xc[b] = t; }
    for (int i = 0; i + 1 < hits; i += 2) {
      int xa = (int)lroundf(xc[i]), xb = (int)lroundf(xc[i + 1]);
      for (int x = xa; x <= xb; x++) px(c, x, y);
    }
  }
}

// --- the shared chrome ----------------------------------------------------

void frame(Ctx &c) {
  c.ink = CARD_INK_LINE;
  c.heavy = true;
  const float i0 = FRAME_INSET, ch = FRAME_CHAMFER;
  const float x0 = i0, y0 = i0, x1 = CARD_W - i0, y1 = CARD_H - i0;
  const float px_[8] = {x0 + ch, x1 - ch, x1, x1, x1 - ch, x0 + ch, x0, x0};
  const float py_[8] = {y0, y0, y0 + ch, y1 - ch, y1, y1, y1 - ch, y0 + ch};
  for (int i = 0; i < 8; i++)
    seg(c, px_[i], py_[i], px_[(i + 1) % 8], py_[(i + 1) % 8]);
}

void ray_fan(Ctx &c) {
  c.ink = CARD_INK_LINE;
  c.heavy = false;
  for (int i = 0; i < FAN_RAYS; i++) {
    float t = (float)i / (FAN_RAYS - 1);
    float a = (FAN_A0 + (FAN_A1 - FAN_A0) * t) * 0.01745329f;
    float r1 = (i % 2 == 0) ? FAN_R1 : FAN_R1_ALT;
    seg(c, FAN_X + cosf(a) * FAN_R0, FAN_Y + sinf(a) * FAN_R0,
        FAN_X + cosf(a) * r1, FAN_Y + sinf(a) * r1);
  }
  ring_at(c, FAN_X, FAN_Y, 3.6f);
  disc_at(c, FAN_X, FAN_Y, 1.4f);
}

// xorshift32, the same eight lines as graphics/cards/cards.py's Rng. The scattered
// stars have to land in the same places as the preview, and a Mersenne
// Twister was never going on the board.
struct Rng {
  uint32_t s;
  explicit Rng(uint32_t seed) {
    s = seed * 2654435761u + 1u;
    if (s == 0) s = 1;
  }
  uint32_t next() {
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return s;
  }
  float unit() { return (float)(next() >> 8) / 16777216.0f; }
  float between(float a, float b) { return a + (b - a) * unit(); }
  uint32_t below(uint32_t n) { return next() % n; }
};

void scatter(Ctx &c, uint32_t seed, float b0, float b1, float b2, float b3) {
  c.ink = CARD_INK_LINE;
  c.heavy = false;
  Rng rng(seed);
  const float lo[2] = {b0, b2}, hi[2] = {b1, b3};
  float sx[9], sy[9];
  int placed = 0;
  for (int attempt = 0; attempt < 54 && placed < 9; attempt++) {
    uint32_t band = rng.below(2);
    float y = rng.between(lo[band], hi[band]);
    float x = rng.between(20.0f, CARD_W - 20.0f);
    bool clash = false;
    for (int i = 0; i < placed; i++) {
      float dx = x - sx[i], dy = y - sy[i];
      if (dx * dx + dy * dy < 17.0f * 17.0f) clash = true;
    }
    if (clash) continue;
    float dx = x - RING_X, dy = y - RING_Y;
    if (dx * dx + dy * dy < (RING_R + 8.0f) * (RING_R + 8.0f)) continue;
    sx[placed] = x;
    sy[placed] = y;
    placed++;
    star_at(c, x, y, rng.between(1.8f, 3.1f));
  }
}

// --- the pips -------------------------------------------------------------

void node_at(int n, int i, float r, float &x, float &y) {
  float a = (-90.0f + 360.0f * i / n) * 0.01745329f;
  x = r * cosf(a);
  y = r * sinf(a);
}

void pip_figure(Ctx &c, uint8_t suit, int n) {
  const float ox = RING_X, oy = RING_Y;

  if (suit == 2) {  // pentacles are shut inside two rings
    c.ink = CARD_INK_B;
    c.heavy = false;
    ring_at(c, ox, oy, FIG_R);
    ring_at(c, ox, oy, FIG_R + 4.5f);
  }

  c.ink = CARD_INK_LINE;
  c.heavy = false;
  if (n == 1) {
    seg(c, ox, oy, ox, oy - FIG_R + 3.0f);
    disc_at(c, ox, oy, 2.4f);
  } else if (n == 2) {
    seg(c, ox, oy - FIG_R, ox, oy + FIG_R);
  } else {
    const int k = STEP[n];
    const int g = [](int a, int b) { while (b) { int t = a % b; a = b; b = t; } return a; }(n, k);
    for (int start = 0; start < g; start++) {
      int i = start;
      for (int s = 0; s < n / g; s++) {
        int j = (i + k) % n;
        float x0, y0, x1, y1;
        node_at(n, i, FIG_R, x0, y0);
        node_at(n, j, FIG_R, x1, y1);
        if (suit == 0) {  // cups: the chord bows in, nothing sharp
          quad(c, ox + x0, oy + y0, ox + (x0 + x1) * 0.5f * 0.55f,
               oy + (y0 + y1) * 0.5f * 0.55f, ox + x1, oy + y1);
        } else {
          seg(c, ox + x0, oy + y0, ox + x1, oy + y1);
        }
        i = j;
      }
    }
  }

  // the marks on the points
  const int count = (n == 1) ? 1 : n;
  for (int i = 0; i < count; i++) {
    float x, y;
    if (n == 1) { x = 0.0f; y = -FIG_R; } else { node_at(n, i, FIG_R, x, y); }
    float m = sqrtf(x * x + y * y);
    if (m == 0.0f) m = 1.0f;
    float ux = x / m, uy = y / m;
    switch (suit) {
      case 0:
        c.ink = CARD_INK_A;
        c.heavy = false;
        ring_at(c, ox + x, oy + y, 2.3f);
        break;
      case 1:
        c.ink = CARD_INK_A;
        c.heavy = false;
        seg(c, ox + x, oy + y, ox + x + ux * 5.0f, oy + y + uy * 5.0f);
        break;
      case 2:
        c.ink = CARD_INK_A;
        disc_at(c, ox + x, oy + y, 2.0f);
        break;
      default:
        c.ink = CARD_INK_B;
        c.heavy = false;
        seg(c, ox + x + ux * 3.0f, oy + y + uy * 3.0f,
            ox + x + ux * 8.4f, oy + y + uy * 8.4f);
        c.ink = CARD_INK_A;
        disc_at(c, ox + x + ux * 10.0f, oy + y + uy * 10.0f, 1.2f);
        break;
    }
  }
}

void tally(Ctx &c, bool court, int n) {
  c.ink = CARD_INK_A;
  c.heavy = false;
  if (court) {
    int m = n - 10;
    if (m == 1) { ring_at(c, TALLY_X, TALLY_Y, 1.7f); return; }
    for (int i = 0; i < m; i++) {
      float x, y;
      node_at(m, i, TALLY_R * 0.8f, x, y);
      ring_at(c, TALLY_X + x, TALLY_Y + y, 1.7f);
    }
    return;
  }
  if (n == 1) { disc_at(c, TALLY_X, TALLY_Y, 1.2f); return; }
  for (int i = 0; i < n; i++) {
    float x, y;
    node_at(n, i, TALLY_R, x, y);
    disc_at(c, TALLY_X + x, TALLY_Y + y, 1.2f);
  }
}

// --- numerals -------------------------------------------------------------
// Four glyphs, drawn not set. graphics/cards/draw.py draws the same ones, which is the
// only reason the preview and the panel can be compared at all.

float glyph_w(char ch) {
  switch (ch) {
    case '0': return 6.0f;
    case 'I': return 2.6f;
    default: return 7.0f;
  }
}

void glyph(Ctx &c, char ch, float x, float base, float h) {
  const float half = glyph_w(ch) * 0.5f, top = base - h;
  switch (ch) {
    case '0':
      oval_at(c, x, base - h * 0.5f, half, h * 0.5f);
      break;
    case 'I':
      seg(c, x, top, x, base);
      seg(c, x - half, top, x + half, top);
      seg(c, x - half, base, x + half, base);
      break;
    case 'V':
      seg(c, x - half, top, x, base);
      seg(c, x, base, x + half, top);
      break;
    default:
      seg(c, x - half, top, x + half, base);
      seg(c, x + half, top, x - half, base);
      break;
  }
}

void numeral(Ctx &c, const char *s, float cx, float base, float h) {
  float total = 0.0f;
  int len = 0;
  for (const char *p = s; *p; p++, len++) total += glyph_w(*p);
  total += 2.6f * (len - 1);
  float x = cx - total * 0.5f;
  for (const char *p = s; *p; p++) {
    glyph(c, *p, x + glyph_w(*p) * 0.5f, base, h);
    x += glyph_w(*p) + 2.6f;
  }
}

// --- the packed drawings --------------------------------------------------

enum { K_LINE, K_POLY, K_CUBIC, K_QUAD, K_RING, K_DISC, K_OVAL, K_ARC, K_STAR };

struct Reader {
  const uint8_t *p;
  float x() { float v = (float)p[0] * 0.5f; return v; }
  void point(float &px_, float &py_) {
    px_ = (float)p[0] * 0.5f;
    py_ = (float)((uint16_t)p[1] | ((uint16_t)p[2] << 8)) * 0.5f;
    p += 3;
  }
  float rad() { return (float)(*p++) * 0.5f; }
};

void play(Ctx &c, const uint8_t *blob, uint16_t len) {
  Reader r{blob};
  const uint8_t *end = blob + len;
  while (r.p < end) {
    uint8_t head = *r.p++;
    c.ink = (CardInk)((head >> 4) & 0x03);
    c.heavy = ((head >> 6) & 1) != 0;
    switch (head & 0x0F) {
      case K_POLY: {
        uint8_t k = *r.p++;
        float x0, y0, x1, y1;
        r.point(x0, y0);
        for (int i = 1; i < k; i++) {
          r.point(x1, y1);
          seg(c, x0, y0, x1, y1);
          x0 = x1;
          y0 = y1;
        }
        break;
      }
      case K_CUBIC: {
        float p0x, p0y, ax, ay, bx, by, p1x, p1y;
        r.point(p0x, p0y);
        r.point(ax, ay);
        r.point(bx, by);
        r.point(p1x, p1y);
        cubic(c, p0x, p0y, ax, ay, bx, by, p1x, p1y);
        break;
      }
      case K_QUAD: {
        float p0x, p0y, ax, ay, p1x, p1y;
        r.point(p0x, p0y);
        r.point(ax, ay);
        r.point(p1x, p1y);
        quad(c, p0x, p0y, ax, ay, p1x, p1y);
        break;
      }
      case K_RING: {
        float cx, cy;
        r.point(cx, cy);
        ring_at(c, cx, cy, r.rad());
        break;
      }
      case K_DISC: {
        float cx, cy;
        r.point(cx, cy);
        disc_at(c, cx, cy, r.rad());
        break;
      }
      case K_OVAL: {
        float cx, cy;
        r.point(cx, cy);
        float rx = r.rad(), ry = r.rad();
        oval_at(c, cx, cy, rx, ry);
        break;
      }
      case K_ARC: {
        float x0, y0, x1, y1;
        r.point(x0, y0);
        r.point(x1, y1);
        float rr = r.rad();
        uint8_t flags = *r.p++;
        arc_at(c, x0, y0, x1, y1, rr, flags & 1, (flags >> 1) & 1);
        break;
      }
      case K_STAR: {
        float cx, cy;
        r.point(cx, cy);
        star_at(c, cx, cy, r.rad());
        break;
      }
      default:
        return;  // a kind this build does not know: stop rather than guess
    }
  }
}

const char *ROMAN[22] = {"0", "I", "II", "III", "IV", "V", "VI", "VII",
                         "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV",
                         "XVI", "XVII", "XVIII", "XIX", "XX", "XXI"};

uint16_t blob_len(int which) {
  const uint16_t start = crown_offset[which];
  const uint16_t end = (which + 1 < CROWN_DRAWINGS) ? crown_offset[which + 1]
                                                    : CROWN_DECK_BYTES;
  return (uint16_t)(end - start);
}

}  // namespace

uint8_t card_ink_colour(const CardSpec &spec, CardInk slot) {
  if (slot == CARD_INK_LINE) return 0;
  if (spec.major) return (slot == CARD_INK_A) ? crown_major_ink[spec.index] : 0;
  return crown_suit_ink[spec.suit][slot == CARD_INK_A ? 0 : 1];
}

void card_draw(const CardSpec &spec, CardPlot plot, void *user) {
  Ctx c{plot, user, CARD_INK_LINE, false};

  frame(c);
  ray_fan(c);

  if (spec.major) {
    scatter(c, 56u + spec.index, 76.0f, 96.0f, 228.0f, 248.0f);
    const int which = 4 + spec.index;
    play(c, crown_deck + crown_offset[which], blob_len(which));
    c.ink = CARD_INK_A;
    c.heavy = false;
    numeral(c, ROMAN[spec.index], 64.0f, MAJOR_NUM_Y, 9.0f);
    return;
  }

  const int n = spec.rank;
  scatter(c, (uint32_t)spec.suit * CARD_RANKS + (uint32_t)(n - 1),
          66.0f, 98.0f, 214.0f, 236.0f);

  c.ink = CARD_INK_LINE;
  c.heavy = true;
  ring_at(c, RING_X, RING_Y, RING_R);

  if (n > 10) {
    const int which = n - 11;
    play(c, crown_deck + crown_offset[which], blob_len(which));
    // the two marks that flank a court, where a pip has them on its points
    for (int s = -1; s <= 1; s += 2) {
      float x = RING_X + 30.0f * s, y = RING_Y;
      float ux = (float)s, uy = 0.0f;
      switch (spec.suit) {
        case 0: c.ink = CARD_INK_A; c.heavy = false; ring_at(c, x, y, 2.3f); break;
        case 1: c.ink = CARD_INK_A; c.heavy = false;
                seg(c, x, y, x + ux * 5.0f, y + uy * 5.0f); break;
        case 2: c.ink = CARD_INK_A; disc_at(c, x, y, 2.0f); break;
        default:
          c.ink = CARD_INK_B; c.heavy = false;
          seg(c, x + ux * 3.0f, y, x + ux * 8.4f, y);
          c.ink = CARD_INK_A; disc_at(c, x + ux * 10.0f, y, 1.2f);
          break;
      }
    }
    if (spec.suit == 2) {
      c.ink = CARD_INK_B;
      c.heavy = false;
      ring_at(c, RING_X, RING_Y, FIG_R);
      ring_at(c, RING_X, RING_Y, FIG_R + 4.5f);
    }
  } else {
    pip_figure(c, spec.suit, n);
  }

  tally(c, n > 10, n);
}
